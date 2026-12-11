#!/usr/bin/env python3
"""用 edge-tts 念 `render.mjs --lines` 出来的句子。
  tts.py lines.tsv clips/ [--voice zh-CN-YunyangNeural] [--rate -4%] [--pronounce dict.json] [--voices per_line.json]
  tts.py --audition "一句话" --out 试听/            八个中文音色各念一遍，挑账号音色用
已有的片段保留，只重配改过的句子。每个片段归一到 -20 LUFS（实测各句差到 6 LU，不归一成品里一句大一句小）。
--pronounce：多音字同音替身，只作用于送给引擎的文字；--voices：按句子给音色 / 语速 / 音高，由 build.py --voices 导出。"""
import argparse, asyncio, json, os, pathlib, re, subprocess

try:
    import edge_tts
except ImportError:
    raise SystemExit("edge-tts is missing. Run: pip install edge-tts")

ap = argparse.ArgumentParser()
ap.add_argument("lines", nargs="?"); ap.add_argument("clips", nargs="?")
ap.add_argument("--voice", default="zh-CN-YunyangNeural"); ap.add_argument("--rate", default="-4%")
ap.add_argument("--pronounce", help="同音替身词典，最长匹配"); ap.add_argument("--voices", help="按句子文本查的音色 / 语速 / 音高")
ap.add_argument("--audition", help="一句话试听所有中文音色，写到 --out"); ap.add_argument("--out", default="audition")
ap.add_argument("--lufs", type=float, default=-20, help="每个片段归一到这个响度")
a = ap.parse_args()

pron = json.load(open(a.pronounce, encoding="utf-8")) if a.pronounce else {}
pron = {k: v for k, v in pron.items() if not k.startswith("_")}
keys = sorted(pron, key=len, reverse=True)
def spoken(text):   # the stand-ins go to the engine only; the caption and the clip id keep the real characters
    for k in keys: text = text.replace(k, pron[k])
    return text
voices = json.load(open(a.voices, encoding="utf-8")) if a.voices else {}

def lufs(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-i", str(path), "-af", "ebur128=framelog=quiet", "-f", "null", "-"], stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace")
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    return float(m[-1]) if m else None

def normalize(path):
    """Gain the clip to the target loudness; a no-op within half a LU, so a normalised clip is never re-encoded."""
    cur = lufs(path)
    if cur is None or abs(cur - a.lufs) < 0.5: return
    tmp = str(path) + ".n.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(path), "-af", f"volume={a.lufs - cur:.2f}dB,alimiter=limit=0.5:level=0", "-ar", "24000", "-ac", "1", tmp], stdin=subprocess.DEVNULL, check=True)   # level=0: the limiter must not re-normalise by peak
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-c:a", "libmp3lame", "-q:a", "2", str(path)], stdin=subprocess.DEVNULL, check=True)
    os.remove(tmp)

async def synth(text, voice, rate, pitch, out):
    for attempt in range(4):   # 微软的端点偶尔断连或限流，短退避能盖住
        try:
            kw = {"rate": rate}
            if pitch: kw["pitch"] = pitch
            await edge_tts.Communicate(spoken(text.rstrip(".!！？? ")), voice, **kw).save(out + ".tmp")
            os.replace(out + ".tmp", out); return
        except Exception:
            if attempt == 3: raise
            await asyncio.sleep(1.5 * (attempt + 1))

async def main():
    if a.audition:
        out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
        vs = [v["ShortName"] for v in await edge_tts.list_voices() if v["Locale"] == "zh-CN"]
        await asyncio.gather(*(synth(a.audition, v, "-4%", None, str(out / f"{v}.mp3")) for v in vs))
        print(f"{len(vs)} 个音色各念一遍，在 {out}/：" + ", ".join(vs)); return
    if not (a.lines and a.clips): raise SystemExit("usage: tts.py lines.tsv clips/  或  tts.py --audition 一句话 --out 目录/")
    pathlib.Path(a.clips).mkdir(parents=True, exist_ok=True)
    todo = [l.rstrip("\n").split("\t") for l in open(a.lines, encoding="utf-8") if l.strip()]
    async def one(i, text):
        p = voices.get(text, {})
        path = os.path.join(a.clips, i + ".mp3")
        if not os.path.exists(path):
            await synth(text, p.get("voice", a.voice), p.get("rate", a.rate), p.get("pitch"), path)
        normalize(path)
    res = await asyncio.gather(*(one(i, t) for i, t in todo), return_exceptions=True)
    failed = [r for r in res if isinstance(r, Exception)]
    print(f"{len(todo) - len(failed)}/{len(todo)} clips in {a.clips}, each normalised to {a.lufs:.0f} LUFS")
    if failed: raise SystemExit(f"failed: {failed[0]}")

asyncio.run(main())
