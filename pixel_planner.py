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
from typing import Dict, Any, List, Optional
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
    if forced_budget == "ultra_saver":
        return 4
    if forced_budget == "balanced":
        return 6
    if forced_budget == "cinematic":
        return 8
    words = len(spoken_script.split())
    if words <= 75:
        return 4
    if words <= 145:
        return 5
    if words <= 230:
        return 6
    return 8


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

    # Live internet Wikipedia search -> summary fallback (no API key required)
    try:
        query = re.sub(r"[^a-zA-Z0-9\s]", " ", title).strip() or "World history"
        s_url = f"https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch={urllib.parse.quote(query)}&format=json&srlimit=1"
        req = urllib.request.Request(s_url, headers={"User-Agent": "TimeRiddlesStudio/1.0"})
        with urllib.request.urlopen(req, timeout=3.5) as r:
            sd = json.loads(r.read().decode("utf-8"))
        hits = sd.get("query", {}).get("search", [])
        page_title = hits[0]["title"] if hits else query
        sum_url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(page_title.replace(' ', '_'))}"
        req2 = urllib.request.Request(sum_url, headers={"User-Agent": "TimeRiddlesStudio/1.0"})
        with urllib.request.urlopen(req2, timeout=3.5) as r2:
            d = json.loads(r2.read().decode("utf-8"))
            if d.get("extract"):
                return d["extract"][:340]
    except Exception:
        pass
    return ""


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

    # CHARACTER ONLY (ZERO ENVIRONMENT) matching SkinDeep / Counter-Strike retro low-poly 3D style!
    char_sheet_prompt = (
        f"Single retro PS1 / Counter-Strike 1.6 style low-poly 3D animated character design ONLY on a clean solid dark slate studio background "
        f"(NO environment, NO room, NO scenery, ONLY the isolated character). "
        f"Subject: {era['lead_role']}. "
        f"Exact style: chunky faceted low-poly 3D geometric figure, slightly trapezoidal boxy head, crisp low-res retro painted face texture "
        f"with bold black-outlined cartoon eyes, expressive eyebrows, subtle warm pink oval blush on cheeks, simple expressive mouth, "
        f"chunky faceted hair/headwear, rounded blocky shoulders, cylindrical-block arms and chunky hands. "
        f"Full-body standing front-facing and 3/4 view turnaround on dark studio background.{upgrade_boost} Zero text, zero environment."
    )

    flow_clips = []
    for i, b in enumerate(beats):
        cam = _camera_for_beat(i, len(beats), b["spoken_text"])
        prompt = (
            f"{RETRO_3D_STYLE_ANCHOR}. "
            f"Setting: {era['era']}. "
            f"Key Props: {era['props']}. "
            f"Camera & Action: {cam}. Using the exact uploaded retro 3D character, animate them expressively acting out: "
            f"\"{b['spoken_text'][:175]}\" while physically interacting with glowing retro 3D objects in the scene.{upgrade_boost}"
        )
        flow_clips.append({
            "clip_index": i + 1,
            "spoken_text": b["spoken_text"],
            "camera": cam,
            "flow_prompt": prompt,
            "sfx_hint": era["sfx_mood"],
        })

    seo = generate_youtube_metadata(title, spoken_script)
    return {
        "title": title,
        "spoken_script": spoken_script,
        "era_summary": era["era"],
        "research_notes": "",
        "character_sheet_prompt": char_sheet_prompt,
        "clips": flow_clips,
        "attempt": attempt,
        "estimated_flow_credits": len(flow_clips) * 24,  # 9:16 1x Video on Flow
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
    tags = ["history", "retro3d", "lowpoly", "animatedhistory", "timeriddles", "shorts"] + top_kw
    desc_parts = [f"{clean_hint}", "", first_line]
    if mid_summary:
        desc_parts.extend(["", mid_summary])
    if last_line and last_line not in mid_summary and last_line != first_line:
        desc_parts.extend(["", f"What do you think? {last_line}"])
    desc_parts.extend([
        "",
        "Retro 3D Animated History by Time Riddles.",
        "#History #Retro3D #LowPoly #AnimatedHistory #TimeRiddles #Shorts #" + " #".join(top_kw[:5]),
    ])
    return {
        "youtube_title": yt_title,
        "description": "\n".join(desc_parts),
        "tags": tags[:15],
    }
