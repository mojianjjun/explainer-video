---
name: explainer-video
description: Turn a storyboard JSON into a narrated, captioned, animated explainer MP4 (16:9 and 9:16) with deterministic browser rendering, edge-tts voice, music that ducks under speech, a cover frame, and three automatic quality gates (storyboard lint, dead-frame check, voice-to-script verification). Use when asked to make a short explainer / 讲解视频 / 知识点短视频 / animated diagram video from text, a book section, or lecture notes, or to produce Douyin / 抖音 / 视频号 / Reels vertical explainers. Not for editing camera footage.
license: MIT
---

# explainer-video

A 60-second explainer from a JSON file: one fixed diagram, lit sentence by sentence, machine-narrated, captioned, with music. Two films per run (1920×1080 and 1080×1920), a cover each, and three gates that check the result with scripts instead of adjectives.

```
storyboard.json ──build──▶ HTML deck ──render (virtual clock)──▶ frames ──ffmpeg──▶ MP4
                                 │                                        ▲
                                 └──edge-tts──▶ voice clips ──────────────┘   mix.py: music ducks, loudnorm
```

## One command

```bash
bash scripts/make.sh story.json outdir --name film [--douyin] [--voice zh-CN-XiaoxiaoNeural] [--bgm track.mp3]
```

Steps, in order: lint the storyboard (errors stop, warnings print) → build → cover → voice → render → mix → contact sheet → **look** (dead frames) → **verify** (voice vs script) → the same for vertical. Edits to anything but sentence text reuse the voice clips; only changed sentences are re-read.

First run: `bash scripts/doctor.sh` (needs Python 3.10+, Node 18+, ffmpeg with libass, a Chromium; `--fix` installs edge-tts and playwright-core). Set `VE_CHROME=/path/to/chrome` if none is found.

## Write the storyboard

Full format in `references/storyboard.md`; hard rules in `references/checklist.md`; the why in `references/design.md`. Start from `assets/examples/hello.json` (three scenes) or `yiwu-jiang-yiwu.json` (hook, calligraphy card, diagram, three close-ups, close).

- One sentence is one beat. **Every sentence needs a visual event** — a panel block sliding in, a node lighting, the camera moving. `lint` names a sentence without one.
- Under 20 characters a sentence (18 for the last caption in vertical). Numbers spelled out, no symbols.
- The title of the first scene is the hook; on short-video platforms it has three seconds.
- `kind: diagram` scenes share one `nodes`/`edges` figure across the film; only highlights move. `d.focus: [ids]` pushes the camera in on a pair and hides the rest — use it for every "A acts on B" sentence instead of holding the wide shot.
- `kind: custom` scenes carry their own HTML/SVG (a vertical calligraphy card, for instance); elements with `pb p1…p5` appear on that beat.
- `kind: table` for "items × attributes".
- Close on one line to remember and the source. Medical content adds "不构成医疗建议".

## Check before you trust it

- `render.mjs deck.src.html --stills` → one PNG per scene, fully played. Look at every one; fix crowding and overlap before rendering.
- `shots.py film.mp4 sheet.jpg --n 9` → the contact sheet: captions, highlights and arrows land on the same sentence; the last caption is a whole sentence.
- `look.py film.mp4` → share of moving frames, longest still run. Over 2 s fails; give the held sentence something to do.
- `verify.py lines.tsv film.mp4` → lists lines whose syllables differ from the script; listen to those.

## Options

| | |
|---|---|
| `--douyin` | vertical layout that keeps text out of the app's top bar, button rail and caption zone |
| `--voice` | edge-tts voice; `zh-CN-YunyangNeural` (news anchor, default), `zh-CN-XiaoxiaoNeural` (warm) |
| `--bgm file` | your track; default is the bundled public-domain guqin piece 《秋风词》 |
| `--no-music` `--no-sfx` `--music-db -20` | silence the bed or the scene ticks; set how far under speech the music sits |
| `--no-vertical` | landscape only |

## Style

The default look is paper (#F4EFE4), ink (#2B2622), vermilion (#B5382A), a serif for titles. Override with `bg` / `ink` / `accent` in the storyboard. Motion is measured: edges draw in 0.55 s decelerating, nodes land from 1.08×, scenes cut on motion, a warm and a cool light drift across the background. Don't add fades.

## Not for

Camera footage, talking-head cuts, generative video. This renders what you can describe as a diagram, a table or HTML.
