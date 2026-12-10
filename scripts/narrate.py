#!/usr/bin/env python3
"""Turn plain narration into a storyboard, the moshuo-video path into the same pipeline and gates.
Paragraphs (blank-line separated) become scenes; sentences (。！？) become captions and beats.
  narrate.py narration.txt --title "钩子标题" > story.json     then  make.sh story.json out
Every sentence needs a visual event, so each sentence after the first slides its own short lead in; the
lint still warns when a sentence is too long — trim the text, not the rule."""
import argparse, json, pathlib, re, sys

ap = argparse.ArgumentParser(); ap.add_argument("narration"); ap.add_argument("--title", default="", help="hook title; defaults to the first sentence, trimmed to 16 characters")
ap.add_argument("--kicker", default="")
a = ap.parse_args()
paras = [p.strip().replace("\n", "") for p in re.split(r"\n\s*\n", pathlib.Path(a.narration).read_text(encoding="utf-8")) if p.strip()]
if not paras: sys.exit("narration is empty")
first_sentence = re.split(r"(?<=[。！？])", paras[0])[0].strip()
title = a.title or (first_sentence if len(first_sentence) <= 16 else first_sentence[:15].rstrip("，,、") + "…")
split = lambda p: [s for s in re.split(r"(?<=[。！？])", p) if s.strip()]
scenes = []
for i, p in enumerate(paras):
    sents = split(p)
    if i == 0 and len(sents) > 1 and sents[0].strip("。！？") == title.strip("。！？"): sents = sents[1:]   # the title line is the caption too, unless it is all there is
    sc_title = title if i == 0 else (sents[0][:14] if len(sents[0]) > 16 else sents[0].rstrip("。！？"))
    panel = [{"t": "lead", "text": s.rstrip("。！？")[:12], "b": k + 1} for k, s in enumerate(sents[1:])] if len(sents) > 1 else []
    sc = {"kicker": a.kicker, "title": sc_title, "say": sents, "panel": panel}
    if i == len(paras) - 1: sc["hold"] = 1.2
    scenes.append(sc)
print(json.dumps({"title": title, "kicker": a.kicker, "scenes": scenes}, ensure_ascii=False, indent=1))
