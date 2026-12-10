# Third-party notices

This skill vendors three things. Everything else is MIT, see LICENSE.

## scripts/vendor/driver.js, media.mjs, render.mjs — MIT

Copyright (c) nicobailon, from the [visual-explainer](https://github.com/nicobailon/visual-explainer) skill (v0.16.0). `render.mjs` is patched: Chromium discovery (`VE_CHROME`, the playwright cache, a system Chrome), `--vertical`, `--cover`, `--cues`, and a fallback import of playwright-core from `~/.cache/explainer-video`. `driver.js` and `media.mjs` are byte-identical to upstream. Licence text: `scripts/vendor/LICENSE`.

## assets/vendor/gsap.min.js — GreenSock "no charge" licence

GSAP 3.15.1, Copyright (c) 2008–2026 GreenSock. Free for any use including commercial since Webflow acquired GreenSock in 2025; a custom licence, not OSI — it may not be resold on its own or used to build a competing animation tool. Vendoring it as a dependency is the same use as `npm install gsap`. Details: `assets/vendor/GSAP-LICENSE.txt`, https://gsap.com/standard-license.

## assets/bgm/qiufengci.mp3 — public domain

《秋风词》, a guqin piece. Public domain; see `assets/bgm/README.txt`.

## Optional Python dependencies (installed by the user, not vendored)

edge-tts (GPL-3.0), faster-whisper (MIT), pypinyin (MIT), numpy (BSD-3), PyMuPDF (AGPL-3.0) if you use the PDF route. They are invoked as tools; none of their code is included here.
