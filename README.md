# explainer-video

**A narrated, captioned, animated explainer from one JSON file — or a plain script — with gates that check the result with numbers, and an editable 剪映 draft on request.** 16:9 and 9:16 from one source, plus a picture post. 20 scripts, about 2,500 lines, MIT. No server, no API key, no camera footage.

**一条 JSON（或一段解说词）出一条 60 秒动画讲解片**：虚拟时钟确定性渲染，edge-tts 免费配音，音乐在人声下压低，自动封面，三道用脚本量数字的质量闸门，可选导出剪映草稿精修。

It takes the strongest idea from each open-source video skill it was built from:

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

## What one run checks

```
lint: 0 errors, 1 warnings              structure, rules, slop tells
look.py: frames that move 26.9%         dead-frame gate; longest still must stay under 2 s
verify.py: 0 of 7 lines below 75%       voice matches the script syllable by syllable
```

And a reference film next to yours:

```
$ python3 scripts/reference.py competitor.mp4 out/film.mp4
                          competitor.mp4            film.mp4
cuts                                   14                      0
shot length s median                  2.1                    4.2
events per 10 s                       6.0                    4.0
frames that move %                    71                     31
```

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
scripts/snapshot.py       storyboard history: a copy whenever its content changes
scripts/reference.py      read any film's rhythm; compare two
scripts/music.py          synthesize a backing track in a mood (calm / warm / bright / tense)
scripts/batch.py          a folder of storyboards as one series; resumable; report
scripts/make.sh doctor.sh selftest.py
assets/deck.css deck.js   the look and the motion (GSAP, vendored)
assets/examples/          hello.json (minimal), yiwu-jiang-yiwu.json (full)
references/               shots.md (12 recipes), storyboard.md, checklist.md, design.md
```

## Not for

Camera footage, talking-head cuts, generative video. It renders what you can describe as a diagram, a table or HTML.

## Licence

MIT. Third-party components and licences: `THIRD-PARTY-NOTICES.md`.
