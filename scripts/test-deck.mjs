// 引擎的行为测试：deck.js 的动效和布局靠人眼看静帧，这里用虚拟时钟拨时间、读计算样式，把它钉住。
//   node scripts/test-deck.mjs          需要 Chrome（VE_CHROME）和 playwright-core
// 每条断言对应一个曾经改坏过或差点改坏的行为：@ 引用点亮、别名、推近时其余出画、节点五色、边描入的进度、
// 节点从 1.08 落定、背景光在走、旧幕退场、字幕关键词、抖音字幕区。
import { pathToFileURL, fileURLToPath } from "node:url";
import { execFileSync } from "node:child_process";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import assert from "node:assert/strict";

const S = fileURLToPath(new URL("..", import.meta.url));
const { chromium } = await import(pathToFileURL(join(process.env.HOME || process.env.USERPROFILE, ".cache/explainer-video/node_modules/playwright-core/index.mjs")).href);
const T = mkdtempSync(join(tmpdir(), "deck-"));
const py = (story, out, ...flags) => { writeFileSync(join(T, "s.json"), JSON.stringify(story)); execFileSync("python3", [join(S, "scripts/build.py"), join(T, "s.json"), join(T, out), ...flags], { stdio: ["ignore", "ignore", "inherit"] }); return join(T, out); };

const NODES = [{ id: "mu", x: 140, y: 300, label: "怒", aliases: ["愤怒"], color: "#3B6E4F" }, { id: "jin", x: 400, y: 300, label: "悲", sub: "肺·金", color: "#6E7B8B" }, { id: "huo", x: 270, y: 100, label: "喜", color: "#B5382A" }];
const EDGES = [{ id: "e", from: "jin", to: "mu", kind: "thin", label: "克" }];
const STORY = { title: "t", nodes: NODES, edges: EDGES, scenes: [
  { kind: "diagram", title: "一", say: ["@愤怒 伤肝，@难过 克制它"], d: { base: "dim", focus: ["jin", "mu"], highlight: [{ nodes: ["jin"], edges: ["e"], b: 1 }] } },
  { kind: "diagram", title: "二", say: ["@喜 得失控"], d: { base: "ink", highlight: [{ nodes: ["huo"], b: 1 }] } },
] };
NODES[0].aliases = ["愤怒", "难过"];   // 难点 is an alias of 怒 on purpose: the second @ must resolve through it

const deck = py(STORY, "deck.src.html", "--vertical", "--douyin");
const browser = await chromium.launch({ executablePath: process.env.VE_CHROME, args: ["--allow-file-access-from-files"] });
const ctx = await browser.newContext({ viewport: { width: 720, height: 1280 }, deviceScaleFactor: 1, reducedMotion: "no-preference" });
await ctx.addInitScript({ path: join(S, "scripts/vendor/driver.js") });
const page = await ctx.newPage();
await page.goto(pathToFileURL(deck).href, { waitUntil: "load" }); await page.evaluate(() => document.fonts.ready);
// cue 的第五个参数 false = 让动画随时钟走（true 是跳到终态，静帧用）
// 先把时钟 tick 到位，再 cue：GSAP 按真实流逝计时，cue 之后一次 tick 跳几百毫秒会让 0.55 秒的动画瞬间播完。
// cue 的第五个参数是"要不要字幕"。
const at = (t, i, b, text) => page.evaluate(([t, i, b, text]) => { __ve.tick(t); __ve.cue(t, i, b, text, true); }, [t, i, b, text]);
const q = (sel) => page.evaluate((s) => [...document.querySelectorAll(s)].map((el) => ({ cls: el.getAttribute("class"), op: getComputedStyle(el).opacity, tf: getComputedStyle(el).transform, stroke: getComputedStyle(el).stroke, fill: getComputedStyle(el).fill, acc: el.style.getPropertyValue("--accent") })), sel);
let n = 0; const ok = (name) => console.log(`ok    ${++n}  ${name}`);

// 时间只能往前拨（虚拟时钟不许倒退）：600 → 900 → 1400 → 2000 → 2100 → 2650 → 3300 → 5000
// 1. 场景 1 第一句：@愤怒 → 怒 亮，@难过 → 怒 亮（别名），悲 亮；喜 出画（focus）
await at(600, 0, 1, "@愤怒 伤肝，@难过 克制它");
const nodes = await q("#fig .n");
assert.equal(nodes.length, 3); ok("三个节点画出来了");
assert.equal(nodes.filter((x) => x.cls.includes(" off")).length, 1, "推近时只有一个节点出画"); ok("推近：不在 focus 里的喜出画");
assert.equal(nodes.filter((x) => x.cls.includes(" hl")).length, 2, "悲和怒都亮"); ok("@ 引用通过别名点亮了两个节点");

// 2. 节点五色：怒 的高亮描边是它自己的绿
const mu = await page.evaluate(() => { const g = [...document.querySelectorAll("#fig .n")].find((g) => g.textContent.startsWith("怒")); return { acc: g.style.getPropertyValue("--accent"), stroke: getComputedStyle(g.querySelector("circle:not(.halo)")).stroke }; });
assert.equal(mu.acc, "#3B6E4F"); assert.equal(mu.stroke, "rgb(59, 110, 79)"); ok("节点五色：怒的高亮色是自己的绿");

// 3. 边描入：高亮 300ms 时 offset 在 0 和 1 之间，800ms 后到 0
await at(900, 0, 1, "@愤怒 伤肝，@难过 克制它");
const offMid = await page.evaluate(() => +[...document.querySelectorAll("#fig path")].find((x) => x.hasAttribute("stroke-dashoffset")).getAttribute("stroke-dashoffset"));
assert.ok(offMid > 0 && offMid < 1, `300ms 时描边应在半途，读到 ${offMid}`); ok(`边描入在半途（offset ${offMid.toFixed(3)}）`);
await at(1400, 0, 1, "@愤怒 伤肝，@难过 克制它");
const offEnd = await page.evaluate(() => { const el = [...document.querySelectorAll("#fig path")].find((x) => x.hasAttribute("stroke-dashoffset")); return el ? +el.getAttribute("stroke-dashoffset") : 0; });
assert.equal(offEnd, 0); ok("边描入在 0.8 秒内完成");

// 4. 换到场景 2：旧幕带 data-was 且在退场（100ms 时透明度 < 1）
await at(2000, 1, 0, ""); await at(2100, 1, 0, "");
const was = await page.evaluate(() => { const s = document.querySelector("section[data-was]"); return s ? +getComputedStyle(s).opacity : 1; });
assert.ok(was < 1, `旧幕应在退场，读到 ${was}`); ok(`旧幕在退场（透明度 ${was.toFixed(2)}）`);

// 5. 节点落定：刚亮时 scale > 1，0.65 秒后回到 1
await at(2650, 1, 1, "喜得失控.");
const s1 = await page.evaluate(() => { const g = [...document.querySelectorAll("#fig .n")].find((g) => g.textContent.startsWith("喜")); return getComputedStyle(g).transform; });
await at(3300, 1, 1, "喜得失控.");
const s2 = await page.evaluate(() => { const g = [...document.querySelectorAll("#fig .n")].find((g) => g.textContent.startsWith("喜")); return getComputedStyle(g).transform; });
assert.notEqual(s1, "matrix(1, 0, 0, 1, 0, 0)", "刚亮时应大于 1"); assert.ok(s2 === "none" || s2 === "matrix(1, 0, 0, 1, 0, 0)", `0.65 秒后应回到 1，读到 ${s2}`);   // 落定后 GSAP 把 transform 清成 none
ok("节点从 1.08 落定到 1");

// 6. 字幕关键词在 <b> 里（@喜 解析后 kw=喜；cue 传的是解析后的句子，和真实渲染一样）
const cap = await page.evaluate(() => document.querySelector(".ve-caption")?.innerHTML || "");
assert.ok(/<b>喜<\/b>/.test(cap), `字幕里应有 <b>喜</b>，读到 ${cap}`); ok("字幕关键词标红");

// 7. 抖音竖版：字幕条在画面 72%–85% 高度
const capY = await page.evaluate(() => document.querySelector(".ve-caption").getBoundingClientRect().top / innerHeight);
assert.ok(capY > 0.72 && capY < 0.85, `字幕应在 72%–85% 高度，读到 ${capY.toFixed(2)}`); ok(`抖音字幕区：${(capY * 100).toFixed(0)}% 高度`);

// 8. 背景光在走
const w1 = await page.evaluate(() => getComputedStyle(document.querySelector(".wash .w1")).transform);
await at(5000, 1, 1, "喜得失控.");
const w2 = await page.evaluate(() => getComputedStyle(document.querySelector(".wash .w1")).transform);
assert.notEqual(w1, w2); ok("背景光在走");

// 9. 图标与主题：另一个 deck，怒 带 flame 图标，墨夜配色
await page.close();
const deck2 = py({ ...STORY, nodes: NODES.map((n) => ({ ...n, icon: n.id === "mu" ? "flame" : undefined })) }, "night.src.html", "--theme=night");
const page2 = await ctx.newPage(); await page2.goto(pathToFileURL(deck2).href, { waitUntil: "load" });
await page2.evaluate(() => { __ve.tick(100); __ve.cue(100, 0, 0, "", true); });   // the figure is built when the first diagram scene is cued
const ic = await page2.evaluate(() => document.querySelectorAll("#fig .n .ic").length);
assert.equal(ic, 1, "只有怒带图标"); ok("节点图标画出来了（Lucide flame）");
const th = await page2.evaluate(() => ({ attr: document.documentElement.getAttribute("data-theme"), paper: getComputedStyle(document.documentElement).getPropertyValue("--paper").trim() }));
assert.equal(th.attr, "night"); assert.equal(th.paper.toLowerCase(), "#15171c"); ok("墨夜主题：data-theme=night，纸色变量换成深底");
await page2.close();
await browser.close(); rmSync(T, { recursive: true, force: true });
console.log(`\n引擎测试：${n} 条全过`);
