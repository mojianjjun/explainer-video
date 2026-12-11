#!/usr/bin/env python3
"""Unit tests for build.py's storyboard lint. Run: python3 scripts/selftest.py"""
import json, pathlib, unittest
import build

K = "黄帝内经 · 测试"
HERE = pathlib.Path(__file__).resolve().parent


def scene(**kw):
    # two ten-character sentences so the five-second rule stays quiet in tests that do not target it
    s = {"title": "结论", "say": ["这一句解说词有十个字", "再补一句凑够五秒时长"], "kicker": K}
    s.update(kw)
    return s


def story(*scenes, **g):
    s = {"title": "测试", "kicker": K, "scenes": list(scenes)}
    s.update(g)
    return s


def errors(st, vertical=False):
    return [p for p in build.lint(st, vertical) if p[0] == "ERROR"]


def msgs(st, vertical=False):
    return [m for _, _, m in build.lint(st, vertical)]


class Lint(unittest.TestCase):
    def test_minimal_story_has_no_errors(self):
        self.assertEqual(errors(story(scene(), scene())), [])

    def test_missing_title_and_say_are_errors(self):
        ps = build.lint(story({"say": ["x"]}, {"title": "有标题无解说"}))
        self.assertEqual(sum("missing title" in m for _, _, m in ps), 1)
        self.assertEqual(sum("missing say" in m for _, _, m in ps), 1)

    def test_edge_to_unknown_node_is_an_error(self):
        nodes = [{"id": "a", "x": 0, "y": 0, "label": "甲"}, {"id": "b", "x": 1, "y": 1, "label": "乙"}]
        edges = [{"id": "e", "from": "a", "to": "c"}]
        self.assertTrue(any('to "c"' in m for m in msgs(story(scene(kind="diagram"), nodes=nodes, edges=edges))))

    def test_scene_override_nodes_uses_scene_edges(self):
        g = {"nodes": [{"id": "a", "x": 0, "y": 0, "label": "甲"}], "edges": []}
        sc = scene(kind="diagram", nodes=[{"id": "z", "x": 0, "y": 0, "label": "丙"}], edges=[{"id": "e", "from": "z", "to": "a"}])
        self.assertTrue(errors(story(sc, **g)))

    def test_d_highlight_unknown_node_is_an_error(self):
        nodes = [{"id": "a", "x": 0, "y": 0, "label": "甲"}]
        sc = scene(kind="diagram", d={"highlight": [{"nodes": ["nope"], "b": 1}]})
        self.assertTrue(errors(story(sc, nodes=nodes)))

    def test_flat_em_cell_is_an_error(self):
        tbl = {"head": ["季节", "起居"], "rows": [[["春", "发陈"], "夜卧早起"]]}
        self.assertTrue(errors(story(scene(kind="table", em=[{"cell": [0, 1], "b": 2}]), table=tbl)))
        self.assertEqual(errors(story(scene(kind="table", em=[{"cell": [[0, 1]], "b": 2}]), table=tbl)), [])

    def test_panel_b_must_be_int(self):
        self.assertTrue(errors(story(scene(panel=[{"t": "note", "text": "x", "b": "2"}]))))

    def test_table_without_global_table_is_error(self):
        self.assertTrue(errors(story(scene(kind="table"))))

    def test_long_sentence_and_missing_kw_warn(self):
        ms = msgs(story(scene(say=[{"text": "这一句明显超过二十个字了用来测试长度规则是否生效", "kw": ["不在句里"]}])))
        self.assertTrue(any("20" in m for m in ms))
        self.assertTrue(any("cannot be highlighted" in m for m in ms))
        self.assertEqual(errors(story(scene(say=[{"text": "这一句明显超过二十个字了用来测试长度规则是否生效", "kw": ["不在句里"]}]))), [])

    def test_long_title_warns_only_in_vertical(self):
        st = story(scene(title="这是一个超过了十六个字长度的竖屏标题"))
        self.assertFalse(any("title is 18" in m for m in msgs(st)))
        self.assertTrue(any("title is 18" in m for m in msgs(st, True)))

    def test_quote_block_warns_only_in_vertical(self):
        st = story(scene(panel=[{"t": "quote", "text": "引文"}]))
        self.assertFalse(any("quote renders" in m for m in msgs(st)))
        self.assertTrue(any("quote renders" in m for m in msgs(st, True)))

    def test_long_last_caption_warns_in_vertical(self):
        st = story(scene(), scene(say=["这是最后一句它的长度超过十八个字会在竖屏折行"]))
        self.assertFalse(any("last caption" in m for m in msgs(st)))
        self.assertTrue(any("last caption" in m for m in msgs(st, True)))

    def test_short_scene_warns(self):
        self.assertTrue(any("five seconds" in m for m in msgs(story(scene(say=["短句"])))))

    def test_duration_out_of_range_warns(self):
        self.assertTrue(any("60 to 100" in m for m in msgs(story(*[scene() for _ in range(30)]))))

    def test_real_examples_have_no_errors(self):
        for f in sorted((HERE.parent / "assets" / "examples").glob("*.json")):
            if f.name.endswith(("-graph.json", "-claims.json")): continue  # story.py inputs, not storyboards
            with self.subTest(example=f.name):
                self.assertEqual(errors(json.loads(f.read_text(encoding="utf-8")), True), [])


NODES = [{"id": "mu", "x": 320, "y": 131, "label": "怒", "aliases": ["愤怒"]},
         {"id": "jin", "x": 320, "y": 420, "label": "悲", "aliases": ["难过"]}]
EDGES = [{"id": "e", "from": "jin", "to": "mu", "kind": "thin"}]


def diagram(say, **d):
    s = {"kind": "diagram", "title": "对照", "say": say}
    if d: s["d"] = d
    return s


class Resolve(unittest.TestCase):
    """@name references, aliases and cast merging — the logic with the most edges, pinned after four hand fixes."""
    def resolved(self, *scenes, path="x.json", **g):
        st = {"title": "t", "nodes": NODES, "edges": EDGES, "scenes": list(scenes)}; st.update(g)
        return build.resolve(st, path)

    def test_at_reference_strips_the_sign_and_lights_the_node(self):
        st = self.resolved(diagram(["@难过 能克制 @愤怒"]))
        s = st["scenes"][0]["say"][0]
        self.assertEqual(s, {"text": "难过能克制愤怒", "kw": ["难过", "愤怒"]})        # the keyword is the word spoken, not the label; the delimiter space is gone
        self.assertEqual(st["scenes"][0]["d"]["highlight"], [{"nodes": ["jin", "mu"], "b": 1}])

    def test_at_reference_merges_into_an_existing_highlight_entry(self):
        st = self.resolved(diagram(["@难过 能克制 @愤怒", "第二句解说词有十个字"], highlight=[{"nodes": ["jin"], "edges": ["e"], "b": 1}]))
        self.assertEqual(st["scenes"][0]["d"]["highlight"], [{"nodes": ["jin", "mu"], "edges": ["e"], "b": 1}])   # same beat: merged into the one entry

    def test_unmatched_at_is_reported_and_still_stripped(self):
        st = self.resolved(diagram(["想一件 @悲伤 的事"]))
        self.assertEqual(st["scenes"][0]["say"][0]["text"], "想一件悲伤的事")
        self.assertEqual(st["_unresolved"], ["悲伤"])
        self.assertNotIn("d", st["scenes"][0])                                           # nothing to light, so no highlight list at all

    def test_alias_satisfies_the_consistency_lint(self):
        lit = {"focus": ["mu", "jin"], "highlight": [{"nodes": ["mu"], "b": 1}]}   # 怒 is lit; 悲 is only in focus
        st = self.resolved(diagram(["忧郁伤肝，难过能克制"], **lit))
        self.assertTrue(any("lights node" in m for m in msgs(st)), "忧郁 is not an alias of 怒: must warn")
        st = self.resolved(diagram(["愤怒伤肝，难过能克制"], **lit))
        self.assertFalse(any("lights node" in m for m in msgs(st)), "愤怒 is an alias of 怒: no warning")

    def test_cast_file_merges_by_node_id_without_overriding(self):
        import tempfile, os
        with tempfile.TemporaryDirectory() as tmp:
            cast = {"mu": {"aliases": ["发火"], "sub": "肝·木"}, "jin": {"sub": "肺·金"}}
            p = os.path.join(tmp, "cast.json"); open(p, "w", encoding="utf-8").write(json.dumps(cast))
            st = self.resolved(diagram(["愤怒伤肝"], focus=["mu", "jin"]), path=os.path.join(tmp, "story.json"), cast="cast.json")
            self.assertEqual(st["nodes"][0]["aliases"], ["愤怒"])                        # setdefault: the storyboard's own value wins
            self.assertEqual(st["nodes"][0]["sub"], "肝·木")
            self.assertEqual(st["nodes"][1]["sub"], "肺·金")


class Scripts(unittest.TestCase):
    """story.py and narrate.py are run as programs: their output must lint and carry the fields the pipeline reads."""
    def test_story_scaffold_lints_and_keeps_aliases(self):
        import subprocess, sys, tempfile, os
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "story.json")
            r = subprocess.run([sys.executable, str(HERE / "story.py"), str(HERE.parent / "assets/examples/xiangsheng-graph.json"),
                                str(HERE.parent / "assets/examples/xiangsheng-claims.json"), "-o", out], stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(r.returncode, 0, r.stderr)
            st = json.load(open(out, encoding="utf-8"))
            self.assertEqual([s.get("kind") for s in st["scenes"]][2:-1], ["diagram"] * 3)   # hook, map, three close-ups, close
            self.assertTrue(all("focus" in s["d"] for s in st["scenes"][2:-1]))
            self.assertEqual(errors(st, True), [])

    def test_narrate_title_comes_from_the_first_line(self):
        import subprocess, sys, tempfile, os
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "n.txt")
            open(p, "w", encoding="utf-8").write("钩子就是这一句标题\n\n第二段的第一句话比较长一些。\n最后一段。")
            r = subprocess.run([sys.executable, str(HERE / "narrate.py"), p], stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8")
            st = json.loads(r.stdout)
            self.assertEqual(st["title"], "钩子就是这一句标题")                        # not the last paragraph's line (the loop-variable bug)
            self.assertEqual(len(st["scenes"]), 2)
            self.assertEqual(errors(st), [])

    def test_low_contrast_palette_warns(self):
        st = story(scene(), scene(), bg="#F4EFE4", ink="#D9D0BF")                   # ink the colour of the paper
        self.assertTrue(any("contrast" in m for m in msgs(st)))
        st = story(scene(), scene(), bg="#F4EFE4", ink="#2B2622")
        self.assertFalse(any("contrast" in m for m in msgs(st)))

    def test_voices_export_follows_scene_and_sentence(self):
        import subprocess, sys, tempfile, os
        with tempfile.TemporaryDirectory() as tmp:
            sp = os.path.join(tmp, "s.json"); vp = os.path.join(tmp, "v.json")
            st = story({"title": "甲", "say": ["第一句话十个字啊", {"text": "第二句话换个人念", "voice": "quote"}], "rate": "+6%"},
                       {"title": "乙", "say": ["第三句话默认念法"]}, voices={"quote": {"voice": "zh-CN-YunjianNeural", "rate": "-8%"}})
            open(sp, "w", encoding="utf-8").write(json.dumps(st, ensure_ascii=False))
            subprocess.run([sys.executable, str(HERE / "build.py"), sp, os.path.join(tmp, "o.html"), "--voices", vp], stdin=subprocess.DEVNULL, capture_output=True)
            v = json.load(open(vp, encoding="utf-8"))
            self.assertEqual(v["第一句话十个字啊"], {"rate": "+6%"})                        # the scene's pace
            self.assertEqual(v["第二句话换个人念"], {"rate": "-8%", "voice": "zh-CN-YunjianNeural"})   # the named voice carries its own pace
            self.assertNotIn("第三句话默认念法", v)                                           # nothing special, nothing written

    def test_story_episode_joins_a_series(self):
        import subprocess, sys, tempfile, os, json as J
        with tempfile.TemporaryDirectory() as tmp:
            tmp = pathlib.Path(tmp); (tmp / "ep").mkdir()
            (tmp / "series.json").write_text(J.dumps({"book": "测试书", "episodes": [
                {"n": 1, "title": "第一节 道", "part": "第一篇 上古", "pages": [9, 9], "dir": "001-道"},
                {"n": 2, "title": "第二节 阴阳", "part": "第一篇 上古", "pages": [10, 11], "dir": "002-阴阳"}]}, ensure_ascii=False), encoding="utf-8")
            g = HERE.parent / "assets/examples/xiangsheng-graph.json"; c = HERE.parent / "assets/examples/xiangsheng-claims.json"
            r = subprocess.run([sys.executable, str(HERE / "story.py"), str(g), str(c), "-o", str(tmp / "ep/story.json"), "--episode", "1", "--series", "../series.json", "--no-lint"], stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(r.returncode, 0, r.stderr)
            st = J.loads((tmp / "ep/story.json").read_text(encoding="utf-8"))
            self.assertEqual(st["scenes"][0]["kicker"], "《测试书》第1节 · 第一篇 上古")   # the hook names the section
            self.assertTrue(st["scenes"][-1]["panel"][-1]["text"].endswith("下一节：第二节 阴阳"))   # the close says what is next
            self.assertEqual(st["cast"], "../cast.json"); self.assertEqual(st["episode"], 1)

    def test_say_flags_ai_tells_and_rhythm(self):
        import subprocess, sys, tempfile, os
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "s.json")
            open(p, "w", encoding="utf-8").write(json.dumps({"title": "t", "scenes": [{"title": "甲", "say": ["值得注意的是，AI 不仅改变了开发，而且改变了测试", "然而真正的变革不仅仅是工具", "此外，它至关重要——深刻影响着团队"]}]}, ensure_ascii=False))
            r = subprocess.run([sys.executable, str(HERE / "say.py"), p], stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(r.returncode, 1)                                                     # something to look at
            for tell in ("值得注意的是", "然而", "不仅仅是", "此外", "至关重要", "——", "真正的"):
                self.assertIn(tell, r.stdout)
            # rhythm is a separate case: three sentences of near-equal length
            rp = os.path.join(tmp, "r.json")
            open(rp, "w", encoding="utf-8").write(json.dumps({"title": "t", "scenes": [{"title": "丙", "say": ["这是一句十个字啊", "这也是十个字的了", "那还是十个字的呢"]}]}, ensure_ascii=False))
            r3 = subprocess.run([sys.executable, str(HERE / "say.py"), rp], stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8")
            self.assertIn("数拍子", r3.stdout)
            clean = os.path.join(tmp, "c.json")
            open(clean, "w", encoding="utf-8").write(json.dumps({"title": "t", "scenes": [{"title": "乙", "say": ["怒伤肝", "悲能克制它，这是《素问》的原话", "所以生气的时候想一件难过的事"]}]}, ensure_ascii=False))
            r2 = subprocess.run([sys.executable, str(HERE / "say.py"), clean], stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(r2.returncode, 0, r2.stdout)                                         # a clean script stays quiet

    def test_manifest_records_decisions_and_story_hash(self):
        import subprocess, sys, tempfile, os
        with tempfile.TemporaryDirectory() as tmp:
            sp = os.path.join(tmp, "s.json"); open(sp, "w", encoding="utf-8").write(json.dumps({"title": "甲", "scenes": []}))
            mp = os.path.join(tmp, "film.manifest.json")
            subprocess.run([sys.executable, str(HERE / "manifest.py"), sp, mp, "--voice", "zh-CN-XiaoxiaoNeural", "--douyin=--douyin", "--vertical", "1"], stdin=subprocess.DEVNULL, capture_output=True)
            m = json.load(open(mp, encoding="utf-8"))
            self.assertEqual(m["decisions"]["voice"], "zh-CN-XiaoxiaoNeural"); self.assertEqual(m["decisions"]["douyin"], "--douyin")
            self.assertEqual(m["decisions"]["bgm"], "")                                               # an empty option is recorded as empty, not dropped
            self.assertEqual(m["story"]["title"], "甲"); self.assertEqual(len(m["story"]["sha256_12"]), 12)


if __name__ == "__main__":
    unittest.main()
