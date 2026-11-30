import os, sys, json, py_compile
sys.path.insert(0, os.path.abspath("."))

for f in ("story_director.py", "toon_cast.py", "blender_toon_world.py", "audio_studio.py", "server.py"):
    py_compile.compile(f, doraise=True)
print("[+] py_compile clean")

import story_director
import audio_studio
import blender_toon_world

# Refresh vault scripts with complete story + visual_cues
s_hitler = story_director.synthesize_local_procedural_script(
    "how hitler influenced its people", style="night_file_3d", duration="viral_35s", seamless_loop=True, hook_type="paradox"
)
s_bank = story_director.synthesize_local_procedural_script(
    "The man who bought an entire bank for $1", style="tall_tale_3d", duration="viral_35s", seamless_loop=True, hook_type="paradox"
)
vault_path = os.path.join("output", "scripts_vault.json")
with open(vault_path, "w", encoding="utf-8") as f:
    json.dump([s_hitler, s_bank], f, indent=2)
print("[+] Updated scripts_vault.json with complete 6-beat stories")
print("Hitler word_count:", s_hitler["word_count"])
print("Hitler narration:", s_hitler["full_narration"])

# Generate fresh mastered audio + Whisper word timings
mix_wav, ass_path, dur, words, beat_timings = audio_studio.produce_studio_audio_and_subtitles(
    s_hitler, s_hitler["full_narration"], s_hitler["id"], voice_preset="kokoro_studio"
)
print("[+] Audio duration:", round(dur, 2), "beats:", {k: (round(v[0], 2), round(v[1], 2)) for k, v in beat_timings.items()})

# Monkey-patch subprocess.run temporarily so we only build scene.py + assets, then run stills!
orig_run = blender_toon_world.subprocess.run
def skip_full_render(cmd, **kw):
    class R:
        returncode = 0
        stderr = ""
    return R()

blender_toon_world.subprocess.run = skip_full_render
blender_toon_world.render_blender_toon_world(s_hitler, dur, words=words, beat_timings=beat_timings)
blender_toon_world.subprocess.run = orig_run

scene_py = os.path.abspath(os.path.join("output", f"scene_{s_hitler['id']}.py"))
with open(scene_py, "r", encoding="utf-8") as f:
    src = f.read()

# Swap full animation render for 6 beat inspection stills
FPS = 30
def bt_f(name, frac):
    if name in beat_timings:
        return max(2, int(round(beat_timings[name][0] * FPS)) + 6)
    return max(2, int(round(frac * dur * FPS)))

f1 = 15
f2 = bt_f("setting", 0.16)
f3a = bt_f("escalation", 0.34)
f3b = f3a + max(25, (bt_f("mystery", 0.56) - f3a) // 2)
f4 = bt_f("mystery", 0.56)
f5 = bt_f("pivot", 0.72) + 12

still_dir = os.path.abspath(os.path.join("scratch", "inspect_frames"))
os.makedirs(still_dir, exist_ok=True)
still_py = os.path.abspath(os.path.join("scratch", "render_beat_stills.py"))

marker = 'bpy.ops.render.render(animation=True)'
inject = f"""
scene.render.image_settings.file_format = 'JPEG'
scene.render.image_settings.quality = 92
for fr, fn in [({f1}, 'v2_hook.jpg'), ({f2}, 'v2_hyperinflation.jpg'), ({f3a}, 'v2_rally.jpg'), ({f3b}, 'v2_books.jpg'), ({f4}, 'v2_mystery.jpg'), ({f5}, 'v2_radio.jpg')]:
    scene.frame_set(min(scene.frame_end, max(1, fr)))
    scene.render.filepath = r"{still_dir}" + "\\\\" + fn
    bpy.ops.render.render(write_still=True)
"""
with open(still_py, "w", encoding="utf-8") as f:
    f.write(src.replace(marker, inject))

print(f"[*] Rendering 6 beat stills in Blender 4.2: frames {(f1, f2, f3a, f3b, f4, f5)}...")
res = orig_run([blender_toon_world.BLENDER_EXE, "--background", "--python", still_py], capture_output=True, text=True)
print("Blender exit:", res.returncode)
if res.returncode != 0:
    print(res.stderr[-800:])
