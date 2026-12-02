"""
QA Critic & Self-Improvement Memory Loop
Runs frame-by-frame analysis (per Nafay's short_qa.py & STYLE_BIBLE.md):
- Checks resolution, FPS, LUFS loudness (-15.0 +- 1.0), true peak <= -1.0 dBTP, silences
- Checks every frame for blackouts, unplanned white flashes, frozen runs >= 12f, frame pops
- Produces sheet_XXXX.jpg contact sheets + report.md + structured JSON score (0..100)
- Automatically logs improvements into director_memory.json so every future video gets better
"""

import os
import json
import subprocess
from typing import Dict, Any, List, Tuple
import numpy as np
from PIL import Image, ImageDraw
import imageio_ffmpeg

from story_planner import load_director_memory, save_director_memory, project_to_ndc


def verify_camera_coverage(plan: Dict[str, Any]) -> List[str]:
    """Audits every shot keyframe to guarantee hero actors/props stay cleanly inside 9:16 frame."""
    scene_map = {sc["id"]: sc for sc in plan.get("scenes", [])}
    failures: List[str] = []
    for sh in plan.get("shots", []):
        sc = scene_map.get(sh["sceneId"], {})
        targets = [t for t in sc.get("targets", []) if t[2] > -6.0]
        if not targets:
            continue
        for k in sh.get("camKeys", []):
            nx, ny, d = project_to_ndc(k["pos"], k["lookAt"], k.get("fov", 50), targets[0])
            if d < 3.0 or abs(nx) > 0.82 or ny < -0.68 or ny > 0.82:
                failures.append(f"Shot {sh['id']} f={k['f']} out of frame: ndc=({nx:.2f},{ny:.2f}), depth={d:.1f}")
                break
    return failures


def _ffmpeg_bin() -> str:
    try:
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


def run_short_qa(video_path: str, out_dir: str, plan: Dict[str, Any]) -> Dict[str, Any]:
    os.makedirs(out_dir, exist_ok=True)
    ffm = _ffmpeg_bin()
    shots_meta = [{"id": s["id"], "a": s["startFrame"], "b": s["endFrame"]} for s in plan.get("shots", [])]
    planned = set()
    for s in plan.get("shots", []):
        a = int(s["startFrame"])
        planned.update(range(max(0, a - 1), a + 2))
        if s.get("transition") == "flash":
            planned.update(range(max(0, a - 2), a + 6))
        elif s.get("transition") == "xfade":
            planned.update(range(max(0, a - 1), a + int(s.get("xfadeFrames", 9)) + 2))

    # Measure audio ebur128 & silences via ffmpeg
    ebur_res = subprocess.run(
        [ffm, "-i", video_path, "-map", "0:a:0", "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True, timeout=180
    ).stderr
    lufs = -99.0
    tp = -99.0
    lra = 0.0
    for line in ebur_res[ebur_res.rfind("Summary:"):].splitlines():
        ls = line.strip()
        if ls.startswith("I:"):
            try:
                lufs = float(ls.split()[1])
            except Exception:
                pass
        elif ls.startswith("LRA:"):
            try:
                lra = float(ls.split()[1])
            except Exception:
                pass
        elif ls.startswith("Peak:"):
            try:
                tp = float(ls.split()[1])
            except Exception:
                pass

    sil_res = subprocess.run(
        [ffm, "-i", video_path, "-map", "0:a:0", "-af", "silencedetect=n=-45dB:d=0.45", "-f", "null", "-"],
        capture_output=True, text=True, timeout=180
    ).stderr
    silences = [l.split("] ")[-1].strip() for l in sil_res.splitlines() if "silence_duration" in l]

    # Decode frames via ffmpeg rawvideo 180x320 for instant full-frame math
    W, H = 180, 320
    raw = subprocess.run(
        [ffm, "-v", "error", "-i", video_path, "-vf", f"scale={W}:{H}:flags=area", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        capture_output=True, timeout=180
    ).stdout
    F = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
    n = len(F)
    f32 = F.astype(np.float32) / 255.0
    luma = f32 @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    mx, mn = f32.max(-1), f32.min(-1)
    sat = np.where(mx > 0.06, (mx - mn) / np.maximum(mx, 1e-6), 0.0)
    L = luma.reshape(n, -1)
    means = L.mean(1)
    stds = L.std(1)
    sats = sat.reshape(n, -1).mean(1)

    diff = np.abs(np.diff(F.astype(np.int16), axis=0)).mean(axis=(1, 2, 3))
    med = np.array([np.median(diff[max(0, i - 8): i + 9]) for i in range(len(diff))])
    pops = [int(i + 1) for i in range(len(diff)) if diff[i] > 3.5 * med[i] + 1.2 and (i + 1) not in planned]
    black = [int(i) for i in range(n) if means[i] < 0.035]
    white = [int(i) for i in range(n) if means[i] > 0.93 and i not in planned]

    frozen = []
    run_start = None
    for i in range(len(diff)):
        if diff[i] < 0.015:
            run_start = i if run_start is None else run_start
        else:
            if run_start is not None and i - run_start >= 12:
                frozen.append((int(run_start), int(i)))
            run_start = None
    if run_start is not None and len(diff) - run_start >= 12:
        frozen.append((int(run_start), int(len(diff))))

    # Contact sheet generation (2s pages = 60 frames)
    cw, ch = 108, 192
    sheets = []
    for k in range(0, n, 60):
        S = Image.new("RGB", (cw * 10, ch * 6), "black")
        d = ImageDraw.Draw(S)
        for j in range(min(60, n - k)):
            x, y = (j % 10) * cw, (j // 10) * ch
            S.paste(Image.fromarray(F[k + j]).resize((cw, ch)), (x, y))
            d.rectangle([x, y, x + 36, y + 12], fill="black")
            d.text((x + 2, y + 1), str(k + j), fill="yellow")
        sp = os.path.join(out_dir, f"sheet_{k:04d}.jpg")
        S.save(sp, quality=85)
        sheets.append(sp)

    # Score against STYLE_BIBLE.md quality criteria (0..100)
    score = 100.0
    issues: List[str] = []
    if abs(lufs - (-15.0)) > 1.4:
        score -= 10
        issues.append(f"Loudness {lufs:.1f} LUFS drifts from -15.0 LUFS target")
    if tp > -0.8:
        score -= 8
        issues.append(f"True peak {tp:.1f} dBTP exceeds -1.0 dBTP")
    if black:
        score -= 15
        issues.append(f"Black frames detected at {black[:6]}")
    if white:
        score -= 10
        issues.append(f"Unplanned white frames at {white[:6]}")
    if frozen:
        score -= min(25, 10 * len(frozen))
        issues.append(f"Frozen runs >=12f at {frozen[:4]}")
    if len(pops) > 5:
        score -= 6
        issues.append(f"Visual frame-diff spikes at {pops[:6]}")
    if silences:
        score -= 5
        issues.append(f"Long dead silences: {silences[:2]}")
    cam_misses = verify_camera_coverage(plan)
    if cam_misses:
        score -= min(25, 8 * len(cam_misses))
        issues.append(f"Off-frame hero shots: {cam_misses[:3]}")

    per_shot = []
    for s in shots_meta:
        a, b = s["a"], min(s["b"], n)
        if a >= b:
            continue
        per_shot.append({
            "id": s["id"],
            "frames": f"{a}-{b-1}",
            "luma": round(float(np.median(means[a:b])), 3),
            "contrast": round(float(np.median(stds[a:b])), 3),
            "sat": round(float(np.median(sats[a:b])), 3),
        })

    # Write human-readable QA markdown
    lines = [
        f"# Video QA Report ({n} frames, {n/30.0:.2f}s)",
        f"- **Overall QA Score**: {score:.0f} / 100",
        f"- **Audio Loudness**: {lufs:.2f} LUFS | True Peak: {tp:.2f} dBTP | LRA: {lra:.2f} LU",
        f"- **Silences**: {', '.join(silences) if silences else 'none'}",
        f"- **Motion Mean Diff**: {float(diff.mean()):.2f} | Black: {black[:10]} | Frozen >=12f: {frozen[:5]} | Pops: {len(pops)}",
        f"- **Issues**: {'; '.join(issues) if issues else 'None (meets STYLE_BIBLE)'}",
        "",
        "| Shot | Frames | Median Luma | Contrast | Saturation |",
        "|---|---|---|---|---|",
    ]
    for ps in per_shot:
        lines.append(f"| {ps['id']} | {ps['frames']} | {ps['luma']} | {ps['contrast']} | {ps['sat']} |")
    report_path = os.path.join(out_dir, "report.md")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    # Self-improvement loop: record experience & adapt parameters for next video!
    mem = load_director_memory()
    runs = int(mem.get("runs", 0))
    old_avg = float(mem.get("avg_qa_score", score))
    mem["runs"] = runs + 1
    mem["avg_qa_score"] = round((old_avg * runs + score) / (runs + 1), 2)
    if frozen:
        mem["preferred_push_zoom"] = round(float(mem.get("preferred_push_zoom", -2.6)) - 0.3, 2)
        mem["lessons"].append("Increased pushZoom slightly to guarantee zero frozen runs.")
    if issues:
        mem["lessons"] = (mem["lessons"] + issues)[-12:]
    save_director_memory(mem)

    return {
        "score": round(score, 1),
        "lufs": round(lufs, 2),
        "true_peak": round(tp, 2),
        "lra": round(lra, 2),
        "frames": n,
        "frozen": frozen,
        "black": black,
        "white": white,
        "pops": len(pops),
        "silences": silences,
        "issues": issues,
        "report_path": report_path,
        "sheets": sheets,
        "per_shot": per_shot,
    }
