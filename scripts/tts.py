#!/usr/bin/env python3
"""Narrate the lines of `render.mjs --lines` with edge-tts. Usage:
  tts.py lines.tsv clips/ [--voice zh-CN-YunyangNeural] [--rate -4%]
Existing clips are kept, so only edited sentences are re-read."""
import argparse, asyncio, os, pathlib

try:
    import edge_tts
except ImportError:
    raise SystemExit("edge-tts is missing. Run: pip install edge-tts")

ap = argparse.ArgumentParser()
ap.add_argument("lines"); ap.add_argument("clips")
ap.add_argument("--voice", default="zh-CN-YunyangNeural"); ap.add_argument("--rate", default="-4%")
a = ap.parse_args()
pathlib.Path(a.clips).mkdir(parents=True, exist_ok=True)
todo = [l.rstrip("\n").split("\t") for l in open(a.lines, encoding="utf-8") if l.strip()]


async def one(i, text):
    out = os.path.join(a.clips, i + ".mp3")
    if os.path.exists(out): return
    for attempt in range(4):   # Microsoft's endpoint now and then drops or throttles a connection; a short backoff covers it
        try:
            await edge_tts.Communicate(text.rstrip(".!！？? "), a.voice, rate=a.rate).save(out + ".tmp")
            os.replace(out + ".tmp", out); return
        except Exception:
            if attempt == 3: raise
            await asyncio.sleep(1.5 * (attempt + 1))


async def main():
    res = await asyncio.gather(*(one(i, t) for i, t in todo), return_exceptions=True)
    failed = [r for r in res if isinstance(r, Exception)]
    print(f"{len(todo) - len(failed)}/{len(todo)} clips in {a.clips}")
    if failed: raise SystemExit(f"failed: {failed[0]}")


asyncio.run(main())
