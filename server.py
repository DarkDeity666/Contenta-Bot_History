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
import shutil
from datetime import date
from pathlib import Path
from typing import Any, Dict, List
import aiohttp
from aiohttp import web
from PIL import Image

from config import (
    ASSETS_DIR,
    BASE_DIR,
    FLOW_SERVER_URL,
    JOBS_DIR,
    MAX_SHORTS_PER_DAY,
    OUTPUT_DIR,
    STUDIO_PORT,
    YOUTUBE_CLIENT_SECRET_FILE,
    YOUTUBE_SERVER_URL,
)
import flow_bot
import human_audio
import pixel_planner
import pixel_sheet_gen
import thumbnail_gen
import video_editor
import youtube_uploader

WEB_DIR = BASE_DIR / "web"
TODAY_BATCH_FILE = OUTPUT_DIR / "today_batch.json"
CHANNEL_LOGO_FILE = ASSETS_DIR / "channel_logo.png"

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


async def _call_service(base_url: str, path: str, method: str = "GET", json_data: Any = None, timeout: float = 15.0):
    """Calls a sibling microservice (flow_server :54881 or youtube_server :54882); returns None if offline."""
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=timeout)) as sess:
            if method == "POST":
                async with sess.post(f"{base_url}{path}", json=json_data or {}) as r:
                    return await r.json()
            async with sess.get(f"{base_url}{path}") as r:
                return await r.json()
    except Exception:
        return None


async def api_servers_health(request):
    flow_h, yt_h = await asyncio.gather(
        _call_service(FLOW_SERVER_URL, "/health", timeout=2.0),
        _call_service(YOUTUBE_SERVER_URL, "/health", timeout=2.0),
    )
    return web.json_response({
        "editor": {"ok": True, "port": STUDIO_PORT},
        "flow": flow_h or {"ok": False, "port": 54881},
        "youtube": yt_h or {"ok": False, "port": 54882},
    })


# ---------------- Flow.google.com Endpoints (Proxied to Flow Server :54881) ----------------

async def api_flow_accounts(request):
    res = await _call_service(FLOW_SERVER_URL, "/api/accounts", timeout=3.0)
    return web.json_response(res if res is not None else {"accounts": flow_bot.list_flow_accounts()})


async def api_flow_login(request):
    data = await request.json()
    res = await _call_service(FLOW_SERVER_URL, "/api/login", method="POST", json_data=data, timeout=15.0)
    if res is not None:
        return web.json_response(res)
    acc = data.get("account") or "test"
    tier = data.get("tier") or ("main" if "main" in acc.lower() or "pro" in acc.lower() else "test")
    return web.json_response(await flow_bot.ensure_flow_login_window(account_name=acc, tier=tier))


async def api_flow_status(request):
    acc = request.query.get("account") or "test"
    res = await _call_service(FLOW_SERVER_URL, f"/api/status?account={acc}", timeout=6.0)
    return web.json_response(res if res is not None else await flow_bot.inspect_flow_status(account_name=acc))


# ---------------- Script -> Pixel Plan + Character Sheet ----------------

async def api_prepare_sheet(request):
    try:
        data = await request.json()
        raw_script = (data.get("script_text") or "").strip()
        title_override = (data.get("title") or "").strip()
        attempt = int(data.get("attempt") or 1)
        enhance_note = (data.get("enhance_note") or "").strip()
        clip_budget = data.get("clip_budget") or None
        use_gemini = bool(data.get("use_gemini", True))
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
        plan["script_id"] = sid
        plan["script_text"] = plan["spoken_script"]
        plan["sheet_engine"] = "locked-character-brief"
        (job_dir / "plan.json").write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8")

        return web.json_response({
            "success": True,
            "script_id": sid,
            "attempt": attempt,
            "plan": plan,
            "quota": {"used": len(_today_items()), "max": MAX_SHORTS_PER_DAY},
        })
    except Exception as e:
        return web.json_response({"success": False, "error": str(e)})


async def api_prefill_flow(request):
    data = await request.json()
    acc = data.get("flow_account") or "test"
    mode = data.get("mode") or "image"
    prompt = data.get("prompt") or ""
    sid = data.get("script_id") or ""
    sheet_path = str(JOBS_DIR / sid / "character_sheet.png") if sid else ""
    payload = {"account": acc, "mode": mode, "prompt": prompt, "sheet_path": sheet_path}
    res = await _call_service(FLOW_SERVER_URL, "/api/prefill", method="POST", json_data=payload, timeout=20.0)
    if res is None:
        res = await flow_bot.prefill_prompt_in_flow(prompt_text=prompt, mode=mode, account_name=acc, sheet_path=sheet_path)
    return web.json_response(res)


async def api_pull_from_flow(request):
    """Pulls generated character image or all generated scene clips directly from Flow Server / open Edge tab."""
    data = await request.json()
    kind = data.get("kind") or "character"
    acc = data.get("flow_account") or "test"
    sid = data.get("script_id") or ""
    if not sid:
        return web.json_response({"success": False, "error": "Missing script_id"}, status=400)
    job_dir = JOBS_DIR / sid
    job_dir.mkdir(parents=True, exist_ok=True)
    if kind == "character":
        out_path = str(job_dir / "character_sheet.png")
        res = await _call_service(FLOW_SERVER_URL, "/api/pull-character", method="POST", json_data={"account": acc, "out_path": out_path}, timeout=20.0)
        if res is None:
            res = await flow_bot.pull_latest_image_from_flow(out_path=out_path, account_name=acc)
        if res.get("success"):
            plan_f = job_dir / "plan.json"
            plan = json.loads(plan_f.read_text(encoding="utf-8")) if plan_f.exists() else {}
            plan["sheet_engine"] = res.get("engine", "flow-pulled")
            plan_f.write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8")
            return web.json_response({
                "success": True,
                "script_id": sid,
                "plan": plan,
                "sheet_url": f"/media/jobs/{sid}/character_sheet.png?t={os.path.getmtime(out_path)}",
            })
        return web.json_response(res)

    clips_dir = str(job_dir / "clips")
    res = await _call_service(FLOW_SERVER_URL, "/api/pull-clips", method="POST", json_data={"account": acc, "clips_dir": clips_dir, "max_clips": 12}, timeout=120.0)
    if res is None:
        res = await flow_bot.pull_videos_from_flow(clips_dir=clips_dir, max_clips=12, account_name=acc)
    return web.json_response({"success": bool(res.get("success")), "downloaded": len(res.get("downloaded", [])), "error": res.get("error")})


def _register_batch_entry(
    sid: str,
    title: str,
    spoken_script: str,
    plan: Dict[str, Any],
    final_name: str,
    final_mp4: str,
    duration: float,
    edit_info: Dict[str, Any],
    flow_status_msg: str,
    estimated_credits: int,
    thumbnail_filename: str = "",
) -> Dict[str, Any]:
    """Saves/updates the Short metadata + paired thumbnail in today_batch.json."""
    seo = plan.get("seo") or pixel_planner.generate_youtube_metadata(title, spoken_script)
    all_items = [it for it in _load_batch() if it.get("script_id") != sid]
    thumb_path = OUTPUT_DIR / thumbnail_filename if thumbnail_filename else None
    thumb_url = f"/media/{thumbnail_filename}?t={os.path.getmtime(thumb_path)}" if (thumb_path and thumb_path.exists()) else ""
    entry = {
        "script_id": sid,
        "title": plan.get("title") or title,
        "youtube_title": seo["youtube_title"],
        "thumbnail_label": plan.get("thumbnail_label") or seo.get("thumbnail_label", ""),
        "description": seo["description"],
        "tags": seo["tags"],
        "video_filename": final_name,
        "thumbnail_filename": thumbnail_filename,
        "thumbnail_url": thumb_url,
        "transcript_text": edit_info.get("transcript_text") or spoken_script,
        "duration": round(duration, 2),
        "size_mb": edit_info["size_mb"],
        "used_flow_clips": edit_info["used_flow_clips"],
        "total_clips": edit_info["total_clips"],
        "flow_mode": flow_status_msg,
        "llm_tokens_used": plan.get("llm_tokens_used", 0),
        "estimated_flow_credits": estimated_credits,
        "batch_date": _today_str(),
    }
    all_items.insert(0, entry)
    _save_batch(all_items)
    return {
        "success": True,
        "entry": entry,
        "video_url": f"/media/{final_name}?t={os.path.getmtime(final_mp4)}",
        "thumbnail_url": thumb_url,
        "sheet_url": f"/media/jobs/{sid}/character_sheet.png",
        "quota": {"used": len(_today_items()), "max": MAX_SHORTS_PER_DAY},
    }


async def _merge_flow_clips_to_short(
    loop,
    sid: str,
    title: str,
    spoken_script: str,
    plan: Dict[str, Any],
    clips_dir: Path,
    flow_status_msg: str,
    estimated_credits: int,
    cover_logo: bool = True,
    logo_position: str = "bottom_right",
    logo_size: int = 210,
    logo_margin_x: int = 67,
    logo_margin_y: int = 86,
    logo_shape: str = "clean",
) -> Dict[str, Any]:
    """Merges downloaded/uploaded Flow MP4 clips with native audio + optional channel logo cover + Whisper captions."""
    final_name = f"pixel_short_{sid}.mp4"
    final_mp4 = str(OUTPUT_DIR / final_name)
    logo_path = str(CHANNEL_LOGO_FILE) if (cover_logo and CHANNEL_LOGO_FILE.exists()) else None

    def _align_and_clean(wav_p: str, txt: str):
        try:
            return human_audio.align_whisper_words(wav_p, txt)
        finally:
            human_audio.release_audio_models()

    edit_info = await loop.run_in_executor(
        None,
        lambda: video_editor.assemble_flow_clips_with_native_audio(
            clips_dir=str(clips_dir),
            spoken_script=spoken_script,
            out_mp4=final_mp4,
            align_fn=_align_and_clean,
            logo_path=logo_path,
            logo_position=logo_position,
            logo_size=logo_size,
            logo_margin_x=logo_margin_x,
            logo_margin_y=logo_margin_y,
            logo_shape=logo_shape,
        ),
    )
    # Always craft web-researched question title + description from script or Whisper transcript
    # Never let a bare folder label like 'yt3' override spoken transcript when script was left blank!
    effective_script = spoken_script or edit_info.get("transcript_text", "") or title
    effective_hint = title if spoken_script else (title if not re.match(r"^(?:yt|vid|video|part|clip|short|test|folder|batch)[\s._-]*\d*$", title, re.I) else "")
    seo = await loop.run_in_executor(
        None,
        lambda: pixel_planner.generate_youtube_metadata(
            effective_hint,
            effective_script,
            research_notes=plan.get("research_notes", ""),
            fetch_web=True,
        ),
    )
    resolved_title = seo.get("topic_hook") or title
    plan["title"] = resolved_title
    plan["seo"] = seo
    if seo.get("research_notes"):
        plan["research_notes"] = seo["research_notes"]

    # Local vision analyzer picks sharpest dramatic frame from CLEAN un-captioned video + adds Channel Logo cover
    thumb_name = f"pixel_short_{sid}_thumb.jpg"
    thumb_jpg = str(OUTPUT_DIR / thumb_name)
    thumb_src = edit_info.get("clean_thumb_source") or final_mp4
    if not os.path.exists(thumb_src):
        thumb_src = final_mp4
    thumb_headline = seo.get("thumbnail_label") or seo.get("topic_hook") or seo["youtube_title"]
    try:
        await loop.run_in_executor(
            None,
            lambda: thumbnail_gen.generate_thumbnail_from_video(
                thumb_src,
                thumb_jpg,
                headline=thumb_headline,
                variant=0,
                badge_png=edit_info.get("badge_png", ""),
                logo_position=edit_info.get("logo_position", logo_position),
                logo_margin_x=edit_info.get("logo_margin_x", logo_margin_x),
                logo_margin_y=edit_info.get("logo_margin_y", logo_margin_y),
            ),
        )
    except Exception as te:
        print(f"[!] Local thumbnail generation warning: {te}")
        thumb_name = ""

    plan["thumbnail_label"] = thumb_headline

    clip_count = len(plan.get("clips") or []) or int(edit_info.get("total_clips") or 1)
    duration = float(edit_info.get("duration") or (clip_count * 10.0))
    payload = _register_batch_entry(
        sid=sid,
        title=resolved_title,
        spoken_script=effective_script,
        plan=plan,
        final_name=final_name,
        final_mp4=final_mp4,
        duration=duration,
        edit_info=edit_info,
        flow_status_msg=flow_status_msg,
        estimated_credits=estimated_credits,
        thumbnail_filename=thumb_name,
    )
    payload["ordered_files"] = edit_info.get("ordered_files", [])
    payload["logo_applied"] = bool(logo_path and logo_position != "none")
    return payload


def _save_channel_logo_bytes(img_bytes: bytes) -> str:
    """Validates and converts uploaded logo image into assets/channel_logo.png (RGBA PNG)."""
    import io
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    with Image.open(io.BytesIO(img_bytes)) as im:
        im.convert("RGBA").save(CHANNEL_LOGO_FILE, "PNG")
    return str(CHANNEL_LOGO_FILE)


async def api_get_channel_logo(request):
    has_logo = CHANNEL_LOGO_FILE.exists()
    logo_url = f"/api/studio/channel-logo/image?t={int(CHANNEL_LOGO_FILE.stat().st_mtime)}" if has_logo else ""
    return web.json_response({"has_logo": has_logo, "logo_url": logo_url})


async def api_serve_channel_logo_image(request):
    if not CHANNEL_LOGO_FILE.exists():
        return web.Response(status=404, text="Channel logo not set")
    return web.FileResponse(CHANNEL_LOGO_FILE, headers={"Cache-Control": "no-store"})


async def api_upload_channel_logo(request):
    try:
        reader = await request.multipart()
        logo_bytes = None
        while True:
            field = await reader.next()
            if field is None:
                break
            if field.name in ("logo", "file") or field.filename:
                buf = bytearray()
                while True:
                    chunk = await field.read_chunk(size=512 * 1024)
                    if not chunk:
                        break
                    buf.extend(chunk)
                if buf:
                    logo_bytes = bytes(buf)
                    break
        if not logo_bytes:
            return web.json_response({"success": False, "error": "Please select an image file (PNG/JPG/WEBP)."}, status=400)
        _save_channel_logo_bytes(logo_bytes)
        logo_url = f"/api/studio/channel-logo/image?t={int(CHANNEL_LOGO_FILE.stat().st_mtime)}"
        return web.json_response({"success": True, "has_logo": True, "logo_url": logo_url})
    except Exception as e:
        return web.json_response({"success": False, "error": f"Invalid logo image: {e}"}, status=400)


def _prepare_manual_merge_job(raw_script: str, title_override: str, custom_brief: str, fallback_title: str) -> Dict[str, Any]:
    """Resolves sid, job_dir, clean clips_dir, and plan.json for manual file/folder merges."""
    if raw_script:
        parts = pixel_planner.extract_script_parts(raw_script, title_override=title_override)
        title = parts["title"]
        spoken_script = parts["spoken_script"]
    else:
        title = title_override or fallback_title
        spoken_script = ""

    base_sid = _make_job_id(title, spoken_script or title)
    sid = base_sid
    existing_by_sid = {it.get("script_id"): it for it in _load_batch()}
    if sid in existing_by_sid and existing_by_sid[sid].get("uploaded_video_id"):
        sid = f"{base_sid}_{os.urandom(2).hex()}"
    job_dir = JOBS_DIR / sid
    clips_dir = job_dir / "clips"
    job_dir.mkdir(parents=True, exist_ok=True)
    clips_dir.mkdir(parents=True, exist_ok=True)

    for old_clip in clips_dir.iterdir():
        if old_clip.is_file() and old_clip.suffix.lower() in (".mp4", ".mov", ".mkv", ".webm"):
            try:
                old_clip.unlink()
            except OSError:
                pass

    return {
        "sid": sid,
        "title": title,
        "spoken_script": spoken_script,
        "job_dir": job_dir,
        "clips_dir": clips_dir,
    }


async def _finalize_plan_and_merge(
    ctx: Dict[str, Any],
    raw_script: str,
    custom_brief: str,
    clip_count: int,
    source_label: str,
    watermark_opts: Dict[str, Any],
) -> Dict[str, Any]:
    loop = asyncio.get_event_loop()
    job_dir = ctx["job_dir"]
    title = ctx["title"]
    spoken_script = ctx["spoken_script"]
    sid = ctx["sid"]
    plan_file = job_dir / "plan.json"

    if plan_file.exists():
        plan = json.loads(plan_file.read_text(encoding="utf-8"))
    elif raw_script:
        plan = await loop.run_in_executor(
            None, lambda: pixel_planner.plan_pixel_video(title, raw_script, use_gemini=False)
        )
    else:
        seo = pixel_planner.generate_youtube_metadata(title, spoken_script or title)
        plan = {"title": title, "spoken_script": spoken_script, "clips": [], "seo": seo}

    if custom_brief and plan.get("clips"):
        plan["master_brief"] = custom_brief
        plan["clips"] = pixel_planner.apply_master_brief(plan["clips"], custom_brief)
    plan["script_id"] = sid
    plan["script_text"] = spoken_script
    plan_file.write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8")

    return await _merge_flow_clips_to_short(
        loop=loop,
        sid=sid,
        title=title,
        spoken_script=spoken_script,
        plan=plan,
        clips_dir=ctx["clips_dir"],
        flow_status_msg=f"{source_label} ({clip_count}x parts, logo overlay)",
        estimated_credits=clip_count * 15,
        cover_logo=bool(watermark_opts.get("cover_logo", True)),
        logo_position=str(watermark_opts.get("logo_position") or "bottom_right"),
        logo_size=int(watermark_opts.get("logo_size") or 210),
        logo_margin_x=int(watermark_opts.get("logo_margin_x") if watermark_opts.get("logo_margin_x") is not None else 67),
        logo_margin_y=int(watermark_opts.get("logo_margin_y") if watermark_opts.get("logo_margin_y") is not None else 86),
        logo_shape=str(watermark_opts.get("logo_shape") or "clean"),
    )


async def api_merge_uploaded_clips(request):
    """Accepts selected MP4s / browser-picked folder clips in Part order, streams to disk, covers Gemini logo."""
    staging_dir = JOBS_DIR / f"_incoming_{os.urandom(4).hex()}"
    staging_dir.mkdir(parents=True, exist_ok=True)
    try:
        reader = await request.multipart()
        raw_script = ""
        title_override = ""
        custom_brief = ""
        watermark_opts: Dict[str, Any] = {"cover_logo": True}
        staged_files: List[tuple] = []

        while True:
            field = await reader.next()
            if field is None:
                break
            name = field.name or ""
            if name == "script_text":
                raw_script = (await field.text()).strip()
            elif name == "title":
                title_override = (await field.text()).strip()
            elif name == "master_brief":
                custom_brief = (await field.text()).strip()
            elif name == "cover_logo":
                watermark_opts["cover_logo"] = (await field.text()).strip().lower() not in ("false", "0", "no")
            elif name in ("logo_position", "logo_shape"):
                watermark_opts[name] = (await field.text()).strip()
            elif name in ("logo_size", "logo_margin_x", "logo_margin_y"):
                val = (await field.text()).strip()
                if val.lstrip("-").isdigit():
                    watermark_opts[name] = int(val)
            elif name == "logo" and field.filename:
                lbuf = bytearray()
                while True:
                    chunk = await field.read_chunk(size=512 * 1024)
                    if not chunk:
                        break
                    lbuf.extend(chunk)
                if lbuf:
                    _save_channel_logo_bytes(bytes(lbuf))
            elif field.filename or name in ("clips", "clip", "files"):
                idx = len(staged_files) + 1
                orig_name = field.filename or f"clip_{idx:02d}.mp4"
                ext = Path(orig_name).suffix.lower()
                if ext not in (".mp4", ".mov", ".mkv", ".webm"):
                    ext = ".mp4"
                safe_stem = re.sub(r"[^a-zA-Z0-9_-]+", "_", Path(orig_name).stem)[:32] or f"part_{idx}"
                tmp_path = staging_dir / f"part_{idx:02d}_{safe_stem}{ext}"
                written = 0
                with open(tmp_path, "wb") as out_f:
                    while True:
                        chunk = await field.read_chunk(size=1024 * 1024)
                        if not chunk:
                            break
                        out_f.write(chunk)
                        written += len(chunk)
                if written > 0:
                    staged_files.append((tmp_path, f"part_{idx:02d}_{safe_stem}{ext}"))
                else:
                    tmp_path.unlink(missing_ok=True)

        if not staged_files:
            return web.json_response({"success": False, "error": "Select a folder or at least 1 MP4 clip."}, status=400)

        ctx = _prepare_manual_merge_job(raw_script, title_override, custom_brief, fallback_title="Channel Short")
        for src_tmp, dest_name in staged_files:
            shutil.move(str(src_tmp), str(ctx["clips_dir"] / dest_name))

        res_payload = await _finalize_plan_and_merge(
            ctx=ctx,
            raw_script=raw_script,
            custom_brief=custom_brief,
            clip_count=len(staged_files),
            source_label="folder_upload",
            watermark_opts=watermark_opts,
        )
        return web.json_response(res_payload)
    except Exception as e:
        return web.json_response({"success": False, "error": str(e)}, status=500)
    finally:
        shutil.rmtree(staging_dir, ignore_errors=True)


async def api_merge_folder(request):
    """Merges all video parts (Part 1, Part 2, ...) directly from a local Windows folder path + covers Gemini logo."""
    try:
        data = await request.json()
        folder_raw = (data.get("folder_path") or "").strip().strip('"').strip("'")
        if not folder_raw:
            return web.json_response({"success": False, "error": "Enter a local folder path first."}, status=400)
        folder = Path(folder_raw).expanduser()
        if not folder.exists() or not folder.is_dir():
            return web.json_response({"success": False, "error": f"Folder not found: {folder}"}, status=400)

        valid_exts = (".mp4", ".mov", ".mkv", ".webm")
        found_files = sorted(
            [p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in valid_exts and p.stat().st_size > 20_000],
            key=lambda p: video_editor.extract_part_sort_key(p.name),
        )
        if not found_files:
            return web.json_response({"success": False, "error": f"No video parts (.mp4/.mov) found inside: {folder}"}, status=400)

        raw_script = (data.get("script_text") or "").strip()
        title_override = (data.get("title") or "").strip()
        custom_brief = (data.get("master_brief") or "").strip()
        ctx = _prepare_manual_merge_job(raw_script, title_override, custom_brief, fallback_title=folder.name or "Channel Short")

        for idx, src_p in enumerate(found_files, start=1):
            safe_stem = re.sub(r"[^a-zA-Z0-9_-]+", "_", src_p.stem)[:32] or f"part_{idx}"
            shutil.copy2(src_p, ctx["clips_dir"] / f"part_{idx:02d}_{safe_stem}{src_p.suffix.lower()}")

        watermark_opts = {
            "cover_logo": data.get("cover_logo", True),
            "logo_position": data.get("logo_position", "bottom_right"),
            "logo_size": data.get("logo_size", 210),
            "logo_margin_x": data.get("logo_margin_x", 67),
            "logo_margin_y": data.get("logo_margin_y", 86),
            "logo_shape": data.get("logo_shape", "clean"),
        }
        res_payload = await _finalize_plan_and_merge(
            ctx=ctx,
            raw_script=raw_script,
            custom_brief=custom_brief,
            clip_count=len(found_files),
            source_label="local_folder",
            watermark_opts=watermark_opts,
        )
        return web.json_response(res_payload)
    except Exception as e:
        return web.json_response({"success": False, "error": str(e)}, status=500)


async def api_generate_metadata(request):
    """Searches internet context and generates a curiosity-gap question title + YouTube description."""
    try:
        data = await request.json()
        raw_script = (data.get("script_text") or "").strip()
        title_hint = (data.get("title") or "").strip()
        sid = (data.get("script_id") or "").strip()

        if raw_script:
            parts = pixel_planner.extract_script_parts(raw_script, title_override=title_hint)
            hint = parts["title"]
            spoken = parts["spoken_script"]
        else:
            hint = title_hint or "Unknown History Mystery"
            spoken = ""

        loop = asyncio.get_event_loop()
        seo = await loop.run_in_executor(
            None, lambda: pixel_planner.generate_youtube_metadata(hint, spoken or hint, fetch_web=True)
        )
        if sid:
            items = _load_batch()
            for it in items:
                if it.get("script_id") == sid:
                    it["youtube_title"] = seo["youtube_title"]
                    it["description"] = seo["description"]
                    it["tags"] = seo["tags"]
            _save_batch(items)
        return web.json_response({"success": True, **seo})
    except Exception as e:
        return web.json_response({"success": False, "error": str(e)}, status=500)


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

        # 1. Reuse brief plan or regenerate when enhancing; apply any user-edited master_brief across all scenes
        custom_brief = (data.get("master_brief") or "").strip()
        plan_file = job_dir / "plan.json"
        sheet_file = job_dir / "character_sheet.png"
        if plan_file.exists() and not force_regen_clips:
            plan = json.loads(plan_file.read_text(encoding="utf-8"))
        else:
            plan = await loop.run_in_executor(
                None,
                lambda: pixel_planner.plan_pixel_video(
                    title, raw_script, clip_budget=clip_budget, use_gemini=use_gemini,
                    attempt=enhance_attempt, enhance_note=enhance_note,
                ),
            )
        if custom_brief:
            plan["master_brief"] = custom_brief
            plan["clips"] = pixel_planner.apply_master_brief(plan["clips"], custom_brief)
        plan["script_id"] = sid
        plan["script_text"] = plan["spoken_script"]
        plan_file.write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8")
        if mode != "flow" and not sheet_file.exists():
            await loop.run_in_executor(
                None, lambda: pixel_sheet_gen.generate_character_sheet(plan.get("master_brief", title), str(sheet_file))
            )

        if force_regen_clips:
            for old_clip in clips_dir.glob("clip_*.mp4"):
                try:
                    old_clip.unlink()
                except OSError:
                    pass

        final_name = f"pixel_short_{sid}.mp4"
        final_mp4 = str(OUTPUT_DIR / final_name)

        if mode == "flow":
            # 2A. Generate ALL 8s scenes on Flow Server (:54881) — Flow generates video + native voice/SFX audio!
            flow_payload = {
                "account": flow_account,
                "clips": plan["clips"],
                "sheet_path": str(sheet_file),
                "clips_dir": str(clips_dir),
                "credit_mode": "saver",
            }
            flow_res = await _call_service(FLOW_SERVER_URL, "/api/generate-clips", method="POST", json_data=flow_payload, timeout=900.0)
            if flow_res is None:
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
                    "script_id": sid,
                    "plan": plan,
                    "flow_status": flow_res.get("status"),
                    "error": flow_res.get("error"),
                    "partial_clips": len(flow_res.get("downloaded", [])),
                })
            flow_status_msg = f"flow ({len(flow_res.get('downloaded', []))}x 10s clips, native audio)"
            res_payload = await _merge_flow_clips_to_short(
                loop=loop,
                sid=sid,
                title=title,
                spoken_script=spoken_script,
                plan=plan,
                clips_dir=clips_dir,
                flow_status_msg=flow_status_msg,
                estimated_credits=plan.get("estimated_flow_credits", 90),
            )
            return web.json_response(res_payload)
        else:
            # 2B. Offline preview fallback (no Flow clips): local audio + local zoompan preview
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
            flow_status_msg = "local_preview"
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
                    allow_preview_fallback=True,
                ),
            )

        # 5. Register cleanly in Today's Batch (offline preview path)
        return web.json_response(
            _register_batch_entry(
                sid=sid,
                title=title,
                spoken_script=spoken_script,
                plan=plan,
                final_name=final_name,
                final_mp4=final_mp4,
                duration=duration,
                edit_info=edit_info,
                flow_status_msg=flow_status_msg,
                estimated_credits=0,
            )
        )
    except Exception as e:
        return web.json_response({"success": False, "error": str(e)})


# ---------------- Vault & YouTube Publishing ----------------

async def api_get_videos(request):
    scope = (request.query.get("scope") or "today").lower()
    today_date = _today_str()
    all_items = _load_batch()

    if scope == "archive":
        items = [it for it in all_items if it.get("batch_date") != today_date]
    elif scope == "pending":
        items = [it for it in all_items if not it.get("uploaded_video_id")]
    elif scope == "uploaded":
        items = [it for it in all_items if it.get("uploaded_video_id")]
    elif scope == "all":
        items = all_items
    else:
        items = [it for it in all_items if it.get("batch_date") == today_date]

    videos = []
    for idx, it in enumerate(items):
        fn = it.get("video_filename", "")
        fpath = OUTPUT_DIR / fn
        if not fn or not fpath.exists():
            continue
        tfn = it.get("thumbnail_filename") or ""
        tpath = OUTPUT_DIR / tfn if tfn else None
        turl = f"/media/{tfn}?t={int(tpath.stat().st_mtime)}" if (tpath and tpath.exists()) else ""
        videos.append({
            **it,
            "index": idx + 1,
            "url": f"/media/{fn}",
            "thumbnail_url": turl,
            "sheet_url": f"/media/jobs/{it.get('script_id')}/character_sheet.png",
            "size_mb": round(fpath.stat().st_size / (1024 * 1024), 2),
        })

    pending_cnt = sum(1 for it in all_items if not it.get("uploaded_video_id") and (OUTPUT_DIR / (it.get("video_filename") or "")).exists())
    uploaded_cnt = sum(1 for it in all_items if it.get("uploaded_video_id") and (OUTPUT_DIR / (it.get("video_filename") or "")).exists())

    return web.json_response({
        "videos": videos,
        "scope": scope,
        "counts": {"pending": pending_cnt, "uploaded": uploaded_cnt, "total": pending_cnt + uploaded_cnt},
        "quota": {"used": len(_today_items()), "max": MAX_SHORTS_PER_DAY},
    })


async def api_update_video_meta(request):
    """Persists edited Title / Description / Tags for a merged video before batch YouTube upload."""
    try:
        data = await request.json()
        vf = (data.get("video_filename") or "").strip()
        if not vf:
            return web.json_response({"success": False, "error": "Missing video_filename"}, status=400)
        items = _load_batch()
        updated = None
        for it in items:
            if it.get("video_filename") == vf:
                if "title" in data:
                    it["youtube_title"] = (data.get("title") or "").strip()
                if "description" in data:
                    it["description"] = data.get("description") or ""
                if isinstance(data.get("tags"), list):
                    it["tags"] = data["tags"]
                updated = it
                break
        if not updated:
            return web.json_response({"success": False, "error": "Video entry not found"}, status=404)
        _save_batch(items)
        return web.json_response({"success": True, "entry": updated})
    except Exception as e:
        return web.json_response({"success": False, "error": str(e)}, status=500)


async def api_delete_video(request):
    """Removes an un-uploaded merged video cleanly from today_batch.json and output/."""
    try:
        data = await request.json()
        vf = (data.get("video_filename") or "").strip()
        if not vf:
            return web.json_response({"success": False, "error": "Missing video_filename"}, status=400)
        items = _load_batch()
        target = next((it for it in items if it.get("video_filename") == vf), None)
        if not target:
            return web.json_response({"success": False, "error": "Video not found"}, status=404)
        if target.get("uploaded_video_id"):
            return web.json_response({"success": False, "error": "Already published on YouTube — cannot delete."}, status=409)

        sid = target.get("script_id", "")
        _save_batch([it for it in items if it.get("video_filename") != vf])
        for fn in (vf, target.get("thumbnail_filename", ""), vf.replace(".mp4", "_preview.jpg")):
            if fn and (OUTPUT_DIR / fn).exists():
                try:
                    (OUTPUT_DIR / fn).unlink()
                except OSError:
                    pass
        if sid and (JOBS_DIR / sid).exists():
            shutil.rmtree(JOBS_DIR / sid, ignore_errors=True)
        return web.json_response({"success": True, "deleted": vf})
    except Exception as e:
        return web.json_response({"success": False, "error": str(e)}, status=500)


async def api_youtube_status(request):
    res = await _call_service(YOUTUBE_SERVER_URL, "/api/status", timeout=5.0)
    if res is not None:
        return web.json_response(res)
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
        res = await _call_service(YOUTUBE_SERVER_URL, "/api/save-secret", method="POST", json_data=secret_data, timeout=5.0)
        if res is not None:
            return web.json_response(res)
        Path(YOUTUBE_CLIENT_SECRET_FILE).write_text(json.dumps(secret_data, indent=2), encoding="utf-8")
        return web.json_response({"success": True})
    except Exception as e:
        return web.json_response({"success": False, "error": str(e)}, status=400)


async def api_youtube_auth(request):
    res = await _call_service(YOUTUBE_SERVER_URL, "/api/auth", method="POST", timeout=6.0)
    if res is not None:
        return web.json_response(res)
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
    res = await _call_service(YOUTUBE_SERVER_URL, "/api/logout", method="POST", timeout=5.0)
    if res is not None:
        return web.json_response(res)
    try:
        token_path = Path(youtube_uploader.TOKEN_FILE)
        if token_path.exists():
            token_path.unlink()
        return web.json_response({"success": True})
    except Exception as e:
        return web.json_response({"success": False, "error": str(e)})


async def api_regenerate_thumbnail(request):
    """Generates a fresh thumbnail from a video's top scored keyframes using current title headline."""
    try:
        data = await request.json()
        vf = (data.get("video_filename") or "").strip()
        if not vf or not (OUTPUT_DIR / vf).exists():
            return web.json_response({"success": False, "error": f"Video not found: {vf}"}, status=404)

        variant = int(data.get("variant") or 0)
        headline = data.get("thumbnail_label") if "thumbnail_label" in data else (data.get("title") or "").strip()
        draw_text = bool(data.get("draw_text", True)) and bool((headline or "").strip())
        items = _load_batch()
        target_it = next((it for it in items if it.get("video_filename") == vf), None)
        if headline is None and target_it:
            headline = target_it.get("thumbnail_label") or target_it.get("title") or ""

        thumb_name = (target_it.get("thumbnail_filename") if target_it else "") or (Path(vf).stem + "_thumb.jpg")
        thumb_path = OUTPUT_DIR / thumb_name
        sid_for_it = target_it.get("script_id", "") if target_it else ""
        clean_src = JOBS_DIR / sid_for_it / "clips" / "_edited_flow" / "merged_flow_audio.mp4" if sid_for_it else None
        badge_src = JOBS_DIR / sid_for_it / "clips" / "_edited_flow" / "channel_badge.png" if sid_for_it else None
        src_video = str(clean_src) if (clean_src and clean_src.exists()) else str(OUTPUT_DIR / vf)
        badge_arg = str(badge_src) if (badge_src and badge_src.exists()) else ""
        loop = asyncio.get_event_loop()
        info = await loop.run_in_executor(
            None,
            lambda: thumbnail_gen.generate_thumbnail_from_video(
                src_video, str(thumb_path), headline=headline or "", variant=variant, draw_text=draw_text, badge_png=badge_arg
            ),
        )
        turl = f"/media/{thumb_name}?t={os.path.getmtime(thumb_path)}"
        if target_it is not None:
            target_it["thumbnail_filename"] = thumb_name
            target_it["thumbnail_label"] = headline or ""
            target_it["thumbnail_url"] = turl
            _save_batch(items)
        return web.json_response({"success": True, "thumbnail_filename": thumb_name, "thumbnail_url": turl, **info})
    except Exception as e:
        return web.json_response({"success": False, "error": str(e)}, status=500)


async def api_upload_execute(request):
    try:
        data = await request.json()
        video_filename = (data.get("video_filename") or "").strip()
        video_path = OUTPUT_DIR / video_filename
        if not video_filename or not video_path.exists():
            return web.json_response({"success": False, "error": f"Video not found: {video_filename}"}, status=404)

        # Strict backend duplicate-upload guard + resolve paired thumbnail matched to this exact video
        batch_items = _load_batch()
        paired_thumb = (data.get("thumbnail_filename") or "").strip()
        for it in batch_items:
            if it.get("video_filename") == video_filename:
                if it.get("uploaded_video_id"):
                    existing_vid = it["uploaded_video_id"]
                    return web.json_response({
                        "success": False,
                        "already_uploaded": True,
                        "video_id": existing_vid,
                        "video_url": f"https://youtube.com/shorts/{existing_vid}",
                        "error": f"Already uploaded to YouTube ({existing_vid}) — duplicate upload blocked.",
                    }, status=409)
                if not paired_thumb:
                    paired_thumb = (it.get("thumbnail_filename") or "").strip()
                if data.get("title"):
                    it["youtube_title"] = data["title"].strip()
                if "description" in data:
                    it["description"] = data["description"] or ""
                _save_batch(batch_items)
                break

        thumb_path_str = str(OUTPUT_DIR / paired_thumb) if (paired_thumb and (OUTPUT_DIR / paired_thumb).exists()) else None
        publish_payload = {**data, "thumbnail_filename": paired_thumb}

        res_dict = await _call_service(YOUTUBE_SERVER_URL, "/api/publish", method="POST", json_data=publish_payload, timeout=300.0)
        if res_dict is None:
            loop = asyncio.get_event_loop()
            res_dict = await loop.run_in_executor(
                None,
                lambda: youtube_uploader.upload_short_to_youtube(
                    video_path=str(video_path),
                    title=data.get("title", ""),
                    description=data.get("description", ""),
                    tags=data.get("tags", []),
                    privacy_status=data.get("privacy", "public"),
                    thumbnail_path=thumb_path_str,
                ),
            )
        if res_dict.get("success"):
            vid = res_dict.get("video_id")
            items = _load_batch()
            for it in items:
                if it.get("video_filename") == video_filename:
                    it["uploaded_video_id"] = vid
            _save_batch(items)
            return web.json_response({
                "success": True,
                "video_id": vid,
                "video_url": f"https://youtube.com/shorts/{vid}",
                "thumbnail_uploaded": bool(res_dict.get("thumbnail_uploaded")),
                "thumbnail_warning": res_dict.get("thumbnail_warning", ""),
            })
        return web.json_response({"success": False, "error": res_dict.get("error", "Upload failed")}, status=400)
    except Exception as e:
        return web.json_response({"success": False, "error": str(e)}, status=500)


@web.middleware
async def json_error_middleware(request, handler):
    """Guarantees /api/* routes always return valid JSON even on 404/413/500 HTTP exceptions."""
    try:
        return await handler(request)
    except web.HTTPException as ex:
        if request.path.startswith("/api/"):
            return web.json_response({"success": False, "status": ex.status, "error": f"{ex.status}: {ex.reason}"}, status=ex.status)
        raise
    except Exception as e:
        if request.path.startswith("/api/"):
            return web.json_response({"success": False, "status": 500, "error": str(e)}, status=500)
        raise


def create_app():
    app = web.Application(client_max_size=2 * 1024 * 1024 * 1024, middlewares=[json_error_middleware])
    app.router.add_get("/", handle_index)
    app.router.add_get("/oauth2callback", handle_oauth_callback)
    app.router.add_get("/styles.css", handle_styles)
    app.router.add_get("/app.js", handle_app_js)
    app.router.add_get("/media/{filepath:.*}", handle_media)

    app.router.add_get("/api/servers/health", api_servers_health)
    app.router.add_get("/api/flow/accounts", api_flow_accounts)
    app.router.add_post("/api/flow/login", api_flow_login)
    app.router.add_get("/api/flow/status", api_flow_status)

    app.router.add_get("/api/studio/channel-logo", api_get_channel_logo)
    app.router.add_get("/api/studio/channel-logo/image", api_serve_channel_logo_image)
    app.router.add_post("/api/studio/channel-logo", api_upload_channel_logo)

    app.router.add_post("/api/studio/prepare-sheet", api_prepare_sheet)
    app.router.add_post("/api/studio/prefill-flow", api_prefill_flow)
    app.router.add_post("/api/studio/pull-from-flow", api_pull_from_flow)
    app.router.add_post("/api/studio/merge-uploaded-clips", api_merge_uploaded_clips)
    app.router.add_post("/api/studio/merge-folder", api_merge_folder)
    app.router.add_post("/api/studio/generate-metadata", api_generate_metadata)
    app.router.add_post("/api/studio/regenerate-thumbnail", api_regenerate_thumbnail)
    app.router.add_post("/api/studio/render-script", api_run_pipeline)

    app.router.add_get("/api/videos", api_get_videos)
    app.router.add_post("/api/videos/update-meta", api_update_video_meta)
    app.router.add_post("/api/videos/delete", api_delete_video)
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
