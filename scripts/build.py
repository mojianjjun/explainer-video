#!/usr/bin/env python3
"""Turn a storyboard JSON into a video deck (HTML). Usage: build.py story.json out.src.html [--vertical]"""
import html, json, pathlib, re, sys

SKILL = pathlib.Path(__file__).resolve().parent.parent


def esc(s):
    return html.escape(str(s), quote=True).replace("\n", "<br>")


def block(b):
    """One right-column block. b = the 1-based sentence from which it is visible (missing: always)."""
    cls = b["t"] + (" pb p%d" % b["b"] if b.get("b") else "")
    if b["t"] == "chips":
        act = b.get("active")
        li = "".join(f'<li class="{"on" if i == act else "past" if act is not None and i < act else ""}">{esc(x)}</li>' for i, x in enumerate(b["items"]))
        return f'<ol class="{cls}">{li}</ol>'
    if b["t"] == "legend":
        solid = '<path d="M2 8H54" stroke="#2B2622" stroke-width="3"/><path d="M54 2L62 8L54 14Z" fill="#2B2622"/>'
        thin = '<path d="M2 8H54" stroke="#2B2622" stroke-width="2"/><path d="M54 2L62 8L54 14Z" fill="#F4EFE4" stroke="#2B2622" stroke-width="2"/>'
        span = "".join(f'<span><svg viewBox="0 0 64 16">{thin if i.get("kind") == "thin" else solid}</svg>{esc(i["text"])}</span>' for i in b["items"])
        return f'<div class="{cls}">{span}</div>'
    if b["t"] == "meter":
        cells = "".join(f'<i class="{"on" if i < b["level"] else ""}"></i>' for i in range(b.get("max", 3)))
        return f'<div class="{cls}"><span>{esc(b["text"])}</span>{cells}</div>'
    return f'<p class="{cls}">{esc(b["text"])}</p>'


def resolve(story, path):
    """huobao-drama's @角色 reference, for diagrams: write "@悲 能克制 @怒" and the sentence names 悲, highlights
    it as a keyword and lights the node on that beat. Also merges cast.json (a series' shared characters) by node id.
    Mutates and returns the story. Names match a node's label or one of its aliases (怒 matches 愤怒 / 怒气)."""
    import os
    cast = story.get("cast")
    if isinstance(cast, str):
        cp = os.path.join(os.path.dirname(os.path.abspath(path)), cast)
        story["cast"] = json.load(open(cp, encoding="utf-8")) if os.path.exists(cp) else {}
    if isinstance(story.get("cast"), dict) and story.get("nodes"):
        for n in story["nodes"]:
            for k, v in (story["cast"].get(n["id"]) or {}).items(): n.setdefault(k, v)
    names = {}   # label or alias -> (id, the word as written, for the caption keyword)
    for n in story.get("nodes") or []:
        for a in [n.get("label", "")] + list(n.get("aliases") or []):
            if a: names[a] = (n["id"], a)
    story["_unresolved"] = []
    if isinstance(story.get("cta"), str) and story["cta"].strip():   # an optional last line ("关注我，每天一个…"), shown with the final sentence
        last = story["scenes"][-1]; n = len(last["say"]) if isinstance(last.get("say"), list) else 1
        last.setdefault("panel", []).append({"t": "tag", "text": story["cta"].strip(), "b": n})
    for sc in story["scenes"]:
        say = sc.get("say")
        if not isinstance(say, list): continue
        for j, s in enumerate(say):
            t = s.get("text") if isinstance(s, dict) else s
            if not isinstance(t, str) or "@" not in t: continue
            hits = []
            def sub(m):
                name = m.group(1)
                if name in names: hits.append(names[name])
                else: story["_unresolved"].append(name)
                return name   # the @ never reaches the caption; an unmatched name is reported, not shown
            t2 = re.sub(r"@([^\s，。！？、：；,.!?:;@]+)", sub, t)
            t2 = re.sub(r"(?<=[\u4e00-\u9fff]) (?=[\u4e00-\u9fff，。！？、：；])", "", t2)   # the space that delimited @name is not spoken: Chinese has none
            if isinstance(s, dict): s["text"] = t2
            else: sc["say"][j] = {"text": t2}
            s = sc["say"][j]
            s.setdefault("kw", [])
            for nid, word in hits:
                if word not in s["kw"]: s["kw"].append(word)
                if sc.get("kind") == "diagram":
                    d = sc.setdefault("d", {}); hl = d.setdefault("highlight", [])
                    e = next((e for e in hl if e.get("b") == j + 1), None)
                    if e is None: hl.append({"nodes": [nid], "b": j + 1})
                    elif nid not in (e.get("nodes") or []): e.setdefault("nodes", []).append(nid)
    return story


def lint(story, vertical=False):
    """Storyboard checks that need no browser. ERROR: build.py or deck.js would crash, or a setting
    silently does nothing. WARN: a rule from references/checklist.md is broken. Returns [(level, where, msg)]."""
    P = []
    err = lambda w, m: P.append(("ERROR", w, m))
    warn = lambda w, m: P.append(("WARN ", w, m))
    scenes = story.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        return [("ERROR", "story", "has no scenes list")]
    table = story.get("table") if isinstance(story.get("table"), dict) else None
    blocks = ("term", "rel", "lead", "note", "tag", "quote", "chips", "legend", "meter")
    total = 0.0
    for i, sc in enumerate(scenes, 1):
        w = f"scene {i}"
        if not isinstance(sc, dict):
            err(w, "is not an object"); continue
        title = sc.get("title")
        if not isinstance(title, str) or not title.strip(): err(w, "missing title")
        else:
            w = f'scene {i} "{title[:12]}"'
            if vertical and len(title) > 16: warn(w, f"title is {len(title)} characters; vertical titles wrap past two lines above 16")
        say = [say] if isinstance(say := sc.get("say"), str) else say
        if not isinstance(say, list) or not say:
            err(w, "missing say"); say = []
        texts = []
        for s in say:
            t = s.get("text") if isinstance(s, dict) else s
            if not isinstance(t, str) or not t.strip():
                err(w, "a say item has no text"); continue
            texts.append(t)
            if len(t) > 20: warn(w, f"sentence is {len(t)} characters, the rule is 20 or fewer: {t[:20]}…")
            if vertical and len(t) > 18 and i == len(scenes): warn(w, f"the last caption is {len(t)} characters; in vertical it wraps past 18 and leaves an orphan: {t}")
            for k in (s.get("kw") or []) if isinstance(s, dict) else []:
                if k not in t: warn(w, f'kw "{k}" is not in its sentence, so it cannot be highlighted')
        if len(texts) > 3: warn(w, f"has {len(texts)} sentences; two per scene reads best")
        kind = sc.get("kind")
        if kind == "table":
            if table is None: err(w, 'kind is table but the story has no "table"')
            else:
                rows = len(table.get("rows") or [])
                if sc.get("row") is not None and not (isinstance(sc["row"], int) and 0 <= sc["row"] < rows):
                    err(w, f"row {sc.get('row')!r} is outside the table (0..{rows - 1})")
                for e in sc.get("em") or []:
                    cells = e.get("cell") or []
                    if cells and not all(isinstance(c, list) and len(c) == 2 for c in cells):
                        err(w, "em.cell must be a list of [row, col] pairs such as [[0, 1], [0, 2]]")
                    if not isinstance(e.get("b", 0), int): err(w, "em.b must be a sentence number")
        elif kind == "custom":
            if not sc.get("html"): err(w, "kind is custom but the scene has no html")
        elif kind == "diagram":
            nodes = {n["id"] for n in sc.get("nodes") or story.get("nodes") or []}
            edges = sc.get("edges") or story.get("edges") or []
            arrows = story.get("arrows") or sc.get("arrows") or []
            for e in [*edges, *arrows]:
                for end in ("from", "to"):
                    if e.get(end) not in nodes: err(w, f'{e.get("id", "?")} {end} "{e.get(end)}" is not a node id')
            d = sc.get("d") or {}
            for key in ("highlight", "fill", "show"):
                for h in d.get(key) or []:
                    for x in h.get("nodes") or []:
                        if x not in nodes: err(w, f'd.{key} node "{x}" is not a node id')
                    if key != "fill":
                        for x in h.get("edges") or []:
                            if x not in {e["id"] for e in edges}: err(w, f'd.{key} edge "{x}" is not an edge id')
            for x in d.get("arrows") or []:
                if x not in {a["id"] for a in arrows}: err(w, f'd.arrows "{x}" is not an arrow id')
            for x in d.get("focus") or []:
                if x not in nodes: err(w, f'd.focus "{x}" is not a node id')
            if "stagger" in d and not (isinstance(d["stagger"], (int, float)) and not isinstance(d["stagger"], bool) and d["stagger"] >= 0):
                err(w, "d.stagger must be a non-negative number of seconds")
            # Consistency (jellyfish's point): a node lit in this scene should be named in this scene.
            said = "".join(texts)
            labels = {n["id"]: [n.get("label", "")] + list(n.get("aliases") or []) for n in story.get("nodes", [])}
            for x in {x for key in ("highlight", "fill") for h in d.get(key) or [] for x in h.get("nodes") or []} | set(d.get("focus") or []):
                if labels.get(x) and not any(a and a in said for a in labels[x]): warn(w, f'lights node "{x}" ({labels[x][0]}) but no sentence in this scene says {labels[x][0]} or an alias; the eye goes where the voice is not')
        elif kind is not None:
            err(w, f'unknown kind {kind!r}: diagram, table, custom, or leave it out')
        for b in sc.get("panel") or []:
            if not isinstance(b, dict) or b.get("t") not in blocks:
                err(w, f"panel block has unknown t {b.get('t') if isinstance(b, dict) else b!r}"); continue
            if "b" in b and not isinstance(b["b"], int): err(w, f"panel {b['t']} block: b must be a sentence number")
            if b["t"] in ("chips", "legend") and not b.get("items"): err(w, f"panel {b['t']} block has no items")
            elif b["t"] == "meter" and "level" not in b: err(w, "panel meter block has no level")
            elif b["t"] not in ("chips", "legend", "meter") and not isinstance(b.get("text"), str): err(w, f"panel {b['t']} block has no text")
            if vertical and b["t"] == "quote": warn(w, "quote renders as two giant lines in vertical and crowds the figure; use lead with a manual line break")
        sec = 0.5 + sum(max(1.5, 0.22 * len(t)) + 0.3 for t in texts) + 0.6 + (sc.get("hold") or 0) if texts else 3.0
        if texts and sec < 5: warn(w, f"lasts about {sec:.0f} s by estimate; a point should stay five seconds")
        if (sc.get("hold") or 0) > 1.5: warn(w, f"hold is {sc['hold']} s; professional end holds run 0.6 to 1.4 s (motionmaxxing G3)")
        events = sum(1 for b in sc.get("panel") or [] if isinstance(b, dict) and isinstance(b.get("b"), int) and b["b"] >= 1)
        for key in ("highlight", "fill", "show"):
            events += sum(1 for h in ((sc.get("d") or {}).get(key) or []) if isinstance(h, dict) and h.get("b", 0) >= 1)
        if len(texts) > 1 and events < len(texts) - 1: warn(w, f"{len(texts)} sentences but only {events} events after beat 0; every sentence needs something moving (look.py will show the still run)")
        total += sec
        for t in texts:
            if re.search(r"\d", t): warn(w, f"digits in a sentence: the voice may read them as a year or a decimal; write them out: {t}")
    if 60 <= total <= 100 or len(scenes) == 0: pass
    else: warn("story", f"runs about {total:.0f} s by estimate; the rule is 60 to 100 s")
    # A palette override must stay readable: WCAG contrast between ink and paper, accent and paper.
    def lum(h):
        h = h.lstrip("#"); r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
        f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
        return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)
    def ratio(a, b):
        la, lb = sorted((lum(a), lum(b)), reverse=True); return (la + 0.05) / (lb + 0.05)
    bg = story.get("bg", "#F4EFE4")
    if re.fullmatch(r"#[0-9a-fA-F]{6}", bg):
        for key, floor in (("ink", 4.5), ("accent", 3.0)):
            c = story.get(key)
            if c and re.fullmatch(r"#[0-9a-fA-F]{6}", c) and ratio(c, bg) < floor: warn("story", f"{key} {c} on bg {bg} has contrast {ratio(c, bg):.1f}:1, under WCAG {floor}:1 — text in that colour is hard to read")
    # Slop tells, from motionmaxxing's page-chrome lint (G5), read for explainers.
    kicked = [sc for sc in scenes if isinstance(sc, dict) and sc.get("kicker")]
    if len(scenes) >= 4 and (story.get("kicker") or len(kicked) == len(scenes)): warn("story", "a kicker on every scene is a label in a corner, the first slop tell — keep it for chapter changes only")
    focused = any((sc.get("d") or {}).get("focus") for sc in scenes if isinstance(sc, dict))
    kinds = {sc.get("kind") for sc in scenes if isinstance(sc, dict)}
    if len(scenes) >= 5 and not focused and not kinds & {"custom", "table"}: warn("story", "every scene is the same wide shot; d.focus to push in on a pair, or a custom / table scene, so the frame changes")
    bgs = {sc.get("bg") for sc in scenes if isinstance(sc, dict) and sc.get("bg")}
    if len(bgs) >= 3: warn("story", "a different flat colour per scene is a swatch deck; keep one ground and let the light move")
    return P


def table(t, sc):
    """A table figure: one row per item; the scene names the row to light up and the cells to stress later."""
    head = "".join(f"<th>{esc(h)}</th>" for h in t["head"])
    rows = ""
    for r, cells in enumerate(t["rows"]):
        tds = ""
        for c, cell in enumerate(cells):
            em = next((e["b"] for e in sc.get("em", []) if [r, c] in e["cell"]), None)
            name = ""
            if isinstance(cell, list):
                cell, name = cell[0], f'<small>{esc(cell[1])}</small>'
            tds += f'<td class="{f"em e{em}" if em else ""}">{esc(cell)}{name}</td>'
        rows += f'<tr class="{sc.get("row") == r and sc.get("row") is not None and "on" or ""}">{tds}</tr>'
    return f'<table class="fig tbl">{"".join(["<thead><tr>", head, "</tr></thead><tbody>", rows, "</tbody>"])}</table>'


def main():
    flags = [a for a in sys.argv[1:] if a.startswith("--")]
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    vertical = "--vertical" in flags
    douyin = "--douyin" in flags  # vertical only: keep text out of the app's overlay zones
    big = "--big-captions" in flags  # Douyin-style large type, no bar, readable muted
    palette = next((x[len("--theme="):] for x in flags if x.startswith("--theme=")), "")  # "night": a dark palette
    if not args: raise SystemExit("usage: build.py story.json out.src.html [--vertical] [--douyin] [--big-captions] [--theme=night] [--lint] [--strict]")
    try:
        story = json.load(open(args[0], encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise SystemExit(f"{args[0]} is not valid JSON: {e}")
    if not isinstance(story, dict): raise SystemExit(f"{args[0]} must be a JSON object with a scenes list")
    story = resolve(story, args[0])
    for name in sorted(set(story.get("_unresolved") or [])): print(f"WARN  story: @{name} matches no node label or alias", file=sys.stderr)
    # Side files for tts.py: a pronunciation dictionary (a misread 多音字 gets a same-sound stand-in for the
    # voice alone; the caption keeps the real characters) and per-sentence voice / rate / pitch.
    for flag, default in (("--pronounce", SKILL / "assets" / "pronounce.json"), ("--voices", None)):
        if flag in sys.argv:
            out = pathlib.Path(sys.argv[sys.argv.index(flag) + 1])
            if flag == "--pronounce":
                data = json.loads(default.read_text(encoding="utf-8")) if default.exists() else {}
                data.update(story.get("pronounce") or {})
            else:
                named = story.get("voices") or {}; data = {}
                for sc in story["scenes"]:
                    say = sc.get("say") if isinstance(sc.get("say"), list) else [sc.get("say")]
                    for s in say:
                        t = s.get("text") if isinstance(s, dict) else s
                        if not isinstance(t, str): continue
                        p = {}
                        if sc.get("rate"): p["rate"] = sc["rate"]
                        if sc.get("pitch"): p["pitch"] = sc["pitch"]
                        if isinstance(s, dict):   # a sentence may switch voice ("voice": "quote" or a full name) or pace; a named voice's own pace beats the scene's, an explicit sentence pace beats both
                            if s.get("voice"):
                                v = s["voice"]; prof = named.get(v) if isinstance(named.get(v), dict) else {}
                                p["voice"] = prof.get("voice", v)   # a named profile's voice, or the raw name
                                for k in ("rate", "pitch"):
                                    if prof.get(k): p[k] = prof[k]
                            for k in ("rate", "pitch"):
                                if s.get(k): p[k] = s[k]
                        if p: data[t] = p
            out.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    problems = lint(story, vertical)
    for lvl, where, msg in problems: print(f"{lvl} {where}: {msg}", file=sys.stderr)
    errs = sum(p[0] == "ERROR" for p in problems)
    print(f"lint: {errs} errors, {len(problems) - errs} warnings", file=sys.stderr)
    if "--lint" in flags: sys.exit(2 if errs else (1 if "--strict" in flags and problems else 0))
    if errs: sys.exit(2)
    story.pop("_unresolved", None)
    if len(args) < 2: raise SystemExit("usage: build.py story.json out.src.html [--vertical]")
    out = pathlib.Path(args[1])
    theme = f':root{{--paper:{story.get("bg", "#F4EFE4")};--ink:{story.get("ink", "#2B2622")};--accent:{story.get("accent", "#B5382A")}}}' if any(k in story for k in ("bg", "ink", "accent")) else ""
    for sc in story["scenes"]:
        for x in sc["say"] if isinstance(sc["say"], list) else [sc["say"]]:
            if len(x["text"] if isinstance(x, dict) else x) < 4:
                print(f"WARNING: a sentence in 「{sc.get('title', '')}」 is under 4 characters: {x!r}")
    sections = []
    for sc in story["scenes"]:
        say = [x["text"] if isinstance(x, dict) else x for x in (sc["say"] if isinstance(sc["say"], list) else [sc["say"]])]
        attrs = f'data-say="{esc(" ".join(x.rstrip("。.!！？?") + "." for x in say))}"'
        if sc.get("hold"):
            attrs += f' data-hold="{sc["hold"]}"'
        body = ""
        if sc.get("kicker", story.get("kicker")):
            body += f'<p class="kicker">{esc(sc.get("kicker") or story["kicker"])}</p>'
        body += f'<h2>{esc(sc["title"])}</h2>'
        body += '<div class="col">' + "".join(block(b) for b in sc.get("panel", [])) + "</div>"
        if sc.get("kind") == "custom":
            body += f'<div class="fig custom">{sc["html"]}</div>'
        if sc.get("kind") == "table":
            body += table(sc.get("table") or story["table"], sc)
        sections.append(f"<section {attrs}>{body}</section>")
    doc = ("<!doctype html>\n<html lang=\"zh-CN\"" + (' data-orient="vertical"' if vertical else "") + (' data-platform="douyin"' if douyin else "") + (' data-captions="big"' if big else "") + (f' data-theme="{palette}"' if palette else "") + ">\n<head>\n<meta charset=\"utf-8\">\n<title>" + esc(story.get("title", "")) + "</title>\n<style>"
           + (SKILL / "assets/deck.css").read_text(encoding="utf-8") + theme + "</style>\n</head>\n<body>\n"
           + f'<div class="wash"><i class="w1"></i><i class="w2"></i></div>\n<div id="fig"></div>\n' + "\n".join(sections)
           + "\n<script>window.__STORY__=" + json.dumps(story, ensure_ascii=False) + ";</script>\n<script>"
           + (SKILL / "assets/vendor/gsap.min.js").read_text(encoding="utf-8") + "</script>\n<script>" + (SKILL / "assets/vendor/icons.js").read_text(encoding="utf-8") + "</script>\n<script>" + (SKILL / "assets/deck.js").read_text(encoding="utf-8") + "</script>\n</body>\n</html>\n")
    out.write_text(doc, encoding="utf-8")
    print(f"wrote {out} ({len(sections)} scenes)")


if __name__ == "__main__":
    main()
