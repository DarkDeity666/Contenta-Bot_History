"""
Video Editor - Automated FFmpeg Editor for Retro Pixel-Art Shorts
Takes Flow.google.com generated clips (or zero-credit local pixel-art motion previews),
auto-cuts & time-syncs each clip to exact Whisper spoken beats, preserves crisp 16-bit
pixel edges, burns kinetic word-highlighted captions, and masters final 1080x1920 MP4s.
"""

import os
import re
import subprocess
from typing import Any, Dict, List
import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

from config import VIDEO_FPS, VIDEO_HEIGHT, VIDEO_WIDTH


def write_kinetic_ass_subtitles(words: List[Dict[str, Any]], out_ass: str) -> str:
    """Writes bold retro-arcade yellow/white highlighted kinetic ASS subtitles."""
    def fmt_ts(sec: float) -> str:
        s = max(0.0, float(sec))
        h = int(s // 3600)
        m = int((s % 3600) // 60)
        rem = s % 60
        return f"{h}:{m:02d}:{rem:05.2f}"

    header = (
        "[Script Info]\n"
        "ScriptType: v4.00+\n"
        f"PlayResX: {VIDEO_WIDTH}\n"
        f"PlayResY: {VIDEO_HEIGHT}\n"
        "WrapStyle: 2\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        "Style: Default,Consolas,50,&H00FFFFFF,&H004FE3FF,&H0005050A,&H95000000,-1,0,0,0,100,100,2,0,1,4,2,2,64,64,580,1\n\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    lines = [header]
    i = 0
    while i < len(words):
        w0 = words[i]
        take = 2 if (len(w0["word"]) > 7 or (i + 1 < len(words) and len(words[i + 1]["word"]) > 8)) else 3
        chunk = words[i:i + take]
        t_start = float(chunk[0]["start"])
        t_end = float(chunk[-1]["end"]) + 0.08
        for active_idx in range(len(chunk)):
            w_s = float(chunk[active_idx]["start"])
            w_e = float(chunk[active_idx]["end"]) + (0.08 if active_idx == len(chunk) - 1 else 0.0)
            if w_e <= w_s:
                w_e = w_s + 0.12
            parts = []
            for k, tok in enumerate(chunk):
                clean_tok = tok["word"].upper().replace("{", "").replace("}", "")
                if k == active_idx:
                    parts.append(r"{\c&H004AE1FF&\fscx108\fscy108}" + clean_tok + r"{\c&H00FFFFFF&\fscx100\fscy100}")
                else:
                    parts.append(clean_tok)
            lines.append(f"Dialogue: 0,{fmt_ts(w_s)},{fmt_ts(w_e)},Default,,0,0,0,,{' '.join(parts)}\n")
        i += len(chunk)

    os.makedirs(os.path.dirname(out_ass), exist_ok=True)
    with open(out_ass, "w", encoding="utf-8") as f:
        f.writelines(lines)
    return out_ass


def _build_local_pixel_preview_clip(sheet_path: str, beat: Dict[str, Any], dur: float, out_mp4: str):
    """
    Zero-Flow-credit local fallback / preview clip: creates crisp animated 9:16 pixel-art
    crop-and-pan segments directly from the retro character sheet + era backdrop.
    """
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    os.makedirs(os.path.dirname(out_mp4), exist_ok=True)
    idx = beat["clip_index"]
    # Build animated horizontal/vertical focus pan over the 1024x1024 pixel sheet
    sheet = Image.open(sheet_path).convert("RGB")
    bg = Image.new("RGB", (VIDEO_WIDTH, VIDEO_HEIGHT), (22, 24, 36))
    # Tile crisp dark pixel scanlines / frame
    dr = ImageDraw.Draw(bg)
    for y in range(0, VIDEO_HEIGHT, 8):
        col = (28, 30, 44) if (y // 8) % 2 == 0 else (20, 22, 34)
        dr.rectangle([0, y, VIDEO_WIDTH, y + 7], fill=col)

    # Crop different quadrants per beat so zero beats look identical!
    crops = [
        (0, 0, 1024, 560),
        (0, 0, 512, 560),
        (512, 0, 1024, 560),
        (0, 520, 512, 1024),
        (512, 520, 1024, 1024),
        (256, 0, 768, 1024),
    ]
    box = crops[(idx - 1) % len(crops)]
    crop = sheet.crop(box)
    target_w = VIDEO_WIDTH - 96
    target_h = int(target_w * crop.height / max(1, crop.width))
    crop_rs = crop.resize((target_w, min(1150, target_h)), Image.Resampling.NEAREST)
    bg.paste(crop_rs, ((VIDEO_WIDTH - crop_rs.width) // 2, 260))

    tmp_png = out_mp4 + ".png"
    bg.save(tmp_png, "PNG")

    frames = max(24, int(round(dur * VIDEO_FPS)))
    zoom_expr = "min(zoom+0.0012,1.12)" if idx % 2 == 1 else "if(lte(zoom,1.0),1.10,max(1.0,zoom-0.0010))"
    cmd = [
        ffmpeg_exe, "-y",
        "-loop", "1", "-i", tmp_png,
        "-vf", f"zoompan=z='{zoom_expr}':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={VIDEO_WIDTH}x{VIDEO_HEIGHT}:fps={VIDEO_FPS}",
        "-t", f"{dur:.3f}",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p",
        out_mp4,
    ]
    subprocess.run(cmd, capture_output=True, check=True)
    try:
        os.remove(tmp_png)
    except OSError:
        pass


def _probe_duration(ffmpeg_exe: str, path: str) -> float:
    r = subprocess.run([ffmpeg_exe, "-i", path], capture_output=True, text=True)
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", r.stderr or "")
    if not m:
        return 6.0
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def assemble_final_short(
    clips_dir: str,
    sheet_path: str,
    plan: Dict[str, Any],
    beat_spans: List[Dict[str, Any]],
    words: List[Dict[str, Any]],
    mix_wav: str,
    out_mp4: str,
    allow_preview_fallback: bool = True,
) -> Dict[str, Any]:
    """
    Edits all Flow clips to match exact narration beat durations, preserves pixel-crisp upscaling,
    burns kinetic captions, muxes -14.5 LUFS audio, and exports final 1080x1920 Short + contact sheet.
    """
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    norm_dir = os.path.join(clips_dir, "_edited")
    os.makedirs(norm_dir, exist_ok=True)

    edited_segments: List[str] = []
    seg_durations: List[float] = []
    used_flow_clips = 0
    xfade_dur = 0.24 if len(beat_spans) > 1 else 0.0

    for idx, sp in enumerate(beat_spans):
        c_idx = sp["clip_index"]
        base_dur = max(0.8, float(sp["end"]) - float(sp["start"]))
        # Pad every segment except the last by xfade_dur so overlapped xfades hit exact spoken boundaries
        target_dur = base_dur + (xfade_dur if idx < len(beat_spans) - 1 else 0.0)
        raw_clip = os.path.join(clips_dir, f"clip_{c_idx:02d}.mp4")
        seg_out = os.path.join(norm_dir, f"seg_{c_idx:02d}.mp4")

        if os.path.exists(raw_clip) and os.path.getsize(raw_clip) > 50_000:
            used_flow_clips += 1
            src_dur = max(1.0, _probe_duration(ffmpeg_exe, raw_clip))
            trim_start = 0.15 if src_dur > 3.0 else 0.0
            usable = max(0.8, src_dur - trim_start)
            pts_scale = target_dur / usable
            scale_flt = (
                f"scale={VIDEO_WIDTH}:{VIDEO_HEIGHT}:force_original_aspect_ratio=increase:flags=lanczos,"
                f"crop={VIDEO_WIDTH}:{VIDEO_HEIGHT},unsharp=5:5:0.8:5:5:0.0,fps={VIDEO_FPS},settb=AVTB"
            )
            if pts_scale > 1.38:
                cmd = [
                    ffmpeg_exe, "-y", "-stream_loop", "2", "-ss", f"{trim_start:.2f}", "-i", raw_clip,
                    "-t", f"{target_dur:.3f}", "-vf", scale_flt, "-an",
                    "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p", seg_out,
                ]
            else:
                pts_scale = max(0.72, pts_scale)
                vf = f"setpts={pts_scale:.4f}*PTS,{scale_flt}"
                cmd = [
                    ffmpeg_exe, "-y", "-ss", f"{trim_start:.2f}", "-i", raw_clip,
                    "-t", f"{target_dur:.3f}", "-vf", vf, "-an",
                    "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p", seg_out,
                ]
            subprocess.run(cmd, capture_output=True, check=True)
        else:
            if not allow_preview_fallback:
                raise FileNotFoundError(f"Missing Flow clip: {raw_clip}")
            _build_local_pixel_preview_clip(sheet_path, plan["clips"][idx], target_dur, seg_out)

        edited_segments.append(seg_out)
        seg_durations.append(target_dur)

    raw_merged = os.path.join(norm_dir, "merged_no_subs.mp4")
    if len(edited_segments) > 1 and xfade_dur > 0.0:
        inputs = []
        for seg in edited_segments:
            inputs.extend(["-i", seg])
        transitions = ["dissolve", "smoothleft", "fadeblack", "wipeleft", "smoothright"]
        filters = []
        prev_label = "[0:v]"
        offset = seg_durations[0] - xfade_dur
        for i in range(1, len(edited_segments)):
            out_label = f"[v{i}]" if i < len(edited_segments) - 1 else "[vout]"
            tr = transitions[(i - 1) % len(transitions)]
            filters.append(f"{prev_label}[{i}:v]xfade=transition={tr}:duration={xfade_dur:.2f}:offset={max(0.1, offset):.3f}{out_label}")
            prev_label = out_label
            offset += seg_durations[i] - xfade_dur
        res_m = subprocess.run(
            [
                ffmpeg_exe, "-y", *inputs,
                "-filter_complex", ";".join(filters),
                "-map", "[vout]", "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
                raw_merged,
            ],
            capture_output=True,
            text=True,
        )
        if res_m.returncode != 0 or not os.path.exists(raw_merged):
            # Fallback safely to concat if any xfade filter issue occurs
            concat_txt = os.path.join(norm_dir, "concat.txt")
            with open(concat_txt, "w", encoding="utf-8") as f:
                for seg in edited_segments:
                    f.write(f"file '{os.path.abspath(seg).replace(chr(92), '/')}'\n")
            subprocess.run([ffmpeg_exe, "-y", "-f", "concat", "-safe", "0", "-i", concat_txt, "-c", "copy", raw_merged], capture_output=True, check=True)
    else:
        concat_txt = os.path.join(norm_dir, "concat.txt")
        with open(concat_txt, "w", encoding="utf-8") as f:
            for seg in edited_segments:
                f.write(f"file '{os.path.abspath(seg).replace(chr(92), '/')}'\n")
        subprocess.run([ffmpeg_exe, "-y", "-f", "concat", "-safe", "0", "-i", concat_txt, "-c", "copy", raw_merged], capture_output=True, check=True)

    ass_path = os.path.join(norm_dir, "captions.ass")
    write_kinetic_ass_subtitles(words, ass_path)

    # Escape ASS path cleanly for FFmpeg filter on Windows
    ass_escaped = os.path.abspath(ass_path).replace("\\", "/").replace(":", "\\:")
    os.makedirs(os.path.dirname(out_mp4), exist_ok=True)
    cmd_final = [
        ffmpeg_exe, "-y",
        "-i", raw_merged,
        "-i", mix_wav,
        "-vf", f"ass='{ass_escaped}'",
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart",
        "-shortest",
        out_mp4,
    ]
    res = subprocess.run(cmd_final, capture_output=True, text=True)
    if res.returncode != 0 or not os.path.exists(out_mp4):
        raise RuntimeError(f"FFmpeg final encode error: {(res.stderr or '')[-500:]}")

    # Generate quick 6-frame storyboard preview JPEG across full video duration
    preview_jpg = out_mp4.replace(".mp4", "_preview.jpg")
    total_dur = max(2.0, _probe_duration(ffmpeg_exe, out_mp4))
    step = max(0.5, total_dur / 6.2)
    subprocess.run(
        [ffmpeg_exe, "-y", "-i", out_mp4, "-vf", f"fps=1/{step:.2f},scale=270:480,tile=6x1", "-frames:v", "1", preview_jpg],
        capture_output=True,
    )

    size_mb = round(os.path.getsize(out_mp4) / (1024 * 1024), 2)
    return {
        "video_path": out_mp4,
        "preview_jpg": preview_jpg if os.path.exists(preview_jpg) else None,
        "size_mb": size_mb,
        "used_flow_clips": used_flow_clips,
        "total_clips": len(beat_spans),
    }
