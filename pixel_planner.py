"""
Pixel Planner - Smart History Script Parser, Internet Visual Researcher & Retro PS1/CS 3D Director
- Auto-extracts video Title + pure spoken Voiceover narration from pasted scripts
- Researches authentic historical clothing, props & settings online via Wikipedia / Gemini Search
- Crafts CHARACTER-ONLY sheets for Flow Nano Banana 2.1 (0 credits) in SkinDeep / CS retro 3D style
- Builds moody low-poly retro 3D historical environments + prop interaction prompts for Flow Video
"""

import json
import re
import urllib.parse
import urllib.request
from typing import Dict, Any, List, Optional, Tuple
from config import GEMINI_API_KEY

RETRO_3D_STYLE_ANCHOR = (
    "Retro PS1 / Counter-Strike 1.6 low-poly 3D animated scene (classic retro low-poly 3D toy-figure aesthetic). "
    "Chunky faceted low-poly 3D characters with trapezoidal blocky heads, painted retro face textures with crisp dark-outlined eyes, "
    "expressive eyebrows, subtle pink rosy cheek ovals, simple expressive mouths, blocky rounded shoulders, and chunky limbs. "
    "Moody dark atmospheric spotlighting with dramatic overhead rim glow, dark shadow vignette backdrop, "
    "and low-poly textured 3D historical architecture and glowing interactive props. "
    "Smooth lively body acting and prop interaction, vertical 9:16 portrait framing, zero photorealism, zero on-screen text or subtitles"
)


def extract_script_parts(raw_input: str, title_override: str = "") -> Dict[str, str]:
    """
    Parses a raw pasted script (markdown headers, Topic/Duration/Tone labels, VOICEOVER SCRIPT divider)
    and cleanly separates the video title from the pure spoken narration.
    """
    lines = [ln.strip() for ln in (raw_input or "").splitlines()]
    extracted_title = (title_override or "").strip()
    spoken_lines: List[str] = []
    in_voiceover = False
    has_voiceover_marker = any("voiceover script" in ln.lower() for ln in lines)

    for ln in lines:
        if not ln or ln == "---":
            continue
        low = ln.lower().strip("*#: ")
        if low.startswith("voiceover script"):
            in_voiceover = True
            continue
        if ln.startswith("#") or re.match(r"^(?:title|video\s*\d*)\s*[:—-]", ln, re.I):
            cand = re.sub(r"^#+\s*", "", ln)
            cand = re.sub(r"^video\s*\d+\s*[—:\-]+\s*", "", cand, flags=re.I)
            cand = re.sub(r"^title\s*[:—-]\s*", "", cand, flags=re.I).strip(" *")
            if cand and not extracted_title:
                extracted_title = cand
            continue
        if re.match(r"^\**(?:topic|target duration|duration|tone|style|notes?)\s*:", ln, re.I):
            continue
        if has_voiceover_marker and not in_voiceover:
            continue
        cleaned = re.sub(r"\*{1,2}([^*]+)\*{1,2}", r"\1", ln)
        spoken_lines.append(cleaned)

    spoken_script = " ".join(spoken_lines).strip()
    if not spoken_script:
        spoken_script = " ".join(re.sub(r"\*{1,2}([^*]+)\*{1,2}", r"\1", raw_input or "").split())

    if not extracted_title:
        first_sent = re.split(r"(?<=[.!?])\s+", spoken_script)[0] if spoken_script else "Untold History"
        extracted_title = first_sent[:78].rstrip(" ,;:-")

    return {"title": extracted_title, "spoken_script": spoken_script}


def _choose_clip_count(spoken_script: str, forced_budget: Optional[str] = None) -> int:
    """Divides script cleanly into ~10-second Flow scenes (~25 spoken words per 10s clip -> ~6 scenes/min)."""
    if forced_budget == "ultra_saver":
        return 4
    if forced_budget == "balanced":
        return 6
    if forced_budget == "cinematic":
        return 8
    words = max(1, len(spoken_script.split()))
    return max(2, min(8, round(words / 25.0)))


def _split_into_beats(script_text: str, target_clips: int) -> List[Dict[str, Any]]:
    clean = " ".join(script_text.strip().split())
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", clean) if s.strip()]
    if not sentences:
        sentences = [clean]

    n = max(2, min(target_clips, len(sentences)))
    total_words = sum(len(s.split()) for s in sentences) or 1
    target_w = total_words / n

    groups: List[List[str]] = []
    cur: List[str] = []
    cur_w = 0
    for i, sent in enumerate(sentences):
        cur.append(sent)
        cur_w += len(sent.split())
        remaining_sents = len(sentences) - (i + 1)
        remaining_groups = n - len(groups) - 1
        if remaining_groups > 0 and (cur_w >= target_w or remaining_sents <= remaining_groups):
            groups.append(cur)
            cur = []
            cur_w = 0
    if cur:
        if len(groups) >= n and groups:
            groups[-1].extend(cur)
        else:
            groups.append(cur)

    return [
        {"beat_index": idx + 1, "spoken_text": " ".join(grp), "word_count": len(" ".join(grp).split())}
        for idx, grp in enumerate(groups)
    ]


def _infer_era_profile(script_text: str) -> Dict[str, str]:
    t = script_text.lower()
    if any(k in t for k in ("caesar", "rome", "roman", "senate", "brutus", "octavian", "augustus")):
        return {
            "era": "moody dark low-poly 3D Roman Senate chamber with spotlighted marble columns, glowing golden coins/scrolls, and ominous torch shadows",
            "lead_role": "Roman statesman Julius Caesar in chunky low-poly white toga with crimson senatorial sash and golden laurel crown",
            "support_role": "shadowy low-poly Roman senators in dark hooded togas with glowing white pinpoint eyes holding bronze daggers",
            "props": "glowing gold Roman denarii coins, unrolled Latin scroll, gleaming low-poly iron dagger",
            "sfx_mood": "marble echoes, tense crowd murmur, blade clash",
        }
    if any(k in t for k in ("cleopatra", "egypt", "pyramid", "ptolemy", "alexandria", "actium")):
        return {
            "era": "dark moonlit low-poly 3D Alexandrian palace colonnade with glowing sandstone obelisks and floating gold scarabs",
            "lead_role": "Queen Cleopatra VII in chunky retro 3D white linen gown, gold cobra crown, and teal-gold Egyptian collar",
            "support_role": "low-poly Roman admiral in crimson cape beside shadowy torchlit pillars",
            "props": "glowing golden royal crown, miniature wooden trireme ship, papyrus map",
            "sfx_mood": "desert wind, temple chimes, war galley waves",
        }
    if any(k in t for k in ("salem", "witch", "spectral", "1692", "puritan", "giles corey")):
        return {
            "era": "dark moody low-poly 3D 1692 Puritan courtroom with single overhead spotlight, heavy oak podium, and eerie cyan spirit glow",
            "lead_role": "1692 Puritan magistrate in chunky black coat, buckled hat, and stark white collar",
            "support_role": "shadowy dark silhouette accusers with glowing white eyes pointing across wooden bench",
            "props": "wooden gavel, glowing cyan spectral mist orbs, iron padlock, stone tablets",
            "sfx_mood": "wooden gavel, eerie wind, distant bell",
        }
    if any(k in t for k in ("titanic", "iceberg", "southampton", "1912", "lifeboat")):
        return {
            "era": "dark midnight low-poly 3D 1912 ocean liner deck under icy blue spotlight with towering jagged low-poly iceberg looming",
            "lead_role": "1912 White Star captain in blocky navy brass-button jacket and white peaked cap",
            "support_role": "low-poly passengers bundled in winter coats beside wooden lifeboat davits",
            "props": "glowing brass telegraph dial, giant low-poly blue iceberg, hanging lantern",
            "sfx_mood": "ocean swells, iron groan, ship bell",
        }
    if any(k in t for k in ("hitler", "nazi", "third reich", "bunker", "berlin", "wehrmacht", "stalingrad", "normandy", "d-day", "churchill", "world war 2", "ww2", "wwii")):
        return {
            "era": "dark moody low-poly 3D 1940s European war-room bunker with single hanging overhead spotlight, weathered oak map table, concrete pillars, and dim ember embers",
            "lead_role": "1940s authoritarian leader / commander in chunky low-poly olive-grey military double-breasted tunic, dark boots, peaked officer cap, and stern expressive painted face",
            "support_role": "shadowy low-poly 1940s staff officers and soldiers in dark greatcoats with glowing white eyes whispering behind war map",
            "props": "glowing illuminated European war map, wooden chess-piece tank markers, crackling brass field radio, red tactical dispatch folder",
            "sfx_mood": "distant air-raid rumble, heavy boot steps, radio static",
        }
    if any(k in t for k in ("napoleon", "waterloo", "bonaparte", "french", "emperor", "austerlitz")):
        return {
            "era": "dark smoky low-poly 3D 19th-century European war tent & cannon battlefield under dramatic cold blue-gold spotlight",
            "lead_role": "Emperor Napoleon in chunky low-poly navy coat with red lapels, white waistcoat, black boots, and iconic black bicorne hat",
            "support_role": "shadowy low-poly imperial guards in tall bearskin shakos lurking along candlelit tent edge",
            "props": "glowing brass telescope, parchment battle map, gleaming low-poly cavalry saber, warm lantern",
            "sfx_mood": "distant cannon thunder, horse hooves, wind",
        }
    if any(k in t for k in ("hiroshima", "nagasaki", "atomic", "truman", "1945", "radiation")):
        return {
            "era": "dark atmospheric low-poly 3D 1945 military bunker map table under single hanging bulb with glowing crimson radar horizon",
            "lead_role": "1945 commander in chunky olive military uniform with silver stars and garrison cap",
            "support_role": "shadowy brass officers huddled around glowing table map",
            "props": "glowing tactical world map, metallic briefcase, red warning stamp",
            "sfx_mood": "propeller hum, deep thunder rumble, wind",
        }
    if any(k in t for k in ("congo", "leopold", "africa", "namibia", "herero", "colonial", "rubber", "gold")):
        return {
            "era": "dark moody low-poly 3D colonial map hall & shadowy jungle outpost with overhead dramatic spotlight and glowing gold bars",
            "lead_role": "19th-century European commander in blocky dark navy royal coat, gold epaulets, and peaked cap",
            "support_role": "resilient African warriors and townsfolk framed in dramatic warm ember light",
            "props": "glowing gold bullion stack, stamped royal treaty parchment, giant brass padlock",
            "sfx_mood": "heavy boot steps, stamp impact, wind",
        }
    return {
        "era": "dark atmospheric low-poly 3D historical stage lit by dramatic overhead spotlight and floating glowing relics",
        "lead_role": "iconic historical protagonist in chunky low-poly period coat, crisp collar, and signature hat or crown",
        "support_role": "shadowy low-poly rivals in dark silhouettes with glowing white eyes",
        "props": "glowing gold coins, aged parchment scroll, heavy iron padlock",
        "sfx_mood": "footsteps, ambient atmosphere, dramatic hit",
    }


def _camera_for_beat(idx: int, total: int, spoken: str) -> str:
    t = spoken.lower()
    if idx == 0:
        return "Slow punch-in toward character standing under dramatic dark spotlight with glowing 3D prop hovering beside their open hand"
    if idx == total - 1:
        return "Dramatic slow zoom-out into dark vignette as character looks toward glowing looming shadow silhouette"
    if any(k in t for k in ("attack", "stabbed", "explosion", "struck", "war", "chaos", "killed", "banned", "froze", "crash")):
        return "Punchy dynamic medium shot with floating glowing warning symbols / objects slamming around the character"
    if any(k in t for k in ("secret", "fear", "plotting", "accused", "betrayal", "propaganda", "money", "gold", "million", "billion")):
        return "Three-quarter character close-up reacting nervously while shadowy dark figures with glowing eyes stand behind"
    modes = [
        "Dynamic medium 3D orbit around character gesturing excitedly beside glowing floating historical objects",
        "Focused over-hand shot showing character tossing or inspecting glowing gold coins / scroll / artifact",
        "Smooth dolly push-in on character expressive face with warm rim spotlight and floating dust embers",
    ]
    return modes[idx % len(modes)]


def _research_internet_era_brief(title: str, script_text: str) -> str:
    """
    Researches authentic historical era clothing & objects on the internet cleanly (Wikipedia Search + REST,
    never crashes if Gemini Developer API key is absent/invalid).
    """
    if GEMINI_API_KEY and GEMINI_API_KEY.startswith("AIza"):
        try:
            from google import genai
            client = genai.Client(api_key=GEMINI_API_KEY)
            q = (
                f"In 2 crisp sentences, describe the iconic clothing colors, headwear, and 2 key objects for "
                f"retro 3D historical character animation of: '{title}'. Context: {script_text[:240]}"
            )
            resp = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=q,
                config={"tools": [{"google_search": {}}], "temperature": 0.3, "max_output_tokens": 180},
            )
            txt = (resp.text or "").strip()
            if len(txt) > 30:
                return txt[:450]
        except Exception:
            pass

    # Live internet Wikipedia search -> (wiki_title, summary) fallback (no API key required)
    _, summary = _search_wikipedia_topic(title)
    return summary


def _search_wikipedia_topic(query: str) -> Tuple[str, str]:
    """Searches English Wikipedia with progressive query fallback via requests and returns (page_title, summary)."""
    import requests
    clean_q = re.sub(r"[^a-zA-Z0-9\s]", " ", query or "").strip() or "World history"
    tokens = clean_q.split()
    candidates = [clean_q]
    if len(tokens) > 2:
        candidates.append(" ".join(tokens[:2]))
        if re.match(r"^\d{4}$", tokens[-1]):
            candidates.append(f"{tokens[0]} {tokens[-1]}")
    # Add meaningful nouns fallback if multi-word capitalized query missed
    headers = {"User-Agent": "TimeRiddlesStudio/1.0 (https://github.com/time-riddles)"}
    for q in candidates:
        try:
            r = requests.get(
                "https://en.wikipedia.org/w/api.php",
                params={"action": "query", "list": "search", "srsearch": q, "format": "json", "srlimit": 1},
                headers=headers,
                timeout=5.0,
            )
            if r.status_code != 200:
                continue
            hits = (r.json().get("query") or {}).get("search") or []
            if not hits:
                continue
            page_title = hits[0]["title"]
            sum_url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(page_title.replace(' ', '_'))}"
            r2 = requests.get(sum_url, headers=headers, timeout=5.0)
            extract = (r2.json().get("extract") or "")[:360] if r2.status_code == 200 else ""
            return page_title, extract
        except Exception:
            continue
    return "", ""


def build_master_style_header(era: Dict[str, str], upgrade_boost: str = "") -> str:
    """
    Creates the locked Character + Animation Style + Environment/Interaction header
    prepended to the top of EVERY scene prompt in a Short so character appearance never drifts.
    """
    return (
        f"[ANIMATION STYLE LOCK: {RETRO_3D_STYLE_ANCHOR}.]\n"
        f"[CHARACTER LOCK (KEEP 100% IDENTICAL IN EVERY SCENE): Primary character is {era['lead_role']} "
        f"(trapezoidal boxy head, black-outlined cartoon eyes, pink rosy cheek ovals, blocky shoulders and limbs). "
        f"Secondary figures: {era['support_role']}.]\n"
        f"[ENVIRONMENT & INTERACTION LOCK: {era['era']}. Characters visibly hold, reach for, point at, or react with "
        f"{era['props']} under dramatic dark stage spotlighting.{upgrade_boost}]"
    )


def _format_scene_prompt(master_brief: str, clip_index: int, scene_action: str, prev_context: str = "") -> str:
    """Formats a self-contained Flow prompt keeping locked style/character/env + optional rolling continuity."""
    parts = []
    clean_brief = (master_brief or "").strip()
    if clean_brief:
        parts.append(clean_brief)
    clean_prev = (prev_context or "").strip()
    if clean_prev:
        parts.append(clean_prev)
    parts.append(f"[SCENE {clip_index} (10s) ACTION & AUDIO]: {scene_action}")
    return "\n\n".join(parts)


def apply_master_brief(clips: List[Dict[str, Any]], master_brief: str) -> List[Dict[str, Any]]:
    """Prepends master_brief cleanly to the top of every clip's scene prompt while keeping prev_context."""
    out = []
    for c in clips:
        scene_body = c.get("scene_action") or c.get("flow_prompt", "")
        prev_ctx = c.get("prev_context") or ""
        prompt = _format_scene_prompt(master_brief, c["clip_index"], scene_body, prev_context=prev_ctx)
        out.append({**c, "flow_prompt": prompt})
    return out


def _live_interaction_for_beat(idx: int, total: int, spoken: str, era: Dict[str, str]) -> str:
    """Generates lively, tactile character + environment physical interactions for 8-second scenes."""
    t = spoken.lower()
    props = era.get("props", "historical artifacts")
    if idx == 0:
        return (
            f"Character strides forward under overhead spotlight, turns toward camera with raised hand, "
            f"and reaches out toward floating glowing {props} while shadows shift dynamically across the room."
        )
    if idx == total - 1:
        return (
            f"Character stands amidst echoing chamber shadows, slowly lowers head or raises gaze toward camera "
            f"as spotlight narrows and background {props} tremble/fade into dark mist."
        )
    if any(k in t for k in ("attack", "stabbed", "explosion", "struck", "war", "chaos", "killed", "tore", "vanished", "dagger", "flashed", "sunk")):
        return (
            f"High-energy physical action: shadowy figures lunge inward, {props} slam or flash brightly with sparks/debris, "
            f"character recoils dynamically with wide shocked eyes and raised arms."
        )
    if any(k in t for k in ("warning", "radio", "letter", "law", "reformed", "calendar", "crowd", "furious", "secret", "fear", "king")):
        return (
            f"Character leans over wooden table/podium actively grabbing and flipping {props}, gesturing emphatically "
            f"while background silhouettes whisper and step closer through volumetric dust."
        )
    actions = [
        f"Character walks briskly along architectural backdrop pointing at and inspecting glowing {props} with lively head turns.",
        f"Character picks up {props} with both chunky hands, tilting it under warm spotlight while reacting expressively.",
        f"Character turns between foreground {props} and looming background figures, moving arms naturally mid-explanation.",
    ]
    return actions[idx % len(actions)]


def _heuristic_plan(
    title: str,
    spoken_script: str,
    clip_budget: Optional[str] = None,
    attempt: int = 1,
    enhance_note: str = "",
) -> Dict[str, Any]:
    target_clips = _choose_clip_count(spoken_script, forced_budget=clip_budget)
    beats = _split_into_beats(spoken_script, target_clips)
    era = _infer_era_profile(spoken_script)

    upgrade_boost = ""
    if attempt > 1:
        upgrade_boost = (
            f" Enhanced pass v{attempt}: crisper low-poly PS1 silhouette, brighter warm spotlight rim light, "
            f"richer painted face expression, stronger visual prop storytelling. {enhance_note}".strip()
        )

    master_brief = build_master_style_header(era, upgrade_boost=upgrade_boost)
    char_sheet_prompt = master_brief  # Backward compatibility

    flow_clips = []
    prev_live_act = ""
    prev_spoken = ""
    for i, b in enumerate(beats):
        cam = _camera_for_beat(i, len(beats), b["spoken_text"])
        live_act = _live_interaction_for_beat(i, len(beats), b["spoken_text"], era)
        prev_context = ""
        if i > 0:
            prev_context = (
                f"[PREVIOUS SCENE {i} CONTINUITY — VISUAL CONTEXT ONLY, DO NOT RE-GENERATE OR RE-NARRATE SCENE {i}: "
                f"In Scene {i}, the narrator just covered \"{prev_spoken[:160]}\" while {prev_live_act} "
                f"Maintain 100% identical character appearance, face, outfit, lighting, and location, "
                f"continuing seamlessly from that exact moment into Scene {i + 1}.]"
            )
        scene_action = (
            f"Camera: {cam}. Live Action: {live_act} "
            f"Spoken Voiceover (10s clear documentary narrator speaking naturally with real pauses): \"{b['spoken_text'][:260]}\". "
            f"Audio SFX: subtle realistic {era['sfx_mood']} synced to movement."
        )
        flow_clips.append({
            "clip_index": i + 1,
            "spoken_text": b["spoken_text"],
            "camera": cam,
            "prev_context": prev_context,
            "scene_action": scene_action,
            "flow_prompt": _format_scene_prompt(master_brief, i + 1, scene_action, prev_context=prev_context),
            "sfx_hint": era["sfx_mood"],
        })
        prev_live_act = live_act
        prev_spoken = b["spoken_text"]

    seo = generate_youtube_metadata(title, spoken_script)
    return {
        "title": title,
        "spoken_script": spoken_script,
        "era_summary": era["era"],
        "research_notes": "",
        "master_brief": master_brief,
        "character_lock": era["lead_role"],
        "env_lock": era["era"],
        "character_sheet_prompt": char_sheet_prompt,
        "clips": flow_clips,
        "attempt": attempt,
        "estimated_flow_credits": len(flow_clips) * 15,  # Omni 1.1 Flash (15 credits per 8s 720p 9:16 x1 clip)
        "llm_tokens_used": 0,
        "seo": seo,
    }


def plan_pixel_video(
    title: str,
    raw_script_text: str,
    clip_budget: Optional[str] = None,
    use_gemini: bool = True,
    attempt: int = 1,
    enhance_note: str = "",
) -> Dict[str, Any]:
    parts = extract_script_parts(raw_script_text, title_override=title)
    clean_title = parts["title"]
    spoken_script = parts["spoken_script"]
    base = _heuristic_plan(clean_title, spoken_script, clip_budget=clip_budget, attempt=attempt, enhance_note=enhance_note)

    research = _research_internet_era_brief(clean_title, spoken_script)
    if research:
        base["research_notes"] = research

    if not use_gemini or not GEMINI_API_KEY or not GEMINI_API_KEY.startswith("AIza"):
        return base

    try:
        from google import genai
        client = genai.Client(api_key=GEMINI_API_KEY)
        beat_lines = "\n".join(f"{c['clip_index']}: {c['spoken_text'][:160]}" for c in base["clips"])
        iter_msg = (
            f"Attempt #{attempt}: make character costume and scene prop interactions significantly clearer and sharper. {enhance_note}"
            if attempt > 1 else ""
        )
        prompt = (
            f"Direct a Counter-Strike / PS1 low-poly retro 3D animated history Short (like SkinDeep YouTube Shorts).\n"
            f"Title: {clean_title}\n"
            f"Web Context: {research[:300]}\n{iter_msg}\n"
            f"Beats:\n{beat_lines}\n\n"
            f"Return STRICT JSON ONLY:\n"
            f'{{"era_summary":"dark moody spotlighted PS1 retro 3D setting",'
            f'"character":"isolated chunky low-poly 3D historical character outfit & headwear (ONLY character, no background)",'
            f'"scenes":["character + glowing 3D prop interaction in dark spotlighted retro 3D environment per beat (no text/subtitles)"]}}'
        )
        resp = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config={"response_mime_type": "application/json", "temperature": 0.55 if attempt == 1 else 0.78, "max_output_tokens": 900},
        )
        data = json.loads((resp.text or "").strip())
        usage = getattr(resp, "usage_metadata", None)
        tok = int(getattr(usage, "total_token_count", 0) or 0)

        if isinstance(data.get("era_summary"), str) and len(data["era_summary"]) > 10:
            base["era_summary"] = data["era_summary"].strip()
        if isinstance(data.get("character"), str) and len(data["character"]) > 15:
            base["character_sheet_prompt"] = (
                f"Single retro PS1 / Counter-Strike 1.6 low-poly 3D character design ONLY on solid dark charcoal studio background "
                f"(NO environment, NO scenery): {data['character'].strip()}. Chunky faceted low-poly mesh, trapezoidal head, "
                f"painted cartoon eyes, pink rosy cheeks, blocky arms/hands. Zero text."
            )
        scenes = data.get("scenes") or []
        for idx, clip in enumerate(base["clips"]):
            if idx < len(scenes) and isinstance(scenes[idx], str) and len(scenes[idx]) > 15:
                clip["flow_prompt"] = (
                    f"{RETRO_3D_STYLE_ANCHOR}. Match uploaded character exactly. "
                    f"{scenes[idx].strip()}. No text or subtitles."
                )
        base["llm_tokens_used"] = tok
    except Exception as e:
        print(f"[!] Gemini planner fallback to local planner ({e})")

    return base


def _derive_topic_from_transcript(title_hint: str, script_text: str) -> Tuple[str, str]:
    """
    Infers a crisp subject hook and clean web-search query from Whisper transcript + optional title hint.
    Strictly ignores folder codes/names like 'yt 3', 'yt5', 'New Folder', 'Downloads', 'Clips', etc.
    """
    generic_hints = {
        "new folder", "downloads", "desktop", "videos", "clips", "channel short",
        "manual flow short", "untitled", "shorts", "video", "batch", "test", "draft",
    }
    raw_hint = re.sub(r"[^a-zA-Z0-9\s':,\-!?]", " ", (title_hint or "").strip())
    raw_hint = re.sub(r"\s+", " ", raw_hint).strip()
    low_hint = raw_hint.lower()

    text = re.sub(r"\s+", " ", (script_text or "").strip())
    has_rich_transcript = len(text.split()) >= 5
    looks_like_folder_code = bool(
        re.match(r"^(?:yt|vid|video|part|clip|short|test|folder|batch|draft|scene|file|ep|pt)[\s._-]*\d*$", low_hint)
    )
    is_generic = (not raw_hint) or (low_hint in generic_hints) or looks_like_folder_code or (has_rich_transcript and len(raw_hint) <= 10)

    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    first_line = sentences[0] if sentences else text[:110]

    # Extract named historical entities & 4-digit years from transcript/script for accurate web search
    entities = re.findall(r"\b[A-Z][a-zA-Z]{2,}(?:\s+[A-Z][a-zA-Z]{2,}){0,2}\b", text)
    stop_ent = {"The", "This", "That", "When", "Then", "After", "Before", "Inside", "While", "During", "Because", "However", "In", "On", "At", "By", "Why", "Did", "How", "Yes"}
    uniq_ent: List[str] = []
    for ent in entities:
        if ent.split()[0] in stop_ent:
            ent = " ".join(ent.split()[1:]).strip()
        if len(ent) >= 3 and ent not in uniq_ent:
            uniq_ent.append(ent)
    years = re.findall(r"\b(?:1[0-9]{3}|20[0-2][0-9])\b", text)

    hook = "" if is_generic else raw_hint
    if not hook:
        if "?" in first_line and len(first_line) <= 105:
            # Keep natural question intact without chopping mid-verb
            hook = first_line[:92].rsplit(" ", 1)[0] + "?" if len(first_line) > 84 else first_line
        else:
            clean_first = re.sub(r"^(?:in\s+\d{4},?\s*|one\s+(?:day|night),?\s*)", "", first_line, flags=re.I).strip()
            # Stop cleanly at comma/semicolon clause boundary instead of trailing 'and became'
            clause = re.split(r"[,;—:]", clean_first or first_line)[0].strip()
            c_words = clause.split()
            if 3 <= len(c_words) <= 9:
                hook = clause
            else:
                words = (clean_first or first_line).split()
                hook = " ".join(words[:8]).rstrip(" ,;:-.") if words else "A Shocking Moment in History"
            # Avoid dangling trailing conjunctions/prepositions
            hook = re.sub(r"\s+(?:and|or|but|the|a|an|of|to|in|on|with|for)$", "", hook, flags=re.I).strip()

    stop_search = {
        "that", "this", "with", "from", "they", "were", "have", "been", "into", "when", "what",
        "about", "there", "their", "more", "than", "then", "also", "even", "much", "just", "over",
        "would", "could", "after", "became", "against", "between", "people", "happened", "history",
        "country", "declared", "something", "around", "turned", "started", "every", "inside", "years",
    }
    kw_nouns = [w for w in re.findall(r"\b[a-zA-Z]{4,}\b", text.lower()) if w not in stop_search]
    freq_n: Dict[str, int] = {}
    for w in kw_nouns:
        freq_n[w] = freq_n.get(w, 0) + 1
    top_nouns = [k for k, _ in sorted(freq_n.items(), key=lambda kv: -kv[1])[:4]]

    search_terms = uniq_ent[:3] + [n for n in top_nouns if n not in " ".join(uniq_ent).lower()][:2] + years[:1]
    search_query = " ".join(search_terms).strip() if search_terms else hook
    return hook, search_query


def _make_curiosity_question_title(subject_hook: str, script_text: str, wiki_title: str = "") -> str:
    """
    Builds a real, topic-specific curiosity question title from the story/Wikipedia topic.
    Never appends repetitive generic tails like 'Wait, What Happened Next?'.
    """
    text = re.sub(r"\s+", " ", (script_text or "").strip())
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    years = re.findall(r"\b(?:1[0-9]{3}|20[0-2][0-9])\b", text)
    year_str = f" in {years[0]}" if years else ""

    # 1. If the script/video itself asks a crisp story question (like "Did Britain...", "Why did America..."), use it cleanly!
    for sent in sentences:
        if "?" in sent and 22 <= len(sent) <= 95 and "worth thinking" not in sent.lower():
            q = re.sub(r"\s*#shorts\b", "", sent, flags=re.I).strip()
            q = re.sub(r"\bin the middle of the\s+(?:past\s+)?(\d{4})\b", r"in \1", q, flags=re.I)
            if len(q) > 88:
                q = q[:85].rsplit(" ", 1)[0].rstrip(" ,;:-") + "?"
            return q if len(q) > 82 else f"{q} #Shorts"

    clean_wiki = re.sub(r"\s*\([^)]*\)", "", (wiki_title or "").strip()).strip()
    clean_hook = re.sub(r"\s*#shorts\b", "", (subject_hook or "").strip(), flags=re.I).strip(" .,-:;!?")

    # 2. If Wikipedia identified the exact event (e.g. "Emu War", "Suez Crisis", "Battle of Iwo Jima"):
    if clean_wiki and len(clean_wiki) >= 4:
        low_w = clean_wiki.lower()
        yr_part = f" ({years[0]})" if years and years[0] not in clean_wiki else ""
        if any(k in low_w for k in ("war", "battle", "crisis", "murder", "sinking", "disaster", "siege", "raid")):
            base = f"The {clean_wiki}{yr_part} — Why Did It Really Happen?"
        else:
            base = f"The True Story of {clean_wiki}{yr_part} — How Did It End?"
    elif clean_hook:
        if "?" in (subject_hook or ""):
            base = f"{clean_hook}?"
        else:
            yr_tag = f" ({years[0]})" if years and years[0] not in clean_hook else ""
            cap_hook = clean_hook[0].upper() + clean_hook[1:]
            base = f"{cap_hook}{yr_tag} — How Did History React?"
    else:
        base = "How Did This Forgotten Moment in History Happen?"

    if len(base) > 88:
        base = base[:85].rsplit(" ", 1)[0].rstrip(" ,;:-") + "?"
    return base if len(base) > 82 else f"{base} #Shorts"


def _make_thumbnail_label(wiki_title: str, subject_hook: str, script_text: str) -> str:
    """Returns a short, punchy 2-4 word topic label for the thumbnail (never folder codes or filler)."""
    text = re.sub(r"\s+", " ", (script_text or "").strip())
    years = re.findall(r"\b(?:1[0-9]{3}|20[0-2][0-9])\b", text)
    yr = years[0] if years else ""
    clean_wiki = re.sub(r"\s*\([^)]*\)", "", (wiki_title or "").strip()).strip()
    if clean_wiki and 3 <= len(clean_wiki) <= 22:
        lbl = f"{clean_wiki.upper()} {yr}".strip() if (yr and yr not in clean_wiki) else clean_wiki.upper()
        return lbl[:24]

    # Pick strongest topic words / capitalized names from script
    ents = re.findall(r"\b[A-Z][a-zA-Z]{2,}(?:\s+[A-Z][a-zA-Z]{2,})?\b", text)
    skip = {"Why", "How", "Did", "The", "One", "This", "That", "In", "When", "Instead", "Eventually", "World"}
    good = [e for e in ents if e not in skip]
    if good:
        core = good[0].upper()
        return f"{core} {yr}".strip()[:24] if (yr and yr not in core) else core[:24]
    words = [w.upper() for w in re.findall(r"\b[a-zA-Z]{4,}\b", subject_hook or text)[:3]]
    return (" ".join(words[:2]) + (f" {yr}" if yr else "")).strip()[:24] or "TRUE HISTORY"


def generate_youtube_metadata(
    title_hint: str,
    script_text: str,
    research_notes: str = "",
    fetch_web: bool = True,
) -> Dict[str, Any]:
    clean_hint, search_query = _derive_topic_from_transcript(title_hint, script_text)
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", (script_text or "").strip()) if s.strip()]
    first_line = sentences[0] if sentences else (script_text or "").strip()[:120]
    last_line = sentences[-1] if len(sentences) > 1 else ""

    wiki_title = ""
    web_summary = (research_notes or "").strip()
    if fetch_web and (search_query or first_line):
        wt, ws = _search_wikipedia_topic(search_query or clean_hint or first_line[:60])
        if wt:
            wiki_title = wt
        if ws and not web_summary:
            web_summary = ws

    yt_title = _make_curiosity_question_title(clean_hint, script_text, wiki_title=wiki_title)
    thumb_label = _make_thumbnail_label(wiki_title, clean_hint, script_text)

    words = [w.lower() for w in re.findall(r"\b[a-zA-Z]{4,}\b", f"{script_text} {web_summary}")]
    freq: Dict[str, int] = {}
    stop = {
        "that", "this", "with", "from", "they", "were", "have", "been", "into", "when", "what",
        "about", "there", "their", "more", "than", "then", "also", "even", "much", "just", "over",
        "would", "could", "after", "became", "against", "between", "people", "happened", "history",
    }
    for w in words:
        if w not in stop:
            freq[w] = freq.get(w, 0) + 1
    top_kw = [k for k, _ in sorted(freq.items(), key=lambda kv: -kv[1])[:8]]

    # Optional Gemini upgrade only when real Developer API key (AIza...) is configured
    if GEMINI_API_KEY and GEMINI_API_KEY.startswith("AIza"):
        try:
            from google import genai
            client = genai.Client(api_key=GEMINI_API_KEY)
            prompt = (
                f"Create a viral YouTube Shorts question-style title (under 80 chars, curiosity-gap like 'X happened... Wait, what happened next?') "
                f"and an engaging 3-paragraph description based on this script and web summary.\n"
                f"Hint: {clean_hint}\nWeb Facts: {web_summary[:350]}\nScript: {script_text[:700]}\n"
                f'Return STRICT JSON ONLY: {{"youtube_title":"...","description":"..."}}'
            )
            resp = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt,
                config={"response_mime_type": "application/json", "temperature": 0.6, "max_output_tokens": 400},
            )
            gdata = json.loads((resp.text or "").strip())
            if isinstance(gdata.get("youtube_title"), str) and len(gdata["youtube_title"]) > 8:
                yt_title = gdata["youtube_title"].strip()
            if isinstance(gdata.get("description"), str) and len(gdata["description"]) > 20:
                tags = ["history", "historyshorts", "didyouknow", "retro3d", "timeriddles", "shorts"] + top_kw
                return {"youtube_title": yt_title, "description": gdata["description"].strip(), "tags": tags[:15], "research_notes": web_summary}
        except Exception:
            pass

    mid_summary = " ".join(sentences[1:4]) if len(sentences) > 3 else " ".join(sentences[1:])
    tags = ["history", "historyshorts", "didyouknow", "retro3d", "timeriddles", "shorts"] + top_kw
    desc_parts = [yt_title]
    if first_line:
        desc_parts.extend(["", first_line])
    if mid_summary:
        desc_parts.extend(["", mid_summary])
    if web_summary:
        desc_parts.extend(["", f"Historical Background (Web Research): {web_summary}"])
    if last_line and last_line not in mid_summary and last_line != first_line:
        desc_parts.extend(["", f"Wait — what do you think about what happened here? {last_line}"])
    desc_parts.extend([
        "",
        "Subscribe to Time Riddles for more wild true history stories!",
        "#History #HistoryShorts #DidYouKnow #Retro3D #TimeRiddles #Shorts " + " ".join(f"#{k}" for k in top_kw[:5]),
    ])
    return {
        "topic_hook": wiki_title or clean_hint,
        "thumbnail_label": thumb_label,
        "wiki_title": wiki_title,
        "youtube_title": yt_title,
        "description": "\n".join(desc_parts),
        "tags": tags[:15],
        "research_notes": web_summary,
    }
