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


if __name__ == "__main__":
    unittest.main()
