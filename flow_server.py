"""
Dedicated Flow.google.com Server (Port 54881)
Isolated server handling ONLY:
  - Google Flow multi-account Edge login & status (.flow_profiles/<account>)
  - Flow Nano Banana 2.1 (0 credits) character generation & prompt prefill
  - Flow Video (Ingredients, 9:16, x1) clip generation & pulling generated media from open Flow tabs
"""

import base64
import os
import sys
from pathlib import Path
from aiohttp import web

from config import FLOW_SERVER_PORT, JOBS_DIR
import flow_bot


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


async def handle_health(request):
    return web.json_response({"ok": True, "service": "flow_server", "port": FLOW_SERVER_PORT})


async def handle_accounts(request):
    return web.json_response({"accounts": flow_bot.list_flow_accounts()})


async def handle_login(request):
    data = await request.json()
    acc = data.get("account") or "test"
    tier = data.get("tier") or ("main" if "main" in acc.lower() or "pro" in acc.lower() else "test")
    res = await flow_bot.ensure_flow_login_window(account_name=acc, tier=tier)
    return web.json_response(res)


async def handle_status(request):
    acc = request.query.get("account") or "test"
    st = await flow_bot.inspect_flow_status(account_name=acc)
    return web.json_response(st)


async def handle_live_media(request):
    acc = request.query.get("account") or "test"
    res = await flow_bot.list_live_flow_media(account_name=acc)
    return web.json_response(res)


async def handle_prefill(request):
    data = await request.json()
    acc = data.get("account") or "test"
    mode = data.get("mode") or "image"
    prompt = data.get("prompt") or ""
    sheet_path = data.get("sheet_path") or ""
    res = await flow_bot.prefill_prompt_in_flow(prompt_text=prompt, mode=mode, account_name=acc, sheet_path=sheet_path)
    return web.json_response(res)


async def handle_generate_character(request):
    data = await request.json()
    acc = data.get("account") or "test"
    prompt = data.get("prompt") or ""
    out_path = data.get("out_path") or str(JOBS_DIR / (data.get("script_id") or "tmp") / "character_sheet.png")
    res = await flow_bot.generate_character_via_flow(character_prompt=prompt, out_path=out_path, account_name=acc)
    return web.json_response(res)


async def handle_pull_character(request):
    data = await request.json()
    acc = data.get("account") or "test"
    out_path = data.get("out_path") or str(JOBS_DIR / (data.get("script_id") or "tmp") / "character_sheet.png")
    res = await flow_bot.pull_latest_image_from_flow(out_path=out_path, account_name=acc)
    return web.json_response(res)


async def handle_generate_clips(request):
    data = await request.json()
    acc = data.get("account") or "test"
    clips = data.get("clips") or []
    sheet_path = data.get("sheet_path") or ""
    clips_dir = data.get("clips_dir") or ""
    credit_mode = data.get("credit_mode") or "saver"
    res = await flow_bot.generate_clips_via_flow(
        clips=clips, sheet_path=sheet_path, clips_dir=clips_dir, account_name=acc, credit_mode=credit_mode
    )
    return web.json_response(res)


async def handle_pull_clips(request):
    data = await request.json()
    acc = data.get("account") or "test"
    clips_dir = data.get("clips_dir") or ""
    max_clips = int(data.get("max_clips") or 8)
    res = await flow_bot.pull_videos_from_flow(clips_dir=clips_dir, max_clips=max_clips, account_name=acc)
    return web.json_response(res)


async def handle_upload_character(request):
    data = await request.json()
    out_path = data.get("out_path")
    b64 = data.get("data_base64", "")
    if not out_path or not b64:
        return web.json_response({"success": False, "error": "Missing out_path or data_base64"}, status=400)
    if "," in b64:
        b64 = b64.split(",", 1)[1]
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_bytes(base64.b64decode(b64))
    return web.json_response({"success": True, "path": out_path, "engine": "user-uploaded-flow-character"})


async def handle_upload_clip(request):
    data = await request.json()
    out_path = data.get("out_path")
    b64 = data.get("data_base64", "")
    if not out_path or not b64:
        return web.json_response({"success": False, "error": "Missing out_path or data_base64"}, status=400)
    if "," in b64:
        b64 = b64.split(",", 1)[1]
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_bytes(base64.b64decode(b64))
    return web.json_response({"success": True, "path": out_path})


def create_app():
    app = web.Application(middlewares=[cors_middleware], client_max_size=120 * 1024 * 1024)
    app.router.add_get("/health", handle_health)
    app.router.add_get("/api/accounts", handle_accounts)
    app.router.add_post("/api/login", handle_login)
    app.router.add_get("/api/status", handle_status)
    app.router.add_get("/api/live-media", handle_live_media)
    app.router.add_post("/api/prefill", handle_prefill)
    app.router.add_post("/api/generate-character", handle_generate_character)
    app.router.add_post("/api/pull-character", handle_pull_character)
    app.router.add_post("/api/generate-clips", handle_generate_clips)
    app.router.add_post("/api/pull-clips", handle_pull_clips)
    app.router.add_post("/api/upload-character", handle_upload_character)
    app.router.add_post("/api/upload-clip", handle_upload_clip)
    return app


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else FLOW_SERVER_PORT
    print(f"[*] Flow Server running at http://127.0.0.1:{port}", flush=True)
    web.run_app(create_app(), host="127.0.0.1", port=port)
