import json
import os
import sys
import subprocess
import time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import imageio_ffmpeg
from config import OUTPUT_DIR
import topic_scenes
import story_director

vault_path = os.path.join(str(OUTPUT_DIR), "scripts_vault.json")
existing = []
if os.path.exists(vault_path):
    try:
        with open(vault_path, "r", encoding="utf-8") as f:
            existing = json.load(f)
    except Exception:
        existing = []

custom_10 = topic_scenes.get_custom_10_scripts()
custom_ids = {s["id"] for s in custom_10}
merged = [s for s in existing if s.get("id") not in custom_ids] + custom_10
with open(vault_path, "w", encoding="utf-8") as f:
    json.dump(merged, f, indent=2, ensure_ascii=False)
print(f"[+] Saved {len(merged)} scripts to {vault_path} (including {len(custom_10)} custom topics)")

t0 = time.time()
s1 = custom_10[0]
mp4_path = story_director.render_script_video(s1, voice_preset="kokoro_studio")
dt = time.time() - t0
print(f"[+] Video #1 rendered in {dt:.1f}s -> {mp4_path} ({os.path.getsize(mp4_path)/1024/1024:.2f} MB)")

# Extract 5 beat inspection stills into scratch/
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
strip_dir = os.path.join(os.path.dirname(__file__), "v1_stills")
os.makedirs(strip_dir, exist_ok=True)
for tag, ts in [("hook", 1.5), ("set", 9.0), ("esc", 20.0), ("piv", 36.0), ("pay", 50.0)]:
    out_png = os.path.join(strip_dir, f"c1_{tag}.png")
    subprocess.run([ffmpeg, "-y", "-ss", str(ts), "-i", mp4_path, "-frames:v", "1", out_png],
                   capture_output=True)
print("[+] Stills saved in", strip_dir)
