"""
Toon Cast Generator (Refined Python Port of claude-animated-shorts toon.ts + characters.md v2)
Generates high-polish 600x1000 2D cartoon character sprites (3x supersampled + Lanczos):
- Superellipse bean heads (H/W=0.94, crown=1.75, jaw=2.3, chin taper=-0.12, side bulge)
- Smooth Gaussian-blurred crescent face & torso shading + inner rim light
- Thick-thin dark plum ink outline (#241726) weighted away from key light
- 16 refined facial expressions (lidded, angry, shout, scheming, skeptical, dazed spirals, pained, shock, nervous sweat)
- Teeth-clipped lip-sync mouth shapes (talk_small, talk_wide, talk_o, talk_shout, talk_teeth)
- Smooth half-blink & full-blink frames + expressive acting poses & props
- 2D Cartoon FX sprites (fx_burst, fx_wave, fx_shock, fx_note, fx_dollar, fx_question)
"""

import os
import math
from typing import Dict, List, Tuple, Optional
from PIL import Image, ImageDraw, ImageChops, ImageFilter

INK = "#241726"
SKIN = "#fcf7f2"  # Bright clean cartoon face (matches characters.md ~0.93 luma)
WHITE = "#ffffff"
MOUTH = "#5a1e28"
TONGUE = "#e86e78"
SWEAT = "#9fd4ff"

SH_SKIN = (0.91, 0.88, 0.94)   # Soft lavender-rose crescent on bright heads
SH_WARM = (0.94, 0.84, 0.82)   # Warm peach skin crescent
SH_CLOTH = (0.64, 0.66, 0.75)  # Torso gradient shadow
SH_FELT = (0.62, 0.62, 0.72)

SKINS = ["#fcf7f2", "#ffe6cc", "#f5cfa8", "#eed8c4"]

SCALE = 3  # Draw at 1800x3000 -> Lanczos downsample to 600x1000 for razor-sharp smooth curves


def hex_to_rgba(h: str, alpha: int = 255) -> Tuple[int, int, int, int]:
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha)


def mul_col(c: str, m: Tuple[float, float, float]) -> str:
    h = c.lstrip("#")
    r = min(255, int(int(h[0:2], 16) * m[0]))
    g = min(255, int(int(h[2:4], 16) * m[1]))
    b = min(255, int(int(h[4:6], 16) * m[2]))
    return f"#{r:02x}{g:02x}{b:02x}"


def mix_col(a: str, b: str, t: float) -> str:
    ha, hb = a.lstrip("#"), b.lstrip("#")
    r = int(int(ha[0:2], 16) * (1 - t) + int(hb[0:2], 16) * t)
    g = int(int(ha[2:4], 16) * (1 - t) + int(hb[2:4], 16) * t)
    bl = int(int(ha[4:6], 16) * (1 - t) + int(hb[4:6], 16) * t)
    return f"#{r:02x}{g:02x}{bl:02x}"


def rnd(seed: int, k: int) -> float:
    x = math.sin(seed * 127.1 + k * 311.7) * 43758.5453
    return x - math.floor(x)


def curve_pts(a: Tuple[float, float], k: Tuple[float, float], b: Tuple[float, float], n: int = 16) -> List[Tuple[float, float]]:
    c = (2 * k[0] - (a[0] + b[0]) / 2, 2 * k[1] - (a[1] + b[1]) / 2)
    out = []
    for i in range(n + 1):
        t = i / n
        s = 1 - t
        out.append((s * s * a[0] + 2 * s * t * c[0] + t * t * b[0], s * s * a[1] + 2 * s * t * c[1] + t * t * b[1]))
    return out


def blob_pts(
    cx: float, cy: float, a: float, b: float,
    n_top: float, n_bot: float, egg: float, asym: float, rot: float, noise: float, seed: int, n: int = 84
) -> List[Tuple[float, float]]:
    ph = [rnd(seed, 11) * math.tau, rnd(seed, 12) * math.tau, rnd(seed, 13) * math.tau]
    pts = []
    cr, sr = math.cos(rot), math.sin(rot)
    for i in range(n):
        t = (i / n) * math.tau
        c, s = math.cos(t), math.sin(t)
        e = 2.0 / (n_top if s < 0 else n_bot)
        X = math.copysign(abs(c) ** e, c)
        Y = math.copysign(abs(s) ** e, s)
        X *= (1.0 + egg * Y) * (1.0 + asym * math.copysign(1.0, X))
        r = 1.0 + noise * (math.cos(2 * t + ph[0]) + 0.7 * math.cos(3 * t + ph[1]) + 0.5 * math.cos(4 * t + ph[2]))
        x = a * X * r
        y = b * Y * r
        pts.append((cx + x * cr - y * sr, cy + x * sr + y * cr))
    return pts


def head_blob(seed: int, a: float = 118.0, facing: int = 0) -> Dict[str, float]:
    f = facing if facing != 0 else (-1 if rnd(seed, 6) < 0.5 else 1)
    return {
        "a": a,
        "b": a * (0.94 + 0.06 * (rnd(seed, 1) - 0.5)),
        "n_top": 1.75 + 0.25 * (rnd(seed, 2) - 0.5),
        "n_bot": 2.3 + 0.25 * (rnd(seed, 3) - 0.5),
        "egg": -0.12 + 0.05 * (rnd(seed, 4) - 0.5),
        "asym": (0.06 + 0.03 * rnd(seed, 5)) * f,
        "rot": math.radians(5 * (rnd(seed, 7) - 0.5)),
        "noise": 0.007,
        "seed": seed,
    }


def thick_angle(light: float) -> float:
    return math.atan2(-math.sin(light) + 0.8, -math.cos(light))


class Pen:
    def __init__(self, img: Image.Image):
        self.img = img
        self.draw = ImageDraw.Draw(img, "RGBA")
        self.rot: Optional[Tuple[float, float, float, float, float]] = None

    def P(self, x: float, y: float) -> Tuple[float, float]:
        if self.rot:
            a, cx, cy, dx, dy = self.rot
            c, s = math.cos(a), math.sin(a)
            x, y = cx + (x - cx) * c - (y - cy) * s + dx, cy + (x - cx) * s + (y - cy) * c + dy
        return (x * SCALE, y * SCALE)

    def poly(self, pts: List[Tuple[float, float]], fill: Optional[str], ol: float = 0.0, col_ol: str = INK):
        s_pts = [self.P(x, y) for x, y in pts]
        if fill:
            self.draw.polygon(s_pts, fill=hex_to_rgba(fill))
        if ol > 0:
            self.stroke_closed(pts, ol, col_ol)

    def stroke_closed(self, pts: List[Tuple[float, float]], w: float, col: str = INK):
        s_pts = [self.P(x, y) for x, y in pts]
        s_pts.append(s_pts[0])
        self.draw.line(s_pts, fill=hex_to_rgba(col), width=max(1, int(w * SCALE)), joint="curve")

    def stroke(self, pts: List[Tuple[float, float]], w: float, col: str = INK):
        if len(pts) < 2:
            return
        s_pts = [self.P(x, y) for x, y in pts]
        lw = max(1, int(w * SCALE))
        self.draw.line(s_pts, fill=hex_to_rgba(col), width=lw, joint="curve")
        r = lw / 2.0
        for px, py in (s_pts[0], s_pts[-1]):
            self.draw.ellipse([px - r, py - r, px + r, py + r], fill=hex_to_rgba(col))

    def dot(self, x: float, y: float, r: float, col: str = INK):
        px, py = self.P(x, y)
        sr = r * SCALE
        self.draw.ellipse([px - sr, py - sr, px + sr, py + sr], fill=hex_to_rgba(col))

    def ell(self, cx: float, cy: float, rx: float, ry: float, fill: Optional[str], ol: float = 0.0, a0: float = 0.0, a1: float = 360.0):
        pts = []
        n = 44
        for i in range(n + 1):
            a = math.radians(a0 + (a1 - a0) * i / n)
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        if a1 - a0 >= 359:
            self.poly(pts[:-1], fill, ol)
        else:
            if fill:
                self.poly(pts, fill, 0)
            if ol > 0:
                self.stroke(pts, ol, INK)

    def arc(self, cx: float, cy: float, rx: float, ry: float, a0: float, a1: float, w: float, col: str = INK):
        pts = []
        n = 30
        for i in range(n + 1):
            a = math.radians(a0 + (a1 - a0) * i / n)
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.stroke(pts, w, col)

    def shaded_fill(
        self, pts: List[Tuple[float, float]], base: str, shadow: str,
        light: float, r: float, shift: float = 0.30, soft: float = 0.11
    ):
        """Soft Gaussian-blurred painterly crescent shading matching characters.md §2.8."""
        # Shape mask
        mask = Image.new("L", self.img.size, 0)
        ImageDraw.Draw(mask).polygon([self.P(x, y) for x, y in pts], fill=255)

        # Base shadow fill across shape
        layer = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
        ImageDraw.Draw(layer, "RGBA").polygon([self.P(x, y) for x, y in pts], fill=hex_to_rgba(shadow, 255))

        # Lit area shifted toward light + smoothly blurred
        dx = math.cos(light) * shift * r
        dy = math.sin(light) * shift * r
        lit_mask = Image.new("L", self.img.size, 0)
        ImageDraw.Draw(lit_mask).polygon([self.P(x + dx, y + dy) for x, y in pts], fill=255)
        blur_px = max(2.0, soft * r * SCALE)
        lit_mask = lit_mask.filter(ImageFilter.GaussianBlur(radius=blur_px))

        lit_rgba = Image.new("RGBA", self.img.size, hex_to_rgba(base, 255))
        lit_rgba.putalpha(lit_mask)
        layer.alpha_composite(lit_rgba)
        layer.putalpha(mask)

        self.img.alpha_composite(layer)
        self.draw = ImageDraw.Draw(self.img, "RGBA")

    def rim_light(self, pts: List[Tuple[float, float]], col: str, light: float, w: float, alpha: int = 135):
        """Subtle soft highlight rim inside the silhouette edge (characters.md §2.8)."""
        mask = Image.new("L", self.img.size, 0)
        ImageDraw.Draw(mask).polygon([self.P(x, y) for x, y in pts], fill=255)
        dx = math.cos(light) * w
        dy = math.sin(light) * w
        cut = Image.new("L", self.img.size, 255)
        ImageDraw.Draw(cut).polygon([self.P(x + dx, y + dy) for x, y in pts], fill=0)
        rim_m = ImageChops.multiply(mask, cut)
        rim_layer = Image.new("RGBA", self.img.size, hex_to_rgba(col, alpha))
        rim_layer.putalpha(rim_m)
        self.img.alpha_composite(rim_layer)
        self.draw = ImageDraw.Draw(self.img, "RGBA")

    def clip_draw(self, pts: List[Tuple[float, float]], draw_fn):
        """Draws details clipped cleanly inside a closed polygon (belts, lapels, ties, vests, teeth)."""
        mask = Image.new("L", self.img.size, 0)
        ImageDraw.Draw(mask).polygon([self.P(x, y) for x, y in pts], fill=255)
        layer = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
        sub_pen = Pen(layer)
        sub_pen.rot = self.rot
        draw_fn(sub_pen)
        alpha = layer.getchannel("A")
        layer.putalpha(ImageChops.multiply(alpha, mask))
        self.img.alpha_composite(layer)
        self.draw = ImageDraw.Draw(self.img, "RGBA")

    def ink_ring(self, pts: List[Tuple[float, float]], w0: float, thick: float, k: float = 0.45, col: str = INK):
        n = len(pts)
        cx = sum(p[0] for p in pts) / n
        cy = sum(p[1] for p in pts) / n
        out_pts, inn_pts = [], []
        for i, q in enumerate(pts):
            a = pts[(i + n - 1) % n]
            b = pts[(i + 1) % n]
            nx, ny = b[1] - a[1], a[0] - b[0]
            l = math.hypot(nx, ny) or 1.0
            nx /= l
            ny /= l
            h = 0.5 * w0 * (1.0 + k * math.cos(math.atan2(q[1] - cy, q[0] - cx) - thick))
            out_pts.append(self.P(q[0] + nx * h, q[1] + ny * h))
            inn_pts.append(self.P(q[0] - nx * h, q[1] - ny * h))

        ring_mask = Image.new("L", self.img.size, 0)
        rdraw = ImageDraw.Draw(ring_mask)
        rdraw.polygon(out_pts, fill=255)
        rdraw.polygon(inn_pts, fill=0)
        ink_layer = Image.new("RGBA", self.img.size, hex_to_rgba(col, 255))
        ink_layer.putalpha(ring_mask)
        self.img.alpha_composite(ink_layer)
        self.draw = ImageDraw.Draw(self.img, "RGBA")


def taper(p: Pen, a: Tuple[float, float], b: Tuple[float, float], wa: float, wb: float, col: str = INK):
    dx, dy = b[0] - a[0], b[1] - a[1]
    l = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / l, dx / l
    poly = [
        (a[0] + nx * wa / 2, a[1] + ny * wa / 2),
        (b[0] + nx * wb / 2, b[1] + ny * wb / 2),
        (b[0] - nx * wb / 2, b[1] - ny * wb / 2),
        (a[0] - nx * wa / 2, a[1] - ny * wa / 2),
    ]
    p.poly(poly, col, 0)
    p.dot(a[0], a[1], wa / 2, col)
    p.dot(b[0], b[1], wb / 2, col)


# Refined 16-expression library with asymmetric brow capability:
# brow_L & brow_R are (inner, outer) offsets in u (+ = down, - = raised)
FACE_MAP = {
    "neutral":   {"eye": ("lid", "lid"),       "brow_l": (0.0, -1.0),  "brow_r": (0.0, -1.0),  "mouth": "dash"},
    "stern":     {"eye": ("lid", "lid"),       "brow_l": (3.2, -2.5),  "brow_r": (3.2, -2.5),  "mouth": "frown"},
    "angry":     {"eye": ("glare", "glare"),   "brow_l": (5.5, -3.5),  "brow_r": (5.5, -3.5),  "mouth": "frown_hard"},
    "shout":     {"eye": ("glare", "glare"),   "brow_l": (4.8, -3.2),  "brow_r": (4.8, -3.2),  "mouth": "talk_shout"},
    "scheming":  {"eye": ("lid", "lid"),       "brow_l": (2.8, -2.0),  "brow_r": (-3.5, -5.0), "mouth": "smirk"},
    "skeptical": {"eye": ("lid", "lid"),       "brow_l": (1.5, 0.5),   "brow_r": (-4.5, -3.2), "mouth": "dash"},
    "thinking":  {"eye": ("lid", "lid"),       "brow_l": (0.5, -1.0),  "brow_r": (-4.2, -2.0), "mouth": "o_small"},
    "grin":      {"eye": ("happy", "happy"),   "brow_l": (-3.0, -3.0), "brow_r": (-3.0, -3.0), "mouth": "grin"},
    "laugh":     {"eye": ("squeeze", "squeeze"),"brow_l": (-4.0, -4.0),"brow_r": (-4.0, -4.0), "mouth": "laugh"},
    "whistle":   {"eye": ("dash", "dash"),     "brow_l": (-2.0, -4.0), "brow_r": (-2.0, -4.0), "mouth": "o_small"},
    "nervous":   {"eye": ("shock_sm", "shock_sm"),"brow_l": (-3.5, 3.0),"brow_r": (-3.5, 3.0),  "mouth": "wave", "sweat": True},
    "shock":     {"eye": ("shock", "shock"),   "brow_l": (-7.0, -6.0), "brow_r": (-7.0, -6.0), "mouth": "O"},
    "dazed":     {"eye": ("spiral", "spiral"), "brow_l": (-2.5, 2.5),  "brow_r": (-2.5, 2.5),  "mouth": "wave"},
    "pained":    {"eye": ("squeeze", "lid"),   "brow_l": (-3.0, 2.5),  "brow_r": (-3.0, 2.5),  "mouth": "teeth"},
    "sad":       {"eye": ("small", "small"),   "brow_l": (-3.5, 3.8),  "brow_r": (-3.5, 3.8),  "mouth": "frown"},
    "smile":     {"eye": ("dot", "dot"),       "brow_l": (-1.0, -2.0), "brow_r": (-1.0, -2.0), "mouth": "smile"},
}


def draw_eye(p: Pen, kind: str, x: float, ey: float, u: float, side: int, look: float):
    lx = x + look * 3.2 * u
    lw = 3.8 * u
    if kind == "dot":
        p.ell(lx, ey, 3.8 * u, 5.5 * u, INK, 0)
    elif kind == "small":
        p.ell(lx, ey, 3.1 * u, 4.4 * u, INK, 0)
    elif kind == "lid":
        p.ell(lx, ey - 0.8 * u, 7.2 * u, 6.4 * u, INK, 0, 0, 180)
        p.stroke([(x - 9.2 * u, ey - 0.8 * u), (x + 9.2 * u, ey - 0.8 * u)], lw)
    elif kind == "glare":
        # Fierce focused half-lid glare with white sclera edge underneath
        p.ell(x, ey + 0.5 * u, 8.6 * u, 6.2 * u, WHITE, 2.2 * u, 0, 180)
        p.dot(lx, ey + 2.2 * u, 3.0 * u, INK)
        ang = 1.6 * u * side
        p.stroke([(x - 9.5 * u, ey - ang), (x + 9.5 * u, ey + ang)], lw * 1.1)
    elif kind == "happy":
        p.arc(x, ey + 3 * u, 8 * u, 6 * u, 200, 340, lw)
    elif kind == "dash":
        p.stroke([(x - 8.5 * u, ey + 0.8 * u), (x + 8.5 * u, ey + 0.8 * u)], lw)
    elif kind == "half":
        p.ell(lx, ey + 1.4 * u, 7.0 * u, 3.2 * u, INK, 0, 0, 180)
        p.stroke([(x - 8.8 * u, ey + 1.4 * u), (x + 8.8 * u, ey + 1.4 * u)], lw)
    elif kind == "squeeze":
        p.stroke([(x + 6 * u * side, ey - 5 * u), (x - 6 * u * side, ey), (x + 6 * u * side, ey + 5 * u)], lw)
    elif kind == "shock_sm":
        p.ell(x, ey, 8.6 * u, 8.6 * u, WHITE, 2.4 * u)
        p.dot(lx, ey + 0.5 * u, 2.7 * u, INK)
    elif kind == "shock":
        p.ell(x, ey, 11.2 * u, 11.2 * u, WHITE, 2.6 * u)
        p.dot(lx - side * 1.2 * u, ey + 1.2 * u, 3.0 * u, INK)
    elif kind == "spiral":
        p.ell(x, ey, 9.2 * u, 9.2 * u, WHITE, 2.2 * u)
        pts = [(x + math.cos(t * 0.9) * t * 0.52 * u, ey + math.sin(t * 0.9) * t * 0.52 * u) for t in range(1, 15)]
        p.stroke(pts, 2.2 * u, INK)


def _draw_d_mouth(p: Pen, mx: float, y: float, rx: float, ry: float, u: float, teeth: bool = True, tongue: bool = True):
    """Open D-mouth with clipped bright white upper teeth row & optional pink tongue."""
    pts = []
    n = 36
    for i in range(n + 1):
        a = math.radians(0 + 180 * i / n)
        pts.append((mx + rx * math.cos(a), y + ry * math.sin(a)))
    p.poly(pts, MOUTH, 0)

    if teeth or tongue:
        def inside(sp: Pen):
            if teeth:
                sp.poly([(mx - rx, y), (mx + rx, y), (mx + rx, y + 3.2 * u), (mx - rx, y + 3.2 * u)], WHITE, 0)
            if tongue:
                sp.ell(mx + 1.5 * u, y + 0.72 * ry, 0.45 * rx, 0.30 * ry, TONGUE, 0)
        p.clip_draw(pts, inside)

    p.stroke_closed(pts, 2.8 * u, INK)


def draw_mouth(p: Pen, kind: str, mx: float, my: float, u: float):
    mw = 4.0 * u
    if kind == "dash":
        p.stroke([(mx - 5.5 * u, my), (mx + 5.5 * u, my - 0.8 * u)], mw)
    elif kind == "frown":
        p.arc(mx, my + 3 * u, 6.5 * u, 3.5 * u, 200, 340, mw)
    elif kind == "frown_hard":
        p.arc(mx, my + 5 * u, 8.8 * u, 5.2 * u, 195, 345, mw * 1.05)
    elif kind == "smirk":
        p.arc(mx + u, my - 3 * u, 7.2 * u, 4.0 * u, 10, 155, mw)
    elif kind == "smile":
        p.arc(mx, my - 3 * u, 8.5 * u, 4.6 * u, 20, 160, mw)
    elif kind == "o_small":
        p.ell(mx + 2 * u, my + 0.5 * u, 3.8 * u, 4.2 * u, MOUTH, 2.6 * u)
    elif kind == "talk_small":
        p.ell(mx, my + 0.8 * u, 7.0 * u, 4.6 * u, MOUTH, 2.6 * u)
    elif kind == "talk_o":
        p.ell(mx, my + 1.5 * u, 5.8 * u, 6.8 * u, MOUTH, 2.8 * u)
    elif kind == "talk_wide":
        _draw_d_mouth(p, mx, my - 1.5 * u, 10.5 * u, 8.2 * u, u, teeth=True, tongue=True)
    elif kind == "talk_shout":
        _draw_d_mouth(p, mx, my - 2.0 * u, 13.5 * u, 10.5 * u, u, teeth=True, tongue=True)
    elif kind == "talk_teeth":
        p.poly([(mx - 10 * u, my - 3.5 * u), (mx + 10 * u, my - 3.5 * u), (mx + 9 * u, my + 3.5 * u), (mx - 9 * u, my + 3.5 * u)], WHITE, 2.6 * u)
        for kx in (-5, 0, 5):
            p.stroke([(mx + kx * u, my - 3.2 * u), (mx + kx * u, my + 3.2 * u)], 1.4 * u, INK)
    elif kind == "grin":
        _draw_d_mouth(p, mx, my - 1.5 * u, 12.0 * u, 8.2 * u, u, teeth=True, tongue=False)
    elif kind == "laugh":
        _draw_d_mouth(p, mx, my - 1.0 * u, 15.0 * u, 11.0 * u, u, teeth=True, tongue=True)
    elif kind == "O":
        p.ell(mx, my + 2.0 * u, 9.0 * u, 11.2 * u, MOUTH, 3.0 * u)
    elif kind == "wave":
        pts = [(mx - 9 * u + i * 1.5 * u, my + 1.6 * u * math.sin(i * 1.3)) for i in range(13)]
        p.stroke(pts, 3.0 * u)
    elif kind == "teeth":
        p.poly([(mx - 11.5 * u, my - 4 * u), (mx + 11.5 * u, my - 4 * u), (mx + 10.5 * u, my + 4 * u), (mx - 10.5 * u, my + 4 * u)], WHITE, 2.8 * u)
        for kx in (-1, 0, 1):
            p.stroke([(mx + kx * 5.8 * u, my - 4 * u), (mx + kx * 5.8 * u, my + 4 * u)], 1.5 * u, INK)


def render_character_card(
    out_path: str,
    jacket: str = "#3b4252",
    pants: str = "#2e3440",
    boots: str = INK,
    hat: Optional[str] = "fedora",
    skin: str = SKIN,
    expr: str = "neutral",
    mouth_override: Optional[str] = None,
    mode: str = "stand",
    pose: str = "stand",
    phase: float = 0.0,
    facing: int = 1,
    look: float = 0.0,
    blink: bool = False,
    half_blink: bool = False,
    wave: Optional[float] = None,
    prop: Optional[str] = None,
    vest: Optional[str] = None,
    tie: Optional[str] = None,
    belt: Optional[str] = None,
    sash: Optional[str] = None,
    glasses: bool = False,
    moustache: Optional[str] = None,
    hair_col: str = "#4a3328",
    build: str = "adult",
    head_tilt: float = 0.0,
    seed: int = 1,
) -> str:
    """Renders a 600x1000 toon.ts-accurate 2D character sprite card to PNG."""
    canvas = Image.new("RGBA", (600 * SCALE, 1000 * SCALE), (0, 0, 0, 0))
    p = Pen(canvas)

    light = math.radians(-125)
    thick = thick_angle(light)

    builds = {
        "adult": (118.0, 1.10, 1.40, 0.80),
        "stout": (118.0, 1.15, 1.32, 0.92),
        "kid":   (112.0, 0.85, 1.00, 0.72),
    }
    ha, torso_mul, legs_mul, tw = builds.get(build, builds["adult"])

    H = head_blob(seed, ha, facing)
    W = 2 * H["a"]
    HH = 2 * H["b"]
    u = W / 100.0
    ow = 5.0 * u

    torso_h = torso_mul * HH
    legs_h = legs_mul * HH
    tall = (1.0 + torso_mul + legs_mul) * HH
    sole = 975.0

    two = math.tau
    bob = 0.032 * tall * math.cos(2 * two * phase) if mode == "march" else (0.018 * tall * math.cos(2 * two * phase) if mode == "stroll" else (0.025 * tall if pose == "slump" else 0.0))
    torso_bot = sole - legs_h + bob
    chin = torso_bot - torso_h
    hc = chin - H["b"]
    crown = hc - H["b"]
    hip_y = torso_bot - 0.12 * HH

    leg_col = mix_col(pants, INK, 0.55)
    arm_col = mix_col(jacket, INK, 0.45)
    leg_w = 5.6 * u
    foot_w = 7.2 * u

    # 1. Legs & Boots
    lift_amt = 65.0 * (1.25 if mode == "march" else 0.60 if mode == "stroll" else 0.0)
    for side, ph in ((-1, 0.0), (1, 0.5)):
        up = max(0.0, math.sin(two * (phase + ph))) * lift_amt
        hx, fx, fy = 300 + side * 15 * u, 300 + side * 22 * u, sole - 4 * u - up
        kx = (hx + fx) / 2 + side * (1.5 * u + up * 0.18)
        ky = (hip_y + fy) / 2 - up * 0.08
        p.stroke(curve_pts((hx, hip_y), (kx, ky), (fx, fy)), leg_w, leg_col)
        if boots != INK:
            p.stroke([(fx - side * 3 * u, fy), (fx + side * 13 * u, fy + 0.5 * u)], foot_w + 2.8, INK)
        p.stroke([(fx - side * 3 * u, fy), (fx + side * 13 * u, fy + 0.5 * u)], foot_w, boots)

    # 2. Upper Body Tilt / Sway
    sway = 2.4 * math.sin(two * phase) if mode == "march" else (1.4 * math.sin(two * phase) if mode == "stroll" else (-3.0 * facing if pose == "slump" else 0.0))
    p.rot = (math.radians(sway), 300.0, hip_y, 0.0, 0.0) if sway else None

    ta = (tw / 2.0) * W / 1.06
    tb = 0.5 * (torso_bot - (chin - 0.25 * HH))
    tcx, tcy = 300 + 3 * u * facing, torso_bot - tb
    tp = blob_pts(tcx, tcy, ta, tb, 2.2, 2.6, 0.12, 0.04 * facing, 0.0, 0.006, seed + 7)

    def shoulder(side: int) -> Tuple[float, float]:
        return (tcx + side * 0.85 * ta, chin + 0.12 * HH)

    def hang_arm(side: int, fwd: float) -> Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float]]:
        S = shoulder(side)
        ex = tcx + side * (1.12 * ta + 4 * u)
        hx = ex + side * 3 * u - side * 6 * u * max(0.0, fwd) + side * 4 * u * max(0.0, -fwd)
        return (S, (ex, S[1] + 0.48 * HH), (hx, chin + 1.04 * HH - abs(fwd) * 9 * u))

    sw = math.sin(two * phase) if mode in ("march", "stroll") else 0.0
    arm_l = hang_arm(-1, -sw)
    if pose == "hand_on_hip":
        S = shoulder(-1)
        arm_l = (S, (tcx - 1.32 * ta, S[1] + 0.34 * HH), (tcx - 0.92 * ta, torso_bot - 0.22 * HH))

    # Right arm acting pose / wave / prop
    front_right = False
    if wave is not None:
        S = shoulder(1)
        arm_r = (S, (tcx + 1.15 * ta + 10 * u, S[1] - 0.24 * HH), (tcx + 1.24 * ta + 16 * u + 10 * u * wave, S[1] - 0.62 * HH))
    elif pose == "fist_raise":
        S = shoulder(1)
        arm_r = (S, (tcx + 1.22 * ta + 6 * u, S[1] - 0.18 * HH), (tcx + 1.08 * ta + 12 * u, S[1] - 0.72 * HH))
    elif pose == "point_up":
        S = shoulder(1)
        arm_r = (S, (tcx + 1.25 * ta + 8 * u, S[1] - 0.12 * HH), (tcx + 1.18 * ta + 14 * u, S[1] - 0.78 * HH))
    elif pose == "point_forward":
        S = shoulder(1)
        arm_r = (S, (tcx + 1.28 * ta + 10 * u, S[1] + 0.08 * HH), (tcx + 1.55 * ta + 24 * u, S[1] + 0.04 * HH))
    elif pose == "hands_wide":
        S1, S2 = shoulder(-1), shoulder(1)
        arm_l = (S1, (tcx - 1.35 * ta, S1[1] + 0.18 * HH), (tcx - 1.55 * ta - 12 * u, S1[1] - 0.12 * HH))
        arm_r = (S2, (tcx + 1.35 * ta, S2[1] + 0.18 * HH), (tcx + 1.55 * ta + 12 * u, S2[1] - 0.12 * HH))
    elif pose == "thinking_chin":
        S = shoulder(1)
        arm_r = (S, (tcx + 1.15 * ta + 6 * u, S[1] + 0.22 * HH), (300 + 16 * u * facing, chin - 2 * u))
        front_right = True
    elif prop in ("mic", "megaphone"):
        S = shoulder(1)
        arm_r = (S, (tcx + 1.08 * ta + 8 * u, S[1] + 0.15 * HH), (tcx + 0.65 * ta, S[1] - 0.18 * HH))
        front_right = True
    elif prop in ("radio", "newspaper", "dollar", "briefcase", "book", "cash_stack", "bread", "scroll", "chisel", "magnifying", "trophy", "bottle"):
        S = shoulder(1)
        arm_r = (S, (tcx + 1.05 * ta + 4 * u, S[1] + 0.35 * HH), (tcx + 0.70 * ta, S[1] + 0.24 * HH))
        front_right = True
    else:
        arm_r = hang_arm(1, sw)

    p.stroke(curve_pts(*arm_l), 5.2 * u, arm_col)
    p.dot(arm_l[2][0], arm_l[2][1], 5.5 * u, INK)
    if not front_right:
        p.stroke(curve_pts(*arm_r), 5.2 * u, arm_col)
        p.dot(arm_r[2][0], arm_r[2][1], 5.5 * u, INK)
        if pose == "point_up":
            px, py = arm_r[2]
            p.stroke([(px, py), (px + 2 * u, py - 12 * u)], 2.8 * u, INK)

    # Torso + soft Gaussian crescent + inner rim + outfit details
    p.shaded_fill(tp, jacket, mul_col(jacket, SH_CLOTH), light, ta, shift=0.52, soft=0.18)

    def draw_outfit_layers(sp: Pen):
        cx = tcx + 5 * u * facing
        if tie:
            sp.poly([(cx - 12 * u, chin - 2 * u), (cx + 12 * u, chin - 2 * u), (cx, chin + 32 * u)], "#f2efe9", 2.2 * u)
            sp.poly([(cx - 3.5 * u, chin + 10 * u), (cx + 3.5 * u, chin + 10 * u), (cx + 4.5 * u, chin + 48 * u), (cx, chin + 56 * u), (cx - 4.5 * u, chin + 48 * u)], tie, 2.0 * u)
        if vest:
            sp.poly([(tcx - ta, chin - 4 * u), (cx - 10 * u, chin - 4 * u), (cx - 10 * u, torso_bot), (tcx - ta, torso_bot)], vest, 2.5 * u)
            sp.poly([(cx + 10 * u, chin - 4 * u), (tcx + ta, chin - 4 * u), (tcx + ta, torso_bot), (cx + 10 * u, torso_bot)], vest, 2.5 * u)
        if sash:
            sp.poly([(tcx - ta, chin + 12 * u), (tcx + ta, torso_bot - 14 * u), (tcx + ta, torso_bot), (tcx - ta, chin + 28 * u)], sash, 2.4 * u)
        if belt:
            by = torso_bot - 18 * u
            sp.poly([(tcx - ta, by - 5 * u), (tcx + ta, by - 5 * u), (tcx + ta, by + 5 * u), (tcx - ta, by + 5 * u)], belt, 2.2 * u)
            sp.poly([(cx - 6 * u, by - 6 * u), (cx + 6 * u, by - 6 * u), (cx + 6 * u, by + 6 * u), (cx - 6 * u, by + 6 * u)], "#e6be4c", 2.0 * u)

    p.clip_draw(tp, draw_outfit_layers)
    if not tie:
        for i in range(3):
            by = chin + 0.18 * HH + i * 0.22 * HH
            p.dot(tcx + 3 * u * facing, by, 2.6 * u, INK)
            p.dot(tcx + 3 * u * facing, by, 1.8 * u, "#e4e6ea")
    p.rim_light(tp, mix_col(jacket, WHITE, 0.45), light, 2.2 * u, alpha=110)
    p.ink_ring(tp, ow, thick)

    # Front arm + Props held in hand
    if front_right:
        p.stroke(curve_pts(*arm_r), 5.2 * u, arm_col)
        p.dot(arm_r[2][0], arm_r[2][1], 5.5 * u, INK)
        hx, hy = arm_r[2]
        if prop == "mic":
            p.stroke([(hx, hy + 10 * u), (hx + 4 * u, hy - 28 * u)], 3.8 * u, "#3c3e45")
            p.ell(hx + 5 * u, hy - 34 * u, 8.5 * u, 10.5 * u, "#a4aab5", 2.4 * u)
        elif prop == "dollar":
            p.poly([(hx - 18 * u, hy - 22 * u), (hx + 22 * u, hy - 22 * u), (hx + 22 * u, hy + 2 * u), (hx - 18 * u, hy + 2 * u)], "#6cc26f", 2.4 * u)
            p.ell(hx + 2 * u, hy - 10 * u, 5 * u, 6 * u, "#418b44", 0)
        elif prop == "cash_stack":
            for dy_s in (0, -5 * u, -10 * u):
                p.poly([(hx - 19 * u, hy - 16 * u + dy_s), (hx + 21 * u, hy - 16 * u + dy_s), (hx + 21 * u, hy + 2 * u + dy_s), (hx - 19 * u, hy + 2 * u + dy_s)], "#74c277", 2.2 * u)
            p.poly([(hx - 4 * u, hy - 26 * u), (hx + 6 * u, hy - 26 * u), (hx + 6 * u, hy + 2 * u), (hx - 4 * u, hy + 2 * u)], "#f0dec0", 1.8 * u)
        elif prop == "newspaper":
            p.poly([(hx - 20 * u, hy - 26 * u), (hx + 22 * u, hy - 20 * u), (hx + 18 * u, hy + 10 * u), (hx - 24 * u, hy + 4 * u)], "#f2ebd9", 2.4 * u)
            p.stroke([(hx - 14 * u, hy - 16 * u), (hx + 12 * u, hy - 12 * u)], 3.5 * u, INK)
            p.stroke([(hx - 15 * u, hy - 6 * u), (hx + 8 * u, hy - 3 * u)], 2.2 * u, "#66625c")
        elif prop == "book":
            p.poly([(hx - 18 * u, hy - 28 * u), (hx + 18 * u, hy - 24 * u), (hx + 16 * u, hy + 8 * u), (hx - 20 * u, hy + 4 * u)], "#b83b3b", 2.4 * u)
            p.poly([(hx - 14 * u, hy - 22 * u), (hx + 12 * u, hy - 19 * u), (hx + 12 * u, hy - 12 * u), (hx - 14 * u, hy - 15 * u)], "#f4ede0", 1.6 * u)
        elif prop == "megaphone":
            p.poly([(hx, hy - 4 * u), (hx + 34 * u, hy - 18 * u), (hx + 34 * u, hy + 14 * u), (hx, hy + 4 * u)], "#d65245", 2.4 * u)
        elif prop == "bread":
            p.ell(hx + 2 * u, hy - 8 * u, 20 * u, 9.5 * u, "#d9984e", 2.4 * u)
        elif prop == "scroll":
            p.poly([(hx - 15 * u, hy - 26 * u), (hx + 15 * u, hy - 26 * u), (hx + 15 * u, hy + 6 * u), (hx - 15 * u, hy + 6 * u)], "#f5e8c8", 2.4 * u)
            p.stroke([(hx - 9 * u, hy - 15 * u), (hx + 9 * u, hy - 15 * u)], 2.2 * u, INK)
            p.stroke([(hx - 9 * u, hy - 7 * u), (hx + 6 * u, hy - 7 * u)], 2.0 * u, INK)
        elif prop == "chisel":
            p.stroke([(hx - 10 * u, hy + 8 * u), (hx + 16 * u, hy - 24 * u)], 4.2 * u, "#8a5a3c")
            p.poly([(hx + 8 * u, hy - 30 * u), (hx + 28 * u, hy - 18 * u), (hx + 22 * u, hy - 12 * u), (hx + 4 * u, hy - 22 * u)], "#a4aab5", 2.2 * u)
        elif prop == "magnifying":
            p.stroke([(hx, hy + 6 * u), (hx + 10 * u, hy - 12 * u)], 3.8 * u, "#5a3b2a")
            p.ell(hx + 14 * u, hy - 24 * u, 13 * u, 13 * u, "#b8e4f5", 2.8 * u)
        elif prop == "trophy":
            p.poly([(hx - 10 * u, hy - 24 * u), (hx + 10 * u, hy - 24 * u), (hx + 6 * u, hy - 6 * u), (hx - 6 * u, hy - 6 * u)], "#f0c646", 2.2 * u)
            p.stroke([(hx, hy - 6 * u), (hx, hy + 4 * u)], 3.2 * u, "#c29424")
            p.poly([(hx - 8 * u, hy + 4 * u), (hx + 8 * u, hy + 4 * u), (hx + 10 * u, hy + 9 * u), (hx - 10 * u, hy + 9 * u)], "#6b4828", 1.8 * u)
        elif prop == "bottle":
            p.poly([(hx - 8 * u, hy - 16 * u), (hx + 8 * u, hy - 16 * u), (hx + 8 * u, hy + 6 * u), (hx - 8 * u, hy + 6 * u)], "#738f54", 2.2 * u)
            p.poly([(hx - 4 * u, hy - 26 * u), (hx + 4 * u, hy - 26 * u), (hx + 4 * u, hy - 16 * u), (hx - 4 * u, hy - 16 * u)], "#738f54", 2.0 * u)

    # 3. Head with soft Gaussian crescent shading
    total_head_rot = sway + head_tilt
    p.rot = (math.radians(total_head_rot), 300.0, chin, 0.0, 0.0) if total_head_rot else None
    hp = blob_pts(300, hc, H["a"], H["b"], H["n_top"], H["n_bot"], H["egg"], H["asym"], H["rot"], H["noise"], seed)
    sh_mult = SH_SKIN if skin in ("#fcf7f2", WHITE) else SH_WARM
    p.shaded_fill(hp, skin, mul_col(skin, sh_mult), light, H["a"], shift=0.30, soft=0.095)
    p.ink_ring(hp, ow, thick)

    # Hat / Hair
    if hat == "fedora":
        yb = crown + 0.17 * HH
        ht = 0.42 * HH
        wb, wt = 0.34 * W, 0.28 * W
        body = [(300 - wb, yb), (300 - wt, yb - ht), (300 + wt, yb - ht), (300 + wb, yb)]
        p.shaded_fill(body, "#44404c", mul_col("#44404c", SH_FELT), light, wt)
        p.poly([(300 - wb * 0.96, yb - 6 * u), (300 + wb * 0.96, yb - 6 * u), (300 + wb, yb), (300 - wb, yb)], "#8e3e46", 0)
        p.poly(body, None, ow * 0.85)
        p.ell(300, yb + 2 * u, 0.48 * W, 0.055 * HH, "#27242d", ow * 0.85)
    elif hat == "tophat":
        yb = crown + 0.22 * HH
        ht = 0.72 * HH
        wb, wt = 0.31 * W, 0.34 * W
        body = [(300 - wb, yb), (300 - wt, yb - ht), (300 + wt, yb - ht), (300 + wb, yb)]
        p.shaded_fill(body, "#2e2a36", mul_col("#2e2a36", SH_FELT), light, wt)
        p.poly([(300 - wb * 0.98, yb - 7 * u), (300 + wb * 0.98, yb - 7 * u), (300 + wb, yb), (300 - wb, yb)], "#b84540", 0)
        p.poly(body, None, ow * 0.85)
        p.ell(300, yb + 1 * u, 0.45 * W, 0.05 * HH, "#1d1b22", ow * 0.85)
    elif hat == "cap":
        yb = crown + 0.24 * HH
        arc = [(x, y) for x, y in hp if y < yb]
        if len(arc) >= 3:
            p.shaded_fill(arc, "#685848", mul_col("#685848", SH_FELT), light, H["a"])
            p.poly(arc, None, ow * 0.85)
            p.ell(300 + 8 * u * facing, yb, 0.40 * W, 0.045 * HH, "#362e26", ow * 0.75)
    elif hat == "hair":
        cut = crown + 0.38 * HH
        arc = [(x, y) for x, y in hp if y < cut]
        if len(arc) >= 3:
            p.shaded_fill(arc, hair_col, mul_col(hair_col, SH_FELT), light, H["a"])
            p.poly(arc, None, ow * 0.85)
            # Small tuft at crown like short10
            p.stroke([(300 - 4 * u, crown + 4 * u), (300 + 4 * u, crown - 10 * u)], 2.2 * u, INK)
    elif hat == "hair_bob":
        cut = crown + 0.46 * HH
        arc = [(x, y) for x, y in hp if y < cut]
        if len(arc) >= 3:
            p.shaded_fill(arc, hair_col, mul_col(hair_col, SH_FELT), light, H["a"])
            p.poly(arc, None, ow * 0.85)
        p.ell(300 - 4 * u * facing, crown - 4 * u, 16 * u, 13 * u, hair_col, ow * 0.75)
    elif hat == "officer_cap":
        yb = crown + 0.26 * HH
        ht = 0.36 * HH
        body = [(300 - 0.38 * W, yb), (300 - 0.45 * W, yb - ht), (300 + 0.45 * W, yb - ht), (300 + 0.38 * W, yb)]
        p.shaded_fill(body, "#4f4a43", mul_col("#4f4a43", SH_FELT), light, 0.44 * W)
        p.poly([(300 - 0.38 * W, yb - 5 * u), (300 + 0.38 * W, yb - 5 * u), (300 + 0.38 * W, yb), (300 - 0.38 * W, yb)], "#8e3032", 0)
        p.poly(body, None, ow * 0.85)
        p.dot(300 + 4 * u * facing, yb - 0.19 * HH, 3.2 * u, "#e2c055")
        p.ell(300 + 6 * u * facing, yb + 3 * u, 0.36 * W, 0.045 * HH, "#16171b", 2.2 * u, 0, 180)
    elif hat == "crown":
        yb = crown + 0.18 * HH
        pts = [(300 - 30 * u, yb), (300 - 34 * u, yb - 24 * u), (300 - 15 * u, yb - 12 * u), (300, yb - 28 * u),
               (300 + 15 * u, yb - 12 * u), (300 + 34 * u, yb - 24 * u), (300 + 30 * u, yb)]
        p.poly(pts, "#f0c646", ow * 0.85)
    elif hat == "helmet":
        yb = crown + 0.28 * HH
        arc = [(x, y) for x, y in hp if y < yb]
        if len(arc) >= 3:
            p.shaded_fill(arc, "#9da6b3", mul_col("#9da6b3", SH_FELT), light, H["a"])
            p.poly(arc, None, ow * 0.85)
        p.poly([(300 - 6 * u, yb - 16 * u), (300 - 10 * u, yb - 36 * u), (300 + 10 * u, yb - 36 * u), (300 + 6 * u, yb - 16 * u)], "#c93b3b", ow * 0.7)
    elif hat == "viking_horn":
        yb = crown + 0.30 * HH
        arc = [(x, y) for x, y in hp if y < yb]
        if len(arc) >= 3:
            p.shaded_fill(arc, "#8d96a3", mul_col("#8d96a3", SH_FELT), light, H["a"])
            p.poly(arc, None, ow * 0.85)
        for sx in (-1, 1):
            horn = [(300 + sx * 38 * u, yb - 12 * u), (300 + sx * 64 * u, yb - 36 * u), (300 + sx * 52 * u, yb - 52 * u), (300 + sx * 34 * u, yb - 24 * u)]
            p.poly(horn, "#efe5c8", ow * 0.75)
    elif hat == "viking_real":
        yb = crown + 0.30 * HH
        arc = [(x, y) for x, y in hp if y < yb]
        if len(arc) >= 3:
            p.shaded_fill(arc, "#7d8591", mul_col("#7d8591", SH_FELT), light, H["a"])
            p.poly(arc, None, ow * 0.85)
        p.stroke([(300 - 40 * u, yb), (300 + 40 * u, yb)], 3.8 * u, INK)
    elif hat == "egypt_crown":
        cut = crown + 0.48 * HH
        arc = [(x, y) for x, y in hp if y < cut]
        if len(arc) >= 3:
            p.shaded_fill(arc, "#1e1a24", mul_col("#1e1a24", SH_FELT), light, H["a"])
            p.poly(arc, None, ow * 0.85)
        yb = crown + 0.28 * HH
        p.poly([(300 - 40 * u, yb), (300 + 40 * u, yb), (300 + 38 * u, yb - 10 * u), (300 - 38 * u, yb - 10 * u)], "#f0c646", ow * 0.7)
        p.dot(300 + 4 * u * facing, yb - 14 * u, 5.5 * u, "#f0c646")
    elif hat == "astronaut":
        p.ell(300, hc, H["a"] * 1.24, H["b"] * 1.22, None, ow * 1.35)
        p.arc(300 - 10 * u, hc - 10 * u, H["a"] * 0.92, H["b"] * 0.88, 195, 255, 3.2 * u, "#94d4ff")
        p.poly([(300 - 28 * u, chin - 2 * u), (300 + 28 * u, chin - 2 * u), (300 + 32 * u, chin + 8 * u), (300 - 32 * u, chin + 8 * u)], "#4b5b75", ow * 0.75)
    elif hat == "scholar_cap":
        yb = crown + 0.20 * HH
        p.poly([(300 - 44 * u, yb - 14 * u), (300, yb - 28 * u), (300 + 44 * u, yb - 14 * u), (300, yb)], "#2b2a36", ow * 0.8)
        p.poly([(300 - 24 * u, yb + 4 * u), (300 + 24 * u, yb + 4 * u), (300 + 24 * u, yb - 10 * u), (300 - 24 * u, yb - 10 * u)], "#2b2a36", ow * 0.75)
        p.stroke([(300 + 34 * u, yb - 14 * u), (300 + 38 * u, yb + 10 * u)], 2.6 * u, "#e6be4c")

    # 4. Refined Face (asymmetric brows, eyes, sweat, glasses, teeth-clipped mouths)
    F = FACE_MAP.get(expr, FACE_MAP["neutral"])
    fx = 300 + 7 * u * facing
    ex = (12.0 if F["eye"][0] in ("shock", "shock_sm") else 13.0) * u
    ey = hc
    has_brim = hat in ("fedora", "tophat", "officer_cap", "cap", "helmet", "viking_horn", "viking_real", "scholar_cap")

    for side in (-1, 1):
        x = fx + side * ex
        raw_eye = F["eye"][0] if side == -1 else F["eye"][1]
        if blink and raw_eye not in ("happy", "squeeze"):
            ekind = "dash"
        elif half_blink and raw_eye not in ("happy", "squeeze", "shock"):
            ekind = "half"
        else:
            ekind = raw_eye

        draw_eye(p, ekind, x, ey, u, side, look)
        if glasses:
            p.ell(x, ey, 11.5 * u, 9.5 * u, None, 2.4 * u)

        dI, dO = F["brow_l"] if side == -1 else F["brow_r"]
        by = ey - (17.0 if has_brim else 20.0) * u
        if ekind == "shock":
            p.arc(x, by - 6 * u, 9 * u, 3 * u, 200, 340, 4 * u)
        else:
            taper(p, (x - side * 8.5 * u, by + dI * u), (x + side * 8.5 * u, by + dO * u), 5.0 * u, 2.5 * u)

    if glasses:
        p.stroke([(fx - 3 * u, ey), (fx + 3 * u, ey)], 2.4 * u)

    if F.get("sweat"):
        sx = 300 + 38 * u * (facing or 1)
        sy = hc - 20 * u
        p.poly([(sx, sy - 7 * u), (sx - 4.5 * u, sy + 2 * u), (sx, sy + 6 * u), (sx + 4.5 * u, sy + 2 * u)], SWEAT, 2.0 * u)

    mx = 300 + 8 * u * facing
    my = hc + 20 * u
    if moustache:
        p.poly([(mx - 10 * u, my - 4 * u), (mx + 10 * u, my - 4 * u), (mx + 11 * u, my - 9 * u), (mx - 11 * u, my - 9 * u)], moustache, 1.5 * u)

    m_kind = mouth_override if mouth_override else F["mouth"]
    draw_mouth(p, m_kind, mx, my, u)
    p.rot = None

    final = canvas.resize((600, 1000), Image.Resampling.LANCZOS)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    final.save(out_path)
    return out_path


def render_fx_card(out_path: str, kind: str) -> str:
    """Renders crisp 2D cartoon FX sprites (burst, wave, shock, note, dollar, question) matching STYLE_BIBLE."""
    S = 512
    img = Image.new("RGBA", (S * 2, S * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    cx, cy = S, S

    if kind == "burst":
        rays = 10
        pts = []
        for i in range(rays * 2):
            ang = (i * math.pi) / rays
            r = 410 if i % 2 == 0 else 190
            pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
        d.polygon(pts, fill=hex_to_rgba("#ffe47a", 245))
        d.line(pts + [pts[0]], fill=hex_to_rgba(INK, 255), width=16, joint="curve")
    elif kind == "wave":
        for idx, rad in enumerate((140, 240, 340)):
            w = 34 - idx * 6
            box = [cx - rad, cy - rad, cx + rad, cy + rad]
            d.arc(box, start=-42, end=42, fill=hex_to_rgba(INK, 255), width=w + 18)
            d.arc(box, start=-40, end=40, fill=hex_to_rgba("#ffcf56", 255), width=w)
    elif kind == "shock":
        for ang_deg in (-32, 0, 32):
            a = math.radians(ang_deg - 90)
            p1 = (cx + 120 * math.cos(a), cy + 160 + 120 * math.sin(a))
            p2 = (cx + 300 * math.cos(a), cy + 160 + 300 * math.sin(a))
            d.line([p1, p2], fill=hex_to_rgba(INK, 255), width=42)
            d.line([p1, p2], fill=hex_to_rgba("#ff5e5b", 255), width=24)
    elif kind == "note":
        d.ellipse([260, 580, 440, 720], fill=hex_to_rgba(INK, 255))
        d.line([(425, 630), (425, 220), (680, 170), (680, 560)], fill=hex_to_rgba(INK, 255), width=38)
        d.ellipse([520, 510, 695, 650], fill=hex_to_rgba(INK, 255))
        d.polygon([(425, 220), (680, 170), (680, 270), (425, 320)], fill=hex_to_rgba("#ffd84a", 255))
    elif kind == "dollar":
        d.rounded_rectangle([180, 320, 840, 700], radius=36, fill=hex_to_rgba("#6bc96f", 255), outline=hex_to_rgba(INK, 255), width=20)
        d.ellipse([430, 410, 590, 610], fill=hex_to_rgba("#3e8e41", 255), outline=hex_to_rgba(INK, 255), width=12)
    elif kind == "question":
        d.arc([370, 200, 650, 470], start=185, end=45, fill=hex_to_rgba(INK, 255), width=68)
        d.line([(610, 415), (512, 540), (512, 650)], fill=hex_to_rgba(INK, 255), width=68)
        d.arc([370, 200, 650, 470], start=185, end=45, fill=hex_to_rgba("#ffd84a", 255), width=42)
        d.line([(610, 415), (512, 540), (512, 650)], fill=hex_to_rgba("#ffd84a", 255), width=42)
        d.ellipse([472, 710, 552, 790], fill=hex_to_rgba("#ffd84a", 255), outline=hex_to_rgba(INK, 255), width=14)

    final = img.resize((S, S), Image.Resampling.LANCZOS)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    final.save(out_path)
    return out_path
