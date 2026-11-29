"""
Blender 4.2 3D Toon World & Character Stage Animator (Polished Pipeline)
Implements the claude-animated-shorts SKILL.md, STYLE_BIBLE.md, & measured look reports in Blender 4.2 EEVEE-Next:
- Hand-painted HD textures (paint.ts: organic cobble setts, ochre planks, shuttered facades, tiled roofs, grass, parlor)
- Two-tone stylized toon lighting (warm lit faces + cool violet-blue shadows) + Blender World Mist aerial haze
- 3D architectural relief (stone plinths, overhanging tiled eaves, window sills/hoods, chimneys, folded banners, multi-lobe smooth trees)
- Crisp screen-space Compositor Ink outlines (Normal + Mist Sobel, NOINK masked for 2D cast) + FOG_GLOW bloom + S-curve grade + vignette
- Whisper-driven 30fps character lip-sync, 4-frame eye blinks, 2D FX sprites, contact shadow blobs, & multi-set hard-cut camera beats
"""

import os
import math
import random
import subprocess
from typing import Dict, Any, List, Tuple
from PIL import Image, ImageDraw
from config import BASE_DIR, OUTPUT_DIR, ASSETS_DIR
import toon_cast

BLENDER_EXE = r"C:\Program Files\Blender Foundation\Blender 4.2\blender.exe"


def _make_blob_tex(path: str):
    """Soft radial multiply contact shadow blob matching toon.ts fxBlob."""
    if os.path.exists(path):
        return
    S = 128
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    px = im.load()
    for y in range(S):
        for x in range(S):
            r = math.hypot(x - 63.5, y - 63.5) / 63.5
            if r >= 1.0:
                a = 0
            else:
                a = int(170 * ((1.0 - r) ** 2.2))
            px[x, y] = (22, 18, 34, a)
    im.save(path)


def generate_painted_textures(tex_dir: str) -> Dict[str, str]:
    """Generates painted HD textures (paint.ts port) with jittered tones and soft seams."""
    os.makedirs(tex_dir, exist_ok=True)
    paths = {}
    rng = random.Random(42)

    # 1. CobbleHD: organic staggered granite setts (NO harsh bathroom-tile grid!)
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
                    # Subtle top sunlit bevel + soft bottom shade
                    d.line([(bx + 6, by + 2), (bx + bw - 6, by + 2)], fill=(255, 248, 232, 65), width=2)
                    d.line([(bx + 6, by + bh - 2), (bx + bw - 6, by + bh - 2)], fill=(70, 58, 45, 55), width=2)
                x += w
        # Subtle pebbles
        for _ in range(140):
            px, py = rng.randint(0, S - 1), rng.randint(0, S - 1)
            pr = rng.randint(2, 4)
            pc = (95, 78, 58, 130) if rng.random() < 0.4 else (240, 228, 200, 170)
            d.ellipse([px - pr, py - pr, px + pr, py + pr], fill=pc)
        im.save(cob_path)
    paths["cobble"] = cob_path

    # 2. PlanksHD: warm ochre wooden deck/floorboards with grain & nails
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
            # Soft wood grain
            for _ in range(4):
                gy = y0 + rng.randint(12, bh - 12)
                d.line([(0, gy), (S, gy + rng.randint(-6, 6))], fill=(120, 74, 38, 45), width=2)
            # Lip highlight & crisp thin dark board gap
            d.rectangle([0, y0 + 4, S, y0 + 8], fill=(255, 232, 200, 45))
            d.rectangle([0, y0, S, y0 + 5], fill=(74, 47, 28, 235))
            jx = rng.randint(120, S - 120)
            d.rectangle([jx, y0, jx + 5, y0 + bh], fill=(74, 47, 28, 235))
            for nx in (jx - 18, jx + 22):
                d.ellipse([nx - 4, y0 + bh // 2 - 4, nx + 4, y0 + bh // 2 + 4], fill=(58, 34, 18, 220))
        im.save(planks_path)
    paths["planks"] = planks_path

    # 3. Painted European Shuttered Facades (cream, ochre, brick, half-timber)
    facade_specs = {
        "fac_cream": ("#ecdab2", "#3f6fb5", False, False),
        "fac_ochre": ("#d8a95f", "#2f6a43", False, False),
        "fac_terra": ("#c47a5c", "#2f5f6a", False, False),
        "fac_timber": ("#efdcb8", "#5a3b2a", True, False),
        "fac_brick": ("#c0583a", "#2f5f6a", False, True),
    }
    for key, (wall_hex, shut_hex, timber, is_brick) in facade_specs.items():
        fp = os.path.join(tex_dir, f"{key}_hd.png")
        if not os.path.exists(fp):
            W, H = 512, 768
            wh = tuple(int(wall_hex.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)) + (255,)
            sh = tuple(int(shut_hex.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)) + (255,)
            im = Image.new("RGBA", (W, H), (228, 210, 182, 255) if is_brick else wh)
            d = ImageDraw.Draw(im, "RGBA")
            if is_brick:
                bw, bh = 32, 14
                for r_i, y in enumerate(range(0, H, bh)):
                    off = (bw // 2) if r_i % 2 else 0
                    for x in range(-bw, W + bw, bw):
                        jit = rng.randint(-16, 16)
                        bc = (max(60, min(230, 192 + jit)), max(35, min(140, 88 + jit // 2)), max(25, min(110, 58 + jit // 2)), 255)
                        d.rectangle([x + off + 1, y + 1, x + off + bw - 2, y + bh - 2], fill=bc)
            else:
                for _ in range(16):
                    bx, by = rng.randint(0, W), rng.randint(0, H)
                    br = rng.randint(35, 95)
                    tint = (255, 255, 255, 16) if rng.random() > 0.5 else (110, 85, 60, 14)
                    d.ellipse([bx - br, by - br, bx + br, by + br], fill=tint)

            if timber:
                # Half-timber beams
                tc = (110, 74, 48, 255)
                d.rectangle([0, 0, 18, H], fill=tc)
                d.rectangle([W - 18, 0, W, H], fill=tc)
                d.rectangle([0, 0, W, 18], fill=tc)
                d.rectangle([0, H // 2 - 9, W, H // 2 + 9], fill=tc)
                d.rectangle([W // 2 - 9, 0, W // 2 + 9, H // 2], fill=tc)

            # 2 floors x 2 shuttered windows + center ground door
            win_centers = [(135, 210), (377, 210), (135, 520), (377, 520)]
            for idx_w, (cx, cy) in enumerate(win_centers):
                ww, wh_px = 86, 130
                x0, y0 = cx - ww // 2, cy - wh_px // 2
                # Shutters flanking window
                for sx in (x0 - 44, x0 + ww + 4):
                    d.rectangle([sx, y0, sx + 40, y0 + wh_px], fill=sh, outline=(40, 30, 38, 210), width=3)
                    for ly in range(y0 + 14, y0 + wh_px - 8, 16):
                        d.line([(sx + 6, ly), (sx + 34, ly)], fill=(25, 20, 28, 120), width=2)
                # White trim + sky-blue painted glass + diagonal glint + mullions
                d.rectangle([x0 - 5, y0 - 5, x0 + ww + 5, y0 + wh_px + 5], fill=(244, 239, 226, 255), outline=(45, 34, 42, 220), width=3)
                d.rectangle([x0, y0, x0 + ww, y0 + wh_px], fill=(92, 162, 218, 255))
                d.polygon([(x0 + 8, y0 + 70), (x0 + 52, y0 + 10), (x0 + 72, y0 + 10), (x0 + 8, y0 + 105)], fill=(210, 240, 255, 130))
                d.rectangle([cx - 3, y0, cx + 3, y0 + wh_px], fill=(244, 239, 226, 255))
                d.rectangle([x0, cy - 3, x0 + ww, cy + 3], fill=(244, 239, 226, 255))
                d.rectangle([x0 - 10, y0 + wh_px, x0 + ww + 10, y0 + wh_px + 10], fill=(230, 220, 203, 255), outline=(45, 34, 42, 200), width=2)
            # Arched wooden front door at bottom center
            dx, dy = W // 2, H
            d.rounded_rectangle([dx - 46, dy - 165, dx + 46, dy + 20], radius=46, fill=(233, 226, 212, 255), outline=(50, 38, 42, 220), width=3)
            d.rounded_rectangle([dx - 38, dy - 157, dx + 38, dy + 20], radius=38, fill=(122, 74, 44, 255))
            d.ellipse([dx + 18, dy - 82, dx + 28, dy - 72], fill=(232, 196, 90, 255))
            im.save(fp)
        paths[key] = fp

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

    # 5. Radio Face v2 (Bakelite + woven speaker cloth + glowing amber dial)
    rad_path = os.path.join(tex_dir, "radio_face_v2.png")
    if not os.path.exists(rad_path):
        S = 512
        im = Image.new("RGBA", (S, S), (72, 48, 36, 255))
        d = ImageDraw.Draw(im, "RGBA")
        d.rounded_rectangle([14, 14, S - 14, S - 14], radius=24, fill=(78, 52, 38, 255), outline=(28, 20, 18, 255), width=8)
        d.ellipse([106, 54, 406, 314], fill=(34, 25, 21, 255), outline=(218, 178, 102, 255), width=7)
        for x in range(134, 382, 22):
            d.line([(x, 72), (x, 296)], fill=(182, 142, 78, 210), width=5)
        for y in range(96, 280, 32):
            d.line([(124, y), (388, y)], fill=(140, 106, 58, 120), width=3)
        # Dial window + red needle + 3 Bakelite rotary knobs
        d.rounded_rectangle([118, 344, 394, 404], radius=10, fill=(255, 208, 92, 255), outline=(28, 20, 14, 255), width=5)
        for tx in range(142, 374, 22):
            d.line([(tx, 354), (tx, 370)], fill=(110, 62, 22, 190), width=3)
        d.line([(248, 348), (248, 400)], fill=(215, 36, 36, 255), width=6)
        for kx in (148, 256, 364):
            d.ellipse([kx - 26, 424, kx + 26, 476], fill=(34, 28, 26, 255), outline=(210, 175, 110, 255), width=4)
            d.line([(kx, 450), (kx + 12, 434)], fill=(235, 220, 190, 255), width=4)
        im.save(rad_path)
    paths["radio_face"] = rad_path

    # 6. Cozy 1930s Parlor Wallpaper + Wainscoting
    wall_path = os.path.join(tex_dir, "parlor_wall.png")
    if not os.path.exists(wall_path):
        S = 512
        im = Image.new("RGBA", (S, S), (222, 198, 158, 255))
        d = ImageDraw.Draw(im, "RGBA")
        for x in range(0, S, 32):
            d.rectangle([x, 0, x + 14, S], fill=(208, 182, 140, 255))
        # Dark oak lower wainscoting
        d.rectangle([0, int(S * 0.68), S, S], fill=(112, 74, 46, 255))
        d.rectangle([0, int(S * 0.66), S, int(S * 0.69)], fill=(78, 50, 30, 255))
        for px in range(16, S, 128):
            d.rectangle([px, int(S * 0.72), px + 96, S - 18], outline=(78, 50, 30, 255), width=4)
        im.save(wall_path)
    paths["parlor_wall"] = wall_path

    # 7. GrassHD + Contact Blob + FX Sprites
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

    for fxk in ("burst", "wave", "shock", "note", "dollar"):
        fp = os.path.join(tex_dir, f"fx_{fxk}.png")
        if not os.path.exists(fp):
            toon_cast.render_fx_card(fp, fxk)
        paths[f"fx_{fxk}"] = fp

    return paths


def prepare_cast_sprites(cast_dir: str, topic_type: str) -> Dict[str, Any]:
    """Generates rich lip-sync + blink sprite sheets for every story archetype."""
    os.makedirs(cast_dir, exist_ok=True)
    sprites: Dict[str, Any] = {}

    if topic_type == "hitler":
        sp_kw = dict(jacket="#52493f", pants="#34302a", hat="officer_cap", belt="#2b2620", tie="#26221e", prop="mic", facing=1, seed=3)
        c1_kw = dict(jacket="#3f6fb5", pants="#343a48", hat="fedora", vest="#2c4875", tie="#8e3b46", prop="newspaper", facing=-1, seed=7)
        c2_kw = dict(jacket="#8a5a3c", pants="#343a48", hat="cap", vest="#593a27", facing=1, seed=11)
        c3_kw = dict(jacket="#4a7558", pants="#343a48", hat="hair", glasses=True, moustache="#3a2a20", facing=-1, seed=14)
    elif topic_type == "bank":
        sp_kw = dict(jacket="#2d4a78", pants="#242936", hat="tophat", vest="#1f3254", tie="#b83b3b", prop="dollar", facing=1, seed=5)
        c1_kw = dict(jacket="#4a3b52", pants="#242936", hat="hair", glasses=True, vest="#2e2433", tie="#3c5280", facing=-1, seed=9)
        c2_kw = dict(jacket="#627852", pants="#242936", hat="fedora", tie="#2e4a38", facing=1, seed=12)
        c3_kw = dict(jacket="#8c443a", pants="#242936", hat="hair", facing=-1, seed=16)
    else:
        sp_kw = dict(jacket="#8c3b4a", pants="#343a48", hat="tophat", vest="#59222d", tie="#d4a441", prop="megaphone", facing=1, seed=2)
        c1_kw = dict(jacket="#3f6fb5", pants="#343a48", hat="fedora", tie="#8e3b46", facing=-1, seed=6)
        c2_kw = dict(jacket="#b5653f", pants="#343a48", hat="cap", vest="#7d4327", facing=1, seed=8)
        c3_kw = dict(jacket="#5d7a3a", pants="#343a48", hat="hair", glasses=True, facing=-1, seed=15)

    # Lead Speaker: 5 frame-locked states (closed, talk_small, talk_wide, shout_wave, blink)
    sprites["lead"] = {
        "closed": toon_cast.render_character_card(os.path.join(cast_dir, "lead_closed.png"), expr="stern", mouth_override="dash", **sp_kw),
        "talk_s": toon_cast.render_character_card(os.path.join(cast_dir, "lead_talk_s.png"), expr="stern", mouth_override="talk_small", **sp_kw),
        "talk_w": toon_cast.render_character_card(os.path.join(cast_dir, "lead_talk_w.png"), expr="stern", mouth_override="talk_wide", **sp_kw),
        "cheer":  toon_cast.render_character_card(os.path.join(cast_dir, "lead_cheer.png"), expr="laugh", wave=0.8, **sp_kw),
        "blink":  toon_cast.render_character_card(os.path.join(cast_dir, "lead_blink.png"), expr="stern", blink=True, mouth_override="dash", **sp_kw),
    }

    # Crowd / Reaction Cast (open + blink + alternate pose)
    sprites["cit1"] = {
        "open":  toon_cast.render_character_card(os.path.join(cast_dir, "cit1_open.png"), expr="shock", **c1_kw),
        "blink": toon_cast.render_character_card(os.path.join(cast_dir, "cit1_blink.png"), expr="nervous", blink=True, **c1_kw),
    }
    sprites["cit2"] = {
        "open":  toon_cast.render_character_card(os.path.join(cast_dir, "cit2_open.png"), expr="grin", wave=0.85, **c2_kw),
        "blink": toon_cast.render_character_card(os.path.join(cast_dir, "cit2_blink.png"), expr="smile", blink=True, wave=0.65, **c2_kw),
    }
    sprites["cit3"] = {
        "open":  toon_cast.render_character_card(os.path.join(cast_dir, "cit3_open.png"), expr="nervous", mode="stroll", phase=0.25, **c3_kw),
        "blink": toon_cast.render_character_card(os.path.join(cast_dir, "cit3_blink.png"), expr="neutral", blink=True, mode="stroll", phase=0.75, **c3_kw),
    }
    sprites["listener"] = {
        "shock": toon_cast.render_character_card(os.path.join(cast_dir, "list_shock.png"), expr="shock", wave=0.25, **{**c1_kw, "prop": None, "facing": 1}),
        "blink": toon_cast.render_character_card(os.path.join(cast_dir, "list_blink.png"), expr="nervous", blink=True, **{**c1_kw, "prop": None, "facing": 1}),
    }

    return sprites


def _build_word_talk_frames(words: List[Dict[str, Any]], total_frames: int, fps: int = 30) -> List[str]:
    """Maps spoken words onto per-frame mouth states (closed / talk_s / talk_w) on ones."""
    states = ["closed"] * (total_frames + 1)
    for w in words:
        f0 = max(1, int(round(w["start"] * fps)) + 1)
        f1 = min(total_frames, int(round(w["end"] * fps)) + 1)
        for f in range(f0, f1 + 1):
            phase = (f - f0) % 6
            states[f] = "talk_w" if phase in (1, 2, 4) else "talk_s"
    return states


def render_blender_toon_world(
    script: Dict[str, Any],
    duration: float,
    words: List[Dict[str, Any]] = None,
    beat_timings: Dict[str, Tuple[float, float]] = None,
) -> str:
    """Builds and renders the polished 3D painted toon world in Blender 4.2 EEVEE-Next @ 1080x1920 30fps."""
    script_id = script.get("id", "custom_short")
    style = script.get("style", "tall_tale_3d")
    full_text = (script.get("title", "") + " " + script.get("full_narration", "")).lower()

    if any(k in full_text for k in ["hitler", "1933", "weimar", "propaganda", "volksempf"]):
        topic_type = "hitler"
    elif "bank" in full_text and ("$1" in full_text or "dollar" in full_text):
        topic_type = "bank"
    else:
        topic_type = "general"

    tex_dir = os.path.abspath(os.path.join(str(ASSETS_DIR), "toon_textures"))
    cast_dir = os.path.abspath(os.path.join(str(ASSETS_DIR), f"cast_{script_id}"))
    textures = generate_painted_textures(tex_dir)
    sprites = prepare_cast_sprites(cast_dir, topic_type)

    out_raw = os.path.abspath(os.path.join(str(OUTPUT_DIR), f"raw_3d_{script_id}.mp4"))
    blend_py = os.path.abspath(os.path.join(str(OUTPUT_DIR), f"scene_{script_id}.py"))

    FPS = 30
    total_frames = max(90, int(math.ceil(duration * FPS)))
    is_golden = (style == "night_file_3d") or (topic_type == "hitler")

    # Compute exact beat frame boundaries locked to spoken narration
    bt = beat_timings or {}
    def beat_frame(name: str, default_frac: float) -> int:
        if name in bt:
            return max(1, min(total_frames, int(round(bt[name][0] * FPS)) + 1))
        return max(1, min(total_frames, int(round(default_frac * total_frames)) + 1))

    f_hook_end = beat_frame("setting", 0.16)
    f_esc = beat_frame("escalation", 0.34)
    f_mys = beat_frame("mystery", 0.56)
    f_piv = beat_frame("pivot", 0.68)
    f_pay = beat_frame("payoff", 0.88)

    # Ensure strictly monotonic shot keyframes with breathing room
    f_hook_end = max(24, min(total_frames - 60, f_hook_end))
    f_esc = max(f_hook_end + 18, min(total_frames - 45, f_esc))
    f_mys = max(f_esc + 18, min(total_frames - 30, f_mys))
    f_piv = max(f_mys + 12, min(total_frames - 18, f_piv))
    f_pay = max(f_piv + 18, min(total_frames - 10, f_pay))

    talk_states = _build_word_talk_frames(words or [], total_frames, FPS)

    py_code = f'''import bpy
import math
import os

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# Full Native 1080x1920 Vertical @ 30 FPS (STYLE_BIBLE standard)
scene.render.resolution_x = 1080
scene.render.resolution_y = 1920
scene.render.resolution_percentage = 100
scene.render.fps = {FPS}
scene.frame_start = 1
scene.frame_end = {total_frames}
scene.render.engine = 'BLENDER_EEVEE_NEXT'

if hasattr(scene.eevee, 'taa_render_samples'):
    scene.eevee.taa_render_samples = 8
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

# ---------------- World Sky + Mist (lights.ts & depth.md look) ----------------
is_golden = {repr(is_golden)}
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
    # Golden sunset / twilight sky (#ffd08a horizon -> #6a4f8c zenith)
    w_ramp.color_ramp.elements[0].position = 0.0
    w_ramp.color_ramp.elements[0].color = (1.0, 0.78, 0.50, 1.0)
    el_mid = w_ramp.color_ramp.elements.new(0.20)
    el_mid.color = (0.90, 0.58, 0.50, 1.0)
    w_ramp.color_ramp.elements[2].position = 0.52
    w_ramp.color_ramp.elements[2].color = (0.38, 0.31, 0.56, 1.0)
    w_bg.inputs['Strength'].default_value = 1.05
    horizon_col = (0.94, 0.71, 0.54, 1.0)
else:
    # Saturated Day Sky (#b8d0ec horizon -> #3373cc top)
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

# Enable View Layer passes for Screen-Space Ink, Mist Haze, & Cryptomatte NOINK masking
vl = scene.view_layers[0]
vl.use_pass_normal = True
vl.use_pass_mist = True
vl.use_pass_cryptomatte_object = True

# ---------------- Two-Tone Toon World Shader (shade.ts port) ----------------
def make_toon_mat(name, color=None, tex_path=None, scale_uv=1.0, emit=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new('ShaderNodeOutputMaterial')

    if emit >= 1.0:
        em = nodes.new('ShaderNodeEmission')
        em.inputs['Color'].default_value = color
        em.inputs['Strength'].default_value = emit
        links.new(em.outputs['Emission'], out.inputs['Surface'])
        return mat

    # Base color source
    if tex_path and os.path.exists(tex_path):
        tc = nodes.new('ShaderNodeTexCoord')
        mp = nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (scale_uv, scale_uv, scale_uv)
        tx = nodes.new('ShaderNodeTexImage')
        tx.image = bpy.data.images.load(tex_path)
        links.new(tc.outputs['UV'], mp.inputs['Vector'])
        links.new(mp.outputs['Vector'], tx.inputs['Vector'])
        base_sock = tx.outputs['Color']
    else:
        rgb = nodes.new('ShaderNodeRGB')
        rgb.outputs['Color'].default_value = color
        base_sock = rgb.outputs['Color']

    # Diffuse illumination -> ShaderToRGB -> soft two-tone step
    diff = nodes.new('ShaderNodeBsdfDiffuse')
    diff.inputs['Color'].default_value = (1.0, 1.0, 1.0, 1.0)
    s2r = nodes.new('ShaderNodeShaderToRGB')
    ramp = nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.14
    ramp.color_ramp.elements[0].color = (0.44, 0.43, 0.68, 1.0) if is_golden else (0.50, 0.51, 0.72, 1.0)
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

    if emit > 0.0:
        em = nodes.new('ShaderNodeEmission')
        em.inputs['Strength'].default_value = emit
        links.new(base_sock, em.inputs['Color'])
        add = nodes.new('ShaderNodeAddShader')
        # Wrap result in diffuse-like output via Emission mix
        links.new(mul.outputs[2], out.inputs['Surface'])
    else:
        links.new(mul.outputs[2], out.inputs['Surface'])
    return mat

# Materials
mat_cobble = make_toon_mat("Cobble", tex_path=r"{textures['cobble']}", scale_uv=16.0)
mat_planks = make_toon_mat("Planks", tex_path=r"{textures['planks']}", scale_uv=4.0)
mat_grass  = make_toon_mat("Grass",  tex_path=r"{textures['grass']}", scale_uv=14.0)
mat_parlor = make_toon_mat("ParlorWall", tex_path=r"{textures['parlor_wall']}", scale_uv=2.5)
mat_radio  = make_toon_mat("RadioFace", tex_path=r"{textures['radio_face']}", scale_uv=1.0)

mat_fac_cream  = make_toon_mat("FacCream",  tex_path=r"{textures['fac_cream']}", scale_uv=1.0)
mat_fac_ochre  = make_toon_mat("FacOchre",  tex_path=r"{textures['fac_ochre']}", scale_uv=1.0)
mat_fac_terra  = make_toon_mat("FacTerra",  tex_path=r"{textures['fac_terra']}", scale_uv=1.0)
mat_fac_timber = make_toon_mat("FacTimber", tex_path=r"{textures['fac_timber']}", scale_uv=1.0)
mat_fac_brick  = make_toon_mat("FacBrick",  tex_path=r"{textures['fac_brick']}", scale_uv=1.0)

mat_roof_terra = make_toon_mat("RoofTerra", tex_path=r"{textures['roof_terra']}", scale_uv=2.2)
mat_roof_slate = make_toon_mat("RoofSlate", tex_path=r"{textures['roof_slate']}", scale_uv=2.2)

mat_stone  = make_toon_mat("StoneTrim", color=(0.76, 0.72, 0.65, 1.0))
mat_trim   = make_toon_mat("LightTrim", color=(0.91, 0.87, 0.78, 1.0))
mat_wood   = make_toon_mat("DarkWood",  color=(0.48, 0.31, 0.19, 1.0))
mat_banner = make_toon_mat("ClothBanner", color=(0.68, 0.22, 0.20, 1.0))
mat_gold   = make_toon_mat("GoldTrim",  color=(0.86, 0.67, 0.28, 1.0))
mat_steel  = make_toon_mat("VaultSteel", color=(0.45, 0.50, 0.56, 1.0))
mat_green1 = make_toon_mat("LeafGreen1", color=(0.35, 0.66, 0.24, 1.0))
mat_green2 = make_toon_mat("LeafGreen2", color=(0.28, 0.58, 0.22, 1.0))
mat_amber_glow = make_toon_mat("GlowAmber", color=(1.0, 0.78, 0.32, 1.0), emit=2.6)
mat_lamp_iron  = make_toon_mat("LampIron",  color=(0.22, 0.24, 0.28, 1.0))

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

# ---------------- SET 1: Detailed Painted Town Plaza (x=0, y=0) ----------------
bpy.ops.mesh.primitive_plane_add(size=90, location=(0, 6, 0))
ground = mark_world(bpy.context.active_object)
ground.name = "PlazaGround"
ground.data.materials.append(mat_cobble)

def build_house(name, x, y, w, d, h, wall_mat, roof_mat, rot_z=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x, y, h / 2.0))
    body = mark_world(bpy.context.active_object)
    body.name = name
    body.scale = (w, d, h)
    body.rotation_euler[2] = rot_z
    body.data.materials.append(wall_mat)

    # Stone plinth + eaves cornice
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x, y, 0.28))
    pl = mark_world(bpy.context.active_object)
    pl.scale = (w + 0.22, d + 0.22, 0.56)
    pl.rotation_euler[2] = rot_z
    pl.data.materials.append(mat_stone)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x, y, h - 0.14))
    corn = mark_world(bpy.context.active_object)
    corn.scale = (w + 0.28, d + 0.28, 0.26)
    corn.rotation_euler[2] = rot_z
    corn.data.materials.append(mat_trim)

    # Overhanging pitched roof + brick chimney
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=max(w, d) * 0.80, depth=2.6, location=(x, y, h + 1.30))
    roof = mark_world(bpy.context.active_object)
    roof.scale = (w / max(w, d), d / max(w, d), 1.0)
    roof.rotation_euler[2] = rot_z + math.radians(45)
    roof.data.materials.append(roof_mat)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x + w * 0.25 * math.cos(rot_z), y + w * 0.25 * math.sin(rot_z), h + 2.0))
    ch = mark_world(bpy.context.active_object)
    ch.scale = (0.75, 0.75, 1.5)
    ch.rotation_euler[2] = rot_z
    ch.data.materials.append(mat_fac_brick)

build_house("H_L1", -8.8,  5.5, 5.8, 5.2, 7.6, mat_fac_timber, mat_roof_terra, math.radians(-14))
build_house("H_L2", -9.6, 13.8, 6.4, 5.4, 9.2, mat_fac_ochre,  mat_roof_slate, math.radians(-6))
build_house("H_R1",  8.8,  5.8, 5.8, 5.2, 7.8, mat_fac_cream,  mat_roof_terra, math.radians(14))
build_house("H_R2",  9.8, 14.0, 6.2, 5.4, 8.8, mat_fac_terra,  mat_roof_slate, math.radians(6))
build_house("H_BG1", -4.4, 21.5, 6.8, 5.5, 9.4, mat_fac_brick, mat_roof_slate, math.radians(0))
build_house("H_BG2",  4.6, 22.0, 6.8, 5.5, 10.2, mat_fac_timber, mat_roof_terra, math.radians(0))

# Storybook multi-lobe smooth trees (build.ts addVeg style!)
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

for idx_t, (tx, ty) in enumerate(((-5.2, 8.8), (5.5, 9.2), (-6.8, 16.5), (6.6, 16.8))):
    build_tree(tx, ty, 4.4, idx_t)

# Streetlamps with warm glowing amber lanterns
for lx, ly in ((-4.3, 3.4), (4.4, 3.6)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.07, depth=3.6, location=(lx, ly, 1.8))
    pole = mark_world(bpy.context.active_object)
    pole.data.materials.append(mat_lamp_iron)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.22, location=(lx, ly, 3.72))
    bulb = mark_noink(bpy.context.active_object)
    bulb.data.materials.append(mat_amber_glow)

# Sculpted 3-tone fluffy sky clouds (NOINK)
cloud_mat = make_toon_mat("CloudMat", color=(0.98, 0.96, 0.93, 1.0))
for cx, cy, cz, cs in ((-10, 44, 16, 3.2), (6, 48, 18, 3.8), (18, 42, 15, 2.9)):
    for ox, oz, r_c in ((0, 0, cs), (-cs * 0.65, -0.25, cs * 0.72), (cs * 0.7, -0.2, cs * 0.74)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=r_c, location=(cx + ox, cy, cz + oz))
        cl = mark_noink(bpy.context.active_object)
        cl.scale = (1.35, 0.55, 0.80)
        cl.data.materials.append(cloud_mat)
        bpy.ops.object.shade_smooth()

# Rally Podium / Bank Entrance / Town Stage (at y=5.5)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 5.5, 0.48))
stage_base = mark_world(bpy.context.active_object)
stage_base.scale = (5.0, 3.4, 0.96)
stage_base.data.materials.append(mat_stone)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 3.65, 0.24))
stage_step = mark_world(bpy.context.active_object)
stage_step.scale = (3.4, 0.6, 0.48)
stage_step.data.materials.append(mat_trim)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 5.5, 0.98))
stage_deck = mark_world(bpy.context.active_object)
stage_deck.scale = (4.8, 3.2, 0.08)
stage_deck.data.materials.append(mat_planks)

# Folded hanging cloth banners on brass poles flanking stage (build.ts bannerProp!)
for bx in (-2.0, 2.0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.05, depth=4.4, location=(bx, 6.4, 2.2))
    bp = mark_world(bpy.context.active_object)
    bp.data.materials.append(mat_wood)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.11, location=(bx, 6.4, 4.45))
    fin = mark_world(bpy.context.active_object)
    fin.data.materials.append(mat_gold)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(bx, 6.32, 2.85))
    cloth = mark_world(bpy.context.active_object)
    cloth.rotation_euler = (math.radians(90), 0, 0)
    cloth.scale = (0.85, 2.5, 1.0)
    cloth.data.materials.append(mat_banner)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 4.35, 1.46))
lectern = mark_world(bpy.context.active_object)
lectern.scale = (1.15, 0.62, 0.92)
lectern.data.materials.append(mat_wood)

# ---------------- SET 2: Cozy 1930s Interior Room (x=48, y=0) ----------------
# Dedicated interior set for the Pivot beat (Living Room Radio / Bank Boardroom / Parlor)
S2X = 48.0
bpy.ops.mesh.primitive_plane_add(size=14, location=(S2X, 2.0, 0.0))
room_floor = mark_world(bpy.context.active_object)
room_floor.data.materials.append(mat_planks)

bpy.ops.mesh.primitive_plane_add(size=14, location=(S2X, 6.2, 3.2))
back_wall = mark_world(bpy.context.active_object)
back_wall.rotation_euler = (math.radians(90), 0, 0)
back_wall.scale = (1.1, 0.55, 1.0)
back_wall.data.materials.append(mat_parlor)

bpy.ops.mesh.primitive_plane_add(size=14, location=(S2X - 4.5, 1.5, 3.2))
left_wall = mark_world(bpy.context.active_object)
left_wall.rotation_euler = (math.radians(90), 0, math.radians(90))
left_wall.scale = (1.1, 0.55, 1.0)
left_wall.data.materials.append(mat_parlor)

topic_type = {repr(topic_type)}
if topic_type == "bank":
    # Mahogany Boardroom Table + Giant Steel Vault Door behind
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X, 2.4, 0.85))
    desk = mark_world(bpy.context.active_object)
    desk.scale = (2.8, 1.4, 0.14)
    desk.data.materials.append(mat_wood)
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=1.55, depth=0.35, location=(S2X, 5.9, 2.1))
    vault = mark_world(bpy.context.active_object)
    vault.rotation_euler = (math.radians(90), 0, 0)
    vault.data.materials.append(mat_steel)
else:
    # Parlor Wooden Side Table + Detailed 1930s Volksempfaenger Radio!
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X + 0.55, 2.5, 0.88))
    tbl = mark_world(bpy.context.active_object)
    tbl.scale = (1.65, 1.05, 0.12)
    tbl.data.materials.append(mat_wood)
    for lx in (-0.65, 0.65):
        for ly in (-0.38, 0.38):
            bpy.ops.mesh.primitive_cylinder_add(radius=0.05, depth=0.84, location=(S2X + 0.55 + lx, 2.5 + ly, 0.42))
            tleg = mark_world(bpy.context.active_object)
            tleg.data.materials.append(mat_wood)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X + 0.55, 2.5, 1.44))
    rbox = mark_world(bpy.context.active_object)
    rbox.scale = (0.95, 0.58, 1.02)
    rbox.data.materials.append(mat_wood)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(S2X + 0.55, 2.20, 1.44))
    rface = mark_noink(bpy.context.active_object)
    rface.rotation_euler = (math.radians(90), 0, 0)
    rface.scale = (0.88, 0.94, 1.0)
    rface.data.materials.append(mat_radio)

# ---------------- 2D Cartoon Cast + Contact Shadow Blobs + FX Sprites (NOINK) ----------------
def add_sprite_card(name, img_path, loc, height_m=1.85, rot_z=0.0, width_ratio=0.6, emit=0.08, add_blob=True):
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(loc[0], loc[1], loc[2] + height_m / 2.0))
    plane = mark_noink(bpy.context.active_object, name=name)
    plane.scale = (height_m * width_ratio, height_m, 1.0)
    plane.rotation_euler = (math.radians(90), 0, math.radians(rot_z))
    plane.visible_shadow = False  # Use clean contact blob instead of card silhouette distortion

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

# Lead Speaker on Set 1 Stage (5 lip-synced & blinking states on ones!)
lead_cards = {{
    "closed": add_sprite_card("LeadClosed", r"{sprites['lead']['closed']}", (0.0, 5.05, 1.02), height_m=1.95, add_blob=True),
    "talk_s": add_sprite_card("LeadTalkS",  r"{sprites['lead']['talk_s']}", (0.0, 5.05, 1.02), height_m=1.95, add_blob=False),
    "talk_w": add_sprite_card("LeadTalkW",  r"{sprites['lead']['talk_w']}", (0.0, 5.05, 1.02), height_m=1.95, add_blob=False),
    "cheer":  add_sprite_card("LeadCheer",  r"{sprites['lead']['cheer']}",  (0.0, 5.05, 1.02), height_m=1.95, add_blob=False),
    "blink":  add_sprite_card("LeadBlink",  r"{sprites['lead']['blink']}",  (0.0, 5.05, 1.02), height_m=1.95, add_blob=False),
}}

talk_states = {repr(talk_states)}
for f in range(1, {total_frames} + 1):
    # Natural 3-frame blink every ~48 frames
    is_blink = (f % 48 in (22, 23, 24))
    is_shout_beat = (f >= {f_esc} and f < {f_mys} and (f % 30 >= 22))
    active = "blink" if is_blink else ("cheer" if is_shout_beat else talk_states[f])
    for k, card in lead_cards.items():
        hide = (k != active)
        card.hide_render = hide
        card.keyframe_insert(data_path="hide_render", frame=f)

# Plaza Crowd Cast (with real 3-frame blinks + weight bounce)
def add_blinking_actor(tag, open_img, blink_img, loc, height_m=1.80, rot_z=0.0, phase_off=0):
    c_open  = add_sprite_card(f"{{tag}}_O", open_img, loc, height_m=height_m, rot_z=rot_z, add_blob=True)
    c_blink = add_sprite_card(f"{{tag}}_B", blink_img, loc, height_m=height_m, rot_z=rot_z, add_blob=False)
    for f in range(1, {total_frames} + 1, 2):
        blk = ((f + phase_off) % 52 in (18, 20))
        c_open.hide_render = blk
        c_blink.hide_render = not blk
        c_open.keyframe_insert(data_path="hide_render", frame=f)
        c_blink.keyframe_insert(data_path="hide_render", frame=f)
    return c_open, c_blink

cit1_o, cit1_b = add_blinking_actor("Cit1", r"{sprites['cit1']['open']}", r"{sprites['cit1']['blink']}", (-0.45, 0.55, 0.0), 1.80, 6, 4)
cit2_o, cit2_b = add_blinking_actor("Cit2", r"{sprites['cit2']['open']}", r"{sprites['cit2']['blink']}", (1.45, 1.55, 0.0), 1.82, -16, 15)
cit3_o, cit3_b = add_blinking_actor("Cit3", r"{sprites['cit3']['open']}", r"{sprites['cit3']['blink']}", (-1.85, 1.75, 0.0), 1.78, 16, 27)
cit4_o, cit4_b = add_blinking_actor("Cit4", r"{sprites['cit2']['open']}", r"{sprites['cit2']['blink']}", (2.85, 2.40, 0.0), 1.80, -22, 36)

# Subtle 3-5% height weight bounce during active rally beats
for f in range(1, {total_frames} + 1, 4):
    bounce = abs(math.sin(f * 0.26)) * 0.055 if f >= {f_hook_end} else 0.0
    for idx_c, (co, cb) in enumerate(((cit2_o, cit2_b), (cit4_o, cit4_b))):
        z_new = 0.91 + (bounce if idx_c % 2 == 0 else 0.055 - bounce)
        co.location[2] = z_new
        cb.location[2] = z_new
        co.keyframe_insert(data_path="location", index=2, frame=f)
        cb.keyframe_insert(data_path="location", index=2, frame=f)

# Set 2 Actor (Interior Listener beside Radio / Boardroom Table)
list_o, list_b = add_blinking_actor("Set2Actor", r"{sprites['listener']['shock']}", r"{sprites['listener']['blink']}", (S2X - 0.95, 2.15, 0.0), 1.84, 14, 9)

# 2D Cartoon FX Cards (pop in on beat triggers!)
fx_shock = add_sprite_card("FxShock", r"{textures['fx_shock']}", (-0.45, 0.52, 1.85), height_m=0.62, width_ratio=1.0, emit=0.55, add_blob=False)
fx_wave  = add_sprite_card("FxWave",  r"{textures['fx_wave']}",  (S2X + 1.25, 2.25, 1.18), height_m=0.85, width_ratio=1.0, emit=0.65, add_blob=False)
fx_burst = add_sprite_card("FxBurst", r"{textures['fx_burst']}", (0.0, 4.95, 2.55), height_m=1.10, width_ratio=1.0, emit=0.60, add_blob=False)

for f in range(1, {total_frames} + 1, 3):
    fx_shock.hide_render = not (6 <= f <= {f_hook_end})
    fx_burst.hide_render = not ({f_esc} <= f <= {f_esc} + 16)
    fx_wave.hide_render  = not ({f_piv} <= f <= {f_pay} and (f % 18 < 12))
    fx_shock.keyframe_insert(data_path="hide_render", frame=f)
    fx_burst.keyframe_insert(data_path="hide_render", frame=f)
    fx_wave.keyframe_insert(data_path="hide_render", frame=f)

# ---------------- Lighting: Warm Key Sun + Cool Violet Fill + Interior Window Spot ----------------
sun_data = bpy.data.lights.new("KeySun", type='SUN')
sun_data.energy = 3.0 if is_golden else 3.6
sun_data.color = (1.0, 0.84, 0.64) if is_golden else (1.0, 0.96, 0.89)
sun_obj = bpy.data.objects.new("KeySun", sun_data)
scene.collection.objects.link(sun_obj)
sun_obj.rotation_euler = (math.radians(52), math.radians(-22), math.radians(38))

fill_data = bpy.data.lights.new("CoolFill", type='AREA')
fill_data.energy = 850
fill_data.size = 16.0
fill_data.color = (0.50, 0.54, 0.94)
fill_obj = bpy.data.objects.new("CoolFill", fill_data)
scene.collection.objects.link(fill_obj)
fill_obj.location = (-8.0, -7.0, 9.0)
fill_obj.rotation_euler = (math.radians(52), 0, math.radians(-38))

# Warm parlor window lamp for Set 2 interior
int_lamp = bpy.data.lights.new("ParlorSpot", type='SPOT')
int_lamp.energy = 1600
int_lamp.spot_size = math.radians(55)
int_lamp.spot_blend = 0.45
int_lamp.color = (1.0, 0.85, 0.62)
int_obj = bpy.data.objects.new("ParlorSpot", int_lamp)
scene.collection.objects.link(int_obj)
int_obj.location = (S2X - 2.5, 0.2, 4.2)
int_obj.rotation_euler = (math.radians(55), math.radians(-18), math.radians(-25))

if is_golden:
    for sx in (-3.2, 3.2):
        sp = bpy.data.lights.new("StageSpot", type='SPOT')
        sp.energy = 2400
        sp.spot_size = math.radians(36)
        sp.spot_blend = 0.35
        sp.color = (1.0, 0.78, 0.56)
        sp_obj = bpy.data.objects.new("StageSpot", sp)
        scene.collection.objects.link(sp_obj)
        sp_obj.location = (sx, 0.5, 8.2)
        sp_obj.rotation_euler = (math.radians(36), math.radians(-14 if sx > 0 else 14), 0)

# ---------------- Camera Grammar (Hard Cuts Between Sets + Creeping Push-Ins + DOF) ----------------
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

# Shot list: (frame, pos, target, lens, dof_dist, fstop, is_hard_cut)
SHOT_KEYS = [
    # 1. Hook CU on shocked newspaper citizen (shallow f/2.4 DOF!)
    (1,              (-0.75, -2.55, 1.38), (-0.45, 0.55, 1.25), 46.0, 3.1, 2.4, False),
    ({f_hook_end}-1, (-0.50, -1.95, 1.44), (-0.45, 0.55, 1.30), 50.0, 2.5, 2.4, False),
    # 2. Setting Wide Town Plaza (hard cut! f/8.0 sharp architectural establishing)
    ({f_hook_end},   (-3.60, -7.80, 4.90), (0.00,  5.50, 2.40), 32.0, 13.8, 8.0, True),
    ({f_esc}-1,      (-2.10, -5.40, 3.60), (0.00,  5.50, 2.25), 35.0, 11.2, 7.0, False),
    # 3. Escalation MS on animated Orator + banners (hard cut past front crowd)
    ({f_esc},        (-0.85,  1.65, 2.28), (0.00,  5.05, 2.25), 45.0, 3.5, 2.6, True),
    ({f_mys}-1,      (-0.35,  2.35, 2.42), (0.00,  5.05, 2.38), 52.0, 2.8, 2.4, False),
    # 4. Mystery CU on cheering/nervous crowd member
    ({f_mys},        (2.15, -1.40, 1.46),  (1.45,  1.55, 1.32), 48.0, 3.0, 2.4, True),
    ({f_piv}-1,      (1.85, -0.75, 1.48),  (1.45,  1.55, 1.36), 53.0, 2.3, 2.2, False),
    # 5. Pivot Hard Cut into SET 2 (1930s Living Room Radio / Bank Boardroom!)
    ({f_piv},        (S2X - 0.35, -1.65, 1.50), (S2X + 0.05, 2.25, 1.28), 38.0, 3.9, 2.6, True),
    ({f_pay}-1,      (S2X + 0.15, -0.75, 1.44), (S2X + 0.35, 2.35, 1.32), 45.0, 3.1, 2.4, False),
    # 6. Payoff Pull-out back to plaza loop
    ({f_pay},        (-2.60, -6.20, 4.10), (0.00,  4.80, 2.15), 34.0, 11.6, 5.6, True),
    ({total_frames}, (-0.75, -2.55, 1.38), (-0.45, 0.55, 1.25), 46.0, 3.1, 2.4, False),
]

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

# Set CONSTANT interpolation on the keyframe immediately preceding any hard cut so camera teleports cleanly!
for holder in (cam_obj, target, cam_data):
    if holder.animation_data and holder.animation_data.action:
        for fc in holder.animation_data.action.fcurves:
            kps = fc.keyframe_points
            for idx_k, kp in enumerate(kps):
                nxt_fr = int(round(kps[idx_k + 1].co[0])) if idx_k + 1 < len(kps) else -1
                kp.interpolation = 'CONSTANT' if nxt_fr in cut_frames else 'BEZIER'

# ---------------- Compositor: Crisp Screen-Space Ink + Mist Haze + Bloom + Grade + Vignette ----------------
scene.use_nodes = True
ct = scene.node_tree
cn = ct.nodes
cl = ct.links
cn.clear()

rl = cn.new('CompositorNodeRLayers')
comp = cn.new('CompositorNodeComposite')

# 1. Atmospheric Mist Haze (depth.md aerial perspective)
mist_mul = cn.new('CompositorNodeMath')
mist_mul.operation = 'MULTIPLY'
mist_mul.inputs[1].default_value = 0.42
cl.new(rl.outputs['Mist'], mist_mul.inputs[0])

mix_haze = cn.new('CompositorNodeMixRGB')
mix_haze.blend_type = 'MIX'
mix_haze.inputs[2].default_value = horizon_col
cl.new(mist_mul.outputs['Value'], mix_haze.inputs['Fac'])
cl.new(rl.outputs['Image'], mix_haze.inputs['Image'])

# 2. Screen-Space World Ink Outlines (ink.ts parity: Normal + Mist Sobel, masked away from NOINK cards)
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

# Exclude NOINK objects (2D characters, blobs, clouds, FX) cleanly via CryptomatteV2
crypto = cn.new('CompositorNodeCryptomatteV2')
crypto.source = 'RENDER'
crypto.layer_name = 'ViewLayer.CryptoObject'
crypto.matte_id = ",".join(NOINK_NAMES)
cl.new(rl.outputs['Image'], crypto.inputs['Image'])

noink_dilate = cn.new('CompositorNodeDilateErode')
noink_dilate.mode = 'DISTANCE'
noink_dilate.distance = 2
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
mix_ink.inputs[2].default_value = (0.043, 0.039, 0.047, 1.0)  # Near-black #0b0a0c
cl.new(ink_opacity.outputs['Value'], mix_ink.inputs['Fac'])
cl.new(mix_haze.outputs['Image'], mix_ink.inputs['Image'])

# 3. Emissive-only Bloom (lamp/dial glow)
glare = cn.new('CompositorNodeGlare')
glare.glare_type = 'FOG_GLOW'
glare.quality = 'MEDIUM'
glare.threshold = 1.05
glare.size = 6
glare.mix = 0.0
cl.new(mix_ink.outputs['Image'], glare.inputs['Image'])

# 4. Warm Storybook Grade + Soft 12% Vignette (grade.ts parity)
cb = cn.new('CompositorNodeColorBalance')
cb.correction_method = 'LIFT_GAMMA_GAIN'
cb.lift = (1.01, 0.995, 1.015)   # Subtle lifted plum/violet shadows (no pure dead black)
cb.gamma = (1.02, 1.01, 0.995)
cb.gain = (1.04, 1.02, 0.98)
cl.new(glare.outputs['Image'], cb.inputs['Image'])

vig_mask = cn.new('CompositorNodeEllipseMask')
vig_mask.width = 0.88
vig_mask.height = 0.88
vig_blur = cn.new('CompositorNodeBlur')
vig_blur.size_x = 340
vig_blur.size_y = 340
cl.new(vig_mask.outputs['Mask'], vig_blur.inputs['Image'])

vig_mix = cn.new('CompositorNodeMixRGB')
vig_mix.blend_type = 'MIX'
vig_mix.inputs[1].default_value = (0.84, 0.82, 0.86, 1.0)  # Soft corner darken
cl.new(vig_blur.outputs['Image'], vig_mix.inputs['Fac'])

final_mul = cn.new('CompositorNodeMixRGB')
final_mul.blend_type = 'MULTIPLY'
final_mul.inputs['Fac'].default_value = 0.85
cl.new(cb.outputs['Image'], final_mul.inputs[1])
cl.new(vig_mix.outputs['Image'], final_mul.inputs[2])

cl.new(final_mul.outputs['Image'], comp.inputs['Image'])

# 4-frame White Hook Flash (SKILL.md FLASH_AT parity) via Exposure spike on flash frames
for df, ex_val in ((0, 3.2), (1, 2.1), (2, 1.0), (3, 0.35)):
    fr_f = min({total_frames}, {f_hook_end} + df)
    scene.view_settings.exposure = ex_val
    scene.view_settings.keyframe_insert(data_path="exposure", frame=fr_f)
for fr_ok in (max(1, {f_hook_end} - 1), min({total_frames}, {f_hook_end} + 4)):
    scene.view_settings.exposure = 0.0
    scene.view_settings.keyframe_insert(data_path="exposure", frame=fr_ok)

print("[*] Rendering Polished 3D Toon World in Blender 4.2 EEVEE-Next...")
bpy.ops.render.render(animation=True)
print("[+] Polished 3D Toon World render complete ->", r"{out_raw}")
'''

    with open(blend_py, "w", encoding="utf-8") as f:
        f.write(py_code)

    print(f"[*] Launching Blender 4.2 EEVEE-Next ({total_frames} frames @ 1080x1920 30fps)...")
    res = subprocess.run([BLENDER_EXE, "--background", "--python", blend_py], capture_output=True, text=True)
    if res.returncode == 0 and os.path.exists(out_raw):
        print(f"[+] 3D Toon World rendered: {out_raw}")
        return out_raw
    else:
        print(f"[!] Blender render note ({res.returncode}): {res.stderr[-500:]}")
        return ""
