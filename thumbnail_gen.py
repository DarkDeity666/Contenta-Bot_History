"""
Local Video Vision Analyzer & YouTube Thumbnail Generator
Uses PyAV + NumPy + SciPy edge/contrast/color saliency scoring to pick the sharpest,
most dramatic character-action frame directly from any merged video, applies subtle
cinematic enhancement + bold high-CTR Shorts typography, and saves under 2 MB JPEG.
"""

import os
import re
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import av
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFont
from scipy import ndimage


def _load_bold_font(size: int) -> ImageFont.FreeTypeFont:
    for cand in (
        r"C:\Windows\Fonts\impact.ttf",
        r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\calibrib.ttf",
    ):
        if os.path.exists(cand):
            try:
                return ImageFont.truetype(cand, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def _score_frame_visual_interest(rgb: np.ndarray) -> float:
    """
    Scores a frame on sharpness (Sobel edge energy in center ROI), dynamic range,
    color richness, and proper exposure (avoiding black fade-ins / blown highlights).
    """
    h, w, _ = rgb.shape
    roi = rgb[int(h * 0.18):int(h * 0.80), int(w * 0.12):int(w * 0.88), :]
    arr = roi.astype(np.float32)
    luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]

    mean_l = float(np.mean(luma))
    if mean_l < 16.0 or mean_l > 238.0:
        return 0.1

    contrast = float(np.std(luma))
    gx = ndimage.sobel(luma, axis=1)
    gy = ndimage.sobel(luma, axis=0)
    sharpness = float(np.mean(np.hypot(gx, gy)))

    # Color vibrancy (max-min channel spread per pixel)
    chroma = float(np.mean(np.max(arr, axis=2) - np.min(arr, axis=2)))
    # Midtone comfort bonus peaking around mean brightness ~85-150
    exposure_bonus = 1.0 - min(0.65, abs(mean_l - 115.0) / 170.0)
    return (sharpness * 1.4 + contrast * 1.1 + chroma * 0.7) * exposure_bonus


def extract_ranked_keyframes(video_path: str, sample_count: int = 12) -> List[Tuple[float, float, Image.Image]]:
    """Decodes evenly spaced candidate frames from video_path via PyAV and ranks by saliency score."""
    scored: List[Tuple[float, float, Image.Image]] = []
    try:
        with av.open(video_path) as container:
            stream = next((s for s in container.streams if s.type == "video"), None)
            if stream is None:
                raise RuntimeError("No video stream found")

            dur = 0.0
            if container.duration and container.duration > 0:
                dur = float(container.duration) / 1_000_000.0
            elif stream.duration and stream.time_base:
                dur = float(stream.duration * stream.time_base)
            dur = max(2.0, dur)

            start_t = dur * 0.12
            end_t = dur * 0.88
            targets = np.linspace(start_t, max(start_t + 0.4, end_t), max(3, sample_count))
            for ts in targets:
                try:
                    pts = int(ts / float(stream.time_base))
                    container.seek(pts, stream=stream, any_frame=False, backward=True)
                    frame = next(container.decode(video=0))
                    im = frame.to_image().convert("RGB")
                    # Downscale copy quickly for fast scoring
                    small = np.asarray(im.resize((270, 480), Image.Resampling.BILINEAR))
                    sc = _score_frame_visual_interest(small)
                    scored.append((sc, float(ts), im))
                except Exception:
                    continue
    except Exception:
        scored = []

    if not scored:
        # FFmpeg single-frame fallback
        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
        tmp_png = str(Path(video_path).with_suffix(".tmp_frame.png"))
        subprocess.run([ffmpeg_exe, "-y", "-ss", "1.5", "-i", video_path, "-frames:v", "1", tmp_png], capture_output=True)
        if os.path.exists(tmp_png):
            with Image.open(tmp_png) as im_f:
                scored.append((1.0, 1.5, im_f.convert("RGB").copy()))
            try:
                os.remove(tmp_png)
            except OSError:
                pass

    scored.sort(key=lambda x: x[0], reverse=True)
    return scored


def _extract_thumbnail_hook(headline: str) -> List[str]:
    """Formats a crisp 2-line punchy uppercase thumbnail hook (subject line + gold question hook)."""
    clean_raw = re.sub(r"#shorts\b", "", headline or "", flags=re.I).strip()
    if "..." in clean_raw:
        parts = [p.strip() for p in clean_raw.split("...") if p.strip()]
        if len(parts) >= 2:
            subj = re.sub(r"[^a-zA-Z0-9\s'-]", " ", parts[0]).upper()
            stop_top = {"THE", "A", "AN", "IN", "ON", "AT", "TO", "FOR", "OF", "WITH", "WHY", "HOW", "DID", "ONE"}
            subj_words = [w for w in subj.split() if w not in stop_top][:3]
            if len(subj_words) < 2:
                subj_words = subj.split()[:3]
            q_part = re.sub(r"[^a-zA-Z0-9\s?!'-]", " ", parts[-1]).upper()
            q_part = re.sub(r"\bWAIT\b\s*", "", q_part).strip()
            q_words = q_part.split()[:4]
            top_ln = " ".join(subj_words) if subj_words else "TRUE HISTORY"
            bot_ln = " ".join(q_words) if q_words else "WHAT HAPPENED NEXT?"
            if "?" in clean_raw and not bot_ln.endswith("?"):
                bot_ln = bot_ln.rstrip(".,!") + "?"
            return [top_ln, bot_ln]

    raw = re.sub(r"[^a-zA-Z0-9\s?!'-]", " ", clean_raw)
    raw = re.sub(r"\s+", " ", raw).strip()
    if not raw:
        return ["WHAT REALLY", "HAPPENED?"]

    words = raw.upper().split()
    if len(words) > 6:
        words = words[:6]
        if "?" in raw and not words[-1].endswith("?"):
            words[-1] = words[-1].rstrip(".,!") + "?"
    if len(words) <= 2:
        return [" ".join(words)]
    mid = max(1, len(words) // 2)
    return [" ".join(words[:mid]), " ".join(words[mid:])]


def generate_thumbnail_from_video(
    video_path: str,
    out_jpg: str,
    headline: str = "",
    variant: int = 0,
    draw_text: bool = True,
    badge_png: str = "",
    logo_position: str = "bottom_right",
    logo_margin_x: int = 67,
    logo_margin_y: int = 86,
) -> Dict[str, Any]:
    """
    Selects the sharpest dramatic frame from video_path via local saliency scoring,
    applies subtle contrast/color boost + optional Channel Logo cover + bold top headline,
    and writes a crisp YouTube-ready JPEG (< 2 MB).
    """
    if not os.path.exists(video_path):
        raise FileNotFoundError(f"Video not found for thumbnail: {video_path}")

    ranked = extract_ranked_keyframes(video_path, sample_count=12)
    if not ranked:
        raise RuntimeError(f"Could not decode any frames from {video_path}")

    idx = int(variant) % min(len(ranked), 6)
    score, ts, base_im = ranked[idx]

    im = base_im.convert("RGB")
    if im.size != (1080, 1920):
        im = im.resize((1080, 1920), Image.Resampling.LANCZOS)

    im = ImageEnhance.Contrast(im).enhance(1.16)
    im = ImageEnhance.Color(im).enhance(1.14)
    im = ImageEnhance.Sharpness(im).enhance(1.22)

    # Stamp opaque Channel Logo over Gemini corner cleanly on clean un-captioned frames
    if badge_png and os.path.exists(badge_png) and logo_position != "none":
        with Image.open(badge_png) as b_im:
            badge = b_im.convert("RGBA")
            bw, bh = badge.size
            mx = max(0, min(400, int(logo_margin_x)))
            my = max(0, min(600, int(logo_margin_y)))
            pos = {
                "bottom_right": (1080 - bw - mx, 1920 - bh - my),
                "bottom_left": (mx, 1920 - bh - my),
                "top_right": (1080 - bw - mx, my),
                "top_left": (mx, my),
            }.get(logo_position, (1080 - bw - mx, 1920 - bh - my))
            base_rgba = im.convert("RGBA")
            base_rgba.paste(badge, pos, badge)
            im = base_rgba.convert("RGB")

    if draw_text and (headline or "").strip():
        # Sleek cinematic dark top banner + gold accent bar + dramatic border vignette
        overlay = Image.new("RGBA", im.size, (0, 0, 0, 0))
        od = ImageDraw.Draw(overlay)
        scrim_h = 430
        for y in range(scrim_h):
            alpha = int(205 * ((1.0 - y / scrim_h) ** 1.35))
            od.line([(0, y), (1080, y)], fill=(8, 10, 18, alpha))
        # Subtle bottom edge vignette so frame pops like a YouTube poster
        for y in range(1650, 1920):
            alpha = int(140 * (((y - 1650) / 270.0) ** 1.3))
            od.line([(0, y), (1080, y)], fill=(8, 10, 18, alpha))
        im = Image.alpha_composite(im.convert("RGBA"), overlay).convert("RGB")

        clean_lbl = re.sub(r"#shorts\b", "", (headline or "").strip(), flags=re.I).strip()
        words = clean_lbl.upper().split()
        if len(words) <= 2:
            lines = [" ".join(words)]
        elif len(words) <= 5:
            mid = len(words) // 2
            lines = [" ".join(words[:mid]), " ".join(words[mid:])]
        else:
            lines = [" ".join(words[:3]), " ".join(words[3:6])]

        dr = ImageDraw.Draw(im)
        font_sz = 104 if max(len(ln) for ln in lines) <= 13 else 84
        font = _load_bold_font(font_sz)

        y_cursor = 84
        for li, text_line in enumerate(lines):
            bbox = dr.textbbox((0, 0), text_line, font=font, stroke_width=8)
            tw = bbox[2] - bbox[0]
            th = bbox[3] - bbox[1]
            tx = max(36, (1080 - tw) // 2)
            fill_col = (250, 204, 21) if (li == len(lines) - 1) else (255, 255, 255)
            dr.text(
                (tx, y_cursor),
                text_line,
                font=font,
                fill=fill_col,
                stroke_width=8,
                stroke_fill=(8, 10, 16),
            )
            y_cursor += th + 22

    os.makedirs(os.path.dirname(os.path.abspath(out_jpg)), exist_ok=True)
    im.save(out_jpg, "JPEG", quality=92, optimize=True)
    return {
        "thumbnail_path": out_jpg,
        "selected_timestamp": round(ts, 2),
        "saliency_score": round(score, 2),
        "variant": idx,
        "size_kb": round(os.path.getsize(out_jpg) / 1024, 1),
    }
