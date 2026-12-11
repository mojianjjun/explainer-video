# explainer-video

[![test](https://github.com/mojianjjun/explainer-video/actions/workflows/test.yml/badge.svg)](https://github.com/mojianjjun/explainer-video/actions/workflows/test.yml)

**把一个知识点做成一条 60 秒的讲解视频：写好分镜（或一段解说词），一条命令出片。** 画面是程序画的（关系图、表格、文字卡），配音是免费的 edge-tts，字幕烧进去，背景音乐在人声下自动压低；横版、竖版、封面、图文卡一次出齐，还有三道用数字说话的质量检查。20 个脚本，约 2,500 行，MIT。不用服务器、不用 API key、不用摄像头。

**Turn one idea into a 60-second animated explainer: write a storyboard (or just the narration), run one command.** Diagrams, tables and text cards drawn by code; free edge-tts voice; burned-in captions; music that ducks under speech; landscape, vertical, a cover and a picture post in one run — and three gates that check the film with numbers.

## 它是什么 / What it is

一个给 AI 编程助手用的**技能**（`SKILL.md`），也是一套可以单独运行的**脚本**。

- **输入**：一份分镜 JSON——几句解说、一张图（节点和箭头）、每句话时画面怎么变；或者只是一段解说词。
- **输出**：1920×1080 横版、1080×1920 竖版（抖音安全区）、两张封面、一组去字幕的图文卡、`.srt` 字幕、可选的剪映草稿。
- **画面是画出来的**，不是拍的，也不是 AI 生成的视频：一张关系图全片不变，讲哪一句就推近哪两个节点、画哪条箭头；需要的时候是表格、竖排书法卡、时间线。慢机器和快机器出一样的片——渲染器自己掌握时钟。
- **检查是量出来的**：分镜结构有没有错、片子里最长静止几秒、配音和原稿逐字对不对得上，三个脚本跑完给数字。

It is a skill file for coding agents (Claude Code, Codex, Cursor…) and a standalone set of scripts. Input: a storyboard JSON or a narration text. Output: landscape and vertical films, covers, a picture post, SRT, optionally an editable 剪映 draft. The picture is drawn by code, not filmed or generated.

一条片长什么样——《一物降一物》的九帧：钩子卡 → 竖排经文卡 → 全景 → 三个推近的特写 → 出处收尾。

![《一物降一物》联系表：钩子、经文卡、全景、三个特写、收尾](docs/example-sheet.jpg)

<img src="docs/example-cover.png" alt="竖版封面：钩子标题 + 淡色底图" width="270">

## 什么场景 / When to use it

- **知识讲解短视频**：一个概念、一个原理、一组关系——"五种情绪怎么互相制约"、"为什么久坐伤脾"、"MCP 是什么"。一条片讲一件事，60 秒，前三秒给钩子。
- **一本书 / 一门课 → 一个系列**：一节书、一个知识点一条片。`extract.md` 教 agent 从原文提取节点和关系（去重、别名），`story.py` 生成分镜骨架，`batch.py` 把一季批量出完，`cast.json` 让第 3 集和第 47 集的同一个角色长得一样。
- **一条片多种形态**：抖音竖版、视频号横版、公众号 / 小红书图文（每幕一张干净图）、字幕文件、进剪映精修——同一份分镜。
- **只有一段解说词**：`make.sh 解说词.txt`，段落变场景、句子变字幕，标题从第一句推。
- **对标**：拿一条竞品片和自己的比节奏——切点、镜头长度、每 10 秒变化几次。
- **不适用**：真人短剧、口播剪辑、AI 生成画面的视频。那些要拍、要剪、要调视频大模型，用 huobao-drama、video-use 那类工具。

Use it for explainers: one concept, one mechanism, one set of relationships, 60 seconds, a hook in the first three. A book or a course as a series. One storyboard, several forms (Douyin, 视频号, a picture post, SRT, a 剪映 draft). Not for live-action drama, talking-head cuts or generative footage.

## 谁需要 / Who it is for

- **知识博主、内容创作者**：要做讲解类短视频，但不会剪辑、不出镜、没有设备。中医养生、科技科普、历史、财经、职场——凡是"能画成一张图"的知识。
- **公众号 / 视频号运营**：文章的核心论点 → 一条视频 + 一组图文卡，一次出齐。
- **老师和培训**：一个知识点 60 秒动画，比 slides 好，比录课快。
- **产品 / 内部说明**：流程、架构、原理，发给客户或新人。
- **用 AI 编程助手的人**：`npx skills add mojianjjun/explainer-video`，然后说"把这个知识点做成视频"——agent 按 `SKILL.md` 写分镜、跑命令、看静帧、改到闸门全过。想改管线也行，MIT，20 个脚本每个都能单读。

For creators who explain things but cannot film or edit; for 公众号 and 视频号 operators who want a video and a picture post from one source; for teachers and trainers; for teams explaining a product or a process; and for anyone using a coding agent who wants to say "make this a video" and get one that has been checked.

## 一次出什么 / What one run gives

```bash
bash scripts/make.sh story.json out --name film --douyin --carousel --jianying
```

```
out/film.mp4                 1920×1080 横版
out/film-vertical.mp4        1080×1920 竖版（抖音安全区）
out/film-cover.png           横版封面：第一幕、大标题、无字幕
out/film-vertical-cover.png  竖版封面
out/film-carousel/           每幕一张去字幕的图，公众号 / 小红书用
out/film.srt                 字幕
out/film.publish.txt         标题、话题、"发布时勾选 AI 生成"的提醒
out/drafts/film/             剪映草稿：画面按场切段，配音字幕逐句成段
out/film.sheet.jpg           联系表：9 帧一眼看全片
```

四道检查随之打印（横竖两条并行渲染，一条 60 秒的片约 4 分半）：

```
lint: 0 errors, 1 warnings              分镜结构、规则、垃圾片特征
layout: 0 overlaps                      文字压图、面板压字幕——每幕静帧前查墨迹
look.py: frames that move 26.9%         死帧：最长静止不超过 2 秒
verify.py: 0 of 7 lines below 75%       配音和原稿逐音节对上；有疑问的句子音频在 check/
```

## 它取了哪些项目的长处 / Where the ideas come from

| from | taken | where |
|---|---|---|
| visual-explainer | the HTML deck under a **virtual clock** — every frame a deterministic function of time | `scripts/vendor/driver.js` |
| motionmaxxing | **measured motion** (53 pro moments, 4,288 moves) and its **slop autopsy** | timings in `deck.js`; tells in `lint`; `look.py` is its G2 |
| video-shotcraft | **shot recipe cards**, and the **剪映 draft export** so a human can fine-edit | `references/shots.md`; `scripts/jianying.py` |
| rea-video | **reading a reference film's rhythm** — cuts, shot lengths, change cadence | `scripts/reference.py` |
| remotion-captions | caption rules: size, line length, contrast | `deck.css`, `lint` |
| ViMax · moyin-creator | a long source split into many episodes, produced as a batch that resumes | `scripts/batch.py` |
| waoowaoo | one source, two forms — the film and the picture post | `--carousel` |
| Pixelle-Video | music chosen by mood, not by file | `scripts/music.py --mood`, `make.sh --mood` |
| jellyfish | consistency management — nothing lit that the voice does not name | `lint` |
| huobao-drama | **`@角色` references** (mention = light up), an **extractor that de-duplicates** entities into aliases, a shared **cast** across episodes, **history snapshots**, SRT export | `@name` in `build.py`; `aliases`; `cast.json`; `story.py` + `references/extract.md`; `out/<name>.history/`; `srt.py` |
| Toonflow | zero decisions: a narration with no title still gets one | `scripts/narrate.py` |
| lecture-anim | the engine and the gates: lint, pinyin-level **verify**, camera push-in, Douyin safe area, two-pass loudnorm | throughout |

How these were found and measured: `references/design.md`.

## Quick start

```bash
git clone https://github.com/mojianjjun/explainer-video.git && cd explainer-video
bash scripts/doctor.sh --fix                 # Python 3.10+, Node 18+, ffmpeg (libass), Chromium
bash scripts/make.sh assets/examples/hello.json out --name hello --douyin
# plain narration instead of a storyboard:
bash scripts/make.sh script.txt out --name film --title "钩子标题" --douyin
```

Output in `out/`: `film.mp4` (1920×1080), `film-vertical.mp4` (1080×1920), two covers, two contact sheets, the voice clips (reused next run; only changed sentences are re-read).

As an agent skill: `npx skills add mojianjjun/explainer-video`, or drop the folder where your agent reads `SKILL.md`.

## 对标 / Compare with a reference

```
$ python3 scripts/reference.py competitor.mp4 out/film.mp4
                          competitor.mp4            film.mp4
cuts                                   14                      0
shot length s median                  2.1                    4.2
events per 10 s                       6.0                    4.0
frames that move %                    71                     31
```

每 10 秒的变化次数不到对方的七成，就再加画面事件，或者把切点落在动的地方。

## Measured on the example film

| | first cut | with the gates |
|---|---|---|
| frames in motion (16:9) | 7.7% | 31.4% |
| longest still run | 5.9 s | 2.9 s |
| voice lines matching the script | unchecked | 15/15 |

## 剪映 / JianYing export

`make.sh … --jianying` keeps the silent render and writes a draft (via [pyJianYingDraft](https://github.com/GuanYixuan/pyJianYingDraft), `pip install pyJianYingDraft`): picture cut at every scene, one voice clip and one caption per sentence, music on its own track. Open 剪映 and the draft is in the list. `JIANYING_DRAFTS=/path/to/JianyingPro\ Drafts` if the default is not found. 剪映 5.9–10.x.

## Layout

```
SKILL.md                  what an agent reads
scripts/build.py          storyboard → HTML; lint (19 rules + slop tells)
scripts/render.mjs        HTML → MP4 / stills / cover / lines   (vendor/driver.js = virtual clock)
scripts/tts.py mix.py     edge-tts; music duck, two-pass loudnorm
scripts/look.py verify.py shots.py    dead frames; voice vs script; contact sheet
scripts/narrate.py        plain narration → storyboard (title from the first line)
scripts/story.py          graph.json + claims.json → storyboard skeleton (lints itself)
scripts/jianying.py       finished run → editable 剪映 draft
scripts/srt.py            cues → .srt
scripts/publish.py        title, topics, the AI-content declaration reminder → .publish.txt
scripts/snapshot.py       storyboard history: a copy whenever its content changes
scripts/reference.py      read any film's rhythm; compare two
scripts/music.py          synthesize a backing track in a mood (calm / warm / bright / tense)
scripts/batch.py          a folder of storyboards as one series; resumable; report
scripts/make.sh doctor.sh selftest.py test-layout.sh
assets/deck.css deck.js   the look and the motion (GSAP, vendored)
assets/examples/          hello.json (minimal), yiwu-jiang-yiwu.json (full)
references/               shots.md (12 recipes), storyboard.md, checklist.md, design.md
```

## 不适用 / Not for

真人短剧、口播剪辑、AI 生成画面的视频——要拍、要剪、要调视频大模型。它画的是能用图、表、HTML 描述的东西。

Live-action drama, talking-head cuts, generative footage. It renders what you can describe as a diagram, a table or HTML.

## Licence

MIT. Third-party components and licences: `THIRD-PARTY-NOTICES.md`.
