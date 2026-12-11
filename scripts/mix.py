#!/usr/bin/env python3
"""Add backing music and sound effects to a rendered MP4: the bundled public-domain guqin track (or --bgm),
a soft tick at each scene start, a bell at the last one; the music ducks under the narration.
  mix.py in.mp4 cues.json out.mp4 [--bgm file] [--no-music] [--no-sfx] [--music-db -20]"""
import argparse, json, pathlib, subprocess, tempfile, wave
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("mp4"); ap.add_argument("cues"); ap.add_argument("out")
ap.add_argument("--bgm", help="your own track; default is the bundled 秋风词, public domain (assets/bgm/README.txt)")
ap.add_argument("--mood", choices=["calm", "warm", "bright", "tense"], help="synthesize a backing track in this mood instead of the bundled one")
ap.add_argument("--no-music", action="store_true"); ap.add_argument("--no-sfx", action="store_true")
ap.add_argument("--music-db", type=float, default=-20)
a = ap.parse_args()
here = pathlib.Path(__file__).resolve().parent
tmp = pathlib.Path(tempfile.mkdtemp())
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", a.mp4], stdin=subprocess.DEVNULL, capture_output=True, text=True).stdout.strip())
cues = json.load(open(a.cues))

# Sound effects: one wav the length of the film, with a tick wherever a scene starts.
sr = 44100
if not a.no_sfx:
    starts = sorted({c["t"] for c in cues if c["beat"] == 0})
    sfx = np.zeros(int((dur + 1) * sr))
    for k, t0 in enumerate(starts):
        last = k == len(starts) - 1
        x = np.arange(int((1.4 if last else 0.22) * sr)) / sr
        if last:
            w = (np.sin(2 * np.pi * 659.25 * x) + 0.5 * np.sin(2 * np.pi * 987.77 * x) * np.exp(-x * 3)) * np.exp(-x * 2.6) * 0.34
        else:
            w = (np.sin(2 * np.pi * 1174.66 * x) + 0.4 * np.sin(2 * np.pi * 1760 * x)) * np.exp(-x * 34) * 0.22
        i0 = int(t0 * sr); sfx[i0:i0 + len(w)] += w[: max(0, len(sfx) - i0)]
    # A camera push-in (d.focus) gets a soft whoosh: noise through a low-pass whose cut-off sweeps down, 0.55 s.
    rng = np.random.default_rng(7)
    for c in cues:
        if not c.get("focus"): continue
        x = np.arange(int(0.55 * sr)) / sr
        noise = rng.standard_normal(len(x)); cut = 3000 * np.exp(-x * 5.5) + 300
        alpha = 1 - np.exp(-2 * np.pi * cut / sr); y = np.empty_like(noise); acc = 0.0
        for i in range(len(x)): acc += alpha[i] * (noise[i] - acc); y[i] = acc
        y *= np.sin(np.pi * x / x[-1]) ** 1.5 * 0.12
        i0 = int(c["t"] * sr); sfx[i0:i0 + len(y)] += y[: max(0, len(sfx) - i0)]
    with wave.open(str(tmp / "sfx.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((np.clip(sfx, -1, 1) * 32767).astype("<i2").tobytes())

bgm = a.bgm
if not bgm and not a.no_music:
    if a.mood:
        bgm = str(tmp / "bgm.wav")
        subprocess.run(["python3", str(here / "music.py"), bgm, "--dur", str(dur), "--mood", a.mood], stdin=subprocess.DEVNULL, check=True)
    else:
        bundled = here.parent / "assets" / "bgm" / "qiufengci.mp3"
        if bundled.exists():
            bgm = str(bundled)  # 秋风词, guqin, public domain: see assets/bgm/README.txt
    # no bundle, no --bgm, no --mood: the film goes out without music

inputs, n = ["-i", a.mp4], 0
if bgm:
    inputs += ["-i", bgm]; n += 1; bgm_n = n
if not a.no_sfx:
    inputs += ["-i", str(tmp / "sfx.wav")]; n += 1; sfx_n = n
# Music ducks while the narration speaks; without music there is no sidechain, so no split either.
chain = "[0:a]asplit[vo][vd]" if bgm else "[0:a]anull[vo]"
if bgm: chain += f";[{bgm_n}:a]aloop=loop=-1:size=2e9,atrim=0:{dur},afade=t=in:d=1.5,afade=t=out:st={max(0, dur - 2.5):.2f}:d=2.5,volume={10 ** (a.music_db / 20)}[mus];[mus][vd]sidechaincompress=threshold=0.04:ratio=5:attack=40:release=500[duck]"
out = "[vo]"
if bgm: chain += ";[vo][duck]amix=inputs=2:duration=first:normalize=0[vm]"; out = "[vm]"
if not a.no_sfx: chain += f";[{sfx_n}:a]volume=0.9[sfx];{out}[sfx]amix=inputs=2:duration=first:normalize=0[mixed]"; out = "[mixed]"
chain += f";{out}alimiter=limit=0.6[a]"   # tame the bell/SFX peaks so loudnorm's linear gain has true-peak room
# Two-pass loudnorm: measure the mixed track, then apply the measured values. -14 LUFS is the platforms'
# reference; speech plus a closing bell has a ~15 LU crest factor, so linear gain stops at the true-peak
# ceiling and the film lands around -16.5 LUFS. One-pass loudnorm undershoots further (-17.6).
mixwav = tmp / "mix.wav"
def ff(*args):   # run ffmpeg; on failure show its own message instead of a bare traceback
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", *args, ], stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode: raise SystemExit(f"ffmpeg failed: {r.stderr.strip()[-600:]}")
ff(*inputs, "-filter_complex", chain, "-map", "[a]", "-c:a", "pcm_s16le", str(mixwav))
p = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-i", str(mixwav), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", check=True)
m = json.loads(p.stderr[p.stderr.rfind("{"):p.stderr.rfind("}") + 1])
af = f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.mp4, "-i", str(mixwav), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", af,
                "-c:a", "aac", "-b:a", "192k", "-shortest", a.out], stdin=subprocess.DEVNULL, check=True)
mus = "off" if a.no_music else "on"
sfx = "off" if a.no_sfx else f"{len(starts)} ticks" + (f", {sum(1 for c in cues if c.get('focus'))} whooshes" if any(c.get("focus") for c in cues) else "")
print(f"wrote {a.out} ({dur:.0f}s, music {mus}, sound effects {sfx}, {float(m['input_i']):.1f} → -14 LUFS)")
