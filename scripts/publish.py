#!/usr/bin/env python3
"""Write a publish sheet next to the film: title, topics, and the AI-content declaration the platforms require.
  publish.py story.json out/film.publish.txt
China's 《人工智能生成合成内容标识办法》 (in force 2025-09-01) requires generated content to be labelled, and
Douyin (notice of 2026-02-13) limits the reach of unlabelled AI video. A film narrated by a synthetic voice and
drawn by code is such content, so the sheet says so in the first line. The storyboard may carry
"publish": {"title": "…", "tags": ["#…", "#…"], "note": "…"}; without it the title is the film's and a hook line
from the first scene is suggested. Douyin titles cap at 55 characters; three topics is the norm."""
import json, pathlib, sys

story = json.load(open(sys.argv[1], encoding="utf-8"))
pub = story.get("publish") or {}
first = story["scenes"][0]
hook = first.get("title", "")
title = pub.get("title") or f"{hook}｜{story.get('title', '')}".strip("｜")
tags = pub.get("tags") or []
lines = [
    "发布信息 / publish sheet",
    "",
    f"标题（{len(title)} 字，抖音上限 55）：{title}",
    f"话题：{' '.join(tags) if tags else '（分镜里没有 publish.tags，建议 3 个）'}",
    f"简介：{pub.get('note', hook)}",
    "",
    "⚠ 发布时勾选「内容由 AI 生成」：本片配音为合成语音，画面为程序生成。",
    "  《人工智能生成合成内容标识办法》2025-09-01 起施行；抖音 2026-02-13 公告：未标识的 AI 视频限制传播。",
]
if story.get("medical"): lines.append("  片尾已带「不构成医疗建议」。")
pathlib.Path(sys.argv[2]).write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"wrote {sys.argv[2]} ({len(title)}-character title)")
