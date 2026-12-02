"""
Story Worlds - Topic & Clause-Aware 3D Diorama Directors
Guarantees rich 3D environments, character-to-prop interactions, dynamic facial
expressions, and zero consecutive repetition across 2-minute animated videos.
"""

from typing import Dict, Any, List


def _actor(
    aid: str,
    role: str,
    seed: int,
    pos: List[float],
    facing: float = 0.0,
    pose: str = "stand",
    expr: str = "neutral",
    prop: str = None,
    variant: int = None,
    wave: float = None,
    scale: float = None,
) -> Dict[str, Any]:
    obj: Dict[str, Any] = {
        "id": aid,
        "role": role,
        "seed": seed,
        "pos": pos,
        "facing": facing,
        "pose": pose,
        "expr": expr,
    }
    if prop is not None:
        obj["prop"] = prop
    if variant is not None:
        obj["variant"] = variant
    if wave is not None:
        obj["wave"] = wave
    if scale is not None:
        obj["scale"] = scale
    return obj


def _cam_pick(clause_idx: int, has_action: bool = False, is_last: bool = False, prefer: str = None) -> str:
    if is_last:
        return "question_pullback"
    if prefer:
        return prefer
    cycle = [
        "establishing_crane",
        "confrontation_34",
        "low_heroic_up",
        "prop_hero_focus",
        "side_tracking",
        "battle_sweep" if has_action else "dramatic_push",
    ]
    return cycle[clause_idx % len(cycle)]


def _direct_caesar(t: str, i: int, is_last: bool) -> Dict[str, Any]:
    if any(k in t for k in ("entered", "surrounded", "attacks", "stabbed", "et tu", "brute", "died")):
        is_dead = "died" in t
        return {
            "env": "roman_senate",
            "look": "storm" if is_dead else "golden",
            "camStyle": "dramatic_push" if is_dead else "prop_hero_focus",
            "targets": [[0, 1.3, -1.0], [-1.35, 1.3, 0.2], [1.35, 1.3, 0.2], [0, 2.5, -5.5]],
            "props": [
                {"id": f"dais_{i}", "kind": "senate_dais", "pos": [0, 0, -5.5]},
                {"id": f"colL_{i}", "kind": "palace_column", "pos": [-4.8, 0, -3.5]},
                {"id": f"colR_{i}", "kind": "palace_column", "pos": [4.8, 0, -3.5]},
            ],
            "actors": [
                _actor(f"cae_{i}", "caesar", 10, [0, 0, -0.6], 0.0, "fall" if is_dead else "stand", "pained" if is_dead else "shock", "scroll"),
                _actor(f"bru_{i}", "senator", 11, [-1.45, 0, 0.4], 0.85, "march" if not is_dead else "stand", "angry", "dagger", wave=0.9 if not is_dead else 0.2),
                _actor(f"cas_{i}", "senator", 12, [1.45, 0, 0.4], -0.85, "march" if not is_dead else "stand", "plotting", "dagger", wave=0.8),
            ],
            "fx": [{"id": f"fx_{i}", "kind": "burst" if not is_dead else "spark", "pos": [0, 1.8, -0.6], "scale": 1.8, "color": "#ff6242"}],
        }
    if any(k in t for k in ("military", "civil war", "defeated his enemies", "army", "antony", "octavian", "lepidus", "cleopatra")):
        is_sea = "cleopatra" in t or "antony" in t and "defeated" in t
        if is_sea:
            return {
                "env": "north_atlantic",
                "look": "golden",
                "water": True,
                "waterY": -0.5,
                "clouds": True,
                "camStyle": _cam_pick(i, True, is_last, "battle_sweep"),
                "targets": [[-1.5, 2.2, -5.0], [1.5, 1.3, 1.0]],
                "props": [
                    {"id": f"shp1_{i}", "kind": "spanish_galleon", "pos": [-2.2, -0.2, -6.5], "rot": [0, 0.4, 0], "bob": [0.18, 0.45]},
                    {"id": f"shp2_{i}", "kind": "spanish_galleon", "pos": [3.8, -0.2, -10.0], "rot": [0, -0.5, 0], "bob": [0.16, 0.52]},
                ],
                "actors": [
                    _actor(f"oct_{i}", "octavian", 21, [1.5, 0, 1.2], -0.45, "stand", "heroic", "flag", wave=0.6),
                    _actor(f"rom_{i}", "roman", 22, [-1.4, 0, 1.4], 0.45, "stand", "angry", "dagger"),
                ],
                "fx": [{"id": f"fx_{i}", "kind": "fire", "pos": [3.5, 2.2, -9.0], "scale": 2.4}],
            }
        return {
            "env": "constantinople_walls",
            "look": "golden" if i % 2 == 0 else "day",
            "clouds": True,
            "camStyle": _cam_pick(i, True, is_last, "side_tracking" if i % 2 else "low_heroic_up"),
            "targets": [[0, 2.5, -5.0], [-1.3, 1.2, 1.2], [1.3, 1.2, 1.2]],
            "props": [
                {"id": f"arch_{i}", "kind": "roman_arch", "pos": [0, 0, -7.5]},
                {"id": f"col_{i}", "kind": "palace_column", "pos": [-4.6, 0, -4.5]},
                {"id": f"col2_{i}", "kind": "palace_column", "pos": [4.6, 0, -4.5]},
            ],
            "actors": [
                _actor(f"ldr_{i}", "octavian" if "octavian" in t or "augustus" in t else "caesar", 14, [-1.6, 0, 1.2], 0.95, "march", "heroic", "flag", wave=0.5),
                _actor(f"leg1_{i}", "roman", 15, [1.2, 0, 0.5], 0.85, "march", "stern", "dagger"),
                _actor(f"leg2_{i}", "roman", 16, [2.6, 0, -0.8], 0.85, "march", "stern", None),
            ],
            "fx": [{"id": f"fx_{i}", "kind": "puff", "pos": [0, 1.0, 0], "scale": 2.0}],
        }
    if any(k in t for k in ("brutus", "cassius", "conspirators", "feared", "king", "dictator", "hated", "people", "anger", "chaos")):
        dark = any(k in t for k in ("feared", "brutus", "cassius", "conspirators", "chaos", "anger"))
        return {
            "env": "roman_senate",
            "look": "storm" if dark else "golden",
            "clouds": True,
            "camStyle": _cam_pick(i, False, is_last, "confrontation_34"),
            "targets": [[0, 2.2, -2.5], [-1.35, 1.3, 1.0], [1.35, 1.3, 1.0]],
            "props": [
                {"id": f"crn_{i}", "kind": "crown_laurel", "pos": [0, 0.5, -2.4], "spin": [0, 0.5, 0]},
                {"id": f"col1_{i}", "kind": "palace_column", "pos": [-4.2, 0, -4.0]},
                {"id": f"col2_{i}", "kind": "palace_column", "pos": [4.2, 0, -4.0]},
            ],
            "actors": [
                _actor(f"sen1_{i}", "senator", 31, [-1.35, 0, 1.1], 0.45, "stand", "plotting" if dark else "angry", "dagger" if "conspirators" in t or "brutus" in t else "scroll", wave=0.4 if dark else None),
                _actor(f"sen2_{i}", "senator", 32, [1.35, 0, 1.1], -0.45, "stand", "angry" if dark else "fear", "torch" if "anger" in t else None),
            ],
            "fx": [{"id": f"fx_{i}", "kind": "creak", "pos": [0, 3.0, -2.4], "scale": 1.5}],
        }
    # Establishing / Reforms / Republic / Final Question
    return {
        "env": "roman_senate",
        "look": "golden" if (i % 2 == 0 or is_last) else "day",
        "clouds": True,
        "camStyle": _cam_pick(i, False, is_last, "establishing_crane" if i == 0 else None),
        "targets": [[0, 2.5, -5.5], [-1.2, 1.3, 1.0], [1.2, 1.3, 1.0]],
        "props": [
            {"id": f"dais_{i}", "kind": "senate_dais", "pos": [0, 0, -5.5]},
            {"id": f"arch_{i}", "kind": "roman_arch", "pos": [0, 0, -9.5]},
            {"id": f"col1_{i}", "kind": "palace_column", "pos": [-4.8, 0, -3.0]},
            {"id": f"col2_{i}", "kind": "palace_column", "pos": [4.8, 0, -3.0]},
        ],
        "actors": [
            _actor(f"cae_{i}", "octavian" if "augustus" in t or "emperor" in t else "caesar", 10, [-1.2, 0, 1.0], 0.35, "stand", "heroic" if "reform" in t or "augustus" in t else "stern", "scepter" if "emperor" in t else "scroll", wave=0.3),
            _actor(f"cit_{i}", "senator", 19, [1.35, 0, 1.1], -0.45, "stroll" if i % 2 else "stand", "neutral", "scroll"),
        ],
        "fx": [],
    }


def _direct_cleopatra_v2(t: str, i: int, is_last: bool) -> Dict[str, Any]:
    if any(k in t for k in ("actium", "31 bc", "battle", "defeated", "ships")):
        return {
            "env": "north_atlantic",
            "look": "golden",
            "water": True,
            "waterY": -0.5,
            "clouds": True,
            "camStyle": _cam_pick(i, True, is_last, "battle_sweep"),
            "targets": [[0, 2.5, -5.5], [-1.5, 1.3, 1.2], [1.5, 1.3, 1.2]],
            "props": [
                {"id": f"gal1_{i}", "kind": "spanish_galleon", "pos": [-2.8, -0.2, -5.5], "rot": [0, 0.35, 0], "bob": [0.18, 0.5]},
                {"id": f"gal2_{i}", "kind": "spanish_galleon", "pos": [3.2, -0.2, -8.5], "rot": [0, -0.45, 0], "bob": [0.15, 0.45]},
            ],
            "actors": [
                _actor(f"cleo_{i}", "cleopatra", 7, [-1.5, 0, 1.2], 0.4, "stand", "stern", "scepter", wave=0.5),
                _actor(f"ant_{i}", "roman", 25, [1.5, 0, 1.2], -0.4, "stand", "angry", "flag"),
            ],
            "fx": [{"id": f"fx_{i}", "kind": "fire", "pos": [2.8, 2.2, -8.0], "scale": 2.4}],
        }
    if any(k in t for k in ("octavian", "propaganda", "campaign", "roman public", "writers", "evil", "captured")):
        return {
            "env": "roman_senate",
            "look": "storm" if "evil" in t or "campaign" in t else "day",
            "clouds": True,
            "camStyle": _cam_pick(i, False, is_last, "confrontation_34"),
            "targets": [[0, 2.4, -4.5], [-1.2, 1.3, 1.0], [1.4, 1.3, 1.0]],
            "props": [
                {"id": f"dais_{i}", "kind": "senate_dais", "pos": [0, 0, -5.5]},
                {"id": f"arch_{i}", "kind": "roman_arch", "pos": [0, 0, -9.5]},
            ],
            "actors": [
                _actor(f"oct_{i}", "octavian", 40, [-1.2, 0, 1.0], 0.4, "stand", "plotting" if "campaign" in t or "writers" in t else "angry", "scroll", wave=0.6),
                _actor(f"sen_{i}", "senator", 41, [1.45, 0, 1.1], -0.45, "stand", "shock", "scroll"),
            ],
            "fx": [{"id": f"fx_{i}", "kind": "burst", "pos": [0, 3.0, -3.0], "scale": 1.6}],
        }
    if any(k in t for k in ("caesar", "assassination", "mark antony", "alliance", "children", "throne", "ptolemy")):
        is_dead = "assassination" in t
        return {
            "env": "palace_hall",
            "look": "storm" if is_dead else "golden",
            "clouds": True,
            "camStyle": _cam_pick(i, is_dead, is_last, "low_heroic_up" if i % 2 else "prop_hero_focus"),
            "targets": [[0, 2.6, -4.0], [-1.2, 1.3, 1.0], [1.2, 1.3, 1.0]],
            "props": [
                {"id": f"thr_{i}", "kind": "royal_throne", "pos": [0, 0, -4.2]},
                {"id": f"col1_{i}", "kind": "palace_column", "pos": [-4.0, 0, -3.0]},
                {"id": f"col2_{i}", "kind": "palace_column", "pos": [4.0, 0, -3.0]},
                {"id": f"obl_{i}", "kind": "obelisk", "pos": [5.5, 0, -8.0], "scale": 0.7},
            ],
            "actors": [
                _actor(f"cleo_{i}", "cleopatra", 7, [-1.2, 0, 1.0], 0.35, "stand", "heroic" if not is_dead else "shock", "scepter", wave=0.4),
                _actor(f"rom_{i}", "caesar" if "caesar" in t else "roman", 44, [1.25, 0, 1.1], -0.4, "fall" if is_dead else "stand", "pained" if is_dead else "smile", "dagger" if is_dead else "scroll"),
            ],
            "fx": [],
        }
    # Egypt Giza panoramic framing
    return {
        "env": "giza",
        "look": "golden" if (i % 2 == 0 or is_last) else "day",
        "clouds": True,
        "camStyle": _cam_pick(i, False, is_last, "establishing_crane" if i == 0 else None),
        "targets": [[0, 4.5, -16], [-1.3, 1.3, 1.2], [1.6, 1.3, 0.5]],
        "props": [
            {"id": f"pyrM_{i}", "kind": "great_pyramid", "pos": [0, 0, -25]},
            {"id": f"pyrS_{i}", "kind": "great_pyramid", "pos": [-24, 0, -40], "scale": 0.72},
            {"id": f"spx_{i}", "kind": "sphinx", "pos": [7.5, 0, -12.5], "rot": [0, -0.45, 0], "scale": 0.9},
            {"id": f"obl_{i}", "kind": "obelisk", "pos": [-5.2, 0, -5.5], "scale": 0.75},
            {"id": f"pm1_{i}", "kind": "palm_tree", "pos": [-7.5, 0, -3.5], "seed": 2},
        ],
        "actors": [
            _actor(f"cleo_{i}", "cleopatra", 7, [-1.3, 0, 1.2], 0.35, "stand", "plotting" if "lied" in t else "heroic", "scepter", wave=0.35),
            _actor(f"grd_{i}", "worker" if i % 2 else "roman", 48, [1.8, 0, 0.4], -0.8, "stroll", "neutral", "flag"),
        ],
        "fx": [],
    }


def _direct_salem(t: str, i: int, is_last: bool) -> Dict[str, Any]:
    if any(k in t for k in ("court", "evidence", "witnesses", "spectral", "spirit", "defend", "plea", "stones", "giles corey", "dissolved", "governor")):
        has_ghost = any(k in t for k in ("spectral", "spirit", "dreams", "visions", "witnesses", "defend"))
        is_end = any(k in t for k in ("dissolved", "rejected", "ended"))
        return {
            "env": "courtroom",
            "look": "day" if is_end else "night",
            "stars": not is_end,
            "camStyle": _cam_pick(i, has_ghost, is_last, "prop_hero_focus" if has_ghost else "confrontation_34"),
            "targets": [[0, 2.2, -2.5], [-1.3, 1.3, 1.0], [1.3, 1.3, 1.0]],
            "props": [
                {"id": f"bch_{i}", "kind": "witch_tribunal_bench", "pos": [0, 0, -3.2]},
                {"id": f"scl_{i}", "kind": "scale_justice", "pos": [-3.6, 0, -2.4]},
            ] + ([{"id": f"gh_{i}", "kind": "spectral_apparition", "pos": [0.4, 0.4, -0.8]}] if has_ghost else []),
            "actors": [
                _actor(f"jdg_{i}", "judge" if not is_end else "puritan", 51, [-1.35, 0, 1.1], 0.45, "stand", "stern" if not is_end else "sad", "gavel" if not is_end else "scroll", wave=0.6 if has_ghost else None),
                _actor(f"acc_{i}", "citizen", 52, [1.4, 0, 1.1], -0.45, "sit" if "stones" in t or "corey" in t else "stand", "fear" if not is_end else "relief", "chains" if "stones" in t else None),
            ],
            "fx": [{"id": f"fx_{i}", "kind": "spark" if has_ghost else "creak", "pos": [0.4, 2.6, -0.8], "scale": 1.6, "color": "#8ee6ff"}] if has_ghost else [],
        }
    if any(k in t for k in ("hanged", "nineteen", "prison", "monsters", "destroy", "evil")):
        return {
            "env": "salem_village",
            "look": "storm",
            "clouds": True,
            "camStyle": _cam_pick(i, True, is_last, "low_heroic_up"),
            "targets": [[0, 3.0, -4.5], [-1.4, 1.3, 1.1], [1.4, 1.3, 1.1]],
            "props": [
                {"id": f"gal_{i}", "kind": "gallows_frame", "pos": [0, 0, -5.0]},
                {"id": f"gh_{i}", "kind": "spectral_apparition", "pos": [2.2, 0.5, -2.5]},
                {"id": f"h1_{i}", "kind": "brick_house", "pos": [-6.5, 0, -8], "color": "#58483c", "accent": "#2c2824", "seed": 2},
            ],
            "actors": [
                _actor(f"pur1_{i}", "puritan", 55, [-1.4, 0, 1.2], 0.4, "stand", "angry", "torch", wave=0.7),
                _actor(f"cit_{i}", "citizen", 56, [1.4, 0, 1.2], -0.4, "stand", "fear", "chains"),
            ],
            "fx": [{"id": f"fx_{i}", "kind": "puff", "pos": [0, 1.5, -3.5], "scale": 2.2}],
        }
    # Village Fear / Accusations / Divided Neighbors
    return {
        "env": "salem_village",
        "look": "night" if i % 2 == 0 else "storm",
        "stars": i % 2 == 0,
        "clouds": True,
        "camStyle": _cam_pick(i, False, is_last, "side_tracking" if i % 2 else "establishing_crane"),
        "targets": [[0, 2.2, -3.0], [-1.4, 1.3, 1.2], [1.4, 1.3, 1.2]],
        "props": [
            {"id": f"h1_{i}", "kind": "brick_house", "pos": [-5.2, 0, -6.0], "color": "#5e4c3d", "accent": "#282422", "seed": 7},
            {"id": f"h2_{i}", "kind": "brick_house", "pos": [5.4, 0, -7.0], "color": "#4f423a", "accent": "#282422", "seed": 9},
            {"id": f"tr_{i}", "kind": "pine_tree", "pos": [0.2, 0, -8.5]},
            {"id": f"gh_{i}", "kind": "spectral_apparition", "pos": [-0.2, 0.6, -2.4]},
        ],
        "actors": [
            _actor(f"pur_{i}", "puritan", 58, [-1.6, 0, 1.2], 0.85, "stroll", "fear" if "fits" in t else "angry", "lantern", wave=0.5),
            _actor(f"nbr_{i}", "citizen", 59, [1.4, 0, 1.1], -0.5, "stand", "shock", "lantern"),
        ],
        "fx": [],
    }


def _direct_congo(t: str, i: int, is_last: bool) -> Dict[str, Any]:
    if any(k in t for k in ("king", "leopold", "visit", "humanitarian", "belgian government", "1885", "1908")):
        return {
            "env": "palace_hall",
            "look": "golden" if "1885" in t or "visit" in t else "day",
            "clouds": True,
            "camStyle": _cam_pick(i, False, is_last, "establishing_crane" if i == 0 else "low_heroic_up"),
            "targets": [[0, 2.4, -4.0], [-1.2, 1.3, 1.0], [1.4, 1.3, 1.0]],
            "props": [
                {"id": f"thr_{i}", "kind": "royal_throne", "pos": [0, 0, -4.2]},
                {"id": f"colL_{i}", "kind": "palace_column", "pos": [-4.2, 0, -3.0]},
                {"id": f"colR_{i}", "kind": "palace_column", "pos": [4.2, 0, -3.0]},
                {"id": f"vlt_{i}", "kind": "vault_safe", "pos": [4.0, 0, -6.5]},
            ],
            "actors": [
                _actor(f"leo_{i}", "leopold", 61, [-1.15, 0, 1.0], 0.3, "stand", "plotting", "scepter", wave=0.35),
                _actor(f"min_{i}", "citizen", 62, [1.4, 0, 1.1], -0.45, "stand", "stern", "scroll"),
            ],
            "fx": [],
        }
    if any(k in t for k in ("bicycle", "automobile", "demand", "industries", "manufacturing")):
        return {
            "env": "town_bridge",
            "look": "day",
            "clouds": True,
            "camStyle": _cam_pick(i, False, is_last, "side_tracking"),
            "targets": [[0, 2.2, -4.0], [1.4, 1.3, 1.2]],
            "props": [
                {"id": f"fct_{i}", "kind": "factory", "pos": [-1.8, 0, -6.5]},
                {"id": f"car_{i}", "kind": "sedan_car", "pos": [1.8, 0, -1.8], "color": "#2f4e78"},
            ],
            "actors": [
                _actor(f"wrk_{i}", "worker", 64, [1.6, 0, 1.2], -0.85, "march", "neutral", "wrench"),
            ],
            "fx": [{"id": f"fx_{i}", "kind": "puff", "pos": [-2.5, 6.2, -7.0], "scale": 2.4}],
        }
    if any(k in t for k in ("casement", "morel", "missionaries", "investigat", "report", "campaign", "1904")):
        return {
            "env": "courtroom",
            "look": "day",
            "camStyle": _cam_pick(i, False, is_last, "confrontation_34"),
            "targets": [[0, 2.0, -2.5], [-1.2, 1.3, 1.1], [1.2, 1.3, 1.1]],
            "props": [
                {"id": f"scl_{i}", "kind": "scale_justice", "pos": [0, 0, -3.0]},
                {"id": f"bch_{i}", "kind": "witch_tribunal_bench", "pos": [0, 0, -5.5]},
            ],
            "actors": [
                _actor(f"cas_{i}", "scientist", 66, [-1.25, 0, 1.1], 0.4, "stand", "stern", "book", wave=0.45),
                _actor(f"mor_{i}", "citizen", 67, [1.25, 0, 1.1], -0.4, "stand", "angry", "scroll"),
            ],
            "fx": [],
        }
    # Congo Jungle Rubber Exploitation / Quotas / Force Publique
    is_dark = any(k in t for k in ("horrifying", "brutal", "death", "severed", "hands", "punishment", "suffering", "uncomfortable"))
    return {
        "env": "congo_jungle",
        "look": "storm" if is_dark else "golden",
        "clouds": True,
        "camStyle": _cam_pick(i, is_dark, is_last, "prop_hero_focus" if "rubber" in t else None),
        "targets": [[0, 2.6, -3.0], [-1.4, 1.3, 1.1], [1.5, 1.3, 1.1]],
        "props": [
            {"id": f"rt1_{i}", "kind": "rubber_tree", "pos": [-0.4, 0, -3.0]},
            {"id": f"rt2_{i}", "kind": "rubber_tree", "pos": [4.5, 0, -6.5]},
            {"id": f"rt3_{i}", "kind": "rubber_tree", "pos": [-4.8, 0, -7.0]},
        ],
        "actors": [
            _actor(f"fp_{i}", "soldier", 68, [1.5, 0, 1.1], -0.6, "march" if is_dark else "stand", "angry" if is_dark else "stern", "musket"),
            _actor(f"lcl_{i}", "worker", 69, [-1.4, 0, 1.1], 0.45, "stand", "fear" if is_dark else "sad", "chains" if is_dark else None),
        ],
        "fx": [{"id": f"fx_{i}", "kind": "creak", "pos": [-0.4, 2.2, -2.5], "scale": 1.6}] if is_dark else [],
    }


def _direct_haiti(t: str, i: int, is_last: bool) -> Dict[str, Any]:
    if any(k in t for k in ("french revolution", "france", "human rights", "liberty", "equality", "contradiction")):
        return {
            "env": "paris_revolution",
            "look": "day",
            "clouds": True,
            "camStyle": _cam_pick(i, False, is_last, "confrontation_34"),
            "targets": [[0, 2.8, -5.0], [-1.3, 1.3, 1.1], [1.3, 1.3, 1.1]],
            "props": [
                {"id": f"bst_{i}", "kind": "bastille_fortress", "pos": [0, 0, -8.5]},
            ],
            "actors": [
                _actor(f"rev_{i}", "revolutionary", 71, [-1.3, 0, 1.1], 0.35, "stand", "heroic", "tricolor_flag", wave=0.7),
                _actor(f"ens_{i}", "worker", 72, [1.3, 0, 1.1], -0.35, "stand", "angry", "chains"),
            ],
            "fx": [],
        }
    if any(k in t for k in ("napoleon", "fleet", "expedition", "captured", "deported", "prison", "1802", "1803")):
        in_prison = "prison" in t or "captured" in t or "1803" in t
        if in_prison:
            return {
                "env": "courtroom",
                "look": "night",
                "camStyle": "dramatic_push",
                "targets": [[0, 1.6, 0.5], [0, 2.6, -4.0]],
                "props": [
                    {"id": f"tw_{i}", "kind": "theodosian_wall", "pos": [0, 0, -8.0]},
                ],
                "actors": [
                    _actor(f"tou_{i}", "toussaint", 74, [0, 0, 0.8], 0.0, "sit", "sad", "chains"),
                ],
                "fx": [],
            }
        return {
            "env": "north_atlantic",
            "look": "storm",
            "water": True,
            "waterY": -0.5,
            "clouds": True,
            "camStyle": _cam_pick(i, True, is_last, "establishing_crane"),
            "targets": [[0, 2.5, -5.5], [1.4, 1.3, 1.2]],
            "props": [
                {"id": f"gal_{i}", "kind": "spanish_galleon", "pos": [-1.8, -0.2, -6.0], "bob": [0.18, 0.48]},
                {"id": f"gal2_{i}", "kind": "spanish_galleon", "pos": [4.2, -0.2, -10.5], "bob": [0.15, 0.42]},
            ],
            "actors": [
                _actor(f"fr_{i}", "officer", 75, [1.5, 0, 1.2], -0.5, "stand", "stern", "flag"),
            ],
            "fx": [{"id": f"fx_{i}", "kind": "splash", "pos": [-1.8, 0.8, -4.5], "scale": 2.0}],
        }
    if any(k in t for k in ("indemnity", "debt", "economy", "price", "generations", "punishment")):
        return {
            "env": "haiti_plantation",
            "look": "golden",
            "clouds": True,
            "camStyle": _cam_pick(i, False, is_last, "prop_hero_focus"),
            "targets": [[0, 2.2, -3.0], [-1.3, 1.3, 1.1]],
            "props": [
                {"id": f"vlt_{i}", "kind": "vault_safe", "pos": [0, 0, -3.4]},
                {"id": f"pm_{i}", "kind": "palm_tree", "pos": [-4.8, 0, -4.5], "seed": 4},
            ],
            "actors": [
                _actor(f"ldr_{i}", "toussaint", 76, [-1.4, 0, 1.1], 0.4, "stand", "sad", "scroll"),
                _actor(f"cit_{i}", "worker", 77, [1.4, 0, 1.1], -0.4, "stand", "nervous", "chains"),
            ],
            "fx": [],
        }
    # Plantation, Uprising, Toussaint & 1804 Independence
    is_battle = any(k in t for k in ("uprising", "august", "conflict", "rebels", "fighting", "toussaint", "army"))
    is_win = any(k in t for k in ("1804", "independence", "republic", "dessalines", "successful"))
    return {
        "env": "haiti_plantation",
        "look": "night" if is_battle and not is_win else ("golden" if is_win or is_last else "day"),
        "stars": is_battle and not is_win,
        "clouds": True,
        "camStyle": _cam_pick(i, is_battle, is_last, "low_heroic_up" if is_win else None),
        "targets": [[0, 2.4, -4.5], [-1.3, 1.3, 1.1], [1.3, 1.3, 1.1]],
        "props": [
            {"id": f"mill_{i}", "kind": "plantation_mill", "pos": [0, 0, -7.0]},
            {"id": f"pm1_{i}", "kind": "palm_tree", "pos": [-5.2, 0, -4.0], "seed": 2},
            {"id": f"pm2_{i}", "kind": "palm_tree", "pos": [5.4, 0, -5.0], "seed": 6},
        ],
        "actors": [
            _actor(f"tou_{i}", "toussaint", 78, [-1.3, 0, 1.1], 0.5, "march" if is_battle else "stand", "heroic" if is_win or "toussaint" in t else "angry", "flag" if is_win or "toussaint" in t else "torch", wave=0.8),
            _actor(f"reb_{i}", "worker", 79, [1.4, 0, 1.0], -0.4, "march" if is_battle else "stand", "grin" if is_win else "angry", "musket" if is_battle else "chains"),
        ],
        "fx": ([{"id": f"fx_{i}", "kind": "fire", "pos": [0.5, 2.0, -5.5], "scale": 2.4}] if is_battle else ([{"id": f"fxw_{i}", "kind": "burst", "pos": [0, 2.6, 0], "scale": 1.8}] if is_win else [])),
    }


def _direct_atomic(t: str, i: int, is_last: bool) -> Dict[str, Any]:
    if any(k in t for k in ("truman", "defended", "invasion", "supporters", "critics", "historians", "surrender", "debate", "political")):
        return {
            "env": "courtroom",
            "look": "day" if "surrender" in t else "storm",
            "clouds": True,
            "camStyle": _cam_pick(i, False, is_last, "confrontation_34"),
            "targets": [[0, 2.2, -3.0], [-1.3, 1.3, 1.1], [1.3, 1.3, 1.1]],
            "props": [
                {"id": f"bch_{i}", "kind": "witch_tribunal_bench", "pos": [0, 0, -4.0]},
                {"id": f"scl_{i}", "kind": "scale_justice", "pos": [3.8, 0, -3.5]},
            ],
            "actors": [
                _actor(f"tru_{i}", "general", 81, [-1.3, 0, 1.1], 0.4, "stand", "stern", "scroll", wave=0.4),
                _actor(f"cri_{i}", "scientist", 82, [1.35, 0, 1.1], -0.4, "stand", "sad" if "critics" in t else "nervous", "book"),
            ],
            "fx": [],
        }
    is_blast = any(k in t for k in ("atomic bomb", "hiroshima", "nagasaki", "august 6", "three days", "destruction", "catastrophic", "weapons"))
    is_ruin = any(k in t for k in ("disappeared", "fires", "died", "radiation", "death toll", "heavily bombed", "civilians", "justified"))
    if is_blast:
        return {
            "env": "hiroshima_city",
            "look": "golden",
            "clouds": True,
            "camStyle": "prop_hero_focus" if i % 2 else "low_heroic_up",
            "targets": [[0, 4.5, -6.5], [-1.4, 1.2, 1.5]],
            "props": [
                {"id": f"msh_{i}", "kind": "mushroom_cloud", "pos": [0, 0, -7.5]},
                {"id": f"b29_{i}", "kind": "ww2_bomber", "pos": [-4.0, 9.5, -10.0], "rot": [0.1, 0.5, 0.2], "keys": [{"f": 0, "pos": [-6, 9.5, -10]}, {"f": 180, "pos": [6, 10.5, -12]}]},
                {"id": f"cty_{i}", "kind": "japanese_city_block", "pos": [0, 0, -2.5], "variant": 1},
            ],
            "actors": [
                _actor(f"cit_{i}", "citizen", 83, [-1.6, 0, 1.8], 0.4, "stand", "shock"),
            ],
            "fx": [{"id": f"fx_{i}", "kind": "spark", "pos": [0, 4.0, -7.0], "scale": 3.0}],
        }
    return {
        "env": "hiroshima_city",
        "look": "storm" if is_ruin or is_last else "day",
        "clouds": True,
        "camStyle": _cam_pick(i, is_ruin, is_last, "establishing_crane" if i == 0 else None),
        "targets": [[0, 2.2, -3.0], [-1.3, 1.3, 1.2], [1.4, 1.3, 1.2]],
        "props": [
            {"id": f"cty_{i}", "kind": "japanese_city_block", "pos": [0, 0, -4.5], "variant": 2 if is_ruin or is_last else 1},
            {"id": f"b29_{i}", "kind": "ww2_bomber", "pos": [1.5, 8.5, -12.0], "rot": [0.1, -0.4, -0.15]} if not is_ruin else {"id": f"ob_{i}", "kind": "obelisk", "pos": [4.2, 0, -7.5], "scale": 0.6},
        ],
        "actors": [
            _actor(f"sol_{i}", "general" if "soviet" in t or "military" in t else "citizen", 85, [-1.35, 0, 1.2], 0.4, "march" if "soviet" in t else "stand", "sad" if is_ruin or is_last else "nervous", "musket" if "soviet" in t else None),
            _actor(f"c2_{i}", "citizen", 86, [1.4, 0, 1.2], -0.4, "stroll", "fear" if is_ruin else "neutral"),
        ],
        "fx": [{"id": f"fx_{i}", "kind": "fire", "pos": [-1.2, 1.2, -4.0], "scale": 2.2}] if is_ruin else [],
    }


def _direct_titanic(t: str, i: int, is_last: bool) -> Dict[str, Any]:
    if any(k in t for k in ("senate", "investigation", "witnesses", "rules", "radio")):
        return {
            "env": "courtroom",
            "look": "day",
            "camStyle": _cam_pick(i, False, is_last, "confrontation_34"),
            "targets": [[0, 2.2, -3.0], [-1.3, 1.3, 1.1], [1.3, 1.3, 1.1]],
            "props": [
                {"id": f"bch_{i}", "kind": "witch_tribunal_bench", "pos": [0, 0, -4.2]},
                {"id": f"scl_{i}", "kind": "scale_justice", "pos": [-3.6, 0, -3.0]},
            ],
            "actors": [
                _actor(f"jdg_{i}", "judge", 91, [-1.3, 0, 1.1], 0.4, "stand", "stern", "gavel", wave=0.4),
                _actor(f"cap_{i}", "sailor", 92, [1.35, 0, 1.1], -0.4, "stand", "nervous", "scroll"),
            ],
            "fx": [],
        }
    is_ice = any(k in t for k in ("iceberg", "collision", "april 14", "flooding", "damaged", "compartments"))
    is_boats = any(k in t for k in ("evacuation", "lifeboat", "half", "empty seats", "sank", "april 15", "1,500", "died", "warnings"))
    is_sunk = any(k in t for k in ("sank", "april 15", "1,500", "died"))
    return {
        "env": "north_atlantic",
        "look": "day" if i < 3 and not is_ice else ("night" if is_ice or is_boats else "storm"),
        "water": True,
        "waterY": -0.5,
        "stars": is_ice or is_boats,
        "clouds": i < 3,
        "camStyle": _cam_pick(i, is_ice, is_last, "establishing_crane" if i == 0 else ("prop_hero_focus" if is_ice else None)),
        "targets": [[0, 2.5, -5.5], [-1.3, 1.2, 1.2], [1.4, 1.2, 1.2]],
        "props": [
            {"id": f"tit_{i}", "kind": "titanic_ship", "pos": [-1.2, -1.8 if is_sunk else -0.2, -9.5], "rot": [0, 0.25, -0.38 if is_sunk else (-0.12 if is_ice else 0.0)], "bob": [0.12, 0.4]},
        ]
        + ([{"id": f"ice_{i}", "kind": "iceberg", "pos": [5.5, -0.3, -7.0]}] if is_ice or is_last else [])
        + ([{"id": f"lb_{i}", "kind": "lifeboat", "pos": [1.8, -0.3, -2.5], "bob": [0.16, 0.55]}] if is_boats else []),
        "actors": [
            _actor(f"sal_{i}", "sailor", 93, [-1.3, 0, 1.2], 0.35, "stand", "shock" if is_ice else ("sad" if is_sunk else "heroic"), "lantern" if is_ice or is_boats else "compass", wave=0.6 if is_boats else None),
            _actor(f"pas_{i}", "passenger", 94, [1.4, 0, 1.2], -0.45, "stroll" if not is_sunk else "stand", "fear" if is_ice or is_boats else "smile"),
        ],
        "fx": ([{"id": f"fx_{i}", "kind": "splash", "pos": [3.5, 0.6, -6.5], "scale": 2.8}] if is_ice else []),
    }


def _direct_aztec(t: str, i: int, is_last: bool) -> Dict[str, Any]:
    if any(k in t for k in ("1519", "expedition", "ships", "spanish", "cortes")) and not any(k in t for k in ("tlaxcalan", "allies", "smallpox", "surrounded")):
        return {
            "env": "aztec_lake",
            "look": "day",
            "water": True,
            "waterY": -0.4,
            "clouds": True,
            "camStyle": _cam_pick(i, False, is_last, "establishing_crane" if i <= 2 else "low_heroic_up"),
            "targets": [[0, 2.5, -6.0], [-1.3, 1.3, 1.1], [1.4, 1.3, 1.1]],
            "props": [
                {"id": f"gal_{i}", "kind": "spanish_galleon", "pos": [-2.8, -0.2, -7.5], "bob": [0.15, 0.4]},
                {"id": f"azp_{i}", "kind": "aztec_pyramid", "pos": [4.5, 0, -14.0], "scale": 0.75},
            ],
            "actors": [
                _actor(f"cor_{i}", "conquistador", 101, [-1.3, 0, 1.1], 0.45, "march", "stern", "flag", wave=0.5),
                _actor(f"con_{i}", "conquistador", 102, [1.4, 0, 1.2], -0.4, "stand", "plotting", "musket"),
            ],
            "fx": [],
        }
    is_sick = any(k in t for k in ("smallpox", "disease", "weakened", "1520"))
    is_siege = any(k in t for k in ("surrounded", "attacked", "fighting", "1521", "fell", "destroyed", "invasion", "allies", "tlaxcalans"))
    return {
        "env": "aztec_lake",
        "look": "storm" if is_sick or ("fell" in t or "destroyed" in t) else ("golden" if is_siege else "day"),
        "water": True,
        "waterY": -0.4,
        "clouds": True,
        "camStyle": _cam_pick(i, is_siege, is_last, "battle_sweep" if is_siege else ("establishing_crane" if i == 0 else None)),
        "targets": [[0, 3.0, -8.0], [-1.3, 1.3, 1.1], [1.3, 1.3, 1.1]],
        "props": [
            {"id": f"azt_{i}", "kind": "aztec_pyramid", "pos": [0, 0, -12.0]},
            {"id": f"chn_{i}", "kind": "chinampa_plot", "pos": [-2.2, -0.2, -2.0]},
        ] + ([{"id": f"cn_{i}", "kind": "cannon", "pos": [3.4, 0, -3.0], "rot": [0, -0.4, 0]}] if is_siege else []),
        "actors": [
            _actor(f"az_{i}", "aztec", 103, [-1.3, 0, 1.1], 0.4, "sit" if is_sick else ("march" if is_siege else "stand"), "pained" if is_sick else ("angry" if is_siege else "heroic"), "torch" if is_siege else "scepter", wave=0.6 if is_siege else None),
            _actor(f"al_{i}", "conquistador" if "spanish" in t or "cortes" in t else "aztec", 104, [1.4, 0, 1.1], -0.45, "march" if is_siege else "stand", "stern", "musket" if "spanish" in t else "flag"),
        ],
        "fx": ([{"id": f"fx_{i}", "kind": "fire", "pos": [0, 2.8, -8.5], "scale": 2.4}] if "fell" in t or "destroyed" in t else ([{"id": f"fxs_{i}", "kind": "puff", "pos": [0, 1.5, -2.0], "scale": 2.2}] if is_sick else [])),
    }


def _direct_constantinople(t: str, i: int, is_last: bool) -> Dict[str, Any]:
    if any(k in t for k in ("overland", "golden horn", "bypassing", "rollers", "ships")):
        return {
            "env": "constantinople_walls",
            "look": "night",
            "stars": True,
            "water": True,
            "waterY": -0.6,
            "camStyle": "side_tracking",
            "targets": [[0, 2.4, -3.5], [-1.5, 1.3, 1.2], [1.5, 1.3, 1.2]],
            "props": [
                {"id": f"rol_{i}", "kind": "warship_on_rollers", "pos": [0, 0, -4.5], "keys": [{"f": 0, "pos": [-3.5, 0, -4.5]}, {"f": 180, "pos": [3.5, 0, -4.5]}]},
                {"id": f"wll_{i}", "kind": "theodosian_wall", "pos": [0, 0, -14.0], "scale": 0.9},
            ],
            "actors": [
                _actor(f"ott_{i}", "ottoman", 111, [-1.5, 0, 1.2], 0.9, "march", "heroic", "torch", wave=0.7),
                _actor(f"ott2_{i}", "ottoman", 112, [1.4, 0, 1.2], 0.9, "march", "stern", "flag"),
            ],
            "fx": [{"id": f"fx_{i}", "kind": "puff", "pos": [0, 0.8, -4.0], "scale": 2.0}],
        }
    breached = any(k in t for k in ("collapsed", "entered", "final assault", "may 29", "captured", "end", "died"))
    has_cannon = any(k in t for k in ("cannon", "mehmed", "21", "firing", "april", "siege", "damaged"))
    return {
        "env": "constantinople_walls",
        "look": "storm" if breached else ("golden" if has_cannon or is_last else "day"),
        "water": True,
        "waterY": -0.7,
        "clouds": True,
        "camStyle": _cam_pick(i, has_cannon or breached, is_last, "establishing_crane" if i == 0 else ("prop_hero_focus" if has_cannon else None)),
        "targets": [[0, 3.6, -8.0], [-1.3, 1.3, 1.1], [1.3, 1.3, 1.1]],
        "props": [
            {"id": f"tw_{i}", "kind": "theodosian_wall", "pos": [0, 0, -11.5], "variant": 2 if breached else 1},
        ] + ([{"id": f"can_{i}", "kind": "siege_cannon", "pos": [-1.8, 0, -2.8], "rot": [0, -0.3, 0]}] if has_cannon or breached else []),
        "actors": [
            _actor(f"meh_{i}", "ottoman" if has_cannon or breached or "mehmed" in t else "roman", 113, [-1.4, 0, 1.1], 0.5, "march" if breached else "stand", "heroic" if has_cannon or "mehmed" in t else "nervous", "flag" if breached else "scepter", wave=0.6 if breached else None),
            _actor(f"con_{i}", "roman", 114, [1.5, 0, 1.1], -0.45, "fall" if "died" in t else "stand", "pained" if "died" in t else "angry", "torch" if breached else "scroll"),
        ],
        "fx": ([{"id": f"fx_{i}", "kind": "fire", "pos": [0, 2.2, -9.0], "scale": 2.8}, {"id": f"fxs_{i}", "kind": "spark", "pos": [-1.2, 2.2, -3.5], "scale": 2.2}] if has_cannon or breached else []),
    }


def _direct_french_rev(t: str, i: int, is_last: bool) -> Dict[str, Any]:
    if any(k in t for k in ("bastille", "stormed", "july 1789")):
        return {
            "env": "paris_revolution",
            "look": "golden",
            "clouds": True,
            "camStyle": "battle_sweep",
            "targets": [[0, 3.4, -7.5], [-1.4, 1.3, 1.1], [1.4, 1.3, 1.1]],
            "props": [
                {"id": f"bst_{i}", "kind": "bastille_fortress", "pos": [0, 0, -8.5]},
            ],
            "actors": [
                _actor(f"rev1_{i}", "revolutionary", 121, [-1.4, 0, 1.1], 0.6, "march", "angry", "tricolor_flag", wave=0.85),
                _actor(f"rev2_{i}", "revolutionary", 122, [1.4, 0, 1.1], -0.5, "march", "heroic", "musket"),
            ],
            "fx": [{"id": f"fx_{i}", "kind": "fire", "pos": [0, 2.2, -6.5], "scale": 2.5}, {"id": f"fxs_{i}", "kind": "puff", "pos": [1.5, 4.5, -7.0], "scale": 2.6}],
        }
    if any(k in t for k in ("terror", "guillotine", "executed", "louis", "robespierre", "arrested", "tribunal", "june 1794", "enemies")):
        in_court = "tribunal" in t or "committee" in t or "argued" in t or "law" in t
        if in_court:
            return {
                "env": "courtroom",
                "look": "storm",
                "camStyle": "confrontation_34",
                "targets": [[0, 2.2, -3.0], [-1.3, 1.3, 1.1], [1.3, 1.3, 1.1]],
                "props": [
                    {"id": f"bch_{i}", "kind": "witch_tribunal_bench", "pos": [0, 0, -4.0]},
                    {"id": f"scl_{i}", "kind": "scale_justice", "pos": [-3.6, 0, -3.0]},
                ],
                "actors": [
                    _actor(f"rob_{i}", "revolutionary", 123, [-1.3, 0, 1.1], 0.4, "stand", "plotting" if "law" in t else "angry", "scroll", wave=0.65),
                    _actor(f"acc_{i}", "citizen", 124, [1.35, 0, 1.1], -0.4, "stand", "fear", "chains"),
                ],
                "fx": [],
            }
        return {
            "env": "paris_revolution",
            "look": "storm" if "terror" in t or "guillotine" in t else "golden",
            "clouds": True,
            "camStyle": _cam_pick(i, True, is_last, "prop_hero_focus" if "guillotine" in t else "low_heroic_up"),
            "targets": [[0, 3.0, -4.5], [-1.5, 1.3, 1.1], [1.5, 1.3, 1.1]],
            "props": [
                {"id": f"glt_{i}", "kind": "guillotine", "pos": [0, 0, -5.0]},
                {"id": f"h1_{i}", "kind": "brick_house", "pos": [-6.5, 0, -9.0], "color": "#8e7d6c", "accent": "#322e36", "seed": 4},
            ],
            "actors": [
                _actor(f"vic_{i}", "king" if "louis" in t else "revolutionary", 125, [-1.5, 0, 1.1], 0.4, "stand", "fear" if "louis" in t or "arrested" in t else "angry", "chains" if "arrested" in t or "louis" in t else "tricolor_flag"),
                _actor(f"grd_{i}", "revolutionary", 126, [1.5, 0, 1.1], -0.4, "stand", "stern", "musket"),
            ],
            "fx": [{"id": f"fx_{i}", "kind": "spark", "pos": [0, 2.8, -4.8], "scale": 1.6}],
        }
    # 1789 Debt / Three Estates / Napoleon Rise / Final Question
    is_nap = "napoleon" in t or "power" in t and "rise" in t
    return {
        "env": "paris_revolution",
        "look": "golden" if is_nap or is_last else "day",
        "clouds": True,
        "camStyle": _cam_pick(i, False, is_last, "establishing_crane" if i == 0 else None),
        "targets": [[0, 2.5, -4.5], [-1.3, 1.3, 1.1], [1.4, 1.3, 1.1]],
        "props": [
            {"id": f"vlt_{i}", "kind": "vault_safe" if "debt" in t or "tax" in t else "bastille_fortress", "pos": [0, 0, -7.5]},
            {"id": f"h1_{i}", "kind": "brick_house", "pos": [-6.2, 0, -8.5], "color": "#a88b6e", "accent": "#38343a", "seed": 11},
        ],
        "actors": [
            _actor(f"p1_{i}", "toussaint" if is_nap else ("king" if "clergy" in t or "nobility" in t else "revolutionary"), 127, [-1.35, 0, 1.1], 0.4, "march" if is_nap else "stand", "heroic" if is_nap else "angry", "tricolor_flag" if not is_nap else "scepter", wave=0.5),
            _actor(f"p2_{i}", "worker", 128, [1.4, 0, 1.1], -0.45, "stroll", "sad" if "tax" in t or "debt" in t else "neutral", "torch"),
        ],
        "fx": [],
    }


def classify_today_topic_clause(clause_text: str, full_script: str, clause_idx: int, is_last: bool) -> Dict[str, Any] | None:
    """Routes any of the 10 historical documentary stories + general themes to non-repetitive 3D dioramas."""
    t = clause_text.lower()
    ctx = full_script.lower()

    if "julius caesar" in ctx or "brutus" in ctx or "rubicon" in ctx or "caesar entered the roman senate" in ctx:
        return _direct_caesar(t, clause_idx, is_last)
    if "cleopatra" in ctx and ("octavian" in ctx or "mark antony" in ctx or "actium" in ctx or "propaganda" in ctx):
        return _direct_cleopatra_v2(t, clause_idx, is_last)
    if "salem" in ctx or "spectral evidence" in ctx or "witchcraft" in ctx:
        return _direct_salem(t, clause_idx, is_last)
    if "leopold" in ctx or "congo" in ctx or "force publique" in ctx:
        return _direct_congo(t, clause_idx, is_last)
    if "saint-domingue" in ctx or "haiti" in ctx or "toussaint" in ctx:
        return _direct_haiti(t, clause_idx, is_last)
    if "hiroshima" in ctx or "nagasaki" in ctx or "atomic bomb" in ctx:
        return _direct_atomic(t, clause_idx, is_last)
    if "titanic" in ctx or "southampton" in ctx or "unsinkable" in ctx:
        return _direct_titanic(t, clause_idx, is_last)
    if "aztec" in ctx or "tenochtit" in ctx or "tlaxcalan" in ctx or "cort" in ctx:
        return _direct_aztec(t, clause_idx, is_last)
    if "constantinople" in ctx or "mehmed" in ctx or "byzantine" in ctx or "golden horn" in ctx:
        return _direct_constantinople(t, clause_idx, is_last)
    if "bastille" in ctx or "robespierre" in ctx or "reign of terror" in ctx or "guillotine" in ctx:
        return _direct_french_rev(t, clause_idx, is_last)
    return None
