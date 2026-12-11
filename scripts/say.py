#!/usr/bin/env python3
"""把一条分镜的解说词按顺序打成一篇口播稿，念一遍再配音；顺手标出 AI 味的痕迹。
  say.py story.json
CaroCut 在配音前有一步"脚本润色（去 AI 味）"。这里不改写，只把稿子摆出来读：连起来听不顺的、三句一个节奏的、
带 AI 习惯用语的，都指出来，改法由写的人定。只标固定的短语和结构，不打分——打分会在好稿子上报警。"""
import json, pathlib, re, sys

st = json.load(open(sys.argv[1], encoding="utf-8"))
TELLS = [   # 固定短语，来自维基百科 Signs of AI writing 的中文对应；精度优先，宁缺毋滥
    (r"不仅.{0,8}(而且|更|还)", "「不仅…而且」否定式排比：直接说后半句"), (r"(不是|并非).{0,10}而是", "「不是…而是」：直接说是的那一半"),
    (r"不仅仅是", "「不仅仅是」：删掉它，说是什么"), (r"^(此外|然而|总而言之|综上所述|由此可见)", "连接词开头：口播里删掉更顺"),
    (r"值得注意的是", "「值得注意的是」：删掉，直接说事"), (r"^(首先|其次|最后)[，,]", "首先其次最后：口播里像列提纲，改成顺着说"),
    (r"(至关重要|极其重要|深刻|深入探讨|凸显|彰显|赋能)", "AI 高频词：换成具体的动作或数字"), (r"真正的.{0,6}是", "「真正的 X 是」：直接说 X"),
    (r"——", "破折号：口播断句靠标点，改成句号"), (r"令人.{0,4}的是", "「令人…的是」：删掉，直接说那件事"),
    (r"在.{1,8}的世界里", "「在…的世界里」：删掉"), (r"作为.{0,8}的(证明|体现|见证)", "「作为…的证明」：删掉"),
]
issues, lines, lengths = [], [], []
for i, sc in enumerate(st["scenes"], 1):
    say = sc["say"] if isinstance(sc["say"], list) else [sc["say"]]
    for s in say:
        t = s["text"] if isinstance(s, dict) else s
        t = re.sub(r"@[^\s，。！？、：；,.!?:;@]+", lambda m: m.group(0)[1:], t)
        t = re.sub(r"(?<=[\u4e00-\u9fff]) (?=[\u4e00-\u9fff，。！？、：；])", "", t)   # the @ delimiter space is not spoken either
        lines.append((i, sc.get("title", ""), t)); lengths.append(len(t))
        for pat, why in TELLS:
            m = re.search(pat, t)
            if m: issues.append(f"  第 {i} 幕 «{sc.get('title', '')[:12]}»  「{m.group(0)}」  {why}")
# 节奏：连续三句长度几乎一样，读起来像数拍子
for k in range(2, len(lengths)):
    if max(lengths[k - 2:k + 1]) - min(lengths[k - 2:k + 1]) <= 2: issues.append(f"  第 {lines[k][0]} 幕附近  连续三句都是 {lengths[k]} 字上下，节奏像数拍子：改一句的长短"); break
# 重复开头
for k in range(1, len(lines)):
    if lines[k][2][:2] == lines[k - 1][2][:2] and len(lines[k][2]) > 4: issues.append(f"  第 {lines[k][0]} 幕  「{lines[k][2][:2]}」和上一句开头一样"); break
print("口播稿（按顺序念一遍）\n")
for i, title, t in lines: print(f"  {i}  {t}")
total = sum(lengths)
print(f"\n{len(lines)} 句，{total} 字；最短 {min(lengths)}，最长 {max(lengths)}，平均 {total // len(lengths)} 字；估时约 {total * 0.22 + len(lines) * 0.3:.0f} 秒")
if issues: print("\n要看的：\n" + "\n".join(issues)); sys.exit(1)
print("\n没有 AI 味的固定痕迹，节奏也有变化。")
