# Third-party notices

This skill vendors three things. Everything else is MIT, see LICENSE.

## scripts/vendor/driver.js, media.mjs, render.mjs — MIT

Copyright (c) nicobailon, from the [visual-explainer](https://github.com/nicobailon/visual-explainer) skill (v0.16.0). `render.mjs` is patched: Chromium discovery (`VE_CHROME`, the playwright cache, a system Chrome), `--vertical`, `--cover`, `--cues`, and a fallback import of playwright-core from `~/.cache/explainer-video`. `driver.js` and `media.mjs` are byte-identical to upstream. Licence text: `scripts/vendor/LICENSE`.

## assets/vendor/gsap.min.js — GreenSock "no charge" licence

GSAP 3.15.1, Copyright (c) 2008–2026 GreenSock. Free for any use including commercial since Webflow acquired GreenSock in 2025; a custom licence, not OSI — it may not be resold on its own or used to build a competing animation tool. Vendoring it as a dependency is the same use as `npm install gsap`. Details: `assets/vendor/GSAP-LICENSE.txt`, https://gsap.com/standard-license.

## assets/bgm/qiufengci.mp3 — public domain

《秋风词》, a guqin piece. Public domain; see `assets/bgm/README.txt`.

## Optional Python dependencies (installed by the user, not vendored)

edge-tts (GPL-3.0), faster-whisper (MIT), pypinyin (MIT), numpy (BSD-3), pyJianYingDraft (MIT) for the 剪映 draft export. They are invoked as tools; none of their code is included here.

## Ideas, with thanks

The virtual-clock deck comes from visual-explainer (vendored above). The default timings and the slop tells are measured findings of [motionmaxxing](https://github.com/Tejashmakwana/motionmaxxing) (Apache-2.0), applied as numbers, not code. The shot-recipe idea and the 剪映 export follow [video-shotcraft](https://github.com/Vincentwei1021/video-shotcraft) (Apache-2.0). `reference.py` reimplements the rhythm read of [rea-video](https://github.com/JuneYaooo/rea-video) (Apache-2.0) in numpy. Caption rules follow Remotion's captions skill. The `@name` reference, entity de-duplication into aliases, a shared cast and storyboard snapshots follow the workflow design of [huobao-drama](https://github.com/chatfire-AI/huobao-drama) (CC BY-NC-SA 4.0) — its code is not used, only its ideas; batch, picture-post, mood music and consistency follow ViMax, waoowaoo, Pixelle-Video and jellyfish the same way.
