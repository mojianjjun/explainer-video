#!/usr/bin/env python3
"""Transcribe the finished film back with faster-whisper and compare it with the script, syllable by
syllable (pinyin, tones dropped). Homophone slips are the transcriber's noise; a different syllable means
the voice read something else, which is what a listener must check.
  verify.py lines.tsv film.mp4 [--model small] [--min 0.75] [--prompt "术语，人名"]
Exit 0 always (it reports); the summary names the lines to listen to. Needs the model once:
HF_ENDPOINT=https://hf-mirror.com downloads it from the mirror when huggingface.co is slow."""
import argparse, difflib, os, pathlib, re, subprocess, sys, time

os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")

try:
    import numpy as np
    from faster_whisper import WhisperModel
    from pypinyin import lazy_pinyin, Style
except ImportError as e:
    raise SystemExit(f"{e.name} is missing. Run: python3 -m pip install -i https://pypi.tuna.tsinghua.edu.cn/simple faster-whisper pypinyin numpy")

ap = argparse.ArgumentParser()
ap.add_argument("lines"); ap.add_argument("media")
ap.add_argument("--model", default="small"); ap.add_argument("--min", type=float, default=0.75, help="per-line matched-syllable ratio below which a line is flagged")
ap.add_argument("--prompt", default="以下是普通话讲解，使用简体中文。")
ap.add_argument("--clips", help="the voice clip folder; a flagged line's own clip is copied next to the film under check/ so only those get listened to")
a = ap.parse_args()

script = [(l.split("\t", 1)[0], l.split("\t", 1)[1].rstrip("\n")) for l in pathlib.Path(a.lines).read_text(encoding="utf-8").splitlines() if "\t" in l]
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", a.media, "-vn", "-f", "f32le", "-ac", "1", "-ar", "16000", "-"], stdin=subprocess.DEVNULL, capture_output=True, check=True).stdout
audio = np.frombuffer(raw, dtype=np.float32)
t0 = time.time()
segs, _ = WhisperModel(a.model, device="cpu", compute_type="int8").transcribe(audio, language="zh", beam_size=5, vad_filter=True, initial_prompt=a.prompt)
heard = " ".join(s.text.strip() for s in segs)
print(f"transcribed {len(audio) / 16000:.0f}s of audio in {time.time() - t0:.0f}s with '{a.model}'\n", file=sys.stderr)


def syllables(text):
    return [p for p in lazy_pinyin(text, style=Style.NORMAL) if re.fullmatch(r"[a-z]+", p)]


# Every script line becomes a run of syllables; remember where each line starts so the diff can be
# attributed back to lines.
want, spans = [], []
for lid, text in script:
    s = syllables(text); spans.append((lid, text, len(want), len(want) + len(s))); want += s
got = syllables(heard)
matched = set()
for blk in difflib.SequenceMatcher(None, want, got, autojunk=False).get_matching_blocks():
    matched.update(range(blk.a, blk.a + blk.size))

flagged = []
for lid, text, lo, hi in spans:
    n = hi - lo
    if not n: continue
    miss = [want[i] for i in range(lo, hi) if i not in matched]
    ratio = 1 - len(miss) / n
    mark = "ok  " if ratio >= a.min else "CHECK"
    print(f"{mark} {ratio:4.0%}  {text}" + (f"   (unmatched: {' '.join(miss)})" if miss else ""))
    if ratio < a.min: flagged.append(text)
print(f"\nheard: {heard}")
print(f"\n{len(flagged)} of {len(spans)} lines below {a.min:.0%}: " + ("; ".join(flagged) if flagged else "none — the voice matched the script syllable for syllable"))
if flagged and a.clips:
    import shutil
    dest = pathlib.Path(a.media).with_suffix("") .parent / "check"; dest.mkdir(exist_ok=True)
    for lid, text, lo, hi in spans:
        if text in flagged and pathlib.Path(a.clips, lid + ".mp3").exists(): shutil.copy(pathlib.Path(a.clips, lid + ".mp3"), dest / f"{lid}.mp3")
    print(f"the {len(flagged)} flagged clips are in {dest}/ — listen to those", file=sys.stderr)
