"""生成免版权轻音乐（钢琴式分解和弦 + 氛围铺底 + 混响），输出到 data/bgm/。

运行：python scripts/gen_bgm.py
依赖：numpy
"""
import sys
import wave
from pathlib import Path

import numpy as np

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app import config  # noqa: E402

SR = 32000
NOTES = {"C": -9, "C#": -8, "D": -7, "D#": -6, "E": -5, "F": -4, "F#": -3, "G": -2, "G#": -1, "A": 0, "A#": 1, "B": 2}


def freq(name, octave):
    semis = NOTES[name] + (octave - 4) * 12
    return 440.0 * (2 ** (semis / 12))


def synth_pluck(f, dur, amp):
    n = int(SR * dur)
    t = np.arange(n) / SR
    attack = 1 - np.exp(-t / 0.012)
    decay = np.exp(-2.6 * t / max(dur, 0.01))
    env = attack * decay
    w = (
        np.sin(2 * np.pi * f * t)
        + 0.42 * np.sin(2 * np.pi * 2 * f * t)
        + 0.18 * np.sin(2 * np.pi * 3 * f * t)
        + 0.07 * np.sin(2 * np.pi * 4 * f * t)
    )
    return (amp * env * w).astype(np.float64)


def synth_pad(f, dur, amp):
    n = int(SR * dur)
    t = np.arange(n) / SR
    attack = np.clip(t / 0.7, 0, 1)
    release = np.clip((dur - t) / 0.9, 0, 1)
    env = np.minimum(attack, release)
    w = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t) + 0.12 * np.sin(2 * np.pi * 3 * f * t)
    return (amp * env * w).astype(np.float64)


def synth_bass(f, dur, amp):
    n = int(SR * dur)
    t = np.arange(n) / SR
    attack = np.clip(t / 0.05, 0, 1)
    release = np.clip((dur - t) / 0.5, 0, 1)
    env = np.minimum(attack, release)
    w = np.sin(2 * np.pi * f * t) + 0.18 * np.sin(2 * np.pi * 2 * f * t)
    return (amp * env * w).astype(np.float64)


def add(buf, sig, start):
    i = int(start * SR)
    j = min(len(buf), i + len(sig))
    if i >= len(buf):
        return
    buf[i:j] += sig[: j - i]


def lowpass(x, cutoff=7200.0):
    spec = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(len(x), 1 / SR)
    spec[freqs > cutoff] *= 0.18
    return np.fft.irfft(spec, n=len(x))


def render(chords, chord_dur=4.5, cycles=2):
    total = chord_dur * len(chords) * cycles
    buf = np.zeros(int(total * SR) + int(1.5 * SR))

    for c in range(cycles):
        for ci, chord in enumerate(chords):
            start = (c * len(chords) + ci) * chord_dur

            for nm, oc in chord:
                add(buf, synth_pad(freq(nm, oc), chord_dur * 0.98, 0.042), start)

            root_nm, root_oc = chord[0]
            add(buf, synth_bass(freq(root_nm, root_oc - 1), chord_dur * 0.9, 0.10), start)

            seq = chord + [(chord[0][0], chord[0][1] + 1)]
            step = chord_dur / len(seq)
            for k, (nm, oc) in enumerate(seq):
                add(buf, synth_pluck(freq(nm, oc), step * 1.9, 0.19), start + k * step)

            # 稀疏旋律，取和弦三音/五音高八度
            mel = chord[(ci + 1) % len(chord)]
            add(buf, synth_pluck(freq(mel[0], mel[1] + 1), 1.8, 0.10), start + 0.6)
            last_nm, last_oc = chord[-1]
            add(buf, synth_pluck(freq(last_nm, last_oc + 1), 1.4, 0.08), start + 2.7)

    out = buf.copy()
    for delay, gain in ((0.11, 0.42), (0.18, 0.28), (0.27, 0.18), (0.38, 0.11)):
        di = int(delay * SR)
        out[di:] += buf[:-di] * gain

    out = lowpass(out, 7000)
    peak = float(np.max(np.abs(out))) or 1.0
    out = out / peak * 0.92
    out = np.tanh(out * 1.08) * 0.96

    fade = int(1.2 * SR)
    out[:fade] *= np.linspace(0, 1, fade)
    out[-fade:] *= np.linspace(1, 0, fade)
    return (np.clip(out, -1, 1) * 32767).astype(np.int16)


def write_wav(filename, samples):
    config.BGM_DIR.mkdir(parents=True, exist_ok=True)
    path = config.BGM_DIR / filename
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(samples.tobytes())
    print("WROTE", path, f"{path.stat().st_size // 1024} KB")


def main():
    # 晨光：C 大调温暖，慢
    write_wav(
        "bgm_01_morning.wav",
        render(
            [
                [("C", 4), ("E", 4), ("G", 4), ("B", 4)],
                [("A", 3), ("C", 4), ("E", 4), ("G", 4)],
                [("F", 3), ("A", 3), ("C", 4), ("E", 4)],
                [("G", 3), ("B", 3), ("D", 4), ("E", 4)],
            ],
            4.6,
        ),
    )
    # 微风：F 大调柔和
    write_wav(
        "bgm_02_breeze.wav",
        render(
            [
                [("F", 4), ("A", 4), ("C", 5), ("E", 5)],
                [("D", 4), ("F", 4), ("A", 4), ("C", 5)],
                [("A#", 3), ("D", 4), ("F", 4), ("A", 4)],
                [("C", 4), ("E", 4), ("G", 4), ("B", 4)],
            ],
            4.4,
        ),
    )
    # 旅程：G 大调明亮一点
    write_wav(
        "bgm_03_journey.wav",
        render(
            [
                [("G", 4), ("B", 4), ("D", 5), ("F#", 5)],
                [("E", 4), ("G", 4), ("B", 4), ("D", 5)],
                [("C", 4), ("E", 4), ("G", 4), ("B", 4)],
                [("D", 4), ("F#", 4), ("A", 4), ("C", 5)],
            ],
            3.9,
        ),
    )
    # 星夜：A 小调宁静
    write_wav(
        "bgm_04_starry.wav",
        render(
            [
                [("A", 3), ("C", 4), ("E", 4), ("G", 4)],
                [("F", 3), ("A", 3), ("C", 4), ("E", 4)],
                [("C", 4), ("E", 4), ("G", 4), ("B", 4)],
                [("G", 3), ("B", 3), ("D", 4), ("F#", 4)],
            ],
            5.0,
        ),
    )


if __name__ == "__main__":
    main()