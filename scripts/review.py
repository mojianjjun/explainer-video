#!/usr/bin/env python3
"""让一个会看图的模型审每幕静帧：文字压图、太挤、对比度、空白、字幕看不清。
  review.py out/film.src.stills/ [--vertical out/film.v.src.stills/] [--strict]
四道脚本闸门量的是数字，看不见"字压在图上""右栏挤成三行小字"。CaroCut 的第八步是 Reviewer 看预览提修改意见；
这里用视觉模型做同一件事。要一个 OpenAI 兼容的看图接口：设 EV_VLM_BASE_URL、EV_VLM_API_KEY、EV_VLM_MODEL
（z.ai 的 glm-5.3-flash 可用）。没设就跳过并提醒人看静帧。输出每幕的问题清单；有问题退出 1。"""
import argparse, base64, json, os, pathlib, sys, urllib.request

ap = argparse.ArgumentParser(); ap.add_argument("stills", nargs="+"); ap.add_argument("--strict", action="store_true")
a = ap.parse_args()
base, key, model = os.environ.get("EV_VLM_BASE_URL"), os.environ.get("EV_VLM_API_KEY"), os.environ.get("EV_VLM_MODEL")
if not (base and key and model):
    sys.exit(f"review skipped: set EV_VLM_BASE_URL / EV_VLM_API_KEY / EV_VLM_MODEL to let a vision model read the stills; otherwise look at {a.stills[0]} yourself")
PROMPT = """这是一条讲解短视频的一帧静帧（纸色底，左图右栏，底部一条深色字幕条）。只看画面，不看内容对错。按优先级检查，列出发现的问题，没有就给空数组。每条形如 {"issue": "...", "where": "...", "fix": "..."}。
1（最重要）遮挡：字幕条或任何元素是否盖住了别的文字？有没有文字被遮住一半或只露出上半？有就一定报。
2 文字压在图上、或两块文字互相压。
3 右栏挤：标题断成三行以上、末行只剩一个孤字、说明贴到边缘。
4 大片空白让画面失衡，只报"图区完全空着"这种情况。注意：右栏文字和底部字幕条之间的留白、字幕条上下的留白，是版式固定留给平台界面的，无论横竖都不要报。
5 看不清：太浅太小的说明文字。注意：左上角那行浅灰的小字（眉标）是有意做淡的，不要报。
用中文，最多五条，只返回 JSON 数组。"""
def ask(path):
    b64 = base64.b64encode(pathlib.Path(path).read_bytes()).decode()
    body = {"model": model, "messages": [{"role": "user", "content": [
        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
        {"type": "text", "text": PROMPT}]}], "temperature": 0.1}
    req = urllib.request.Request(base.rstrip("/") + "/chat/completions", data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
    with urllib.request.urlopen(req, timeout=120) as r: txt = json.load(r)["choices"][0]["message"]["content"]
    txt = txt[txt.find("["): txt.rfind("]") + 1]
    return json.loads(txt or "[]")
bad = 0
for d in a.stills:
    for p in sorted(pathlib.Path(d).glob("scene-*.png")):
        try: issues = ask(p)
        except Exception as e: print(f"{d}/{p.name}: 看图接口失败（{str(e)[:80]}）"); bad += 1; continue
        tag = "竖" if ".v." in d else "横"
        if issues:
            bad += 1
            for it in issues: print(f"{tag} {p.stem}  {it.get('issue', '')}  @ {it.get('where', '')}  → {it.get('fix', '')}")
        else: print(f"{tag} {p.stem}  ok")
print(f"\nreview: {bad} 帧有问题" if bad else "\nreview: 每一帧都干净")
sys.exit(1 if bad else 0)
