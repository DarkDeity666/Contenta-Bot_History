"""
Multi-Server Launcher for Time Riddles Retro 3D Flow Studio
Starts 3 clean isolated servers together:
  1. flow_server.py    -> http://127.0.0.1:54881  (Google Flow Gmail & Media Pull/Gen)
  2. youtube_server.py -> http://127.0.0.1:54882  (Separate YouTube Gmail OAuth & Upload)
  3. server.py         -> http://localhost:54880  (Main Studio UI, Audio & FFmpeg Editor)
"""

import os
import subprocess
import sys
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def _stop_stale_studio_processes():
    """Safely stops any previously running server.py / flow_server.py / youtube_server.py in this folder."""
    if sys.platform != "win32":
        return
    try:
        ps = (
            "Get-CimInstance Win32_Process | Where-Object { "
            "$_.Name -like 'python*' -and ($_.CommandLine -match 'server\\.py|flow_server\\.py|youtube_server\\.py') "
            "} | Select-Object -ExpandProperty ProcessId"
        )
        out = subprocess.check_output(["powershell", "-NoProfile", "-Command", ps], text=True, stderr=subprocess.DEVNULL)
        for line in out.splitlines():
            line = line.strip()
            if line.isdigit():
                pid = int(line)
                if pid != os.getpid():
                    subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True)
                    time.sleep(0.3)
    except Exception:
        pass


def main():
    _stop_stale_studio_processes()
    py = sys.executable
    procs = []
    services = [
        ("Flow Server (:54881)", "flow_server.py"),
        ("YouTube Server (:54882)", "youtube_server.py"),
        ("Studio Editor UI (:54880)", "server.py"),
    ]
    print("[*] Launching 3-Server Studio Architecture...")
    try:
        for label, script in services:
            p = subprocess.Popen([py, str(BASE_DIR / script)], cwd=str(BASE_DIR))
            procs.append((label, p))
            print(f"    + Started {label} (PID {p.pid})")
            time.sleep(0.6)

        print("\n[+] Studio Ready! Open http://localhost:54880 in your browser. Press Ctrl+C to stop all 3 servers.\n")
        while True:
            for label, p in procs:
                if p.poll() is not None:
                    print(f"[!] {label} exited with code {p.returncode}")
                    return
            time.sleep(1.5)
    except KeyboardInterrupt:
        print("\n[*] Shutting down all 3 servers...")
    finally:
        for _, p in procs:
            if p.poll() is None:
                p.terminate()
        for _, p in procs:
            try:
                p.wait(timeout=4)
            except Exception:
                p.kill()


if __name__ == "__main__":
    main()
