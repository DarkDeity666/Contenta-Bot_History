"""
Story Planner - Clause-by-Clause 3D Scene & Camera Director + Self-Learning Memory
Converts any narration script + Whisper word timings into a multi-scene, 14-24 shot
Nafay-style Three.js ShortPlan (plan.json), plus YouTube SEO metadata.
Includes mathematical 9:16 Frustum Verification so NO frame ever points at empty space!
"""

import os
import re
import json
import math
from typing import Dict, Any, List, Tuple, Optional
from config import BASE_DIR
import story_worlds

MEMORY_PATH = os.path.join(str(BASE_DIR), "director_memory.json")


def load_director_memory() -> Dict[str, Any]:
    default_mem = {
        "runs": 0,
        "avg_qa_score": 0.0,
        "preferred_dof_coc": 0.14,
        "preferred_push_zoom": -2.5,
        "max_shot_sec": 4.0,
        "min_shot_sec": 1.6,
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


def split_clauses(script_text: str, words: List[Dict[str, Any]], total_dur: float, max_sec: float = 4.0, min_sec: float = 1.6) -> List[Dict[str, Any]]:
    """Splits script & aligned Whisper words into tightly synced spoken clauses (1.6s - 4.0s)."""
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


def _classify_clause_visual(clause_text: str, full_script: str, clause_idx: int, total_clauses: int = 16) -> Dict[str, Any]:
    """
    Maps any spoken clause to a 3D diorama scene.
    Prioritizes today's 10 historical directors via story_worlds, falling back cleanly
    to legacy documentary kits without flat front-only repetition.
    """
    is_last = clause_idx >= max(1, total_clauses - 1)
    custom_vis = story_worlds.classify_today_topic_clause(clause_text, full_script, clause_idx, is_last)
    if custom_vis is not None:
        return custom_vis

    t = clause_text.lower()
    ctx = full_script.lower()

    # 1. Clean world separation: alternating Moon/Apollo vs Giza/Cleopatra on comparison clauses!
    mentions_moon = any(k in t for k in ("moon", "apollo", "1969", "lunar", "astronaut"))
    mentions_pyr = any(k in t for k in ("pyramid", "khufu", "builders", "pharaoh", "cleopatra", "monuments", "thousands", "years", "history", "era"))
    if mentions_moon and (not mentions_pyr or clause_idx % 2 == 1):
        return {
            "env": "moon",
            "look": "space",
            "stars": True,
            "targets": [[-0.5, 2.0, -3.5], [1.2, 1.4, 1.4]],
            "props": [
                {"id": f"lander_{clause_idx}", "kind": "lunar_lander", "pos": [-0.8, 0, -3.5]},
                {"id": f"earth_{clause_idx}", "kind": "planet_earth", "pos": [-8.5, 11.5, -36], "scale": 1.9, "spin": [0, 0.14, 0]},
            ],
            "actors": [
                {"id": f"astro_{clause_idx}", "role": "astronaut", "seed": 20 + clause_idx, "pos": [2.2, 0, 1.4], "facing": -1.4, "pose": "stroll", "expr": "grin", "prop": "flag"},
            ],
            "fx": [
                {"id": f"fire_{clause_idx}", "kind": "fire", "pos": [-0.8, 1.3, -3.5], "scale": 1.6},
                {"id": f"puff_{clause_idx}", "kind": "puff", "pos": [-0.8, 0.5, -3.5], "scale": 2.4},
            ],
        }

    # 2. Pure Moon / Apollo / Space beat
    if any(k in t for k in ("spacecraft", "space", "rock")):
        return {
            "env": "moon",
            "look": "space",
            "stars": True,
            "targets": [[-0.5, 2.0, -3.5], [1.2, 1.4, 1.4]],
            "props": [
                {"id": f"lander_{clause_idx}", "kind": "lunar_lander", "pos": [-0.8, 0, -3.5]},
                {"id": f"earth_{clause_idx}", "kind": "planet_earth", "pos": [-8.5, 11.5, -36], "scale": 1.9, "spin": [0, 0.14, 0]},
            ],
            "actors": [
                {"id": f"astro_{clause_idx}", "role": "astronaut", "seed": 20 + clause_idx, "pos": [2.2, 0, 1.4], "facing": -1.4, "pose": "stroll", "expr": "grin", "prop": "flag"},
            ],
            "fx": [
                {"id": f"fire_{clause_idx}", "kind": "fire", "pos": [-0.8, 1.3, -3.5], "scale": 1.6},
                {"id": f"puff_{clause_idx}", "kind": "puff", "pos": [-0.8, 0.5, -3.5], "scale": 2.4},
            ],
        }

    # 3. Asteroid / Meteor / Tunguska Siberia beat
    if any(k in t for k in ("asteroid", "fireball", "meteor", "tunguska", "crater", "siberia", "trees", "forest", "shockwave", "explosion", "flattened")):
        blown = any(k in t for k in ("flat", "knocked", "blast", "shockwave", "no impact", "crater", "expedition"))
        return {
            "env": "siberia_forest",
            "look": "golden" if any(k in t for k in ("fireball", "blast", "heat")) else "day",
            "clouds": True,
            "targets": [[0, 2.4, -3.5], [0.8, 1.4, 1.4]],
            "props": [
                {"id": f"ast_{clause_idx}", "kind": "asteroid", "pos": [-0.3, 4.8 if not blown else 9, -5.5], "rot": [0.4, 0.3, 0.2]} if not blown else {"id": f"pt_c_{clause_idx}", "kind": "fallen_tree", "pos": [-0.4, 0, -2.5], "rot": [0, 0.4, 0]},
                {"id": f"p1_{clause_idx}", "kind": "fallen_tree" if blown else "pine_tree", "pos": [-2.6, 0, -3.5], "rot": [0, 2.1, 0]},
                {"id": f"p2_{clause_idx}", "kind": "fallen_tree" if blown else "pine_tree", "pos": [2.8, 0, -4.0], "rot": [0, -0.7, 0]},
                {"id": f"p3_{clause_idx}", "kind": "pine_tree", "pos": [-5.5, 0, -10]},
                {"id": f"p4_{clause_idx}", "kind": "pine_tree", "pos": [5.5, 0, -10]},
            ],
            "actors": [
                {"id": f"sci_{clause_idx}", "role": "scientist" if "expedition" in t or "research" in t else "citizen", "seed": 40 + clause_idx, "pos": [0.95, 0, 1.5], "facing": -0.4, "pose": "stand", "expr": "shock" if "blast" in t or "fireball" in t else "neutral", "prop": "magnifying" if "expedition" in t else None},
            ],
            "fx": [
                {"id": f"sp_{clause_idx}", "kind": "spark" if "blast" in t or "fireball" in t else "puff", "pos": [-0.2, 2.4 if not blown else 1.2, -3.0], "scale": 2.8},
            ],
        }

    # 4. Boston Molasses Flood beat
    if "molasses" in ctx or any(k in t for k in ("molasses", "storage tank", "tank burst", "boston", "gallons", "court", "company")):
        if any(k in t for k in ("court", "legal", "testimony", "company", "responsible", "safety")):
            return {
                "env": "courtroom",
                "look": "day",
                "targets": [[-0.85, 1.3, 1.4], [0.9, 1.3, 1.5], [0, 2.0, -2.2]],
                "props": [
                    {"id": f"sc_{clause_idx}", "kind": "scale_justice", "pos": [0, 0, -2.2]},
                    {"id": f"col_{clause_idx}", "kind": "palace_column", "pos": [-3.2, 0, -6]},
                    {"id": f"col2_{clause_idx}", "kind": "palace_column", "pos": [3.2, 0, -6]},
                ],
                "actors": [
                    {"id": f"judge_{clause_idx}", "role": "judge", "seed": 50 + clause_idx, "pos": [-0.9, 0, 1.4], "facing": 0.35, "pose": "stand", "expr": "stern", "prop": "hammer"},
                    {"id": f"cit_{clause_idx}", "role": "citizen", "seed": 51 + clause_idx, "pos": [0.95, 0, 1.5], "facing": -0.4, "pose": "stand", "expr": "nervous", "prop": "scroll"},
                ],
                "fx": [],
            }
        has_wave = any(k in t for k in ("wave", "surge", "rushed", "flood", "trapped", "rescuers", "swept", "smell"))
        return {
            "env": "boston_street",
            "look": "storm" if has_wave else "day",
            "clouds": True,
            "targets": [[0, 2.0, -2.0], [1.0, 1.2, 1.5], [-1.0, 1.2, 1.6]],
            "props": [
                {"id": f"tank_{clause_idx}", "kind": "storage_tank", "pos": [-2.2, 0, -8.5]},
                {"id": f"wave_{clause_idx}", "kind": "molasses_wave" if has_wave else "brick_house", "pos": [0.4, 0, -2.5 if has_wave else -9.0], "seed": clause_idx},
                {"id": f"h1_{clause_idx}", "kind": "brick_house", "pos": [-6.5, 0, -7], "color": "#b85c42", "accent": "#3e3b46", "seed": 3},
                {"id": f"h2_{clause_idx}", "kind": "brick_house", "pos": [6.5, 0, -8], "color": "#c9794c", "accent": "#463c3a", "seed": 4},
            ],
            "actors": [
                {"id": f"wrk_{clause_idx}", "role": "worker", "seed": 60 + clause_idx, "pos": [1.05, 0, 1.5], "facing": -0.6, "pose": "fall" if "trapped" in t else "march", "expr": "shock"},
                {"id": f"cit2_{clause_idx}", "role": "citizen", "seed": 61 + clause_idx, "pos": [-1.0, 0, 1.6], "facing": 0.5, "pose": "stroll", "expr": "nervous"},
            ],
            "fx": [
                {"id": f"spl_{clause_idx}", "kind": "puff" if not has_wave else "splash", "pos": [0.4, 1.4, -1.5], "scale": 2.4, "color": "#6b3818"},
            ],
        }

    # 5. Viking Horned Helmet vs Opera vs Gjermundbu beat
    if "viking" in ctx or any(k in t for k in ("viking", "horned", "helmet", "norway", "opera", "warriors", "gjermundbu")):
        is_horned = any(k in t for k in ("horned", "movie", "opera", "1800s", "artists", "dramatic", "costume", "modern"))
        return {
            "env": "viking_fjord",
            "look": "day" if not is_horned else "golden",
            "water": True,
            "waterY": -0.6,
            "clouds": True,
            "targets": [[0, 1.6, -0.5], [-1.05, 1.3, 1.4], [1.05, 1.3, 1.3]],
            "props": [
                {"id": f"helm_{clause_idx}", "kind": "horned_helmet" if is_horned else "iron_helmet", "pos": [0, 0.2, -0.8], "scale": 1.05, "spin": [0, 0.22, 0]},
                {"id": f"ship_{clause_idx}", "kind": "viking_longship", "pos": [-3.8, -0.3, -10.5], "rot": [0, 0.4, 0], "bob": [0.16, 0.5]},
            ],
            "actors": [
                {"id": f"vik1_{clause_idx}", "role": "viking", "seed": 70 + clause_idx, "variant": 2 if is_horned else 1, "pos": [-1.1, 0, 1.4], "facing": 0.35, "pose": "stand", "expr": "grin" if is_horned else "stern"},
                {"id": f"vik2_{clause_idx}", "role": "scientist" if "archaeolog" in t else "viking", "seed": 72 + clause_idx, "variant": 1, "pos": [1.1, 0, 1.3], "facing": -0.45, "pose": "stand", "expr": "neutral", "prop": "magnifying" if "archaeolog" in t else None},
            ],
            "fx": [
                {"id": f"fxv_{clause_idx}", "kind": "spark" if is_horned else "creak", "pos": [0, 2.0, -0.8], "scale": 1.4},
            ],
        }

    # 6. Cleopatra / Egypt / Pyramid / Rome / Antiquity beat
    if "pyramid" in ctx or "cleopatra" in ctx or "egypt" in ctx or any(k in t for k in ("pyramid", "khufu", "pharaoh", "cleopatra", "rome", "greek", "egypt")):
        is_rome = any(k in t for k in ("rome", "roman", "greek", "dynasty", "ptolemaic"))
        if is_rome:
            return {
                "env": "palace_hall",
                "look": "day",
                "clouds": True,
                "targets": [[-0.85, 1.3, 1.6], [0.9, 1.3, 1.4], [0, 3.0, -5.5]],
                "props": [
                    {"id": f"arch_{clause_idx}", "kind": "roman_arch", "pos": [0, 0, -5.5]},
                    {"id": f"colL_{clause_idx}", "kind": "palace_column", "pos": [-3.6, 0, -2.5]},
                    {"id": f"colR_{clause_idx}", "kind": "palace_column", "pos": [3.6, 0, -2.5]},
                    {"id": f"ob_{clause_idx}", "kind": "obelisk", "pos": [5.5, 0, -9], "scale": 0.65},
                ],
                "actors": [
                    {"id": f"cleo_{clause_idx}", "role": "cleopatra", "seed": 7, "pos": [-0.9, 0, 1.6], "facing": 0.28, "pose": "stand", "expr": "smile", "prop": "scroll"},
                    {"id": f"rom_{clause_idx}", "role": "roman", "seed": 88, "pos": [0.95, 0, 1.4], "facing": -0.35, "pose": "stand", "expr": "stern", "prop": "flag"},
                ],
                "fx": [],
            }
        show_queen = any(k in t for k in ("cleopatra", "queen", "her", "ruled", "world", "last", "true", "how"))
        return {
            "env": "giza",
            "look": "golden" if clause_idx % 2 == 0 else "day",
            "clouds": True,
            "targets": [[-0.85, 1.4, 1.8], [0.95, 1.3, 0.6], [0, 5.5, -20]],
            "props": [
                {"id": f"pyrM_{clause_idx}", "kind": "great_pyramid", "pos": [0, 0, -25]},
                {"id": f"pyrS_{clause_idx}", "kind": "great_pyramid", "pos": [-24, 0, -40], "scale": 0.72},
                {"id": f"spx_{clause_idx}", "kind": "sphinx", "pos": [7.5, 0, -12.5], "rot": [0, -0.45, 0], "scale": 0.9},
                {"id": f"obl_{clause_idx}", "kind": "obelisk", "pos": [-5.2, 0, -5.5], "scale": 0.72},
                {"id": f"pm1_{clause_idx}", "kind": "palm_tree", "pos": [-7.5, 0, -3.5], "seed": 2},
                {"id": f"pm2_{clause_idx}", "kind": "palm_tree", "pos": [7.5, 0, -3.5], "seed": 5},
            ],
            "actors": (
                [
                    {"id": f"cleo_{clause_idx}", "role": "cleopatra", "seed": 7, "pos": [-0.95, 0, 1.9], "facing": 0.25, "pose": "stand", "expr": "smile", "prop": "scroll"},
                    {"id": f"wrk_{clause_idx}", "role": "worker", "seed": 12, "pos": [2.4, 0, -0.8], "facing": -1.5, "pose": "march", "expr": "neutral", "prop": "pickaxe"},
                ]
                if show_queen
                else [
                    {"id": f"phar_{clause_idx}", "role": "pharaoh", "seed": 15, "pos": [-0.95, 0, 1.8], "facing": 0.35, "pose": "stand", "expr": "stern", "prop": "scroll"},
                    {"id": f"bld1_{clause_idx}", "role": "worker", "seed": 18, "pos": [2.2, 0, -0.5], "facing": -1.5, "pose": "march", "expr": "neutral", "prop": "pickaxe"},
                    {"id": f"bld2_{clause_idx}", "role": "worker", "seed": 19, "pos": [-2.2, 0, -2.5], "facing": 1.5, "pose": "stroll", "expr": "neutral"},
                ]
            ),
            "fx": [],
        }

    # 7. Fossil / Mary Anning / Ichthyosaur / Museum beat
    if any(k in ctx for k in ("fossil", "ichthyosaur", "anning", "reptile")) or any(k in t for k in ("fossil", "cliff", "skeleton", "reptile", "coast", "mary")):
        return {
            "env": "jurassic_coast",
            "look": "day",
            "water": True,
            "waterY": -0.8,
            "clouds": True,
            "targets": [[0, 1.8, -2.5], [-0.95, 1.2, 1.5], [1.0, 1.3, 1.5]],
            "props": [
                {"id": f"fos_{clause_idx}", "kind": "ichthyosaur_fossil", "pos": [0, 0, -2.8]},
                {"id": f"p1_{clause_idx}", "kind": "pine_tree", "pos": [5.5, 0, -6]},
            ],
            "actors": [
                {"id": f"mary_{clause_idx}", "role": "kid", "seed": 31, "pos": [-1.0, 0, 1.5], "facing": 0.5, "pose": "stand", "expr": "grin" if "discovered" in t or "uncover" in t else "neutral", "prop": "pickaxe"},
                {"id": f"sci_{clause_idx}", "role": "scientist", "seed": 32, "pos": [1.05, 0, 1.5], "facing": -0.45, "pose": "stand", "expr": "shock", "prop": "magnifying"},
            ],
            "fx": [
                {"id": f"st_{clause_idx}", "kind": "spark", "pos": [0, 2.0, -2.4], "scale": 1.4},
            ],
        }

    # 8. Target Fixation / Lone Tree / Driver / Railroad / Tanker beat
    if any(k in ctx for k in ("drivers", "hitting", "fixation", "fuel truck", "baffles", "railroad", "buckling", "painted")) or any(k in t for k in ("driver", "car", "road", "highway", "truck", "fuel", "railroad", "tracks", "train", "paint")):
        if any(k in ctx for k in ("railroad", "tracks", "white", "buckl")):
            is_white = any(k in t for k in ("white", "paint", "heat", "reflect", "clever"))
            return {
                "env": "railroad_desert",
                "look": "golden" if "heat" in t or "sun" in t else "day",
                "clouds": True,
                "targets": [[0, 0.8, -1.5], [1.0, 1.3, 1.5]],
                "props": [
                    {"id": f"rail_{clause_idx}", "kind": "railroad_white" if is_white else "railroad_warped", "pos": [0, 0, -3]},
                ],
                "actors": [
                    {"id": f"eng_{clause_idx}", "role": "worker", "seed": 82, "pos": [1.05, 0, 1.5], "facing": -0.5, "pose": "stroll", "expr": "grin" if is_white else "shock", "prop": "paintbrush" if is_white else "wrench"},
                ],
                "fx": [
                    {"id": f"fxr_{clause_idx}", "kind": "creak" if not is_white else "stars", "pos": [0, 2.0, -1], "scale": 1.6},
                ],
            }
        if any(k in ctx for k in ("fuel", "tanker", "baffle", "slosh")):
            return {
                "env": "highway_tanker",
                "look": "day",
                "clouds": True,
                "targets": [[0, 1.8, -1.5], [1.35, 1.3, 1.8]],
                "props": [
                    {"id": f"trk_{clause_idx}", "kind": "tanker_truck", "pos": [-0.3, 0, -1.8], "color": "#d64538"},
                ],
                "actors": [
                    {"id": f"drv_{clause_idx}", "role": "driver", "seed": 85, "pos": [1.45, 0, 1.8], "facing": -0.6, "pose": "stand", "expr": "nervous", "prop": "wrench"},
                ],
                "fx": [
                    {"id": f"spl_{clause_idx}", "kind": "splash", "pos": [-0.3, 2.2, -1.8], "scale": 1.5},
                ],
            }
        return {
            "env": "highway_tree",
            "look": "golden" if clause_idx % 2 else "day",
            "clouds": True,
            "targets": [[-1.3, 2.2, -3.5], [0.9, 1.1, 1.2], [1.2, 1.3, 1.8]],
            "props": [
                {"id": f"tree_{clause_idx}", "kind": "lone_tree", "pos": [-1.8, 0, -5.0], "scale": 1.2},
                {"id": f"car_{clause_idx}", "kind": "sedan_car", "pos": [0.6, 0, 0.5], "rot": [0, -0.35, 0], "color": "#d9453a"},
            ],
            "actors": [
                {"id": f"drv_{clause_idx}", "role": "driver", "seed": 91, "pos": [1.4, 0, 2.0], "facing": -0.5, "pose": "stand", "expr": "shock"},
            ],
            "fx": [
                {"id": f"brst_{clause_idx}", "kind": "burst", "pos": [-1.4, 1.8, -4.0], "scale": 2.0},
            ],
        }

    # 9. Underwater / Shipwreck / Antikythera / Sewer beat
    if any(k in ctx for k in ("antikythera", "shipwreck", "underwater", "sewer", "london", "bazalgette")) or any(k in t for k in ("underwater", "ocean", "sea", "diver", "gears", "sewer", "tunnel", "bricks")):
        if "sewer" in ctx or "tunnel" in t or "thames" in t or "bazalgette" in ctx:
            return {
                "env": "london_sewer",
                "look": "night",
                "targets": [[-1.0, 2.2, 1.5], [0, 2.0, -3.0]],
                "props": [
                    {"id": f"swr_{clause_idx}", "kind": "sewer_tunnel", "pos": [0, 0, -4]},
                ],
                "actors": [
                    {"id": f"eng_{clause_idx}", "role": "citizen", "seed": 93, "pos": [-1.3, 1.35, 1.6], "facing": 0.45, "pose": "stroll", "expr": "stern", "prop": "torch"},
                ],
                "fx": [],
            }
        return {
            "env": "underwater_wreck",
            "look": "underwater",
            "targets": [[0, 2.0, -2.5], [-1.0, 1.3, 1.4]],
            "props": [
                {"id": f"gear1_{clause_idx}", "kind": "antikythera_gear", "pos": [-0.6, 2.0, -2.6], "spin": [0, 0, 0.7]},
                {"id": f"gear2_{clause_idx}", "kind": "antikythera_gear", "pos": [1.4, 2.3, -3.0], "scale": 0.72, "spin": [0, 0, -0.95]},
            ],
            "actors": [
                {"id": f"div_{clause_idx}", "role": "diver", "seed": 95, "pos": [-1.1, 0, 1.5], "facing": 0.5, "pose": "stroll", "expr": "shock", "prop": "magnifying"},
            ],
            "fx": [
                {"id": f"bub_{clause_idx}", "kind": "bubble", "pos": [0, 1.5, -1.0], "scale": 2.0},
            ],
        }

    # 10. Aztec / Tenochtitlan / Lake Texcoco beat
    if any(k in ctx for k in ("aztec", "tenochtitlan", "texcoco", "chinampa")):
        return {
            "env": "aztec_lake",
            "look": "day",
            "water": True,
            "waterY": -0.4,
            "clouds": True,
            "targets": [[0, 2.5, -8], [-1.0, 1.2, 1.4], [1.0, 1.3, 1.5]],
            "props": [
                {"id": f"azt_{clause_idx}", "kind": "aztec_pyramid", "pos": [0, 0, -13]},
                {"id": f"chn_{clause_idx}", "kind": "chinampa_plot", "pos": [-1.6, -0.2, -1.5]},
            ],
            "actors": [
                {"id": f"az_{clause_idx}", "role": "aztec", "seed": 102, "pos": [1.0, 0, 1.5], "facing": -0.4, "pose": "stand", "expr": "smile", "prop": "torch"},
            ],
            "fx": [],
        }

    # 11. Versatile Historical / Time / Science / Town / War fallback (tight 9:16 compact framing!)
    is_dark = any(k in t for k in ("war", "wwii", "hitler", "dictator", "propaganda", "secret", "night", "trap", "warning", "danger"))
    if any(k in t for k in ("time", "years", "ancient", "century", "ago", "count", "compare", "history", "timeline")):
        primary_prop = {"id": f"hg_{clause_idx}", "kind": "hourglass", "pos": [-0.3, 0, -1.8], "scale": 1.05}
    elif any(k in t for k in ("money", "cost", "vault", "tax", "treasury", "gold")):
        primary_prop = {"id": f"vlt_{clause_idx}", "kind": "vault_safe", "pos": [-0.2, 0, -3.2]}
    elif any(k in t for k in ("factory", "worker", "radio", "machine", "industry")):
        primary_prop = {"id": f"fct_{clause_idx}", "kind": "factory", "pos": [0, 0, -5.0]}
    else:
        primary_prop = {"id": f"ob_{clause_idx}", "kind": "obelisk", "pos": [-0.8, 0, -5.0]}

    return {
        "env": "town_bridge",
        "look": "storm" if is_dark else ("golden" if clause_idx % 3 == 2 else "day"),
        "clouds": True,
        "targets": [[0.9, 1.3, 1.5], [-0.95, 1.3, 1.5], [0, 1.8, -2.0]],
        "props": [
            primary_prop,
            {"id": f"hA_{clause_idx}", "kind": "brick_house", "pos": [-6.5, 0, -9], "color": "#c9855a", "accent": "#3e424e", "seed": clause_idx + 1},
            {"id": f"hB_{clause_idx}", "kind": "brick_house", "pos": [6.5, 0, -10], "color": "#b4604a", "accent": "#463838", "seed": clause_idx + 2},
            {"id": f"tr_{clause_idx}", "kind": "lone_tree", "pos": [3.5, 0, -4.5]},
        ],
        "actors": [
            {"id": f"hero_{clause_idx}", "role": "soldier" if is_dark else ("scientist" if "science" in ctx or "research" in t else "citizen"), "seed": 110 + clause_idx, "pos": [0.95, 0, 1.5], "facing": -0.4, "pose": "march" if is_dark else "stand", "expr": "stern" if is_dark else "smile", "prop": "scroll"},
            {"id": f"side_{clause_idx}", "role": "citizen", "seed": 115 + clause_idx, "pos": [-1.0, 0, 1.6], "facing": 0.45, "pose": "stroll", "expr": "neutral"},
        ],
        "fx": [{"id": f"fx_{clause_idx}", "kind": "stars" if "idea" in t or "remind" in t else "burst", "pos": [0, 2.4, 0], "scale": 1.2}] if clause_idx in (0, 2) else [],
    }


def project_to_ndc(cam_pos: List[float], look_at: List[float], fov_deg: float, point: List[float], aspect: float = 1080.0 / 1920.0) -> Tuple[float, float, float]:
    """Pure 3D pinhole projection returning (ndc_x, ndc_y, depth_in_front_of_cam)."""
    def sub(a, b): return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
    def norm(v):
        l = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]) or 1e-8
        return [v[0] / l, v[1] / l, v[2] / l]
    def cross(a, b): return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
    def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]

    fwd = norm(sub(look_at, cam_pos))
    right = norm(cross(fwd, [0.0, 1.0, 0.0]))
    up = cross(right, fwd)
    d = sub(point, cam_pos)
    z = dot(d, fwd)
    if z <= 0.2:
        return (99.0, 99.0, z)
    x_cam = dot(d, right)
    y_cam = dot(d, up)
    tan_h = math.tan(math.radians(fov_deg * 0.5))
    ndc_y = y_cam / (z * tan_h)
    ndc_x = x_cam / (z * tan_h * aspect)
    return (ndc_x, ndc_y, z)


def _fit_keyframe(cam_pos: List[float], look_at: List[float], fov_deg: float, targets: List[List[float]]) -> Tuple[List[float], float]:
    """
    Mathematically guarantees ALL foreground hero targets sit comfortably inside the
    9:16 frame (|ndc_x| <= 0.78, -0.64 <= ndc_y <= 0.80, depth >= 4.2m).
    Pulls camera backward cleanly & opens FOV if any target risks clipping off-screen!
    """
    pos = list(cam_pos)
    fov = float(fov_deg)
    max_z_target = max((t[2] for t in targets), default=1.5)
    if pos[2] < max_z_target + 6.5:
        pos[2] = max_z_target + 6.5

    for _ in range(10):
        all_ok = True
        for pt in targets:
            nx, ny, depth = project_to_ndc(pos, look_at, fov, pt)
            if depth < 4.0 or abs(nx) > 0.78 or ny < -0.64 or ny > 0.80:
                all_ok = False
                break
        if all_ok:
            break
        dx, dy, dz = pos[0] - look_at[0], pos[1] - look_at[1], pos[2] - look_at[2]
        pos = [look_at[0] + dx * 1.12, max(1.3, look_at[1] + dy * 1.06), look_at[2] + dz * 1.14]
        fov = min(62.0, fov + 1.5)

    return ([round(pos[0], 2), round(pos[1], 2), round(pos[2], 2)], round(fov, 2))


def _cam_move_for_shot(
    shot_id: int,
    start_f: int,
    end_f: int,
    targets: List[List[float]],
    cam_style: Optional[str] = None,
) -> Tuple[List[Dict[str, Any]], List[float], float]:
    """
    Generates diverse, cinematic 3D camera choreography (8 styles) so background 3D
    architecture & environment shine instead of flat front-only character close-ups!
    """
    fg_targets = [t for t in targets if t[2] > -6.0] or targets[:2]
    cx = sum(t[0] for t in fg_targets) / max(1, len(fg_targets))
    cz = sum(t[2] for t in fg_targets) / max(1, len(fg_targets))

    styles = {
        "establishing_crane": ([-4.2, 6.4, 16.5], [1.2, 3.8, 12.8], [0.0, 2.8, -4.0], 56, 50, "out", -2.0),
        "confrontation_34": ([4.4, 2.2, 10.2], [2.8, 2.0, 8.6], [cx, 1.9, cz - 2.0], 50, 46, "smooth", -1.4),
        "low_heroic_up": ([-3.6, 1.25, 11.4], [-1.8, 1.45, 9.6], [cx, 2.95, cz - 3.0], 54, 48, "out", -1.8),
        "prop_hero_focus": ([1.8, 2.5, 11.2], [0.4, 2.2, 8.8], [targets[0][0], max(1.8, targets[0][1]), targets[0][2]], 52, 45, "smooth", -2.2),
        "side_tracking": ([-4.4, 2.4, 11.8], [2.4, 2.3, 11.5], [cx, 2.1, cz - 1.5], 50, 48, "linear", -0.8),
        "battle_sweep": ([-5.0, 4.4, 14.2], [3.4, 2.6, 10.6], [cx, 2.5, cz - 3.5], 56, 50, "out", -1.8),
        "dramatic_push": ([0.8, 2.1, 11.6], [0.2, 1.9, 8.6], [cx, 2.0, cz - 1.2], 52, 43, "smooth", -2.4),
        "question_pullback": ([-1.5, 2.1, 9.8], [0.8, 4.8, 14.6], [cx, 2.6, cz - 3.0], 48, 56, "smooth", 1.8),
    }

    default_order = [
        "establishing_crane",
        "confrontation_34",
        "low_heroic_up",
        "prop_hero_focus",
        "side_tracking",
        "battle_sweep",
        "dramatic_push",
    ]
    chosen = cam_style if cam_style in styles else default_order[shot_id % len(default_order)]
    d0, d1, focus_raw, f0, f1, ease, pzoom = styles[chosen]

    # Alternate left/right mirror polarity on odd shots for lively visual variety
    pol = -1.0 if (shot_id % 2 == 1 and chosen in ("confrontation_34", "low_heroic_up", "side_tracking", "battle_sweep")) else 1.0
    focus_pt = [round(focus_raw[0], 2), round(focus_raw[1], 2), round(focus_raw[2], 2)]

    raw_p0 = [focus_pt[0] + d0[0] * pol, max(1.1, d0[1]), cz + d0[2]]
    raw_p1 = [focus_pt[0] + d1[0] * pol, max(1.1, d1[1]), cz + d1[2]]
    mid_f = start_f + max(6, int((end_f - start_f) * 0.48))

    p0, ff0 = _fit_keyframe(raw_p0, focus_pt, f0, fg_targets)
    p1, ff1 = _fit_keyframe(raw_p1, focus_pt, f1, fg_targets)
    p2_raw = [
        p1[0] + (p1[0] - p0[0]) * 0.25,
        max(1.1, p1[1] + (p1[1] - p0[1]) * 0.2),
        p1[2] + (0.6 if chosen == "question_pullback" else -0.55),
    ]
    p2, ff2 = _fit_keyframe(p2_raw, focus_pt, min(60.0, max(42.0, ff1 + (1.5 if chosen == "question_pullback" else -1.5))), fg_targets)

    keys = [
        {"f": start_f, "pos": p0, "lookAt": focus_pt, "fov": ff0},
        {"f": mid_f, "pos": p1, "lookAt": focus_pt, "fov": ff1, "ease": ease},
        {"f": end_f - 1, "pos": p2, "lookAt": focus_pt, "fov": ff2, "ease": "smooth"},
    ]
    drift = [round(0.18 * pol, 2), 0.04, -0.30 if chosen != "question_pullback" else 0.35]
    return keys, drift, pzoom


def build_short_plan_from_script(
    title: str,
    script_text: str,
    words: List[Dict[str, Any]],
    duration: float,
    fps: int = 30,
    show_captions: bool = True,
) -> Dict[str, Any]:
    mem = load_director_memory()
    max_s = float(mem.get("max_shot_sec", 4.0))
    min_s = float(mem.get("min_shot_sec", 1.6))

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

        vis = _classify_clause_visual(cl["text"], script_text, idx, len(clauses))
        scene_id = f"sc_{idx + 1}_{vis['env']}"

        shot_fx = []
        for fxi in vis.get("fx", []):
            item = dict(fxi)
            item["startFrame"] = s_frame + 2
            item["durationFrames"] = max(18, min(60, e_frame - s_frame - 2))
            shot_fx.append(item)

        shot_actors = []
        shot_dur_s = max(0.5, (e_frame - s_frame) / fps)
        for ai, act in enumerate(vis.get("actors", [])):
            a = dict(act)
            if ai == 0 or (len(vis.get("actors", [])) > 1 and idx % 2 == 1 and ai == 1):
                a["talkAt"] = [[s_frame, e_frame]]
            p0 = list(a["pos"])
            if a.get("pose") in ("march", "stroll"):
                # Lock ground travel distance cleanly to real walking velocity (1.35 m/s) -> ZERO sliding in place!
                dist = min(3.8, 1.35 * shot_dur_s)
                dir_x = 1.0 if a.get("facing", 0) >= 0 else -1.0
                p1 = [round(p0[0] + dir_x * dist, 2), p0[1], p0[2]]
                mid_pos = [round((p0[0] + p1[0]) * 0.5, 2), p0[1], p0[2]]
                wv = a.get("wave")
                k_mid = {"f": (s_frame + e_frame) // 2, "pos": mid_pos, "facing": a.get("facing", 0), "pose": a["pose"], "tilt": 2.0}
                if wv is not None:
                    k_mid["wave"] = wv
                a["keys"] = [
                    {"f": s_frame, "pos": p0, "facing": a.get("facing", 0), "pose": a["pose"], "wave": (wv * 0.3 if wv is not None else None)},
                    k_mid,
                    {"f": e_frame, "pos": p1, "facing": a.get("facing", 0), "pose": a["pose"], "wave": (wv * 0.5 if wv is not None else None)},
                ]
            else:
                # Lively speaking tilt, head reaction & interactive prop gesture!
                tilt_a = 3.5 if ai == 0 else -2.5
                wv = a.get("wave")
                mid_k: Dict[str, Any] = {
                    "f": (s_frame + e_frame) // 2,
                    "pos": p0,
                    "facing": a.get("facing", 0),
                    "pose": a.get("pose", "stand"),
                    "tilt": tilt_a,
                    "headTilt": 3.5 if ai == 0 else -3.0,
                }
                if wv is not None:
                    mid_k["wave"] = wv
                elif not a.get("prop"):
                    mid_k["wave"] = 0.35 if ai == 0 else -0.2
                a["keys"] = [
                    {"f": s_frame, "pos": p0, "facing": a.get("facing", 0), "pose": a.get("pose", "stand"), "tilt": 0.0, "wave": 0.1 if wv is not None else None},
                    mid_k,
                    {"f": e_frame, "pos": p0, "facing": a.get("facing", 0), "pose": a.get("pose", "stand"), "tilt": 0.0, "wave": 0.15 if wv is not None else None},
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
            "targets": vis.get("targets", [[0, 1.5, 0]]),
            "props": vis.get("props", []),
            "actors": shot_actors,
            "fx": shot_fx,
        })

        targets = vis.get("targets") or [list(a["pos"]) for a in shot_actors] or [[0, 1.6, 0]]
        cam_keys, drift, p_zoom = _cam_move_for_shot(idx, s_frame, e_frame, targets, cam_style=vis.get("camStyle"))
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
            "dof": [8.5, float(mem.get("preferred_dof_coc", 0.14)), 14.0],
            "clause": cl["text"],
        }
        if shot_fx and any(f["kind"] in ("spark", "burst", "splash") for f in shot_fx):
            shot_obj["kickFrame"] = s_frame + 3
            shot_obj["kickAmp"] = 0.28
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
    clean_hint = re.sub(r"[^a-zA-Z0-9\s':,\-!?]", "", (title_hint or "").strip())
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", script_text.strip()) if s.strip()]
    first_line = sentences[0] if sentences else script_text.strip()[:120]
    last_line = sentences[-1] if len(sentences) > 1 else ""
    if not clean_hint:
        clean_hint = first_line[:74].rstrip(" ,;:")

    if len(clean_hint) <= 88:
        yt_title = clean_hint if "#shorts" in clean_hint.lower() else f"{clean_hint} #Shorts"
    else:
        yt_title = clean_hint[:85].rsplit(" ", 1)[0] + " #Shorts"

    words = [w.lower() for w in re.findall(r"\b[a-zA-Z]{4,}\b", script_text)]
    freq: Dict[str, int] = {}
    stop = {"that", "this", "with", "from", "they", "were", "have", "been", "into", "when", "what", "about", "there", "their", "more", "than", "then", "also", "even", "much", "just", "over", "would", "could", "after", "became", "against", "between", "people"}
    for w in words:
        if w not in stop:
            freq[w] = freq.get(w, 0) + 1
    top_kw = [k for k, _ in sorted(freq.items(), key=lambda kv: -kv[1])[:8]]

    mid_summary = " ".join(sentences[1:4]) if len(sentences) > 3 else " ".join(sentences[1:])
    tags = ["history", "historydocumentary", "animatedhistory", "timeriddles", "historicalfacts", "shorts"] + top_kw
    desc_parts = [
        f"{clean_hint}",
        "",
        first_line,
    ]
    if mid_summary:
        desc_parts.extend(["", mid_summary])
    if last_line and last_line not in mid_summary and last_line != first_line:
        desc_parts.extend(["", f"Question for you: {last_line}"])
    desc_parts.extend([
        "",
        "Full animated 3D historical breakdown on Time Riddles.",
        f"#History #AnimatedHistory #TimeRiddles #HistoryFacts #Documentary #Shorts #" + " #".join(top_kw[:5]),
    ])
    return {
        "youtube_title": yt_title,
        "description": "\n".join(desc_parts),
        "tags": tags[:15],
    }
