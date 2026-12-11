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

## Slop tells, linted

motionmaxxing's autopsy of rejected AI films ranked 25 default patterns; its page-chrome lint (G5) catches them. Four apply to explainers and are warnings in `lint`: a kicker on every scene (a brand label in a corner), five or more wide shots in a row with no `focus`, `custom` or `table` scene (the same frame for a minute), a different flat colour per scene (a swatch deck), and a sentence with no visual event. The rest are prevented by construction: there is no letter-typed headline, no vibe-coded UI card, no dissolve.

## Shot recipes, not layouts

video-shotcraft's library is 124 named shot cards a director can call by name. `references/shots.md` is the explainer equivalent: twelve recipes the engine already renders, each with its "when" and a snippet. A film walks hook-card → map-build → two or three push-in-pairs → close-source; a quotation gets a quote-card; items × attributes get table-row-reveal.

## Read the reference, then measure yours

rea-video breaks a film into shots and a change timeline. `reference.py` does the narrow part that matters for pacing with ffmpeg and numpy alone: cuts (frame change above 8), shot lengths, change points inside shots (peaks above 1), share of moving frames at `look.py`'s threshold. Give it a competitor's film and yours and it prints the two side by side. The number to look at is events per 10 seconds; if yours is under 70% of theirs, more sentences need a visual event or the cut needs to land on motion.

## An editable draft, because the last 10% is human

video-shotcraft hands the film to 剪映 as a draft; the idea is right for anyone publishing on Douyin, where 剪映 is the standard editor. `jianying.py` (pyJianYingDraft, MIT) writes the silent render cut at every scene, each narration clip and caption as its own segment on its own track, the music with a fade. The gates have already passed; the draft is for taste.

## Mention is the link

huobao-drama lets a storyboard prompt name a character with `@林晚` and the system binds it to that character's asset. For a diagram the same move removes two whole classes of error: write `@生气 的时候，想一件 @难过 的事`, and `build.py` strips the `@`, makes 生气 and 难过 caption keywords, and lights the nodes they resolve to (怒, 悲 — through their aliases) on that beat. Nothing lit that the voice does not name; no keyword that is not in its sentence. An `@` that matches no node is reported, never shown. Explicit `d` blocks still own edges, fills and focus; `@` only adds highlights.

## De-duplicate into one node with aliases

huobao's extractor pulls characters out of a script and merges duplicates. A source text says 怒, 愤怒, 怒气 and 生气; the diagram shows one node labelled 怒 and carries the rest as `aliases`. The consistency lint accepts any alias, `@` accepts any alias, and `cast.json` keeps the same node (label, aliases, caption) identical across every episode of a series. `references/extract.md` is the stage that produces the graph; `story.py` turns it into the skeleton.

## Snapshots, because an agent iterates

huobao keeps a history of each script rewrite and lets you roll back. `make.sh` copies the storyboard into `out/<name>.history/` whenever its hash changes; a run on an unchanged file adds nothing. Twenty rounds of "make the hook sharper" leave twenty small JSON files, not one overwritten file.

## The gates see layout, not just motion

Two of the worst frames this skill produced were never a motion problem: a ghost node drawn over the title when the camera pushed in, a panel over the figure. `look.py` measures change; it cannot see a collision. So before every still, the renderer compares the **ink** of the scene — the text's own glyph box (a Range), each filled or bordered box, each drawn node — and reports any pair overlapping by 12 px or more on both axes. The ghost figure is exempt on purpose (it sits behind text by design); a bounding-box corner is not ink, so a 7 px sliver of a circle's square is not a hit.

The gate itself was wrong three times on its first day: it looked for `.panel` when the column is `.col`, so the most likely collider was never checked; the caption lives outside the section and was skipped; it compared containers, so a 600 px figure box "overlapped" the title by construction. Each was found by a still that showed a caption sitting on unreadable panel text while the gate said nothing. `scripts/test-layout.sh` now keeps two such failures as fixtures and fails if the gate goes quiet on them or loud on the good decks. A gate without a test that proves it catches something is a decoration.

## What was considered and not built

A brainstorm of twenty-eight ideas was grilled one by one; nine were built, nine deferred, ten rejected. The rejections are as much a part of the design as the features:

- **A hook heuristic in lint** (question mark, paradox word, number in the first title): it fires on good titles and trains users to ignore warnings. The lint's credibility is worth more than one more rule.
- **Incremental rendering of a changed scene**: the virtual clock makes seeking exact, but splicing audio and video around one scene costs more than the six minutes it saves.
- **A push transition**: motionmaxxing's measurement says professionals cut on motion; the cut is the decision, a push is decoration.
- **Letter-typed headlines**: on motionmaxxing's list of slop tells.
- **A recurring mascot**: needs illustrations or generative images; the skill draws what it can describe.
- **Readability scores and quote-completeness checks**: pseudo-measures; the agent reads the script, that is what it is for.
- **Cover A/B, a JSON schema for editors, a first-run prompt for the whisper model**: nice, not load-bearing.
- **Automatic publishing**: a different skill.

Deferred, with the reason: node icons (high value for technology topics, none for 怒 and 悲; a vendored set is its own round); a draft render at half the frame rate (stills already answer "how does it look"); a 3:4 layout for 小红书 (a third layout, after the vertical one is fully gated); English examples (the deck's Latin fallback is set, the examples are Chinese because the users are).

## A series is a batch

ViMax turns a long novel into many episodes; moyin-creator is "production grade". For a daily series the unit of work is a folder, not a file. `batch.py` runs every storyboard through `make.sh` with shared options, skips the ones whose film already exists (so an interrupted night resumes), and ends with a table and `batch-report.json`: minutes, share of moving frames, longest still, voice lines verified, per film.

## The same source, as a picture post

waoowaoo makes a drama or a comic from one novel. The explainer's second form is the 图文: `--carousel` renders one clean image per scene from the vertical deck (no caption bar) into `film-carousel/01.png …`, ready for a 公众号 or 小红书 post that shares the video's words.

## Music by mood, not by file

Pixelle-Video picks music to fit the text. Shipping an album is not an option at this size, so `music.py` synthesizes a pentatonic bed in one of four moods — calm (low, slow, dark, with echoes, the old `--mellow`), warm (default), bright (an octave up, faster, more overtone), tense (a detuned drone under, denser plucks) — and `--mood` makes `mix.py` use it instead of the bundled guqin. A 365-episode series does not repeat one piece 365 times.

## Consistency

jellyfish's selling point is managing continuity so nothing "穿帮". The explainer's version of a continuity error is lighting a node the voice never names — saying 生气 while the circle reads 怒. `lint` warns for every node in `highlight`, `fill` or `focus` whose label appears in none of the scene's sentences.

## Plain narration is the same pipeline

A script with blank lines between paragraphs becomes a storyboard (`narrate.py`) and goes through lint, voice, render and the gates like any other. The lint will say the sentences are too long; trim the text, not the rule.

## Things that bit, in order of cost

- **CSS colour alpha needs a slash.** `rgb(120 90 40 .07)` is invalid and the whole declaration is dropped silently; `rgb(120 90 40 / .07)` is right. The background wash in this skill's ancestor never rendered for this reason, and the caption bar used a fallback colour for months. Check `getComputedStyle(el).backgroundImage` before believing a gradient exists.
- **Pseudo-element CSS animations do not repaint under the virtual clock.** `getComputedStyle` shows the transform moving; the screenshot does not. Move real elements with GSAP instead.
- **CSSPlugin rounds `stroke-dashoffset` to whole pixels**; the draw collapses to a jump. Animate the SVG attribute through the `attr` plugin.
- **GSAP's lazy render** writes the "from" state one tick late, so an element flashes fully drawn for one frame. `lazy: false`.
- **SVG markers ignore `stroke-dashoffset`** — the arrowhead sits at the end while the line draws toward it. Turn `marker-end` off during the draw, restore on complete.
- **ffmpeg 6 reads commands from an inherited stdin** after encoding and hangs. Every `subprocess.run` passes `stdin=DEVNULL`.
- **One-pass `loudnorm` undershoots** (−17.6 LUFS) and cannot be combined with `-filter_complex` as `-af`. Measure, then apply with the measured values, inside the chain.
- **Measuring motion on a 9:16 film by squashing it to 160×90 hides the motion.** Keep the aspect ratio.

## Scope

The skill is standalone: it needs Python, Node, ffmpeg, a Chromium and the network once for edge-tts. Book indexing, source-video transcription and a graph-to-storyboard scaffolder are input-side tools that live outside it; `reference.py` reads a finished film, not a book.
