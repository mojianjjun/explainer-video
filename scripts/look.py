#!/usr/bin/env python3
"""Look at a rendered film the way motionmaxxing's G2 does: find runs of frames where nothing moves.
  look.py film.mp4 [--fps 30] [--flat 0.15] [--max-run 3]
Decodes the video small and grey, measures frame-to-frame change, and reports dead frames, the longest
still stretch, and the share of frames that move. Exit 1 when a flat run exceeds --max-run frames.
The threshold is a mean absolute difference per pixel (0-255); the ambient wash reads around 0.3-0.6,
a held diagram 0.0-0.05, a cut or a draw-in far above."""
import argparse, subprocess, sys
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("film"); ap.add_argument("--fps", type=int, default=30); ap.add_argument("--flat", type=float, default=0.15)
ap.add_argument("--max-run", type=int, default=60, help="fail when this many consecutive frames barely change (60 = 2 s; the pro-film standard is 3, an explainer breathes)")
a = ap.parse_args()
W = 160
def probe(field):
    return int(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", f"stream={field}", "-of", "csv=p=0", a.film],
                              stdin=subprocess.DEVNULL, capture_output=True, text=True).stdout.strip())
H = round(probe("height") * W / probe("width"))          # keep the aspect ratio: a 9:16 film squashed to 16:9 hides its motion
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", a.film, "-vf", f"fps={a.fps},scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                     stdin=subprocess.DEVNULL, capture_output=True, check=True).stdout
f0 = np.frombuffer(raw, dtype=np.uint8)
n = len(f0) // (W * H); f = f0[: n * W * H].reshape(n, H, W).astype(np.int16)
d = np.abs(f[1:] - f[:-1]).mean(axis=(1, 2))          # change between frame i and i+1
flat = d < a.flat
moving = 100 * (1 - flat.mean())

runs, cur, best = [], 0, (0, 0)
for i, x in enumerate(flat):
    cur = cur + 1 if x else 0
    if cur > best[0]: best = (cur, i - cur + 1)
print(f"{a.film}: {n} frames at {a.fps} fps, {n / a.fps:.1f} s")
print(f"  frames that move: {moving:.1f}%   median change {np.median(d):.2f}/255   cuts (change > 8): {(d > 8).sum()}")
print(f"  longest still run: {best[0]} frames ({best[0] / a.fps:.2f} s) at {best[1] / a.fps:.1f} s")
still = [(i, r) for i, r in enumerate(flat) if r]
if best[0] > a.max_run:
    print(f"  FAIL G2: more than {a.max_run} flat frames in a row"); sys.exit(1)
print(f"  pass G2: no run over {a.max_run} flat frames")
