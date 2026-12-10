#!/usr/bin/env python3
"""Write an SRT from a run: one cue per sentence, from the same cues.json the mix uses.
  srt.py cues.json lines.tsv out.srt
Sentences start where their cue starts and end where the next cue of any kind starts (a scene change ends the line)."""
import json, sys

cues = json.load(open(sys.argv[1], encoding="utf-8"))
lines = [l.rstrip("\n").split("\t")[1] for l in open(sys.argv[2], encoding="utf-8") if l.strip()]
line_cues = [c for c in cues if c["beat"] >= 1]
if len(line_cues) != len(lines): sys.exit(f"{len(line_cues)} sentence cues but {len(lines)} lines")
starts = sorted(c["t"] for c in cues)
def ts(t):
    ms = int(round(t * 1000)); return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
with open(sys.argv[3], "w", encoding="utf-8") as f:
    for i, (c, text) in enumerate(zip(line_cues, lines), 1):
        end = next((t for t in starts if t > c["t"]), c["t"] + 4)
        f.write(f"{i}\n{ts(c['t'])} --> {ts(end)}\n{text}\n\n")
print(f"wrote {sys.argv[3]} ({len(lines)} cues)")
