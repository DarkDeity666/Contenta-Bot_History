"""
Blender 4.2 3D Toon World & Character Stage Animator (Polished Show-Don't-Tell Edition)
Implements claude-animated-shorts SKILL.md, STYLE_BIBLE.md, & measured reports:
- True 3D architectural relief (stone plinths, recessed shuttered windows, flower boxes, arched doors, sidewalks, curbs, overhanging roofs)
- Clean seamless wall materials (zero cube UV door-stretching artifacts!)
- Beat-by-beat Show-Don't-Tell 3D props & sets driven directly by script narration & visual_cues:
  * Weimar Hyperinflation: wheelbarrow of cash, scattered banknotes, "BROT: 1,000,000 RM" bakery stall
  * Night Rally Theater: night-blue sky shift, glowing 3D searchlight spotlight cones, grand columned stage, banners
  * Rewritten Schoolbooks & Youth: outdoor book table with red-stamped history books & youth cast
  * Volksempfaenger Living Room: Persian rug, armchair, framed painting, bookshelves, curtained moonlit window, standing lamp, detailed radio, family
  * Bank $1 / Pepsi Navy / Caligula Ocean / General keyword-driven 3D props (Vault, Columns, Submarines, Cash, Scrolls)
- 16 refined facial expressions + dynamic beat emotions + multi-shape Whisper lip-sync + 4-frame half/shut blinks + expressive gestures
- Screen-space Compositor Ink (Normal + Mist Sobel, NOINK CryptomatteV2 mask) + Mist haze + FOG_GLOW bloom + Storybook grade + vignette
"""

import os
import re
import math
import random
import subprocess
from typing import Dict, Any, List, Tuple
from PIL import Image, ImageDraw, ImageFont
from config import BASE_DIR, OUTPUT_DIR, ASSETS_DIR
import toon_cast
import topic_scenes

BLENDER_EXE = r"C:\Program Files\Blender Foundation\Blender 4.2\blender.exe"


def _make_blob_tex(path: str):
    if os.path.exists(path):
        return
    S = 128
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    px = im.load()
    for y in range(S):
        for x in range(S):
            r = math.hypot(x - 63.5, y - 63.5) / 63.5
            a = 0 if r >= 1.0 else int(170 * ((1.0 - r) ** 2.2))
            px[x, y] = (22, 18, 34, a)
    im.save(path)


def _draw_sign_png(path: str, bg_col: Tuple[int, int, int], border_col: Tuple[int, int, int], lines: List[Tuple[str, Tuple[int, int, int], int]]):
    """Generates crisp unlit painted story signage (never washed out by side lighting)."""
    W, H = 512, 256
    im = Image.new("RGBA", (W, H), bg_col + (255,))
    d = ImageDraw.Draw(im, "RGBA")
    d.rounded_rectangle([8, 8, W - 8, H - 8], radius=16, outline=border_col + (255,), width=10)
    try:
        font_path = r"C:\Windows\Fonts\impact.ttf"
        if not os.path.exists(font_path):
            font_path = r"C:\Windows\Fonts\arialbd.ttf"
    except Exception:
        font_path = None

    y_cur = 34
    for text, tcol, sz in lines:
        try:
            fnt = ImageFont.truetype(font_path, sz) if font_path and os.path.exists(font_path) else ImageFont.load_default()
        except Exception:
            fnt = ImageFont.load_default()
        bbox = d.textbbox((0, 0), text, font=fnt)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        d.text(((W - tw) // 2, y_cur), text, fill=tcol + (255,), font=fnt)
        y_cur += th + 18
    im.save(path)


def generate_painted_textures(tex_dir: str) -> Dict[str, str]:
    """Generates seamless painted HD textures + crisp story signs & FX cards."""
    os.makedirs(tex_dir, exist_ok=True)
    paths = {}
    rng = random.Random(42)

    # 1. CobbleHD (organic granite setts)
    cob_path = os.path.join(tex_dir, "cobble_hd_v3.png")
    if not os.path.exists(cob_path):
        S = 1024
        im = Image.new("RGBA", (S, S), (134, 121, 103, 255))
        d = ImageDraw.Draw(im, "RGBA")
        cols = [(196, 182, 160), (184, 170, 147), (205, 193, 171), (175, 159, 136), (199, 186, 163), (189, 177, 155)]
        rows = 20
        rh = S // rows
        for r in range(rows):
            x = rng.randint(-20, 20)
            y0 = r * rh
            while x < S + 80:
                w = rng.randint(44, 68)
                base = rng.choice(cols)
                jit = rng.randint(-10, 10)
                col = tuple(max(40, min(240, c + jit)) for c in base) + (255,)
                dy = rng.randint(-2, 2)
                for ox in (0, -S):
                    bx, by = x + ox + 3, y0 + 3 + dy
                    bw, bh = w - 6, rh - 6
                    d.rounded_rectangle([bx, by, bx + bw, by + bh], radius=10, fill=col)
                    d.line([(bx + 6, by + 2), (bx + bw - 6, by + 2)], fill=(255, 248, 232, 65), width=2)
                    d.line([(bx + 6, by + bh - 2), (bx + bw - 6, by + bh - 2)], fill=(70, 58, 45, 55), width=2)
                x += w
        for _ in range(140):
            px, py = rng.randint(0, S - 1), rng.randint(0, S - 1)
            pr = rng.randint(2, 4)
            pc = (95, 78, 58, 130) if rng.random() < 0.4 else (240, 228, 200, 170)
            d.ellipse([px - pr, py - pr, px + pr, py + pr], fill=pc)
        im.save(cob_path)
    paths["cobble"] = cob_path

    # 2. PlanksHD
    planks_path = os.path.join(tex_dir, "planks_hd_v2.png")
    if not os.path.exists(planks_path):
        S = 1024
        im = Image.new("RGBA", (S, S), (195, 144, 96, 255))
        d = ImageDraw.Draw(im, "RGBA")
        fills = [(201, 150, 105), (193, 142, 100), (209, 159, 110), (187, 137, 97), (198, 148, 102)]
        bh = S // 8
        for i in range(8):
            y0 = i * bh
            c = rng.choice(fills)
            v = rng.randint(-6, 6)
            col = tuple(max(40, min(245, ch + v)) for ch in c) + (255,)
            d.rectangle([0, y0, S, y0 + bh], fill=col)
            for _ in range(4):
                gy = y0 + rng.randint(12, bh - 12)
                d.line([(0, gy), (S, gy + rng.randint(-6, 6))], fill=(120, 74, 38, 45), width=2)
            d.rectangle([0, y0 + 4, S, y0 + 8], fill=(255, 232, 200, 45))
            d.rectangle([0, y0, S, y0 + 5], fill=(74, 47, 28, 235))
            jx = rng.randint(120, S - 120)
            d.rectangle([jx, y0, jx + 5, y0 + bh], fill=(74, 47, 28, 235))
            for nx in (jx - 18, jx + 22):
                d.ellipse([nx - 4, y0 + bh // 2 - 4, nx + 4, y0 + bh // 2 + 4], fill=(58, 34, 18, 220))
        im.save(planks_path)
    paths["planks"] = planks_path

    # 3. Seamless Opaque Painterly Wall Materials (NO alpha blobs!)
    seamless_walls = {
        "wall_cream": (236, 218, 178),
        "wall_ochre": (216, 169, 95),
        "wall_terra": (196, 122, 92),
        "wall_sage":  (182, 198, 168),
    }
    for key, base_c in seamless_walls.items():
        wp = os.path.join(tex_dir, f"{key}_tile_v2.png")
        if not os.path.exists(wp):
            S = 512
            im = Image.new("RGB", (S, S), base_c)
            d = ImageDraw.Draw(im)
            # Subtle vertical plaster brush variation in solid blended RGB
            for bx in range(0, S, 16):
                jit = rng.randint(-6, 6)
                sc = tuple(max(30, min(245, c + jit)) for c in base_c)
                d.rectangle([bx, 0, bx + 15, S], fill=sc)
            for _ in range(28):
                px = rng.randint(0, S - 30)
                py = rng.randint(0, S - 30)
                jit = rng.randint(-8, 8)
                sc = tuple(max(30, min(245, c + jit)) for c in base_c)
                d.ellipse([px, py, px + rng.randint(18, 48), py + rng.randint(12, 32)], fill=sc)
            im.save(wp)
        paths[key] = wp

    # Seamless BrickHD tile
    brick_tile = os.path.join(tex_dir, "wall_brick_tile.png")
    if not os.path.exists(brick_tile):
        S = 512
        im = Image.new("RGBA", (S, S), (222, 206, 184, 255))
        d = ImageDraw.Draw(im, "RGBA")
        bw, bh = 64, 32
        for r_i, y in enumerate(range(0, S, bh)):
            off = (bw // 2) if r_i % 2 else 0
            for x in range(-bw, S + bw, bw):
                jit = rng.randint(-15, 15)
                bc = (max(80, min(230, 190 + jit)), max(40, min(140, 86 + jit // 2)), max(30, min(110, 62 + jit // 2)), 255)
                d.rectangle([x + off + 2, y + 2, x + off + bw - 3, y + bh - 3], fill=bc)
        im.save(brick_tile)
    paths["wall_brick"] = brick_tile

    # 4. Roof Tiles (Terracotta & Slate)
    for rkey, base_col in [("roof_terra", (202, 118, 92)), ("roof_slate", (102, 110, 128))]:
        rp = os.path.join(tex_dir, f"{rkey}_hd.png")
        if not os.path.exists(rp):
            S = 512
            im = Image.new("RGBA", (S, S), base_col + (255,))
            d = ImageDraw.Draw(im, "RGBA")
            row_h, tw = 32, 44
            for row in range(S // row_h):
                y = row * row_h
                off = (tw // 2) if row % 2 else 0
                for x in range(-tw, S + tw, tw):
                    v = rng.randint(-12, 12)
                    tc = tuple(max(30, min(245, c + v)) for c in base_col) + (255,)
                    d.rectangle([x + off, y, x + off + tw - 2, y + row_h - 3], fill=tc)
                    d.rectangle([x + off, y, x + off + 2, y + row_h], fill=(35, 24, 24, 60))
                d.rectangle([0, y + row_h - 6, S, y + row_h - 4], fill=(255, 240, 225, 48))
                d.rectangle([0, y + row_h - 4, S, y + row_h], fill=(35, 20, 24, 90))
            im.save(rp)
        paths[rkey] = rp

    # 5. Radio Face v3 (Bakelite + woven speaker cloth + glowing amber 1-station dial)
    rad_path = os.path.join(tex_dir, "radio_face_v3.png")
    if not os.path.exists(rad_path):
        S = 512
        im = Image.new("RGBA", (S, S), (72, 48, 36, 255))
        d = ImageDraw.Draw(im, "RGBA")
        d.rounded_rectangle([14, 14, S - 14, S - 14], radius=24, fill=(78, 52, 38, 255), outline=(28, 20, 18, 255), width=8)
        d.ellipse([106, 48, 406, 308], fill=(34, 25, 21, 255), outline=(218, 178, 102, 255), width=7)
        for x in range(134, 382, 22):
            d.line([(x, 66), (x, 290)], fill=(182, 142, 78, 210), width=5)
        for y in range(90, 274, 32):
            d.line([(124, y), (388, y)], fill=(140, 106, 58, 120), width=3)
        d.rounded_rectangle([96, 332, 416, 404], radius=12, fill=(255, 212, 96, 255), outline=(28, 20, 14, 255), width=5)
        for tx in range(122, 396, 22):
            d.line([(tx, 342), (tx, 358)], fill=(110, 62, 22, 190), width=3)
        # Single locked station marker
        d.line([(256, 336), (256, 400)], fill=(215, 36, 36, 255), width=7)
        d.ellipse([246, 362, 266, 382], fill=(215, 36, 36, 255))
        for kx in (148, 256, 364):
            d.ellipse([kx - 26, 424, kx + 26, 476], fill=(34, 28, 26, 255), outline=(210, 175, 110, 255), width=4)
            d.line([(kx, 450), (kx + 12, 434)], fill=(235, 220, 190, 255), width=4)
        im.save(rad_path)
    paths["radio_face"] = rad_path

    # 6. Parlor Wallpaper, Rug, Window Sky, Framed Painting
    wall_path = os.path.join(tex_dir, "parlor_wall.png")
    if not os.path.exists(wall_path):
        S = 512
        im = Image.new("RGBA", (S, S), (222, 198, 158, 255))
        d = ImageDraw.Draw(im, "RGBA")
        for x in range(0, S, 32):
            d.rectangle([x, 0, x + 14, S], fill=(208, 182, 140, 255))
        d.rectangle([0, int(S * 0.68), S, S], fill=(112, 74, 46, 255))
        d.rectangle([0, int(S * 0.66), S, int(S * 0.69)], fill=(78, 50, 30, 255))
        for px in range(16, S, 128):
            d.rectangle([px, int(S * 0.72), px + 96, S - 18], outline=(78, 50, 30, 255), width=4)
        im.save(wall_path)
    paths["parlor_wall"] = wall_path

    rug_path = os.path.join(tex_dir, "parlor_rug.png")
    if not os.path.exists(rug_path):
        S = 512
        im = Image.new("RGBA", (S, S), (146, 46, 48, 255))
        d = ImageDraw.Draw(im, "RGBA")
        d.rectangle([18, 18, S - 18, S - 18], outline=(218, 178, 96, 255), width=14)
        d.rectangle([48, 48, S - 48, S - 48], fill=(118, 34, 38, 255), outline=(232, 206, 150, 255), width=6)
        d.polygon([(256, 84), (420, 256), (256, 428), (92, 256)], fill=(68, 76, 114, 255), outline=(218, 178, 96, 255), width=6)
        d.ellipse([188, 188, 324, 324], fill=(212, 166, 86, 255), outline=(38, 24, 34, 255), width=5)
        im.save(rug_path)
    paths["parlor_rug"] = rug_path

    painting_path = os.path.join(tex_dir, "parlor_painting.png")
    if not os.path.exists(painting_path):
        W, H = 384, 288
        im = Image.new("RGBA", (W, H), (142, 188, 224, 255))
        d = ImageDraw.Draw(im, "RGBA")
        d.polygon([(0, 200), (110, 95), (220, 175), (310, 80), (W, 180), (W, H), (0, H)], fill=(86, 116, 152, 255))
        d.rectangle([0, 195, W, H], fill=(104, 156, 72, 255))
        d.ellipse([260, 35, 315, 90], fill=(255, 226, 130, 255))
        d.rectangle([0, 0, W - 1, H - 1], outline=(78, 48, 28, 255), width=18)
        im.save(painting_path)
    paths["parlor_painting"] = painting_path

    # 7. Crisp Painted Cash / Banknote sheet + Newspaper + Baked Signs
    cash_path = os.path.join(tex_dir, "cash_sheet.png")
    if not os.path.exists(cash_path):
        W, H = 256, 128
        im = Image.new("RGBA", (W, H), (132, 184, 128, 255))
        d = ImageDraw.Draw(im, "RGBA")
        d.rectangle([10, 10, W - 10, H - 10], outline=(48, 96, 52, 255), width=6)
        d.ellipse([88, 24, 168, 104], fill=(82, 146, 82, 255), outline=(36, 74, 38, 255), width=4)
        im.save(cash_path)
    paths["cash"] = cash_path

    # Signs (unlit painted story signs!)
    sign_bread = os.path.join(tex_dir, "sign_brot.png")
    if not os.path.exists(sign_bread):
        _draw_sign_png(sign_bread, (42, 34, 38), (226, 186, 110), [
            ("BACKEREI", (245, 232, 200), 42),
            ("BROT: 1,000,000 RM", (255, 110, 92), 46),
        ])
    paths["sign_brot"] = sign_bread

    sign_bank = os.path.join(tex_dir, "sign_bank.png")
    if not os.path.exists(sign_bank):
        _draw_sign_png(sign_bank, (238, 230, 210), (74, 58, 42), [
            ("NATIONAL BANK", (38, 32, 46), 48),
            ("FOR SALE: $1", (46, 148, 66), 56),
        ])
    paths["sign_bank"] = sign_bank

    sign_books = os.path.join(tex_dir, "sign_books.png")
    if not os.path.exists(sign_books):
        _draw_sign_png(sign_books, (186, 44, 44), (242, 228, 198), [
            ("NEW HISTORY", (255, 248, 232), 48),
            ("APPROVED TEXTS", (255, 218, 104), 40),
        ])
    paths["sign_books"] = sign_books

    sign_radio = os.path.join(tex_dir, "sign_radio.png")
    if not os.path.exists(sign_radio):
        _draw_sign_png(sign_radio, (44, 32, 28), (222, 178, 92), [
            ("VOLKSEMPFANGER", (255, 214, 102), 44),
            ("1 STATION LOCKED", (245, 110, 92), 42),
        ])
    paths["sign_radio"] = sign_radio

    # 8. Grass + Contact Blob + FX Sprites
    grass_path = os.path.join(tex_dir, "grass_hd.png")
    if not os.path.exists(grass_path):
        S = 512
        im = Image.new("RGBA", (S, S), (115, 178, 61, 255))
        d = ImageDraw.Draw(im, "RGBA")
        for _ in range(18):
            gx, gy = rng.randint(0, S), rng.randint(0, S)
            gr = rng.randint(50, 130)
            col = (140, 198, 80, 75) if rng.random() > 0.5 else (92, 154, 48, 75)
            d.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=col)
        for _ in range(25):
            fx, fy = rng.randint(0, S), rng.randint(0, S)
            d.ellipse([fx - 3, fy - 3, fx + 3, fy + 3], fill=rng.choice([(247, 243, 232, 255), (244, 210, 74, 255), (243, 169, 187, 255)]))
        im.save(grass_path)
    paths["grass"] = grass_path

    blob_path = os.path.join(tex_dir, "fx_blob.png")
    _make_blob_tex(blob_path)
    paths["blob"] = blob_path

    # Pre-baked smooth Vignette texture (eliminates 0.7s/frame CPU Blur in Blender compositor!)
    vig_path = os.path.join(tex_dir, "vig_1080x1920.png")
    if not os.path.exists(vig_path):
        from PIL import ImageFilter
        VW, VH = 270, 480
        v_mask = Image.new("L", (VW, VH), 0)
        ImageDraw.Draw(v_mask).ellipse([int(VW * 0.04), int(VH * 0.04), int(VW * 0.96), int(VH * 0.96)], fill=255)
        v_mask = v_mask.filter(ImageFilter.GaussianBlur(radius=46))
        out_v = Image.new("RGB", (VW, VH), (216, 212, 224))
        out_v.paste(Image.new("RGB", (VW, VH), (255, 255, 255)), mask=v_mask)
        out_v.resize((1080, 1920), Image.Resampling.BILINEAR).save(vig_path)
    paths["vignette"] = vig_path

    for fxk in ("burst", "wave", "shock", "note", "dollar", "question"):
        fp = os.path.join(tex_dir, f"fx_{fxk}.png")
        toon_cast.render_fx_card(fp, fxk)
        paths[f"fx_{fxk}"] = fp

    return paths


def prepare_cast_sprites(cast_dir: str, topic_type: str) -> Dict[str, Any]:
    """Generates rich emotional state + lip-sync + half/full blink sprite sheets for expressive acting."""
    os.makedirs(cast_dir, exist_ok=True)
    sprites: Dict[str, Any] = {}

    if topic_type == "hitler":
        sp_kw = dict(jacket="#52493f", pants="#34302a", hat="officer_cap", belt="#2b2620", tie="#26221e", facing=1, seed=3)
        c1_kw = dict(jacket="#3f6fb5", pants="#343a48", hat="fedora", vest="#2c4875", tie="#8e3b46", prop="newspaper", facing=-1, seed=7)
        c2_kw = dict(jacket="#8a5a3c", pants="#343a48", hat="cap", vest="#593a27", facing=1, seed=11)
        c3_kw = dict(jacket="#4a7558", pants="#343a48", hat="hair", glasses=True, moustache="#3a2a20", facing=-1, seed=14)
        mom_kw = dict(jacket="#8c4f5e", pants="#3a3038", hat="hair_bob", hair_col="#5a3b2a", facing=-1, seed=19)
        kid_kw = dict(jacket="#d9843b", pants="#395285", hat="cap", build="kid", prop="book", facing=1, seed=21)
    elif topic_type == "bank":
        sp_kw = dict(jacket="#2d4a78", pants="#242936", hat="tophat", vest="#1f3254", tie="#b83b3b", prop="dollar", facing=1, seed=5)
        c1_kw = dict(jacket="#4a3b52", pants="#242936", hat="hair", glasses=True, vest="#2e2433", tie="#3c5280", facing=-1, seed=9)
        c2_kw = dict(jacket="#627852", pants="#242936", hat="fedora", tie="#2e4a38", facing=1, seed=12)
        c3_kw = dict(jacket="#8c443a", pants="#242936", hat="hair", facing=-1, seed=16)
        mom_kw = dict(jacket="#6b5278", pants="#2d2638", hat="hair_bob", facing=-1, seed=19)
        kid_kw = dict(jacket="#e08938", pants="#344e80", hat="cap", build="kid", facing=1, seed=21)
    elif topic_type == "pepsi":
        sp_kw = dict(jacket="#2e5fa3", pants="#242936", hat="fedora", tie="#d64242", prop="cash_stack", facing=1, seed=4)
        c1_kw = dict(jacket="#5d6352", pants="#323630", hat="officer_cap", belt="#2b2620", facing=-1, seed=8)
        c2_kw = dict(jacket="#7a543c", pants="#343a48", hat="cap", facing=1, seed=11)
        c3_kw = dict(jacket="#4a7558", pants="#343a48", hat="hair", glasses=True, facing=-1, seed=14)
        mom_kw = dict(jacket="#7a4c6e", pants="#343038", hat="hair_bob", facing=-1, seed=19)
        kid_kw = dict(jacket="#d9843b", pants="#395285", hat="cap", build="kid", facing=1, seed=21)
    else:
        sp_kw = dict(jacket="#8c3b4a", pants="#343a48", hat="tophat", vest="#59222d", tie="#d4a441", prop="megaphone", facing=1, seed=2)
        c1_kw = dict(jacket="#3f6fb5", pants="#343a48", hat="fedora", tie="#8e3b46", facing=-1, seed=6)
        c2_kw = dict(jacket="#b5653f", pants="#343a48", hat="cap", vest="#7d4327", facing=1, seed=8)
        c3_kw = dict(jacket="#5d7a3a", pants="#343a48", hat="hair", glasses=True, facing=-1, seed=15)
        mom_kw = dict(jacket="#7a4c6e", pants="#343038", hat="hair_bob", facing=-1, seed=19)
        kid_kw = dict(jacket="#d9843b", pants="#395285", hat="cap", build="kid", facing=1, seed=21)

    # Lead Speaker: TWO steady pose banks (no 1-frame arm/head strobing!)
    lead_base_prop = sp_kw.get("prop") or "mic"
    lead_no_prop = {k: v for k, v in sp_kw.items() if k != "prop"}
    sprites["lead"] = {
        "closed":       toon_cast.render_character_card(os.path.join(cast_dir, "lead_closed.png"),       expr="stern", mouth_override="dash",       prop=lead_base_prop, **lead_no_prop),
        "talk_s":       toon_cast.render_character_card(os.path.join(cast_dir, "lead_talk_s.png"),       expr="stern", mouth_override="talk_small", prop=lead_base_prop, **lead_no_prop),
        "talk_o":       toon_cast.render_character_card(os.path.join(cast_dir, "lead_talk_o.png"),       expr="stern", mouth_override="talk_o",     prop=lead_base_prop, **lead_no_prop),
        "talk_w":       toon_cast.render_character_card(os.path.join(cast_dir, "lead_talk_w.png"),       expr="stern", mouth_override="talk_wide",  prop=lead_base_prop, **lead_no_prop),
        "half_blink":   toon_cast.render_character_card(os.path.join(cast_dir, "lead_hblink.png"),       expr="stern", half_blink=True, mouth_override="dash", prop=lead_base_prop, **lead_no_prop),
        "blink":        toon_cast.render_character_card(os.path.join(cast_dir, "lead_blink.png"),        expr="stern", blink=True,      mouth_override="dash", prop=lead_base_prop, **lead_no_prop),
        "rally_closed": toon_cast.render_character_card(os.path.join(cast_dir, "lead_rally_closed.png"), expr="shout", mouth_override="dash",       pose="fist_raise", head_tilt=-3.0, **lead_no_prop),
        "rally_s":      toon_cast.render_character_card(os.path.join(cast_dir, "lead_rally_s.png"),      expr="shout", mouth_override="talk_small", pose="fist_raise", head_tilt=-3.0, **lead_no_prop),
        "rally_o":      toon_cast.render_character_card(os.path.join(cast_dir, "lead_rally_o.png"),      expr="shout", mouth_override="talk_o",     pose="fist_raise", head_tilt=-3.0, **lead_no_prop),
        "rally_w":      toon_cast.render_character_card(os.path.join(cast_dir, "lead_rally_w.png"),      expr="shout", mouth_override="talk_shout", pose="fist_raise", head_tilt=-3.0, **lead_no_prop),
        "rally_hblink": toon_cast.render_character_card(os.path.join(cast_dir, "lead_rally_hblink.png"), expr="shout", half_blink=True, mouth_override="dash", pose="fist_raise", head_tilt=-3.0, **lead_no_prop),
        "rally_blink":  toon_cast.render_character_card(os.path.join(cast_dir, "lead_rally_blink.png"),  expr="shout", blink=True,      mouth_override="dash", pose="fist_raise", head_tilt=-3.0, **lead_no_prop),
        "scheming":     toon_cast.render_character_card(os.path.join(cast_dir, "lead_scheming.png"),     expr="scheming", pose="hand_on_hip", **lead_no_prop),
    }

    # Citizen 1 (Hook/Crisis/Crowd): switches dynamically across beats (shock -> pained/despair -> cheer -> dazed!)
    c1_noprop = {k: v for k, v in c1_kw.items() if k != "prop"}
    sprites["cit1"] = {
        "shock":      toon_cast.render_character_card(os.path.join(cast_dir, "cit1_shock.png"), expr="shock", **c1_kw),
        "nervous":    toon_cast.render_character_card(os.path.join(cast_dir, "cit1_nervous.png"), expr="nervous", pose="slump", **c1_noprop),
        "cheer":      toon_cast.render_character_card(os.path.join(cast_dir, "cit1_cheer.png"), expr="grin", wave=0.85, **c1_noprop),
        "skeptical":  toon_cast.render_character_card(os.path.join(cast_dir, "cit1_skep.png"), expr="skeptical", pose="thinking_chin", look=0.7, **c1_noprop),
        "dazed":      toon_cast.render_character_card(os.path.join(cast_dir, "cit1_dazed.png"), expr="dazed", head_tilt=5.0, **c1_noprop),
        "half_blink": toon_cast.render_character_card(os.path.join(cast_dir, "cit1_hblink.png"), expr="neutral", half_blink=True, **c1_noprop),
        "blink":      toon_cast.render_character_card(os.path.join(cast_dir, "cit1_blink.png"), expr="neutral", blink=True, **c1_noprop),
    }

    # Citizen 2 (Despair in inflation -> cheering in rally -> hypnotized in payoff)
    sprites["cit2"] = {
        "pained":     toon_cast.render_character_card(os.path.join(cast_dir, "cit2_pain.png"), expr="pained", pose="hands_wide", **c2_kw),
        "cheer":      toon_cast.render_character_card(os.path.join(cast_dir, "cit2_cheer.png"), expr="laugh", wave=0.9, **c2_kw),
        "blink":      toon_cast.render_character_card(os.path.join(cast_dir, "cit2_blink.png"), expr="smile", blink=True, wave=0.65, **c2_kw),
    }

    # Citizen 3 (Townsman: worried -> skeptical -> cheer -> dazed)
    sprites["cit3"] = {
        "nervous":    toon_cast.render_character_card(os.path.join(cast_dir, "cit3_nerv.png"), expr="nervous", mode="stroll", phase=0.25, **c3_kw),
        "cheer":      toon_cast.render_character_card(os.path.join(cast_dir, "cit3_cheer.png"), expr="grin", wave=0.75, **c3_kw),
        "blink":      toon_cast.render_character_card(os.path.join(cast_dir, "cit3_blink.png"), expr="neutral", blink=True, **c3_kw),
    }

    # Youth / Kid character (for schoolbooks beat & living room family!)
    sprites["kid"] = {
        "shock":      toon_cast.render_character_card(os.path.join(cast_dir, "kid_shock.png"), expr="shock", **kid_kw),
        "dazed":      toon_cast.render_character_card(os.path.join(cast_dir, "kid_dazed.png"), expr="dazed", head_tilt=-4.0, **{k: v for k, v in kid_kw.items() if k != "prop"}),
        "blink":      toon_cast.render_character_card(os.path.join(cast_dir, "kid_blink.png"), expr="neutral", blink=True, **kid_kw),
    }

    # Set 2 Interior Family Listeners (Father + Mother)
    f_kw = {**c1_noprop, "glasses": True, "facing": 1}
    sprites["father"] = {
        "skeptical":  toon_cast.render_character_card(os.path.join(cast_dir, "fath_skep.png"), expr="skeptical", pose="thinking_chin", look=0.8, **f_kw),
        "nervous":    toon_cast.render_character_card(os.path.join(cast_dir, "fath_nerv.png"), expr="nervous", look=0.9, **f_kw),
        "dazed":      toon_cast.render_character_card(os.path.join(cast_dir, "fath_dazed.png"), expr="dazed", head_tilt=6.0, **f_kw),
        "blink":      toon_cast.render_character_card(os.path.join(cast_dir, "fath_blink.png"), expr="nervous", blink=True, **f_kw),
    }
    sprites["mother"] = {
        "shock":      toon_cast.render_character_card(os.path.join(cast_dir, "mom_shock.png"), expr="shock", **mom_kw),
        "nervous":    toon_cast.render_character_card(os.path.join(cast_dir, "mom_nerv.png"), expr="sad", **mom_kw),
        "blink":      toon_cast.render_character_card(os.path.join(cast_dir, "mom_blink.png"), expr="sad", blink=True, **mom_kw),
    }

    return sprites


def _build_word_talk_frames(words: List[Dict[str, Any]], total_frames: int, fps: int = 30) -> List[str]:
    """Maps spoken words onto expressive multi-shape lip-sync states (closed / talk_s / talk_o / talk_w / talk_shout)."""
    states = ["closed"] * (total_frames + 1)
    emph_words = {
        "millions", "dictator", "freedom", "cheered", "hyperinflation", "theater", "spotlights",
        "night", "rewritten", "generation", "volksempfänger", "volksempfanger", "one", "voice",
        "fear", "repetition", "vanished", "obedience", "chains", "dollar", "billion", "submarines",
        "ocean", "poison", "gold", "death",
    }
    for w in words:
        f0 = max(1, int(round(w["start"] * fps)) + 1)
        f1 = min(total_frames, int(round(w["end"] * fps)) + 1)
        txt = re.sub(r"[^\w]", "", w["word"].lower())
        is_emph = (txt in emph_words) or (len(txt) >= 9)
        has_o = any(ch in txt for ch in ("o", "u", "w"))
        for f in range(f0, f1 + 1):
            phase = (f - f0) % 6
            if is_emph:
                states[f] = "talk_w" if phase in (1, 2, 4) else ("talk_o" if has_o and phase == 3 else "talk_s")
            elif has_o and phase in (2, 5):
                states[f] = "talk_o"
            else:
                states[f] = "talk_w" if phase in (1, 3) else "talk_s"
    return states


def render_blender_toon_world(
    script: Dict[str, Any],
    duration: float,
    words: List[Dict[str, Any]] = None,
    beat_timings: Dict[str, Tuple[float, float]] = None,
) -> str:
    """Builds and renders the detailed Show-Don't-Tell 3D toon world in Blender 4.2 EEVEE-Next @ 1080x1920 30fps."""
    script_id = script.get("id", "custom_short")
    style = script.get("style", "tall_tale_3d")
    topic_key = (script.get("topic_key") or "").strip()
    full_text = (script.get("title", "") + " " + script.get("full_narration", "")).lower()

    if topic_key:
        topic_type = topic_key
    elif any(k in full_text for k in ["hitler", "1933", "weimar", "propaganda", "volksempf"]):
        topic_type = "hitler"
    elif "bank" in full_text and ("$1" in full_text or "dollar" in full_text):
        topic_type = "bank"
    elif "pepsi" in full_text and any(k in full_text for k in ["navy", "submarine", "fleet"]):
        topic_type = "pepsi"
    elif any(k in full_text for k in ["caligula", "neptune", "stab the ocean"]):
        topic_type = "caligula"
    else:
        topic_type = "general"

    tex_dir = os.path.abspath(os.path.join(str(ASSETS_DIR), "toon_textures"))
    cast_dir = os.path.abspath(os.path.join(str(ASSETS_DIR), f"cast_{script_id}"))
    textures = generate_painted_textures(tex_dir)
    if topic_key:
        topic_signs = topic_scenes.prepare_topic_signs(os.path.join(tex_dir, f"signs_{topic_key}"), topic_key)
        sprites = topic_scenes.prepare_topic_cast(cast_dir, topic_key)
    else:
        topic_signs = {}
        sprites = prepare_cast_sprites(cast_dir, topic_type)

    out_raw = os.path.abspath(os.path.join(str(OUTPUT_DIR), f"raw_3d_{script_id}.mp4"))
    blend_py = os.path.abspath(os.path.join(str(OUTPUT_DIR), f"scene_{script_id}.py"))

    FPS = 30
    total_frames = max(90, int(math.ceil(duration * FPS)))
    is_golden = (style == "night_file_3d") or (topic_type == "hitler")

    bt = beat_timings or {}
    def beat_frame(name: str, default_frac: float) -> int:
        if name in bt:
            return max(1, min(total_frames, int(round(bt[name][0] * FPS)) + 1))
        return max(1, min(total_frames, int(round(default_frac * total_frames)) + 1))

    f_hook_end = beat_frame("setting", 0.14)
    f_esc = beat_frame("escalation", 0.30)
    f_mys = beat_frame("mystery", 0.56)
    f_piv = beat_frame("pivot", 0.67 if not topic_key else 0.58)
    f_pay = beat_frame("payoff", 0.86 if not topic_key else 0.82)

    f_hook_end = max(24, min(total_frames - 90, f_hook_end))
    f_esc = max(f_hook_end + 24, min(total_frames - 70, f_esc))
    f_esc_mid = f_esc + max(24, int((f_mys - f_esc) * 0.65))
    if topic_key:
        f_piv = max(f_esc + 24, min(total_frames - 32, f_piv))
        f_pay = max(f_piv + 20, min(total_frames - 14, f_pay))
        f_mys = f_esc
    else:
        f_mys = max(f_esc_mid + 20, min(total_frames - 50, f_mys))
        f_piv = max(f_mys + 18, min(total_frames - 32, f_piv))
        f_pay = max(f_piv + 22, min(total_frames - 14, f_pay))

    talk_states = _build_word_talk_frames(words or [], total_frames, FPS)

    py_head = f'''import bpy
import math
import os

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# Render 720x1280 @ 100% -> clean Lanczos 1080x1920 upscale in story_director for fast batch throughput
scene.render.resolution_x = 720
scene.render.resolution_y = 1280
scene.render.resolution_percentage = 100
scene.render.fps = {FPS}
scene.frame_start = 1
scene.frame_end = {total_frames}
scene.render.engine = 'BLENDER_EEVEE_NEXT'

if hasattr(scene.eevee, 'taa_render_samples'):
    scene.eevee.taa_render_samples = 4
if hasattr(scene.render, 'compositor_device'):
    try:
        scene.render.compositor_device = 'CPU'
    except Exception:
        pass
if hasattr(scene.eevee, 'use_raytracing'):
    scene.eevee.use_raytracing = False
if hasattr(scene.eevee, 'use_shadows'):
    scene.eevee.use_shadows = True
if hasattr(scene.eevee, 'shadow_ray_count'):
    scene.eevee.shadow_ray_count = 1
if hasattr(scene.eevee, 'shadow_step_count'):
    scene.eevee.shadow_step_count = 4

try:
    scene.view_settings.view_transform = 'Standard'
except Exception:
    pass

scene.render.image_settings.file_format = 'FFMPEG'
scene.render.ffmpeg.format = 'MPEG4'
scene.render.ffmpeg.codec = 'H264'
scene.render.ffmpeg.constant_rate_factor = 'MEDIUM'
scene.render.ffmpeg.ffmpeg_preset = 'REALTIME'
scene.render.filepath = r"{out_raw}"

# ---------------- World Sky + Mist ----------------
is_golden = {repr(is_golden)}
topic_type = {repr(topic_type)}
world = bpy.data.worlds.new("ToonWorld")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()

w_out = wn.new('ShaderNodeOutputWorld')
w_bg = wn.new('ShaderNodeBackground')
w_tc = wn.new('ShaderNodeTexCoord')
w_sep = wn.new('ShaderNodeSeparateXYZ')
w_ramp = wn.new('ShaderNodeValToRGB')

if is_golden:
    # Moody twilight/dusk gradient (#f4ba7c horizon -> #242654 deep theater night zenith)
    w_ramp.color_ramp.elements[0].position = 0.0
    w_ramp.color_ramp.elements[0].color = (0.94, 0.72, 0.48, 1.0)
    el_mid = w_ramp.color_ramp.elements.new(0.18)
    el_mid.color = (0.64, 0.43, 0.56, 1.0)
    w_ramp.color_ramp.elements[2].position = 0.48
    w_ramp.color_ramp.elements[2].color = (0.14, 0.16, 0.34, 1.0)
    w_bg.inputs['Strength'].default_value = 1.05
    horizon_col = (0.86, 0.65, 0.52, 1.0)
else:
    w_ramp.color_ramp.elements[0].position = 0.0
    w_ramp.color_ramp.elements[0].color = (0.72, 0.82, 0.93, 1.0)
    el_mid = w_ramp.color_ramp.elements.new(0.18)
    el_mid.color = (0.42, 0.62, 0.88, 1.0)
    w_ramp.color_ramp.elements[2].position = 0.50
    w_ramp.color_ramp.elements[2].color = (0.20, 0.45, 0.80, 1.0)
    w_bg.inputs['Strength'].default_value = 1.15
    horizon_col = (0.72, 0.82, 0.93, 1.0)

wl.new(w_tc.outputs['Generated'], w_sep.inputs['Vector'])
wl.new(w_sep.outputs['Z'], w_ramp.inputs['Fac'])
wl.new(w_ramp.outputs['Color'], w_bg.inputs['Color'])
wl.new(w_bg.outputs['Background'], w_out.inputs['Surface'])

world.mist_settings.use_mist = True
world.mist_settings.start = 18.0
world.mist_settings.depth = 165.0
world.mist_settings.falloff = 'QUADRATIC'

vl = scene.view_layers[0]
vl.use_pass_normal = True
vl.use_pass_mist = True
vl.use_pass_cryptomatte_object = True

NOINK_NAMES = []
def mark_world(obj):
    obj.pass_index = 1
    return obj

def mark_noink(obj, name=None):
    if name:
        obj.name = name
    obj.pass_index = 2
    NOINK_NAMES.append(obj.name)
    return obj

# ---------------- Two-Tone Toon World Shader (with clean world-box UV projection!) ----------------
def make_toon_mat(name, color=None, tex_path=None, scale_uv=1.0, emit=0.0, box_map=False, alpha=1.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new('ShaderNodeOutputMaterial')

    if emit >= 1.0 and alpha >= 0.99:
        em = nodes.new('ShaderNodeEmission')
        em.inputs['Color'].default_value = color
        em.inputs['Strength'].default_value = emit
        links.new(em.outputs['Emission'], out.inputs['Surface'])
        return mat

    if alpha < 0.99:
        # Smooth non-dithered translucent beam / glow in EEVEE-Next
        if hasattr(mat, 'surface_render_method'):
            mat.surface_render_method = 'BLENDED'
        tr = nodes.new('ShaderNodeBsdfTransparent')
        em = nodes.new('ShaderNodeEmission')
        em.inputs['Color'].default_value = color
        em.inputs['Strength'].default_value = max(0.8, emit)
        mixs = nodes.new('ShaderNodeMixShader')
        mixs.inputs['Fac'].default_value = alpha
        links.new(tr.outputs['BSDF'], mixs.inputs[1])
        links.new(em.outputs['Emission'], mixs.inputs[2])
        links.new(mixs.outputs['Shader'], out.inputs['Surface'])
        return mat

    if tex_path and os.path.exists(tex_path):
        mp = nodes.new('ShaderNodeMapping')
        tx = nodes.new('ShaderNodeTexImage')
        tx.image = bpy.data.images.load(tex_path)
        if box_map:
            geom = nodes.new('ShaderNodeNewGeometry')
            mp.inputs['Scale'].default_value = (scale_uv * 0.28, scale_uv * 0.28, scale_uv * 0.28)
            tx.projection = 'BOX'
            tx.projection_blend = 0.04
            links.new(geom.outputs['Position'], mp.inputs['Vector'])
        else:
            tc = nodes.new('ShaderNodeTexCoord')
            mp.inputs['Scale'].default_value = (scale_uv, scale_uv, scale_uv)
            links.new(tc.outputs['UV'], mp.inputs['Vector'])
        links.new(mp.outputs['Vector'], tx.inputs['Vector'])
        base_sock = tx.outputs['Color']
    else:
        rgb = nodes.new('ShaderNodeRGB')
        rgb.outputs['Color'].default_value = color
        base_sock = rgb.outputs['Color']

    diff = nodes.new('ShaderNodeBsdfDiffuse')
    diff.inputs['Color'].default_value = (1.0, 1.0, 1.0, 1.0)
    s2r = nodes.new('ShaderNodeShaderToRGB')
    ramp = nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.14
    ramp.color_ramp.elements[0].color = (0.42, 0.43, 0.69, 1.0) if is_golden else (0.50, 0.51, 0.72, 1.0)
    ramp.color_ramp.elements[1].position = 0.42
    ramp.color_ramp.elements[1].color = (1.14, 1.06, 0.96, 1.0) if is_golden else (1.16, 1.14, 1.08, 1.0)

    mul = nodes.new('ShaderNodeMix')
    mul.data_type = 'RGBA'
    mul.blend_type = 'MULTIPLY'
    mul.inputs[0].default_value = 1.0

    links.new(diff.outputs['BSDF'], s2r.inputs['Shader'])
    links.new(s2r.outputs['Color'], ramp.inputs['Fac'])
    links.new(base_sock, mul.inputs[6])
    links.new(ramp.outputs['Color'], mul.inputs[7])
    links.new(mul.outputs[2], out.inputs['Surface'])
    return mat

def make_unlit_tex_mat(name, tex_path):
    """Unlit crisp material for painted signs so side light never dims lettering."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new('ShaderNodeOutputMaterial')
    em = nodes.new('ShaderNodeEmission')
    em.inputs['Strength'].default_value = 0.92
    tx = nodes.new('ShaderNodeTexImage')
    tx.image = bpy.data.images.load(tex_path)
    links.new(tx.outputs['Color'], em.inputs['Color'])
    links.new(em.outputs['Emission'], out.inputs['Surface'])
    return mat

# Materials
mat_cobble     = make_toon_mat("Cobble", tex_path=r"{textures['cobble']}", scale_uv=18.0)
mat_planks     = make_toon_mat("Planks", tex_path=r"{textures['planks']}", scale_uv=4.0)
mat_grass      = make_toon_mat("Grass",  tex_path=r"{textures['grass']}", scale_uv=14.0)
mat_parlor     = make_toon_mat("ParlorWall", tex_path=r"{textures['parlor_wall']}", scale_uv=1.0)
mat_rug        = make_toon_mat("ParlorRug",  tex_path=r"{textures['parlor_rug']}", scale_uv=1.0)
mat_painting   = make_toon_mat("Painting",   tex_path=r"{textures['parlor_painting']}", scale_uv=1.0)
mat_radio      = make_unlit_tex_mat("RadioFace", r"{textures['radio_face']}")
mat_cash       = make_toon_mat("Cash", tex_path=r"{textures['cash']}", scale_uv=1.0)

# Clean seamless tiled wall materials (box-mapped in object space!)
mat_wall_cream = make_toon_mat("WallCream", tex_path=r"{textures['wall_cream']}", scale_uv=1.6, box_map=True)
mat_wall_ochre = make_toon_mat("WallOchre", tex_path=r"{textures['wall_ochre']}", scale_uv=1.6, box_map=True)
mat_wall_terra = make_toon_mat("WallTerra", tex_path=r"{textures['wall_terra']}", scale_uv=1.6, box_map=True)
mat_wall_sage  = make_toon_mat("WallSage",  tex_path=r"{textures['wall_sage']}",  scale_uv=1.6, box_map=True)
mat_wall_brick = make_toon_mat("WallBrick", tex_path=r"{textures['wall_brick']}", scale_uv=2.0, box_map=True)

mat_roof_terra = make_toon_mat("RoofTerra", tex_path=r"{textures['roof_terra']}", scale_uv=2.2)
mat_roof_slate = make_toon_mat("RoofSlate", tex_path=r"{textures['roof_slate']}", scale_uv=2.2)

mat_stone      = make_toon_mat("StoneTrim", color=(0.76, 0.72, 0.65, 1.0))
mat_curb       = make_toon_mat("Sidewalk",  color=(0.82, 0.78, 0.70, 1.0))
mat_trim       = make_toon_mat("LightTrim", color=(0.93, 0.90, 0.82, 1.0))
mat_wood       = make_toon_mat("DarkWood",  color=(0.48, 0.31, 0.19, 1.0))
mat_shutter_bl = make_toon_mat("ShutBlue",  color=(0.24, 0.43, 0.68, 1.0))
mat_shutter_gr = make_toon_mat("ShutGreen", color=(0.20, 0.44, 0.30, 1.0))
mat_banner     = make_toon_mat("ClothRed",  color=(0.74, 0.22, 0.21, 1.0))
mat_cloth_cr   = make_toon_mat("ClothCream",color=(0.93, 0.89, 0.80, 1.0))
mat_gold       = make_toon_mat("GoldTrim",  color=(0.88, 0.69, 0.28, 1.0))
mat_steel      = make_toon_mat("Steel",     color=(0.46, 0.52, 0.58, 1.0))
mat_glass_sky  = make_toon_mat("WinBlue",   color=(0.38, 0.64, 0.84, 1.0))
mat_win_glow   = make_toon_mat("WinWarm",   color=(1.0, 0.78, 0.38, 1.0), emit=1.6)
mat_green1     = make_toon_mat("LeafGreen1",color=(0.35, 0.66, 0.24, 1.0))
mat_green2     = make_toon_mat("LeafGreen2",color=(0.28, 0.58, 0.22, 1.0))
mat_amber_glow = make_toon_mat("GlowAmber", color=(1.0, 0.80, 0.36, 1.0), emit=2.8)
mat_lamp_iron  = make_toon_mat("LampIron",  color=(0.20, 0.22, 0.26, 1.0))
mat_bread      = make_toon_mat("BreadCol",  color=(0.86, 0.58, 0.28, 1.0))
mat_book_red   = make_toon_mat("BookRed",   color=(0.76, 0.22, 0.22, 1.0))
mat_book_blue  = make_toon_mat("BookBlue",  color=(0.24, 0.42, 0.68, 1.0))
mat_paper      = make_toon_mat("PaperCol",  color=(0.95, 0.92, 0.84, 1.0))
mat_sofa       = make_toon_mat("SofaCol",   color=(0.45, 0.26, 0.28, 1.0))
mat_curtain    = make_toon_mat("Curtain",   color=(0.64, 0.25, 0.26, 1.0))
mat_spot_beam  = make_toon_mat("SpotBeam",  color=(1.0, 0.92, 0.70, 1.0), emit=1.15, alpha=0.14)
mat_wave_glow  = make_toon_mat("WaveGlow",  color=(1.0, 0.72, 0.28, 1.0), emit=1.8, alpha=0.65)
mat_night_win  = make_toon_mat("NightWin",  color=(0.14, 0.19, 0.38, 1.0), emit=0.5)
mat_water      = make_toon_mat("Water",     color=(0.22, 0.54, 0.84, 1.0))

mat_sign_brot  = make_unlit_tex_mat("SignBrot",  r"{textures['sign_brot']}")
mat_sign_bank  = make_unlit_tex_mat("SignBank",  r"{textures['sign_bank']}")
mat_sign_books = make_unlit_tex_mat("SignBooks", r"{textures['sign_books']}")
mat_sign_radio = make_unlit_tex_mat("SignRadio", r"{textures['sign_radio']}")

def build_detailed_house(name, x, y, w, d, h, wall_mat, roof_mat, shut_mat, rot_z=0.0, timber=False, warm_windows=False):
    # Main building shell with seamless box-mapped wall material
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x, y, h / 2.0))
    body = mark_world(bpy.context.active_object)
    body.name = name
    body.scale = (w, d, h)
    body.rotation_euler[2] = rot_z
    body.data.materials.append(wall_mat)

    # Stone plinth + eaves cornice
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x, y, 0.30))
    pl = mark_world(bpy.context.active_object)
    pl.scale = (w + 0.22, d + 0.22, 0.60)
    pl.rotation_euler[2] = rot_z
    pl.data.materials.append(mat_stone)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x, y, h - 0.14))
    corn = mark_world(bpy.context.active_object)
    corn.scale = (w + 0.32, d + 0.32, 0.28)
    corn.rotation_euler[2] = rot_z
    corn.data.materials.append(mat_trim)

    # Overhanging pitched roof + chimney
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=max(w, d) * 0.80, depth=2.8, location=(x, y, h + 1.40))
    roof = mark_world(bpy.context.active_object)
    roof.scale = (w / max(w, d), d / max(w, d), 1.0)
    roof.rotation_euler[2] = rot_z + math.radians(45)
    roof.data.materials.append(roof_mat)

    cs, sn = math.cos(rot_z), math.sin(rot_z)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x + w * 0.22 * cs, y + w * 0.22 * sn, h + 2.15))
    ch = mark_world(bpy.context.active_object)
    ch.scale = (0.78, 0.78, 1.65)
    ch.rotation_euler[2] = rot_z
    ch.data.materials.append(mat_wall_brick)

    # Helper to place relief pieces in house local coords (front face is local -Y at -d/2)
    def loc_pt(lx, ly, lz):
        return (x + lx * cs - ly * sn, y + lx * sn + ly * cs, lz)

    # Real 3D Half-Timber Beams if timber=True
    if timber:
        for bx in (-w * 0.46, 0.0, w * 0.46):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc_pt(bx, -d / 2.0 - 0.03, h * 0.5))
            bm = mark_world(bpy.context.active_object)
            bm.scale = (0.18, 0.08, h - 0.4)
            bm.rotation_euler[2] = rot_z
            bm.data.materials.append(mat_wood)
        for bz in (h * 0.36, h * 0.68):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc_pt(0.0, -d / 2.0 - 0.03, bz))
            hb = mark_world(bpy.context.active_object)
            hb.scale = (w + 0.04, 0.08, 0.20)
            hb.rotation_euler[2] = rot_z
            hb.data.materials.append(mat_wood)

    # Real 3D Shuttered Windows (2 floors x 2 columns)
    win_mat = mat_win_glow if warm_windows else mat_glass_sky
    for wz in (h * 0.46, h * 0.77):
        for wx in (-w * 0.26, w * 0.26):
            # White frame
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc_pt(wx, -d / 2.0 - 0.05, wz))
            wf = mark_world(bpy.context.active_object)
            wf.scale = (1.16, 0.12, 1.56)
            wf.rotation_euler[2] = rot_z
            wf.data.materials.append(mat_trim)
            # Pane
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc_pt(wx, -d / 2.0 - 0.08, wz))
            wp = mark_world(bpy.context.active_object)
            wp.scale = (0.94, 0.08, 1.32)
            wp.rotation_euler[2] = rot_z
            wp.data.materials.append(win_mat)
            # Flanking 3D Shutters
            for sh_s in (-1, 1):
                bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc_pt(wx + sh_s * 0.78, -d / 2.0 - 0.06, wz))
                sh = mark_world(bpy.context.active_object)
                sh.scale = (0.38, 0.10, 1.44)
                sh.rotation_euler[2] = rot_z
                sh.data.materials.append(shut_mat)
            # Stone sill
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc_pt(wx, -d / 2.0 - 0.12, wz - 0.82))
            sl = mark_world(bpy.context.active_object)
            sl.scale = (1.30, 0.22, 0.14)
            sl.rotation_euler[2] = rot_z
            sl.data.materials.append(mat_stone)

    # Real 3D Front Door + Stone Doorstep
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc_pt(0.0, -d / 2.0 - 0.05, 1.20))
    df = mark_world(bpy.context.active_object)
    df.scale = (1.34, 0.14, 2.25)
    df.rotation_euler[2] = rot_z
    df.data.materials.append(mat_trim)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc_pt(0.0, -d / 2.0 - 0.08, 1.15))
    dr = mark_world(bpy.context.active_object)
    dr.scale = (1.06, 0.10, 2.05)
    dr.rotation_euler[2] = rot_z
    dr.data.materials.append(mat_wood)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc_pt(0.0, -d / 2.0 - 0.26, 0.14))
    ds = mark_world(bpy.context.active_object)
    ds.scale = (1.65, 0.48, 0.28)
    ds.rotation_euler[2] = rot_z
    ds.data.materials.append(mat_stone)
'''

    if topic_key:
        py_world_body = topic_scenes.build_topic_blender_snippet(
            topic_key, topic_signs, total_frames, f_hook_end, f_esc, f_piv, f_pay
        )
    else:
        py_world_body = f'''
# ---------------- SET 1: Rich European Town Plaza with 3D Architectural Relief ----------------
bpy.ops.mesh.primitive_plane_add(size=50, location=(0, 8, 0))
ground = mark_world(bpy.context.active_object)
ground.name = "PlazaGround"
ground.data.materials.append(mat_cobble)

# Sidewalk curbs flanking left, right, and rear buildings
for sx, sy, sw, sd in ((-9.2, 10.0, 4.8, 22.0), (9.2, 10.0, 4.8, 22.0), (0.0, 21.8, 22.0, 4.8)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, sy, 0.08))
    sw_obj = mark_world(bpy.context.active_object)
    sw_obj.scale = (sw, sd, 0.16)
    sw_obj.data.materials.append(mat_curb)

# Build the European Plaza Houses with clean 3D detail!
warm_win = is_golden
build_detailed_house("H_L1", -9.0,  5.5, 5.8, 5.2, 7.8, mat_wall_cream, mat_roof_terra, mat_shutter_bl, math.radians(-16), timber=True,  warm_windows=warm_win)
build_detailed_house("H_L2", -9.8, 13.8, 6.2, 5.4, 9.2, mat_wall_ochre, mat_roof_slate, mat_shutter_gr, math.radians(-8),  timber=False, warm_windows=warm_win)
build_detailed_house("H_R1",  9.0,  5.8, 5.8, 5.2, 7.8, mat_wall_brick, mat_roof_terra, mat_shutter_gr, math.radians(16),  timber=False, warm_windows=warm_win)
build_detailed_house("H_R2",  9.8, 14.0, 6.2, 5.4, 9.0, mat_wall_terra, mat_roof_slate, mat_shutter_bl, math.radians(8),   timber=False, warm_windows=warm_win)
build_detailed_house("H_BG1", -4.4, 21.8, 6.8, 5.4, 9.6, mat_wall_brick, mat_roof_slate, mat_shutter_bl, 0.0, timber=False, warm_windows=True)
build_detailed_house("H_BG2",  4.6, 22.0, 6.8, 5.4, 10.4,mat_wall_cream, mat_roof_terra, mat_shutter_gr, 0.0, timber=True,  warm_windows=True)

# Trees + Streetlamps + Street Props (crates, barrels, benches)
def build_tree(tx, ty, h=4.2, variant=0):
    bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.26, radius2=0.14, depth=h * 0.45, location=(tx, ty, h * 0.225))
    tr = mark_world(bpy.context.active_object)
    tr.data.materials.append(mat_wood)
    bpy.ops.object.shade_smooth()
    leaf_m = mat_green1 if variant % 2 == 0 else mat_green2
    lobes = [(0, 0, h * 0.65, 1.15), (-0.75, 0.25, h * 0.58, 0.88), (0.75, -0.2, h * 0.60, 0.90), (0.15, 0.72, h * 0.56, 0.85), (0, -0.1, h * 0.84, 0.80)]
    for lx, ly, lz, lr in lobes:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=12, radius=lr, location=(tx + lx, ty + ly, lz))
        lb = mark_world(bpy.context.active_object)
        lb.scale = (1.0, 1.0, 0.90)
        lb.data.materials.append(leaf_m)
        bpy.ops.object.shade_smooth()

for idx_t, (tx, ty) in enumerate(((-5.4, 9.2), (5.6, 9.5), (-6.8, 16.5), (6.6, 16.8))):
    build_tree(tx, ty, 4.4, idx_t)

for lx, ly in ((-5.2, 3.4), (5.2, 3.6), (-5.2, 12.2), (5.2, 12.4)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.07, depth=3.7, location=(lx, ly, 1.85))
    pole = mark_world(bpy.context.active_object)
    pole.data.materials.append(mat_lamp_iron)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.23, location=(lx, ly, 3.82))
    bulb = mark_noink(bpy.context.active_object)
    bulb.data.materials.append(mat_amber_glow)

# Clouds (NOINK)
cloud_mat = make_toon_mat("CloudMat", color=(0.98, 0.96, 0.93, 1.0))
for cx, cy, cz, cs in ((-10, 44, 16, 3.2), (6, 48, 18, 3.8), (18, 42, 15, 2.9)):
    for ox, oz, r_c in ((0, 0, cs), (-cs * 0.65, -0.25, cs * 0.72), (cs * 0.7, -0.2, cs * 0.74)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=r_c, location=(cx + ox, cy, cz + oz))
        cl = mark_noink(bpy.context.active_object)
        cl.scale = (1.35, 0.55, 0.80)
        cl.data.materials.append(cloud_mat)
        bpy.ops.object.shade_smooth()

# ---------------- GRAND STAGE & TOPIC-SPECIFIC SET PIECES ("SHOW WHAT IT SAYS") ----------------
# Grand Stage with columns & banners at (0, 6.2)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 6.2, 0.55))
stage_base = mark_world(bpy.context.active_object)
stage_base.scale = (5.8, 3.8, 1.10)
stage_base.data.materials.append(mat_stone)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 4.05, 0.28))
stage_step = mark_world(bpy.context.active_object)
stage_step.scale = (3.8, 0.7, 0.56)
stage_step.data.materials.append(mat_trim)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 6.2, 1.14))
stage_deck = mark_world(bpy.context.active_object)
stage_deck.scale = (5.6, 3.6, 0.08)
stage_deck.data.materials.append(mat_planks)

# Fluted-look Columns & Header Beam behind Stage
for cx_col in (-2.5, -1.25, 1.25, 2.5):
    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.22, depth=4.2, location=(cx_col, 7.6, 3.2))
    col_m = mark_world(bpy.context.active_object)
    col_m.data.materials.append(mat_trim)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 7.6, 5.45))
arch = mark_world(bpy.context.active_object)
arch.scale = (5.8, 0.75, 0.45)
arch.data.materials.append(mat_stone)

# Banners flanking stage
for bx in (-2.35, 2.35):
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.055, depth=4.6, location=(bx, 6.9, 2.6))
    bp = mark_world(bpy.context.active_object)
    bp.data.materials.append(mat_wood)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.12, location=(bx, 6.9, 4.95))
    fin = mark_world(bpy.context.active_object)
    fin.data.materials.append(mat_gold)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(bx, 6.82, 3.3))
    cloth = mark_world(bpy.context.active_object)
    cloth.rotation_euler = (math.radians(90), 0, 0)
    cloth.scale = (0.95, 2.75, 1.0)
    cloth.data.materials.append(mat_banner)
    # Crisp cream vertical stripe + medallion on banner
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.30, depth=0.04, location=(bx, 6.79, 3.5))
    med = mark_world(bpy.context.active_object)
    med.rotation_euler = (math.radians(90), 0, 0)
    med.data.materials.append(mat_cloth_cr)

# Detailed Stage Lectern with Slanted Desk Top, Front Molding & Dual Microphones
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 4.95, 1.64))
lectern = mark_world(bpy.context.active_object)
lectern.scale = (1.20, 0.65, 0.96)
lectern.data.materials.append(mat_wood)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 4.95, 2.16))
l_top = mark_world(bpy.context.active_object)
l_top.scale = (1.32, 0.76, 0.10)
l_top.rotation_euler[0] = math.radians(10)
l_top.data.materials.append(mat_trim)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 4.61, 1.64))
l_pan = mark_world(bpy.context.active_object)
l_pan.scale = (0.88, 0.06, 0.64)
l_pan.data.materials.append(mat_stone)
for mx_mic in (-0.36, 0.36):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.016, depth=0.22, location=(mx_mic, 4.82, 2.25))
    mpole = mark_world(bpy.context.active_object)
    mpole.data.materials.append(mat_lamp_iron)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.048, location=(mx_mic, 4.82, 2.38))
    mhead = mark_world(bpy.context.active_object)
    mhead.data.materials.append(mat_steel)

# --- STORY-SPECIFIC BEAT SHOWPIECES IN SET 1 ---
if topic_type == "hitler":
    # 1. BEAT 2 (SETTING): WEIMAR HYPERINFLATION BAKERY STALL + WHEELBARROW OF CASH at (-3.8, -0.6)
    BX, BY = -3.7, -0.4
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(BX, BY, 0.55))
    stall_cnt = mark_world(bpy.context.active_object)
    stall_cnt.scale = (2.3, 1.0, 1.1)
    stall_cnt.rotation_euler[2] = math.radians(18)
    stall_cnt.data.materials.append(mat_wood)
    # Awning posts & striped canopy
    for ax in (-0.95, 0.95):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.05, depth=2.3, location=(BX + ax * 0.95, BY - ax * 0.30, 1.15))
        ap = mark_world(bpy.context.active_object)
        ap.data.materials.append(mat_wood)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(BX, BY, 2.38))
    awn = mark_world(bpy.context.active_object)
    awn.scale = (2.5, 1.35, 0.14)
    awn.rotation_euler = (math.radians(18), 0, math.radians(18))
    awn.data.materials.append(mat_banner)
    # Bread loaves on counter
    for lx in (-0.5, 0.0, 0.5):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.20, location=(BX + lx, BY, 1.22))
        loaf = mark_world(bpy.context.active_object)
        loaf.scale = (1.3, 0.75, 0.65)
        loaf.data.materials.append(mat_bread)
    # Crisp Unlit Sign "BACKEREI / BROT: 1,000,000 RM" cleanly below awning
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(BX + 0.1, BY - 0.56, 1.72))
    sb = mark_noink(bpy.context.active_object, "SignBrotPlane")
    sb.rotation_euler = (math.radians(90), 0, math.radians(18))
    sb.scale = (1.75, 0.86, 1.0)
    sb.data.materials.append(mat_sign_brot)

    # Wheelbarrow overflowing with Paper Banknotes at (-1.55, -0.35)!
    WX, WY = -1.65, -0.35
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(WX, WY, 0.48))
    wb = mark_world(bpy.context.active_object)
    wb.scale = (1.15, 0.72, 0.46)
    wb.rotation_euler[2] = math.radians(-16)
    wb.data.materials.append(mat_wood)
    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.26, depth=0.10, location=(WX + 0.62, WY - 0.16, 0.26))
    whl = mark_world(bpy.context.active_object)
    whl.rotation_euler = (math.radians(90), 0, math.radians(-16))
    whl.data.materials.append(mat_lamp_iron)
    # Towering Cash Stacks piled inside wheelbarrow + bills scattered on ground
    for si, (ox, oy, oz) in enumerate(((0, 0, 0.80), (-0.25, 0.1, 0.76), (0.24, -0.05, 0.78), (0.05, 0.02, 0.96))):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(WX + ox, WY + oy, oz))
        cs_obj = mark_world(bpy.context.active_object)
        cs_obj.scale = (0.42, 0.22, 0.24)
        cs_obj.rotation_euler[2] = math.radians(-16 + si * 15)
        cs_obj.data.materials.append(mat_cash)
    for bi in range(8):
        ang = bi * 0.8
        bpy.ops.mesh.primitive_plane_add(size=0.28, location=(WX - 0.6 + math.cos(ang) * 0.7, WY - 0.5 + math.sin(ang) * 0.45, 0.02))
        bl = mark_world(bpy.context.active_object)
        bl.scale = (1.2, 0.65, 1.0)
        bl.rotation_euler[2] = ang
        bl.data.materials.append(mat_cash)

    # 2. BEAT 3A (ESCALATION): CLEAN SMOOTH SPOTLIGHT BEAMS BEHIND STAGE
    spot_beams = []
    for sb_x, tilt_y in ((-3.8, -24), (0.0, 0), (3.8, 24)):
        bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.28, radius2=2.6, depth=14.0, location=(sb_x, 8.8, 8.6))
        bm = mark_noink(bpy.context.active_object, f"RallyBeam_{{sb_x}}")
        bm.rotation_euler = (math.radians(-10), math.radians(tilt_y), 0)
        bm.visible_shadow = False
        bm.data.materials.append(mat_spot_beam)
        spot_beams.append(bm)
    for f in range(1, {total_frames} + 1, 2):
        show_beams = ({f_esc} <= f < {f_mys})
        for bm in spot_beams:
            bm.hide_render = not show_beams
            bm.keyframe_insert(data_path="hide_render", frame=f)

    # 3. BEAT 3B (REWRITTEN SCHOOLBOOKS TABLE) at (3.6, 0.2)
    TX, TY = 3.6, 0.35
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(TX, TY, 0.82))
    btbl = mark_world(bpy.context.active_object)
    btbl.scale = (1.75, 0.95, 0.12)
    btbl.data.materials.append(mat_wood)
    for lx in (-0.7, 0.7):
        for ly in (-0.35, 0.35):
            bpy.ops.mesh.primitive_cylinder_add(radius=0.05, depth=0.80, location=(TX + lx, TY + ly, 0.40))
            tlg = mark_world(bpy.context.active_object)
            tlg.data.materials.append(mat_wood)
    # Tall Stack of Red/Blue Rewritten Hardcover Schoolbooks + Open Book
    for bi in range(5):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(TX - 0.35, TY, 0.94 + bi * 0.13))
        bk = mark_world(bpy.context.active_object)
        bk.scale = (0.48, 0.36, 0.11)
        bk.rotation_euler[2] = math.radians((bi - 2) * 8)
        bk.data.materials.append(mat_book_red if bi % 2 == 0 else mat_book_blue)
    # Open book on right side of desk + sign
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(TX + 0.38, TY, 0.92))
    obk = mark_world(bpy.context.active_object)
    obk.scale = (0.58, 0.40, 0.05)
    obk.data.materials.append(mat_paper)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(TX, TY - 0.50, 0.45))
    sbk = mark_noink(bpy.context.active_object, "SignBooksPlane")
    sbk.rotation_euler = (math.radians(90), 0, math.radians(-14))
    sbk.scale = (1.35, 0.68, 1.0)
    sbk.data.materials.append(mat_sign_books)

    # 4. BEAT 4 (MYSTERY): RADIO BROADCAST TOWER SEATED ON ROOFTOP + EXPANDING WAVES (shown in Mystery Beat!)
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.65, radius2=0.10, depth=5.5, location=(0.0, 21.8, 12.2))
    twr = mark_world(bpy.context.active_object)
    twr.data.materials.append(mat_lamp_iron)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.28, location=(0.0, 21.8, 15.0))
    ant = mark_noink(bpy.context.active_object, "TowerTip")
    ant.data.materials.append(mat_amber_glow)
    rings = [twr, ant]
    for ri in range(3):
        bpy.ops.mesh.primitive_torus_add(major_radius=1.2 + ri * 1.1, minor_radius=0.06, location=(0.0, 21.8, 15.0))
        rg = mark_noink(bpy.context.active_object, f"SignalRing_{{ri}}")
        rg.rotation_euler = (math.radians(78), 0, 0)
        rg.data.materials.append(mat_wave_glow)
        rings.append(rg)
    for f in range(1, {total_frames} + 1, 2):
        show_r = ({f_mys} <= f < {f_piv})
        for ri, rg in enumerate(rings):
            rg.hide_render = not show_r
            if ri >= 2:
                sc = 0.8 + ((f * 0.08 + (ri - 2) * 0.4) % 1.4)
                rg.scale = (sc, sc, sc)
                rg.keyframe_insert(data_path="scale", frame=f)
            rg.keyframe_insert(data_path="hide_render", frame=f)

elif topic_type == "bank":
    # Bank Sign & Columns + Gold Bars Pile
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, 7.2, 4.4))
    sbnk = mark_noink(bpy.context.active_object, "SignBankPlane")
    sbnk.rotation_euler = (math.radians(90), 0, 0)
    sbnk.scale = (3.4, 1.5, 1.0)
    sbnk.data.materials.append(mat_sign_bank)
    for gi in range(4):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(2.2, 2.2, 0.18 + gi * 0.22))
        gb = mark_world(bpy.context.active_object)
        gb.scale = (0.75, 0.38, 0.20)
        gb.data.materials.append(mat_gold)

elif topic_type == "pepsi":
    # Ocean Water in background + Stylized 3D Submarine silhouette!
    bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 32, -0.05))
    sea = mark_world(bpy.context.active_object)
    sea.data.materials.append(mat_water)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.85, depth=7.5, location=(0, 14.5, 0.35))
    sub = mark_world(bpy.context.active_object)
    sub.rotation_euler[1] = math.radians(90)
    sub.data.materials.append(mat_steel)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 14.5, 1.35))
    con = mark_world(bpy.context.active_object)
    con.scale = (1.5, 0.55, 1.1)
    con.data.materials.append(mat_steel)

# ---------------- SET 2: Richly Detailed 1930s Living Room / Parlor (x=72, isolated from Plaza!) ----------------
S2X = 72.0
bpy.ops.mesh.primitive_plane_add(size=14, location=(S2X, 2.0, 0.0))
room_floor = mark_world(bpy.context.active_object)
room_floor.data.materials.append(mat_planks)

# Woven Persian Rug on floor
bpy.ops.mesh.primitive_plane_add(size=1.0, location=(S2X + 0.1, 2.1, 0.015))
rug = mark_world(bpy.context.active_object)
rug.scale = (4.8, 3.6, 1.0)
rug.data.materials.append(mat_rug)

# Back & Left Walls scaled to exact 5.5m height from floor z=0 so oak wainscoting stays cleanly at waist height!
bpy.ops.mesh.primitive_plane_add(size=14, location=(S2X, 6.2, 2.75))
back_wall = mark_world(bpy.context.active_object)
back_wall.rotation_euler = (math.radians(90), 0, 0)
back_wall.scale = (1.1, 0.393, 1.0)
back_wall.data.materials.append(mat_parlor)

bpy.ops.mesh.primitive_plane_add(size=14, location=(S2X - 4.5, 1.5, 2.75))
left_wall = mark_world(bpy.context.active_object)
left_wall.rotation_euler = (math.radians(90), 0, math.radians(90))
left_wall.scale = (1.1, 0.393, 1.0)
left_wall.data.materials.append(mat_parlor)

# Framed Painting + Tall Curtained Night Window with Mullions on Back Wall
bpy.ops.mesh.primitive_plane_add(size=1.0, location=(S2X - 2.05, 6.12, 2.95))
pnt = mark_world(bpy.context.active_object)
pnt.rotation_euler = (math.radians(90), 0, 0)
pnt.scale = (1.40, 1.02, 1.0)
pnt.data.materials.append(mat_painting)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X + 0.15, 6.10, 3.25))
wfrm = mark_world(bpy.context.active_object)
wfrm.scale = (1.85, 0.14, 2.05)
wfrm.data.materials.append(mat_trim)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X + 0.15, 6.06, 3.25))
wgla = mark_world(bpy.context.active_object)
wgla.scale = (1.60, 0.08, 1.80)
wgla.data.materials.append(mat_night_win if is_golden else mat_glass_sky)
# Window cross mullions + moon sphere
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X + 0.15, 6.02, 3.25))
wmul_v = mark_world(bpy.context.active_object)
wmul_v.scale = (0.08, 0.06, 1.82)
wmul_v.data.materials.append(mat_trim)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X + 0.15, 6.02, 3.25))
wmul_h = mark_world(bpy.context.active_object)
wmul_h.scale = (1.62, 0.06, 0.08)
wmul_h.data.materials.append(mat_trim)
for cx_curt in (-0.90, 0.90):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X + 0.15 + cx_curt, 5.96, 3.25))
    curt = mark_world(bpy.context.active_object)
    curt.scale = (0.38, 0.14, 2.25)
    curt.data.materials.append(mat_curtain)

# Bookshelf with colorful books on left wall
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X - 3.9, 4.6, 1.35))
shf = mark_world(bpy.context.active_object)
shf.scale = (0.65, 1.8, 2.7)
shf.data.materials.append(mat_wood)
for bk_z in (1.15, 1.75, 2.35):
    for bk_y in (-0.5, -0.2, 0.1, 0.4):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X - 3.65, 4.6 + bk_y, bk_z))
        bk_i = mark_world(bpy.context.active_object)
        bk_i.scale = (0.28, 0.16, 0.34)
        bk_i.data.materials.append(mat_book_red if int((bk_y + 1) * 10) % 2 == 0 else mat_book_blue)

# Warm Standing Floor Lamp beside Sofa
bpy.ops.mesh.primitive_cylinder_add(radius=0.05, depth=2.1, location=(S2X - 2.35, 3.8, 1.05))
lmp_p = mark_world(bpy.context.active_object)
lmp_p.data.materials.append(mat_lamp_iron)
bpy.ops.mesh.primitive_cone_add(radius1=0.45, radius2=0.22, depth=0.48, location=(S2X - 2.35, 3.8, 2.15))
lmp_s = mark_noink(bpy.context.active_object, "ParlorLampShade")
lmp_s.data.materials.append(mat_amber_glow)

if topic_type == "bank":
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X + 0.3, 2.4, 0.85))
    desk = mark_world(bpy.context.active_object)
    desk.scale = (2.8, 1.4, 0.14)
    desk.data.materials.append(mat_wood)
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=1.55, depth=0.35, location=(S2X, 5.9, 2.1))
    vault = mark_world(bpy.context.active_object)
    vault.rotation_euler = (math.radians(90), 0, 0)
    vault.data.materials.append(mat_steel)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(S2X + 0.3, 2.1, 0.94))
    dl_bill = mark_world(bpy.context.active_object)
    dl_bill.scale = (0.75, 0.40, 1.0)
    dl_bill.data.materials.append(mat_cash)
else:
    # Cozy Sofa with Backrest & Armrests + Side Table + Detailed 1930s Volksempfaenger Radio!
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X - 1.45, 4.15, 0.34))
    sofa_seat = mark_world(bpy.context.active_object)
    sofa_seat.scale = (2.15, 0.90, 0.42)
    sofa_seat.data.materials.append(mat_sofa)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X - 1.45, 4.54, 0.72))
    sofa_back = mark_world(bpy.context.active_object)
    sofa_back.scale = (2.15, 0.22, 0.72)
    sofa_back.data.materials.append(mat_sofa)
    for ax_s in (-1.02, 1.02):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X - 1.45 + ax_s, 4.15, 0.56))
        sofa_arm = mark_world(bpy.context.active_object)
        sofa_arm.scale = (0.20, 0.92, 0.48)
        sofa_arm.data.materials.append(mat_sofa)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X + 0.72, 2.55, 0.88))
    tbl = mark_world(bpy.context.active_object)
    tbl.scale = (1.65, 1.05, 0.12)
    tbl.data.materials.append(mat_wood)
    for lx in (-0.65, 0.65):
        for ly in (-0.38, 0.38):
            bpy.ops.mesh.primitive_cylinder_add(radius=0.05, depth=0.84, location=(S2X + 0.72 + lx, 2.55 + ly, 0.42))
            tleg = mark_world(bpy.context.active_object)
            tleg.data.materials.append(mat_wood)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X + 0.72, 2.55, 1.46))
    rbox = mark_world(bpy.context.active_object)
    rbox.scale = (0.98, 0.60, 1.04)
    rbox.data.materials.append(mat_wood)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(S2X + 0.72, 2.24, 1.46))
    rface = mark_noink(bpy.context.active_object, "RadioFacePlane")
    rface.rotation_euler = (math.radians(90), 0, 0)
    rface.scale = (0.90, 0.96, 1.0)
    rface.data.materials.append(mat_radio)
if topic_key == "hitler":
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(S2X + 0.72, 2.24, 0.44))
    srad = mark_noink(bpy.context.active_object, "SignRadioPlane")
    srad.rotation_euler = (math.radians(90), 0, 0)
    srad.scale = (1.45, 0.72, 1.0)
    srad.data.materials.append(mat_sign_radio)
'''

    py_cast_funcs = f'''
# ---------------- 2D Cartoon Cast + Contact Blobs + Glitch-Free Beat Acting ----------------
def set_stepped_keys(obj, paths=("hide_render",)):
    if obj and obj.animation_data and obj.animation_data.action:
        for fc in obj.animation_data.action.fcurves:
            if any(p in fc.data_path for p in paths):
                for kp in fc.keyframe_points:
                    kp.interpolation = 'CONSTANT'

def add_sprite_card(name, img_path, loc, height_m=1.85, rot_z=0.0, width_ratio=0.6, emit=0.14, add_blob=True, parent=None):
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(loc[0], loc[1], loc[2] + height_m / 2.0))
    plane = mark_noink(bpy.context.active_object, name=name)
    plane.scale = (height_m * width_ratio, height_m, 1.0)
    plane.rotation_euler = (math.radians(90), 0, math.radians(rot_z))
    plane.visible_shadow = False
    if parent is not None:
        plane.parent = parent

    mat = bpy.data.materials.new(f"CardMat_{{name}}")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new('ShaderNodeOutputMaterial')
    bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Roughness'].default_value = 0.95
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = 0.0
    tx = nodes.new('ShaderNodeTexImage')
    tx.image = bpy.data.images.load(img_path)
    tx.image.alpha_mode = 'STRAIGHT'
    links.new(tx.outputs['Color'], bsdf.inputs['Base Color'])
    links.new(tx.outputs['Color'], bsdf.inputs['Emission Color'])
    bsdf.inputs['Emission Strength'].default_value = emit
    alpha_clip = nodes.new('ShaderNodeMath')
    alpha_clip.operation = 'GREATER_THAN'
    alpha_clip.inputs[1].default_value = 0.45
    links.new(tx.outputs['Alpha'], alpha_clip.inputs[0])
    links.new(alpha_clip.outputs['Value'], bsdf.inputs['Alpha'])
    links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    plane.data.materials.append(mat)

    if add_blob:
        bpy.ops.mesh.primitive_plane_add(size=0.95, location=(loc[0], loc[1], loc[2] + 0.012))
        blob = mark_noink(bpy.context.active_object, name=f"Blob_{{name}}")
        blob.visible_shadow = False
        if parent is not None:
            blob.parent = parent
        bmat = bpy.data.materials.new(f"BlobMat_{{name}}")
        bmat.use_nodes = True
        bn = bmat.node_tree.nodes
        bl = bmat.node_tree.links
        bn.clear()
        bo = bn.new('ShaderNodeOutputMaterial')
        bt_bsdf = bn.new('ShaderNodeBsdfPrincipled')
        bt_tx = bn.new('ShaderNodeTexImage')
        bt_tx.image = bpy.data.images.load(r"{textures['blob']}")
        bl.new(bt_tx.outputs['Color'], bt_bsdf.inputs['Base Color'])
        bl.new(bt_tx.outputs['Alpha'], bt_bsdf.inputs['Alpha'])
        bl.new(bt_bsdf.outputs['BSDF'], bo.inputs['Surface'])
        blob.data.materials.append(bmat)
    return plane

talk_states = {repr(talk_states)}
'''

    if topic_key:
        py_cast_and_cam = f'''
hero_cards = {{
    "closed":     add_sprite_card("HeroClosed", r"{sprites['hero']['closed']}",     HERO_LOC, height_m=1.92, add_blob=True),
    "talk_s":     add_sprite_card("HeroTalkS",  r"{sprites['hero']['talk_s']}",     HERO_LOC, height_m=1.92, add_blob=False),
    "talk_o":     add_sprite_card("HeroTalkO",  r"{sprites['hero']['talk_o']}",     HERO_LOC, height_m=1.92, add_blob=False),
    "talk_w":     add_sprite_card("HeroTalkW",  r"{sprites['hero']['talk_w']}",     HERO_LOC, height_m=1.92, add_blob=False),
    "half_blink": add_sprite_card("HeroHBlk",   r"{sprites['hero']['half_blink']}", HERO_LOC, height_m=1.92, add_blob=False),
    "blink":      add_sprite_card("HeroBlk",    r"{sprites['hero']['blink']}",      HERO_LOC, height_m=1.92, add_blob=False),
    "shock":      add_sprite_card("HeroShock",  r"{sprites['hero']['shock']}",      HERO_LOC, height_m=1.92, add_blob=False),
}}
prev_h = None
for f in range(1, {total_frames} + 1):
    m42 = f % 42
    if m42 == 21 or m42 == 24:
        hst = "half_blink"
    elif m42 in (22, 23):
        hst = "blink"
    elif ({f_hook_end} <= f < {f_hook_end} + 14) and (talk_states[f] == "closed"):
        hst = "shock"
    else:
        hst = talk_states[f]
    if hst != prev_h or f == 1 or f == {total_frames}:
        for k, cd in hero_cards.items():
            cd.hide_render = (k != hst)
            cd.keyframe_insert(data_path="hide_render", frame=f)
        prev_h = hst

ally_cards = {{
    "shock":      add_sprite_card("AllyShock",  r"{sprites['ally']['shock']}",      ALLY_LOC, height_m=1.82, add_blob=True),
    "skeptical":  add_sprite_card("AllySkep",   r"{sprites['ally']['skeptical']}",  ALLY_LOC, height_m=1.82, add_blob=False),
    "nervous":    add_sprite_card("AllyNerv",   r"{sprites['ally']['nervous']}",    ALLY_LOC, height_m=1.82, add_blob=False),
    "grin":       add_sprite_card("AllyGrin",   r"{sprites['ally']['grin']}",       ALLY_LOC, height_m=1.82, add_blob=False),
    "half_blink": add_sprite_card("AllyHBlk",   r"{sprites['ally']['half_blink']}", ALLY_LOC, height_m=1.82, add_blob=False),
    "blink":      add_sprite_card("AllyBlk",    r"{sprites['ally']['blink']}",      ALLY_LOC, height_m=1.82, add_blob=False),
}}
prev_a = None
for f in range(1, {total_frames} + 1):
    m38 = (f + 7) % 38
    if m38 in (18, 19):
        ast = "blink"
    elif m38 in (17, 20):
        ast = "half_blink"
    elif f < {f_hook_end}:
        ast = "shock"
    elif f < {f_esc}:
        ast = "skeptical"
    elif f < {f_pay}:
        ast = "nervous"
    else:
        ast = "grin"
    if ast != prev_a or f == 1 or f == {total_frames}:
        for k, cd in ally_cards.items():
            cd.hide_render = (k != ast)
            cd.keyframe_insert(data_path="hide_render", frame=f)
        prev_a = ast

s2_cards = {{
    "open":      add_sprite_card("S2Open", r"{sprites['set2_actor']['open']}",      S2_ACTOR_LOC, height_m=1.84, add_blob=True),
    "skeptical": add_sprite_card("S2Skep", r"{sprites['set2_actor']['skeptical']}", S2_ACTOR_LOC, height_m=1.84, add_blob=False),
    "blink":     add_sprite_card("S2Blk",  r"{sprites['set2_actor']['blink']}",     S2_ACTOR_LOC, height_m=1.84, add_blob=False),
}}
prev_s2 = None
for f in range(1, {total_frames} + 1):
    if (f + 9) % 42 in (19, 20, 21):
        sst = "blink"
    elif f < {f_pay}:
        sst = "skeptical"
    else:
        sst = "open"
    if sst != prev_s2 or f == 1 or f == {total_frames}:
        for k, cd in s2_cards.items():
            cd.hide_render = (k != sst)
            cd.keyframe_insert(data_path="hide_render", frame=f)
        prev_s2 = sst

fx_shock    = add_sprite_card("FxShock",    r"{textures['fx_shock']}",    (ALLY_LOC[0], ALLY_LOC[1] - 0.05, ALLY_LOC[2] + 1.98), height_m=0.62, width_ratio=1.0, emit=0.55, add_blob=False)
fx_question = add_sprite_card("FxQuestion", r"{textures['fx_question']}", (HERO_LOC[0], HERO_LOC[1] - 0.05, HERO_LOC[2] + 2.02), height_m=0.65, width_ratio=1.0, emit=0.65, add_blob=False)
fx_burst    = add_sprite_card("FxBurst",    r"{textures['fx_burst']}",    (S2_ACTOR_LOC[0] + 0.35, S2_ACTOR_LOC[1], S2_ACTOR_LOC[2] + 2.10), height_m=0.95, width_ratio=1.0, emit=0.60, add_blob=False)

for f in range(1, {total_frames} + 1, 2):
    fx_shock.hide_render    = not (4 <= f <= {f_hook_end})
    fx_question.hide_render = not ({f_esc} <= f <= {f_piv})
    fx_burst.hide_render    = not ({f_pay} <= f <= {f_pay} + 22)
    for fxo in (fx_shock, fx_question, fx_burst):
        fxo.keyframe_insert(data_path="hide_render", frame=f)

for obj_anim in scene.objects:
    set_stepped_keys(obj_anim, ("hide_render",))

sun_data = bpy.data.lights.new("KeySun", type='SUN')
sun_data.energy = 2.8 if is_golden else 3.6
sun_data.color = (1.0, 0.84, 0.64) if is_golden else (1.0, 0.96, 0.89)
sun_obj = bpy.data.objects.new("KeySun", sun_data)
scene.collection.objects.link(sun_obj)
sun_obj.rotation_euler = (math.radians(52), math.radians(-22), math.radians(38))

fill_data = bpy.data.lights.new("CoolFill", type='AREA')
fill_data.energy = 850
fill_data.size = 16.0
fill_data.color = (0.48, 0.52, 0.94)
fill_obj = bpy.data.objects.new("CoolFill", fill_data)
scene.collection.objects.link(fill_obj)
fill_obj.location = (-8.0, -7.0, 9.0)
fill_obj.rotation_euler = (math.radians(52), 0, math.radians(-38))

s2fill_data = bpy.data.lights.new("Set2Fill", type='AREA')
s2fill_data.energy = 900
s2fill_data.size = 14.0
s2fill_data.color = (0.76, 0.84, 1.0)
s2fill_obj = bpy.data.objects.new("Set2Fill", s2fill_data)
scene.collection.objects.link(s2fill_obj)
s2fill_obj.location = (S2X - 5.5, -5.0, 8.5)
s2fill_obj.rotation_euler = (math.radians(52), 0, math.radians(-30))

int_lamp = bpy.data.lights.new("ParlorSpot", type='SPOT')
int_lamp.energy = 1900
int_lamp.spot_size = math.radians(65)
int_lamp.spot_blend = 0.45
int_lamp.color = (1.0, 0.86, 0.64)
int_obj = bpy.data.objects.new("ParlorSpot", int_lamp)
scene.collection.objects.link(int_obj)
int_obj.location = (S2X - 2.2, 0.1, 4.4)
int_obj.rotation_euler = (math.radians(52), math.radians(-18), math.radians(-25))

cam_data = bpy.data.cameras.new("MainCam")
cam_data.lens = 40.0
cam_data.dof.use_dof = True
cam_data.dof.aperture_fstop = 3.2
cam_obj = bpy.data.objects.new("MainCam", cam_data)
scene.collection.objects.link(cam_obj)
scene.camera = cam_obj

target = bpy.data.objects.new("CamTarget", None)
scene.collection.objects.link(target)
track = cam_obj.constraints.new('TRACK_TO')
track.target = target
track.track_axis = 'TRACK_NEGATIVE_Z'
track.up_axis = 'UP_Y'
'''
    else:
        py_cast_and_cam = f'''
# Lead Speaker on Set 1 Stage (steady pose banks -> smooth lip-sync without arm strobing!)
lead_cards = {{
    "closed":       add_sprite_card("LeadClosed",   r"{sprites['lead']['closed']}",       (0.0, 5.55, 1.18), height_m=1.98, add_blob=True),
    "talk_s":       add_sprite_card("LeadTalkS",    r"{sprites['lead']['talk_s']}",       (0.0, 5.55, 1.18), height_m=1.98, add_blob=False),
    "talk_o":       add_sprite_card("LeadTalkO",    r"{sprites['lead']['talk_o']}",       (0.0, 5.55, 1.18), height_m=1.98, add_blob=False),
    "talk_w":       add_sprite_card("LeadTalkW",    r"{sprites['lead']['talk_w']}",       (0.0, 5.55, 1.18), height_m=1.98, add_blob=False),
    "half_blink":   add_sprite_card("LeadHBlk",     r"{sprites['lead']['half_blink']}",   (0.0, 5.55, 1.18), height_m=1.98, add_blob=False),
    "blink":        add_sprite_card("LeadBlk",      r"{sprites['lead']['blink']}",        (0.0, 5.55, 1.18), height_m=1.98, add_blob=False),
    "rally_closed": add_sprite_card("LeadRClosed",  r"{sprites['lead']['rally_closed']}", (0.0, 5.55, 1.18), height_m=1.98, add_blob=False),
    "rally_s":      add_sprite_card("LeadRTalkS",   r"{sprites['lead']['rally_s']}",      (0.0, 5.55, 1.18), height_m=1.98, add_blob=False),
    "rally_o":      add_sprite_card("LeadRTalkO",   r"{sprites['lead']['rally_o']}",      (0.0, 5.55, 1.18), height_m=1.98, add_blob=False),
    "rally_w":      add_sprite_card("LeadRTalkW",   r"{sprites['lead']['rally_w']}",      (0.0, 5.55, 1.18), height_m=1.98, add_blob=False),
    "rally_hblink": add_sprite_card("LeadRHBlk",    r"{sprites['lead']['rally_hblink']}", (0.0, 5.55, 1.18), height_m=1.98, add_blob=False),
    "rally_blink":  add_sprite_card("LeadRBlk",     r"{sprites['lead']['rally_blink']}",  (0.0, 5.55, 1.18), height_m=1.98, add_blob=False),
    "scheming":     add_sprite_card("LeadScheme",   r"{sprites['lead']['scheming']}",     (0.0, 5.55, 1.18), height_m=1.98, add_blob=False),
}}

rally_map = {{"closed": "rally_closed", "talk_s": "rally_s", "talk_o": "rally_o", "talk_w": "rally_w"}}
prev_lead = None
for f in range(1, {total_frames} + 1):
    in_rally = ({f_esc} <= f < {f_mys})
    m42 = f % 42
    if m42 == 21 or m42 == 24:
        active = "rally_hblink" if in_rally else "half_blink"
    elif m42 in (22, 23):
        active = "rally_blink" if in_rally else "blink"
    elif {f_piv} <= f < {f_pay}:
        active = "scheming"
    else:
        ts = talk_states[f]
        active = rally_map.get(ts, "rally_closed") if in_rally else ts
    if active != prev_lead or f == 1 or f == {total_frames}:
        for k, card in lead_cards.items():
            card.hide_render = (k != active)
            card.keyframe_insert(data_path="hide_render", frame=f)
        prev_lead = active

# Citizen 1 mounted to Cit1Root Empty (all expressions + half/full blinks + single blob move together — ZERO teleporting!)
cit1_root = bpy.data.objects.new("Cit1Root", None)
scene.collection.objects.link(cit1_root)
cit1_spots = [
    (1,            (-0.65,  0.55, 0.0), 8.0),
    ({f_hook_end}, (-2.30, -0.55, 0.0), -16.0),
    ({f_esc},      (-1.15,  2.35, 0.0), 12.0),
    ({f_mys},      (-0.55,  1.95, 0.0), 6.0),
    ({f_pay},      (-0.95,  1.65, 0.0), 4.0),
]
for fr_c1, loc_c1, rz_c1 in cit1_spots:
    cit1_root.location = loc_c1
    cit1_root.rotation_euler = (0.0, 0.0, math.radians(rz_c1))
    cit1_root.keyframe_insert(data_path="location", frame=fr_c1)
    cit1_root.keyframe_insert(data_path="rotation_euler", frame=fr_c1)
set_stepped_keys(cit1_root, ("location", "rotation_euler"))

cit1_cards = {{
    "shock":      add_sprite_card("Cit1Shock",  r"{sprites['cit1']['shock']}",      (0, 0, 0), 1.82, 0.0, add_blob=True,  parent=cit1_root),
    "nervous":    add_sprite_card("Cit1Nerv",   r"{sprites['cit1']['nervous']}",    (0, 0, 0), 1.82, 0.0, add_blob=False, parent=cit1_root),
    "cheer":      add_sprite_card("Cit1Cheer",  r"{sprites['cit1']['cheer']}",      (0, 0, 0), 1.82, 0.0, add_blob=False, parent=cit1_root),
    "skeptical":  add_sprite_card("Cit1Skep",   r"{sprites['cit1']['skeptical']}",  (0, 0, 0), 1.82, 0.0, add_blob=False, parent=cit1_root),
    "dazed":      add_sprite_card("Cit1Dazed",  r"{sprites['cit1']['dazed']}",      (0, 0, 0), 1.82, 0.0, add_blob=False, parent=cit1_root),
    "half_blink": add_sprite_card("Cit1HBlk",   r"{sprites['cit1']['half_blink']}", (0, 0, 0), 1.82, 0.0, add_blob=False, parent=cit1_root),
    "blink":      add_sprite_card("Cit1Blk",    r"{sprites['cit1']['blink']}",      (0, 0, 0), 1.82, 0.0, add_blob=False, parent=cit1_root),
}}
prev_c1 = None
for f in range(1, {total_frames} + 1):
    is_cut_blink = any(abs(f - cf) <= 1 for cf in ({f_hook_end}, {f_esc}, {f_mys}, {f_pay}))
    m38 = (f + 7) % 38
    if is_cut_blink or m38 in (18, 19):
        c1_st = "blink"
    elif m38 in (17, 20):
        c1_st = "half_blink"
    elif f < {f_hook_end}:
        c1_st = "shock"
    elif f < {f_esc}:
        c1_st = "nervous"
    elif f < {f_mys}:
        c1_st = "cheer"
    elif f < {f_piv}:
        c1_st = "skeptical"
    else:
        c1_st = "dazed"
    if c1_st != prev_c1 or f == 1 or f == {total_frames}:
        for k, cd in cit1_cards.items():
            cd.hide_render = (k != c1_st)
            cd.keyframe_insert(data_path="hide_render", frame=f)
        prev_c1 = c1_st

# Citizen 2 mounted to Cit2Root Empty (bakery pained -> rally cheer; ZERO orphan blobs!)
cit2_root = bpy.data.objects.new("Cit2Root", None)
scene.collection.objects.link(cit2_root)
for fr_c2, loc_c2, rz_c2 in ((1, (-2.95, -0.95, 0.0), 14.0), ({f_esc}, (1.55, 2.25, 0.0), -16.0)):
    cit2_root.location = loc_c2
    cit2_root.rotation_euler = (0.0, 0.0, math.radians(rz_c2))
    cit2_root.keyframe_insert(data_path="location", frame=fr_c2)
    cit2_root.keyframe_insert(data_path="rotation_euler", frame=fr_c2)
set_stepped_keys(cit2_root, ("location", "rotation_euler"))

cit2_cards = {{
    "pained": add_sprite_card("Cit2Pain",  r"{sprites['cit2']['pained']}", (0, 0, 0), 1.80, 0.0, add_blob=True,  parent=cit2_root),
    "cheer":  add_sprite_card("Cit2Cheer", r"{sprites['cit2']['cheer']}",  (0, 0, 0), 1.82, 0.0, add_blob=False, parent=cit2_root),
    "blink":  add_sprite_card("Cit2Blk",   r"{sprites['cit2']['blink']}",  (0, 0, 0), 1.82, 0.0, add_blob=False, parent=cit2_root),
}}
prev_c2 = None
for f in range(1, {total_frames} + 1):
    if f < {f_esc}:
        c2_st = "pained"
    elif (f + 12) % 44 in (20, 21, 22):
        c2_st = "blink"
    else:
        c2_st = "cheer"
    if c2_st != prev_c2 or f == 1 or f == {total_frames}:
        for k, cd in cit2_cards.items():
            cd.hide_render = (k != c2_st)
            cd.keyframe_insert(data_path="hide_render", frame=f)
        prev_c2 = c2_st

# Citizen 3 + Extra Crowd + Kid beside Schoolbooks Table
def add_blinking_actor(tag, open_img, blink_img, loc, height_m=1.80, rot_z=0.0, phase_off=0):
    co = add_sprite_card(f"{{tag}}_O", open_img, loc, height_m=height_m, rot_z=rot_z, add_blob=True)
    cb = add_sprite_card(f"{{tag}}_B", blink_img, loc, height_m=height_m, rot_z=rot_z, add_blob=False)
    prev_b = None
    for f in range(1, {total_frames} + 1):
        blk = ((f + phase_off) % 46 in (18, 19, 20))
        if blk != prev_b or f == 1 or f == {total_frames}:
            co.hide_render = blk
            cb.hide_render = not blk
            co.keyframe_insert(data_path="hide_render", frame=f)
            cb.keyframe_insert(data_path="hide_render", frame=f)
            prev_b = blk
    return co, cb

cit3_o, cit3_b = add_blinking_actor("Cit3", r"{sprites['cit3']['cheer']}",   r"{sprites['cit3']['blink']}", (-2.25, 2.65, 0.0), 1.78, 18, 11)
cit4_o, cit4_b = add_blinking_actor("Cit4", r"{sprites['cit2']['cheer']}",   r"{sprites['cit2']['blink']}", (2.65, 2.85, 0.0),  1.80, -24, 29)
cit5_o, cit5_b = add_blinking_actor("Cit5", r"{sprites['cit3']['nervous']}", r"{sprites['cit3']['blink']}", (0.45, 2.60, 0.0),  1.78, -6, 17)

# Kid actor standing cleanly beside Rewritten Schoolbooks desk
kid_o, kid_b = add_blinking_actor("YouthKid", r"{sprites['kid']['shock']}", r"{sprites['kid']['blink']}", (2.15, 0.25, 0.0), 1.48, -10, 5)

# Weight bounce on rally crowd (anchored strictly to exact height_m/2 base)
for f in range(1, {total_frames} + 1, 4):
    bounce = abs(math.sin(f * 0.28)) * 0.055 if ({f_esc} <= f < {f_mys}) else 0.0
    for idx_c, (co, cb, base_z) in enumerate(((cit3_o, cit3_b, 0.89), (cit4_o, cit4_b, 0.90))):
        z_new = base_z + (bounce if idx_c % 2 == 0 else (0.055 - bounce if bounce > 0 else 0.0))
        co.location[2] = z_new
        cb.location[2] = z_new
        co.keyframe_insert(data_path="location", index=2, frame=f)
        cb.keyframe_insert(data_path="location", index=2, frame=f)

# Set 2 Interior Family (Father + Mother + Kid gathered cleanly around Radio!)
fath_cards = {{
    "skeptical": add_sprite_card("FathSkep",  r"{sprites['father']['skeptical']}", (S2X - 0.78, 2.35, 0.0), 1.84, 14, add_blob=True),
    "nervous":   add_sprite_card("FathNerv",  r"{sprites['father']['nervous']}",   (S2X - 0.78, 2.35, 0.0), 1.84, 14, add_blob=False),
    "dazed":     add_sprite_card("FathDazed", r"{sprites['father']['dazed']}",     (S2X - 0.78, 2.35, 0.0), 1.84, 14, add_blob=False),
    "blink":     add_sprite_card("FathBlk",   r"{sprites['father']['blink']}",     (S2X - 0.78, 2.35, 0.0), 1.84, 14, add_blob=False),
}}
prev_f = None
for f in range(1, {total_frames} + 1):
    mid_piv = ({f_piv} + {f_pay}) // 2
    if (f + 5) % 44 in (20, 21, 22):
        fst = "blink"
    elif f < {f_piv} + 18:
        fst = "skeptical"
    elif f < mid_piv:
        fst = "nervous"
    else:
        fst = "dazed"
    if fst != prev_f or f == 1 or f == {total_frames}:
        for k, cd in fath_cards.items():
            cd.hide_render = (k != fst)
            cd.keyframe_insert(data_path="hide_render", frame=f)
        prev_f = fst

mom_o, mom_b = add_blinking_actor("Set2Mom", r"{sprites['mother']['shock']}", r"{sprites['mother']['blink']}", (S2X - 1.52, 2.55, 0.0), 1.78, 18, 19)
lkid_o, lkid_b = add_blinking_actor("Set2Kid", r"{sprites['kid']['dazed']}", r"{sprites['kid']['blink']}", (S2X - 0.12, 1.95, 0.0), 1.44, -14, 9)

# 2D Cartoon FX Cards synced to story beats (placed clearly above Cit1Root / stage / radio)
fx_shock    = add_sprite_card("FxShock",    r"{textures['fx_shock']}",    (-0.65, 0.50, 1.86), height_m=0.62, width_ratio=1.0, emit=0.55, add_blob=False)
fx_burst    = add_sprite_card("FxBurst",    r"{textures['fx_burst']}",    (0.0, 5.45, 2.95),   height_m=1.15, width_ratio=1.0, emit=0.60, add_blob=False)
fx_question = add_sprite_card("FxQuestion", r"{textures['fx_question']}", (-0.55, 1.95, 1.95), height_m=0.65, width_ratio=1.0, emit=0.65, add_blob=False)
fx_wave     = add_sprite_card("FxWave",     r"{textures['fx_wave']}",     (S2X + 0.12, 2.18, 1.65), height_m=0.88, rot_z=180.0, width_ratio=1.0, emit=0.70, add_blob=False)

for f in range(1, {total_frames} + 1, 2):
    fx_shock.hide_render    = not (4 <= f <= {f_hook_end})
    fx_burst.hide_render    = not ({f_esc} <= f <= {f_esc} + 18)
    fx_question.hide_render = not ({f_mys} <= f <= {f_piv})
    fx_wave.hide_render     = not ({f_piv} <= f <= {f_pay} and (f % 16 < 11))
    for fxo in (fx_shock, fx_burst, fx_question, fx_wave):
        fxo.keyframe_insert(data_path="hide_render", frame=f)

# Force CONSTANT stepped interpolation on ALL hide_render curves across the entire scene!
for obj_anim in scene.objects:
    set_stepped_keys(obj_anim, ("hide_render",))

# ---------------- Lighting ----------------
sun_data = bpy.data.lights.new("KeySun", type='SUN')
sun_data.energy = 2.8 if is_golden else 3.6
sun_data.color = (1.0, 0.84, 0.64) if is_golden else (1.0, 0.96, 0.89)
sun_obj = bpy.data.objects.new("KeySun", sun_data)
scene.collection.objects.link(sun_obj)
sun_obj.rotation_euler = (math.radians(52), math.radians(-22), math.radians(38))

fill_data = bpy.data.lights.new("CoolFill", type='AREA')
fill_data.energy = 850
fill_data.size = 16.0
fill_data.color = (0.48, 0.52, 0.94)
fill_obj = bpy.data.objects.new("CoolFill", fill_data)
scene.collection.objects.link(fill_obj)
fill_obj.location = (-8.0, -7.0, 9.0)
fill_obj.rotation_euler = (math.radians(52), 0, math.radians(-38))

int_lamp = bpy.data.lights.new("ParlorSpot", type='SPOT')
int_lamp.energy = 1900
int_lamp.spot_size = math.radians(65)
int_lamp.spot_blend = 0.45
int_lamp.color = (1.0, 0.86, 0.64)
int_obj = bpy.data.objects.new("ParlorSpot", int_lamp)
scene.collection.objects.link(int_obj)
int_obj.location = (S2X - 2.2, 0.1, 4.4)
int_obj.rotation_euler = (math.radians(52), math.radians(-18), math.radians(-25))

# ---------------- Camera Grammar (Beat-Driven Show-Don't-Tell Cuts & Creeping Push-Ins) ----------------
cam_data = bpy.data.cameras.new("MainCam")
cam_data.lens = 40.0
cam_data.dof.use_dof = True
cam_data.dof.aperture_fstop = 3.2
cam_obj = bpy.data.objects.new("MainCam", cam_data)
scene.collection.objects.link(cam_obj)
scene.camera = cam_obj

target = bpy.data.objects.new("CamTarget", None)
scene.collection.objects.link(target)
track = cam_obj.constraints.new('TRACK_TO')
track.target = target
track.track_axis = 'TRACK_NEGATIVE_Z'
track.up_axis = 'UP_Y'

# Beat 2 Focus Target frames full Bakery + "BROT 1,000,000 RM" + Cash Wheelbarrow cleanly!
if topic_type == "hitler":
    b2_pos0, b2_tgt0, b2_lens0, b2_dof0, b2_f0 = (-1.15, -6.20, 2.05), (-2.65, -0.45, 1.05), 29.0, 6.0, 5.6
    b2_pos1, b2_tgt1, b2_lens1, b2_dof1, b2_f1 = (-1.30, -5.10, 1.75), (-2.60, -0.45, 1.05), 32.0, 4.9, 4.5
    b3b_pos0, b3b_tgt0, b3b_lens0, b3b_dof0, b3b_f0 = (2.15, -3.95, 1.75), (2.95, 0.25, 1.00), 34.0, 4.3, 3.6
    b3b_pos1, b3b_tgt1, b3b_lens1, b3b_dof1, b3b_f1 = (2.30, -3.10, 1.62), (2.95, 0.25, 1.00), 37.0, 3.5, 3.0
    b4_pos0, b4_tgt0, b4_lens0, b4_dof0, b4_f0 = (-2.40, -6.50, 4.40), (-0.20, 12.00, 6.20), 27.0, 16.0, 8.0
    b4_pos1, b4_tgt1, b4_lens1, b4_dof1, b4_f1 = (-1.65, -4.90, 3.60), (-0.20, 10.50, 5.20), 30.0, 13.0, 6.4
else:
    b2_pos0, b2_tgt0, b2_lens0, b2_dof0, b2_f0 = (-3.40, -7.80, 4.80), (0.00, 6.20, 2.50), 32.0, 14.2, 8.0
    b2_pos1, b2_tgt1, b2_lens1, b2_dof1, b2_f1 = (-2.00, -5.40, 3.60), (0.00, 6.20, 2.35), 35.0, 11.8, 7.0
    b3b_pos0, b3b_tgt0, b3b_lens0, b3b_dof0, b3b_f0 = (-0.85, 2.00, 2.38), (0.00, 5.55, 2.40), 46.0, 3.6, 2.6
    b3b_pos1, b3b_tgt1, b3b_lens1, b3b_dof1, b3b_f1 = (-0.30, 2.75, 2.50), (0.00, 5.55, 2.45), 52.0, 2.9, 2.4
    b4_pos0, b4_tgt0, b4_lens0, b4_dof0, b4_f0 = (-2.40, -2.40, 1.75), (-0.55, 1.95, 1.38), 44.0, 4.8, 2.8
    b4_pos1, b4_tgt1, b4_lens1, b4_dof1, b4_f1 = (-1.65, -1.20, 1.62), (-0.55, 1.95, 1.38), 48.0, 3.3, 2.4

SHOT_KEYS = [
    # 1. Hook CU on shocked newspaper citizen
    (1,               (-0.95, -2.55, 1.42), (-0.65, 0.55, 1.25), 46.0, 3.1, 2.4, False),
    ({f_hook_end}-1,  (-0.70, -1.90, 1.46), (-0.65, 0.55, 1.30), 50.0, 2.5, 2.4, False),
    # 2. Setting: Show Hyperinflation / Street Context
    ({f_hook_end},    b2_pos0, b2_tgt0, b2_lens0, b2_dof0, b2_f0, True),
    ({f_esc}-1,       b2_pos1, b2_tgt1, b2_lens1, b2_dof1, b2_f1, False),
    # 3A. Escalation MS: Orator + Banners + Columns + Spotlights
    ({f_esc},         (-1.15, 0.75, 2.35),  (0.00, 5.55, 2.38), 38.0, 4.9, 3.2, True),
    ({f_esc_mid}-1,   (-0.55, 1.65, 2.45),  (0.00, 5.55, 2.44), 43.0, 4.0, 2.8, False),
    # 3B. Escalation Mid-Cut: Show Rewritten Schoolbooks & Youth
    ({f_esc_mid},     b3b_pos0, b3b_tgt0, b3b_lens0, b3b_dof0, b3b_f0, True),
    ({f_mys}-1,       b3b_pos1, b3b_tgt1, b3b_lens1, b3b_dof1, b3b_f1, False),
    # 4. Mystery Beat: Show Town Rooftop Radio Tower & Glowing Houses
    ({f_mys},         b4_pos0, b4_tgt0, b4_lens0, b4_dof0, b4_f0, True),
    ({f_piv}-1,       b4_pos1, b4_tgt1, b4_lens1, b4_dof1, b4_f1, False),
    # 5. Pivot Hard Cut: Full Family + Volksempfaenger Radio + Parlor Window & Rug!
    ({f_piv},         (S2X - 0.30, -3.20, 1.65), (S2X - 0.20, 2.35, 1.25), 29.0, 5.6, 4.2, True),
    ({f_pay}-1,       (S2X - 0.05, -2.05, 1.55), (S2X - 0.05, 2.45, 1.28), 33.0, 4.5, 3.4, False),
    # 6. Payoff & Closing Pull-out across synchronized Plaza
    ({f_pay},         (-2.80, -6.50, 4.20), (0.00, 5.20, 2.25), 34.0, 12.0, 5.8, True),
    ({total_frames},  (-1.80, -4.80, 3.40), (0.00, 5.20, 2.15), 38.0, 10.2, 5.2, False),
]
'''

    py_tail = f'''
cut_frames = set()
for fr, pos, tgt, lens, dof_d, fstop, is_cut in SHOT_KEYS:
    fr = max(1, min({total_frames}, fr))
    cam_obj.location = pos
    cam_obj.keyframe_insert(data_path="location", frame=fr)
    target.location = tgt
    target.keyframe_insert(data_path="location", frame=fr)
    cam_data.lens = lens
    cam_data.keyframe_insert(data_path="lens", frame=fr)
    cam_data.dof.focus_distance = dof_d
    cam_data.keyframe_insert(data_path="dof.focus_distance", frame=fr)
    cam_data.dof.aperture_fstop = fstop
    cam_data.keyframe_insert(data_path="dof.aperture_fstop", frame=fr)
    if is_cut:
        cut_frames.add(fr)

for holder in (cam_obj, target, cam_data):
    if holder.animation_data and holder.animation_data.action:
        for fc in holder.animation_data.action.fcurves:
            kps = fc.keyframe_points
            for idx_k, kp in enumerate(kps):
                nxt_fr = int(round(kps[idx_k + 1].co[0])) if idx_k + 1 < len(kps) else -1
                kp.interpolation = 'CONSTANT' if nxt_fr in cut_frames else 'BEZIER'

# ---------------- Compositor: Ink + Haze + Bloom + Grade + Vignette ----------------
scene.use_nodes = True
ct = scene.node_tree
cn = ct.nodes
cl = ct.links
cn.clear()

rl = cn.new('CompositorNodeRLayers')
comp = cn.new('CompositorNodeComposite')

mist_mul = cn.new('CompositorNodeMath')
mist_mul.operation = 'MULTIPLY'
mist_mul.inputs[1].default_value = 0.40
cl.new(rl.outputs['Mist'], mist_mul.inputs[0])

mix_haze = cn.new('CompositorNodeMixRGB')
mix_haze.blend_type = 'MIX'
mix_haze.inputs[2].default_value = horizon_col
cl.new(mist_mul.outputs['Value'], mix_haze.inputs['Fac'])
cl.new(rl.outputs['Image'], mix_haze.inputs['Image'])

sob_norm = cn.new('CompositorNodeFilter')
sob_norm.filter_type = 'SOBEL'
cl.new(rl.outputs['Normal'], sob_norm.inputs['Image'])

norm_sub = cn.new('CompositorNodeMath')
norm_sub.operation = 'SUBTRACT'
norm_sub.inputs[1].default_value = 0.34
cl.new(sob_norm.outputs['Image'], norm_sub.inputs[0])

norm_gain = cn.new('CompositorNodeMath')
norm_gain.operation = 'MULTIPLY'
norm_gain.use_clamp = True
norm_gain.inputs[1].default_value = 4.5
cl.new(norm_sub.outputs['Value'], norm_gain.inputs[0])

sob_mist = cn.new('CompositorNodeFilter')
sob_mist.filter_type = 'SOBEL'
cl.new(rl.outputs['Mist'], sob_mist.inputs['Image'])

mist_sub = cn.new('CompositorNodeMath')
mist_sub.operation = 'SUBTRACT'
mist_sub.inputs[1].default_value = 0.035
cl.new(sob_mist.outputs['Image'], mist_sub.inputs[0])

mist_gain = cn.new('CompositorNodeMath')
mist_gain.operation = 'MULTIPLY'
mist_gain.use_clamp = True
mist_gain.inputs[1].default_value = 14.0
cl.new(mist_sub.outputs['Value'], mist_gain.inputs[0])

edge_max = cn.new('CompositorNodeMath')
edge_max.operation = 'MAXIMUM'
edge_max.use_clamp = True
cl.new(norm_gain.outputs['Value'], edge_max.inputs[0])
cl.new(mist_gain.outputs['Value'], edge_max.inputs[1])

crypto = cn.new('CompositorNodeCryptomatteV2')
crypto.source = 'RENDER'
crypto.layer_name = 'ViewLayer.CryptoObject'
crypto.matte_id = ",".join(NOINK_NAMES)
cl.new(rl.outputs['Image'], crypto.inputs['Image'])

noink_dilate = cn.new('CompositorNodeDilateErode')
noink_dilate.mode = 'STEP'
noink_dilate.distance = 1
cl.new(crypto.outputs['Matte'], noink_dilate.inputs['Mask'])

inv_noink = cn.new('CompositorNodeMath')
inv_noink.operation = 'SUBTRACT'
inv_noink.use_clamp = True
inv_noink.inputs[0].default_value = 1.0
cl.new(noink_dilate.outputs['Mask'], inv_noink.inputs[1])

ink_fac = cn.new('CompositorNodeMath')
ink_fac.operation = 'MULTIPLY'
ink_fac.use_clamp = True
cl.new(edge_max.outputs['Value'], ink_fac.inputs[0])
cl.new(inv_noink.outputs['Value'], ink_fac.inputs[1])

ink_opacity = cn.new('CompositorNodeMath')
ink_opacity.operation = 'MULTIPLY'
ink_opacity.use_clamp = True
ink_opacity.inputs[1].default_value = 0.85
cl.new(ink_fac.outputs['Value'], ink_opacity.inputs[0])

mix_ink = cn.new('CompositorNodeMixRGB')
mix_ink.blend_type = 'MIX'
mix_ink.inputs[2].default_value = (0.043, 0.039, 0.047, 1.0)
cl.new(ink_opacity.outputs['Value'], mix_ink.inputs['Fac'])
cl.new(mix_haze.outputs['Image'], mix_ink.inputs['Image'])

glare = cn.new('CompositorNodeGlare')
glare.glare_type = 'FOG_GLOW'
glare.quality = 'LOW'
glare.threshold = 1.05
glare.size = 6
glare.mix = 0.0
cl.new(mix_ink.outputs['Image'], glare.inputs['Image'])

cb = cn.new('CompositorNodeColorBalance')
cb.correction_method = 'LIFT_GAMMA_GAIN'
cb.lift = (1.01, 0.995, 1.015)
cb.gamma = (1.02, 1.01, 0.995)
cb.gain = (1.04, 1.02, 0.98)
cl.new(glare.outputs['Image'], cb.inputs['Image'])

# Pre-baked static vignette (zero per-frame blur overhead!)
vig_img_node = cn.new('CompositorNodeImage')
vig_img_node.image = bpy.data.images.load(r"{textures['vignette']}")
vig_scale = cn.new('CompositorNodeScale')
vig_scale.space = 'RENDER_SIZE'
vig_scale.frame_method = 'STRETCH'
cl.new(vig_img_node.outputs['Image'], vig_scale.inputs['Image'])

final_mul = cn.new('CompositorNodeMixRGB')
final_mul.blend_type = 'MULTIPLY'
final_mul.inputs['Fac'].default_value = 0.85
cl.new(cb.outputs['Image'], final_mul.inputs[1])
cl.new(vig_scale.outputs['Image'], final_mul.inputs[2])

cl.new(final_mul.outputs['Image'], comp.inputs['Image'])

# 4-frame White Hook Flash
for df, ex_val in ((0, 3.0), (1, 1.9), (2, 0.9), (3, 0.3)):
    fr_f = min({total_frames}, {f_hook_end} + df)
    scene.view_settings.exposure = ex_val
    scene.view_settings.keyframe_insert(data_path="exposure", frame=fr_f)
for fr_ok in (max(1, {f_hook_end} - 1), min({total_frames}, {f_hook_end} + 4)):
    scene.view_settings.exposure = 0.0
    scene.view_settings.keyframe_insert(data_path="exposure", frame=fr_ok)

print("[*] Rendering Detailed Show-Don't-Tell 3D Toon World in Blender 4.2 EEVEE-Next...")
bpy.ops.render.render(animation=True)
print("[+] 3D Toon World render complete ->", r"{out_raw}")
'''

    py_code = py_head + "\n" + py_world_body + "\n" + py_cast_funcs + "\n" + py_cast_and_cam + "\n" + py_tail

    with open(blend_py, "w", encoding="utf-8") as f:
        f.write(py_code)

    print(f"[*] Launching Blender 4.2 EEVEE-Next ({total_frames} frames @ 720x1280 30fps)...")
    res = subprocess.run([BLENDER_EXE, "--background", "--python", blend_py], capture_output=True, text=True)
    if res.returncode == 0 and os.path.exists(out_raw):
        print(f"[+] 3D Toon World rendered: {out_raw}")
        return out_raw
    else:
        print(f"[!] Blender render note ({res.returncode}): {res.stderr[-500:]}")
        return ""
