#!/usr/bin/env node
// Vendored from the MIT-licensed visual-explainer skill (LICENSE beside this file); browser lookup patched.
import { existsSync, mkdtempSync, readdirSync, renameSync, rmSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { homedir } from "node:os";
import { basename, dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { parseArgs } from "node:util";
import { duration, encoder, lineId, lineLength, loadVoice, requireFfmpeg, writeTrack } from "./media.mjs";

const DRIVER = fileURLToPath(new URL("./driver.js", import.meta.url));
let FRAME = { x: 0, y: 0, width: 1280, height: 720, scale: 1.5 }; // 1920×1080 output; --vertical gives 720×1280 → 1080×1920
const LEAD = 0.5, GAP = 0.3, TAIL = 0.9, BARE = 3; // pacing in seconds around and between lines
// Any Chromium will do: VE_CHROME, the playwright cache, or a system Chrome.
async function findChrome() {
  if (process.env.VE_CHROME) return process.env.VE_CHROME;
  const roots = [join(homedir(), ".cache", "ms-playwright"), "/ms-playwright"];
  for (const root of roots) {
    let dirs = [];
    try { dirs = readdirSync(root).filter((d) => /^chromium-\d+$/.test(d)).sort((a, b) => Number(b.split("-")[1]) - Number(a.split("-")[1])); } catch {}
    for (const d of dirs) for (const rel of ["chrome-linux/chrome", "chrome-linux64/chrome"]) {
      const p = join(root, d, rel);
      if (existsSync(p)) return p;
    }
  }
  for (const p of ["/usr/bin/google-chrome", "/usr/bin/google-chrome-stable", "/usr/bin/chromium", "/usr/bin/chromium-browser"]) if (existsSync(p)) return p;
  return null;
}

const USAGE = `Usage: visual-explainer-video <deck.html> [out.mp4] [options]

Renders a video deck (<section data-say> scenes) to a 1920×1080 MP4 on a virtual clock, so
every frame lands on time. See references/video.md.

Options:
  --lines          Print "<id><TAB><text>" for each narration line, then stop.
  --voice <dir>    Narrate with <dir>/<id>.mp3 (or .wav, .m4a, .ogg, .flac, .aiff). Without it
                   the video is silent with captions.
  --captions       Burn in captions with a voice too.
  --stills         Write one PNG per scene, fully played and captioned, to <name>.stills/, then stop.
   --clean          With --stills: hide the caption, one image per scene for a picture post.
   --watermark <t>  With --stills: an account name in the corner of every image.
  --cover          Write <name>.cover.png: scene 1 fully played, no caption, title enlarged. The feed thumbnail.
  --fps <n>        Frames per second (default 30).
  --vertical       Render for phones: a 720×1280 page, 1080×1920 output.
  --cues <file>    Write scene and sentence start times as JSON, for scripts/mix.py.`;

async function main() {
  const { values, positionals } = parseArgs({
    allowPositionals: true,
    options: { lines: { type: "boolean" }, voice: { type: "string" }, watermark: { type: "string" }, captions: { type: "boolean" }, stills: { type: "boolean" }, clean: { type: "boolean" }, cover: { type: "boolean" }, fps: { type: "string" }, vertical: { type: "boolean" }, cues: { type: "string" }, help: { type: "boolean", short: "h" } },
  });
  if (values.help || !positionals.length) return console.log(USAGE);
  if (positionals.length > 2) throw new Error(`Too many arguments: ${positionals.slice(2).join(" ")}\n\n${USAGE}`);
  const home = (p) => resolve(p.replace(/^~(?=\/)/, homedir()));
  const input = home(positionals[0]);
  if (!existsSync(input)) throw new Error(`No such file: ${input}`);
  const stem = input.replace(/\.[^./]+$/, "");
  const out = home(positionals[1] ?? `${stem}.mp4`);
  const fps = Number(values.fps ?? 30);
  if (values.vertical) FRAME = { x: 0, y: 0, width: 720, height: 1280, scale: 1.5 };
  const cuesOut = values.cues ? home(values.cues) : null;
  if (!Number.isInteger(fps) || fps < 1 || fps > 120) throw new Error("--fps must be a whole number from 1 to 120");

  if (values.lines) {
    const scenes = await withDeck(input, ({ scenes }) => scenes);
    for (const text of new Set(scenes.flatMap((s) => s.lines))) console.log(`${lineId(text)}\t${text}`);
    return;
  }
  if (values.stills) return await withDeck(input, (deck) => stills(deck, `${stem}.stills`, values.clean, values.watermark));
  if (values.cover) return await withDeck(input, (deck) => cover(deck, `${stem}.cover.png`));
  if (!existsSync(dirname(out))) throw new Error(`Output folder does not exist: ${dirname(out)}`);
  requireFfmpeg();
  const voice = values.voice ? home(values.voice) : null;
  await withDeck(input, (deck) => render(deck, { out, fps, voice, captions: values.captions || !voice, cuesOut }));
  console.log(`wrote ${out} (${duration(out).toFixed(1)} s)`);
}

// Opens the deck at 1280×720 CSS pixels with driver.js injected, and passes it to fn.
async function withDeck(input, fn) {
  let chromium;
  try {
    ({ chromium } = await import("playwright-core"));
  } catch (e) {
    if (e.code !== "ERR_MODULE_NOT_FOUND") throw e;
    try {
      ({ chromium } = await import(pathToFileURL(join(homedir(), ".cache", "explainer-video", "node_modules", "playwright-core", "index.mjs")).href));
    } catch {
      throw new Error("playwright-core is not installed. Run: bash scripts/doctor.sh --fix");
    }
  }  let browser;
  try {
    const exe = await findChrome();
    browser = await chromium.launch(exe ? { executablePath: exe } : {});
  } catch (e) {
    throw new Error(`Cannot start a browser for rendering (${String(e.message).split("\n")[0]}). Run: bash scripts/doctor.sh --fix`);
  }
  try {
    const ctx = await browser.newContext({ viewport: { width: FRAME.width, height: FRAME.height }, deviceScaleFactor: 1.5, reducedMotion: "no-preference" });
    await ctx.addInitScript({ path: DRIVER });
    const page = await ctx.newPage();
    const errors = [];
    page.on("pageerror", (e) => errors.push(e.message));
    await page.goto(pathToFileURL(input).href, { waitUntil: "networkidle" });
    await page.evaluate(() => document.fonts.ready);
    const failed = () => { if (errors.length) throw new Error(`The deck threw: ${errors[0]}`); };
    failed();
    const scenes = await page.evaluate(() => __ve.scenes());
    if (!scenes.length) throw new Error(`${basename(input)} has no <section data-say> scenes.`);
    const cdp = await ctx.newCDPSession(page);
    // The clip scale re-rasterizes at 1.5×; without it a CDP screenshot comes back at 1280×720.
    const shot = async (format = "jpeg") =>
      Buffer.from((await cdp.send("Page.captureScreenshot", { format, clip: FRAME, ...(format === "jpeg" && { quality: 92, optimizeForSpeed: true }) })).data, "base64");
    return await fn({ page, scenes, shot, failed });
  } finally {
    await browser.close();
  }
}

// Stills show each scene's last sentence as a caption, so captions can be checked against the layout.
// With --clean the caption is hidden instead: one image per scene for a 公众号 / 小红书 picture post.
// Either way, before each shot the opaque elements' boxes are compared: text over text, a panel over the figure,
// the title over a node — the class of bug that only a human looking at stills used to catch.
async function stills({ page, scenes, shot, failed }, dir, clean = false, watermark = "") {
  if (clean) await page.addStyleTag({ content: ".ve-caption{display:none!important}" });
  if (watermark) await page.evaluate((wm) => { const el = Object.assign(document.createElement("p"), { className: "ve-wm", textContent: wm }); el.style.cssText = "position:fixed;right:28px;bottom:28px;margin:0;font:500 18px/1 var(--sans);color:var(--dim);letter-spacing:.08em;z-index:2147483646"; document.body.appendChild(el); }, watermark);
  // A fresh, uniquely named folder per run: no stale files, no clash with another run.
  const part = mkdtempSync(`${dir}.partial-`);
  const layout = [];
  try {
    let t = 0;
    for (const [i, s] of scenes.entries()) {
      for (let b = 0; b <= s.lines.length; b++) {
        await page.evaluate(([i, b, t, text]) => { __ve.cue(t, i, b, text, true); __ve.tick(t + 1500); }, [i, b, t, s.lines[b - 1] ?? ""]);
        t += 1500;
      }
      await page.evaluate((t) => __ve.tick(t), t += 3000);
      failed();
      for (const w of await page.evaluate(layoutOverlaps, i)) layout.push(`scene ${i + 1}: ${w}`);
      writeFileSync(join(part, `scene-${String(i + 1).padStart(2, "0")}.png`), await shot("png"));
    }
    // Replace the previous stills only once every new one exists.
    rmSync(dir, { recursive: true, force: true });
    renameSync(part, dir);
  } finally {
    rmSync(part, { recursive: true, force: true });
  }
  console.log(`wrote ${scenes.length} stills to ${dir}`);
  for (const w of layout) console.error(`WARN  layout ${w}`);
  if (layout.length) console.error(`lint: ${layout.length} layout overlaps (look at the stills before rendering)`);
}

// Runs in the page. Compares the ink, not the containers: the text's own box (a Range over the glyphs), each drawn
// node of a diagram, the content of a custom scene. A 600 px figure container legitimately sits under the title;
// the top node of the figure does not.
function layoutOverlaps(i) {
  const sec = document.querySelectorAll("section[data-say]")[i];
  const items = [];
  const visible = (el) => {
    const cs = getComputedStyle(el);
    return cs.display !== "none" && cs.visibility !== "hidden" && parseFloat(cs.opacity) >= 0.5;
  };
  const push = (r, name, el) => { if (r && r.width >= 12 && r.height >= 12) items.push({ r, name, el }); };
  const textRect = (el) => { const rg = document.createRange(); rg.selectNodeContents(el); return rg.getBoundingClientRect(); };
  const label = (el) => (el.id ? `#${el.id}` : el.classList[0] ? `.${el.classList[0]}` : el.tagName.toLowerCase()) + (el.innerText ? ` «${el.innerText.trim().slice(0, 10)}»` : "");
  const solid = (el) => { const cs = getComputedStyle(el); return (cs.backgroundColor && cs.backgroundColor !== "rgba(0, 0, 0, 0)") || parseFloat(cs.borderTopWidth) > 0; };   // a filled or bordered box is ink, not a container
  const ink = (el) => push(solid(el) ? el.getBoundingClientRect() : textRect(el), label(el), el);
  for (const el of sec.querySelectorAll("h2, .kicker, .col > *, table td, table th")) if (visible(el)) ink(el);
  const cap = document.querySelector(".ve-caption");
  if (cap && visible(cap)) push(cap.getBoundingClientRect(), ".ve-caption", cap);
  const custom = sec.querySelector(".fig.custom");
  if (custom) {   // whatever the agent wrote: text leaves by their glyphs, filled or bordered boxes and graphics by their box
    for (const el of custom.querySelectorAll("*")) {
      if (!visible(el) || el.tagName === "STYLE" || el.tagName === "SCRIPT") continue;
      const leaf = ![...el.children].some((c) => c.innerText && c.innerText.trim());
      if (leaf && el.innerText && el.innerText.trim()) ink(el);
      else if (el.matches("img, svg, canvas, video, hr") || solid(el)) push(el.getBoundingClientRect(), label(el), el);
    }
  }
  const fig = document.getElementById("fig");
  if (fig && !fig.classList.contains("ghost") && visible(fig) && !custom) {
    for (const el of fig.querySelectorAll(".n, .edge, .arrow")) if (visible(el)) push(el.getBoundingClientRect(), label(el), el);
  }
  const out = [];
  for (let a = 0; a < items.length; a++) for (let b = a + 1; b < items.length; b++) {
    const A = items[a], B = items[b];
    if (A.el.contains(B.el) || B.el.contains(A.el)) continue;                 // a block and its own child
    const w = Math.min(A.r.right, B.r.right) - Math.max(A.r.left, B.r.left), h = Math.min(A.r.bottom, B.r.bottom) - Math.max(A.r.top, B.r.top);
    if (w >= 12 && h >= 12) out.push(`${A.name} × ${B.name} (${Math.round(w)}×${Math.round(h)} px)`);   // a sliver is a bounding-box corner, not ink
  }
  return out;
}

// The cover is scene 1 played to the end with no caption and a larger title: what the feed shows.
async function cover({ page, scenes, shot, failed }, out) {
  const [s] = scenes;
  let t = 0;
  for (let b = 0; b <= s.lines.length; b++) {
    await page.evaluate(([i, b, t, text]) => { __ve.cue(t, i, b, text, false); __ve.tick(t + 1500); }, [0, b, t, s.lines[b - 1] ?? ""]);
    t += 1500;
  }
  await page.evaluate((t) => __ve.tick(t), t += 3000);
  await page.addStyleTag({ content: ".ve-caption{display:none!important} h2{font-size:64px!important;line-height:1.2!important;text-wrap:balance}" });
  // Break the title at its first comma or colon so an enlarged title wraps at a phrase, not mid-word.
  await page.evaluate(() => { const h = document.querySelector("section[data-beat] h2"); if (h) h.innerHTML = h.textContent.replace(/([，：])/, "$1<br>"); });
  failed();
  writeFileSync(out, await shot("png"));
  console.log(`wrote cover ${out} (scene 1, no caption, title ×1.5)`);
}

async function render({ page, scenes, shot, failed }, { out, fps, voice, captions, cuesOut }) {
  const clips = voice ? loadVoice(voice, scenes.flatMap((s) => s.lines)) : null;
  // Scene start, then each line in turn; a line's beat starts when its clip starts.
  // A scene that pushes the camera in (d.focus) is marked on its cue: mix.py lays a soft whoosh under the move.
  const focus = await page.evaluate(() => window.__STORY__.scenes.map((s) => !!(s.d && s.d.focus && s.d.focus.length)));
  const cues = [], track = [];
  let t = 0;
  for (const [i, s] of scenes.entries()) {
    cues.push({ t, scene: i, beat: 0, text: "", ...(focus[i] ? { focus: true } : {}) });
    let at = t + LEAD;
    for (const [j, text] of s.lines.entries()) {
      cues.push({ t: at, scene: i, beat: j + 1, text });
      if (clips) track.push({ at, pcm: clips.get(text) });
      at += lineLength(text, clips?.get(text)) + GAP;
    }
    t = (s.lines.length ? at - GAP + TAIL : t + BARE) + s.hold;
  }
  // The mix step (music, sound effects) reads these: when each scene and sentence starts, and where the camera moves.
  if (cuesOut) writeFileSync(cuesOut, JSON.stringify(cues.map(({ t, scene, beat, focus }) => ({ t: +t.toFixed(3), scene, beat, ...(focus ? { focus } : {}) }))));

  // One fresh folder beside the output holds the voice track and the partial MP4. The MP4 is renamed
  // into place on success, so a failed render keeps the last good one and two renders never share files.
  const partDir = mkdtempSync(join(dirname(out), ".ve-partial-"));
  const part = join(partDir, basename(out));
  let enc = null;
  try {
    const frames = Math.ceil(t * fps);
    const audio = clips ? join(partDir, "voice.wav") : null;
    if (audio) writeTrack(audio, track, frames / fps); // as long as the video, so neither stream ends early
    enc = encoder(part, { fps, audio });
    let next = 0, shown = 0;
    for (let f = 0; f < frames; f++) {
      // Each cue runs at its own time between frames, so what it starts is timed from the cue.
      const due = [];
      while (next < cues.length && cues[next].t <= f / fps) due.push(cues[next++]);
      await page.evaluate(([due, ms, captions]) => {
        for (const c of due) __ve.cue(c.t * 1000, c.scene, c.beat, c.text, captions);
        __ve.tick(ms);
      }, [due, (f / fps) * 1000, captions]);
      failed();
      await enc.write(await shot());
      const pct = Math.floor(((f + 1) / frames) * 10) * 10;
      if (pct > shown) { shown = pct; console.log(`rendered ${pct}%`); }
    }
    await enc.done();
    renameSync(part, out);
  } catch (e) {
    enc?.kill();
    throw e;
  } finally {
    rmSync(partDir, { recursive: true, force: true });
  }
}

main().catch((e) => {
  console.error(e.message);
  process.exit(1);
});
