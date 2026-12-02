"""
Story Director - Nafay-Style Three.js + Remotion Animated Shorts Production Engine
Workflow: User Script -> Kokoro Voice + Whisper Sync -> Clause-by-Clause 3D Director (plan.json)
-> Procedural Foley SFX & Ducked Score (-15 LUFS) -> Remotion WebGL Three.js Render -> Mux -> QA Critic.
"""

import os
import re
import json
import hashlib
import subprocess
from typing import Dict, Any, Optional, List
import imageio_ffmpeg

from config import BASE_DIR, OUTPUT_DIR
import audio_studio
import story_planner
import qa_critic


STUDIO3D_DIR = os.path.join(str(BASE_DIR), "studio3d")
RENDER_SCRIPT = os.path.join(STUDIO3D_DIR, "scripts", "render-short.mjs")


def sanitize_slug(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9\s_]", "", text).lower().strip()
    return re.sub(r"[\s]+", "_", s)[:36] or "short"


def create_script_entry(title_hint: str, full_narration: str, voice_preset: str = "kokoro_studio") -> Dict[str, Any]:
    """Builds a structured script vault entry straight from user-supplied narration + YouTube SEO metadata."""
    narration = " ".join(full_narration.strip().split())
    seo = story_planner.generate_youtube_metadata(title_hint, narration)
    clean_title = title_hint.strip() or seo["youtube_title"].replace(" #shorts", "").strip()
    slug = sanitize_slug(clean_title)
    h = hashlib.md5(narration.encode("utf-8")).hexdigest()[:6]
    uid = f"{slug}_{h}"

    clauses = [s.strip() for s in re.split(r"(?<=[.!?])\s+", narration) if s.strip()]
    return {
        "id": uid,
        "title": clean_title,
        "full_narration": narration,
        "voice_preset": voice_preset,
        "word_count": len(narration.split()),
        "est_duration": f"0:{max(15, min(95, int(len(narration.split()) / 2.6))):02d}",
        "hook": clauses[0] if clauses else narration[:90],
        "suggested_title": seo["youtube_title"],
        "suggested_desc": seo["description"],
        "tags": seo["tags"],
    }


def synthesize_viral_script(topic: str, style: str = "3d_studio", duration: str = "viral_45s", seamless_loop: bool = True, hook_type: str = "paradox", voice_preset: str = "kokoro_studio") -> Dict[str, Any]:
    """Compatibility helper if called with a full script or short prompt."""
    if len(topic.split()) >= 20:
        first_line = topic.strip().splitlines()[0][:65]
        return create_script_entry(first_line, topic, voice_preset=voice_preset)
    sample = (
        f"Here is the astonishing true story behind {topic}. "
        f"Most people assume it happened by accident, yet primary records reveal every crucial turn was driven by human choices, high stakes, and unexpected physics. "
        f"Look closely at what happened next—and why historians still cite {topic} today."
    )
    return create_script_entry(topic, sample, voice_preset=voice_preset)


def render_script_direct(
    title: str,
    full_narration: str,
    voice_preset: str = "kokoro_studio",
    script_id: Optional[str] = None,
    scale: float = 0.67,
    concurrency: int = 1,
) -> Dict[str, Any]:
    """
    Executes the full automated pipeline for ANY script:
    1. Kokoro Studio Voice + Whisper Word Timing Alignment
    2. StoryPlanner builds 14-24 clause-locked 3D Shots (Envs3D + Props3D + Animated Actors + FX)
    3. AudioStudio synthesizes scene-matched Nafay ambience + foley SFX + ducked score (-15 LUFS)
    4. Remotion + Three.js ANGLE WebGL renders 1080x1920 30fps animation
    5. FFmpeg muxes video + 24-bit audio cleanly
    6. QACritic runs frame-by-frame audit + contact sheets + updates director_memory.json
    """
    narration = " ".join(full_narration.strip().split())
    if not narration:
        return {"success": False, "error": "Empty narration script."}

    entry = create_script_entry(title, narration, voice_preset=voice_preset)
    sid = script_id or entry["id"]
    seo = story_planner.generate_youtube_metadata(entry["title"], narration)

    # 1. Studio Voiceover & Whisper Sync
    voice_wav, v_st, duration, words = audio_studio.prepare_voice_and_words(
        narration, sid, voice_preset=voice_preset
    )
    _ = voice_wav

    # 2. Direct Visual 3D StoryPlan
    plan = story_planner.build_short_plan_from_script(
        title=entry["title"],
        script_text=narration,
        words=words,
        duration=duration,
        fps=30,
        show_captions=True,
    )
    plan_path = os.path.join(str(OUTPUT_DIR), f"plan_{sid}.json")
    with open(plan_path, "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=2, ensure_ascii=False)
    print(f"[+] Directed {len(plan['shots'])} dynamic 3D shots ({round(duration, 2)}s) -> {plan_path}")

    # 3. Synthesize Scene-Synced Foley SFX + Score (-15 LUFS)
    is_dark = any(w in narration.lower() for w in ("hitler", "1933", "war", "molasses", "killed", "explosion", "disaster", "trapped", "crater"))
    mix_wav = audio_studio.finish_plan_soundtrack(v_st, words, duration, plan, sid, is_dark=is_dark)
    audio_studio.release_audio_models()

    # 4. Render 3D Three.js Video via Remotion ANGLE GPU
    raw_mp4 = os.path.join(str(OUTPUT_DIR), f"raw_{sid}.mp4")
    final_mp4 = os.path.join(str(OUTPUT_DIR), f"short_{sid}.mp4")

    cmd_render = [
        "node",
        RENDER_SCRIPT,
        "--plan", plan_path,
        "--out", raw_mp4,
        "--scale", str(scale),
        "--concurrency", str(concurrency),
    ]
    print(f"[*] Rendering 3D animated Short via Remotion Three.js GPU ({len(plan['shots'])} shots, scale={scale}, conc={concurrency})...", flush=True)
    r_proc = subprocess.run(cmd_render, cwd=str(BASE_DIR), timeout=3600)
    if r_proc.returncode != 0 or not os.path.exists(raw_mp4):
        return {"success": False, "error": f"Remotion render exited with code {r_proc.returncode}"}

    # 5. Mux clean H.264 + AAC 192k Audio (-map 0:v:0 -map 1:a:0)
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    if scale < 0.99:
        cmd_mux = [
            ffmpeg_exe, "-y",
            "-i", raw_mp4,
            "-i", mix_wav,
            "-vf", "scale=1080:1920:flags=lanczos",
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k",
            "-movflags", "+faststart",
            "-shortest",
            final_mp4,
        ]
    else:
        cmd_mux = [
            ffmpeg_exe, "-y",
            "-i", raw_mp4,
            "-i", mix_wav,
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-c:v", "copy",
            "-c:a", "aac",
            "-b:a", "192k",
            "-movflags", "+faststart",
            "-shortest",
            final_mp4,
        ]
    print(f"[*] Muxing master 3D video + -15 LUFS soundtrack -> {final_mp4}...")
    m_proc = subprocess.run(cmd_mux, capture_output=True, text=True, timeout=180)
    if m_proc.returncode != 0 or not os.path.exists(final_mp4):
        return {"success": False, "error": f"FFmpeg mux error: {(m_proc.stderr or '')[-400:]}"}

    # 6. Automated Frame-by-Frame QA + Contact Sheets + Self-Learning Memory
    qa_dir = os.path.join(str(OUTPUT_DIR), f"qa_{sid}")
    print(f"[*] Running frame-by-frame QA critic -> {qa_dir}...")
    qa_report = qa_critic.run_short_qa(final_mp4, qa_dir, plan)
    summary_path = os.path.join(qa_dir, "summary.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(qa_report, f, indent=2)

    print(f"[+] Render + QA complete: QA Score {qa_report['score']}/100 | LUFS {qa_report['lufs']} | {final_mp4}")
    return {
        "success": True,
        "script_id": sid,
        "video_path": final_mp4,
        "video_filename": os.path.basename(final_mp4),
        "plan_path": plan_path,
        "duration": round(duration, 2),
        "shots_count": len(plan["shots"]),
        "youtube_title": seo["youtube_title"],
        "description": seo["description"],
        "tags": seo["tags"],
        "qa": qa_report,
    }


def render_script_video(script: Dict[str, Any], voice_preset: Optional[str] = None) -> str:
    """Wrapper preserving direct file-path return for queue batch actions."""
    narration = script.get("full_narration") or ""
    title = script.get("title") or "Untitled History Short"
    vp = voice_preset or script.get("voice_preset") or "kokoro_studio"
    res = render_script_direct(title, narration, voice_preset=vp, script_id=script.get("id"))
    return res.get("video_path", "") if res.get("success") else ""
