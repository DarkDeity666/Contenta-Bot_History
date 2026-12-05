"""
Time Riddles | Retro Pixel-Art Flow.google.com Shorts Studio
Workflow: Script -> Low-Token Pixel Plan & Character Sheet -> Human-Cadence Audio & Whisper Sync
-> flow.google.com Persistent Login & Credit-Saving Clips -> Auto-Edit -> Today-Only YouTube Upload (Max 5/day)
"""

import asyncio
import hashlib
import json
import os
import re
from datetime import date
from pathlib import Path
from typing import Any, Dict, List
from aiohttp import web

from config import (
    BASE_DIR,
    JOBS_DIR,
    MAX_SHORTS_PER_DAY,
    OUTPUT_DIR,
    STUDIO_PORT,
    YOUTUBE_CLIENT_SECRET_FILE,
)
import flow_bot
import human_audio
import pixel_planner
import pixel_sheet_gen
import video_editor
import youtube_uploader

WEB_DIR = BASE_DIR / "web"
TODAY_BATCH_FILE = OUTPUT_DIR / "today_batch.json"

active_oauth_flows: Dict[str, Any] = {}


def _today_str() -> str:
    return date.today().isoformat()


def _load_batch() -> List[Dict[str, Any]]:
    if TODAY_BATCH_FILE.exists():
        try:
            return json.loads(TODAY_BATCH_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return []


def _save_batch(items: List[Dict[str, Any]]):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    TODAY_BATCH_FILE.write_text(json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8")


def _today_items() -> List[Dict[str, Any]]:
    t = _today_str()
    return [it for it in _load_batch() if it.get("batch_date") == t]


def _make_job_id(title: str, script: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", (title or "history").lower()).strip("_")[:32] or "history"
    h = hashlib.md5(script.encode("utf-8")).hexdigest()[:6]
    return f"{slug}_{h}"


def get_redirect_uri(request) -> str:
    return f"http://{request.host}/"


async def process_oauth_code(code: str, redirect_uri: str) -> bool:
    flow = active_oauth_flows.get(redirect_uri)
    if flow:
        try:
            flow.fetch_token(code=code)
            creds = flow.credentials
            if creds and creds.valid:
                with open(youtube_uploader.TOKEN_FILE, "w", encoding="utf-8") as token:
                    token.write(creds.to_json())
                return True
        except Exception as e:
            print(f"[!] Active flow token fetch failed: {e}")

    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(
        None, lambda: youtube_uploader.exchange_code_for_token(code, redirect_uri=redirect_uri)
    )


async def handle_index(request):
    code = request.query.get("code")
    if code:
        ok = await process_oauth_code(code, get_redirect_uri(request))
        raise web.HTTPFound("/?auth=success#tab-upload" if ok else "/?auth=error#tab-upload")
    resp = web.FileResponse(WEB_DIR / "index.html")
    resp.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    return resp


async def handle_oauth_callback(request):
    code = request.query.get("code")
    if code:
        ok = await process_oauth_code(code, f"http://{request.host}/oauth2callback")
        raise web.HTTPFound("/?auth=success#tab-upload" if ok else "/?auth=error#tab-upload")
    raise web.HTTPFound("/?auth=error#tab-upload")


async def handle_styles(request):
    resp = web.FileResponse(WEB_DIR / "styles.css")
    resp.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    return resp


async def handle_app_js(request):
    resp = web.FileResponse(WEB_DIR / "app.js")
    resp.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    return resp


async def handle_media(request):
    rel = request.match_info.get("filepath", "")
    target = (OUTPUT_DIR / rel).resolve()
    if not str(target).startswith(str(OUTPUT_DIR.resolve())) or not target.exists() or not target.is_file():
        raise web.HTTPNotFound(text="Media file not found")
    return web.FileResponse(target)


# ---------------- Flow.google.com Endpoints ----------------

async def api_flow_accounts(request):
    return web.json_response({"accounts": flow_bot.list_flow_accounts()})


async def api_flow_login(request):
    data = await request.json()
    acc = data.get("account") or "test"
    tier = data.get("tier") or ("main" if "main" in acc.lower() or "pro" in acc.lower() else "test")
    res = await flow_bot.ensure_flow_login_window(account_name=acc, tier=tier)
    return web.json_response(res)


async def api_flow_status(request):
    acc = request.query.get("account") or "test"
    st = await flow_bot.inspect_flow_status(account_name=acc)
    return web.json_response(st)


# ---------------- Script -> Pixel Plan + Character Sheet ----------------

async def api_prepare_sheet(request):
    try:
        data = await request.json()
        raw_script = (data.get("script_text") or "").strip()
        title_override = (data.get("title") or "").strip()
        flow_account = data.get("flow_account") or "test"
        attempt = int(data.get("attempt") or 1)
        enhance_note = (data.get("enhance_note") or "").strip()
        clip_budget = data.get("clip_budget") or None
        use_gemini = bool(data.get("use_gemini", True))
        use_flow_sheet = bool(data.get("use_flow_sheet", True))
        if not raw_script:
            return web.json_response({"success": False, "error": "Please paste your history voiceover script."})

        parts = pixel_planner.extract_script_parts(raw_script, title_override=title_override)
        sid = _make_job_id(parts["title"], parts["spoken_script"])
        job_dir = JOBS_DIR / sid
        job_dir.mkdir(parents=True, exist_ok=True)

        loop = asyncio.get_event_loop()
        plan = await loop.run_in_executor(
            None,
            lambda: pixel_planner.plan_pixel_video(
                parts["title"], raw_script, clip_budget=clip_budget, use_gemini=use_gemini, attempt=attempt, enhance_note=enhance_note
            ),
        )
        sheet_path = str(job_dir / "character_sheet.png")
        sheet_engine = None
        if use_flow_sheet:
            flow_res = await flow_bot.generate_character_via_flow(
                character_prompt=plan["character_sheet_prompt"],
                out_path=sheet_path,
                account_name=flow_account,
            )
            if flow_res.get("success"):
                sheet_engine = flow_res.get("engine", "flow-nano-banana-2.1")
            else:
                return web.json_response({
                    "success": False,
                    "flow_status": flow_res.get("status"),
                    "error": flow_res.get("error") or "Please click '🔐 Login Flow' and sign into flow.google.com first so Nano Banana 2.1 can design your character (0 credits).",
                })
        else:
            _, sheet_engine = await loop.run_in_executor(
                None, lambda: pixel_sheet_gen.generate_character_sheet(plan["character_sheet_prompt"], sheet_path)
            )

        plan["script_id"] = sid
        plan["script_text"] = plan["spoken_script"]
        plan["sheet_engine"] = sheet_engine
        (job_dir / "plan.json").write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8")

        return web.json_response({
            "success": True,
            "script_id": sid,
            "attempt": attempt,
            "plan": plan,
            "sheet_url": f"/media/jobs/{sid}/character_sheet.png?t={os.path.getmtime(sheet_path)}",
            "quota": {"used": len(_today_items()), "max": MAX_SHORTS_PER_DAY},
        })
    except Exception as e:
        return web.json_response({"success": False, "error": str(e)})


# ---------------- Full Production Pipeline ----------------

async def api_run_pipeline(request):
    try:
        data = await request.json()
        raw_script = (data.get("script_text") or "").strip()
        title_override = (data.get("title") or "").strip()
        voice_preset = data.get("voice_preset") or "edge_andrew"
        clip_budget = data.get("clip_budget") or None
        flow_account = data.get("flow_account") or "test"
        mode = data.get("mode") or "flow"  # "flow" | "local_preview"
        use_gemini = bool(data.get("use_gemini", True))
        enhance_attempt = int(data.get("enhance_attempt") or 1)
        force_regen_clips = bool(data.get("force_regen_clips", False))
        enhance_note = (data.get("enhance_note") or "").strip()

        if not raw_script:
            return web.json_response({"success": False, "error": "Please paste your history script first."})

        parts = pixel_planner.extract_script_parts(raw_script, title_override=title_override)
        title = parts["title"]
        spoken_script = parts["spoken_script"]

        today_list = _today_items()
        sid = _make_job_id(title, spoken_script)
        already_today = any(x.get("script_id") == sid for x in today_list)
        if not already_today and len(today_list) >= MAX_SHORTS_PER_DAY:
            return web.json_response({
                "success": False,
                "error": f"Daily limit reached ({MAX_SHORTS_PER_DAY}/{MAX_SHORTS_PER_DAY} shorts today) to protect Flow credits.",
            })

        job_dir = JOBS_DIR / sid
        clips_dir = job_dir / "clips"
        job_dir.mkdir(parents=True, exist_ok=True)
        clips_dir.mkdir(parents=True, exist_ok=True)

        loop = asyncio.get_event_loop()

        # 1. Reuse liked sheet & plan if available, OR upgrade plan when regenerating enhanced video
        plan_file = job_dir / "plan.json"
        sheet_file = job_dir / "character_sheet.png"
        if plan_file.exists() and sheet_file.exists() and not force_regen_clips:
            plan = json.loads(plan_file.read_text(encoding="utf-8"))
        else:
            plan = await loop.run_in_executor(
                None,
                lambda: pixel_planner.plan_pixel_video(
                    title, raw_script, clip_budget=clip_budget, use_gemini=use_gemini,
                    attempt=enhance_attempt, enhance_note=enhance_note,
                ),
            )
            if not sheet_file.exists():
                await loop.run_in_executor(
                    None, lambda: pixel_sheet_gen.generate_character_sheet(plan["character_sheet_prompt"], str(sheet_file))
                )
            plan["script_id"] = sid
            plan["script_text"] = plan["spoken_script"]
            plan_file.write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8")

        if force_regen_clips:
            for old_clip in clips_dir.glob("clip_*.mp4"):
                try:
                    old_clip.unlink()
                except OSError:
                    pass

        # 2. Single Best Human-Cadence Narration + Whisper Sync + SFX Mix (-14.5 LUFS)
        voice_wav = str(job_dir / "voice.wav")
        mix_wav = str(job_dir / "mix.wav")
        duration, _ = await loop.run_in_executor(
            None, lambda: human_audio.synthesize_human_voice(spoken_script, voice_wav, voice_preset=voice_preset)
        )
        words = await loop.run_in_executor(
            None, lambda: human_audio.align_whisper_words(voice_wav, spoken_script)
        )
        human_audio.release_audio_models()
        beat_spans = human_audio.compute_clip_spans(plan["clips"], words, duration)
        is_dark = any(w in spoken_script.lower() for w in ("killed", "war", "died", "terror", "sank", "witch", "brutal", "assassination", "atomic"))
        await loop.run_in_executor(
            None, lambda: human_audio.build_soundtrack_and_mix(voice_wav, words, beat_spans, duration, mix_wav, is_dark=is_dark)
        )

        # 3. Generate clips on flow.google.com
        flow_status_msg = "local_preview"
        if mode == "flow":
            flow_res = await flow_bot.generate_clips_via_flow(
                clips=plan["clips"],
                sheet_path=str(sheet_file),
                clips_dir=str(clips_dir),
                account_name=flow_account,
                credit_mode="saver",
            )
            if not flow_res.get("success"):
                return web.json_response({
                    "success": False,
                    "flow_status": flow_res.get("status"),
                    "error": flow_res.get("error"),
                    "partial_clips": len(flow_res.get("downloaded", [])),
                })
            flow_status_msg = f"flow ({len(flow_res.get('downloaded', []))} clips)"

        # 4. Seamless audio-synced FFmpeg edit + kinetic captions
        final_name = f"pixel_short_{sid}.mp4"
        final_mp4 = str(OUTPUT_DIR / final_name)
        edit_info = await loop.run_in_executor(
            None,
            lambda: video_editor.assemble_final_short(
                clips_dir=str(clips_dir),
                sheet_path=str(sheet_file),
                plan=plan,
                beat_spans=beat_spans,
                words=words,
                mix_wav=mix_wav,
                out_mp4=final_mp4,
                allow_preview_fallback=(mode != "flow"),
            ),
        )

        # 5. Register cleanly in Today's Batch
        seo = plan.get("seo") or pixel_planner.generate_youtube_metadata(title, spoken_script)
        all_items = [it for it in _load_batch() if it.get("script_id") != sid]
        entry = {
            "script_id": sid,
            "title": plan["title"],
            "youtube_title": seo["youtube_title"],
            "description": seo["description"],
            "tags": seo["tags"],
            "video_filename": final_name,
            "duration": round(duration, 2),
            "size_mb": edit_info["size_mb"],
            "used_flow_clips": edit_info["used_flow_clips"],
            "total_clips": edit_info["total_clips"],
            "flow_mode": flow_status_msg,
            "llm_tokens_used": plan.get("llm_tokens_used", 0),
            "estimated_flow_credits": 0 if mode != "flow" else plan.get("estimated_flow_credits", 60),
            "batch_date": _today_str(),
        }
        all_items.insert(0, entry)
        _save_batch(all_items)

        return web.json_response({
            "success": True,
            "entry": entry,
            "video_url": f"/media/{final_name}?t={os.path.getmtime(final_mp4)}",
            "sheet_url": f"/media/jobs/{sid}/character_sheet.png",
            "quota": {"used": len(_today_items()), "max": MAX_SHORTS_PER_DAY},
        })
    except Exception as e:
        return web.json_response({"success": False, "error": str(e)})


# ---------------- Vault & YouTube Publishing ----------------

async def api_get_videos(request):
    scope = (request.query.get("scope") or "today").lower()
    today_date = _today_str()
    all_items = _load_batch()

    if scope == "archive":
        items = [it for it in all_items if it.get("batch_date") != today_date]
    else:
        items = [it for it in all_items if it.get("batch_date") == today_date]

    videos = []
    for idx, it in enumerate(items):
        fn = it.get("video_filename", "")
        fpath = OUTPUT_DIR / fn
        if not fn or not fpath.exists():
            continue
        videos.append({
            **it,
            "index": idx + 1,
            "url": f"/media/{fn}",
            "sheet_url": f"/media/jobs/{it.get('script_id')}/character_sheet.png",
            "size_mb": round(fpath.stat().st_size / (1024 * 1024), 2),
        })

    return web.json_response({
        "videos": videos,
        "scope": scope,
        "quota": {"used": len(_today_items()), "max": MAX_SHORTS_PER_DAY},
    })


async def api_youtube_status(request):
    secret_path = Path(YOUTUBE_CLIENT_SECRET_FILE)
    token_path = BASE_DIR / "youtube_token.json"
    is_authenticated = False
    channel_info = None

    if token_path.exists():
        loop = asyncio.get_event_loop()
        try:
            detailed = await asyncio.wait_for(loop.run_in_executor(None, youtube_uploader.get_channel_details), timeout=4.0)
            if detailed:
                is_authenticated = True
                channel_info = detailed
        except Exception:
            pass

    return web.json_response({
        "has_secret": secret_path.exists(),
        "authenticated": is_authenticated,
        "channel": channel_info,
    })


async def api_youtube_save_secret(request):
    try:
        secret_data = await request.json()
        Path(YOUTUBE_CLIENT_SECRET_FILE).write_text(json.dumps(secret_data, indent=2), encoding="utf-8")
        return web.json_response({"success": True})
    except Exception as e:
        return web.json_response({"success": False, "error": str(e)}, status=400)


async def api_youtube_auth(request):
    secret_path = Path(YOUTUBE_CLIENT_SECRET_FILE)
    if not secret_path.exists():
        return web.json_response({"success": False, "error": "client_secret.json not found."})
    try:
        from google_auth_oauthlib.flow import InstalledAppFlow
        redirect_uri = get_redirect_uri(request)
        flow = InstalledAppFlow.from_client_secrets_file(
            YOUTUBE_CLIENT_SECRET_FILE, youtube_uploader.SCOPES, redirect_uri=redirect_uri
        )
        auth_url, _ = flow.authorization_url(prompt="select_account consent", access_type="offline")
        active_oauth_flows[redirect_uri] = flow
        return web.json_response({"success": True, "auth_url": auth_url})
    except Exception as e:
        return web.json_response({"success": False, "error": str(e)})


async def api_youtube_logout(request):
    try:
        token_path = Path(youtube_uploader.TOKEN_FILE)
        if token_path.exists():
            token_path.unlink()
        return web.json_response({"success": True})
    except Exception as e:
        return web.json_response({"success": False, "error": str(e)})


async def api_upload_execute(request):
    try:
        data = await request.json()
        video_filename = data.get("video_filename", "")
        video_path = OUTPUT_DIR / video_filename
        if not video_filename or not video_path.exists():
            return web.json_response({"success": False, "error": f"Video not found: {video_filename}"}, status=404)

        loop = asyncio.get_event_loop()
        res_dict = await loop.run_in_executor(
            None,
            lambda: youtube_uploader.upload_short_to_youtube(
                video_path=str(video_path),
                title=data.get("title", ""),
                description=data.get("description", ""),
                tags=data.get("tags", []),
                privacy_status=data.get("privacy", "public"),
            ),
        )
        if res_dict.get("success"):
            vid = res_dict.get("video_id")
            items = _load_batch()
            for it in items:
                if it.get("video_filename") == video_filename:
                    it["uploaded_video_id"] = vid
            _save_batch(items)
            return web.json_response({"success": True, "video_id": vid, "video_url": f"https://youtube.com/shorts/{vid}"})
        return web.json_response({"success": False, "error": res_dict.get("error", "Upload failed")}, status=400)
    except Exception as e:
        return web.json_response({"success": False, "error": str(e)}, status=500)


def create_app():
    app = web.Application()
    app.router.add_get("/", handle_index)
    app.router.add_get("/oauth2callback", handle_oauth_callback)
    app.router.add_get("/styles.css", handle_styles)
    app.router.add_get("/app.js", handle_app_js)
    app.router.add_get("/media/{filepath:.*}", handle_media)

    app.router.add_get("/api/flow/accounts", api_flow_accounts)
    app.router.add_post("/api/flow/login", api_flow_login)
    app.router.add_get("/api/flow/status", api_flow_status)

    app.router.add_post("/api/studio/prepare-sheet", api_prepare_sheet)
    app.router.add_post("/api/studio/render-script", api_run_pipeline)

    app.router.add_get("/api/videos", api_get_videos)
    app.router.add_get("/api/youtube/status", api_youtube_status)
    app.router.add_post("/api/youtube/save-secret", api_youtube_save_secret)
    app.router.add_post("/api/youtube/auth", api_youtube_auth)
    app.router.add_post("/api/youtube/logout", api_youtube_logout)
    app.router.add_post("/api/upload/execute", api_upload_execute)
    return app


if __name__ == "__main__":
    import sys
    port = int(sys.argv[1]) if len(sys.argv) > 1 else STUDIO_PORT
    print(f"[*] Time Riddles Retro Pixel Flow Studio running at http://localhost:{port}", flush=True)
    web.run_app(create_app(), host="127.0.0.1", port=port)
