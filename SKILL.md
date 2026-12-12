---
name: explainer-video
description: 把一份分镜 JSON（或一段解说词）做成配音、带字幕、有动画的讲解视频 MP4（16:9 和 9:16）：浏览器按虚拟时钟确定性渲染，edge-tts 免费配音，背景音乐在人声下自动压低，自动出封面，三道用脚本量数字的质量闸门（分镜 lint、死帧检查、配音与原稿逐音节比对、版式重叠检查），可选导出可编辑的剪映草稿。用于"做讲解视频 / 知识点短视频 / 动画图解视频"、从一本书的一节或讲义出片、做抖音 / 视频号 / Reels 竖版讲解。不用于剪辑实拍素材。Make a short narrated, captioned, animated explainer MP4 from a storyboard JSON or plain narration, with deterministic browser rendering, free edge-tts voice, and automatic quality gates.
license: MIT
---

# explainer-video

一条 60 秒的讲解片，从一份 JSON 来：一张固定的图，一句一句点亮，机器配音，字幕烧录，背景音乐。一次运行出两条片（1920×1080 和 1080×1920）、两张封面，外加三道用脚本而不是形容词来检查结果的闸门。

```
storyboard.json ─build─▶ HTML deck ─render（虚拟时钟）─▶ 帧 ─ffmpeg─▶ MP4 ──▶ 剪映草稿（可选）
narration.txt  ─narrate─┘                 ▲                                  │
                                   edge-tts 配音 ◀── verify.py ◀── look.py ◀─┘
reference.py：读一条对标片的节奏，和自己的比
```

本技能取了各个开源视频技能的长处合成：visual-explainer 的虚拟时钟 deck，motionmaxxing 量出来的动效时序和垃圾片特征，video-shotcraft 的镜头配方和剪映导出，rea-video 的节奏拆解，Remotion 的字幕规范——跑在 lecture-anim 的引擎上。

## 入口

```bash
# 1. 分镜 → 两条片、封面、三道闸门
bash scripts/make.sh story.json out --name film [--douyin] [--jianying] [--carousel] [--mood calm|warm|bright|tense] [--voice zh-CN-XiaoxiaoNeural] [--bgm track.mp3]

# 2. 纯解说词（段落 = 场景，句子 = 字幕），走同一条管线；标题取第一句
bash scripts/make.sh narration.txt out --name film --douyin

# 3. 一个文件夹当一个系列：共用音色、布局、配乐；可续跑；末尾出报告
python3 scripts/batch.py stories/ out --douyin --mood calm --carousel

# 3b. 一本书拆成连续剧集：排计划 → 逐集写图 → 整季出片（references/book.md）
python3 scripts/book.py plan 上册.pdf 下册.pdf 输出目录/ --title "书名"   # 解析目录，按节切原文，排成一季
python3 scripts/book.py next 输出目录/                                # 下一集的原文；按 extract.md 写 graph + claims
python3 scripts/story.py graph.json claims.json -o story.json --episode N --series ../series.json
python3 scripts/batch.py 输出目录/ --douyin --carousel                 # 只渲有分镜的集，可续跑

# 4. 读一条对标片的节奏，和自己的并排比
python3 scripts/reference.py theirs.mp4 out/film.mp4

# 5. 从一次成品出可编辑的剪映草稿（make.sh --jianying 会内联做）
python3 scripts/jianying.py out/film.raw.mp4 out/film.cues.json out/film.lines.tsv out/film.clips --name film
```

`--carousel` 另出每幕一张干净的竖版图（无字幕），公众号 / 小红书图文直接用。`--mood` 按情绪合成配乐替代随包的古琴曲，一季 365 条不会重复同一首。

首次运行：`bash scripts/doctor.sh --fix`（需要 Python 3.10+、Node 18+、带 libass 的 ffmpeg、一个 Chromium；会装 edge-tts 和 playwright-core）。`pip install pyJianYingDraft` 解锁剪映导出。找不到 Chrome 时设 `VE_CHROME`。

## 怎么写

- **先从原文到图**：`references/extract.md`——读一节书或一份稿，写 `graph.json`（3–7 个节点，带**别名**，有类型的边，顺序）和 `claims.json`（每个特写说什么），然后 `scripts/story.py graph.json claims.json -o story.json` 生成骨架：钩子 → 认位置 → 逐条推近 → 出处收尾，自带 lint。**去重**：怒 / 愤怒 / 生气 是一个节点带别名；lint 和 `@` 都认别名。
- **一本书 → 一季**：`references/book.md`。`book.py plan` 从目录页排出一集一节的原文件夹；`book.py next` 给 agent 读下一集；`story.py --episode N` 把钩子标上"第 N 节"、结尾写"下一节"、角色表指向共用的 `cast.json`；`batch.py` 整季出片。**一集讲一节里的一个道理**，不是把一节念一遍。注解本里原文可引（公有领域），讲者的解释只能学不能抄。
- **镜头库** `references/shots.md`：十二个命名配方（钩子卡、经文卡、认位置、推近一对、链式、表格逐行、数字滚动、时间线、对照、循环、因果链、出处收尾），每条有可复制的片段。走法：钩子 → 认位置 → 两三个推近 → 出处。
- **格式** `references/storyboard.md`；**规则** `references/checklist.md`；**为什么这样设计** `references/design.md`。
- **`@名` 点亮节点**。写 `@生气 的时候，想一件 @难过 的事`——`@` 去掉，这个词成为字幕关键词，对应的节点（怒、悲）在这一拍亮起。任何别名都行。`@` 到不存在的名字会提示。
- **一季共用 `cast.json`**：一份 `{"节点id": {"aliases": [...], "sub": "…"}}`，每条分镜写 `"cast": "cast.json"` 就合并进来。第 3 集和第 47 集的"怒"长得一样。
- 一句解说一个节拍。**每句话至少一个画面事件**。每句 20 字以内。数字写成汉字。第一幕的标题就是钩子：短视频平台只给三秒。
- `d.focus: [ids]` 把镜头推近到两个节点、其余出画——凡是"A 作用于 B"的句子都该用它。
- 结尾留一句要记住的话和出处。医疗内容加"不构成医疗建议"。
- 不要：每幕都顶角标、五幕以上连续全景、一幕一个底色、淡入淡出、一句话里什么都没发生。`lint` 每条都会点名。

## 渲染前先检查

- `render.mjs deck.src.html --stills` → 每幕一张 PNG，完全播放后的状态。每一张都看；挤了、压了先改再渲。
- `shots.py film.mp4 sheet.jpg --n 9` → 联系表：字幕、高亮、箭头落在同一句上；最后一句字幕是完整一句。
- `look.py film.mp4` → 在动的帧的比例、最长静止段。超过 2 秒不过；给持镜的那句话找点事做。
- `verify.py lines.tsv film.mp4` → 列出音节和原稿不一致的句子；有疑问的音频会抄到 `check/`，只听那些。

## 写完先念一遍，渲完先看一眼

- `python3 scripts/say.py story.json`——把解说词按顺序打成一篇口播稿，**大声念一遍再配音**。它会标出 AI 味的固定痕迹（"不仅…而且""值得注意的是""此外"、破折号、首先其次最后）、连续三句一个长度、相邻两句同一个开头。只标固定短语，不打分；改法由你定。
- 渲完看静帧：设了 `EV_VLM_BASE_URL / EV_VLM_API_KEY / EV_VLM_MODEL`（OpenAI 兼容的看图接口，z.ai 的 glm-5.3-flash 可用）时 `review.py` 让模型逐帧审——**字幕盖住文字、文字压图、右栏挤成孤字、字幕折行剩一个字**，这些脚本闸门看不见的它看得见。make.sh 自动跑，只报告不拦。没设就自己看 `*.src.stills/`。
- 每条片带一份 `film.manifest.json`：用的哪份分镜（哈希）、什么参数、什么时候做的、有哪些产物——重跑可复现，出问题能追溯。

## 改了引擎之后

`node scripts/test-deck.mjs`（13 条：推近、别名点亮、五色、描入、落定、退场、字幕、抖音区、背景光、图标、主题）、`bash scripts/test-layout.sh`（版式闸门的坏夹具）、`python3 scripts/selftest.py`（lint、`@`、story、narrate、say、manifest）。三个都过再提交。前两个要 Chrome，CI 只跑第三个。

## 闸门（make.sh 自动跑）

| 闸门 | 抓什么 |
|---|---|
| `build.py` lint | 结构错误直接停：指向不存在节点的边、没有表的表格场景、`em.cell` 形状不对。警告：句子过长、竖屏标题过长、末句折行、没有事件的句子、持镜过长、数字没写汉字、上面的垃圾片特征、点亮了却没说出口的节点（一致性） |
| 版式检查（`render.mjs --stills`，make.sh 跑） | 不透明元素的重叠——标题压节点、右栏压字幕；看静帧 |
| `look.py` | 在动的帧比例、最长静止（超过 2 秒不过）、切点数 |
| `verify.py` | 把成品转写回来，**按音节**和原稿比；有问题的句子把自己的音频抄到 `check/` |
| `review.py`（设了看图接口才有） | 看图模型审每帧静帧：遮挡、压图、拥挤、字幕折行孤字。只报告 |

## 剪映导出

`--jianying` 保留无声渲染，往草稿夹（`JIANYING_DRAFTS`，或 Windows 默认位置）写一个草稿：画面按场景切段，每句配音一段、每句字幕一段，音乐单独一轨带淡出。打开剪映，草稿在列表里——拖场景、调句子、改字幕、加特效，从那里导出。用 pyJianYingDraft 写，剪映 5.9–10.x 可读。

## 选项

| | |
|---|---|
| `--douyin` | 竖版布局，避开顶栏、按钮列和字幕区 |
| `--big-captions` | 抖音式 50px 大字幕，无黑条，纸色光晕，关键词朱砂——静音也看得清 |
| `--theme night` | 墨夜配色：深纸、米字、朱砂 |
| `--carousel` | 每幕一张干净的竖版图，图文用 |
| `--mood calm\|warm\|bright\|tense` | 按情绪合成配乐，替代随包古琴 |
| `--voice` | edge-tts 音色；默认 `zh-CN-YunyangNeural`，暖女声 `zh-CN-XiaoxiaoNeural` |
| `--bgm file` `--no-music` `--no-sfx` `--music-db -20` | 配乐；默认随包的公有领域古琴曲《秋风词》 |
| `--no-vertical` | 只出横版 |
| `--title` | 输入是解说词 .txt 时的钩子标题；不填取第一句 |

## 风格

纸、墨、朱砂，标题用衬线；分镜里 `bg` / `ink` / `accent` 可改。动效是量出来的不是猜的：边 0.55 秒减速画入，节点从 1.08 倍落定，场景切在动上，一暖一冷两团光在背景上走，没有一帧是静的。别加淡入淡出。

## 配音

- 默认 `zh-CN-YunyangNeural`（新闻播音腔）。`python3 scripts/tts.py --audition "一句话" --out 试听/` 让六个标准音色各念一遍，挑账号音色一次定。
- **第二声部**：分镜顶层 `"voices": {"quote": {"voice": "zh-CN-YunjianNeural", "rate": "-8%"}}`，句子里写 `{"text": "《素问》说：怒伤肝，悲胜怒", "voice": "quote"}`——经文用沉稳的男声慢读，解说还是原来的声音，引用立刻有了"引"的感觉。档案自带的语速压过场景默认。
- **场景语速**：场景上 `"rate": "+6%"`（钩子读快一点）、收尾 `"-6%"`。句子自己写的 `rate` / `pitch` 压过一切。
- **多音字**：`verify.py` 报 CHECK 的句子，就是有字读错了。往分镜顶层 `"pronounce": {"重阳": "虫阳"}` 加一条同音替身——只给引擎看，字幕还是原字——重跑只重配那一句。`assets/pronounce.json` 带了几个中医常见的。
- **响度**：每个片段归一到 −20 LUFS（实测各句差到 6 LU，不归一成品里一句大一句小）。

## 配乐

- 默认随包的公有领域古琴曲《秋风词》——真乐器。**成片响度 −16.3 LUFS 是诚实的数字**：linear 模式被真峰顶住，到 −14 只能压人声，抖音上传时自己归一，不硬拉。
- 换曲：`--bgm 曲子`。候选多的时候先 `python3 scripts/bgm_pick.py 候选目录/`——按频谱重心、低频占比、声音密度排一张表，把十首缩到三首再听；哪首"浑厚"由耳朵定。
- `--mood calm|warm|bright|tense` 合成配乐是**无网无曲时的兜底**，不是首选——程序合成的伴奏没有真乐器的质感。
- 音效：每幕开始一声轻响、片尾一声钟、镜头推近一声 whoosh，都跟着 `cues.json` 里的时间点走。

## 图

- 节点可以带自己的颜色：`{"id": "mu", "label": "怒", "color": "#3B6E4F"}`——高亮和填充跟着这个色走。五行五色（木青、火赤、土黄、金白、水黑）就是这么做的。
- 节点可以带图标：`"icon": "flame"`，画在圆的上半、字往下挪。随包 67 个 Lucide 图标（ISC 许可）：五行（leaf flame mountain gem droplet）、五脏（heart wind brain …）、情绪（smile frown angry sun moon）、身体、科技（cpu database server globe lock …）、抽象（shield sparkles lightbulb clock …）。列表见 `assets/vendor/icons.js`。
- 第二套配色：`--theme night`——墨夜，深纸米字朱砂，同一张图换个气氛。科技类话题用它，中医类用默认的宣纸。
- 边可以带标签：`{"id": "k_jin_mu", …, "label": "克"}`，画在边的中点，边亮起来时显示。
- 外部生成的插画（水墨五脏、示意图）用 `kind: custom` 放进来：`"html": "<img src='wu.png' …>"`，图片放在分镜同目录。技能自己不生成图——要免费的话，在别处生成一张放进来就行。
- 自定义配色（`bg` / `ink` / `accent`）会被 lint 按 WCAG 对比度检查：字色对底色不到 4.5:1、强调色不到 3:1 就报。
- `--watermark "@账号名"`：图文卡右下角带账号，小红书 / 公众号用。

## 不适用

实拍、口播剪辑、AI 生成画面。它画的是能用图、表、HTML 描述的东西。
