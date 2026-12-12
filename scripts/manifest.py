#!/usr/bin/env python3
"""写下一条片子背后的决策：用的哪份分镜、什么参数、什么时候。CaroCut 的 progress.yaml 里有 decisions 一节，
目的是重跑可复现、出了问题能追溯。make.sh 在出片后调用。
  manifest.py story.json out/film.manifest.json --voice … --douyin=--douyin --big-captions= …"""
import argparse, datetime, hashlib, json, pathlib, sys

ap = argparse.ArgumentParser(); ap.add_argument("story"); ap.add_argument("out")
for k in ("voice", "douyin", "big-captions", "theme", "carousel", "watermark", "bgm", "mood", "jianying", "vertical", "extra"): ap.add_argument(f"--{k}", default="")
a = ap.parse_args()
story = pathlib.Path(a.story); out = pathlib.Path(a.out)
try: S = json.loads(story.read_text(encoding="utf-8"))
except Exception: S = {}
opts = {k.replace("-", "_"): v for k, v in vars(a).items() if k not in ("story", "out")}   # every option, empty or not: "no bgm" is a decision too
m = {
    "story": {"file": str(story), "sha256_12": hashlib.sha256(story.read_bytes()).hexdigest()[:12], "title": S.get("title"), "episode": S.get("episode"), "series": S.get("series")},
    "decisions": opts,
    "made_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
    "outputs": {k: (out.parent / k).exists() for k in (out.name.replace(".manifest.json", ".mp4"), out.name.replace(".manifest.json", "-vertical.mp4"), out.name.replace(".manifest.json", ".srt"), out.name.replace(".manifest.json", ".publish.txt"))},
    "history": sorted(p.name for p in (out.parent / (out.name.replace(".manifest.json", ".history"))).glob("*.json")) if (out.parent / out.name.replace(".manifest.json", ".history")).exists() else [],
}
out.write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"wrote {out.name}: story {m['story']['sha256_12']}, {', '.join(k for k, v in opts.items() if v not in ('', '0')) or 'default options'}")
