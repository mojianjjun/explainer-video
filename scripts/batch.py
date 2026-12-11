#!/usr/bin/env python3
"""Render every storyboard in a folder as one series: shared voice, layout and music, numbered, resumable.
  batch.py stories/ outdir [--voice zh-CN-XiaoxiaoNeural] [--douyin] [--mood calm] [--carousel] [--jianying] [--force] [-- --no-vertical]
Each <name>.json becomes outdir/<name>/<name>.mp4 (+ vertical, covers, sheets). A storyboard whose film already
exists is skipped, so an interrupted batch resumes. At the end a table and batch-report.json: per film its
duration, share of moving frames, longest still run, voice lines verified. (ViMax's many-into-one, moyin's
production grade: a 365-episode series is a batch, not 365 commands.)"""
import argparse, json, pathlib, re, subprocess, sys, time

ap = argparse.ArgumentParser(); ap.add_argument("stories"); ap.add_argument("outdir", nargs="?", default=None, help="一季模式（目录里有 series.json）下每一集出在自己的文件夹里，不用给")
ap.add_argument("--voice"); ap.add_argument("--mood"); ap.add_argument("--force", action="store_true")
ap.add_argument("--douyin", action="store_true"); ap.add_argument("--carousel", action="store_true"); ap.add_argument("--jianying", action="store_true"); ap.add_argument("--watermark")
ap.add_argument("rest", nargs="*", help="further make.sh options after --")
a = ap.parse_args()
S = pathlib.Path(__file__).resolve().parent
root = pathlib.Path(a.stories)
if (root / "series.json").exists():   # a series from book.py plan: each episode folder holds its own story.json
    ser = json.load(open(root / "series.json", encoding="utf-8"))
    stories = [root / e["dir"] / "story.json" for e in ser["episodes"] if (root / e["dir"] / "story.json").exists()]
    todo = len(ser["episodes"]) - len(stories)
    if todo: print(f"{ser['book']}：{len(stories)} 集有分镜，{todo} 集还只有原文（book.py next {root}）", file=sys.stderr)
else:
    stories = sorted(p for p in root.glob("*.json") if not p.name.endswith(("-graph.json", "-claims.json")))
if not stories: sys.exit(f"no storyboards in {a.stories}")
opts = ["--douyin"] * a.douyin + ["--carousel"] * a.carousel + ["--jianying"] * a.jianying + (["--watermark", a.watermark] if a.watermark else []) + (["--voice", a.voice] if a.voice else []) + (["--mood", a.mood] if a.mood else []) + a.rest
rows, t_all = [], time.time()
for p in stories:
    name = p.parent.name if (root / "series.json").exists() and p.parent != root else p.stem
    out = p.parent if (root / "series.json").exists() and p.parent != root else pathlib.Path(a.outdir or root / "out") / name
    film = out / f"{name}.mp4"
    if film.exists() and not a.force: print(f"skip   {name} (done)"); rows.append({"name": name, "skipped": True}); continue
    print(f"render {name} …", flush=True); t0 = time.time()
    r = subprocess.run(["bash", str(S / "make.sh"), str(p), str(out), "--name", name, *opts], stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace")
    log = r.stdout + r.stderr
    g = lambda pat: (re.search(pat, log) or [None, "?"])[1]
    row = {"name": name, "ok": r.returncode == 0, "minutes": round((time.time() - t0) / 60, 1),
           "moving_pct": g(r"frames that move: ([\d.]+)%"), "longest_still_s": g(r"longest still run: \d+ frames \(([\d.]+) s\)"),
           "g2": "pass" if "pass G2" in log else ("FAIL" if "FAIL G2" in log else "?"), "verify": g(r"(\d+ of \d+ lines below 75%)")}
    rows.append(row)
    if r.returncode: print(f"  FAILED ({r.returncode}): " + next((l for l in reversed(log.splitlines()) if l.strip()), ""), file=sys.stderr)
print(f"\n{'film':24}{'min':>5}{'moving':>8}{'still s':>9}  {'G2':5}{'verify':>8}")
for r in rows:
    if r.get("skipped"): print(f"{r['name']:24}{'—':>5}{'':>8}{'':>9}  {'':5}{'(done)':>8}"); continue
    print(f"{r['name']:24}{r['minutes']:>5}{r['moving_pct'] + '%':>8}{r['longest_still_s']:>9}  {r['g2']:5}{r['verify']:>8}")
done = [r for r in rows if r.get("ok") is not None]
print(f"\n{sum(r['ok'] for r in done)} rendered, {sum(not r['ok'] for r in done)} failed, {sum(r.get('skipped', False) for r in rows)} skipped, {(time.time() - t_all) / 60:.1f} min")
pathlib.Path(a.outdir or (root if (root / "series.json").exists() else root / "out"), "batch-report.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
sys.exit(1 if any(not r["ok"] for r in done) else 0)
