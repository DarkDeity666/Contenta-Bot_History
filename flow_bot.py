"""
Flow Bot - Multi-Account Edge/Chrome CDP Automation for 2026 flow.google.com
- Uses persistent per-account Edge profiles (.flow_profiles/<account>)
- Stage A (0 Credits): Uses Flow's built-in Nano Banana 2.1 (Image mode, x1) to design CHARACTER-ONLY sheets
- Stage B (Video x1, 9:16, Ingredients): Attaches liked character sheet and renders retro 3D diorama clips
- Never bypasses Google Sign-In, CAPTCHAs, or credit limits
"""

import asyncio
import base64
import json
import os
import re
import subprocess
import time
from typing import Any, Dict, List, Optional
import urllib.request

import websockets

from config import FLOW_PROFILES_DIR, FLOW_CDP_PORT

FLOW_URL = "https://flow.google.com"
FLOW_LOGIN_URL = "https://accounts.google.com/ServiceLogin?continue=https://flow.google.com/&followup=https://flow.google.com/"


def find_browser_exe() -> Optional[str]:
    candidates = [
        os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%LocalAppData%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"),
        os.path.expandvars(r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"),
    ]
    for p in candidates:
        if p and os.path.exists(p):
            return p
    return None


def sanitize_account_name(name: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9_-]", "", (name or "test").lower().strip())
    return s[:24] or "test"


def list_flow_accounts() -> List[Dict[str, Any]]:
    accounts = []
    if FLOW_PROFILES_DIR.exists():
        for d in sorted(FLOW_PROFILES_DIR.iterdir()):
            if d.is_dir():
                meta_f = d / "account_meta.json"
                meta = {}
                if meta_f.exists():
                    try:
                        meta = json.loads(meta_f.read_text(encoding="utf-8"))
                    except Exception:
                        pass
                has_cookies = (d / "Default" / "Network" / "Cookies").exists() or (d / "Default" / "Cookies").exists()
                accounts.append({
                    "name": d.name,
                    "label": meta.get("label", d.name),
                    "tier": meta.get("tier", "test"),
                    "has_session": has_cookies,
                    "last_checked": meta.get("last_checked"),
                    "credits": meta.get("credits"),
                })
    if not accounts:
        accounts.append({"name": "test", "label": "Test Account (Save Credits)", "tier": "test", "has_session": False})
    return accounts


def save_account_meta(account_name: str, data: Dict[str, Any]):
    acc = sanitize_account_name(account_name)
    prof_dir = FLOW_PROFILES_DIR / acc
    prof_dir.mkdir(parents=True, exist_ok=True)
    meta_f = prof_dir / "account_meta.json"
    cur = {}
    if meta_f.exists():
        try:
            cur = json.loads(meta_f.read_text(encoding="utf-8"))
        except Exception:
            pass
    cur.update(data)
    meta_f.write_text(json.dumps(cur, indent=2), encoding="utf-8")


def _cdp_targets(port: int) -> List[Dict[str, Any]]:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/json", timeout=2.5) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return []


def _port_for_account(account_name: str) -> int:
    acc = sanitize_account_name(account_name)
    meta_f = FLOW_PROFILES_DIR / acc / "account_meta.json"
    if meta_f.exists():
        try:
            meta = json.loads(meta_f.read_text(encoding="utf-8"))
            if isinstance(meta.get("port"), int) and meta["port"] > 1024:
                return meta["port"]
        except Exception:
            pass
    if acc == "test":
        return FLOW_CDP_PORT
    offset = 1 + (sum(ord(c) for c in acc) % 25)
    return FLOW_CDP_PORT + offset


def launch_flow_browser(
    account_name: str = "test",
    tier: str = "test",
    headless: bool = False,
    port: Optional[int] = None,
    open_login: bool = True,
) -> Dict[str, Any]:
    exe = find_browser_exe()
    if not exe:
        return {"success": False, "error": "No Chrome or Edge browser executable found on Windows."}

    acc = sanitize_account_name(account_name)
    cdp_port = port or _port_for_account(acc)
    prof_dir = FLOW_PROFILES_DIR / acc
    prof_dir.mkdir(parents=True, exist_ok=True)
    save_account_meta(acc, {"label": account_name, "tier": tier, "port": cdp_port})

    target_url = FLOW_LOGIN_URL if open_login else FLOW_URL
    existing = _cdp_targets(cdp_port)
    if existing:
        page_targets = [t for t in existing if t.get("type") == "page"]
        cur_url = page_targets[0].get("url", "") if page_targets else existing[0].get("url", "")
        return {
            "success": True,
            "account": acc,
            "port": cdp_port,
            "already_running": True,
            "url": cur_url,
        }

    args = [
        exe,
        f"--user-data-dir={prof_dir}",
        f"--remote-debugging-port={cdp_port}",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-sync",
        "--disable-extensions",
        "--new-window",
        "--disable-blink-features=AutomationControlled",
    ]
    if headless:
        args.append("--headless=new")
    args.append(target_url)

    popen_kwargs: Dict[str, Any] = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    if os.name == "nt":
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        si.wShowWindow = 1
        popen_kwargs["startupinfo"] = si
        popen_kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP

    proc = subprocess.Popen(args, **popen_kwargs)
    for _ in range(20):
        time.sleep(0.35)
        tgs = _cdp_targets(cdp_port)
        if tgs:
            return {"success": True, "account": acc, "port": cdp_port, "pid": proc.pid, "url": tgs[0].get("url", target_url)}
    return {"success": True, "account": acc, "port": cdp_port, "pid": proc.pid, "url": target_url}


async def ensure_flow_login_window(account_name: str = "test", tier: str = "test") -> Dict[str, Any]:
    res = launch_flow_browser(account_name=account_name, tier=tier, headless=False, open_login=True)
    if res.get("already_running"):
        cdp_port = res["port"]
        st = await inspect_flow_status(account_name=account_name, port=cdp_port)
        ws_url = await _pick_flow_ws(cdp_port)
        if ws_url:
            try:
                async with _CDPSession(ws_url) as cdp:
                    await cdp.call("Page.bringToFront")
                    if not st.get("authenticated"):
                        cur = await cdp.eval("location.href") or ""
                        if "accounts.google.com" not in cur:
                            await cdp.call("Page.navigate", {"url": FLOW_LOGIN_URL})
                            res["url"] = FLOW_LOGIN_URL
            except Exception:
                pass
    return res


class _CDPSession:
    def __init__(self, ws_url: str):
        self.ws_url = ws_url
        self.ws = None
        self._id = 0
        self._events: List[Dict[str, Any]] = []

    async def __aenter__(self):
        self.ws = await websockets.connect(self.ws_url, max_size=50 * 1024 * 1024)
        return self

    async def __aexit__(self, *args):
        if self.ws:
            await self.ws.close()

    async def call(self, method: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        self._id += 1
        mid = self._id
        await self.ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        while True:
            raw = await asyncio.wait_for(self.ws.recv(), timeout=60)
            msg = json.loads(raw)
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError(f"CDP {method} error: {msg['error']}")
                return msg.get("result", {})
            elif "method" in msg:
                self._events.append(msg)

    async def wait_event(self, method_name: str, timeout: float = 8.0) -> Optional[Dict[str, Any]]:
        for idx, ev in enumerate(self._events):
            if ev.get("method") == method_name:
                return self._events.pop(idx)
        end_t = time.monotonic() + timeout
        while time.monotonic() < end_t:
            rem = max(0.1, end_t - time.monotonic())
            try:
                raw = await asyncio.wait_for(self.ws.recv(), timeout=rem)
                msg = json.loads(raw)
                if msg.get("method") == method_name:
                    return msg
                if "method" in msg:
                    self._events.append(msg)
            except asyncio.TimeoutError:
                return None
        return None

    async def eval(self, expr: str) -> Any:
        res = await self.call("Runtime.evaluate", {"expression": expr, "returnByValue": True, "awaitPromise": True})
        return res.get("result", {}).get("value")


async def _pick_flow_ws(port: int) -> Optional[str]:
    targets = _cdp_targets(port)
    for t in targets:
        if t.get("type") == "page" and ("flow" in t.get("url", "") or "labs.google" in t.get("url", "") or "accounts.google" in t.get("url", "")):
            return t.get("webSocketDebuggerUrl")
    for t in targets:
        if t.get("type") == "page":
            return t.get("webSocketDebuggerUrl")
    return None


async def inspect_flow_status(account_name: str = "test", port: Optional[int] = None) -> Dict[str, Any]:
    cdp_port = port or _port_for_account(account_name)
    ws_url = await _pick_flow_ws(cdp_port)
    if not ws_url:
        return {"running": False, "authenticated": False, "status": "browser_not_open"}

    async with _CDPSession(ws_url) as cdp:
        info = await cdp.eval("""
        (() => {
            const url = location.href;
            const txt = (document.body?.innerText || '').slice(0, 4000);
            const isAbout = /flow\\.google\\.com\\/about/i.test(url);
            const hasSignIn = isAbout || /accounts\\.google\\.com/i.test(url) || (/sign in/i.test(txt) && !/new project/i.test(txt));
            const hasCaptcha = /verify you are human|captcha|recaptcha/i.test(txt);
            const mCred = txt.match(/(\\d[\\d,]*)\\s*(credits|credit)/i);
            const hasFlowWorkspace = !isAbout && !hasSignIn && /flow|labs\\.google/i.test(url) && (
                /new project|all media|characters|scenes|ingredients/i.test(txt) || !!document.querySelector('.ProseMirror')
            );
            return {
                url,
                hasSignIn,
                hasCaptcha,
                hasFlowWorkspace,
                credits: mCred ? mCred[1] : null,
                title: document.title
            };
        })()
        """)
    if not isinstance(info, dict):
        return {"running": True, "authenticated": False, "status": "inspect_failed"}

    auth = bool(info.get("hasFlowWorkspace") and not info.get("hasSignIn"))
    status = "captcha_blocked" if info.get("hasCaptcha") else ("ready" if auth else "needs_login")
    save_account_meta(account_name, {
        "last_checked": time.strftime("%Y-%m-%d %H:%M:%S"),
        "credits": info.get("credits"),
    })
    return {
        "running": True,
        "authenticated": auth,
        "status": status,
        "url": info.get("url"),
        "credits": info.get("credits"),
    }


async def _prepare_flow_project(cdp: _CDPSession):
    """Enters a Flow project, closes the AI agent side drawer if open, and turns Flow Agent OFF (spark_off)."""
    await cdp.call("Page.enable")
    await cdp.call("DOM.enable")

    # Click 'New project' if still on dashboard
    on_dashboard = await cdp.eval("""
    (() => {
        if (location.pathname.includes('/project/')) return false;
        const b = Array.from(document.querySelectorAll('button, a')).find(x => /new project/i.test(x.innerText || ''));
        if (b) { b.click(); return true; }
        return false;
    })()
    """)
    if on_dashboard:
        for _ in range(16):
            await asyncio.sleep(0.5)
            has_ed = await cdp.eval("!!(location.pathname.includes('/project/') || document.querySelector('button[aria-label=\"Flow Agent\"]'))")
            if has_ed:
                break
        await asyncio.sleep(1.2)

    # Close right AI panel if open so main generator bar stays visible
    await cdp.eval("""
    (() => {
        const closeBtn = Array.from(document.querySelectorAll('button')).find(b => (b.innerText || '').includes('right_panel_close'));
        if (closeBtn) closeBtn.click();
    })()
    """)
    await asyncio.sleep(0.4)

    # Switch to Direct Generator bar (spark -> spark_off)
    await cdp.eval("""
    (() => {
        const ag = document.querySelector('button[aria-label="Flow Agent"]');
        if (ag && !(ag.innerText || '').includes('spark_off')) {
            ag.click();
        }
    })()
    """)
    await asyncio.sleep(0.6)


async def _configure_flow_settings(cdp: _CDPSession, mode: str = "image"):
    """Configures direct generator settings: Image (Nano Banana 2.1, x1, 0 credits) OR Video (Ingredients, 9:16, x1)."""
    await cdp.eval("""
    (() => {
        const hasOpen = Array.from(document.querySelectorAll('button, [role="tab"]'))
            .some(b => /^videocam\\s*video$|^image\\s*image$/i.test((b.innerText || '').trim().replace(/\\s+/g, ' ')) && b.getBoundingClientRect().width > 0);
        if (!hasOpen) {
            const tr = Array.from(document.querySelectorAll('button[aria-label="Settings trigger"]'))
                .find(b => b.getBoundingClientRect().width > 0);
            if (tr) tr.click();
        }
    })()
    """)
    await asyncio.sleep(0.5)

    if mode == "image":
        await cdp.eval("""
        (() => {
            const b = Array.from(document.querySelectorAll('button, [role="tab"]'))
                .find(e => e.getBoundingClientRect().width > 0 && /^image\\s*image$|^image$/i.test((e.innerText || '').trim().replace(/\\s+/g, ' ')));
            if (b) b.click();
        })()
        """)
        await asyncio.sleep(0.3)
        await cdp.eval("""
        (() => {
            const x1 = Array.from(document.querySelectorAll('button, [role="tab"], [role="radio"]'))
                .find(e => e.getBoundingClientRect().width > 0 && /^x1$/i.test((e.innerText || '').trim()));
            if (x1) x1.click();
            const arDrop = Array.from(document.querySelectorAll('button'))
                .find(e => e.getBoundingClientRect().width > 0 && /16:9/i.test(e.innerText || '') && e.getBoundingClientRect().top > 400);
            if (arDrop) arDrop.click();
        })()
        """)
        await asyncio.sleep(0.25)
        await cdp.eval("""
        (() => {
            const p916 = Array.from(document.querySelectorAll('button, [role="menuitem"], [role="option"]'))
                .find(e => e.getBoundingClientRect().width > 0 && /9:16|1:1/i.test(e.innerText || ''));
            if (p916) p916.click();
        })()
        """)
    else:
        await cdp.eval("""
        (() => {
            const b = Array.from(document.querySelectorAll('button, [role="tab"]'))
                .find(e => e.getBoundingClientRect().width > 0 && /^videocam\\s*video$|^video$/i.test((e.innerText || '').trim().replace(/\\s+/g, ' ')));
            if (b) b.click();
        })()
        """)
        await asyncio.sleep(0.3)
        await cdp.eval("""
        (() => {
            const clickExact = (rx) => {
                const el = Array.from(document.querySelectorAll('button, [role="tab"], [role="radio"]'))
                    .find(e => e.getBoundingClientRect().width > 0 && rx.test((e.innerText || '').trim().replace(/\\s+/g, ' ')));
                if (el) { el.click(); return true; }
                return false;
            };
            clickExact(/ingredients/i);
            clickExact(/9:16/i);
            clickExact(/^x1$/i);
        })()
        """)
    await asyncio.sleep(0.4)
    # Close settings popover via Escape
    await cdp.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Escape", "code": "Escape", "windowsVirtualKeyCode": 27})
    await cdp.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Escape", "code": "Escape", "windowsVirtualKeyCode": 27})
    await asyncio.sleep(0.3)


async def _type_prosemirror_and_submit(cdp: _CDPSession, prompt_text: str) -> bool:
    """Clears prompt, inserts text directly into ProseMirror rich editor, and clicks Start generation."""
    await cdp.eval("""
    (() => {
        const clr = Array.from(document.querySelectorAll('button[aria-label="Clear prompt"]'))
            .find(b => b.getBoundingClientRect().width > 0 && b.getBoundingClientRect().left < 680);
        if (clr) clr.click();
    })()
    """)
    await asyncio.sleep(0.25)

    focused = await cdp.eval("""
    (() => {
        const pm = Array.from(document.querySelectorAll('.ProseMirror[contenteditable="true"]'))
            .find(e => e.getBoundingClientRect().width > 0 && e.getBoundingClientRect().left < 680);
        if (!pm) return false;
        pm.click();
        pm.focus();
        const sel = window.getSelection();
        const range = document.createRange();
        range.selectNodeContents(pm);
        sel.removeAllRanges();
        sel.addRange(range);
        return true;
    })()
    """)
    if not focused:
        return False

    await cdp.call("Input.insertText", {"text": prompt_text})
    await asyncio.sleep(0.4)

    submitted = await cdp.eval("""
    (() => {
        const btn = Array.from(document.querySelectorAll('button[aria-label="Start generation"]'))
            .find(b => b.getBoundingClientRect().width > 0 && b.getBoundingClientRect().left < 680);
        if (btn && !btn.disabled) { btn.click(); return true; }
        return false;
    })()
    """)
    return bool(submitted)


async def _attach_character_ingredient(cdp: _CDPSession, sheet_path: str):
    """Clicks Add ingredients -> Upload media using CDP file chooser interception so zero OS dialog appears."""
    if not os.path.exists(sheet_path):
        return
    try:
        await cdp.call("Page.setInterceptFileChooserDialog", {"enabled": True})
        await cdp.eval("""
        (() => {
            const addBtn = Array.from(document.querySelectorAll('button[aria-label="Add ingredients to the prompt box"]'))
                .find(b => b.getBoundingClientRect().width > 0 && b.getBoundingClientRect().left < 680);
            if (addBtn) addBtn.click();
        })()
        """)
        await asyncio.sleep(0.5)
        await cdp.eval("""
        (() => {
            const up = Array.from(document.querySelectorAll('button, [role="menuitem"]'))
                .find(b => /upload media/i.test(b.innerText || ''));
            if (up) up.click();
        })()
        """)
        ev = await cdp.wait_event("Page.fileChooserOpened", timeout=5.0)
        if ev and ev.get("params", {}).get("backendNodeId"):
            await cdp.call("DOM.setFileInputFiles", {
                "backendNodeId": ev["params"]["backendNodeId"],
                "files": [os.path.abspath(sheet_path)],
            })
            await asyncio.sleep(2.0)
        else:
            doc = await cdp.call("DOM.getDocument", {"depth": -1})
            q = await cdp.call("DOM.querySelector", {"nodeId": doc["root"]["nodeId"], "selector": 'input[type="file"]'})
            if q.get("nodeId"):
                await cdp.call("DOM.setFileInputFiles", {"nodeId": q["nodeId"], "files": [os.path.abspath(sheet_path)]})
                await asyncio.sleep(2.0)
    except Exception as e:
        print(f"[!] Flow ingredient attach notice: {e}")
    finally:
        try:
            await cdp.call("Page.setInterceptFileChooserDialog", {"enabled": False})
        except Exception:
            pass


async def generate_character_via_flow(
    character_prompt: str,
    out_path: str,
    account_name: str = "test",
    port: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Uses flow.google.com Image Mode (Nano Banana 2.1, x1, 0 credits!) to create ONLY
    the retro 3D low-poly character turnaround image on a solid dark backdrop.
    """
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    cdp_port = port or _port_for_account(account_name)
    ws_url = await _pick_flow_ws(cdp_port)
    if not ws_url:
        return {"success": False, "status": "browser_not_open", "error": "Open and sign into flow.google.com first."}

    st = await inspect_flow_status(account_name=account_name, port=cdp_port)
    if not st.get("authenticated"):
        return {"success": False, "status": st.get("status", "needs_login"), "error": "Please sign into flow.google.com first."}

    async with _CDPSession(ws_url) as cdp:
        await _prepare_flow_project(cdp)
        await _configure_flow_settings(cdp, mode="image")

        before_imgs = await cdp.eval("""
        (() => Array.from(document.querySelectorAll('img')).map(i => i.currentSrc || i.src).filter(Boolean))()
        """) or []

        if not await _type_prosemirror_and_submit(cdp, character_prompt):
            return {"success": False, "status": "dom_mismatch", "error": "Could not submit character prompt into Flow ProseMirror editor."}

        new_img_src = None
        for _ in range(45):
            await asyncio.sleep(2.0)
            state = await cdp.eval("""
            (() => {
                const txt = document.body?.innerText || '';
                if (/verify you are human|captcha/i.test(txt)) return { err: 'captcha_blocked' };
                const imgs = Array.from(document.querySelectorAll('img'))
                    .filter(i => (i.naturalWidth || 0) >= 256)
                    .map(i => i.currentSrc || i.src)
                    .filter(s => s && (s.startsWith('http') || s.startsWith('blob:') || s.startsWith('data:image')));
                return { imgs };
            })()
            """)
            if isinstance(state, dict) and state.get("err"):
                return {"success": False, "status": state["err"], "error": f"Flow stopped: {state['err']}"}
            imgs = (state or {}).get("imgs", [])
            fresh = [s for s in imgs if s not in before_imgs]
            if fresh:
                new_img_src = fresh[-1]
                break

        if not new_img_src:
            return {"success": False, "status": "timeout", "error": "Timed out waiting for Nano Banana character image from Flow."}

        b64 = await cdp.eval(f"""
        (async () => {{
            const r = await fetch({json.dumps(new_img_src)});
            const b = await r.blob();
            return await new Promise((res) => {{
                const fr = new FileReader();
                fr.onload = () => res(String(fr.result).split(',')[1] || '');
                fr.readAsDataURL(b);
            }});
        }})()
        """)
        if not b64:
            return {"success": False, "status": "download_failed", "error": "Could not download generated character PNG from Flow."}

        with open(out_path, "wb") as f:
            f.write(base64.b64decode(b64))
        return {"success": True, "path": out_path, "engine": "flow-nano-banana-2.1 (0 credits)"}


async def generate_clips_via_flow(
    clips: List[Dict[str, Any]],
    sheet_path: str,
    clips_dir: str,
    account_name: str = "test",
    credit_mode: str = "saver",
    port: Optional[int] = None,
) -> Dict[str, Any]:
    os.makedirs(clips_dir, exist_ok=True)
    cdp_port = port or _port_for_account(account_name)
    ws_url = await _pick_flow_ws(cdp_port)
    if not ws_url:
        launch_flow_browser(account_name=account_name, headless=False, port=cdp_port, open_login=False)
        await asyncio.sleep(2.5)
        ws_url = await _pick_flow_ws(cdp_port)
    if not ws_url:
        return {"success": False, "status": "browser_not_open", "error": "Could not connect to Flow browser."}

    st = await inspect_flow_status(account_name=account_name, port=cdp_port)
    if not st.get("authenticated"):
        return {
            "success": False,
            "status": st.get("status", "needs_login"),
            "error": "Please sign in to flow.google.com in the opened browser window first.",
        }

    downloaded: List[str] = []
    async with _CDPSession(ws_url) as cdp:
        await cdp.call("Browser.setDownloadBehavior", {"behavior": "allow", "downloadPath": os.path.abspath(clips_dir)})
        await _prepare_flow_project(cdp)
        await _configure_flow_settings(cdp, mode="video")

        for clip in clips:
            c_idx = clip["clip_index"]
            out_mp4 = os.path.join(clips_dir, f"clip_{c_idx:02d}.mp4")
            if os.path.exists(out_mp4) and os.path.getsize(out_mp4) > 50_000:
                downloaded.append(out_mp4)
                continue

            await _attach_character_ingredient(cdp, sheet_path)
            before_urls = await cdp.eval("""
            (() => Array.from(document.querySelectorAll('video')).map(v => v.currentSrc || v.src).filter(Boolean))()
            """) or []

            if not await _type_prosemirror_and_submit(cdp, clip["flow_prompt"]):
                return {
                    "success": False,
                    "status": "dom_mismatch",
                    "downloaded": downloaded,
                    "error": f"Could not submit prompt at beat {c_idx}. Inspect Flow UI.",
                }

            new_src = None
            for _ in range(96):
                await asyncio.sleep(2.5)
                state = await cdp.eval("""
                (() => {
                    const txt = document.body?.innerText || '';
                    if (/out of credits|insufficient credits|upgrade/i.test(txt)) return { err: 'out_of_credits' };
                    if (/verify you are human|captcha/i.test(txt)) return { err: 'captcha_blocked' };
                    const vids = Array.from(document.querySelectorAll('video'))
                        .map(v => v.currentSrc || v.src)
                        .filter(s => s && (s.startsWith('http') || s.startsWith('blob:')));
                    return { vids };
                })()
                """)
                if isinstance(state, dict) and state.get("err"):
                    return {"success": False, "status": state["err"], "downloaded": downloaded, "error": f"Flow stopped: {state['err']}"}
                vids = (state or {}).get("vids", [])
                fresh = [v for v in vids if v not in before_urls]
                if fresh:
                    new_src = fresh[-1]
                    break

            if not new_src:
                return {
                    "success": False,
                    "status": "timeout",
                    "downloaded": downloaded,
                    "error": f"Timed out waiting for Flow video at beat {c_idx}. Completed clips preserved.",
                }

            b64 = await cdp.eval(f"""
            (async () => {{
                const r = await fetch({json.dumps(new_src)});
                const b = await r.blob();
                return await new Promise((res) => {{
                    const fr = new FileReader();
                    fr.onload = () => res(String(fr.result).split(',')[1] || '');
                    fr.readAsDataURL(b);
                }});
            }})()
            """)
            if b64:
                with open(out_mp4, "wb") as f:
                    f.write(base64.b64decode(b64))
                downloaded.append(out_mp4)
            else:
                return {"success": False, "status": "download_failed", "downloaded": downloaded, "error": f"Failed saving beat {c_idx}"}

    return {"success": True, "status": "completed", "downloaded": downloaded}
