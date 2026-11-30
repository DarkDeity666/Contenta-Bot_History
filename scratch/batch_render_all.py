import json
import os
import sys
import time
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import imageio_ffmpeg
import topic_scenes
import story_director

def main():
    args = sys.argv[1:]
    delay_sec = 0
    indices = []
    for a in args:
        if a.startswith("--delay="):
            delay_sec = int(a.split("=", 1)[1])
        else:
            indices.append(int(a))

    if delay_sec > 0:
        print(f"[*] Worker staggering startup by {delay_sec}s...", flush=True)
        time.sleep(delay_sec)

    scripts = topic_scenes.get_custom_10_scripts()
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    still_dir = os.path.join(ROOT, "scratch", "batch_stills")
    os.makedirs(still_dir, exist_ok=True)

    results = []
    for idx in indices:
        s = scripts[idx]
        sid = s["id"]
        t0 = time.time()
        print(f"\n=== [{idx+1}/10] START: {sid} ===", flush=True)
        try:
            mp4 = story_director.render_script_video(s, voice_preset="kokoro_studio")
            ok = bool(mp4 and os.path.exists(mp4) and os.path.getsize(mp4) > 500_000)
            size_mb = round(os.path.getsize(mp4) / (1024 * 1024), 2) if ok else 0.0
            elapsed = round(time.time() - t0, 1)
            print(f"=== [{idx+1}/10] DONE ({elapsed}s, {size_mb} MB): {mp4} ===", flush=True)

            if ok:
                # Extract 3 beat stills using percentages of ffprobe/audio wav duration or simple fixed offsets
                for tag, ts in [("hook", 1.5), ("esc", 20.0), ("piv", 40.0)]:
                    out_png = os.path.join(still_dir, f"{sid}_{tag}.png")
                    subprocess.run([ffmpeg, "-y", "-ss", str(ts), "-i", mp4, "-frames:v", "1", out_png],
                                   capture_output=True)
            results.append({"index": idx + 1, "id": sid, "ok": ok, "mp4": mp4, "size_mb": size_mb, "elapsed_s": elapsed})
        except Exception as e:
            elapsed = round(time.time() - t0, 1)
            print(f"[!] ERROR on {sid}: {e}", flush=True)
            results.append({"index": idx + 1, "id": sid, "ok": False, "error": str(e), "elapsed_s": elapsed})

    status_path = os.path.join(ROOT, "scratch", f"batch_status_{'_'.join(map(str, indices))}.json")
    with open(status_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(f"\n[+] Worker finished {len(results)} videos -> {status_path}", flush=True)

if __name__ == "__main__":
    main()
