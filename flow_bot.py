"""
Flow Bot - Multi-Account Edge/Chrome CDP Automation for 2026 flow.google.com
- Uses persistent per-account Edge profiles (.flow_profiles/<account>)
- Stage A (0 Credits): Uses Flow's built-in Nano Banana 2.1 (Image mode, x1) to design CHARACTER-ONLY sheets
- Stage B (Video x1, 9:16, Ingredients): Attaches liked character sheet and renders retro 3D diorama clips
- Never bypasses Google Sign-In, CAPTCHAs, or credit limits
"""

import asyncio
import base64
import glob
import json
import os
import re
import shutil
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


async def _prepare_flow_project(cdp: _CDPSession, fresh_project: bool = False):
    """Enters a Flow project root (creating a fresh project if fresh_project=True), exits lightboxes, closes overlays & AI drawer, sets Flow Agent OFF."""
    await cdp.call("Page.enable")
    await cdp.call("DOM.enable")
    await cdp.call("Page.bringToFront")

    await _close_overlays(cdp)
    await cdp.eval("""
    (() => {
        const back = document.querySelector('button[aria-label="Back button to go to previous page"]');
        if (back && back.getBoundingClientRect().width > 0) back.click();
    })()
    """)
    await asyncio.sleep(0.4)

    if fresh_project:
        await cdp.eval("location.href = 'https://flow.google.com/'")
        for _ in range(18):
            await asyncio.sleep(0.5)
            has_new = await cdp.eval("!!Array.from(document.querySelectorAll('button, a')).find(x => /new project/i.test(x.innerText || ''))")
            if has_new:
                break
        await asyncio.sleep(0.6)

    nav_action = await cdp.eval("""
    (() => {
        if (location.pathname.includes('/collection/')) {
            const m = location.pathname.match(/^\\/project\\/[^\\/]+/);
            if (m) { location.href = location.origin + m[0]; return 'reload_project'; }
        }
        if (location.pathname.includes('/project/')) return 'ok';
        const b = Array.from(document.querySelectorAll('button, a')).find(x => /new project/i.test(x.innerText || ''));
        if (b) { b.click(); return 'new_project'; }
        return 'none';
    })()
    """)
    if nav_action in ("reload_project", "new_project"):
        for _ in range(18):
            await asyncio.sleep(0.5)
            has_ed = await cdp.eval("!!(!location.pathname.includes('/collection/') && document.querySelector('button[aria-label=\"Flow Agent\"]'))")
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


async def _select_nano_banana_pro(cdp: _CDPSession, dropdown_selector: str = '.cdk-overlay-container button'):
    """Selects 'Nano Banana Pro' (first/Pro tier) from the open Nano Banana dropdown."""
    await cdp.eval(f"""
    (() => {{
        const btns = Array.from(document.querySelectorAll({json.dumps(dropdown_selector)}))
            .filter(b => b.getBoundingClientRect().width > 0);
        const modBtn = btns.find(b => /nano banana/i.test(b.innerText || '') && /arrow_drop_down/i.test(b.innerText || ''));
        if (modBtn) modBtn.click();
    }})()
    """)
    await asyncio.sleep(0.35)
    await cdp.eval("""
    (() => {
        const opts = Array.from(document.querySelectorAll('.cdk-overlay-container button, .cdk-overlay-container [role="menuitem"], .cdk-overlay-container [role="option"]'))
            .filter(e => e.getBoundingClientRect().width > 0);
        const pro = opts.find(e => /nano banana pro/i.test(e.innerText || ''));
        if (pro) pro.click();
    })()
    """)
    await asyncio.sleep(0.3)


async def _open_characters_builder(cdp: _CDPSession):
    """Opens Flow's built-in Characters -> New character builder and picks Nano Banana Pro."""
    await cdp.eval("""
    (() => {
        const b = Array.from(document.querySelectorAll('button')).find(x => /characters/i.test(x.innerText || '') && x.getBoundingClientRect().width > 0);
        if (b) b.click();
    })()
    """)
    await asyncio.sleep(0.8)
    await cdp.eval("""
    (() => {
        const b = document.querySelector('button[aria-label="Select model family"]');
        if (b) b.click();
    })()
    """)
    await asyncio.sleep(0.4)
    await cdp.eval("""
    (() => {
        const pro = Array.from(document.querySelectorAll('.cdk-overlay-container button, .cdk-overlay-container [role="menuitem"], .cdk-overlay-container [role="option"]'))
            .find(e => e.getBoundingClientRect().width > 0 && /nano banana pro/i.test(e.innerText || ''));
        if (pro) pro.click();
    })()
    """)
    await asyncio.sleep(0.3)
    await cdp.eval("document.querySelector('.cdk-overlay-backdrop')?.click()")
    await asyncio.sleep(0.25)


async def _close_overlays(cdp: _CDPSession):
    for _ in range(3):
        had = await cdp.eval("""
        (() => {
            const bds = Array.from(document.querySelectorAll('.cdk-overlay-backdrop'));
            if (!bds.length) return false;
            bds[bds.length - 1].click();
            return true;
        })()
        """)
        if not had:
            break
        await asyncio.sleep(0.2)


async def _configure_flow_settings(cdp: _CDPSession, mode: str = "image", video_mode: str = "Ingredients"):
    """Configures direct generator settings: Image (Nano Banana Pro, 9:16, x1) OR Video (Ingredients/Frames, 9:16, x1)."""
    await _close_overlays(cdp)
    await asyncio.sleep(0.35)
    for _ in range(3):
        is_open = await cdp.eval("!!Array.from(document.querySelectorAll('.cdk-overlay-container button[role=\"radio\"]')).find(b => b.getBoundingClientRect().width > 0)")
        if is_open:
            break
        await cdp.eval("""
        (() => {
            const tr = Array.from(document.querySelectorAll('button[aria-label="Settings trigger"]'))
                .find(b => b.getBoundingClientRect().width > 0);
            if (tr) tr.click();
        })()
        """)
        await asyncio.sleep(0.55)

    if mode == "image":
        await cdp.eval("""
        (() => {
            const b = Array.from(document.querySelectorAll('.cdk-overlay-container button[role="radio"]'))
                .find(e => e.getBoundingClientRect().width > 0 && /image/i.test(e.innerText || ''));
            if (b) b.click();
        })()
        """)
        await asyncio.sleep(0.35)
        await _select_nano_banana_pro(cdp)
        await cdp.eval("""
        (() => {
            const x1 = Array.from(document.querySelectorAll('.cdk-overlay-container button, .cdk-overlay-container [role="tab"], .cdk-overlay-container [role="radio"]'))
                .find(e => e.getBoundingClientRect().width > 0 && /^x1$/i.test((e.innerText || '').trim()));
            if (x1) x1.click();
            const arDrop = Array.from(document.querySelectorAll('.cdk-overlay-container button'))
                .find(e => e.getBoundingClientRect().width > 0 && /(16:9|9:16|1:1)/i.test(e.innerText || '') && /arrow_drop_down/i.test(e.innerText || ''));
            if (arDrop && !/9:16/i.test(arDrop.innerText || '')) arDrop.click();
        })()
        """)
        await asyncio.sleep(0.3)
        await cdp.eval("""
        (() => {
            const p916 = Array.from(document.querySelectorAll('.cdk-overlay-container button, .cdk-overlay-container [role="menuitem"], .cdk-overlay-container [role="option"]'))
                .find(e => e.getBoundingClientRect().width > 0 && /9:16/i.test(e.innerText || ''));
            if (p916) p916.click();
        })()
        """)
    else:
        await cdp.eval("""
        (() => {
            const b = Array.from(document.querySelectorAll('.cdk-overlay-container button[role="radio"]'))
                .find(e => e.getBoundingClientRect().width > 0 && /videocam|video/i.test(e.innerText || ''));
            if (b) b.click();
        })()
        """)
        await asyncio.sleep(0.35)
        vm_rx = "/frames/i" if video_mode.lower() == "frames" else "/ingredients/i"
        await cdp.eval(f"""
        (() => {{
            const clickExact = (rx) => {{
                const el = Array.from(document.querySelectorAll('.cdk-overlay-container button, .cdk-overlay-container [role="tab"], .cdk-overlay-container [role="radio"]'))
                    .find(e => e.getBoundingClientRect().width > 0 && rx.test((e.innerText || '').trim().replace(/\\s+/g, ' ')));
                if (el) {{ el.click(); return true; }}
                return false;
            }};
            clickExact({vm_rx});
            clickExact(/9:16/i);
            clickExact(/^x1$/i);
        }})()
        """)
        await asyncio.sleep(0.3)
        # Switch Video model to Omni 1.1 Flash (12-15 credits instead of Omni 1.2 Flash 24 credits)
        await cdp.eval("""
        (() => {
            const modBtn = Array.from(document.querySelectorAll('.cdk-overlay-container button'))
                .find(b => b.getBoundingClientRect().width > 0 && /omni|veo/i.test(b.innerText || '') && /arrow_drop_down/i.test(b.innerText || ''));
            if (modBtn && !/omni 1\\.1/i.test(modBtn.innerText || '')) modBtn.click();
        })()
        """)
        await asyncio.sleep(0.35)
        await cdp.eval("""
        (() => {
            const m1 = Array.from(document.querySelectorAll('.cdk-overlay-container button, .cdk-overlay-container [role="menuitem"], .cdk-overlay-container [role="option"]'))
                .find(e => e.getBoundingClientRect().width > 0 && /omni 1\\.1 flash/i.test(e.innerText || ''));
            if (m1) m1.click();
        })()
        """)
        await asyncio.sleep(0.3)
        # Ensure 10s clip length is selected
        await cdp.eval("""
        (() => {
            const d10 = Array.from(document.querySelectorAll('.cdk-overlay-container button, .cdk-overlay-container [role="radio"], .cdk-overlay-container [role="tab"]'))
                .find(e => e.getBoundingClientRect().width > 0 && /^10s$/i.test((e.innerText || '').trim()));
            if (d10) d10.click();
        })()
        """)
    await asyncio.sleep(0.35)
    await _close_overlays(cdp)
    await asyncio.sleep(0.35)


async def _type_prosemirror_and_submit(cdp: _CDPSession, prompt_text: str) -> bool:
    """Clears prompt, inserts text directly into ProseMirror rich editor, and clicks Start generation."""
    await cdp.eval("""
    (() => {
        const pm = Array.from(document.querySelectorAll('.ProseMirror[contenteditable="true"]'))
            .find(e => e.getBoundingClientRect().width > 0);
        if (!pm) return;
        const pmBox = pm.parentElement?.parentElement || document;
        const clr = Array.from(pmBox.querySelectorAll('button[aria-label="Clear prompt"]'))
            .find(b => b.getBoundingClientRect().width > 0)
            || Array.from(document.querySelectorAll('button[aria-label="Clear prompt"]')).find(b => b.getBoundingClientRect().width > 0);
        if (clr) clr.click();
    })()
    """)
    await asyncio.sleep(0.25)

    focused = await cdp.eval("""
    (() => {
        const pm = Array.from(document.querySelectorAll('.ProseMirror[contenteditable="true"]'))
            .find(e => e.getBoundingClientRect().width > 0);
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
    await asyncio.sleep(0.5)

    btn_rect = await cdp.eval("""
    (() => {
        const btns = Array.from(document.querySelectorAll('button[aria-label="Start generation"]'))
            .filter(b => b.getBoundingClientRect().width > 0 && !b.disabled);
        if (!btns.length) return null;
        const r = btns[0].getBoundingClientRect();
        return { x: r.left + r.width / 2, y: r.top + r.height / 2 };
    })()
    """)
    if not isinstance(btn_rect, dict):
        return False

    # Send real trusted mouse click at exact Start generation coordinates
    await cdp.call("Input.dispatchMouseEvent", {"type": "mousePressed", "x": btn_rect["x"], "y": btn_rect["y"], "button": "left", "clickCount": 1})
    await cdp.call("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": btn_rect["x"], "y": btn_rect["y"], "button": "left", "clickCount": 1})
    await asyncio.sleep(1.5)
    # Verify prompt cleared or started; if still full & button enabled, dispatch one DOM click
    still_there = await cdp.eval("""
    (() => {
        const pm = Array.from(document.querySelectorAll('.ProseMirror[contenteditable="true"]')).find(e => e.getBoundingClientRect().width > 0);
        const btns = Array.from(document.querySelectorAll('button[aria-label="Start generation"]')).filter(b => b.getBoundingClientRect().width > 0 && !b.disabled);
        if (pm && (pm.innerText || '').trim().length > 20 && btns.length) {
            btns[0].click();
            return true;
        }
        return false;
    })()
    """)
    if still_there:
        await asyncio.sleep(1.2)
    return True


async def _attach_character_ingredient(cdp: _CDPSession, sheet_path: str):
    """Clicks Add ingredients -> Upload media using CDP file chooser interception so zero OS dialog appears."""
    if not os.path.exists(sheet_path):
        return
    try:
        await cdp.call("Page.setInterceptFileChooserDialog", {"enabled": True})
        await cdp.eval("""
        (() => {
            const addBtn = Array.from(document.querySelectorAll('button[aria-label="Add ingredients to the prompt box"]'))
                .find(b => b.getBoundingClientRect().width > 0);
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
    Uses flow.google.com built-in Characters -> New character builder with Nano Banana Pro
    to create ONLY the isolated retro 3D character sheet and save it inside Flow's Characters library.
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
        await _open_characters_builder(cdp)

        before_imgs = await cdp.eval("""
        (() => Array.from(document.querySelectorAll('img')).map(i => i.currentSrc || i.src).filter(Boolean))()
        """) or []

        if not await _type_prosemirror_and_submit(cdp, character_prompt):
            return {"success": False, "status": "dom_mismatch", "error": "Could not submit character prompt into Flow Characters editor."}

        new_img_src = None
        for _ in range(45):
            await asyncio.sleep(2.0)
            state = await cdp.eval("""
            (() => {
                const txt = document.body?.innerText || '';
                if (/verify you are human|captcha/i.test(txt)) return { err: 'captcha_blocked' };
                if (/out of credits|insufficient credits/i.test(txt)) return { err: 'out_of_credits' };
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
            return {"success": False, "status": "timeout", "error": "Timed out waiting for Nano Banana Pro character image from Flow."}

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

        # Click 'Done' so Flow stores the character inside its Characters library
        await cdp.eval("""(() => { const d = Array.from(document.querySelectorAll('button')).find(b => /^done$/i.test((b.innerText||'').trim())); if (d) d.click(); })()""")
        return {"success": True, "path": out_path, "engine": "flow-characters-nano-banana-pro"}


async def _download_card_mp4(cdp: _CDPSession, card_index: int, dl_tmp: str, out_mp4: str, seen_urls: set) -> Optional[str]:
    """
    Opens play_circle card[card_index] in Flow, reads its signed video URL, downloads 720p MP4
    via Flow's Download media button into dl_tmp -> out_mp4, and returns back to project view.
    Returns matched CDN URL on success, 'duplicate' if already seen, or None on error.
    """
    pos = await cdp.eval(f"""
    (() => {{
        const icons = Array.from(document.querySelectorAll('*'))
            .filter(e => e.children.length === 0 && (e.innerText || '').trim() === 'play_circle' && e.getBoundingClientRect().width > 0);
        const idx = {card_index};
        if (idx < 0 || idx >= icons.length) return null;
        const r = icons[idx].getBoundingClientRect();
        return {{ x: r.left + r.width / 2, y: r.top + r.height / 2 }};
    }})()
    """)
    if not isinstance(pos, dict):
        return None

    await cdp.call("Input.dispatchMouseEvent", {"type": "mousePressed", "x": pos["x"], "y": pos["y"], "button": "left", "clickCount": 1})
    await cdp.call("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": pos["x"], "y": pos["y"], "button": "left", "clickCount": 1})

    # Wait up to 8s for Download media button inside lightbox
    dl_btn_ready = False
    for _ in range(16):
        await asyncio.sleep(0.5)
        dl_btn_ready = bool(await cdp.eval("!!(document.querySelector('button[aria-label=\"Download media\"]')?.getBoundingClientRect().width > 0)"))
        if dl_btn_ready:
            break
    if not dl_btn_ready:
        await cdp.eval("document.querySelector('button[aria-label=\"Back button to go to previous page\"]')?.click()")
        await asyncio.sleep(0.7)
        return None

    vids = await cdp.eval("Array.from(document.querySelectorAll('video')).map(v => v.currentSrc || v.src).filter(Boolean)") or []
    vid_key = vids[0].split("?")[0] if vids else f"card_{card_index}_{time.time()}"
    if vids and vid_key in seen_urls:
        await cdp.eval("document.querySelector('button[aria-label=\"Back button to go to previous page\"]')?.click()")
        await asyncio.sleep(0.7)
        return "duplicate"

    shutil.rmtree(dl_tmp, ignore_errors=True)
    os.makedirs(dl_tmp, exist_ok=True)
    await cdp.call("Browser.setDownloadBehavior", {"behavior": "allow", "downloadPath": os.path.abspath(dl_tmp)})

    await cdp.eval("document.querySelector('button[aria-label=\"Download media\"]')?.click()")
    await asyncio.sleep(0.7)
    await cdp.eval("""
    (() => {
        const opts = Array.from(document.querySelectorAll('.cdk-overlay-container button, .cdk-overlay-container [role="menuitem"]'));
        const mp4 = opts.find(e => /720p|original size/i.test(e.innerText || '') && !/gif/i.test(e.innerText || ''));
        if (mp4) mp4.click();
    })()
    """)

    dl_file = None
    for _ in range(45):
        await asyncio.sleep(1.0)
        files = [
            f for f in glob.glob(os.path.join(dl_tmp, "*"))
            if not f.endswith(".crdownload") and not f.endswith(".tmp") and os.path.getsize(f) > 50_000
        ]
        if files:
            dl_file = files[0]
            break

    await _close_overlays(cdp)
    await cdp.eval("document.querySelector('button[aria-label=\"Back button to go to previous page\"]')?.click()")
    await asyncio.sleep(0.9)

    if dl_file:
        shutil.move(dl_file, out_mp4)
        seen_urls.add(vid_key)
        return vid_key
    return None


async def generate_clips_via_flow(
    clips: List[Dict[str, Any]],
    sheet_path: str,
    clips_dir: str,
    account_name: str = "test",
    credit_mode: str = "saver",
    port: Optional[int] = None,
) -> Dict[str, Any]:
    os.makedirs(clips_dir, exist_ok=True)
    dl_tmp = os.path.join(clips_dir, "_dl_tmp")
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
    seen_urls: set = set()
    has_existing_clips = any(os.path.exists(os.path.join(clips_dir, f"clip_{c['clip_index']:02d}.mp4")) for c in clips)
    async with _CDPSession(ws_url) as cdp:
        # Start a clean brand-new Flow project when generating from Scene 1 so zero old cards interfere
        await _prepare_flow_project(cdp, fresh_project=(not has_existing_clips))

        for clip in clips:
            c_idx = clip["clip_index"]
            out_mp4 = os.path.join(clips_dir, f"clip_{c_idx:02d}.mp4")
            if os.path.exists(out_mp4) and os.path.getsize(out_mp4) > 50_000:
                downloaded.append(out_mp4)
                continue

            print(f"[Flow] Configuring & submitting Scene {c_idx}/{len(clips)} (Omni 1.1 Flash · 10s · 9:16 · x1)...", flush=True)
            await _configure_flow_settings(cdp, mode="video", video_mode="Ingredients")
            before_state = await cdp.eval("""
            (() => ({
                cards: Array.from(document.querySelectorAll('*')).filter(e => e.children.length === 0 && (e.innerText || '').trim() === 'play_circle' && e.getBoundingClientRect().width > 0).length
            }))()
            """) or {"cards": 0}
            before_cards = int(before_state.get("cards", 0))

            if not await _type_prosemirror_and_submit(cdp, clip["flow_prompt"]):
                return {
                    "success": False,
                    "status": "dom_mismatch",
                    "downloaded": downloaded,
                    "error": f"Could not submit prompt at scene {c_idx}. Inspect Flow UI.",
                }

            ready = False
            for poll_i in range(110):
                await asyncio.sleep(2.5)
                state = await cdp.eval("""
                (() => {
                    const txt = document.body?.innerText || '';
                    if (/out of credits|insufficient credits/i.test(txt)) return { err: 'out_of_credits' };
                    if (/verify you are human|complete the captcha|recaptcha.*failed/i.test(txt)) return { err: 'captcha_blocked' };
                    const cards = Array.from(document.querySelectorAll('*'))
                        .filter(e => e.children.length === 0 && (e.innerText || '').trim() === 'play_circle' && e.getBoundingClientRect().width > 0).length;
                    return { cards };
                })()
                """)
                if isinstance(state, dict) and state.get("err"):
                    return {"success": False, "status": state["err"], "downloaded": downloaded, "error": f"Flow stopped at scene {c_idx}: {state['err']}"}
                cur_cards = int((state or {}).get("cards", 0))
                # Wait at least 12.5s (5 polls) AND ensure a brand-new play_circle card appeared!
                if poll_i >= 5 and cur_cards > before_cards:
                    ready = True
                    await asyncio.sleep(2.0)
                    break

            if not ready:
                return {
                    "success": False,
                    "status": "timeout",
                    "downloaded": downloaded,
                    "error": f"Timed out waiting for Flow video at scene {c_idx}. Completed clips preserved.",
                }

            cur_total = int(await cdp.eval("Array.from(document.querySelectorAll('*')).filter(e => e.children.length === 0 && (e.innerText || '').trim() === 'play_circle' && e.getBoundingClientRect().width > 0).length") or 1)
            res_dl = await _download_card_mp4(cdp, 0, dl_tmp, out_mp4, seen_urls)
            if res_dl == "duplicate" and cur_total > 1:
                res_dl = await _download_card_mp4(cdp, cur_total - 1, dl_tmp, out_mp4, seen_urls)

            if res_dl and res_dl != "duplicate" and os.path.exists(out_mp4):
                downloaded.append(out_mp4)
                print(f"[Flow] Saved Scene {c_idx}/{len(clips)} -> {out_mp4}", flush=True)
            else:
                return {
                    "success": False,
                    "status": "download_failed",
                    "downloaded": downloaded,
                    "error": f"Flow generated scene {c_idx}, but downloading 720p MP4 failed.",
                }

    shutil.rmtree(dl_tmp, ignore_errors=True)
    return {"success": True, "status": "completed", "downloaded": downloaded}


async def list_live_flow_media(account_name: str = "test", port: Optional[int] = None) -> Dict[str, Any]:
    """Lists generated images & videos currently visible in the user's open Flow browser tab."""
    cdp_port = port or _port_for_account(account_name)
    ws_url = await _pick_flow_ws(cdp_port)
    if not ws_url:
        return {"success": False, "images": [], "videos": [], "error": "Flow browser not open."}
    async with _CDPSession(ws_url) as cdp:
        res = await cdp.eval("""
        (() => {
            const imgs = Array.from(document.querySelectorAll('img'))
                .filter(i => (i.naturalWidth || 0) >= 256)
                .map(i => i.currentSrc || i.src)
                .filter(s => s && (s.startsWith('http') || s.startsWith('blob:') || s.startsWith('data:image')));
            const vids = Array.from(document.querySelectorAll('video'))
                .map(v => v.currentSrc || v.src)
                .filter(s => s && (s.startsWith('http') || s.startsWith('blob:')));
            return { images: Array.from(new Set(imgs)), videos: Array.from(new Set(vids)), url: location.href };
        })()
        """)
        if not isinstance(res, dict):
            return {"success": False, "images": [], "videos": [], "error": "Could not inspect Flow tab."}
        return {"success": True, **res}


async def pull_latest_image_from_flow(out_path: str, account_name: str = "test", port: Optional[int] = None) -> Dict[str, Any]:
    """Pulls the newest generated large image from the open Flow tab into out_path."""
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    cdp_port = port or _port_for_account(account_name)
    ws_url = await _pick_flow_ws(cdp_port)
    if not ws_url:
        return {"success": False, "error": "Flow browser not open."}
    async with _CDPSession(ws_url) as cdp:
        info = await list_live_flow_media(account_name=account_name, port=cdp_port)
        imgs = info.get("images") or []
        if not imgs:
            return {"success": False, "error": "No generated image found yet in the open Flow tab."}
        src = imgs[-1]
        b64 = await cdp.eval(f"""
        (async () => {{
            const r = await fetch({json.dumps(src)});
            const b = await r.blob();
            return await new Promise((res) => {{
                const fr = new FileReader();
                fr.onload = () => res(String(fr.result).split(',')[1] || '');
                fr.readAsDataURL(b);
            }});
        }})()
        """)
        if not b64:
            return {"success": False, "error": "Failed reading image from Flow tab."}
        with open(out_path, "wb") as f:
            f.write(base64.b64decode(b64))
        return {"success": True, "path": out_path, "engine": "flow-pulled-from-tab"}


async def pull_videos_from_flow(clips_dir: str, max_clips: int = 12, account_name: str = "test", port: Optional[int] = None) -> Dict[str, Any]:
    """Pulls all completed video cards visible in the open Flow tab via Download media -> 720p MP4."""
    os.makedirs(clips_dir, exist_ok=True)
    dl_tmp = os.path.join(clips_dir, "_dl_tmp")
    cdp_port = port or _port_for_account(account_name)
    ws_url = await _pick_flow_ws(cdp_port)
    if not ws_url:
        return {"success": False, "downloaded": [], "error": "Flow browser not open."}
    async with _CDPSession(ws_url) as cdp:
        await _prepare_flow_project(cdp)
        total = int(await cdp.eval("Array.from(document.querySelectorAll('*')).filter(e => e.children.length === 0 && (e.innerText || '').trim() === 'play_circle' && e.getBoundingClientRect().width > 0).length") or 0)
        if total == 0:
            return {"success": False, "downloaded": [], "error": "No generated videos found yet in the open Flow tab."}
        saved: List[str] = []
        seen: set = set()
        # Oldest-to-newest or grid order (take up to max_clips)
        indices = list(range(min(total, max_clips)))
        for idx, card_i in enumerate(indices, start=1):
            out_mp4 = os.path.join(clips_dir, f"clip_{idx:02d}.mp4")
            key = await _download_card_mp4(cdp, card_i, dl_tmp, out_mp4, seen)
            if key and key != "duplicate" and os.path.exists(out_mp4):
                saved.append(out_mp4)
        shutil.rmtree(dl_tmp, ignore_errors=True)
        return {"success": bool(saved), "downloaded": saved}


async def prefill_prompt_in_flow(prompt_text: str, mode: str = "video", account_name: str = "test", sheet_path: str = "", port: Optional[int] = None) -> Dict[str, Any]:
    """Configures Flow Video (Ingredients, 9:16, x1) + inserts full locked character/env prompt into ProseMirror."""
    cdp_port = port or _port_for_account(account_name)
    ws_url = await _pick_flow_ws(cdp_port)
    if not ws_url:
        return {"success": False, "error": "Flow browser not open."}
    async with _CDPSession(ws_url) as cdp:
        await _prepare_flow_project(cdp)
        await _configure_flow_settings(cdp, mode="video" if mode != "image" else "image", video_mode="Ingredients")
        await cdp.eval("""
        (() => {
            const pm = Array.from(document.querySelectorAll('.ProseMirror[contenteditable="true"]'))
                .find(e => e.getBoundingClientRect().width > 0);
            if (!pm) return;
            const clr = Array.from(document.querySelectorAll('button[aria-label="Clear prompt"]')).find(b => b.getBoundingClientRect().width > 0);
            if (clr) clr.click();
        })()
        """)
        await asyncio.sleep(0.25)
        focused = await cdp.eval("""
        (() => {
            const pm = Array.from(document.querySelectorAll('.ProseMirror[contenteditable="true"]'))
                .find(e => e.getBoundingClientRect().width > 0);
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
        if focused:
            await cdp.call("Input.insertText", {"text": prompt_text})
        return {"success": bool(focused)}

