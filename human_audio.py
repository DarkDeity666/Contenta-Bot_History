"""
Human Audio - Natural Storytelling Narration (No ElevenLabs!) + Broadcast DSP + Whisper Word Sync
Produces realistic human pacing: crisp hook, explanatory phrasing, dramatic beats before twists/questions,
subtle room warmth, Faster-Whisper word-level alignment, and -14.5 LUFS retro-cinematic score + SFX.
"""

import asyncio
import difflib
import math
import os
import re
import subprocess
from typing import Any, Dict, List, Tuple

import imageio_ffmpeg
import numpy as np
from scipy import ndimage, signal
import soundfile as sf

from config import ASSETS_DIR, CEIL_DBTP, TARGET_LUFS
from audio import dsp, instruments as I, sfx_gen as S

SR = dsp.SR  # 48000 Hz
KOKORO_MODEL = os.path.join(str(ASSETS_DIR), "models", "kokoro", "kokoro-v1.0.onnx")
KOKORO_VOICES = os.path.join(str(ASSETS_DIR), "models", "kokoro", "voices-v1.0.bin")

VOICE_PRESETS = {
    "edge_brian": {"label": "Human Neural Brian (Recommended Online)", "engine": "edge", "voice": "en-US-BrianMultilingualNeural"},
    "edge_andrew": {"label": "Human Neural Andrew (Conversational)", "engine": "edge", "voice": "en-US-AndrewMultilingualNeural"},
    "kokoro_storyteller": {"label": "Kokoro Warm Narrator (Offline)", "engine": "kokoro", "blend": [("am_fenrir", 0.62), ("am_echo", 0.38)], "base_speed": 0.99},
    "kokoro_george": {"label": "Kokoro Documentary (Offline British)", "engine": "kokoro", "blend": [("bm_george", 1.0)], "base_speed": 0.98},
}

_kokoro_inst = None
_whisper_inst = None

_PRONUNCIATION_MAP = [
    (r"\bCleopatra VII\b", "Cleopatra the Seventh"),
    (r"\bPtolemy XIII\b", "Tahl-uh-mee the Thirteenth"),
    (r"\bPtolemaic\b", "Tahl-uh-may-ik"),
    (r"\bTenochtitlan\b", "Teh-noch-teet-lahn"),
    (r"\bTlaxcalans\b", "Tlahs-kah-luhnz"),
    (r"\bMexica\b", "Meh-shee-kah"),
    (r"\bToussaint Louverture\b", "Too-san Loo-vehr-tyoor"),
    (r"\bSaint-Domingue\b", "San Doh-mang"),
    (r"\bDessalines\b", "Deh-sah-leen"),
    (r"\bRobespierre\b", "Rohbz-pyair"),
    (r"\bMehmed II\b", "Meh-med the Second"),
    (r"\bConstantine XI\b", "Constantine the Eleventh"),
    (r"\bLouis XVI\b", "Louis the Sixteenth"),
    (r"\bEt tu, Brute\b", "Et too, Broo-tay"),
    (r"\bBCE\b", "B C E"),
]


def _get_kokoro():
    global _kokoro_inst
    if _kokoro_inst is None and os.path.exists(KOKORO_MODEL) and os.path.exists(KOKORO_VOICES):
        from kokoro_onnx import Kokoro
        _kokoro_inst = Kokoro(KOKORO_MODEL, KOKORO_VOICES)
    return _kokoro_inst


def _get_whisper():
    global _whisper_inst
    if _whisper_inst is None:
        from faster_whisper import WhisperModel
        _whisper_inst = WhisperModel("tiny", device="cpu", compute_type="int8")
    return _whisper_inst


def release_audio_models():
    global _kokoro_inst, _whisper_inst
    _kokoro_inst = None
    _whisper_inst = None


def _normalize_pronunciation(text: str) -> str:
    s = text.replace("—", ", ").replace("–", ", ").replace("’", "'").replace("“", '"').replace("”", '"')
    s = re.sub(r"\s+", " ", s).strip()
    for pat, repl in _PRONUNCIATION_MAP:
        s = re.sub(pat, repl, s, flags=re.IGNORECASE)
    return s


def _plan_sentence_cadence(sentences: List[str]) -> List[Dict[str, Any]]:
    """Assigns natural human storytelling speed, breath gaps, and rhetorical pauses per sentence."""
    out = []
    n = len(sentences)
    for i, sent in enumerate(sentences):
        low = sent.lower().strip()
        is_q = sent.strip().endswith("?")
        is_twist = low.startswith(("but ", "instead", "yet ", "however", "eventually", "at first", "then ", "so ", "and yet", "suddenly"))
        if i == 0:
            role, speed, pause_pre, pause_post = "hook", 1.02, 0.05, 0.46
        elif i == n - 1 and is_q:
            role, speed, pause_pre, pause_post = "question", 0.93, 0.52, 0.22
        elif is_twist:
            role, speed, pause_pre, pause_post = "twist", 0.94, 0.36, 0.34
        elif len(sent.split()) <= 8:
            role, speed, pause_pre, pause_post = "punch", 0.95, 0.26, 0.40
        else:
            role, speed, pause_pre, pause_post = "explain", 0.98, 0.14, 0.30
        out.append({
            "text": _normalize_pronunciation(sent),
            "raw_text": sent,
            "role": role,
            "speed": speed,
            "pause_pre": pause_pre,
            "pause_post": pause_post,
        })
    return out


def _biquad_peaking(f0: float, db_gain: float, q: float, sr: int) -> np.ndarray:
    A = 10.0 ** (db_gain / 40.0)
    w0 = 2.0 * math.pi * f0 / sr
    alpha = math.sin(w0) / (2.0 * q)
    cw = math.cos(w0)
    b0, b1, b2 = 1.0 + alpha * A, -2.0 * cw, 1.0 - alpha * A
    a0, a1, a2 = 1.0 + alpha / A, -2.0 * cw, 1.0 - alpha / A
    return np.array([[b0 / a0, b1 / a0, b2 / a0, 1.0, a1 / a0, a2 / a0]], dtype=np.float64)


def _process_broadcast_voice(x: np.ndarray, sr: int) -> np.ndarray:
    x = np.asarray(x, dtype=np.float64)
    y = signal.sosfilt(signal.butter(2, 85.0, btype="highpass", fs=sr, output="sos"), x)
    for f0, gdb, q in [(165.0, 2.2, 0.8), (410.0, -1.5, 1.1), (3200.0, 2.3, 1.0), (6800.0, -1.8, 1.4)]:
        y = signal.sosfilt(_biquad_peaking(f0, gdb, q, sr), y)
    rms = float(np.sqrt(np.mean(y ** 2))) + 1e-8
    y = y * (0.14 / rms)
    win = max(1, int(0.015 * sr))
    env = np.sqrt(ndimage.uniform_filter1d(y ** 2, win, mode="nearest") + 1e-10)
    env_db = 20.0 * np.log10(env + 1e-8)
    over = np.maximum(0.0, env_db - (-18.0))
    target_gr = -over * (1.0 - 1.0 / 3.0)
    step = max(1, sr // 500)
    gr_c = target_gr[::step]
    ka = 1.0 - math.exp(-1.0 / (0.018 * (sr / step)))
    kr = 1.0 - math.exp(-1.0 / (0.140 * (sr / step)))
    g_sm = np.empty_like(gr_c)
    cur = 0.0
    for i, t in enumerate(gr_c):
        cur += (t - cur) * (ka if t < cur else kr)
        g_sm[i] = cur
    gr_full = np.interp(np.arange(len(y)), np.arange(len(gr_c)) * step, g_sm)
    y = y * (10.0 ** (gr_full / 20.0))
    pk = float(np.max(np.abs(y)))
    if pk > 1e-6:
        y = np.tanh(y * (0.90 / pk) * 1.06) * 0.88
    return y


def _trim_edges(samples: np.ndarray, sr: int) -> np.ndarray:
    pk = float(np.max(np.abs(samples))) or 1.0
    env = np.convolve(np.abs(samples / pk), np.ones(max(1, int(0.02 * sr))) / max(1, int(0.02 * sr)), mode="same")
    idx = np.flatnonzero(env > 0.015)
    if len(idx) == 0:
        return samples
    s = max(0, idx[0] - int(0.025 * sr))
    e = min(len(samples), idx[-1] + int(0.06 * sr))
    return samples[s:e]


def _resample(x: np.ndarray, orig_sr: int, tgt_sr: int) -> np.ndarray:
    if orig_sr == tgt_sr:
        return x
    n_out = max(1, int(round(len(x) * tgt_sr / orig_sr)))
    return np.interp(np.linspace(0, len(x) - 1, n_out), np.arange(len(x)), x)


async def _synth_edge_sentence(text: str, voice: str, rate_pct: int, pitch_hz: int, tmp_mp3: str):
    import edge_tts
    rate_str = f"{rate_pct:+d}%"
    pitch_str = f"{pitch_hz:+d}Hz"
    comm = edge_tts.Communicate(text, voice=voice, rate=rate_str, pitch=pitch_str)
    await comm.save(tmp_mp3)


def _decode_mp3(path: str) -> Tuple[np.ndarray, int]:
    wav_tmp = path + ".wav"
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run([ffmpeg_exe, "-y", "-i", path, "-ac", "1", "-ar", str(SR), wav_tmp], capture_output=True, check=True)
    y, s = sf.read(wav_tmp)
    try:
        os.remove(wav_tmp)
    except OSError:
        pass
    return np.asarray(y, dtype=np.float64), int(s)


def synthesize_human_voice(script_text: str, out_wav: str, voice_preset: str = "edge_andrew") -> Tuple[float, List[Dict[str, Any]]]:
    """
    Synthesizes natural human-cadence narration with real rhetorical pauses & explanatory pacing.
    Tries Edge Neural first if an Edge preset is chosen (falls back cleanly to Offline Kokoro).
    Returns (duration_sec, sentence_timings).
    """
    preset = VOICE_PRESETS.get(voice_preset, VOICE_PRESETS["kokoro_storyteller"])
    raw_sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", script_text.strip()) if s.strip()]
    if not raw_sents:
        raw_sents = [script_text.strip() or "History begins."]
    plan = _plan_sentence_cadence(raw_sents)

    use_edge = (preset["engine"] == "edge")
    kokoro = None if use_edge else _get_kokoro()
    voice_vec = None
    if not use_edge and kokoro is not None:
        voice_vec = sum(kokoro.get_voice_style(v) * w for v, w in preset["blend"])

    parts: List[np.ndarray] = []
    sent_timings: List[Dict[str, Any]] = []
    cur_t = 0.0

    for idx, item in enumerate(plan):
        seg = None
        if use_edge:
            tmp_mp3 = out_wav + f".seg{idx}.mp3"
            try:
                rate_pct = int(round((item["speed"] - 1.0) * 100))
                pitch_hz = 1 if item["role"] in ("hook", "question") else (-1 if item["role"] == "twist" else 0)
                try:
                    asyncio.run(_synth_edge_sentence(item["text"], preset["voice"], rate_pct, pitch_hz, tmp_mp3))
                except Exception:
                    asyncio.run(_synth_edge_sentence(item["text"], preset["voice"], 0, 0, tmp_mp3))
                y_dec, dec_sr = _decode_mp3(tmp_mp3)
                seg = _resample(y_dec, dec_sr, SR)
            except Exception as e:
                print(f"[!] Edge TTS fallback to offline Kokoro on sentence {idx + 1}: {e}")
                use_edge = False
                kokoro = _get_kokoro()
                if kokoro is not None:
                    voice_vec = sum(kokoro.get_voice_style(v) * w for v, w in VOICE_PRESETS["kokoro_storyteller"]["blend"])
            finally:
                if os.path.exists(tmp_mp3):
                    try:
                        os.remove(tmp_mp3)
                    except OSError:
                        pass

        if seg is None:
            if kokoro is None:
                raise RuntimeError("Neither Edge TTS online nor local Kokoro ONNX models are available.")
            base_spd = preset.get("base_speed", 0.99)
            y_k, k_sr = kokoro.create(item["text"], voice=voice_vec, speed=base_spd * item["speed"], lang="en-us")
            seg = _resample(np.asarray(y_k, dtype=np.float64), int(k_sr), SR)

        seg = _trim_edges(seg, SR)
        # Gentle 12ms fade in/out to ensure zero click at natural breath joins
        f = min(int(0.012 * SR), len(seg) // 4)
        if f > 4:
            seg[:f] *= np.linspace(0.0, 1.0, f)
            seg[-f:] *= np.linspace(1.0, 0.0, f)

        pre_n = int(item["pause_pre"] * SR)
        post_n = int(item["pause_post"] * SR)
        if pre_n > 0:
            parts.append(np.zeros(pre_n, dtype=np.float64))
            cur_t += item["pause_pre"]
        t_start = cur_t
        parts.append(seg)
        cur_t += len(seg) / SR
        t_end = cur_t
        if post_n > 0:
            parts.append(np.zeros(post_n, dtype=np.float64))
            cur_t += item["pause_post"]

        sent_timings.append({
            "text": item["raw_text"],
            "role": item["role"],
            "start": round(t_start, 3),
            "end": round(t_end, 3),
        })

    full = _process_broadcast_voice(np.concatenate(parts), SR)
    os.makedirs(os.path.dirname(os.path.abspath(out_wav)), exist_ok=True)
    sf.write(out_wav, full, SR, subtype="PCM_24")
    return float(len(full) / SR), sent_timings


def align_whisper_words(wav_path: str, script_text: str) -> List[Dict[str, Any]]:
    model = _get_whisper()
    segs, _ = model.transcribe(wav_path, word_timestamps=True, vad_filter=False, condition_on_previous_text=False)
    raw = []
    for sg in segs:
        for w in getattr(sg, "words", []) or []:
            tok = w.word.strip()
            if tok:
                raw.append({"word": tok, "start": round(float(w.start), 3), "end": round(float(w.end), 3)})

    expected = [w.strip() for w in script_text.split() if w.strip()]
    if not raw or not expected:
        return raw

    norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
    sm = difflib.SequenceMatcher(None, [norm(w["word"]) for w in raw], [norm(t) for t in expected], autojunk=False)
    repaired: List[Dict[str, Any]] = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag in ("equal", "replace"):
            t0 = raw[i1]["start"] if i1 < len(raw) else (repaired[-1]["end"] if repaired else 0.0)
            t1 = raw[i2 - 1]["end"] if i2 > i1 else t0 + 0.35
            cnt = max(1, j2 - j1)
            dt = max(0.08, (t1 - t0) / cnt)
            for k, exp_tok in enumerate(expected[j1:j2]):
                repaired.append({"word": exp_tok, "start": round(t0 + k * dt, 3), "end": round(t0 + (k + 1) * dt, 3)})
        elif tag == "insert":
            t_prev = repaired[-1]["end"] if repaired else 0.0
            t_next = raw[i1]["start"] if i1 < len(raw) else t_prev + 0.35
            cnt = max(1, j2 - j1)
            dt = max(0.06, (max(t_prev + 0.08 * cnt, t_next) - t_prev) / cnt)
            for k, exp_tok in enumerate(expected[j1:j2]):
                repaired.append({"word": exp_tok, "start": round(t_prev + k * dt, 3), "end": round(t_prev + (k + 1) * dt, 3)})
    return repaired


def compute_clip_spans(clips: List[Dict[str, Any]], words: List[Dict[str, Any]], duration: float) -> List[Dict[str, Any]]:
    """Maps each Flow beat clip to exact spoken start/end seconds from Whisper word timings."""
    n_clips = max(1, len(clips))
    if not words:
        dt = duration / n_clips
        return [{"clip_index": c["clip_index"], "start": round(i * dt, 3), "end": round((i + 1) * dt, 3)} for i, c in enumerate(clips)]

    spans = []
    w_cursor = 0
    total_w = len(words)
    for idx, clip in enumerate(clips):
        w_cnt = max(1, len(clip["spoken_text"].split()))
        s_idx = min(total_w - 1, w_cursor)
        e_idx = total_w - 1 if idx == n_clips - 1 else min(total_w - 1, s_idx + w_cnt - 1)
        t_start = 0.0 if idx == 0 else spans[-1]["end"]
        t_end = duration if idx == n_clips - 1 else min(duration - 0.1, float(words[e_idx]["end"]) + 0.12)
        if t_end <= t_start + 0.4:
            t_end = min(duration, t_start + max(0.8, duration / n_clips))
        spans.append({
            "clip_index": clip["clip_index"],
            "start": round(t_start, 3),
            "end": round(t_end, 3),
            "sfx_hint": clip.get("sfx_hint", ""),
        })
        w_cursor = e_idx + 1
    return spans


def _limiter_4x(sig: np.ndarray, ceil_db: float) -> np.ndarray:
    ceil = 10.0 ** (ceil_db / 20.0)
    up = signal.resample_poly(sig, 4, 1, axis=1)
    pk = np.max(np.abs(up), axis=0)
    win = max(1, int(0.004 * SR * 4))
    env = ndimage.maximum_filter1d(pk, size=win)
    gain = np.where(env > ceil, ceil / np.maximum(env, 1e-8), 1.0)
    sm = ndimage.uniform_filter1d(gain, size=max(1, int(0.012 * SR * 4)))
    return signal.resample_poly(up * sm[None, :], 1, 4, axis=1)[:, :sig.shape[1]]


def build_soundtrack_and_mix(
    voice_wav: str,
    words: List[Dict[str, Any]],
    beat_spans: List[Dict[str, Any]],
    duration: float,
    out_mix_wav: str,
    is_dark: bool = True,
) -> str:
    """Adds warm retro-cinematic score, scene cut whooshes/booms, ducking, and -14.5 LUFS mastering."""
    v_mono, _ = sf.read(voice_wav)
    v_st = dsp.st(np.asarray(v_mono, dtype=np.float64))
    n = v_st.shape[1]
    r = dsp.rng(2026)

    # 1. Warm documentary score (dark minor progression vs heroic major)
    music = np.zeros((2, n))
    chords = ([220, 261.6, 329.6], [174.6, 220, 261.6], [196, 246.9, 293.7], [164.8, 196, 246.9]) if is_dark else (
        [261.6, 329.6, 392.0], [220, 261.6, 329.6], [174.6, 220, 261.6], [196, 246.9, 293.7]
    )
    t = 0.0
    ci = 0
    while t < duration - 0.5:
        seg_d = min(4.2, duration - t)
        pad = I.pad(chords[ci % len(chords)], seg_d, vel=0.36, r=r, att=0.45, rel=0.55, warm=780.0)
        i0 = int(t * SR)
        m = min(pad.shape[1], n - i0)
        if m > 0:
            music[:, i0:i0 + m] += pad[:, :m] * 0.55
        t += 4.0
        ci += 1

    # Duck smoothly under speech
    ctrl = 200
    nc = max(1, int(math.ceil(duration * ctrl)))
    va = np.zeros(nc)
    for w in words:
        va[max(0, int((float(w["start"]) - 0.06) * ctrl)): min(nc, int((float(w["end"]) + 0.12) * ctrl))] = 1.0
    env = ndimage.uniform_filter1d(va, size=max(1, int(0.18 * ctrl)))
    dk = np.interp(np.arange(n) / SR, np.arange(nc) / ctrl, -4.0 * env)
    music = music * dsp.dbg(dk)[None, :]

    lv = dsp.integrated(v_st)
    lm = dsp.integrated(music)
    if np.isfinite(lv) and np.isfinite(lm):
        music = music * dsp.dbg((lv - 11.0) - lm)

    # 2. Scene cut whooshes & atmospheric SFX on beat changes
    sfx = np.zeros((2, n))
    for i, sp in enumerate(beat_spans):
        t0 = float(sp["start"])
        if i > 0:
            w_sfx = S.whoosh(0.45, r, 0.20, 320, 1900, 0.9, 0.18, 0.14)
            st_w = dsp.pan(w_sfx, -0.25 if i % 2 else 0.25)
            i0 = max(0, int((t0 - 0.16) * SR))
            m = min(st_w.shape[1], n - i0)
            if m > 0:
                sfx[:, i0:i0 + m] += st_w[:, :m] * 0.25
        hint = sp.get("sfx_hint", "").lower()
        if any(k in hint for k in ("cannon", "boom", "shockwave", "crack", "gavel")):
            hit = S.wood_crack(r)
            st_h = dsp.pan(hit, 0.0)
            i0 = min(n - 1, int((t0 + 0.25) * SR))
            m = min(st_h.shape[1], n - i0)
            if m > 0:
                sfx[:, i0:i0 + m] += st_h[:, :m] * 0.22

    ls = dsp.integrated(sfx)
    if np.isfinite(lv) and np.isfinite(ls) and ls > lv - 9.0:
        sfx = sfx * dsp.dbg((lv - 10.5) - ls)

    mix = v_st + music + sfx
    cur_l = dsp.integrated(mix)
    if np.isfinite(cur_l):
        mix = mix * dsp.dbg(TARGET_LUFS - cur_l)
    for _ in range(3):
        mix = _limiter_4x(mix, CEIL_DBTP)
        lm2 = dsp.integrated(mix)
        if not np.isfinite(lm2) or abs(lm2 - TARGET_LUFS) < 0.1:
            break
        mix = mix * dsp.dbg(TARGET_LUFS - lm2)
    mix = dsp.fades(mix, 0.0, 0.06)

    sf.write(out_mix_wav, mix.T, SR, subtype="PCM_24")
    return out_mix_wav
