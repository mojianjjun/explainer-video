# explainer-video

**A 60-second animated explainer from one JSON file.** Deterministic browser rendering, free edge-tts narration, music that ducks under speech, a cover frame, 16:9 and 9:16 from the same storyboard — and three gates that check the result with numbers instead of adjectives.

**一条 JSON 出一条 60 秒动画讲解片。** 浏览器按虚拟时钟逐帧渲染（慢机器不掉帧），edge-tts 免费配音，背景音乐在人声下自动压低，自动出封面，横竖两条片——外加三道用脚本量数字的质量闸门。

```
storyboard.json ──build──▶ HTML deck ──render (virtual clock)──▶ frames ──ffmpeg──▶ MP4
                                 │                                        ▲
                                 └──edge-tts──▶ voice clips ──────────────┘   mix.py: music ducks, loudnorm
```

## Why / 为什么这样做

- **Deterministic.** The renderer owns time: every animation advances only when the clock ticks, so a slow machine renders the same film as a fast one and a still matches the video frame for frame.
- **Checked, not hoped.** `lint` rejects broken storyboards, `look.py` measures dead frames, `verify.py` transcribes the finished voice back and compares it to the script by syllable. One command runs all three.
- **Measured motion.** Timings come from a frame-accurate decode of 53 professional motion moments — not taste. See `references/design.md`.
- **A diagram, not a slideshow.** One figure for the whole film; the camera pushes in on a pair when a sentence is about "A acts on B"; edges draw toward their target; a warm and a cool light cross the paper so no frame is still.
- **≈2,000 lines, 9 scripts, no server, no key.** Python, Node, ffmpeg, a Chromium.

- **确定性渲染**：渲染器掌握时间，慢机器和快机器出一样的片。
- **量化验收**：lint 拦坏分镜，`look.py` 量死帧，`verify.py` 把成片转写回来按拼音对原稿。
- **动效有依据**：时长和缓动来自对 53 个专业片的逐帧测量。
- **一张图，不是幻灯片**：镜头会推近到相关的两个节点，边会朝目标画过去，背景有光在走。
- **约 2,000 行、9 个脚本，不需要服务器和 API key。**

## Quick start

```bash
git clone https://github.com/mojianjjun/explainer-video.git && cd explainer-video
bash scripts/doctor.sh            # Python 3.10+, Node 18+, ffmpeg (libass), a Chromium; --fix installs what it can
bash scripts/make.sh assets/examples/hello.json out --name hello
```

Output in `out/`: `hello.mp4` (1920×1080), `hello-vertical.mp4` (1080×1920), `hello-cover.png`, `hello-vertical-cover.png`, two contact sheets, and the voice clips (reused on the next run).

Install as an agent skill: `npx skills add mojianjjun/explainer-video`, or drop the folder where your agent reads `SKILL.md`.

## The storyboard

```json
{
  "title": "三句话讲清一件事",
  "nodes": [ { "id": "a", "x": 320, "y": 131, "label": "写", "sub": "一句话一拍" } ],
  "edges": [ { "id": "ab", "from": "a", "to": "b", "kind": "solid", "flow": true } ],
  "scenes": [
    { "title": "三句话，讲清楚一件事", "ghost": true,
      "say": ["一条讲解视频，一个镜头都不用拍", "写好三句解说，剩下的交给脚本"],
      "panel": [ { "t": "term", "text": "讲解视频", "b": 1 } ] },
    { "kind": "diagram", "title": "写、渲、查，三步",
      "say": [ "先写分镜，一句话配一个画面变化", "浏览器按虚拟时钟逐帧截图", "三道闸门把住结构、死帧和读音" ],
      "d": { "base": "ink", "skeleton": true,
             "highlight": [ { "nodes": ["a"], "b": 1 }, { "nodes": ["b"], "edges": ["ab"], "b": 2 } ] } }
  ]
}
```

One sentence is one beat. **Every sentence needs a visual event** — a block sliding in, a node lighting, the camera moving; `lint` tells you which sentence has none. Full format: `references/storyboard.md`. Rules: `references/checklist.md`. A complete film: `assets/examples/yiwu-jiang-yiwu.json` (hook → vertical calligraphy card → diagram → three camera close-ups → close on the source).

一句解说一个节拍，**每句话至少一个画面事件**。完整格式见 `references/storyboard.md`（中文）。

## Options

| | |
|---|---|
| `--douyin` | vertical layout that keeps text clear of the app's top bar, button rail and caption zone · 抖音安全区 |
| `--voice` | edge-tts voice; default `zh-CN-YunyangNeural`, warm female `zh-CN-XiaoxiaoNeural` |
| `--bgm file` | your track; default the bundled public-domain guqin piece 《秋风词》 |
| `--no-music` `--no-sfx` `--music-db -20` | drop the bed or the scene ticks; set how far under speech the music sits |
| `--no-vertical` | landscape only |

## What a run checks

```
lint: 0 errors, 1 warnings          ← storyboard structure and rules
look.py: frames that move 31.4%    ← dead-frame gate; longest still run must stay under 2 s
verify.py: 0 of 15 lines below 75% ← voice matches the script syllable by syllable
```

## Measured on the example film

| | first cut | with the gates |
|---|---|---|
| frames in motion (16:9) | 7.7% | 31.4% |
| longest still run | 5.9 s | 2.9 s |
| voice lines matching the script | unchecked | 15/15 |

## Layout

```
SKILL.md                      what an agent reads
scripts/build.py              storyboard → HTML; lint
scripts/render.mjs            HTML → MP4 / stills / cover / lines  (vendor/driver.js = virtual clock)
scripts/tts.py  mix.py        edge-tts narration; music duck, loudnorm
scripts/look.py  verify.py  shots.py   the gates and the contact sheet
scripts/make.sh  doctor.sh  selftest.py
assets/deck.css  deck.js      the look and the motion (GSAP, vendored)
assets/examples/              hello.json (minimal), yiwu-jiang-yiwu.json (full)
references/                   storyboard.md, checklist.md, design.md
```

## Not for

Camera footage, talking-head cuts, generative video. It renders what you can describe as a diagram, a table or HTML.

## Licence

MIT. Third-party components and their licences: `THIRD-PARTY-NOTICES.md`.
