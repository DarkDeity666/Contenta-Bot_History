"""
Video Editor - Automated FFmpeg Editor for Retro Pixel-Art Shorts
Takes Flow.google.com generated clips (or zero-credit local pixel-art motion previews),
auto-cuts & time-syncs each clip to exact Whisper spoken beats, preserves crisp 16-bit
pixel edges, burns kinetic word-highlighted captions, and masters final 1080x1920 MP4s.
"""

import os
import re
import subprocess
from typing import Any, Dict, List, Optional, Tuple
import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

from config import VIDEO_FPS, VIDEO_HEIGHT, VIDEO_WIDTH


def extract_part_sort_key(filename: str) -> Tuple[int, int, str]:
    """
    Sorts clip filenames reliably in logical Part / Scene order:
    'Part 1.mp4', 'Part 2.mp4', ..., 'Part 10.mp4', 'video.mp4', 'video (1).mp4', 'clip_01.mp4'.
    """
    base = os.path.splitext(os.path.basename(filename))[0].strip()
    low = base.lower()
    # Explicit part/scene/clip number or leading digits: "Part 1", "part_02", "Scene-3", "01 intro"
    m = re.search(r"(?:part|scene|clip|ep|pt)[\s._-]*(\d+)", low)
    if m:
        return (0, int(m.group(1)), low)
    # Leading number: "1.mp4", "02_scene.mp4"
    m_lead = re.match(r"^(\d+)(?:\D|$)", low)
    if m_lead:
        return (0, int(m_lead.group(1)), low)
    # Flow browser duplicate suffix: "video.mp4" -> 0, "video (1).mp4" -> 1
    m_dup = re.match(r"^(.*?)\s*\((\d+)\)$", low)
    if m_dup:
        return (1, int(m_dup.group(2)), m_dup.group(1).strip())
    # Any trailing number fallback: "clip2.mp4"
    m_tail = re.search(r"(\d+)$", low)
    if m_tail:
        return (2, int(m_tail.group(1)), low)
    return (1, 0, low)


def prepare_opaque_logo_badge(
    logo_path: str,
    out_png: str,
    size: int = 210,
    shape: str = "clean",
) -> str:
    """
    Renders an opaque rounded-corner dark tile containing the ring-free channel logo.
    Opaque backing guarantees any underlying corner watermark (e.g. Gemini sparkle) is 100% hidden.
    """
    sz = max(72, min(420, int(size or 210)))
    ss = sz * 4
    mask_hi = Image.new("L", (ss, ss), 0)
    md = ImageDraw.Draw(mask_hi)
    radius_hi = ss // 2 if shape == "circle" else max(48, ss // 6)
    if shape == "circle":
        md.ellipse([0, 0, ss - 1, ss - 1], fill=255)
    else:
        md.rounded_rectangle([0, 0, ss - 1, ss - 1], radius=radius_hi, fill=255)
    mask = mask_hi.resize((sz, sz), Image.Resampling.LANCZOS)

    canvas = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
    # Opaque deep obsidian card matching Lantern logo background so Gemini sparkle cannot show through
    card = Image.new("RGBA", (sz, sz), (12, 10, 8, 255))
    canvas.paste(card, (0, 0), mask)

    with Image.open(logo_path) as src:
        logo = src.convert("RGBA")
        side = min(logo.width, logo.height)
        left = (logo.width - side) // 2
        top = (logo.height - side) // 2
        logo_sq = logo.crop((left, top, left + side, top + side))
        logo_resized = logo_sq.resize((sz, sz), Image.Resampling.LANCZOS)
        canvas.paste(logo_resized, (0, 0), mask)

    os.makedirs(os.path.dirname(os.path.abspath(out_png)), exist_ok=True)
    canvas.save(out_png, "PNG")
    return out_png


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
            res_n = subprocess.run(cmd, capture_output=True, text=True)
        if res_n.returncode != 0 or not os.path.exists(seg):
            raise RuntimeError(f"FFmpeg clip normalize error on {os.path.basename(rc)}: {(res_n.stderr or '')[-350:]}")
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


def _probe_video_duration(ffmpeg_exe: str, path: str) -> float:
    """Probes exact video stream duration via PyAV (fallback to FFmpeg stderr duration)."""
    try:
        import av
        with av.open(path) as c:
            vs = c.streams.video[0]
            if vs.duration and vs.time_base:
                return float(vs.duration * vs.time_base)
            if c.duration and c.duration > 0:
                return float(c.duration) / 1_000_000.0
    except Exception:
        pass
    return _probe_duration(ffmpeg_exe, path)


def assemble_flow_clips_with_native_audio(
    clips_dir: str,
    spoken_script: str,
    out_mp4: str,
    align_fn=None,
    logo_path: Optional[str] = None,
    logo_position: str = "bottom_right",
    logo_size: int = 210,
    logo_margin_x: int = 67,
    logo_margin_y: int = 86,
    logo_shape: str = "clean",
) -> Dict[str, Any]:
    """
    Merges all Flow-generated 10s MP4 scenes seamlessly preserving 100% of spoken audio:
    - Zero head-trimming (preserves 0.000s start of every part)
    - Adds a subtle 0.14s freeze+silence bridge at joins so 0.28s visual dissolve crossfades cleanly
      without cutting or overlapping any spoken words
    - Extracts clean un-captioned keyframes for thumbnail generation
    - Overlays opaque Channel Logo badge over Gemini corner, burns Whisper captions, normalizes to -14.5 LUFS.
    """
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    norm_dir = os.path.join(clips_dir, "_edited_flow")
    os.makedirs(norm_dir, exist_ok=True)

    valid_exts = (".mp4", ".mov", ".mkv", ".webm")
    raw_names = sorted(
        [
            fn for fn in os.listdir(clips_dir)
            if os.path.isfile(os.path.join(clips_dir, fn))
            and fn.lower().endswith(valid_exts)
            and not fn.startswith(".")
            and os.path.getsize(os.path.join(clips_dir, fn)) > 20_000
        ],
        key=extract_part_sort_key,
    )
    raw_clips = [os.path.join(clips_dir, fn) for fn in raw_names]
    if not raw_clips:
        raise FileNotFoundError(f"No valid MP4/video clips found in {clips_dir}")

    n_clips = len(raw_clips)
    # Use matched head+tail pad equal to fade duration so Part N finishes 100% of its speech & motion
    # BEFORE the 0.26s dissolve begins, and Part N+1 starts 100% cleanly right after the dissolve!
    fade = 0.26 if n_clips > 1 else 0.0
    pad_each = fade

    norm_clips: List[str] = []
    durs: List[float] = []
    for idx, rc in enumerate(raw_clips):
        seg = os.path.join(norm_dir, f"norm_{idx + 1:02d}.mp4")
        pr = subprocess.run([ffmpeg_exe, "-i", rc], capture_output=True, text=True)
        has_audio = "Audio:" in (pr.stderr or "")
        src_v_dur = max(0.8, _probe_video_duration(ffmpeg_exe, rc))
        src_a_dur = src_v_dur
        try:
            import av
            with av.open(rc) as c_av:
                if c_av.streams.audio:
                    ast = c_av.streams.audio[0]
                    if ast.duration and ast.time_base:
                        src_a_dur = max(0.5, float(ast.duration * ast.time_base))
        except Exception:
            pass

        src_dur = max(src_v_dur, src_a_dur)
        has_prev = idx > 0 and n_clips > 1
        has_next = idx < n_clips - 1 and n_clips > 1

        vf_parts = [
            f"scale={VIDEO_WIDTH}:{VIDEO_HEIGHT}:force_original_aspect_ratio=increase:flags=lanczos",
            f"crop={VIDEO_WIDTH}:{VIDEO_HEIGHT}",
            "unsharp=5:5:0.75:5:5:0.0",
            f"fps={VIDEO_FPS}",
            "format=yuv420p",
            "settb=1/90000",
        ]
        tpad_args = []
        if has_prev:
            tpad_args.append(f"start_mode=clone:start_duration={pad_each:.3f}")
        if has_next:
            tail_ext = max(0.0, src_dur - src_v_dur) + pad_each
            tpad_args.append(f"stop_mode=clone:stop_duration={tail_ext:.3f}")
        elif src_dur > src_v_dur + 0.02:
            tpad_args.append(f"stop_mode=clone:stop_duration={(src_dur - src_v_dur):.3f}")
        if tpad_args:
            vf_parts.append("tpad=" + ":".join(tpad_args))
        vf = ",".join(vf_parts)

        target_dur = src_dur + (pad_each if has_prev else 0.0) + (pad_each if has_next else 0.0)

        if has_audio:
            af_parts = [
                "aresample=48000",
                "aformat=sample_fmts=fltp:channel_layouts=stereo",
                "afade=t=in:st=0:d=0.015",
            ]
            # Tiny 15ms de-click fade only at very end of real audio (never cutting words!)
            fade_out_st = max(0.05, src_a_dur - 0.015)
            af_parts.append(f"afade=t=out:st={fade_out_st:.3f}:d=0.015")
            if has_prev:
                delay_ms = int(round(pad_each * 1000))
                af_parts.append(f"adelay={delay_ms}|{delay_ms}")
            af_parts.append("apad")
            cmd = [
                ffmpeg_exe, "-y", "-i", rc,
                "-vf", vf,
                "-af", ",".join(af_parts),
                "-t", f"{target_dur:.3f}",
                "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k", seg,
            ]
        else:
            cmd = [
                ffmpeg_exe, "-y", "-i", rc,
                "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
                "-vf", vf,
                "-t", f"{target_dur:.3f}",
                "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k", seg,
            ]
        res_n = subprocess.run(cmd, capture_output=True, text=True)
        if res_n.returncode != 0 or not os.path.exists(seg):
            raise RuntimeError(f"FFmpeg clip normalize error on {os.path.basename(rc)}: {(res_n.stderr or '')[-350:]}")
        norm_clips.append(seg)
        durs.append(max(1.0, _probe_video_duration(ffmpeg_exe, seg)))

    merged_no_subs = os.path.join(norm_dir, "merged_flow_audio.mp4")
    if len(norm_clips) > 1:
        inputs = []
        for s in norm_clips:
            inputs.extend(["-i", s])
        v_filters, a_filters = [], []
        prev_v, prev_a = "[0:v]", "[0:a]"
        offset = durs[0] - fade
        for i in range(1, len(norm_clips)):
            ov = f"[v{i}]" if i < len(norm_clips) - 1 else "[vout]"
            oa = f"[a{i}]" if i < len(norm_clips) - 1 else "[aout]"
            v_filters.append(f"{prev_v}[{i}:v]xfade=transition=dissolve:duration={fade:.2f}:offset={max(0.1, offset):.3f}{ov}")
            a_filters.append(f"{prev_a}[{i}:a]acrossfade=d={fade:.2f}:c1=tri:c2=tri{oa}")
            prev_v, prev_a = ov, oa
            offset += durs[i] - fade
        fc = ";".join(v_filters + a_filters)
        r_m = subprocess.run(
            [
                ffmpeg_exe, "-y", *inputs, "-filter_complex", fc,
                "-map", "[vout]", "-map", "[aout]",
                "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k", merged_no_subs,
            ],
            capture_output=True, text=True,
        )
        if r_m.returncode != 0 or not os.path.exists(merged_no_subs):
            print(f"[!] xfade merge fallback to concat: {(r_m.stderr or '')[-300:]}")
            concat_txt = os.path.join(norm_dir, "concat.txt")
            with open(concat_txt, "w", encoding="utf-8") as f:
                for s in norm_clips:
                    f.write(f"file '{os.path.abspath(s).replace(chr(92), '/')}'\n")
            subprocess.run([ffmpeg_exe, "-y", "-f", "concat", "-safe", "0", "-i", concat_txt, "-c", "copy", merged_no_subs], capture_output=True, check=True)
    else:
        import shutil
        shutil.copy2(norm_clips[0], merged_no_subs)

    # Extract merged Flow audio for Whisper caption sync + normalize output audio
    merged_wav = os.path.join(norm_dir, "flow_merged.wav")
    subprocess.run([ffmpeg_exe, "-y", "-i", merged_no_subs, "-ac", "1", "-ar", "16000", merged_wav], capture_output=True, check=True)

    words = align_fn(merged_wav, spoken_script) if align_fn else []
    os.makedirs(os.path.dirname(out_mp4), exist_ok=True)

    ass_filter = ""
    if words:
        ass_path = os.path.join(norm_dir, "captions.ass")
        write_kinetic_ass_subtitles(words, ass_path)
        ass_esc = os.path.abspath(ass_path).replace("\\", "/").replace(":", "\\:")
        ass_filter = f"ass='{ass_esc}'"

    use_logo = bool(logo_path and os.path.exists(logo_path) and logo_position != "none")
    badge_png = ""
    cmd_final = [ffmpeg_exe, "-y", "-i", merged_no_subs]

    if use_logo:
        badge_png = os.path.join(norm_dir, "channel_badge.png")
        prepare_opaque_logo_badge(logo_path, badge_png, size=logo_size, shape=logo_shape)
        mx = max(0, min(400, int(logo_margin_x)))
        my = max(0, min(600, int(logo_margin_y)))
        pos_expr = {
            "bottom_right": f"W-w-{mx}:H-h-{my}",
            "bottom_left": f"{mx}:H-h-{my}",
            "top_right": f"W-w-{mx}:{my}",
            "top_left": f"{mx}:{my}",
        }.get(logo_position, f"W-w-{mx}:H-h-{my}")

        cmd_final.extend(["-i", badge_png])
        if ass_filter:
            fc_final = f"[0:v]{ass_filter}[subv];[subv][1:v]overlay={pos_expr}:format=auto[outv]"
        else:
            fc_final = f"[0:v][1:v]overlay={pos_expr}:format=auto[outv]"
        cmd_final.extend(["-filter_complex", fc_final, "-map", "[outv]", "-map", "0:a"])
    elif ass_filter:
        cmd_final.extend(["-vf", ass_filter])

    cmd_final.extend([
        "-af", "loudnorm=I=-14.5:TP=-1.2:LRA=11",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out_mp4,
    ])
    res = subprocess.run(cmd_final, capture_output=True, text=True)
    if res.returncode != 0 or not os.path.exists(out_mp4):
        raise RuntimeError(f"FFmpeg final merge error: {(res.stderr or '')[-500:]}")

    final_dur = round(_probe_duration(ffmpeg_exe, out_mp4), 2)
    preview_jpg = out_mp4.replace(".mp4", "_preview.jpg")
    step = max(0.5, max(2.0, final_dur) / 6.2)
    subprocess.run([ffmpeg_exe, "-y", "-i", out_mp4, "-vf", f"fps=1/{step:.2f},scale=270:480,tile=6x1", "-frames:v", "1", preview_jpg], capture_output=True)

    return {
        "video_path": out_mp4,
        "clean_thumb_source": merged_no_subs,
        "badge_png": badge_png if use_logo and os.path.exists(badge_png) else "",
        "logo_position": logo_position,
        "logo_margin_x": logo_margin_x,
        "logo_margin_y": logo_margin_y,
        "preview_jpg": preview_jpg if os.path.exists(preview_jpg) else None,
        "duration": final_dur,
        "size_mb": round(os.path.getsize(out_mp4) / (1024 * 1024), 2),
        "used_flow_clips": len(norm_clips),
        "total_clips": len(norm_clips),
        "ordered_files": raw_names,
        "transcript_text": " ".join(w["word"] for w in words if w.get("word")),
    }
