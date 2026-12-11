---
name: explainer-video
description: Make a short narrated, captioned, animated explainer video (MP4, 16:9 and 9:16) from a storyboard JSON or plain narration, with deterministic browser rendering, free edge-tts voice, music that ducks under speech, a cover frame, an optional editable 剪映 (JianYing) draft, and three automatic quality gates (storyboard lint incl. slop tells, dead-frame check, voice-to-script verification). Also reads the rhythm of a reference video to compare. Use for 讲解视频 / 知识点短视频 / animated diagram explainers / Douyin 抖音 视频号 Reels vertical explainers, or to "make a video from this script". Not for camera footage.
license: MIT
---

# explainer-video

One JSON file (or a narration text) in: a 60-second explainer out, narrated, captioned, animated, with a cover — and gates that check it with numbers. Synthesised from the best of the open-source video skills: the virtual-clock deck from visual-explainer, the measured motion and slop tells of motionmaxxing, the shot cards and the 剪映 export idea of video-shotcraft, the rhythm read of rea-video, caption rules from Remotion — on lecture-anim's engine.

```
storyboard.json ─build─▶ HTML deck ─render (virtual clock)─▶ frames ─ffmpeg─▶ MP4 ──▶ 剪映 draft (optional)
narration.txt  ─narrate─┘                 ▲                                  │
                                   edge-tts clips ◀── verify.py ◀── look.py ◀─┘
reference.py: read a competitor's rhythm, compare with yours
```

## Entry points

```bash
# 1. storyboard → two films, covers, three gates
bash scripts/make.sh story.json out --name film [--douyin] [--jianying] [--carousel] [--mood calm|warm|bright|tense] [--voice zh-CN-XiaoxiaoNeural] [--bgm track.mp3]

# 2. plain narration (paragraphs = scenes, sentences = captions) → the same; the title comes from the first line
bash scripts/make.sh narration.txt out --name film --douyin

# 3. a whole folder as one series: shared voice, layout and music; resumable; a report at the end
python3 scripts/batch.py stories/ out --douyin --mood calm --carousel

# 4. read a reference film's rhythm next to yours
python3 scripts/reference.py theirs.mp4 out/film.mp4

# 5. an editable 剪映 draft from a finished run (make.sh --jianying does it inline)
python3 scripts/jianying.py out/film.raw.mp4 out/film.cues.json out/film.lines.tsv out/film.clips --name film
```

`--carousel` also writes one clean image per scene (vertical, no caption) for a 公众号 / 小红书 picture post. `--mood` synthesizes a backing track in that mood instead of the bundled guqin, so a series does not repeat one piece 365 times.

First run: `bash scripts/doctor.sh --fix` (Python 3.10+, Node 18+, ffmpeg with libass, a Chromium; installs edge-tts and playwright-core). `pip install pyJianYingDraft` unlocks the 剪映 export. Set `VE_CHROME` if no Chrome is found.

## Write it

- **Source → graph first**: `references/extract.md` — read a chapter or a script, write `graph.json` (3–7 nodes with **aliases**, typed edges, an order) and `claims.json` (what each close-up says), then `scripts/story.py graph.json claims.json -o story.json` scaffolds hook → map → close-ups → close and lints itself. **De-duplicate**: 怒 / 愤怒 / 生气 is one node with aliases; the lint and `@` accept any of them.
- **Shot library** `references/shots.md`: twelve named recipes (hook-card, quote-card, map-build, push-in-pair, chain, table-row-reveal, number-meter, timeline, compare-two, cycle, cause-chain, close-source) with copyable snippets. Walk hook → map → two or three close-ups → source.
- **Format** `references/storyboard.md`; **rules** `references/checklist.md`; **why** `references/design.md`.
- **`@name` lights the node.** Write `@生气 的时候，想一件 @难过 的事` — the `@` is stripped, the word becomes a keyword in the caption, and the node (怒, 悲) lights on that beat. Any alias works. A `@` that matches nothing is reported.
- **`cast.json` for a series**: one file of `{"node_id": {"aliases": [...], "sub": "…"}}` shared by every episode; `"cast": "cast.json"` in each storyboard merges it. Episode 3 and episode 47 show the same 怒.
- One sentence is one beat. **Every sentence needs a visual event.** Under 20 characters. Numbers written out. The first scene's title is the hook: three seconds on short-video platforms.
- `d.focus: [ids]` pushes the camera in on a pair and hides the rest — the default for any "A acts on B" sentence.
- Close on one line to remember and the source. Health content adds "不构成医疗建议".
- Don't: a kicker on every scene, five wide shots in a row, a flat colour per scene, dissolves, a sentence nothing happens in. `lint` names each.

## The gates (automatic in make.sh)

| gate | catches |
|---|---|
| `build.py` lint | structure errors stop the build; warns on long sentences, vertical titles and orphans, missing events, long holds, digits, the slop tells above, and a node lit without its name spoken (consistency) |
| `look.py` | share of frames in motion, longest still run (fails over 2 s), cut count |
| layout (in `render.mjs --stills`, run by make.sh) | opaque boxes that overlap — the title over a node, a panel over the figure; the stills show it |
| `verify.py` | transcribes the finished mix and compares to the script **by syllable**; flagged lines' own clips are copied to `check/` |

Before the video: the per-scene stills (`<name>.src.stills/`) and `shots.py film.mp4 sheet.jpg --n 9` — look at every frame.

`<name>.publish.txt` comes with every film: the title (capped for Douyin), the topics if the storyboard has `publish.tags`, and the reminder to tick "内容由 AI 生成" — the film has a synthetic voice and a drawn picture, and Chinese rules since 2025-09-01 require the label. A `"cta": "关注我，…"` line at the top of the storyboard shows under the last sentence.

## 剪映 export

`--jianying` keeps the silent render and writes a draft into your drafts folder (`JIANYING_DRAFTS`, or the Windows default): picture cut at every scene, one voice clip and one caption per sentence, music on its own track with a fade. Open 剪映 and the draft is in the list — trim scenes, retime lines, fix a caption, add effects, export from there. Written with pyJianYingDraft; 剪映 5.9–10.x read the format.

## Options

| | |
|---|---|
| `--douyin` | vertical layout clear of the app's top bar, button rail and caption zone |
| `--big-captions` | Douyin-style 50 px captions with no bar, a paper halo and the keyword in vermilion — readable with the sound off |
| `--carousel` | one clean image per scene (vertical, no caption) for a picture post |
| `--mood calm\|warm\|bright\|tense` | synthesize the backing track in this mood instead of the bundled guqin |
| `--voice` | edge-tts voice; `zh-CN-YunyangNeural` (default), `zh-CN-XiaoxiaoNeural` |
| `--bgm file` `--no-music` `--no-sfx` `--music-db -20` | the bed; default the bundled public-domain guqin piece 《秋风词》 |
| `--no-vertical` | landscape only |
| `--title` | hook title when the input is a narration .txt; defaults to its first line |

## Style

Paper, ink, vermilion, a serif for titles; override with `bg` / `ink` / `accent`. Motion is measured, not guessed: edges draw in 0.55 s decelerating, nodes land from 1.08×, scenes cut on motion, two lights cross the background so no frame is still. Don't add fades.
