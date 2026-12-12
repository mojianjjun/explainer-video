const S = window.__STORY__;
if (window.gsap) {
  gsap.ticker.lagSmoothing(0);  // the renderer's virtual clock is the only time source
  // Ambient background: a warm light and a cool ink-wash drift across the paper for the whole film. 9 s and 11 s,
  // measured: at 26/34 s the drift is invisible (look.py: 23% moving frames, 1.3 s still); at 9/11 s a held
  // text scene reads 59% moving, 0.9 s still. The ghost's breathing does not register at any amplitude.
  gsap.to(".wash .w1", { x: 460, y: 300, duration: 9, ease: "sine.inOut", yoyo: true, repeat: -1 });
  gsap.to(".wash .w2", { x: -420, y: -260, duration: 11, ease: "sine.inOut", yoyo: true, repeat: -1 });
}
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const NS = 'http://www.w3.org/2000/svg';
const svgEl = (tag, attrs, cls) => {
  const e = document.createElementNS(NS, tag);
  for (const k in attrs) e.setAttribute(k, attrs[k]);
  if (cls) e.setAttribute('class', cls);
  return e;
};
const sub = (v, w) => ({ x: v.x - w.x, y: v.y - w.y });
const add = (v, w, k = 1) => ({ x: v.x + w.x * k, y: v.y + w.y * k });
const list = (x) => [].concat(x || []);

// Path from the rim of node a to the rim of node b; `curve` bows it sideways.
function geom(a, b, R, curve = 0, head = 16) {
  const d = sub(b, a), len = Math.hypot(d.x, d.y) || 1, u = { x: d.x / len, y: d.y / len }, n = { x: -u.y, y: u.x };
  const s = add(a, u, R + 10), e = add(b, u, -(R + head));
  const c = add({ x: (s.x + e.x) / 2, y: (s.y + e.y) / 2 }, n, curve);
  return { d: curve ? `M${s.x} ${s.y}Q${c.x} ${c.y} ${e.x} ${e.y}` : `M${s.x} ${s.y}L${e.x} ${e.y}`, m: { x: (s.x + 2 * c.x + e.x) / 4, y: (s.y + 2 * c.y + e.y) / 4 } };
}

const F = { el: document.getElementById('fig'), key: '', nodes: {}, edges: {}, arrows: {}, labels: {}, filled: [] };

function build(cfg) {
  F.key = JSON.stringify(cfg);
  const R = cfg.r || 48, W = cfg.width || 640, H = cfg.height || 640;
  F.nodes = {}; F.edges = {}; F.arrows = {}; F.filled = [];
  const svg = svgEl('svg', { viewBox: `0 0 ${W} ${H}`, 'aria-hidden': 'true' });
  svg.innerHTML = '<defs>'
    + '<marker id="ah" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0 0L10 5L0 10Z" fill="context-stroke"/></marker>'
    + '<marker id="ah2" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M1 1L9 5L1 9Z" fill="var(--paper)" stroke="context-stroke" stroke-width="1.6"/></marker>'
    + '</defs>';
  const view = F.view = svgEl('g', {}, 'view');
  svg.appendChild(view);
  const by = Object.fromEntries(cfg.nodes.map((n) => [n.id, n]));
  const mk = (tag, attrs, cls) => { const e = svgEl(tag, attrs, cls); view.appendChild(e); return e; };
  const i = {};
  for (const e of cfg.edges) {
    const g = geom(by[e.from], by[e.to], R, e.curve || 0);
    const p = mk('path', { d: g.d, pathLength: '1' }, `e ${e.kind || 'solid'}`);
    i[e.id] = Object.keys(i).length;
    F.edges[e.id] = { p, flowEl: e.flow ? mk('path', { d: g.d, pathLength: '1' }, 'flow') : null, labelEl: e.label ? mk('text', { x: g.m.x, y: g.m.y + 6 }, 'el off') : null, ...e };
  }
  for (const id in F.edges) F.edges[id].p.style.setProperty('--i', i[id]);
  for (const a of cfg.arrows || []) {
    const g = geom(by[a.from], by[a.to], R, a.curve || 0);
    F.arrows[a.id] = { p: mk('path', { d: g.d, pathLength: '1' }, 'a'), l: a.label ? mk('text', { x: g.m.x, y: g.m.y + 7 }, 'al') : null, ...a };
    if (a.label) F.arrows[a.id].l.textContent = a.label;
  }
  for (const n of cfg.nodes) {
    const g = mk('g', {}, 'n');
    if (n.color) g.style.setProperty('--accent', n.color);   // a node may carry its own colour (五行: 木青 火赤 土黄 金白 水黑); highlight and fill follow it
    const halo = mk2(g, 'circle', { cx: n.x, cy: n.y, r: R + 2 }, 'halo');
    mk2(g, 'circle', { cx: n.x, cy: n.y, r: R }, '');
    // An icon (Lucide, vendored) sits in the upper half of the circle and the label drops below it.
    const icon = window.ICONS && window.ICONS[n.icon];
    if (icon) {
      const s = Math.min(1.25, 30 / 24), ig = mk2(g, 'g', { transform: `translate(${n.x - 12 * s} ${n.y - (n.sub ? 30 : 26) - 12 * s}) scale(${s})`, 'fill': 'none', 'stroke': 'currentColor', 'stroke-width': '2', 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, 'ic');
      ig.innerHTML = icon;
    }
    mk2(g, 'text', { x: n.x, y: n.y + (icon ? (n.sub ? 20 : 24) : n.sub ? 9 : 12) }, 'l1').textContent = n.label;
    if (n.sub) mk2(g, 'text', { x: n.x, y: n.y + R + 28 }, 'l2').textContent = n.sub;
    F.nodes[n.id] = { g, halo, ...n };
  }
  for (const id in F.edges) if (F.edges[id].labelEl) F.edges[id].labelEl.textContent = F.edges[id].label;
  F.el.replaceChildren(svg);
}
function mk2(parent, tag, attrs, cls) { const e = svgEl(tag, attrs, cls); parent.appendChild(e); return e; }

const figOf = (sc) => ({ nodes: sc.nodes || S.nodes || [], edges: sc.edges || S.edges || [], arrows: S.arrows || sc.arrows || [], width: S.width, height: S.height, r: S.nodeR });

// Everything a scene wants on the figure at one beat.
function apply(scene, beat) {
  const sc = S.scenes[scene];
  if (!sc) { F.el.classList.remove('on', 'ghost'); return; }
  const cfg = figOf(sc);
  if (sc.kind !== 'diagram') {
    if (!sc.ghost || !cfg.nodes.length) { F.el.classList.remove('on', 'ghost'); return; }
    if (F.key !== JSON.stringify(cfg)) build(cfg);
    F.el.classList.add('on', 'ghost');
    F.el.dataset.beat = '0';
    for (const id in F.nodes) F.nodes[id].g.setAttribute('class', 'n ghost');
    for (const id in F.edges) F.edges[id].p.setAttribute('class', `e ${F.edges[id].kind || 'solid'} dim`);
    fit(cfg, cfg.nodes, true);
    return;
  }
  F.el.classList.remove('ghost');
  if (F.key !== JSON.stringify(cfg)) build(cfg);
  F.el.classList.add('on');
  F.el.dataset.beat = Array.from({ length: beat + 1 }, (_, n) => n).join(' ');
  const d = sc.d || {};
  const on = (o) => (o.b || 0) <= beat;
  const shown = { nodes: null, edges: null };
  for (const s of list(d.show)) if (on(s)) {
    if (s.nodes) shown.nodes = new Set([...(shown.nodes || []), ...s.nodes]);
    if (s.edges) shown.edges = new Set([...(shown.edges || []), ...s.edges]);
  }
  const hl = { nodes: new Set(), edges: new Set() }, fill = new Set();
  for (const h of list(d.highlight)) if (on(h)) { (h.nodes || []).forEach((n) => hl.nodes.add(n)); (h.edges || []).forEach((e) => hl.edges.add(e)); }
  for (const f of list(d.fill)) if (on(f)) (f.nodes || []).forEach((n) => fill.add(n));
  // d.focus: the camera moves in on these nodes; the rest and their edges leave the frame, a clean close-up.
  const focus = list(d.focus).filter((id) => F.nodes[id]);
  const base = d.base || 'dim', only = d.only || ['solid', 'thin'];
  let reached = 0;
  for (const id in F.nodes) {
    const n = F.nodes[id], vis = !shown.nodes || shown.nodes.has(id);
    if (vis) reached++;
    n.g.classList.toggle('off', (!vis && !d.skeleton) || (focus.length > 0 && !focus.includes(id)));
    n.g.classList.toggle('ghost', !vis && !!d.skeleton);
    n.g.classList.toggle('hl', hl.nodes.has(id) && !fill.has(id));
    n.g.classList.toggle('fill', fill.has(id));
    n.g.classList.remove('pulse');
    if (fill.has(id) && !F.filled.includes(id)) requestAnimationFrame(() => n.g.classList.add('pulse'));
  }
  F.filled = [...fill];
  for (const id in F.edges) {
    const e = F.edges[id], visible = (!shown.edges || shown.edges.has(id)) && only.includes(e.kind || 'solid') && (!focus.length || hl.edges.has(id));
    const ink = visible && base !== 'none' && (base === 'ink' || hl.edges.has(id));
    const animate = visible && d.anim && base === 'ink';
    const drawn = !animate || beat >= 2;
    e.p.setAttribute('class', `e ${e.kind || 'solid'}${ink ? ' ink' : ''}${hl.edges.has(id) ? ' hl' : ''}${animate ? ' anim' : ''}${!visible || !drawn ? ' off' : ''}`);
    if (e.labelEl) e.labelEl.setAttribute('class', `el${ink ? '' : ' off'}`);
    if (e.flowEl) e.flowEl.setAttribute('class', `flow${visible && drawn && (e.flow === 'always' || hl.edges.has(id)) ? ' on' : ''}`);
  }
  for (const id in F.arrows) {
    const a = F.arrows[id], onA = (d.arrows || []).includes(id) && on(a);
    a.p.classList.toggle('on', onA);
    a.l?.classList.toggle('on', onA);
  }
  // Few visible nodes are shown larger; a skeleton keeps the whole frame fixed so nothing moves as nodes light up.
  // With d.focus the frame moves in on the focused nodes instead.
  const seen = focus.length ? cfg.nodes.filter((n) => focus.includes(n.id)) : d.skeleton || !shown.nodes ? cfg.nodes : cfg.nodes.filter((n) => shown.nodes.has(n.id));
  fit(cfg, seen.length ? seen : cfg.nodes, focus.length ? false : !!d.skeleton);
  motion(scene, hl, fill, d);
}

// Motion that a class toggle cannot do: an edge draws toward its target as it lights up, a node
// settles as it is named, and several in one beat take turns (d.stagger in seconds, default .3).
// Only what is new at this beat moves; GSAP runs on the virtual clock, so stills and video agree.
const PREV = { scene: -1, nodes: new Set(), edges: new Set(), fill: new Set() };
function motion(scene, hl, fill, d) {
  const was = PREV.scene === scene;
  const fresh = (now, before) => [...now].filter((id) => !was || !before.has(id));
  if (window.gsap) {
    const gap = typeof d.stagger === 'number' ? d.stagger : 0.3;
    fresh(hl.edges, PREV.edges).forEach((id, i) => {
      const e = F.edges[id];
      if (!e || e.p.classList.contains('anim')) return;  // d.anim already draws these with CSS
      // Through the attr plugin: CSSPlugin rounds stroke-dashoffset to whole pixels and the draw collapses
      // to a jump. lazy:false hides the edge on the frame it lights up instead of one tick later.
      // The marker ignores the dash offset, so it stays off until the line reaches it.
      // power2.out: a landing decelerates (motionmaxxing measured 58% of pro entries ease out).
      gsap.fromTo(e.p, { attr: { 'stroke-dasharray': 1, 'stroke-dashoffset': 1 }, markerEnd: 'none' },
        { attr: { 'stroke-dashoffset': 0 }, duration: 0.55, ease: 'power2.out', delay: i * gap, lazy: false,
          onComplete: () => { e.p.style.markerEnd = ''; e.p.removeAttribute('stroke-dasharray'); e.p.removeAttribute('stroke-dashoffset'); } });
    });
    fresh(hl.nodes, PREV.nodes).forEach((id, i) => {
      const n = F.nodes[id];
      // Arrive by decelerating from oversize; no spring, nothing grows from zero (the same measurements).
      // transformOrigin, not svgOrigin, and smoothOrigin off: svgOrigin computed against a getCTM that cannot
      // see the view group's CSS transform, and smoothOrigin kept its x/y compensation after the tween — either
      // way every lit node ended 3.5 px off its place for good.
      if (n) gsap.fromTo(n.g, { scale: 1.08 }, { scale: 1, duration: 0.45, ease: 'power2.out', delay: i * gap, transformOrigin: '50% 50%', smoothOrigin: false });
    });
  }
  PREV.scene = scene; PREV.nodes = hl.nodes; PREV.edges = hl.edges; PREV.fill = fill;
}

// Keep the given nodes centred in the frame.
function fit(cfg, nodes, whole) {
  const W = cfg.width || 640, H = cfg.height || 640, R = cfg.r || 48, pad = 30 + R;
  const xs = nodes.map((n) => n.x), ys = nodes.map((n) => n.y);
  const w = Math.max(...xs) - Math.min(...xs) + 2 * pad, h = Math.max(...ys) - Math.min(...ys) + 2 * pad + 40;
  const k = Math.min((W - 20) / w, (H - 20) / h, whole ? 1.12 : 1.25);
  const cx = (Math.max(...xs) + Math.min(...xs)) / 2, cy = (Math.max(...ys) + Math.min(...ys)) / 2 + 10;
  F.view.style.transform = `translate(${W / 2 - k * cx}px,${H / 2 - k * cy}px) scale(${k})`;
}

addEventListener('ve:beat', (e) => apply(e.detail.scene, e.detail.beat));
addEventListener('ve:leave', (e) => { if (!S.scenes[e.detail.scene]?.ghost) F.el.classList.remove('on', 'ghost'); });

// Captions: a full stop in Chinese, and the sentence's keywords in the accent colour.
const KW = new Map();
for (const sc of S.scenes) for (const x of list(sc.say)) KW.set(typeof x === 'string' ? x : x.text, (typeof x === 'string' ? [] : x.kw) || []);
new MutationObserver(() => {
  const c = document.querySelector('.ve-caption');
  if (!c || c.querySelector('b')) return;
  delete c.dataset.marked;
  const raw = c.textContent;
  if (/[.!?]$/.test(raw)) { c.textContent = raw.slice(0, -1) + '。'; return; }
  const words = KW.get(raw.slice(0, -1)) || [];
  if (c.dataset.marked === raw || !words.length) return;
  let html = esc(raw);
  for (const w of words) html = html.split(w).join(`<b>${esc(w)}</b>`);
  if (html === esc(raw)) return;
  c.dataset.marked = raw;
  c.innerHTML = html;
}).observe(document.body, { childList: true, subtree: true, characterData: true });
