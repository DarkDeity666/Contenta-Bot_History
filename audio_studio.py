"""
Audio Studio - Polished Kokoro v1.0 / Neural Voiceover + Broadcast Vocal DSP + Whisper Exact Word Sync
Directly leverages scratch/claude-animated-shorts/templates/audio (dsp.py, instruments.py, sfx_gen.py):
- Clean phonetic normalization + blended Kokoro v1.0 narration (or optional edge-tts Brian Neural)
- Studio broadcast vocal chain: 85 Hz HPF, warmth/presence EQ, de-esser, smooth RMS compressor (~2.5 LU LRA)
- Faster-Whisper alignment + script-word spell repair so kinetic captions never show ASR typos
- Exact spoken beat timestamps returned for frame-locked Blender camera cuts & character lip-sync
- Style-matched procedural music + Foley SFX mastered cleanly to -15.0 LUFS / <= -1.2 dBTP
"""

import os
import sys
import re
import math
import subprocess
import difflib
from typing import Dict, Any, List, Tuple
import numpy as np
from scipy import ndimage, signal
import soundfile as sf
import imageio_ffmpeg

from config import BASE_DIR, OUTPUT_DIR, ASSETS_DIR

CLAUDE_AUDIO_DIR = os.path.abspath(os.path.join(str(BASE_DIR), "scratch", "claude-animated-shorts", "templates", "audio"))
if CLAUDE_AUDIO_DIR not in sys.path:
    sys.path.insert(0, CLAUDE_AUDIO_DIR)

import dsp
import instruments as I
import sfx_gen as S

SR = dsp.SR  # 48000 Hz
TARGET_LUFS = -15.0
CEIL_DBTP = -1.2

KOKORO_MODEL = os.path.join(str(ASSETS_DIR), "models", "kokoro", "kokoro-v1.0.onnx")
KOKORO_VOICES = os.path.join(str(ASSETS_DIR), "models", "kokoro", "voices-v1.0.bin")

VOICE_PRESETS = {
    "kokoro_studio": {"label": "Kokoro Studio Narrator (Warm Blend)", "engine": "kokoro", "blend": [("am_fenrir", 0.65), ("am_echo", 0.35)], "speed": 1.14},
    "kokoro_fenrir": {"label": "Kokoro Deep Storyteller (Fenrir)", "engine": "kokoro", "blend": [("am_fenrir", 1.0)], "speed": 1.14},
    "kokoro_fable": {"label": "Kokoro British Storyteller (Fable)", "engine": "kokoro", "blend": [("bm_fable", 1.0)], "speed": 1.13},
    "kokoro_george": {"label": "Kokoro Documentary (George)", "engine": "kokoro", "blend": [("bm_george", 1.0)], "speed": 1.14},
    "edge_brian": {"label": "Microsoft Neural Brian (Online)", "engine": "edge", "voice": "en-US-BrianMultilingualNeural", "rate": "+14%"},
}

_kokoro_inst = None
_whisper_inst = None

_PRONUNCIATION_MAP = [
    (r"\bWeimar\b", "Vie-mar"),
    (r"\bVolksempfänger\b", "Volks-emp-fanger"),
    (r"\bVolksempfanger\b", "Volks-emp-fanger"),
    (r"\bTriboulet\b", "Tree-boo-lay"),
    (r"\bCaligula\b", "Cuh-lig-yoo-luh"),
    (r"\bSuetonius\b", "Swe-toe-nee-us"),
    (r"\bGoebbels\b", "Ger-buhls"),
    (r"\bBrantôme\b", "Brahn-tome"),
    (r"\bstrychnine\b", "strik-nine"),
    (r"\bCleopatra VII\b", "Cleopatra the Seventh"),
    (r"\bPtolemaic\b", "Tahl-uh-may-ik"),
    (r"\bKhufu\b", "Koo-foo"),
    (r"\bBCE\b", "B C E"),
    (r"\bTunguska\b", "Tun-goose-kuh"),
    (r"\bGjermundbu\b", "Yehr-mund-boo"),
    (r"\bLyme Regis\b", "Lime Ree-jiss"),
    (r"\bichthyosaur\b", "ik-thee-uh-sor"),
    (r"\bplesiosaur\b", "plee-see-uh-sor"),
    (r"\bAntikythera\b", "An-tih-kih-thee-ruh"),
    (r"\bBazalgette\b", "Bahz-uhl-jet"),
    (r"\bTenochtitlan\b", "Teh-noch-teet-lahn"),
    (r"\bMexica\b", "Meh-shee-kah"),
    (r"\bTexcoco\b", "Tehs-ko-ko"),
]


def ensure_kokoro_models():
    """Auto-downloads Kokoro v1.0 ONNX & voices on first run if missing (keeps Git repo lightweight)."""
    model_dir = os.path.dirname(KOKORO_MODEL)
    os.makedirs(model_dir, exist_ok=True)
    urls = {
        KOKORO_MODEL: "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx",
        KOKORO_VOICES: "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin",
    }
    import urllib.request
    for dest, url in urls.items():
        if not os.path.exists(dest) or os.path.getsize(dest) < 1_000_000:
            print(f"[*] Downloading Kokoro voice asset: {os.path.basename(dest)}...")
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=180) as resp, open(dest, "wb") as f:
                while True:
                    chunk = resp.read(1024 * 256)
                    if not chunk:
                        break
                    f.write(chunk)


def get_kokoro():
    global _kokoro_inst
    if _kokoro_inst is None:
        try:
            ensure_kokoro_models()
        except Exception as e:
            print(f"[!] Kokoro download notice: {e}")
        if os.path.exists(KOKORO_MODEL) and os.path.exists(KOKORO_VOICES):
            from kokoro_onnx import Kokoro
            _kokoro_inst = Kokoro(KOKORO_MODEL, KOKORO_VOICES)
    return _kokoro_inst


def get_whisper():
    global _whisper_inst
    if _whisper_inst is None:
        from faster_whisper import WhisperModel
        _whisper_inst = WhisperModel("tiny", device="cpu", compute_type="int8")
    return _whisper_inst


def prepare_tts_text(text: str) -> str:
    """Normalizes punctuation and tricky historical names so TTS speaks cleanly without slurs."""
    s = text.replace("—", ", ").replace("–", ", ").replace("…", "...").replace("’", "'").replace("“", '"').replace("”", '"')
    s = re.sub(r"\s*,\s*,+", ", ", s)
    s = re.sub(r"\s+", " ", s).strip()
    for pat, repl in _PRONUNCIATION_MAP:
        s = re.sub(pat, repl, s, flags=re.IGNORECASE)
    return s


def _biquad_peaking(f0: float, db_gain: float, q: float, sr: int) -> np.ndarray:
    A = 10.0 ** (db_gain / 40.0)
    w0 = 2.0 * math.pi * f0 / sr
    alpha = math.sin(w0) / (2.0 * q)
    cw = math.cos(w0)
    b0 = 1.0 + alpha * A
    b1 = -2.0 * cw
    b2 = 1.0 - alpha * A
    a0 = 1.0 + alpha / A
    a1 = -2.0 * cw
    a2 = 1.0 - alpha / A
    return np.array([[b0 / a0, b1 / a0, b2 / a0, 1.0, a1 / a0, a2 / a0]], dtype=np.float64)


def process_broadcast_voice(x: np.ndarray, sr: int) -> np.ndarray:
    """Applies studio vocal polish: 85Hz HPF, warmth/presence EQ, de-ess, and smooth broadcast RMS compression."""
    x = np.asarray(x, dtype=np.float64)
    # 1. Remove sub-85 Hz rumble
    sos_hpf = signal.butter(2, 85.0, btype="highpass", fs=sr, output="sos")
    y = signal.sosfilt(sos_hpf, x)

    # 2. Broadcast EQ: chest warmth (+2dB@170Hz), boxiness dip (-1.5dB@420Hz), clarity (+2.4dB@3.3kHz), soft de-ess (-1.8dB@6.8kHz)
    for f0, gdb, q in [(170.0, 2.0, 0.8), (420.0, -1.5, 1.1), (3300.0, 2.4, 1.0), (6800.0, -1.8, 1.4)]:
        y = signal.sosfilt(_biquad_peaking(f0, gdb, q, sr), y)

    # 3. Pre-level so threshold behaves consistently across voices
    rms_in = float(np.sqrt(np.mean(y ** 2))) + 1e-8
    y = y * (0.14 / rms_in)

    # 4. Smooth RMS look-ahead broadcast compressor (tight LRA ~2.5 LU matching STYLE_BIBLE)
    win = max(1, int(0.015 * sr))
    env = np.sqrt(ndimage.uniform_filter1d(y ** 2, win, mode="nearest") + 1e-10)
    env_db = 20.0 * np.log10(env + 1e-8)
    thresh_db = -18.0
    ratio = 3.2
    over = np.maximum(0.0, env_db - thresh_db)
    target_gr_db = -over * (1.0 - 1.0 / ratio)

    # Smooth attack/release on gain curve (decimated to 500 Hz for fast C-speed smoothing)
    ctrl_step = max(1, sr // 500)
    gr_ctrl = target_gr_db[::ctrl_step]
    ka = 1.0 - math.exp(-1.0 / (0.018 * (sr / ctrl_step)))
    kr = 1.0 - math.exp(-1.0 / (0.140 * (sr / ctrl_step)))
    g_sm = np.empty_like(gr_ctrl)
    cur = 0.0
    for i, tgt in enumerate(gr_ctrl):
        cur += (tgt - cur) * (ka if tgt < cur else kr)
        g_sm[i] = cur
    gr_full_db = np.interp(np.arange(len(y)), np.arange(len(gr_ctrl)) * ctrl_step, g_sm)
    y = y * (10.0 ** (gr_full_db / 20.0))

    # 5. Soft saturation safety & consistent peak normalization
    pk = float(np.max(np.abs(y)))
    if pk > 1e-6:
        y = np.tanh(y * (0.90 / pk) * 1.08) * 0.88
    return y


def trim_long_gaps(samples: np.ndarray, sr: int, max_gap_s: float = 0.20, target_gap_s: float = 0.11, thresh: float = 0.014) -> np.ndarray:
    """Smoothly compresses dead pauses > max_gap_s with 20ms cosine crossfades (zero clicks, natural rhythm)."""
    pk = float(np.max(np.abs(samples))) or 1.0
    norm = samples / pk
    win = max(1, int(0.025 * sr))
    env = np.convolve(np.abs(norm), np.ones(win) / win, mode="same")
    is_speech = env > thresh

    pad_n = int(0.075 * sr)
    is_speech = ndimage.binary_dilation(is_speech, structure=np.ones(pad_n * 2 + 1))

    idx = np.flatnonzero(is_speech)
    if len(idx) == 0:
        return samples
    start = max(0, idx[0] - int(0.025 * sr))
    end = min(len(samples), idx[-1] + int(0.09 * sr))
    samples = samples[start:end]
    is_speech = is_speech[start:end]

    max_n = int(max_gap_s * sr)
    keep_n = int(target_gap_s * sr)
    xfade = max(1, int(0.018 * sr))
    chunks = []
    i, n = 0, len(samples)
    while i < n:
        j = i
        flag = is_speech[i]
        while j < n and is_speech[j] == flag:
            j += 1
        seg = samples[i:j]
        if not flag and len(seg) > max_n:
            h1 = keep_n // 2
            h2 = keep_n - h1
            left = seg[:h1].copy()
            right = seg[-h2:].copy()
            fade = np.linspace(1.0, 0.0, min(xfade, len(left)))
            left[-len(fade):] *= fade
            fade2 = np.linspace(0.0, 1.0, min(xfade, len(right)))
            right[:len(fade2)] *= fade2
            chunks.append(np.concatenate([left, right]))
        else:
            chunks.append(seg)
        i = j
    return np.concatenate(chunks) if chunks else samples


def _crossfade_concat(segments: List[np.ndarray], fade_samples: int) -> np.ndarray:
    if not segments:
        return np.zeros(1, dtype=np.float64)
    out = segments[0].copy()
    for nxt in segments[1:]:
        f = min(fade_samples, len(out) // 3, len(nxt) // 3)
        if f > 8:
            w = np.linspace(0.0, 1.0, f)
            out[-f:] = out[-f:] * (1.0 - w) + nxt[:f] * w
            out = np.concatenate([out, nxt[f:]])
        else:
            out = np.concatenate([out, nxt])
    return out


def synthesize_voice(text: str, wav_48k_path: str, voice_preset: str = "kokoro_studio", speed_override: float = None) -> float:
    """Synthesizes studio-grade narration using selected preset, applies broadcast DSP, and writes 48kHz WAV."""
    preset = VOICE_PRESETS.get(voice_preset, VOICE_PRESETS["kokoro_studio"])
    tts_text = prepare_tts_text(text)

    if preset["engine"] == "edge":
        try:
            import asyncio
            import edge_tts
            tmp_mp3 = wav_48k_path + ".tmp.mp3"
            asyncio.run(edge_tts.Communicate(tts_text, preset["voice"], rate=preset.get("rate", "+14%"), pitch="-1Hz").save(tmp_mp3))
            ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
            subprocess.run([ffmpeg, "-y", "-i", tmp_mp3, "-ar", str(SR), "-ac", "1", wav_48k_path],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if os.path.exists(tmp_mp3):
                os.remove(tmp_mp3)
            data, _ = sf.read(wav_48k_path)
            data = trim_long_gaps(np.asarray(data, dtype=np.float64), SR, max_gap_s=0.22, target_gap_s=0.12)
            data = process_broadcast_voice(data, SR)
            sf.write(wav_48k_path, data, SR, subtype="PCM_16")
            return len(data) / SR
        except Exception as e:
            print(f"[!] Edge-TTS offline/unavailable ({e}), seamlessly using Kokoro Studio Blend...")
            preset = VOICE_PRESETS["kokoro_studio"]

    k = get_kokoro()
    if k is not None:
        # Build single or blended Kokoro speaker embedding
        style_vec = None
        for v_name, weight in preset.get("blend", [("am_fenrir", 0.65), ("am_echo", 0.35)]):
            vec = k.get_voice_style(v_name)
            style_vec = vec * weight if style_vec is None else (style_vec + vec * weight)

        # Generate sentence-by-sentence for fresher inflection & fewer long-context slurs
        sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', tts_text) if s.strip()]
        if not sentences:
            sentences = [tts_text]

        sr_in = 24000
        parts = []
        gap_s = np.zeros(int(0.085 * sr_in), dtype=np.float64)
        for idx, sent in enumerate(sentences):
            sp = speed_override if speed_override else preset.get("speed", 1.14)
            seg, sr_in = k.create(sent, voice=style_vec, speed=sp, lang="en-us", sentence_pause=0.10, clause_pause=0.04)
            seg = trim_long_gaps(np.asarray(seg, dtype=np.float64), sr_in, max_gap_s=0.18, target_gap_s=0.10)
            parts.append(seg)
            if idx < len(sentences) - 1:
                parts.append(gap_s)

        samples = _crossfade_concat(parts, int(0.014 * sr_in))
        if sr_in != SR:
            samples = signal.resample_poly(samples, SR, sr_in)
        samples = process_broadcast_voice(samples, SR)
        sf.write(wav_48k_path, samples, SR, subtype="PCM_16")
        return len(samples) / SR

    raise RuntimeError("No TTS engine available (Kokoro model missing and Edge-TTS unavailable).")


def _repair_whisper_spelling(whisper_words: List[Dict[str, Any]], script_text: str) -> List[Dict[str, Any]]:
    """Aligns Whisper timings to exact script tokens so historical names never display ASR typos."""
    clean_tokens = [t.strip() for t in script_text.replace("—", " ").replace("–", " ").split() if t.strip()]
    if not whisper_words or not clean_tokens:
        return whisper_words

    w_norm = [re.sub(r"[^\w']", "", w["word"].lower()) for w in whisper_words]
    c_norm = [re.sub(r"[^\w']", "", t.lower()) for t in clean_tokens]

    sm = difflib.SequenceMatcher(None, w_norm, c_norm)
    repaired: List[Dict[str, Any]] = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                entry = dict(whisper_words[i1 + k])
                entry["word"] = clean_tokens[j1 + k]
                repaired.append(entry)
        elif tag == "replace":
            if (i2 - i1) == (j2 - j1):
                for k in range(i2 - i1):
                    entry = dict(whisper_words[i1 + k])
                    entry["word"] = clean_tokens[j1 + k]
                    repaired.append(entry)
            else:
                t0 = whisper_words[i1]["start"]
                t1 = whisper_words[i2 - 1]["end"]
                span_n = max(1, j2 - j1)
                step = (t1 - t0) / span_n
                for m in range(span_n):
                    repaired.append({
                        "word": clean_tokens[j1 + m],
                        "start": t0 + m * step,
                        "end": t0 + (m + 1) * step,
                    })
        elif tag == "delete":
            # Whisper hallucinated an extra tiny token not in script; skip it
            continue
        elif tag == "insert":
            # Script word missed by Whisper; interpolate cleanly at current timestamp
            t_cur = whisper_words[min(i1, len(whisper_words) - 1)]["start"]
            for m in range(j1, j2):
                repaired.append({"word": clean_tokens[m], "start": t_cur, "end": t_cur + 0.12})
    return repaired


def extract_whisper_words(wav_path: str, script_text: str = "") -> List[Dict[str, Any]]:
    """Extracts exact millisecond word timestamps using Faster-Whisper and repairs spelling against the script."""
    model = get_whisper()
    segs, _ = model.transcribe(wav_path, word_timestamps=True, initial_prompt=script_text[:450] if script_text else None)
    words = []
    for seg in segs:
        for w in seg.words:
            txt = w.word.strip()
            if txt:
                words.append({"word": txt, "start": float(w.start), "end": float(w.end)})
    if script_text:
        words = _repair_whisper_spelling(words, script_text)
    return words


def compute_beat_timings(script: Dict[str, Any], words: List[Dict[str, Any]], duration: float) -> Dict[str, Tuple[float, float]]:
    """Maps spoken screenplay sections onto exact word timestamps (ignoring unspoken optional beats)."""
    narration = (script.get("full_narration") or "").lower()
    beats_order = ["hook", "setting", "escalation", "mystery", "pivot", "payoff", "loop_outro"]
    spoken_beats = []
    for b in beats_order:
        txt = (script.get(b) or "").strip()
        if not txt:
            continue
        # Only allocate words for beats actually included in full_narration
        probe = txt[:28].lower()
        if not narration or probe in narration:
            spoken_beats.append((b, len(txt.replace("—", " ").split())))

    total_script_words = sum(cnt for _, cnt in spoken_beats) or 1
    out: Dict[str, Tuple[float, float]] = {}

    if words and abs(len(words) - total_script_words) <= max(6, int(0.15 * total_script_words)):
        idx = 0
        for b, cnt in spoken_beats:
            start_i = min(idx, len(words) - 1)
            end_i = min(idx + cnt - 1, len(words) - 1)
            out[b] = (float(words[start_i]["start"]), float(words[end_i]["end"]))
            idx += cnt
    else:
        acc = 0.0
        for b, cnt in spoken_beats:
            f0 = acc / total_script_words
            acc += cnt
            f1 = acc / total_script_words
            out[b] = (round(f0 * duration, 3), round(f1 * duration, 3))
    return out


def build_whisper_ass_subtitles(words: List[Dict[str, Any]], fallback_text: str, duration: float, out_ass: str) -> str:
    """Generates exact Whisper-synced kinetic ASS captions with crisp Impact typography & yellow highlights."""
    if not words:
        raw_w = [w.strip() for w in fallback_text.split() if w.strip()]
        step = duration / max(1, len(raw_w))
        words = [{"word": w, "start": i * step, "end": (i + 1) * step} for i, w in enumerate(raw_w)]

    highlight_keywords = {
        "dollar", "bank", "billion", "million", "millions", "navy", "submarines",
        "slapped", "queen", "ocean", "poison", "loophole", "shocking", "free",
        "disaster", "emperor", "1933", "dictator", "freedom", "propaganda",
        "spotlights", "radio", "volksempfänger", "volksempfanger", "voice", "fear",
        "warning", "theater", "repetition", "cheered", "one", "cheap", "secret",
        "obey", "powerless", "thirty", "gold", "death", "banished", "old", "age",
        "wheelbarrows", "bread", "schoolbooks", "obedience", "chains", "crime",
        "cleopatra", "pyramid", "pyramids", "moon", "1969", "4500", "khufu", "history",
        "siberia", "crater", "asteroid", "fireball", "shockwave", "1908", "tunguska",
        "molasses", "23", "21", "1919", "boston", "tsunami", "flood", "smell",
        "viking", "vikings", "horned", "helmet", "helmets", "opera", "horns",
        "ichthyosaur", "fossil", "fossils", "200", "mary", "anning", "five", "12",
        "1904", "marathon", "disqualified", "car", "strychnine", "brandy", "32",
        "antikythera", "shipwreck", "gears", "eclipses", "2000", "calculator",
        "concrete", "roman", "lime", "cracks", "2023", "repair", "water",
        "1858", "stink", "thames", "parliament", "sewers", "cholera", "bazalgette",
        "oxford", "1096", "1325", "tenochtitlan", "aztec", "cactus", "eagle",
    }

    def fmt(s: float) -> str:
        s = max(0.0, s)
        h = int(s // 3600)
        m = int((s % 3600) // 60)
        sec = s % 60
        cs = int((sec - int(sec)) * 100)
        return f"{h}:{m:02d}:{int(sec):02d}.{cs:02d}"

    ass_header = """[Script Info]
Title: Whisper-Synced Viral Kinetic Captions
ScriptType: v4.00+
WrapStyle: 0
ScaledBorderAndShadow: yes
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Impact,80,&H00FFFFFF,&H000000FF,&H00120B16,&H90000000,-1,0,0,0,100,100,1,0,1,6,2,2,48,48,305,1
Style: PunchlineYellow,Impact,88,&H0038D8FF,&H000000FF,&H00120B16,&H90000000,-1,0,0,0,100,100,1,0,1,7,2,2,48,48,300,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    i = 0
    while i < len(words):
        w0 = words[i]
        txt0 = re.sub(r"\W", "", w0["word"].lower())
        # Solo highlight punch words for viral cadence, otherwise crisp 2-word pairs
        if txt0 in highlight_keywords or len(w0["word"]) >= 11 or i + 1 >= len(words):
            chunk = [w0]
            step = 1
        else:
            chunk = [w0, words[i + 1]]
            step = 2

        t_start = chunk[0]["start"]
        t_end = chunk[-1]["end"]
        if i + step < len(words):
            next_start = words[i + step]["start"]
            if next_start - t_end < 0.14:
                t_end = next_start
        if t_end - t_start < 0.14:
            t_end = t_start + 0.14

        raw_txt = " ".join(w["word"] for w in chunk).replace('"', "").replace("'", "’")
        is_hi = any(re.sub(r"\W", "", w["word"].lower()) in highlight_keywords for w in chunk)
        st = "PunchlineYellow" if is_hi else "Default"
        pop = r"{\fscx112\fscy112\t(0,65,\fscx100\fscy100)}"
        events.append(f"Dialogue: 0,{fmt(t_start)},{fmt(t_end)},{st},,0,0,0,,{pop}{raw_txt}")
        i += step

    with open(out_ass, "w", encoding="utf-8") as f:
        f.write(ass_header + "\n".join(events) + "\n")
    return out_ass


def place_stereo(buf: np.ndarray, sig: np.ndarray, t: float, pan_val: float = 0.0, gain: float = 1.0):
    st_sig = dsp.pan(sig, pan_val) if sig.ndim == 1 else sig
    dsp.place(buf, st_sig, t, gain)


def build_procedural_music(dur: float, style: str, is_dark: bool) -> np.ndarray:
    """Synthesizes an original stereo soundtrack using claude-animated-shorts instruments.py."""
    n = dsp.ns(dur)
    buf = np.zeros((2, n))
    r = dsp.rng(2026)

    if is_dark:
        chords = [
            [146.83, 220.00, 261.63],  # Dm7
            [116.54, 174.61, 220.00],  # Bbmaj7
            [196.00, 233.08, 293.66],  # Gm
            [110.00, 164.81, 207.65],  # A
        ]
        bar_dur = 4.0
        t = 0.0
        idx = 0
        while t < dur - 0.5:
            ch = chords[idx % len(chords)]
            seg_d = min(bar_dur, dur - t)
            place_stereo(buf, I.pad(ch, seg_d, vel=0.36, r=r, att=0.45, rel=0.5, warm=750.0), t, gain=0.60)
            place_stereo(buf, I.timpani(ch[0] / 2.0, vel=0.50, r=r, dur=1.4), t, pan_val=-0.1, gain=0.50)
            if t + 2.0 < dur - 0.3:
                place_stereo(buf, I.vibes(ch[2] * 2.0, vel=0.32, r=r, dur=1.4), t + 2.0, pan_val=0.3, gain=0.42)
            t += bar_dur
            idx += 1
        beat = 0.0
        b_i = 0
        while beat < dur - 0.2:
            if b_i % 2 == 0:
                place_stereo(buf, I.snare(vel=0.20, r=r, dur=0.18, snappy=0.7), beat, pan_val=0.15, gain=0.30)
            else:
                place_stereo(buf, I.brush(vel=0.18, r=r, dur=0.16), beat, pan_val=-0.2, gain=0.26)
            beat += 0.5
            b_i += 1
    else:
        q = 0.5
        bass_notes = [58.27, 87.31, 77.78, 87.31]
        mel_notes = [466.16, 523.25, 587.33, 466.16, 392.00, 440.00, 466.16, 349.23]
        beat = 0.0
        b_i = 0
        while beat < dur - 0.2:
            f_bass = bass_notes[(b_i // 2) % len(bass_notes)]
            if b_i % 2 == 0:
                place_stereo(buf, I.brass(f_bass, 0.22, vel=0.42, r=r, kind="tuba"), beat, pan_val=-0.1, gain=0.42)
                place_stereo(buf, I.snare(vel=0.26, r=r, dur=0.20, snappy=0.8), beat, pan_val=0.12, gain=0.30)
            else:
                place_stereo(buf, I.pluck(f_bass * 4.0, vel=0.38, r=r, dur=0.35), beat, pan_val=0.25, gain=0.42)
            if b_i % 4 == 0:
                fm = mel_notes[(b_i // 4) % len(mel_notes)]
                place_stereo(buf, I.glock(fm, vel=0.34, r=r, dur=0.9), beat, pan_val=-0.22, gain=0.38)
            beat += q
            b_i += 1

    ir = dsp.make_ir(0.65, 3800, pre=0.015, hf=1.2)
    wet = dsp.convolve_st(buf, ir)
    buf = 0.85 * buf + 0.15 * wet
    return dsp.fades(buf, 0.02, 0.12)


def build_procedural_sfx(dur: float, is_dark: bool, cut_times: List[float]) -> np.ndarray:
    """Synthesizes Foley & transitions locked to exact beat boundaries using sfx_gen.py."""
    n = dsp.ns(dur)
    buf = np.zeros((2, n))
    r = dsp.rng(999)

    if is_dark:
        place_stereo(buf, I.timpani(65.0, vel=0.85, r=r, dur=1.6), 0.04, pan_val=0.0, gain=0.85)
    else:
        place_stereo(buf, I.glock(987.77, vel=0.55, r=r, dur=1.0), 0.04, pan_val=0.15, gain=0.65)

    for idx, t in enumerate(cut_times):
        t = max(0.2, min(dur - 0.4, t))
        w = S.whoosh(0.36, r, peak=0.4, f_lo=260 if is_dark else 420, f_hi=1800 if is_dark else 2600)
        place_stereo(buf, w, max(0.0, t - 0.16), pan_val=-0.22 if idx % 2 == 0 else 0.22, gain=0.52)
        if idx == len(cut_times) - 2:
            if is_dark:
                place_stereo(buf, I.timpani(73.42, vel=0.72, r=r, dur=1.4), t, pan_val=0.0, gain=0.68)
            else:
                place_stereo(buf, I.vibes(880.0, vel=0.58, r=r, dur=1.2), t, pan_val=0.0, gain=0.62)

    return dsp.fades(buf, 0.01, 0.08)


def duck_music_under_voice(music: np.ndarray, words: List[Dict[str, Any]], dur: float) -> np.ndarray:
    """Ducks music smoothly by -4.5 dB during speech spans, blooming cleanly in gaps."""
    ctrl = 1000
    nc = int(dur * ctrl) + 4
    spans = []
    for w in words:
        s, e = w["start"], w["end"]
        if spans and s - spans[-1][1] < 0.25:
            spans[-1][1] = max(spans[-1][1], e)
        else:
            spans.append([s, e])
    va = np.zeros(nc)
    for s, e in spans:
        va[max(0, int((s - 0.06) * ctrl)): min(nc, int((e + 0.10) * ctrl))] = 1.0
    ka = 1.0 - np.exp(-1.0 / (0.06 * ctrl))
    kr = 1.0 - np.exp(-1.0 / (0.38 * ctrl))
    env = np.zeros(nc)
    e = 0.0
    for i in range(nc):
        tgt = va[i]
        e += (tgt - e) * (ka if tgt > e else kr)
        env[i] = e
    dk = np.interp(np.arange(music.shape[1]) / SR, np.arange(nc) / ctrl, -4.5 * env)
    return music * dsp.dbg(dk)[None, :]


def master_mix_lufs(voice_st: np.ndarray, music_st: np.ndarray, sfx_st: np.ndarray) -> np.ndarray:
    """Balances stems (~11 dB music under voice) and masters to -15.0 LUFS / <= -1.2 dBTP."""
    lv = dsp.integrated(voice_st)
    lm = dsp.integrated(music_st)
    ls = dsp.integrated(sfx_st)

    if np.isfinite(lm) and np.isfinite(lv):
        music_st = music_st * dsp.dbg((lv - 11.0) - lm)
    if np.isfinite(ls) and np.isfinite(lv):
        sfx_st = sfx_st * dsp.dbg((lv - 13.0) - ls)

    mix0 = voice_st + music_st + sfx_st
    cur_l = dsp.integrated(mix0)
    gain_db = (TARGET_LUFS - cur_l) if np.isfinite(cur_l) else 0.0
    y = mix0 * dsp.dbg(gain_db)

    ceil = dsp.dbg(CEIL_DBTP)
    pk = float(np.max(np.abs(y)))
    if pk > ceil:
        y = np.tanh(y * (ceil / pk) * 1.15) * ceil
    return dsp.fades(y, 0.0, 0.04)


def produce_studio_audio_and_subtitles(
    script: Dict[str, Any],
    narration: str,
    script_id: str,
    voice_preset: str = "kokoro_studio"
) -> Tuple[str, str, float, List[Dict[str, Any]], Dict[str, Tuple[float, float]]]:
    """
    Produces final mastered 48kHz stereo WAV, Whisper-synced ASS subtitles, exact words, and spoken beat timings.
    Returns (mix_wav_path, ass_path, duration, words, beat_timings).
    """
    voice_wav = os.path.join(str(OUTPUT_DIR), f"voice_{script_id}.wav")
    mix_wav = os.path.join(str(OUTPUT_DIR), f"mix_{script_id}.wav")
    ass_path = os.path.join(str(OUTPUT_DIR), f"subtitles_{script_id}.ass")

    preset_label = VOICE_PRESETS.get(voice_preset, VOICE_PRESETS["kokoro_studio"])["label"]
    print(f"[*] Generating studio voiceover ({preset_label}) for '{script.get('title')}'...")
    dur = synthesize_voice(narration, voice_wav, voice_preset=voice_preset, speed_override=script.get("narration_speed"))

    print("[*] Running Whisper word-level alignment + script spell repair...")
    words = extract_whisper_words(voice_wav, script_text=narration)
    build_whisper_ass_subtitles(words, narration, dur, ass_path)
    beat_timings = compute_beat_timings(script, words, dur)

    v_mono, _ = sf.read(voice_wav)
    v_mono = np.asarray(v_mono, dtype=np.float64)
    n = len(v_mono)
    v_st = dsp.st(v_mono)

    style = script.get("style", "tall_tale_3d")
    is_dark = style in ("night_file_3d", "paper_atlas", "deep_dive_3d") or any(
        w in narration.lower() for w in ["hitler", "1933", "dictator", "propaganda", "war", "mystery"]
    )

    cut_times = [beat_timings[b][0] for b in ("setting", "escalation", "mystery", "pivot", "payoff") if b in beat_timings]
    if not cut_times:
        cut_times = [dur * f for f in (0.16, 0.35, 0.58, 0.72, 0.90)]

    print(f"[*] Synthesizing procedural score & beat-locked Foley SFX ({'dark/mystery' if is_dark else 'bright/march'})...")
    music_st = build_procedural_music(dur, style, is_dark)[:, :n]
    if music_st.shape[1] < n:
        music_st = np.pad(music_st, ((0, 0), (0, n - music_st.shape[1])))

    sfx_st = build_procedural_sfx(dur, is_dark, cut_times)[:, :n]
    if sfx_st.shape[1] < n:
        sfx_st = np.pad(sfx_st, ((0, 0), (0, n - sfx_st.shape[1])))

    music_ducked = duck_music_under_voice(music_st, words, dur)
    final_mix = master_mix_lufs(v_st, music_ducked, sfx_st)

    sf.write(mix_wav, final_mix.T, SR, subtype="PCM_16")
    print(f"[+] Mastered studio audio ({round(dur, 2)}s, -15 LUFS, {len(words)} synced words) -> {mix_wav}")
    return mix_wav, ass_path, dur, words, beat_timings
