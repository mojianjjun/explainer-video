#!/usr/bin/env python3
"""客观初筛配乐候选：频谱重心、低频占比、声音密度、响度、时长，排一张表。
  bgm_pick.py 候选目录/ [--top 3]
"浑厚"听得出但说不清，能量说清：重心越低、150 Hz 以下占比越高、有声音的帧越多，越厚。每首都算同一组
数字，排名只用来把十首缩到三首，最后哪首合适由耳朵定。只读不改，不下载。"""
import argparse, pathlib, subprocess
import numpy as np

ap = argparse.ArgumentParser(); ap.add_argument("folder"); ap.add_argument("--top", type=int, default=3)
ap.add_argument("--min", type=float, default=45, help="比片长还短的曲子直接列出但不排名（默认 45 秒）")
a = ap.parse_args()
sr = 22050
rows = []
for p in sorted(pathlib.Path(a.folder).glob("*")):
    if p.suffix.lower() not in (".mp3", ".wav", ".m4a", ".flac", ".ogg", ".aac"): continue
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], stdin=subprocess.DEVNULL, capture_output=True)
    if r.returncode or len(r.stdout) < sr: print(f"跳过 {p.name}：解不开"); continue
    x = np.frombuffer(r.stdout, dtype=np.float32); dur = len(x) / sr
    hop = sr // 20                                   # 50 ms 帧
    frames = x[: (len(x) // hop) * hop].reshape(-1, hop)
    rms = np.sqrt((frames ** 2).mean(axis=1) + 1e-12)
    density = float((rms > 10 ** (-40 / 20)).mean())
    spec = np.abs(np.fft.rfft(frames * np.hanning(hop), axis=1)).mean(axis=0)
    freqs = np.fft.rfftfreq(hop, 1 / sr)
    centroid = float((spec * freqs).sum() / (spec.sum() or 1))
    low = float(spec[freqs < 150].sum() / (spec.sum() or 1))
    lufs = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-i", str(p), "-af", "ebur128=framelog=quiet", "-f", "null", "-"], stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    import re
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", lufs); I = float(m[-1]) if m else float("nan")
    rows.append({"file": p.name, "dur": dur, "centroid": centroid, "low": low, "density": density, "lufs": I})
for r in rows:   # 厚度分：重心低（≤400 Hz 为满分）、低频多（≥25% 满分）、密度高（≥70% 满分）；三项等权
    r["thick"] = round(100 * (max(0, 1 - (r["centroid"] - 200) / 800)) / 3 + 100 * min(1, r["low"] / 0.25) / 3 + 100 * min(1, r["density"] / 0.7) / 3, 1)
print(f"{'曲子':36}{'秒':>6}{'重心Hz':>8}{'低频%':>7}{'密度%':>7}{'LUFS':>7}{'厚度':>6}")
for r in sorted(rows, key=lambda r: -r["thick"]):
    print(f"{r['file'][:34]:36}{r['dur']:6.0f}{r['centroid']:8.0f}{100 * r['low']:7.0f}{100 * r['density']:7.0f}{r['lufs']:7.1f}{r['thick']:6}")
long = [r for r in rows if r["dur"] >= a.min]
short = [r for r in rows if r["dur"] < a.min]
if short: print("不排名（太短，60 秒的片会循环到听出来）：" + ", ".join(r["file"] for r in short))
if long:
    long.sort(key=lambda r: -r["thick"])
    print("\n先听这三首：" + "、".join(r["file"] for r in long[: a.top]))
    print("选定后：make.sh … --bgm 候选目录/" + long[0]["file"])
