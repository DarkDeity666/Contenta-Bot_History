import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from config import OUTPUT_DIR
import topic_scenes
import youtube_uploader

def clean_desc(desc: str) -> str:
    # Remove trailing duplicate subscribe/hashtag block because youtube_uploader appends it cleanly
    marker = "\n\n🔔 Subscribe"
    if marker in desc:
        return desc.split(marker, 1)[0].strip()
    return desc.strip()

def main():
    indices = [int(a) for a in sys.argv[1:]] if len(sys.argv) > 1 else [0, 1, 2, 3, 4, 5, 6, 7, 9]
    scripts = topic_scenes.get_custom_10_scripts()

    out_log = os.path.join(str(OUTPUT_DIR), "youtube_uploads.json")
    existing = {}
    if os.path.exists(out_log):
        try:
            with open(out_log, "r", encoding="utf-8") as f:
                for row in json.load(f):
                    if row.get("success"):
                        existing[row["id"]] = row
        except Exception:
            pass

    results = list(existing.values())
    for idx in indices:
        s = scripts[idx]
        sid = s["id"]
        if sid in existing:
            print(f"[=] Already uploaded #{idx+1} {sid} -> {existing[sid].get('url')}", flush=True)
            continue

        mp4 = os.path.join(str(OUTPUT_DIR), f"history_short_{sid}.mp4")
        if not os.path.exists(mp4):
            print(f"[!] Missing file for #{idx+1} {sid}: {mp4}", flush=True)
            results.append({"index": idx + 1, "id": sid, "success": False, "error": "Missing MP4"})
            continue

        title = s["suggested_title"]
        desc = clean_desc(s["suggested_desc"])
        tags = s.get("tags", [])
        print(f"\n[*] Uploading #{idx+1}/10: {title}", flush=True)
        res = youtube_uploader.upload_short_to_youtube(
            video_path=mp4,
            title=title,
            description=desc,
            tags=tags,
            schedule_delay_hours=0,
            privacy_status="public",
        )
        row = {
            "index": idx + 1,
            "id": sid,
            "title": title,
            "mp4": mp4,
            **res,
        }
        results.append(row)
        with open(out_log, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2, ensure_ascii=False)

        if not res.get("success"):
            err = str(res.get("error", ""))
            print(f"[!] Upload failed on #{idx+1}: {err}", flush=True)
            if "quota" in err.lower():
                print("[!] YouTube daily upload quota reached; stopping remaining uploads cleanly.", flush=True)
                break
        else:
            print(f"[+] Uploaded #{idx+1} -> {res.get('url')}", flush=True)

if __name__ == "__main__":
    main()
