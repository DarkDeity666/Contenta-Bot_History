"""
Pixel Sheet Generator - Creates Retro 16-Bit Pixel-Art Character Reference Sheets
Uses Gemini Imagen / Flash-Image when available (0 Flow credits spent!) and snaps output
to a crisp pixel-art grid + 32-color retro palette. Includes clean procedural pixel-sprite
fallback when offline.
"""

import io
import os
import hashlib
from typing import Tuple
from PIL import Image, ImageDraw
from config import GEMINI_API_KEY


def quantize_to_retro_pixel_art(img: Image.Image, grid_size: int = 360, out_size: int = 1024, colors: int = 96) -> Image.Image:
    """Preserves rich HD-2D / 3D retro pixel lighting & detail without muddy AI blur."""
    rgb = img.convert("RGB")
    small = rgb.resize((grid_size, grid_size), Image.Resampling.LANCZOS)
    pal = small.quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    crisp = pal.convert("RGB").resize((out_size, out_size), Image.Resampling.NEAREST)
    return crisp


def _procedural_pixel_sheet(prompt: str, out_path: str) -> str:
    """Deterministic crisp 16-bit fallback sprite sheet (front, 3/4, side + 4 expressions)."""
    h = int(hashlib.md5(prompt.encode("utf-8")).hexdigest()[:6], 16)
    g = 128
    canvas = Image.new("RGB", (g, g), (30, 34, 48))
    dr = ImageDraw.Draw(canvas)

    # Grid panel dividers
    dr.rectangle([2, 2, g - 3, g - 3], outline=(72, 82, 110))
    dr.line([0, 68, g, 68], fill=(72, 82, 110))

    skin = (232, 186, 146)
    tunic = (176 + (h % 60), 48 + ((h >> 4) % 80), 48 + ((h >> 8) % 90))
    trim = (235, 198, 78)
    ink = (20, 16, 28)

    # Top row: 3 full-body turnaround views (Front, 3/4, Side)
    for idx, cx in enumerate([22, 64, 106]):
        # Hair / crown / helm
        dr.rectangle([cx - 6, 12, cx + 6, 17], fill=trim, outline=ink)
        # Head
        dr.rectangle([cx - 5, 17, cx + 5, 27], fill=skin, outline=ink)
        if idx == 0:
            dr.point([(cx - 2, 21), (cx + 2, 21)], fill=ink)
        elif idx == 1:
            dr.point([(cx - 1, 21), (cx + 3, 21)], fill=ink)
        else:
            dr.point([(cx + 3, 21)], fill=ink)
        # Torso + sash
        dr.rectangle([cx - 6, 28, cx + 6, 46], fill=tunic, outline=ink)
        dr.line([cx - 5, 36, cx + 5, 36], fill=trim)
        # Legs
        dr.line([cx - 3, 47, cx - 3, 59], fill=ink, width=2)
        dr.line([cx + 3, 47, cx + 3, 59], fill=ink, width=2)

    # Bottom row: 4 expression portrait boxes (Determined, Shocked, Angry, Worried)
    exprs = ["stern", "shock", "angry", "fear"]
    for idx, expr in enumerate(exprs):
        bx = 16 + idx * 32
        by = 96
        dr.rectangle([bx - 12, by - 16, bx + 12, by + 16], fill=(42, 48, 66), outline=(105, 118, 150))
        dr.rectangle([bx - 7, by - 9, bx + 7, by + 7], fill=skin, outline=ink)
        dr.rectangle([bx - 8, by - 13, bx + 8, by - 9], fill=trim, outline=ink)
        if expr == "shock":
            dr.rectangle([bx - 4, by - 4, bx - 2, by - 2], fill=(255, 255, 255))
            dr.rectangle([bx + 2, by - 4, bx + 4, by - 2], fill=(255, 255, 255))
            dr.rectangle([bx - 2, by + 1, bx + 2, by + 4], fill=(120, 24, 32))
        elif expr == "angry":
            dr.line([bx - 5, by - 5, bx - 1, by - 3], fill=ink)
            dr.line([bx + 5, by - 5, bx + 1, by - 3], fill=ink)
            dr.line([bx - 3, by + 2, bx + 3, by + 2], fill=(245, 245, 245))
        elif expr == "fear":
            dr.point([(bx - 3, by - 3), (bx + 3, by - 3)], fill=ink)
            dr.line([bx - 3, by + 2, bx + 3, by + 3], fill=ink)
        else:
            dr.point([(bx - 3, by - 3), (bx + 3, by - 3)], fill=ink)
            dr.line([bx - 3, by + 2, bx + 3, by + 2], fill=ink)

    up = canvas.resize((1024, 1024), Image.Resampling.NEAREST)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    up.save(out_path, "PNG")
    return out_path


def generate_character_sheet(prompt: str, out_path: str) -> Tuple[str, str]:
    """
    Fallback Character Sheet generator when Flow Nano Banana 2.1 isn't used.
    Calls Gemini Image API only if a valid AIza... Developer key is configured; otherwise writes
    a crisp procedural retro 3D-shaded placeholder for offline testing.
    """
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    if GEMINI_API_KEY and GEMINI_API_KEY.startswith("AIza"):
        try:
            from google import genai
            client = genai.Client(api_key=GEMINI_API_KEY)
            resp = client.models.generate_content(
                model="gemini-2.5-flash-image",
                contents=prompt,
            )
            for cand in getattr(resp, "candidates", []) or []:
                for part in getattr(cand.content, "parts", []) or []:
                    inline = getattr(part, "inline_data", None)
                    if inline and getattr(inline, "data", None):
                        img = Image.open(io.BytesIO(inline.data)).convert("RGB")
                        img.save(out_path, "PNG")
                        return out_path, "gemini-2.5-flash-image"
        except Exception as e:
            print(f"[!] Gemini image generation unavailable ({e}), using procedural placeholder.")

    _procedural_pixel_sheet(prompt, out_path)
    return out_path, "procedural-fallback"
