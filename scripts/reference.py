#!/usr/bin/env python3
"""Read the rhythm of any film the way rea-video does, without installing it: where it cuts, how long the shots
are, how often the picture changes inside a shot, how much of it is still. Give it a competitor's film and yours.
  reference.py theirs.mp4 [ours.mp4] [--fps 30]
Cuts are frame changes above 8/255; change points inside a shot are local peaks above 1; still frames are
changes under 0.15 (the same threshold as look.py, so the numbers compare)."""
import argparse, subprocess
import numpy as np

ap = argparse.ArgumentParser(); ap.add_argument("films", nargs="+"); ap.add_argument("--fps", type=int, default=30)
a = ap.parse_args(); W, FPS = 160, a.fps

def probe(path, field):
    return int(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", f"stream={field}", "-of", "csv=p=0", path],
                              stdin=subprocess.DEVNULL, capture_output=True, text=True).stdout.strip() or 0)

def read(path):
    w, h = probe(path, "width") or 1920, probe(path, "height") or 1080
    H = round(h * W / w)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"fps={FPS},scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                         stdin=subprocess.DEVNULL, capture_output=True, check=True).stdout
    f = np.frombuffer(raw, dtype=np.uint8); n = len(f) // (W * H)
    f = f[: n * W * H].reshape(n, H, W).astype(np.int16)
    d = np.abs(f[1:] - f[:-1]).mean(axis=(1, 2))
    cuts = np.where(d > 8)[0]
    starts = np.concatenate([[0], cuts + 1]); lengths = np.diff(np.concatenate([starts, [n]])) / FPS
    peaks = [i for i in range(1, len(d) - 1) if d[i] > 1 and d[i] >= d[i - 1] and d[i] >= d[i + 1] and all(abs(i - c) > 3 for c in cuts)]
    flat, run, best = d < 0.15, 0, 0
    for x in flat: run = run + 1 if x else 0; best = max(best, run)
    return {"dur": n / FPS, "cuts": len(cuts), "shots": lengths, "events": len(peaks), "moving": 100 * (d >= 0.15).mean(), "still": best / FPS}

rows = [read(p) for p in a.films]
print(f"{'':22}" + "".join(f"{p.split('/')[-1][:20]:>22}" for p in a.films))
for label, fn in [("duration s", lambda r: f"{r['dur']:.0f}"), ("cuts", lambda r: r["cuts"]),
                  ("shot length s median", lambda r: f"{np.median(r['shots']):.1f}"), ("shot length s min", lambda r: f"{r['shots'].min():.1f}"),
                  ("shot length s max", lambda r: f"{r['shots'].max():.1f}"), ("events inside shots", lambda r: r["events"]),
                  ("events per 10 s", lambda r: f"{10 * r['events'] / max(r['dur'], 1):.1f}"),
                  ("frames that move %", lambda r: f"{r['moving']:.0f}"), ("longest still s", lambda r: f"{r['still']:.1f}")]:
    print(f"{label:22}" + "".join(f"{fn(r):>22}" for r in rows))
if len(rows) == 2:
    t, o = rows; rate_t, rate_o = 10 * t["events"] / max(t["dur"], 1), 10 * o["events"] / max(o["dur"], 1)
    print(f"\ntheirs changes {rate_t:.1f} times per 10 s, ours {rate_o:.1f}; " + ("we hold longer — give more sentences a visual event, or cut on motion" if rate_o < 0.7 * rate_t else "pace is in range"))
