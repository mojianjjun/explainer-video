#!/usr/bin/env python3
"""Contact sheet of frames pulled from an MP4, for checking a cut without watching it.
  shots.py out.mp4 sheet.jpg [--at 12,30,58] [--n 12] [--cols 3]"""
import argparse, pathlib, subprocess, tempfile

ap = argparse.ArgumentParser()
ap.add_argument("mp4"); ap.add_argument("out")
ap.add_argument("--at", help="comma-separated seconds"); ap.add_argument("--n", type=int, help="evenly spaced frames")
ap.add_argument("--cols", type=int, default=3)
a = ap.parse_args()
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", a.mp4], stdin=subprocess.DEVNULL, capture_output=True, text=True).stdout.strip())
times = [float(t) for t in a.at.split(",")] if a.at else [dur * (k + 0.5) / a.n for k in range(a.n or 12)]
bad = sorted(t for t in times if not 0 <= t < dur)
if bad: raise SystemExit(f"video is {dur:.0f}s; these times are outside it: {bad}")
tmp = pathlib.Path(tempfile.mkdtemp())
h, w = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=height,width", "-of", "csv=p=0", a.mp4], stdin=subprocess.DEVNULL, capture_output=True, text=True).stdout.strip().split(",")[::-1]  # ffprobe prints width first
scale = "scale=-1:640" if int(h) > int(w) else "scale=640:-1"

for k, t in enumerate(times):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", a.mp4, "-frames:v", "1", "-vf",
                    f"{scale},drawtext=text='{t:.0f}s':x=8:y=8:fontsize=26:fontcolor=red:box=1:boxcolor=white", "-q:v", "3", str(tmp / f"{k}.jpg")], stdin=subprocess.DEVNULL, check=True)
rows = (len(times) + a.cols - 1) // a.cols
inputs, graph = [], []
for k in range(len(times)): inputs += ["-i", str(tmp / f"{k}.jpg")]
for r in range(rows):
    row = [k for k in range(r * a.cols, min((r + 1) * a.cols, len(times)))]
    graph.append("".join(f"[{k}]" for k in row) + (f"hstack=inputs={len(row)}" if len(row) > 1 else "copy") + f",pad=width={(640 if int(h) <= int(w) else 360) * a.cols}:height=ih:color=white[r{r}]")
if rows > 1: graph.append("".join(f"[r{r}]" for r in range(rows)) + f"vstack=inputs={rows}[out]")
else: graph.append("[r0]null[out]")
subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(graph), "-map", "[out]", "-q:v", "3", a.out], stdin=subprocess.DEVNULL, check=True)
print(f"wrote {a.out} ({len(times)} frames, video {dur:.0f}s)")
