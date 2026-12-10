# Design notes

Why the skill is built the way it is. Each entry is a decision that was measured or paid for, not a preference.

## Virtual clock

The renderer does not record in real time. `driver.js` replaces `requestAnimationFrame`, `setTimeout`, `performance.now`, `Date` and the Web Animations API with a clock that only moves when the renderer says `tick(ms)`. Every frame is a deterministic function of time: a slow machine renders the same film as a fast one, a seek never drifts, a still and the video agree. Cost: anything that reads real time (video elements, network) will not animate. GSAP runs on it; set `gsap.ticker.lagSmoothing(0)` so GSAP never second-guesses the clock.

## Script first, then everything else follows

- One sentence = one beat. Every sentence needs a visual event (a block sliding in, a node lighting, the camera moving); a sentence without one is a still run in the film, and `look.py` reports it.
- Sentences under 20 characters (18 for the last caption in vertical). Hook in the first 3 seconds on short-video platforms: the title is the hook. Close on one line to remember plus the source.
- Attribute: a speaker's claim goes under the speaker's name; a quotation carries its chapter. `lint` flags a sentence with no event and a hold over 1.5 s.

## Measured motion, not opinions

The default timings come from motionmaxxing's frame-accurate decode of 53 professional motion moments (4,288 moves), which matched what this skill's own `look.py` showed:

| Finding | In this skill |
|---|---|
| Median move 10 frames; entries land decelerating (58% ease-out) | edge draw 0.55 s `power2.out`; node lands from 1.08× in 0.45 s |
| Overshoot is a slow lean, not a spring (under 9% of moves) | no yoyo, no bounce |
| Nothing grows from zero; arrive by decelerating from oversize | title rises from opacity .4 and +18 px; panels slide from .2 |
| Transform entries outnumber opacity fades 6:1 — cut on motion | scene change: old scene moves out in .2 s, new one lands in .45 s, no dissolve |
| End hold 0.6–1.4 s | `hold` defaults warn above 1.5 s |
| Motion on ~99% of frames in 3–7 s promos | `look.py` reports the share of moving frames and the longest still run; explainers breathe, so the gate is 2 s, the `--max-run 3` flag is the pro-film ruler |

Ambient background (a warm and a cool light drifting, a ghost diagram breathing) is for held scenes. It moves too slowly to count as per-frame motion; do not rely on it to pass `look.py`.

## Three gates, all automatic in `make.sh`

1. **lint** (`build.py`): structural errors stop the build (an edge to a missing node, a `table` scene with no table, `em.cell` in the wrong shape). Rules warn: long sentences, vertical title over 16 characters, the last caption over 18 in vertical, a `quote` block in vertical, a scene under 5 s, a sentence with no event, a hold over 1.5 s, `kw` not in its sentence.
2. **look** (`look.py`): decodes the film small and grey, frame-to-frame difference, reports moving-frame share, longest still run, cut count.
3. **verify** (`verify.py`): transcribes the finished mix with faster-whisper, compares to the script **by pinyin**, not characters — the transcriber's homophone slips (她/他, 甘/肝) are noise, a different syllable is the voice reading something else. Names the lines to listen to.

Stills and a contact sheet come before the video: `render.mjs --stills` writes every scene fully played; `shots.py` makes the sheet.

## Platform layout

`build.py --douyin` (vertical only) adds `data-platform="douyin"` and a scoped CSS block: the caption sits at 77% height, the text column stays out of the right-hand button rail, the title drops below the top bar. Default vertical is left alone for other apps.

## Things that bit, in order of cost

- **CSS colour alpha needs a slash.** `rgb(120 90 40 .07)` is invalid and the whole declaration is dropped silently; `rgb(120 90 40 / .07)` is right. The background wash in this skill's ancestor never rendered for this reason, and the caption bar used a fallback colour for months. Check `getComputedStyle(el).backgroundImage` before believing a gradient exists.
- **Pseudo-element CSS animations do not repaint under the virtual clock.** `getComputedStyle` shows the transform moving; the screenshot does not. Move real elements with GSAP instead.
- **CSSPlugin rounds `stroke-dashoffset` to whole pixels**; the draw collapses to a jump. Animate the SVG attribute through the `attr` plugin.
- **GSAP's lazy render** writes the "from" state one tick late, so an element flashes fully drawn for one frame. `lazy: false`.
- **SVG markers ignore `stroke-dashoffset`** — the arrowhead sits at the end while the line draws toward it. Turn `marker-end` off during the draw, restore on complete.
- **ffmpeg 6 reads commands from an inherited stdin** after encoding and hangs. Every `subprocess.run` passes `stdin=DEVNULL`.
- **One-pass `loudnorm` undershoots** (−17.6 LUFS) and cannot be combined with `-filter_complex` as `-af`. Measure, then apply with the measured values, inside the chain.
- **Measuring motion on a 9:16 film by squashing it to 160×90 hides the motion.** Keep the aspect ratio.

## Deliberately not included

Transcription of source videos, book indexing, synthesized music, a graph-to-storyboard scaffolder. They live in the ancestor skill this was distilled from; they are input-side conveniences, not the pipeline.
