#!/usr/bin/env python3
"""把一本书拆成一个连续剧集：解析目录，按节切出原文，排成一季的计划。
  book.py plan 书.pdf [书2.pdf …] 输出目录/ [--levels 2] [--offset N] [--min-chars 400] [--max-episodes N]
  book.py status 输出目录/          每一集到了哪一步：原文 / 图 / 分镜 / 成片，并指出下一集
  book.py next 输出目录/            打印下一集的原文（agent 读它，按 references/extract.md 写 graph + claims）
目录从前言页的文字里解析（"标题 …… 页码"），不依赖 PDF 书签——多数扫描书没有书签。层级从序号认：
"第X篇/章/讲/回/卷/课/部分" 是一级、"第X节" 是二级；只有一级时每一条就是一集。书页号优先从每页的页眉
"第 N 页"取，没有页眉的页沿前一页加一；一个页眉都没有的文件按第一条带序号的目录标题在正文里的位置对。
前言 / 序 / 目录 / 附录 / 索引 / 后记不算集。产物：
  输出目录/series.json          一季：{book, page_mapping, episodes:[{n, title, part, pages, chars, dir}]}
  输出目录/cast.json            一季共用的角色表种子
  输出目录/NNN-标题/text.txt    每集的原文，带【书页 N】标记
需要 PyMuPDF（pip install pymupdf）。"""
import argparse, json, pathlib, re, sys

try:
    import pymupdf
except ImportError:
    raise SystemExit("pymupdf is missing. Run: pip install pymupdf")

CN = {c: i for i, c in enumerate("零一二三四五六七八九")}
ap = argparse.ArgumentParser()
ap.add_argument("cmd", choices=["plan", "status", "next"]); ap.add_argument("paths", nargs="+")
ap.add_argument("--levels", type=int, default=2, help="目录到第几级算一集（默认 2：篇下的节）")
ap.add_argument("--offset", type=int, help="没有页眉时：书页 = PDF 页 + 偏移；不给就按第一条带序号的标题定位")
ap.add_argument("--min-chars", type=int, default=400, help="正文短于这么多字的目录条目不算一集")
ap.add_argument("--max-episodes", type=int, default=0, help="只排前 N 集（试跑用）")
ap.add_argument("--title", help="书名，写进每集的钩子和出处；不给用文件名")
a = ap.parse_args()

TOC_LINE = re.compile(r"^\s*(.+?)\s*[.…·\-—＿]{3,}\s*(\d+)\s*$")
ORD = re.compile(r"^第\s*([零一二三四五六七八九十百\d]+)\s*(篇|章|节|讲|回|部分|卷|课)")
SKIP = re.compile(r"^(前言|序言|自序|序|目录|附录|索引|后记|结语|参考文献|致谢|出版说明)")
HDR = re.compile(r"第\s*((?:\d\s*){1,4})\s*页")
TOP = "篇章讲回卷课部分"


def read_pages(path):
    return [p.get_text("text") for p in pymupdf.open(path)]


def book_pages(path, offset):
    """书页号 → 正文。页眉"第 N 页"给出书页号；没有页眉的页沿前一页加一；一个页眉都没有的文件用偏移。"""
    out, book, seen = {}, None, False
    for i, t in enumerate(read_pages(path)):
        m = HDR.search("\n".join(t.splitlines()[:3]))
        if m and len(m.group(1).replace(" ", "")) <= 4:
            book = int(m.group(1).replace(" ", "")); seen = True
            lines = t.splitlines(); t = "\n".join(l for l in lines if not HDR.search(l))
        elif book is None: book = i + 1 + offset
        else: book += 1
        out[book] = re.sub(r"\n{2,}", "\n", t).strip()
    return out, seen


def plan():
    out = pathlib.Path(a.paths[-1]); out.mkdir(parents=True, exist_ok=True)
    files = a.paths[:-1]
    toc = []
    for text in read_pages(files[0])[:15]:
        for line in text.splitlines():
            m = TOC_LINE.match(line)
            if not m: continue
            title, page = m.group(1).strip(), int(m.group(2))
            if SKIP.match(title) or len(title) > 40 or re.search(r"[。！？：:]", title): continue
            o = ORD.match(title)
            level = (1 if (o.group(2) in TOP or a.levels == 1) else 2) if o else 1
            toc.append({"level": level, "title": title, "page": page})
    toc = [t for i, t in enumerate(toc) if i == 0 or t != toc[i - 1]]
    if len(toc) < 3: raise SystemExit(f"目录解析出 {len(toc)} 条，太少：前言页的目录不是「标题 …… 页码」的格式，或者这本书没有目录页")
    first_ord = next((t for t in toc if ORD.match(t["title"])), toc[0])
    probe = re.sub(r"^\s*第\s*[零一二三四五六七八九十百\d]+\s*[篇章节讲回卷课]\s*", "", first_ord["title"])[:6]
    pages, how = {}, None
    for f in files:
        off = a.offset
        if off is None:
            texts = read_pages(f)
            off = next((i + 1 - first_ord["page"] for i, t in enumerate(texts) if i > 10 and probe and probe in t.replace(" ", "")), 0)
        bp, seen = book_pages(f, off)
        pages.update(bp)
        if how is None: how = "页眉" if seen else f"标题定位（{pathlib.Path(f).name} 偏移 {off}）"
    deepest = max(t["level"] for t in toc)
    eps, part = [], ""
    for t in toc:
        if t["level"] == 1: part = t["title"]
        if t["level"] == deepest or len({x["level"] for x in toc}) == 1:
            eps.append({"title": t["title"], "part": part if t["level"] == deepest else "", "page": t["page"]})
    if a.max_episodes: eps = eps[: a.max_episodes]
    for i, e in enumerate(eps): e["end"] = eps[i + 1]["page"] if i + 1 < len(eps) else max(pages) + 1
    series = {"book": a.title or pathlib.Path(files[0]).stem, "page_mapping": how, "episodes": []}
    dropped = []
    for e in eps:
        hi = e["end"] if e["end"] > e["page"] else e["page"] + 1     # two entries on one page: each gets that page
        body = "\n\n".join(f"【书页 {b}】\n{pages[b]}" for b in range(e["page"], hi) if pages.get(b))
        if len(re.sub(r"\s", "", body)) < a.min_chars: dropped.append(e["title"]); continue
        slug = re.sub(r"[\\/:*?\"<>|\s]+", "", e["title"])[:24]
        d = out / f"{len(series['episodes']) + 1:03d}-{slug}"; d.mkdir(exist_ok=True)
        (d / "text.txt").write_text(f"# {e['part']} · {e['title']}\n\n{body}\n", encoding="utf-8")
        series["episodes"].append({"n": len(series["episodes"]) + 1, "title": e["title"], "part": e["part"], "pages": [e["page"], hi - 1], "chars": len(re.sub(r"\s", "", body)), "dir": d.name})
    (out / "series.json").write_text(json.dumps(series, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "cast.json").write_text(json.dumps({"_说明": "一季共用的角色表：节点 id → 别名、副标。每一集的分镜写 \"cast\": \"../cast.json\" 合并进来"}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{series['book']}：{len(toc)} 条目录 → {len(series['episodes'])} 集（书页号来自{how}），在 {out}")
    for e in series["episodes"]: print(f"  {e['n']:03d}  书页 {e['pages'][0]}–{e['pages'][1]}  {e['part'] + ' · ' if e['part'] else ''}{e['title']}  （{e['chars']} 字）")
    if dropped: print("  跳过（正文太短）：" + "、".join(dropped))
    print("下一步：book.py next " + str(out))


def load():
    d = pathlib.Path(a.paths[0]); return d, json.load(open(d / "series.json", encoding="utf-8"))


def stage(d, e):
    p = d / e["dir"]
    if list(p.glob("*.mp4")): return "成片"
    if (p / "story.json").exists(): return "分镜"
    if (p / "graph.json").exists() and (p / "claims.json").exists(): return "图"
    return "原文"


def status():
    d, s = load(); counts = {}
    for e in s["episodes"]:
        st = stage(d, e); counts[st] = counts.get(st, 0) + 1
        print(f"  {e['n']:03d}  {st}  {e['part'] + ' · ' if e['part'] else ''}{e['title']}")
    nxt = next((e for e in s["episodes"] if stage(d, e) == "原文"), None)
    print(f"\n{len(s['episodes'])} 集：" + "，".join(f"{k} {v}" for k, v in counts.items()))
    print("下一集：" + (f"{nxt['n']:03d} {nxt['title']}   → book.py next {d} 读它的原文" if nxt else "没有了，全部到了分镜或成片"))


def nxt():
    d, s = load()
    e = next((e for e in s["episodes"] if stage(d, e) == "原文"), None)
    if not e: raise SystemExit("每一集都有 graph.json 了；接着跑 batch.py " + str(d))
    print(f"===== 第 {e['n']} 集  {e['part'] + ' · ' if e['part'] else ''}{e['title']}  （书页 {e['pages'][0]}–{e['pages'][1]}）=====\n")
    print((d / e["dir"] / "text.txt").read_text(encoding="utf-8"))
    print(f"\n===== 读完按 references/extract.md 写 {d / e['dir'] / 'graph.json'} 和 claims.json，再 story.py 生成分镜；分镜里写 \"cast\": \"../cast.json\"，顶层加 \"episode\": {e['n']} 和 \"series\": \"书名\" =====", file=sys.stderr)


{"plan": plan, "status": status, "next": nxt}[a.cmd]()
