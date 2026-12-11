#!/usr/bin/env python3
"""Scaffold a lecture-anim storyboard from a knowledge graph plus its claims.
  story.py graph.json claims.json -o story.json [--layout circle]
graph.json: nodes (id, label, sub), edges (id, from, to, type, claim), order (edge ids),
            headline / map / takeaway (claim ids), title, kicker, source, medical.
claims.json: claim id -> {"title", "say": [lines] | "text", "action"?, "panel"?}
Emits: hook (ghost) -> map (skeleton, all nodes) -> one close-up per edge in `order` -> close (source).
Nodes without x,y go on a circle; edge type picks the line style. Runs build.py's lint on the result."""
import argparse, json, math, pathlib, subprocess, sys

SKILL = pathlib.Path(__file__).resolve().parent.parent
EDGE_STYLE = {  # graph edge type -> (lecture-anim kind, flow)
    "part_of": ("solid", False), "prerequisite_of": ("solid", False),
    "generates": ("solid", True), "flows_to": ("solid", True),
    "harms": ("solid", False), "leads_to": ("solid", False), "applies_to": ("solid", False),
    "contrasts_with": ("thin", False), "commonly_confused_with": ("thin", False), "restrains": ("thin", False),
}
TYPES_CN = {"restrains": "克", "harms": "伤", "leads_to": "致", "generates": "生", "flows_to": "生",
            "part_of": "属", "prerequisite_of": "前提", "applies_to": "适用", "contrasts_with": "反", "commonly_confused_with": "易混"}

ap = argparse.ArgumentParser()
ap.add_argument("graph"); ap.add_argument("claims"); ap.add_argument("-o", "--out", default="story.json")
ap.add_argument("--no-lint", action="store_true")
ap.add_argument("--episode", type=int, help="this graph is episode N of a series made by book.py plan")
ap.add_argument("--series", default="series.json", help="the series.json from book.py plan (one level up from the episode folder)")
a = ap.parse_args()
G = json.loads(pathlib.Path(a.graph).read_text(encoding="utf-8"))
C = json.loads(pathlib.Path(a.claims).read_text(encoding="utf-8"))

# --- checks that stop before any storyboard is written -----------------------------------------------
problems = []
ids = {n["id"] for n in G.get("nodes", [])}
for e in G.get("edges", []):
    for end in ("from", "to"):
        if e.get(end) not in ids: problems.append(f'edge {e.get("id")} {end} "{e.get(end)}" is not a node')
    if e.get("type") not in EDGE_STYLE: problems.append(f'edge {e.get("id")} has unknown type {e.get("type")!r}')
    if e.get("claim") and e["claim"] not in C: problems.append(f'edge {e.get("id")} claim "{e["claim"]}" not in claims')
for key in ("headline", "map", "takeaway"):
    if G.get(key) and G[key] not in C: problems.append(f'{key} claim "{G[key]}" not in claims')
for eid in G.get("order", []):
    if eid not in {e["id"] for e in G.get("edges", [])}: problems.append(f'order edge "{eid}" not in edges')
if problems:
    print("\n".join("ERROR " + p for p in problems), file=sys.stderr); sys.exit(2)

# --- geometry: nodes without x,y on a circle, 0.9 scale (lessons v11: top node clears the title) --------
nodes = G["nodes"]
if any("x" not in n for n in nodes):
    cx, cy, r = 320, 326, 189
    for i, n in enumerate(nodes):
        ang = -math.pi / 2 + 2 * math.pi * i / len(nodes)
        n.setdefault("x", round(cx + r * math.cos(ang), 1)); n.setdefault("y", round(cy + r * math.sin(ang), 1))
N = {n["id"]: n for n in nodes}
E = {e["id"]: e for e in G["edges"]}

def say_of(cid):
    c = C[cid]
    return c.get("say") or [c["text"]]

def scene_headline():
    c = C[G["headline"]]
    return {"kicker": "", "title": c["title"], "ghost": True, "say": say_of(G["headline"]),
            "panel": c.get("panel") or [{"t": "term", "text": G["title"]}, {"t": "note", "text": G.get("kicker", ""), "b": 2}]}

def scene_map():
    c = C[G["map"]]
    return {"kind": "diagram", "kicker": "先认位置", "title": c["title"], "say": say_of(G["map"]),
            "d": {"base": "dim", "skeleton": True, "stagger": 0.2, "highlight": [{"nodes": [n["id"] for n in nodes], "b": 1}]},
            "panel": c.get("panel") or [{"t": "lead", "text": "　".join((n.get("sub", "").split("·")[-1] + n["label"]) if n.get("sub") else n["label"] for n in nodes)}]}

def scene_edge(e, i):
    c = C[e["claim"]]; s, t = N[e["from"]], N[e["to"]]
    kind, flow = EDGE_STYLE[e["type"]]
    name = lambda n: f'{n["label"]}（{n["sub"]}）' if n.get("sub") else n["label"]
    arrow = f'{name(s)} → {name(t)}'
    panel = c.get("panel") or [{"t": "term", "text": c.get("term", c["title"])},
                               {"t": "rel", "text": arrow + "\n" + (e.get("note") or TYPES_CN.get(e["type"], ""))},
                               *( [{"t": "note", "text": c["action"], "b": 2}] if c.get("action") else [] )]
    return {"kind": "diagram", "kicker": "", "title": c["title"], "say": say_of(e["claim"]),
            "d": {"base": "dim", "focus": [e["from"], e["to"]],
                  "highlight": [{"nodes": [e["from"]], "edges": [e["id"]], "b": 1}], "fill": [{"nodes": [e["to"]], "b": 2}]},
            "panel": panel}

def scene_close():
    c = C[G["takeaway"]]
    notes = [G["source"]] + (["中医理论讲解，不构成医疗建议"] if G.get("medical") else [])
    return {"title": c["title"], "ghost": True, "say": say_of(G["takeaway"]), "hold": 1.4,
            "panel": [{"t": "lead", "text": c.get("lead", G["title"])}, {"t": "note", "text": "\n".join(notes), "b": 2}]}

order = G.get("order") or [e["id"] for e in G["edges"]]
cn = "一二三四五六七八九十"
story = {
    "title": G["title"], "kicker": G.get("kicker", ""), "width": 640, "height": 640,
    "nodes": [{"id": n["id"], "x": n["x"], "y": n["y"], "label": n["label"], **({"sub": n["sub"]} if n.get("sub") else {}), **({"aliases": n["aliases"]} if n.get("aliases") else {})} for n in nodes],
    "edges": [{"id": e["id"], "from": e["from"], "to": e["to"], "kind": EDGE_STYLE[e["type"]][0], **({"flow": True} if EDGE_STYLE[e["type"]][1] else {}),
               **({"curve": e["curve"]} if "curve" in e else {})} for e in G["edges"]],
    "scenes": [scene_headline(), scene_map()] + [scene_edge(E[i], k + 1) for k, i in enumerate(order) if k < 10] + [scene_close()],
}
# 相克线弯出去，免得和相邻的线叠在一起（lessons v1）
thin = [e for e in story["edges"] if e["kind"] == "thin"]
for k, e in enumerate(thin):
    if "curve" not in e and len(thin) >= 5: e["curve"] = 60 if k % 2 == 0 else -60

# One episode of a series (book.py plan): the hook says which section, the close says what comes next, the cast is shared.
if a.episode:
    sp = pathlib.Path(a.series)
    if not sp.exists(): sp = pathlib.Path(a.out).resolve().parent / a.series     # relative to the episode folder, not the shell
    S = json.loads(sp.read_text(encoding="utf-8"))
    ep = next((e for e in S["episodes"] if e["n"] == a.episode), None)
    if not ep: raise SystemExit(f"episode {a.episode} is not in {a.series}")
    story["scenes"][0]["kicker"] = f"《{S['book']}》第{ep['n']}节 · {ep['part']}".rstrip(" ·")
    nxt = next((e for e in S["episodes"] if e["n"] == ep["n"] + 1), None)
    note = story["scenes"][-1]["panel"][-1]
    note["text"] = (note["text"] + "\n" if note.get("text") else "") + (f"下一节：{nxt['title']}" if nxt else "本系列到这一节完")
    story["cast"], story["episode"], story["series"] = "../cast.json", ep["n"], S["book"]

out = pathlib.Path(a.out)
out.write_text(json.dumps(story, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"wrote {out} ({len(story['scenes'])} scenes: hook, map, {len(order)} close-ups, close)")
if not a.no_lint:
    r = subprocess.run([sys.executable, str(SKILL / "scripts" / "build.py"), str(out), "--lint", "--vertical"], stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace")
    print(r.stderr.strip())
    sys.exit(r.returncode)
