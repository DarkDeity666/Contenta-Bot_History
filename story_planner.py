"""
Story Planner - Clause-by-Clause 3D Scene & Camera Director + Self-Learning Memory
Converts any narration script + Whisper word timings into a multi-scene, 14-24 shot
Nafay-style Three.js ShortPlan (plan.json), plus YouTube SEO metadata.
Zero explanatory text banners inside the 3D world: every spoken clause triggers literal
3D environments, animated props, character performances, camera glides, and particle FX.
"""

import os
import re
import json
from typing import Dict, Any, List, Tuple, Optional
from config import BASE_DIR, GEMINI_API_KEY, GROQ_API_KEY

MEMORY_PATH = os.path.join(str(BASE_DIR), "director_memory.json")


def load_director_memory() -> Dict[str, Any]:
    default_mem = {
        "runs": 0,
        "avg_qa_score": 0.0,
        "preferred_dof_coc": 0.17,
        "preferred_push_zoom": -2.6,
        "max_shot_sec": 4.2,
        "min_shot_sec": 1.7,
        "lessons": [],
        "custom_keyword_props": {},
    }
    if os.path.exists(MEMORY_PATH):
        try:
            data = json.load(open(MEMORY_PATH, "r", encoding="utf-8"))
            default_mem.update(data)
        except Exception:
            pass
    return default_mem


def save_director_memory(mem: Dict[str, Any]):
    os.makedirs(os.path.dirname(MEMORY_PATH), exist_ok=True)
    with open(MEMORY_PATH, "w", encoding="utf-8") as f:
        json.dump(mem, f, indent=2, ensure_ascii=False)


def split_clauses(script_text: str, words: List[Dict[str, Any]], total_dur: float, max_sec: float = 4.2, min_sec: float = 1.7) -> List[Dict[str, Any]]:
    """
    Splits script & aligned Whisper words into tightly synced spoken clauses (1.7s - 4.2s),
    targeting 14-22 shots per 60s Short matching Nafay pacing.
    """
    if not words:
        raw_parts = [p.strip() for p in re.split(r"(?<=[.!?;:—])\s+", script_text.strip()) if p.strip()]
        if not raw_parts:
            raw_parts = [script_text.strip() or "History unfolds."]
        per = max(2.0, total_dur / max(1, len(raw_parts)))
        clauses = []
        t = 0.0
        for p in raw_parts:
            e = min(total_dur, t + per)
            clauses.append({"text": p, "start": t, "end": e})
            t = e
        return clauses

    clauses: List[Dict[str, Any]] = []
    cur_words: List[Dict[str, Any]] = []

    def flush(next_start: Optional[float] = None):
        if not cur_words:
            return
        s = float(cur_words[0]["start"])
        e = float(cur_words[-1]["end"])
        if next_start is not None and next_start - e < 0.28:
            e = next_start
        txt = " ".join(w["word"] for w in cur_words).strip()
        clauses.append({"text": txt, "start": s, "end": max(s + 0.4, e)})
        cur_words.clear()

    for idx, w in enumerate(words):
        cur_words.append(w)
        tok = w["word"].strip()
        cur_dur = float(w["end"]) - float(cur_words[0]["start"])
        has_punct = tok.endswith((".", "!", "?", ";", ":", "—", ","))
        next_gap = (float(words[idx + 1]["start"]) - float(w["end"])) if idx + 1 < len(words) else 0.5
        should_cut = (
            (has_punct and cur_dur >= min_sec)
            or (next_gap > 0.34 and cur_dur >= min_sec)
            or (cur_dur >= max_sec and len(cur_words) >= 5)
        )
        if should_cut:
            flush(float(words[idx + 1]["start"]) if idx + 1 < len(words) else None)

    flush()
    if clauses:
        clauses[0]["start"] = 0.0
        clauses[-1]["end"] = total_dur
    return clauses


def _classify_clause_visual(clause_text: str, full_script: str, clause_idx: int) -> Dict[str, Any]:
    """
    Maps any spoken clause to a literal 3D diorama scene (EnvKind, Props, Actors, FX, Lighting).
    Inspects both the active clause AND surrounding script context so visual continuity stays tight.
    """
    t = clause_text.lower()
    ctx = full_script.lower()

    # 1. Moon / Apollo / Space beat
    if any(k in t for k in ("moon", "apollo", "1969", "lunar", "astronaut", "spacecraft", "space")):
        return {
            "env": "moon",
            "look": "space",
            "stars": True,
            "props": [
                {"id": f"lander_{clause_idx}", "kind": "lunar_lander", "pos": [0, 0, -4]},
                {"id": f"earth_{clause_idx}", "kind": "planet_earth", "pos": [-12, 16, -48], "scale": 2.1, "spin": [0, 0.14, 0]},
            ],
            "actors": [
                {"id": f"astro_{clause_idx}", "role": "astronaut", "seed": 20 + clause_idx, "pos": [3.0, 0, 0.8], "facing": -0.6, "pose": "stroll", "expr": "grin", "prop": "flag"},
            ],
            "fx": [
                {"id": f"fire_{clause_idx}", "kind": "fire", "pos": [0, 1.4, -4], "scale": 1.8},
                {"id": f"puff_{clause_idx}", "kind": "puff", "pos": [0, 0.5, -4], "scale": 2.8},
            ],
        }

    # 2. Asteroid / Meteor / Tunguska Siberia beat
    if any(k in t for k in ("asteroid", "fireball", "meteor", "tunguska", "crater", "siberia", "trees", "forest", "shockwave", "explosion", "flattened")):
        blown = any(k in t for k in ("flat", "knocked", "blast", "shockwave", "no impact", "crater", "century", "remember", "expedition"))
        return {
            "env": "siberia_forest",
            "look": "golden" if any(k in t for k in ("fireball", "blast", "heat")) else "day",
            "clouds": True,
            "props": [
                {"id": f"ast_{clause_idx}", "kind": "asteroid", "pos": [0, 7.5 if not blown else 14, -10], "rot": [0.4, 0.3, 0.2]} if not blown else {"id": f"pt_c_{clause_idx}", "kind": "fallen_tree", "pos": [0, 0, -5], "rot": [0, 0.4, 0]},
                {"id": f"p1_{clause_idx}", "kind": "fallen_tree" if blown else "pine_tree", "pos": [-5.2, 0, -6.5], "rot": [0, 2.2, 0]},
                {"id": f"p2_{clause_idx}", "kind": "fallen_tree" if blown else "pine_tree", "pos": [5.4, 0, -7.0], "rot": [0, -0.7, 0]},
                {"id": f"p3_{clause_idx}", "kind": "pine_tree", "pos": [-9.5, 0, -14]},
                {"id": f"p4_{clause_idx}", "kind": "pine_tree", "pos": [9.5, 0, -15]},
            ],
            "actors": [
                {"id": f"sci_{clause_idx}", "role": "scientist" if "expedition" in t or "research" in t else "citizen", "seed": 40 + clause_idx, "pos": [2.2, 0, 3.2], "facing": -0.4, "pose": "stand", "expr": "shock" if "blast" in t or "fireball" in t else "neutral", "prop": "magnifying" if "expedition" in t else None},
            ],
            "fx": [
                {"id": f"sp_{clause_idx}", "kind": "spark" if "blast" in t or "fireball" in t else "puff", "pos": [0, 3.2 if not blown else 1.2, -5.5], "scale": 3.4},
            ],
        }

    # 3. Boston Molasses Flood beat
    if "molasses" in ctx or any(k in t for k in ("molasses", "storage tank", "tank burst", "boston", "sweet", "gallons", "court", "company")):
        if any(k in t for k in ("court", "legal", "testimony", "company", "responsible", "safety")):
            return {
                "env": "courtroom",
                "look": "day",
                "props": [
                    {"id": f"sc_{clause_idx}", "kind": "scale_justice", "pos": [0, 0, -2.5]},
                    {"id": f"col_{clause_idx}", "kind": "palace_column", "pos": [-5.5, 0, -7]},
                    {"id": f"col2_{clause_idx}", "kind": "palace_column", "pos": [5.5, 0, -7]},
                ],
                "actors": [
                    {"id": f"judge_{clause_idx}", "role": "judge", "seed": 50 + clause_idx, "pos": [-1.8, 0, 1.5], "facing": 0.4, "pose": "stand", "expr": "stern", "prop": "hammer"},
                    {"id": f"cit_{clause_idx}", "role": "citizen", "seed": 51 + clause_idx, "pos": [2.2, 0, 2.5], "facing": -0.5, "pose": "stand", "expr": "nervous", "prop": "scroll"},
                ],
                "fx": [],
            }
        has_wave = any(k in t for k in ("wave", "surge", "rushed", "flood", "trapped", "rescuers", "swept", "smell"))
        return {
            "env": "boston_street",
            "look": "storm" if has_wave else "day",
            "clouds": True,
            "props": [
                {"id": f"tank_{clause_idx}", "kind": "storage_tank", "pos": [-4.5, 0, -11]},
                {"id": f"wave_{clause_idx}", "kind": "molasses_wave" if has_wave else "brick_house", "pos": [1.5, 0, -3.5 if has_wave else -11], "seed": clause_idx},
                {"id": f"h1_{clause_idx}", "kind": "brick_house", "pos": [-10.5, 0, -8], "color": "#b85c42", "accent": "#3e3b46", "seed": 3},
                {"id": f"h2_{clause_idx}", "kind": "brick_house", "pos": [10.5, 0, -9], "color": "#c9794c", "accent": "#463c3a", "seed": 4},
            ],
            "actors": [
                {"id": f"wrk_{clause_idx}", "role": "worker", "seed": 60 + clause_idx, "pos": [3.2, 0, 3.0], "facing": -0.7, "pose": "fall" if "trapped" in t else "march", "expr": "shock"},
                {"id": f"cit2_{clause_idx}", "role": "citizen", "seed": 61 + clause_idx, "pos": [-2.2, 0, 4.2], "facing": 0.6, "pose": "stroll", "expr": "nervous"},
            ],
            "fx": [
                {"id": f"spl_{clause_idx}", "kind": "puff" if not has_wave else "splash", "pos": [0.8, 1.4, -2.0], "scale": 2.8, "color": "#6b3818"},
            ],
        }

    # 4. Viking Horned Helmet vs Opera vs Gjermundbu beat
    if "viking" in ctx or any(k in t for k in ("viking", "horned", "helmet", "norway", "opera", "warriors", "gjermundbu")):
        is_horned = any(k in t for k in ("horned", "movie", "opera", "1800s", "artists", "dramatic", "costume", "modern"))
        return {
            "env": "viking_fjord",
            "look": "day" if not is_horned else "golden",
            "water": True,
            "waterY": -0.6,
            "clouds": True,
            "props": [
                {"id": f"helm_{clause_idx}", "kind": "horned_helmet" if is_horned else "iron_helmet", "pos": [0, 0.2, 0], "scale": 1.15, "spin": [0, 0.22, 0]},
                {"id": f"ship_{clause_idx}", "kind": "viking_longship", "pos": [-6.5, -0.3, -12], "rot": [0, 0.4, 0], "bob": [0.16, 0.5]},
            ],
            "actors": [
                {"id": f"vik1_{clause_idx}", "role": "viking", "seed": 70 + clause_idx, "variant": 2 if is_horned else 1, "pos": [-3.0, 0, 3.2], "facing": 0.4, "pose": "stand", "expr": "grin" if is_horned else "stern"},
                {"id": f"vik2_{clause_idx}", "role": "scientist" if "archaeolog" in t else "viking", "seed": 72 + clause_idx, "variant": 1, "pos": [3.2, 0, 2.8], "facing": -0.5, "pose": "stand", "expr": "neutral", "prop": "magnifying" if "archaeolog" in t else None},
            ],
            "fx": [
                {"id": f"fxv_{clause_idx}", "kind": "spark" if is_horned else "creak", "pos": [0, 2.2, 0], "scale": 1.6},
            ],
        }

    # 5. Cleopatra / Egypt / Pyramid / Rome / Antiquity beat
    if "pyramid" in ctx or "cleopatra" in ctx or "egypt" in ctx or any(k in t for k in ("pyramid", "khufu", "pharaoh", "cleopatra", "rome", "greek", "egypt")):
        is_rome = any(k in t for k in ("rome", "roman", "greek", "dynasty", "ptolemaic"))
        if is_rome:
            return {
                "env": "palace_hall",
                "look": "day",
                "clouds": True,
                "props": [
                    {"id": f"arch_{clause_idx}", "kind": "roman_arch", "pos": [0, 0, -7]},
                    {"id": f"colL_{clause_idx}", "kind": "palace_column", "pos": [-5.2, 0, -2]},
                    {"id": f"colR_{clause_idx}", "kind": "palace_column", "pos": [5.2, 0, -2]},
                    {"id": f"ob_{clause_idx}", "kind": "obelisk", "pos": [8, 0, -10], "scale": 0.65},
                ],
                "actors": [
                    {"id": f"cleo_{clause_idx}", "role": "cleopatra", "seed": 7, "pos": [-1.4, 0, 3.5], "facing": 0.3, "pose": "stand", "expr": "smile", "prop": "scroll"},
                    {"id": f"rom_{clause_idx}", "role": "roman", "seed": 88, "pos": [2.6, 0, 2.8], "facing": -0.45, "pose": "stand", "expr": "stern", "prop": "flag"},
                ],
                "fx": [],
            }
        show_queen = any(k in t for k in ("cleopatra", "queen", "her", "ruled", "world", "last"))
        return {
            "env": "giza",
            "look": "golden" if clause_idx % 2 == 0 else "day",
            "clouds": True,
            "props": [
                {"id": f"pyrM_{clause_idx}", "kind": "great_pyramid", "pos": [0, 0, -19]},
                {"id": f"pyrS_{clause_idx}", "kind": "great_pyramid", "pos": [-25, 0, -34], "scale": 0.7},
                {"id": f"spx_{clause_idx}", "kind": "sphinx", "pos": [12, 0, -8], "rot": [0, -0.5, 0]},
                {"id": f"obl_{clause_idx}", "kind": "obelisk", "pos": [-6.5, 0, 1.5], "scale": 0.72},
                {"id": f"pm1_{clause_idx}", "kind": "palm_tree", "pos": [-9.5, 0, 5], "seed": 2},
                {"id": f"pm2_{clause_idx}", "kind": "palm_tree", "pos": [8.5, 0, 4], "seed": 5},
            ],
            "actors": (
                [
                    {"id": f"cleo_{clause_idx}", "role": "cleopatra", "seed": 7, "pos": [-1.2, 0, 5.2], "facing": 0.25, "pose": "stand", "expr": "smile", "prop": "scroll"},
                    {"id": f"wrk_{clause_idx}", "role": "worker", "seed": 12, "pos": [3.4, 0, -1.5], "facing": -1.2, "pose": "march", "expr": "neutral", "prop": "pickaxe"},
                ]
                if show_queen
                else [
                    {"id": f"phar_{clause_idx}", "role": "pharaoh", "seed": 15, "pos": [-1.5, 0, 4.2], "facing": 0.4, "pose": "stand", "expr": "stern", "prop": "scroll"},
                    {"id": f"bld1_{clause_idx}", "role": "worker", "seed": 18, "pos": [2.5, 0, 0.5], "facing": -1.3, "pose": "march", "expr": "neutral", "prop": "pickaxe"},
                    {"id": f"bld2_{clause_idx}", "role": "worker", "seed": 19, "pos": [4.6, 0, -1.2], "facing": -1.3, "pose": "stroll", "expr": "neutral"},
                ]
            ),
            "fx": [
                {"id": f"dust_{clause_idx}", "kind": "puff", "pos": [2.5, 0.7, 0.5], "scale": 1.4},
            ],
        }

    # 6. Fossil / Mary Anning / Ichthyosaur / Museum beat
    if any(k in ctx for k in ("fossil", "ichthyosaur", "anning", "reptile")) or any(k in t for k in ("fossil", "cliff", "skeleton", "reptile", "coast", "mary")):
        return {
            "env": "jurassic_coast",
            "look": "day",
            "water": True,
            "waterY": -0.8,
            "clouds": True,
            "props": [
                {"id": f"fos_{clause_idx}", "kind": "ichthyosaur_fossil", "pos": [0, 0, -3]},
                {"id": f"p1_{clause_idx}", "kind": "pine_tree", "pos": [9, 0, -6]},
            ],
            "actors": [
                {"id": f"mary_{clause_idx}", "role": "kid", "seed": 31, "pos": [-2.8, 0, 2.8], "facing": 0.6, "pose": "stand", "expr": "grin" if "discovered" in t or "uncover" in t else "neutral", "prop": "pickaxe"},
                {"id": f"sci_{clause_idx}", "role": "scientist", "seed": 32, "pos": [3.0, 0, 3.2], "facing": -0.5, "pose": "stand", "expr": "shock", "prop": "magnifying"},
            ],
            "fx": [
                {"id": f"st_{clause_idx}", "kind": "spark", "pos": [0, 2.2, -2.5], "scale": 1.6},
            ],
        }

    # 7. Target Fixation / Lone Tree / Driver / Highway beat
    if any(k in ctx for k in ("drivers", "hitting", "fixation", "fuel truck", "baffles", "railroad", "buckling", "painted")) or any(k in t for k in ("driver", "car", "road", "highway", "truck", "fuel", "railroad", "tracks", "train", "paint")):
        if any(k in ctx for k in ("railroad", "tracks", "white", "buckl")):
            is_white = any(k in t for k in ("white", "paint", "heat", "reflect", "clever"))
            return {
                "env": "railroad_desert",
                "look": "golden" if "heat" in t or "sun" in t else "day",
                "clouds": True,
                "props": [
                    {"id": f"rail_{clause_idx}", "kind": "railroad_white" if is_white else "railroad_warped", "pos": [0, 0, -4]},
                ],
                "actors": [
                    {"id": f"eng_{clause_idx}", "role": "worker", "seed": 82, "pos": [2.2, 0, 2.5], "facing": -0.6, "pose": "stroll", "expr": "grin" if is_white else "shock", "prop": "paintbrush" if is_white else "wrench"},
                ],
                "fx": [
                    {"id": f"fxr_{clause_idx}", "kind": "creak" if not is_white else "stars", "pos": [0, 2.2, -1], "scale": 1.8},
                ],
            }
        if any(k in ctx for k in ("fuel", "tanker", "baffle", "slosh")):
            return {
                "env": "highway_tanker",
                "look": "day",
                "clouds": True,
                "props": [
                    {"id": f"trk_{clause_idx}", "kind": "tanker_truck", "pos": [0, 0, -2], "color": "#d64538"},
                ],
                "actors": [
                    {"id": f"drv_{clause_idx}", "role": "driver", "seed": 85, "pos": [3.4, 0, 3.2], "facing": -0.7, "pose": "stand", "expr": "nervous", "prop": "wrench"},
                ],
                "fx": [
                    {"id": f"spl_{clause_idx}", "kind": "splash", "pos": [0, 2.3, -2], "scale": 1.7},
                ],
            }
        return {
            "env": "highway_tree",
            "look": "golden" if clause_idx % 2 else "day",
            "clouds": True,
            "props": [
                {"id": f"tree_{clause_idx}", "kind": "lone_tree", "pos": [-4.2, 0, -7], "scale": 1.35},
                {"id": f"car_{clause_idx}", "kind": "sedan_car", "pos": [1.5, 0, 2.0], "rot": [0, -0.35, 0], "color": "#d9453a"},
            ],
            "actors": [
                {"id": f"drv_{clause_idx}", "role": "driver", "seed": 91, "pos": [3.5, 0, 4.0], "facing": -0.6, "pose": "stand", "expr": "shock"},
            ],
            "fx": [
                {"id": f"brst_{clause_idx}", "kind": "burst", "pos": [-3.0, 2.0, -5.5], "scale": 2.4},
            ],
        }

    # 8. Underwater / Shipwreck / Antikythera / Ocean / Sewer beat
    if any(k in ctx for k in ("antikythera", "shipwreck", "underwater", "sewer", "london", "bazalgette")) or any(k in t for k in ("underwater", "ocean", "sea", "diver", "gears", "sewer", "tunnel", "bricks")):
        if "sewer" in ctx or "tunnel" in t or "thames" in t or "bazalgette" in ctx:
            return {
                "env": "london_sewer",
                "look": "night",
                "props": [
                    {"id": f"swr_{clause_idx}", "kind": "sewer_tunnel", "pos": [0, 0, -5]},
                ],
                "actors": [
                    {"id": f"eng_{clause_idx}", "role": "citizen", "seed": 93, "pos": [-2.8, 1.35, 2.0], "facing": 0.5, "pose": "stroll", "expr": "stern", "prop": "torch"},
                ],
                "fx": [],
            }
        return {
            "env": "underwater_wreck",
            "look": "underwater",
            "props": [
                {"id": f"gear1_{clause_idx}", "kind": "antikythera_gear", "pos": [-1.2, 2.2, -3.5], "spin": [0, 0, 0.7]},
                {"id": f"gear2_{clause_idx}", "kind": "antikythera_gear", "pos": [2.2, 2.6, -4.0], "scale": 0.72, "spin": [0, 0, -0.95]},
            ],
            "actors": [
                {"id": f"div_{clause_idx}", "role": "diver", "seed": 95, "pos": [-3.2, 0, 2.5], "facing": 0.6, "pose": "stroll", "expr": "shock", "prop": "magnifying"},
            ],
            "fx": [
                {"id": f"bub_{clause_idx}", "kind": "bubble", "pos": [0, 1.5, -1.5], "scale": 2.4},
            ],
        }

    # 9. Aztec / Tenochtitlan / Lake Texcoco beat
    if any(k in ctx for k in ("aztec", "tenochtitlan", "texcoco", "chinampa")):
        return {
            "env": "aztec_lake",
            "look": "day",
            "water": True,
            "waterY": -0.4,
            "clouds": True,
            "props": [
                {"id": f"azt_{clause_idx}", "kind": "aztec_pyramid", "pos": [0, 0, -14]},
                {"id": f"chn_{clause_idx}", "kind": "chinampa_plot", "pos": [-4.5, -0.2, 1.5]},
            ],
            "actors": [
                {"id": f"az_{clause_idx}", "role": "aztec", "seed": 102, "pos": [2.8, 0, 3.0], "facing": -0.5, "pose": "stand", "expr": "smile", "prop": "torch"},
            ],
            "fx": [],
        }

    # 10. Versatile Historical / Time / Science / Town / War fallback (no empty stage!)
    is_dark = any(k in t for k in ("war", "wwii", "hitler", "dictator", "propaganda", "secret", "night", "trap", "warning", "danger"))
    if any(k in t for k in ("time", "years", "ancient", "century", "ago", "count", "compare", "history", "timeline")):
        primary_prop = {"id": f"hg_{clause_idx}", "kind": "hourglass", "pos": [-1.8, 0, -1.5], "scale": 1.15}
    elif any(k in t for k in ("money", "cost", "vault", "tax", "treasury", "gold")):
        primary_prop = {"id": f"vlt_{clause_idx}", "kind": "vault_safe", "pos": [0, 0, -3.5]}
    elif any(k in t for k in ("factory", "worker", "radio", "machine", "industry")):
        primary_prop = {"id": f"fct_{clause_idx}", "kind": "factory", "pos": [0, 0, -5.5]}
    else:
        primary_prop = {"id": f"ob_{clause_idx}", "kind": "obelisk", "pos": [-4.0, 0, -6.5]}

    return {
        "env": "town_bridge",
        "look": "storm" if is_dark else ("golden" if clause_idx % 3 == 2 else "day"),
        "clouds": True,
        "props": [
            primary_prop,
            {"id": f"hA_{clause_idx}", "kind": "brick_house", "pos": [-9.5, 0, -10], "color": "#c9855a", "accent": "#3e424e", "seed": clause_idx + 1},
            {"id": f"hB_{clause_idx}", "kind": "brick_house", "pos": [9.5, 0, -11], "color": "#b4604a", "accent": "#463838", "seed": clause_idx + 2},
            {"id": f"tr_{clause_idx}", "kind": "lone_tree", "pos": [5.5, 0, -4.5]},
        ],
        "actors": [
            {"id": f"hero_{clause_idx}", "role": "soldier" if is_dark else ("scientist" if "science" in ctx or "research" in t else "citizen"), "seed": 110 + clause_idx, "pos": [2.2, 0, 2.8], "facing": -0.4, "pose": "march" if is_dark else "stand", "expr": "stern" if is_dark else "smile", "prop": "scroll"},
            {"id": f"side_{clause_idx}", "role": "citizen", "seed": 115 + clause_idx, "pos": [-3.0, 0, 3.6], "facing": 0.5, "pose": "stroll", "expr": "neutral"},
        ],
        "fx": [{"id": f"fx_{clause_idx}", "kind": "stars" if "idea" in t or "remind" in t else "burst", "pos": [0, 2.6, 0], "scale": 1.3}] if clause_idx in (0, 2) else [],
    }


def _cam_move_for_shot(shot_id: int, start_f: int, end_f: int, focus_pt: List[float], style_hint: str = "glide") -> Tuple[List[Dict[str, Any]], List[float], float]:
    """
    Generates non-static, energetic camera keyframes with Nafay ease-out glides,
    orbital sweeps, low-angle awe, or close-up reveals. Zero static holds!
    """
    mid_f = start_f + max(6, int((end_f - start_f) * 0.45))
    patterns = [
        # 0: Wide -> heroic low push-in
        ([-4.2, 3.0, 11.8], [-1.2, 2.2, 7.6], 44, 38, "out"),
        # 1: Right-to-left sweeping arc
        ([6.5, 3.4, 9.8], [1.8, 2.5, 8.8], 42, 39, "smooth"),
        # 2: Low angle dramatic tilt up
        ([-1.5, 1.4, 8.2], [-0.4, 2.0, 6.4], 46, 40, "out"),
        # 3: High crane down toward subject
        ([3.2, 6.2, 12.2], [1.6, 2.9, 8.0], 44, 38, "smooth"),
        # 4: Tight punch-in on character/prop
        ([2.0, 2.3, 6.8], [0.8, 2.2, 5.4], 38, 34, "out"),
    ]
    p0, p1, f0, f1, ease = patterns[shot_id % len(patterns)]
    keys = [
        {"f": start_f, "pos": p0, "lookAt": focus_pt, "fov": f0},
        {"f": mid_f, "pos": p1, "lookAt": focus_pt, "fov": f1, "ease": ease},
        {"f": end_f - 1, "pos": [p1[0] * 0.85, p1[1] + 0.25, p1[2] - 0.9], "lookAt": focus_pt, "fov": max(32, f1 - 2.5), "ease": "smooth"},
    ]
    drift = [0.22 * (1 if shot_id % 2 == 0 else -1), 0.04, -0.45]
    return keys, drift, -2.2


def build_short_plan_from_script(
    title: str,
    script_text: str,
    words: List[Dict[str, Any]],
    duration: float,
    fps: int = 30,
    show_captions: bool = True,
) -> Dict[str, Any]:
    """
    Compiles ANY narration script + exact Whisper words into a multi-scene,
    14-24 shot Three.js ShortPlan ready for `studio3d/scripts/render-short.mjs`.
    """
    mem = load_director_memory()
    max_s = float(mem.get("max_shot_sec", 4.1))
    min_s = float(mem.get("min_shot_sec", 1.7))

    clauses = split_clauses(script_text, words, duration, max_sec=max_s, min_sec=min_s)
    total_frames = max(60, int(round(duration * fps)))

    scenes: List[Dict[str, Any]] = []
    shots: List[Dict[str, Any]] = []
    prev_env = None

    for idx, cl in enumerate(clauses):
        s_frame = int(round(cl["start"] * fps))
        e_frame = total_frames if idx == len(clauses) - 1 else max(s_frame + 24, int(round(cl["end"] * fps)))
        if e_frame > total_frames:
            e_frame = total_frames
        if idx > 0 and s_frame < shots[-1]["endFrame"]:
            s_frame = shots[-1]["endFrame"]
        if e_frame <= s_frame:
            continue

        vis = _classify_clause_visual(cl["text"], script_text, idx)
        scene_id = f"sc_{idx + 1}_{vis['env']}"

        # Timing local FX cleanly inside this shot's frame span!
        shot_fx = []
        for fxi in vis.get("fx", []):
            item = dict(fxi)
            item["startFrame"] = s_frame + 2
            item["durationFrames"] = max(18, min(60, e_frame - s_frame - 2))
            shot_fx.append(item)

        # Animate primary actor talk window & motion
        shot_actors = []
        for ai, act in enumerate(vis.get("actors", [])):
            a = dict(act)
            if ai == 0:
                a["talkAt"] = [[s_frame, e_frame]]
            # Subtle living locomotion across the shot!
            p0 = list(a["pos"])
            if a.get("pose") in ("march", "stroll"):
                p1 = [p0[0] + (1.4 if (a.get("facing", 0) > 0) else -1.4), p0[1], p0[2]]
                a["keys"] = [
                    {"f": s_frame, "pos": p0, "facing": a.get("facing", 0), "pose": a["pose"]},
                    {"f": e_frame, "pos": p1, "facing": a.get("facing", 0), "pose": a["pose"]},
                ]
            shot_actors.append(a)

        scenes.append({
            "id": scene_id,
            "env": vis["env"],
            "look": vis["look"],
            "water": bool(vis.get("water", False)),
            "waterY": vis.get("waterY", 0),
            "clouds": vis.get("clouds", True),
            "stars": bool(vis.get("stars", False)),
            "props": vis.get("props", []),
            "actors": shot_actors,
            "fx": shot_fx,
        })

        # Determine hero focal point (actor or primary prop)
        focus_pt = [0.0, 2.0, -1.5]
        if shot_actors:
            ap = shot_actors[0]["pos"]
            focus_pt = [ap[0] * 0.5, 1.85, ap[2] * 0.45]

        cam_keys, drift, p_zoom = _cam_move_for_shot(idx, s_frame, e_frame, focus_pt)
        env_changed = prev_env is not None and prev_env != vis["env"]
        transition = "flash" if (env_changed and idx % 2 == 1) else ("xfade" if env_changed else "cut")
        prev_env = vis["env"]

        shot_obj: Dict[str, Any] = {
            "id": idx + 1,
            "sceneId": scene_id,
            "startFrame": s_frame,
            "endFrame": e_frame,
            "look": vis["look"],
            "transition": transition,
            "xfadeFrames": 9 if transition == "xfade" else 0,
            "camKeys": cam_keys,
            "pushDrift": drift,
            "pushZoom": float(mem.get("preferred_push_zoom", p_zoom)),
            "dof": [6.8, float(mem.get("preferred_dof_coc", 0.17)), 11.0],
            "clause": cl["text"],
        }
        if shot_fx and any(f["kind"] in ("spark", "burst", "splash") for f in shot_fx):
            shot_obj["kickFrame"] = s_frame + 3
            shot_obj["kickAmp"] = 0.32
        shots.append(shot_obj)

    if shots:
        shots[0]["startFrame"] = 0
        shots[-1]["endFrame"] = total_frames

    clean_words = [
        {"word": w["word"], "start": float(w["start"]), "end": float(w["end"])}
        for w in words
    ]

    return {
        "title": title,
        "fps": fps,
        "durationFrames": total_frames,
        "words": clean_words,
        "scenes": scenes,
        "shots": shots,
        "showCaptions": show_captions,
    }


def generate_youtube_metadata(title_hint: str, script_text: str) -> Dict[str, Any]:
    """Generates crisp high-CTR YouTube Shorts title, description, and SEO tags."""
    clean_hint = re.sub(r"[^a-zA-Z0-9\s':,\-!?]", "", (title_hint or "").strip())
    first_line = script_text.strip().split(".")[0].strip()
    if not clean_hint:
        clean_hint = first_line[:62].rstrip(" ,;:")

    # Keep title under 68 chars for full mobile Shorts readability
    yt_title = clean_hint if len(clean_hint) <= 68 else clean_hint[:65].rstrip() + "..."
    if "#shorts" not in yt_title.lower() and len(yt_title) <= 58:
        yt_title = f"{yt_title} #shorts"

    # Extract top topical keywords for tags
    words = [w.lower() for w in re.findall(r"\b[a-zA-Z]{4,}\b", script_text)]
    freq: Dict[str, int] = {}
    stop = {"that", "this", "with", "from", "they", "were", "have", "been", "into", "when", "what", "about", "there", "their", "more", "than", "then", "also", "even", "much", "just", "over"}
    for w in words:
        if w not in stop:
            freq[w] = freq.get(w, 0) + 1
    top_kw = [k for k, _ in sorted(freq.items(), key=lambda kv: -kv[1])[:8]]

    tags = ["history", "historyshorts", "animatedhistory", "shorts", "timeriddles"] + top_kw
    desc = (
        f"{clean_hint}\n\n"
        f"{first_line}.\n\n"
        f"#shorts #history #animation #facts #" + " #".join(top_kw[:4])
    )
    return {
        "youtube_title": yt_title,
        "description": desc,
        "tags": tags[:15],
    }
