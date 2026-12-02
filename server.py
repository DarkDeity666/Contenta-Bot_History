"""
Time Riddles 3D Animated Shorts Studio - Focused Web Backend
Streamlined solely for:
User Script -> Voiceover + Nafay SFX + Remotion Three.js 3D Render + QA -> YouTube Upload
"""

import os
import json
import asyncio
from pathlib import Path
from aiohttp import web
from typing import Dict, Any, List, Optional

from config import BASE_DIR, OUTPUT_DIR, YOUTUBE_CLIENT_SECRET_FILE, STUDIO_PORT
import youtube_uploader
import story_director
import story_planner

WEB_DIR = BASE_DIR / "web"
SCRIPTS_CACHE_FILE = OUTPUT_DIR / "scripts_vault.json"
TODAY_BATCH_FILE = OUTPUT_DIR / "today_batch.json"

cached_scripts: List[Dict[str, Any]] = []


def load_cached_scripts():
    global cached_scripts
    if SCRIPTS_CACHE_FILE.exists():
        try:
            with open(SCRIPTS_CACHE_FILE, "r", encoding="utf-8") as f:
                cached_scripts = json.load(f)
        except Exception:
            cached_scripts = []


def save_cached_scripts():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    with open(SCRIPTS_CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(cached_scripts, f, indent=2, ensure_ascii=False)


load_cached_scripts()

active_oauth_flows: Dict[str, Any] = {}


def get_redirect_uri(request) -> str:
    return f"http://{request.host}/"


async def process_oauth_code(code: str, redirect_uri: str) -> bool:
    global active_oauth_flows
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
    filename = request.match_info.get("filename")
    filepath = OUTPUT_DIR / filename
    if not filepath.exists() or not filepath.is_file():
        raise web.HTTPNotFound(text="Media file not found")
    return web.FileResponse(filepath)


async def api_preview_plan(request):
    try:
        data = await request.json()
        title = (data.get("title") or "").strip()
        script_text = (data.get("script_text") or "").strip()
        if not script_text:
            return web.json_response({"success": False, "error": "Please paste a voiceover script."})

        est_dur = max(12.0, len(script_text.split()) / 2.65)
        words_raw = script_text.split()
        dt = est_dur / max(1, len(words_raw))
        mock_words = [{"word": w, "start": i * dt, "end": (i + 1) * dt} for i, w in enumerate(words_raw)]
        plan = story_planner.build_short_plan_from_script(title or "Preview", script_text, mock_words, est_dur)
        seo = story_planner.generate_youtube_metadata(title, script_text)
        mem = story_planner.load_director_memory()
        return web.json_response({
            "success": True,
            "shots": [
                {
                    "id": sh["id"],
                    "scene": next((sc["env"] for sc in plan["scenes"] if sc["id"] == sh["sceneId"]), ""),
                    "look": sh["look"],
                    "transition": sh["transition"],
                    "clause": sh.get("clause", ""),
                    "startSec": round(sh["startFrame"] / 30.0, 1),
                    "endSec": round(sh["endFrame"] / 30.0, 1),
                }
                for sh in plan["shots"]
            ],
            "seo": seo,
            "memory": {"runs": mem.get("runs", 0), "avg_qa_score": mem.get("avg_qa_score", 0)},
        })
    except Exception as e:
        return web.json_response({"success": False, "error": str(e)})


async def api_render_direct(request):
    try:
        data = await request.json()
        title = (data.get("title") or "").strip()
        script_text = (data.get("script_text") or "").strip()
        voice_preset = data.get("voice_preset") or "kokoro_studio"
        if not script_text:
            return web.json_response({"success": False, "error": "Please paste a complete voiceover script!"})

        entry = story_director.create_script_entry(title, script_text, voice_preset=voice_preset)
        cached_scripts.insert(0, entry)
        save_cached_scripts()

        loop = asyncio.get_event_loop()
        res = await loop.run_in_executor(
            None,
            lambda: story_director.render_script_direct(
                title=entry["title"],
                full_narration=entry["full_narration"],
                voice_preset=voice_preset,
                script_id=entry["id"],
            ),
        )
        if res.get("success"):
            res["video_url"] = f"/media/{res['video_filename']}"
            return web.json_response(res)
        return web.json_response({"success": False, "error": res.get("error", "Render failed")})
    except Exception as e:
        return web.json_response({"success": False, "error": str(e)})


async def api_get_videos(request):
    scope = (request.query.get("scope") or "today").lower()
    today_items: List[Dict[str, Any]] = []
    if TODAY_BATCH_FILE.exists():
        try:
            today_items = json.load(open(TODAY_BATCH_FILE, "r", encoding="utf-8"))
        except Exception:
            today_items = []
    today_map = {it.get("video_filename"): it for it in today_items if it.get("video_filename")}

    videos = []
    if scope == "today" and today_items:
        for idx, it in enumerate(today_items):
            name = it.get("video_filename", "")
            file = OUTPUT_DIR / name
            if not name or not file.exists():
                continue
            stat = file.stat()
            size_mb = round(stat.st_size / (1024 * 1024), 2)
            sid = it.get("script_id") or name.replace("short_", "").replace(".mp4", "")
            qa_info = it.get("qa")
            if not qa_info:
                qa_sum_file = OUTPUT_DIR / f"qa_{sid}" / "summary.json"
                if qa_sum_file.exists():
                    try:
                        qa_info = json.load(open(qa_sum_file, "r", encoding="utf-8"))
                    except Exception:
                        pass
            videos.append({
                "index": idx + 1,
                "is_today": True,
                "filename": name,
                "title": it.get("title") or name,
                "url": f"/media/{name}",
                "size_mb": size_mb,
                "duration": it.get("duration"),
                "suggested_title": it.get("youtube_title") or it.get("title"),
                "suggested_desc": it.get("description") or "",
                "tags": it.get("tags") or ["history", "shorts", "animation"],
                "qa_score": qa_info.get("score") if qa_info else None,
                "lufs": qa_info.get("lufs") if qa_info else None,
                "uploaded_video_id": it.get("uploaded_video_id"),
            })
        return web.json_response({"videos": videos, "scope": "today", "today_count": len(videos)})

    if OUTPUT_DIR.exists():
        for file in sorted(OUTPUT_DIR.glob("*.mp4"), key=lambda p: p.stat().st_mtime, reverse=True):
            name = file.name
            if name.startswith("raw_"):
                continue
            if scope == "today" and today_map and name not in today_map:
                continue
            if scope == "archive" and name in today_map:
                continue
            stat = file.stat()
            size_mb = round(stat.st_size / (1024 * 1024), 2)

            sid = name.replace("short_", "").replace("history_short_", "").replace(".mp4", "")
            matched = next((s for s in cached_scripts if s.get("id") == sid), None)
            t_item = today_map.get(name)
            qa_sum_file = OUTPUT_DIR / f"qa_{sid}" / "summary.json"
            qa_info = None
            if qa_sum_file.exists():
                try:
                    qa_info = json.load(open(qa_sum_file, "r", encoding="utf-8"))
                except Exception:
                    pass

            clean_title = (t_item["title"] if t_item else None) or (matched["title"] if matched else sid.replace("_", " ").title())
            yt_title = (t_item.get("youtube_title") if t_item else None) or (matched.get("suggested_title") if matched else None) or f"{clean_title[:84]} #Shorts"
            yt_desc = (t_item.get("description") if t_item else None) or (matched.get("suggested_desc") if matched else None) or f"{clean_title}\n\n#History #Shorts #Animation"
            tags = (t_item.get("tags") if t_item else None) or (matched.get("tags") if matched else None) or ["history", "shorts", "animation"]

            videos.append({
                "is_today": name in today_map,
                "filename": name,
                "title": clean_title,
                "url": f"/media/{name}",
                "size_mb": size_mb,
                "suggested_title": yt_title,
                "suggested_desc": yt_desc,
                "tags": tags,
                "qa_score": qa_info.get("score") if qa_info else None,
                "lufs": qa_info.get("lufs") if qa_info else None,
            })
    return web.json_response({"videos": videos, "scope": scope, "today_count": len(today_map)})


async def api_youtube_status(request):
    secret_path = Path(YOUTUBE_CLIENT_SECRET_FILE)
    token_path = BASE_DIR / "youtube_token.json"
    has_secret = secret_path.exists()
    is_authenticated = False
    channel_info = None

    if token_path.exists():
        loop = asyncio.get_event_loop()
        try:
            detailed = await asyncio.wait_for(
                loop.run_in_executor(None, youtube_uploader.get_channel_details), timeout=4.0
            )
            if detailed:
                is_authenticated = True
                channel_info = detailed
        except Exception:
            pass

    return web.json_response({
        "has_secret": has_secret,
        "authenticated": is_authenticated,
        "channel": channel_info,
    })


async def api_youtube_save_secret(request):
    try:
        secret_data = await request.json()
        with open(Path(YOUTUBE_CLIENT_SECRET_FILE), "w", encoding="utf-8") as f:
            json.dump(secret_data, f, indent=2)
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
        auth_url, _ = flow.authorization_url(prompt="consent", access_type="offline")
        active_oauth_flows[redirect_uri] = flow
        return web.json_response({"success": True, "auth_url": auth_url, "redirect_uri": redirect_uri})
    except Exception as e:
        return web.json_response({"success": False, "error": str(e)})


async def api_youtube_exchange_code(request):
    data = await request.json()
    code = (data.get("code") or "").strip()
    if not code:
        return web.json_response({"success": False, "error": "No code provided"}, status=400)
    loop = asyncio.get_event_loop()
    ok = await loop.run_in_executor(None, lambda: youtube_uploader.exchange_code_for_token(code))
    if ok:
        channel_info = await loop.run_in_executor(None, youtube_uploader.get_channel_details)
        return web.json_response({"success": True, "channel": channel_info})
    return web.json_response({"success": False, "error": "Code exchange failed"}, status=400)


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
                schedule_delay_hours=data.get("schedule_delay_hours", 0),
                privacy_status=data.get("privacy", "public"),
            ),
        )
        if res_dict.get("success"):
            vid = res_dict.get("video_id")
            if TODAY_BATCH_FILE.exists():
                try:
                    items = json.load(open(TODAY_BATCH_FILE, "r", encoding="utf-8"))
                    changed = False
                    for it in items:
                        if it.get("video_filename") == video_filename:
                            it["uploaded_video_id"] = vid
                            changed = True
                    if changed:
                        with open(TODAY_BATCH_FILE, "w", encoding="utf-8") as f:
                            json.dump(items, f, indent=2, ensure_ascii=False)
                except Exception:
                    pass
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
    app.router.add_get("/media/{filename}", handle_media)

    app.router.add_post("/api/studio/preview-plan", api_preview_plan)
    app.router.add_post("/api/studio/render-script", api_render_direct)
    app.router.add_get("/api/videos", api_get_videos)
    app.router.add_get("/api/youtube/status", api_youtube_status)
    app.router.add_post("/api/youtube/save-secret", api_youtube_save_secret)
    app.router.add_post("/api/youtube/auth", api_youtube_auth)
    app.router.add_get("/api/youtube/auth", api_youtube_auth)
    app.router.add_post("/api/youtube/exchange_code", api_youtube_exchange_code)
    app.router.add_post("/api/upload/execute", api_upload_execute)
    return app


if __name__ == "__main__":
    import sys
    port = int(sys.argv[1]) if len(sys.argv) > 1 else STUDIO_PORT
    print(f"[*] Time Riddles 3D Shorts Studio running at http://localhost:{port}")
    web.run_app(create_app(), host="127.0.0.1", port=port)
