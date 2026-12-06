"""
Dedicated YouTube Upload & OAuth Server (Port 54882)
Completely isolated from Google Flow logins so you can connect a different YouTube Gmail cleanly.
"""

import asyncio
import json
import sys
from pathlib import Path
from typing import Any, Dict
from aiohttp import web

from config import BASE_DIR, OUTPUT_DIR, YOUTUBE_CLIENT_SECRET_FILE, YOUTUBE_SERVER_PORT
import youtube_uploader

active_oauth_flows: Dict[str, Any] = {}


@web.middleware
async def cors_middleware(request, handler):
    if request.method == "OPTIONS":
        resp = web.Response(status=204)
    else:
        resp = await handler(request)
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return resp


def _redirect_uri(request) -> str:
    return f"http://{request.host}/"


async def _process_code(code: str, redirect_uri: str) -> bool:
    flow = active_oauth_flows.get(redirect_uri)
    if flow:
        try:
            flow.fetch_token(code=code)
            creds = flow.credentials
            if creds and creds.valid:
                Path(youtube_uploader.TOKEN_FILE).write_text(creds.to_json(), encoding="utf-8")
                return True
        except Exception as e:
            print(f"[!] YouTube OAuth token exchange error: {e}")

    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(
        None, lambda: youtube_uploader.exchange_code_for_token(code, redirect_uri=redirect_uri)
    )


async def handle_health(request):
    return web.json_response({"ok": True, "service": "youtube_server", "port": YOUTUBE_SERVER_PORT})


async def handle_root(request):
    code = request.query.get("code")
    if code:
        ok = await _process_code(code, _redirect_uri(request))
        msg = "YouTube Channel connected! You may close this tab and return to Time Riddles Studio." if ok else "Authorization failed — make sure this Gmail is listed under OAuth Test Users in Google Cloud Console."
        color = "#10b981" if ok else "#ef4444"
        return web.Response(
            text=f"<html><body style='background:#080a0f;color:#f3f4f8;font-family:sans-serif;display:grid;place-items:center;height:100vh;'>"
                 f"<div style='padding:28px;border:1px solid {color};border-radius:14px;background:#111520;max-width:480px;text-align:center;'>"
                 f"<h2 style='color:{color};margin-bottom:10px;'>{'Connected' if ok else 'Error'}</h2><p>{msg}</p></div></body></html>",
            content_type="text/html",
        )
    return web.json_response({"service": "youtube_server", "port": YOUTUBE_SERVER_PORT})


async def handle_oauth_cb(request):
    code = request.query.get("code")
    if code:
        ok = await _process_code(code, f"http://{request.host}/oauth2callback")
        return web.json_response({"success": ok})
    return web.json_response({"success": False}, status=400)


async def handle_status(request):
    secret_path = Path(YOUTUBE_CLIENT_SECRET_FILE)
    token_path = BASE_DIR / "youtube_token.json"
    is_auth = False
    channel_info = None
    if token_path.exists():
        loop = asyncio.get_event_loop()
        try:
            detailed = await asyncio.wait_for(loop.run_in_executor(None, youtube_uploader.get_channel_details), timeout=4.0)
            if detailed:
                is_auth = True
                channel_info = detailed
        except Exception:
            pass
    return web.json_response({"has_secret": secret_path.exists(), "authenticated": is_auth, "channel": channel_info})


async def handle_save_secret(request):
    try:
        secret_data = await request.json()
        Path(YOUTUBE_CLIENT_SECRET_FILE).write_text(json.dumps(secret_data, indent=2), encoding="utf-8")
        return web.json_response({"success": True})
    except Exception as e:
        return web.json_response({"success": False, "error": str(e)}, status=400)


async def handle_auth(request):
    secret_path = Path(YOUTUBE_CLIENT_SECRET_FILE)
    if not secret_path.exists():
        return web.json_response({"success": False, "error": "client_secret.json not found."})
    try:
        from google_auth_oauthlib.flow import InstalledAppFlow
        redirect_uri = _redirect_uri(request)
        flow = InstalledAppFlow.from_client_secrets_file(
            YOUTUBE_CLIENT_SECRET_FILE, youtube_uploader.SCOPES, redirect_uri=redirect_uri
        )
        auth_url, _ = flow.authorization_url(prompt="select_account consent", access_type="offline")
        active_oauth_flows[redirect_uri] = flow
        return web.json_response({"success": True, "auth_url": auth_url})
    except Exception as e:
        return web.json_response({"success": False, "error": str(e)})


async def handle_logout(request):
    try:
        tp = Path(youtube_uploader.TOKEN_FILE)
        if tp.exists():
            tp.unlink()
        return web.json_response({"success": True})
    except Exception as e:
        return web.json_response({"success": False, "error": str(e)})


async def handle_publish(request):
    try:
        data = await request.json()
        video_filename = data.get("video_filename", "")
        video_path = OUTPUT_DIR / video_filename
        if not video_filename or not video_path.exists():
            return web.json_response({"success": False, "error": f"Video not found: {video_filename}"}, status=404)

        thumb_fn = (data.get("thumbnail_filename") or "").strip()
        thumb_path = str(OUTPUT_DIR / thumb_fn) if thumb_fn and (OUTPUT_DIR / thumb_fn).exists() else (data.get("thumbnail_path") or None)

        loop = asyncio.get_event_loop()
        res_dict = await loop.run_in_executor(
            None,
            lambda: youtube_uploader.upload_short_to_youtube(
                video_path=str(video_path),
                title=data.get("title", ""),
                description=data.get("description", ""),
                tags=data.get("tags", []),
                privacy_status=data.get("privacy", "public"),
                thumbnail_path=thumb_path,
            ),
        )
        if res_dict.get("success"):
            vid = res_dict.get("video_id")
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


def create_app():
    app = web.Application(middlewares=[cors_middleware])
    app.router.add_get("/health", handle_health)
    app.router.add_get("/", handle_root)
    app.router.add_get("/oauth2callback", handle_oauth_cb)
    app.router.add_get("/api/status", handle_status)
    app.router.add_post("/api/save-secret", handle_save_secret)
    app.router.add_post("/api/auth", handle_auth)
    app.router.add_post("/api/logout", handle_logout)
    app.router.add_post("/api/publish", handle_publish)
    return app


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else YOUTUBE_SERVER_PORT
    print(f"[*] YouTube Server running at http://127.0.0.1:{port}", flush=True)
    web.run_app(create_app(), host="127.0.0.1", port=port)
