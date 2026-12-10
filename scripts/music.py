#!/usr/bin/env python3
"""Synthesize a quiet pentatonic backing track (plucked notes over a low pad) in one of four moods, so a series
can vary its music without shipping an album. Pixelle-Video's idea: music chosen by mood, not by file.
  music.py out.wav --dur 92 --mood calm|warm|bright|tense [--seed 7] [--tempo 1.0]
--mellow still works and means calm. mix.py --mood calls this; --bgm replaces it with a track of your own."""
import argparse, wave, numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("out"); ap.add_argument("--dur", type=float, required=True); ap.add_argument("--seed", type=int, default=7)
ap.add_argument("--tempo", type=float, default=None, help="smaller is faster; the mood sets a default")
ap.add_argument("--mood", choices=["calm", "warm", "bright", "tense"], default="warm")
ap.add_argument("--mellow", action="store_true", help="same as --mood calm: an octave lower, longer notes, darker, with echoes")
a = ap.parse_args()
mellow = a.mellow or a.mood == "calm"
# mood → (tempo, octave shift, pad gain, note spacing, echo)
MOODS = {"calm": (1.0, -1, 0.10, (2.4, 4.6), True), "warm": (1.0, 0, 0.10, (1.8, 3.4), False),
         "bright": (1.15, 1, 0.08, (1.3, 2.6), False), "tense": (0.8, 0, 0.17, (0.9, 1.9), True)}
tempo, shift, pad_gain, spacing, echo = MOODS[a.mood if not a.mellow else "calm"]
if a.tempo: tempo = a.tempo
sr = 44100
n = int((a.dur + 3) * sr)
rng = np.random.default_rng(a.seed)
t = np.arange(n) / sr
mix = np.zeros((n, 2))

def pluck(freq, start, length=None, gain=0.5, pan=0.0):
    length = length or (4.2 if mellow else 2.6)
    i0, i1 = int(start * sr), int((start + length) * sr)
    i1 = min(i1, n)
    if i0 >= n: return
    x = np.arange(i1 - i0) / sr
    env = (1 - np.exp(-x * 180)) * np.exp(-x * 2.4 / length * 2.6)
    bright = a.mood == "bright"
    w = (np.sin(2 * np.pi * freq * x) + (0.18 if mellow else 0.35 if not bright else 0.5) * np.sin(4 * np.pi * freq * x) * np.exp(-x * 3) + 0.12 * np.sin(6 * np.pi * freq * x) * np.exp(-x * 6)) * env * gain
    mix[i0:i1, 0] += w * np.sqrt(0.5 * (1 - pan))
    mix[i0:i1, 1] += w * np.sqrt(0.5 * (1 + pan))

# 宫商角徵羽 on D (D E F# A B), two octaves: D3 146.83, D4 293.66
scale = [146.83, 164.81, 185.00, 220.00, 246.94, 293.66, 329.63, 369.99, 440.00, 493.88]
if mellow: scale = [f / 2 for f in scale[1:7]] + scale[1:4]
elif shift: scale = [f * 2 for f in scale[1:7]] + scale[5:8]
pos, k = 0.8, 0
while pos < a.dur - 1.5:
    step = rng.integers(-2, 3)
    k = int(np.clip(k + step, 0, len(scale) - 1))
    g = 0.5 if mellow else (0.42 if k < 5 else 0.34)
    pluck(scale[k], pos, gain=g, pan=float(rng.uniform(-0.35, 0.35)))
    if rng.random() < (0.5 if a.mood == "tense" else 0.3): pluck(scale[max(0, k - 2)], pos + 0.12, gain=g * 0.5, pan=float(rng.uniform(-0.3, 0.3)))
    pos += float(rng.uniform(*spacing)) * tempo
# low pad on the root, breathing slowly; tense gets a second, slightly detuned drone
pad = np.sin(2 * np.pi * 73.42 * t) * (pad_gain + 0.03 * np.sin(2 * np.pi * 0.07 * t))
if a.mood == "tense": pad += 0.06 * np.sin(2 * np.pi * 74.1 * t) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.11 * t))
fade = np.minimum(1, t / 2.0) * np.minimum(1, np.maximum(0, (a.dur + 2.5 - t) / 2.5))
mix[:, 0] += pad * fade; mix[:, 1] += pad * fade
if echo:
    if mellow:   # darken (one-pole low-pass) and add the room: a few soft echoes
        for c in range(2):
            y = np.empty(n); acc = 0.0
            for i in range(n):
                acc += 0.16 * (mix[i, c] - acc); y[i] = acc
            mix[:, c] = y
    dry = mix.copy()
    for d, g in ((0.19, 0.30), (0.37, 0.20), (0.61, 0.12)):
        k = int(d * sr); mix[k:] += dry[:-k] * g
mix *= fade[:, None]
mix = mix / (np.abs(mix).max() or 1) * 0.7
with wave.open(a.out, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((mix * 32767).astype("<i2").tobytes())
print(f"wrote {a.out} ({a.dur:.0f}s, mood {a.mood})")
