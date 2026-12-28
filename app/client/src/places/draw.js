// The pen: outlines for houses, trees and small things. Lengths are units of a drawing that is 1344 wide. The street is at
// zero, and `up` counts from there.
import { COAL, paint } from './light.js';
import { ROUTES } from './signs.js';

export const WIDE = 1344, G = 440, HIGH = 474; // the street's place from the top, and the height of a drawing
export const P = { brick: '#b8472c', ox: '#8c3b30', brown: '#80503a', tan: '#e0b06a', lime: '#e3d3ab', cream: '#efe2c0', stone: '#dedccb', marble: '#f3f1e6', trim: '#f1e8d0', steel: '#2d6b55', wood: '#93613d', tar: '#454a46', glass: '#294044',
  crate: '#d98a2b', snow: '#f6fafa', orange: '#ee7b24', copper: '#7fae97', bronze: '#5d8471', path: '#d8cfb4', grass: '#7fa257', rock: '#8f9086', blue: '#3f6a80', red: '#cf4a34', yellow: '#e2b13c' };
const n = (value) => +value.toFixed(1);
/** A colour by its name in P, or by its number. */
export const c = (name, kind) => paint(P[name] ?? name, kind);
c('glass'); // the windows take it from the style sheet, also in a place that has no shop

export const rect = (x, up, w, h) => `M${n(x)} ${n(G - up - h)}h${n(w)}v${n(h)}h${n(-w)}z`;
/** A path through points. */
export const poly = (...points) => `M${points.map(([x, up]) => `${n(x)} ${n(G - up)}`).join('L')}Z`;
export const seg = (...points) => `M${points.map(([x, up]) => `${n(x)} ${n(G - up)}`).join('L')}`;
export const disc = (x, up, r) => `M${n(x - r)} ${n(G - up)}a${n(r)} ${n(r)} 0 1 1 ${n(2 * r)} 0a${n(r)} ${n(r)} 0 1 1 ${n(-2 * r)} 0z`;
export const fill = (d, color, edge = 1.3, kind) => `<path d="${d}" fill="${c(color, kind)}"${edge ? ` stroke="${COAL}" stroke-width="${edge}" stroke-linejoin="round"` : ''}/>`;
export const line = (d, wide = 1, color) => `<path d="${d}" fill="none" stroke="${color ? c(color) : COAL}" stroke-width="${wide}" stroke-linecap="round" stroke-linejoin="round"/>`;
export const raw = (d, color, edge = 0) => `<path d="${d}" fill="${color}"${edge ? ` stroke="${COAL}" stroke-width="${edge}"` : ''}/>`;
/** Something drawn around its own zero, put somewhere. */
export const at = (x, up, inner, k = 1, flip = 1) => `<g transform="translate(${n(x)} ${n(G - up)}) scale(${n(k * 100) / 100 * flip} ${n(k * 100) / 100})">${inner}</g>`;
export const words = (text, x, up, size, face = 'bold', color = '#f7f4e6') => `<text x="${n(x)}" y="${n(G - up)}" font-size="${size}" class="${face}" fill="${color}">${text}</text>`;

export function dice(seed) {
  let a = seed;
  return () => {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** How high the ground is at any x, on a slope that is given by a few points. */
export const slope = (points) => (x) => { const i = points.findIndex(([at2]) => at2 > x); if (i < 1) return points.at(i)[1]; const [[a, b], [e, f]] = [points[i - 1], points[i]], part = (x - a) / (e - a); return b + (f - b) * part * part * (3 - 2 * part); };

/** A sheet of paper: shapes in the order in which they are drawn, and the snow that can lie on them. */
export function sheet() {
  const all = [], white = [];
  return { add: (...shapes) => { all.push(...shapes); }, snow: (...shapes) => { white.push(...shapes); }, done: () => `${all.join('')}<g class="if" data-if="snow">${white.join('')}</g>` };
}

const chance = dice(11);
/** Snow that lies on an edge and hangs over it a little. */
export function cap(from, to, up, thick = 5) {
  const on = G - up, drips = Math.max(1, Math.round((to - from) / 17)), step = (to - from) / drips;
  let d = `M${n(from)} ${n(on + 1)}Q${n(from)} ${n(on - thick)} ${n(from + thick * 1.6)} ${n(on - thick)}H${n(to - thick * 1.6)}Q${n(to)} ${n(on - thick)} ${n(to)} ${n(on + 1)}`;
  for (let i = 0; i < drips; i++) d += `q${n(-step / 2)} ${n(thick * (0.5 + chance() * 1.1))} ${n(-step)} 0`;
  return fill(`${d}Z`, 'snow');
}
/** Snow along a slope. */
export const drift = (points, thick = 4) => line(seg(...points), thick, 'snow');

/** One window. Some of them are lit, and the page says which. */
export const pane = (x, up, w, h, kind = '') => `<path class="w ${kind}" d="${rect(x, up, w, h)}"/>`;

export function tank(s, x, up, w = 28, h = 46) {
  const legs = h * 0.36, cone = h * 0.22, body = h - legs - cone, left = x - w / 2, foot = up + legs;
  s.add(line(`${seg([left + 2, up], [left + 2, foot])}${seg([left + w - 2, up], [left + w - 2, foot])}${seg([left + 2, up], [left + w - 2, foot])}${seg([left + w - 2, up], [left + 2, foot])}`, 1.6),
    fill(rect(left, foot, w, body), 'wood'), line([1, 2, 3, 4, 5].map((i) => seg([left + (w * i) / 6, foot], [left + (w * i) / 6, foot + body])).join(''), 0.6),
    line([0.2, 0.5, 0.8].map((part) => seg([left, foot + body * part], [left + w, foot + body * part])).join(''), 1.4), fill(poly([left - 3, foot + body], [x, up + h], [left + w + 3, foot + body]), 'tar'));
  s.snow(fill(poly([left + 2, foot + body + 2], [x, up + h + 2], [left + w - 2, foot + body + 2]), 'snow'));
}

/** A block with rows of windows, as in the app. `foot` is the height of what it stands on. */
export function house(s, { x, w, floors, cols, storey = 37, shop = 40, foot = 0, wall, kind, margin = 8, parapet = 8, fat = 0.56, tall = 0.6, panes = 1, split = true, lintel, sill = 'trim', cornice, crown, courses, coolers = 0.35, tanks = [], shed, arch, columns, seed = 3 }) {
  const top = foot + shop + floors * storey + parapet, roll = dice(seed + x), cell = (w - 2 * margin) / cols, ww = cell * fat, hh = storey * tall, edge = kind ? 0.9 : 1.3;
  for (const [mid, wide, high] of tanks) tank(s, x + mid, top, wide, high);
  if (shed) s.add(fill(rect(x + shed[0], top, shed[1], shed[2]), 'tar', edge, kind));
  s.add(fill(rect(x, foot, w, top - foot), wall, edge, kind));
  let trims = '', sills = '', bars = '', drifts = '', glass = '', cool = '', lines = '';
  for (let floor = 0; floor < floors; floor++) {
    const low = foot + shop + floor * storey + storey * (0.9 - tall);
    if (courses && floor) lines += seg([x, foot + shop + floor * storey], [x + w, foot + shop + floor * storey]);
    for (let col = 0; col < cols; col++) {
      const wx = x + margin + cell * col + (cell - ww) / 2;
      if (columns && !columns(col, floor)) continue;
      if (arch) trims += `M${n(wx - 2.5)} ${n(G - low - hh)}a${n(ww / 2 + 2.5)} ${n(ww / 2 + 1)} 0 0 1 ${n(ww + 5)} 0z`; else trims += rect(wx - 2.5, low + hh, ww + 5, 3.5);
      sills += rect(wx - 2, low - 2.6, ww + 4, 2.6);
      drifts += rect(wx - 2, low - 0.8, ww + 4, 2.4);
      glass += pane(wx, low, ww, hh);
      if (split) bars += seg([wx, low + hh / 2], [wx + ww, low + hh / 2]);
      for (let i = 1; i < panes; i++) bars += seg([wx + (ww * i) / panes, low], [wx + (ww * i) / panes, low + hh]);
      if (roll() < coolers) { const cw = ww * 0.72, ch = hh * 0.34, cx = wx + (ww - cw) / 2; cool += rect(cx, low - 1.5, cw, ch); }
    }
  }
  if (lines) s.add(line(lines, 0.7));
  if (lintel) s.add(fill(trims, lintel, 0, kind));
  if (sill) s.add(fill(sills, sill, 0, kind));
  s.add(glass, bars && line(bars, kind ? 0.7 : 1));
  if (cool) s.add(`<g class="if" data-if="summer">${fill(cool, 'stone')}</g>`);
  if (cornice) {
    let teeth = '';
    for (let to = x + 4; to < x + w - 4; to += 11) teeth += rect(to, top - 12, 4, 5);
    s.add(fill(rect(x - 4, top - 7, w + 8, 9) + teeth + rect(x - 6, top + 1, w + 12, 4), cornice, edge, kind));
    s.snow(cap(x - 6, x + w + 6, top + 5));
  } else {
    s.add(fill(rect(x - 1.5, top - 3, w + 3, 5), crown ?? 'trim', edge, kind));
    s.snow(cap(x - 2, x + w + 2, top + 2, kind ? 3.5 : 5));
  }
  if (drifts) s.snow(fill(drifts, 'snow', 0));
  return top;
}

/** Iron balconies with ladders between them. */
export function escape(s, { left, right, floors, storey = 37, shop = 40, foot = 0, top }) {
  const wide = right - left, rail = storey * 0.24;
  let rails = '', bars = '', ladders = '';
  for (let floor = 0; floor < floors; floor++) {
    const up = foot + shop + floor * storey + storey * 0.26, count = Math.round(wide / 5.2);
    rails += seg([left, up], [right, up]) + seg([left, up + rail], [right, up + rail]);
    for (let i = 0; i <= count; i++) bars += seg([left + (wide * i) / count, up], [left + (wide * i) / count, up + rail]);
    if (floor < floors - 1) { const back = floor % 2, a = back ? right - 6 : left + 6, b = back ? left + wide * 0.38 : right - wide * 0.38, off = back ? -5 : 5; ladders += seg([a, up], [b, up + storey]) + seg([a + off, up], [b + off, up + storey]); }
    else ladders += seg([right - 5, up], [right - 5, top]) + seg([right - 10, up], [right - 10, top]);
  }
  s.add(line(rails, 2), line(bars, 0.8), line(ladders, 1.3));
}

/** Steps up to a front door. */
export function stoop(s, { x, w, h = 40, foot = 0, steps = 'trim', door = 'steel' }) {
  const y = (part) => foot + h * (1 - part); // counted from the top, as in the app
  s.add(fill(rect(x + w * 0.56, y(0.52), w * 0.3, h * 0.62), door), fill(rect(x + w * 0.6, y(0.3), w * 0.09, h * 0.3) + rect(x + w * 0.73, y(0.3), w * 0.09, h * 0.3), 'glass', 0),
    fill(rect(x + w * 0.52, y(-0.09), w * 0.38, h * 0.09), steps));
  for (let i = 0; i < 4; i++) s.add(fill(rect(x + w * (0.5 - 0.08 * i), foot, w * (0.42 + 0.08 * i), h * (0.48 - 0.12 * i)), steps));
  s.add(line(seg([x + w * 0.24, foot], [x + w * 0.24, foot + h * 0.32], [x + w * 0.5, y(0.2)], [x + w * 0.5, y(0.52)]), 1.8), pane(x + w * 0.1, foot + 4, w * 0.13, h * 0.46));
  s.snow(fill([0, 1, 2, 3].map((i) => rect(x + w * (0.5 - 0.08 * i), foot + h * (0.48 - 0.12 * i) - 1, w * (i ? 0.08 : 0.42), 2.5)).join(''), 'snow', 0));
}

const stripes = (x, up, w, h, size = 9) => {
  const count = Math.round(w / size), wide = w / count;
  return [0, 1].map((odd) => Array.from({ length: count }, (_, i) => (i % 2 === odd ? `M${n(x + wide * i)} ${n(G - up - h)}h${n(wide)}v${n(h)}a${n(wide / 2)} ${n(wide / 2)} 0 0 1 ${n(-wide)} 0Z` : '')).join(''));
};
/** A striped awning with a scalloped edge. */
export function awning(s, x, up, w, h, a, b = 'trim', size = 9) { const [even, odd] = stripes(x, up, w, h, size); s.add(fill(even, a), fill(odd, b)); }

/** A shop: its windows, an awning, and a word above. */
export function shop(s, { x, w, h = 40, foot = 0, frame = 'tar', board = 'steel', stripe, text, face = 'sign', size = 11, door = 1, tx = x + w / 2, crates, bays = Math.max(2, Math.round(w / 34)) }) {
  s.add(fill(rect(x + 2, foot, w - 4, h), frame));
  const bay = (w - 10) / bays, warm = [];
  for (let i = 0; i < bays; i++) {
    const left = x + 5 + bay * i, isDoor = i === door, d = rect(left + 2, foot + (isDoor ? 0 : h * 0.16), bay - 4, h * (isDoor ? 0.62 : 0.46));
    s.add(fill(d, 'glass')); warm.push(d);
    if (crates && !isDoor) for (let j = 0; j < 3; j++) s.add(fill(rect(left + 3 + (j * (bay - 6)) / 3, foot, (bay - 6) / 3 - 1, h * 0.2), ['crate', 'grass', 'red'][(i + j) % 3]));
  }
  s.add(`<g class="if lamps" data-if="open">${raw(warm.join(''), '#f7c873', 1.3)}</g>`);
  s.add(fill(rect(x, foot + h * 0.7, w, h * 0.3), board));
  if (stripe) awning(s, x - 1, foot + h * 0.56, w + 2, h * 0.16, stripe);
  if (text) s.add(words(text, tx, foot + h * 0.765, size, face));
  s.snow(cap(x - 1, x + w + 1, foot + h + 2.5, 2)); // above the words
}

/** An outline of leaves: arcs around an oval. */
export function crown(x, up, rx, ry, bumps = 11, seed = 1) {
  const roll = dice(seed), spots = Array.from({ length: bumps }, (_, i) => { const turn = ((i + (roll() - 0.5) * 0.45) / bumps) * Math.PI * 2, far = 0.92 + roll() * 0.14; return [x + Math.cos(turn) * rx * far, G - up - Math.sin(turn) * ry * far]; });
  let d = `M${n(spots[0][0])} ${n(spots[0][1])}`;
  for (let i = 1; i <= bumps; i++) { const [a, b] = spots[i - 1], [e, f] = spots[i % bumps], r = Math.hypot(e - a, f - b) * 0.58; d += `A${n(r)} ${n(r)} 0 0 0 ${n(e)} ${n(f)}`; }
  return `${d}Z`;
}

/** A tree that has a year: blossom or young leaves, a green crown, colours in October, bare in winter. */
export function tree(s, x, h, { kind = 'linden', seed = Math.round(x), wide = 0.4, foot = 0, trunk = 'tar', low = 0.3, ground = () => foot } = {}) {
  if (kind === 'pine') {
    const tier = (low2, high, half) => { const top = foot + h * high, y = foot + h * low2; return `M${n(x)} ${n(G - top)}L${n(x + half)} ${n(G - y)}q${n(-half * 0.2)} 4 ${n(-half * 0.4)} 0q${n(-half * 0.3)} 5 ${n(-half * 0.6)} 0q${n(-half * 0.3)} 5 ${n(-half * 0.6)} 0q${n(-half * 0.2)} 4 ${n(-half * 0.4)} 0Z`; };
    s.add(line(seg([x, foot], [x, foot + h * 0.2]), Math.max(2.4, h * 0.05), trunk));
    for (const [a, b2, half] of [[0.12, 0.5, wide], [0.32, 0.7, wide * 0.8], [0.52, 0.86, wide * 0.6], [0.7, 1, wide * 0.4]]) { s.add(fill(tier(a, b2, h * half), 'pine', 1.2, 'leaf')); s.snow(fill(tier(a + 0.17, b2, h * half * 0.5), 'snow', 0)); }
    return;
  }
  const roll = dice(seed), limbs = [], tips = [];
  const cx = x, cu = foot + h * 0.66, rx = h * wide, ry = h * 0.36;
  const grow = (px, up, long, turn, deep) => {
    let ex = px + Math.sin(turn) * long, eu = up + Math.cos(turn) * long;
    const out = deep > 1 ? Math.hypot((ex - cx) / rx, (eu - cu) / ry) / 0.88 : 1; // no twig sticks out of the leaves
    if (out > 1) { ex = cx + (ex - cx) / out; eu = cu + (eu - cu) / out; }
    (limbs[deep] ??= []).push(seg([px, up], [ex, eu]));
    if (deep > 3) { tips.push([ex, eu]); return; }
    for (const side of deep === 1 && roll() < 0.6 ? [-1, 0, 1] : [-1, 1]) grow(ex, eu, long * (0.66 + roll() * 0.14), turn * 0.8 + side * (0.36 + roll() * 0.22), deep + 1);
  };
  grow(x, foot, h * low, (roll() - 0.5) * 0.08, 0);
  const thick = Math.max(2.2, h * 0.045);
  s.add(limbs.map((d, i) => line(d.join(''), thick * 0.62 ** i, trunk)).join(''), fill(`M${n(x - thick * 1.1)} ${n(G - foot + thick / 2)}q${n(thick * 0.6)} ${n(-thick * 0.3)} ${n(thick * 0.65)} ${n(-thick * 2)}h${n(thick * 0.9)}q0 ${n(thick * 1.7)} ${n(thick * 0.65)} ${n(thick * 2)}z`, trunk, 0)); // it widens where it meets the ground
  s.snow(line(limbs.slice(1, 4).flat().join('').replace(/([\d.]+) ([\d.]+)/g, (_, a, b) => `${a} ${n(b - 1.4)}`), thick * 0.3, 'snow'));
  const big = Math.max(9, Math.round(h / 9));
  const marks = Array.from({ length: Math.round(h / 16) }, () => { const a = roll() * 6.28, r = roll() * 0.66, k = h / 90; return `M${n(cx + Math.cos(a) * rx * r - 5 * k)} ${n(G - cu - Math.sin(a) * ry * r)}q${n(5 * k)} ${n(-6 * k)} ${n(10 * k)} 0`; }).join('');
  const leaves = [fill(crown(cx, cu, rx, ry, big, seed), kind, 1.3, 'leaf'), `<path d="${crown(cx + rx * 0.16, cu - ry * 0.42, rx * 0.7, ry * 0.46, Math.round(big * 0.8), seed + 1)}" fill="${paint(kind, 'shade')}"/>`, line(marks, 1)].join('');
  s.add(`<g class="if" data-if="leaves">${leaves}</g>`);
  const leaf = (px, up, r) => `M${n(px - r)} ${n(G - up)}q${n(r)} ${n(-r * 1.5)} ${n(r * 2)} 0q${n(-r)} ${n(r * 1.5)} ${n(-r * 2)} 0Z`;
  s.add(`<g class="if" data-if="last">${fill(tips.filter((_, i) => i % 2).map(([a, b]) => leaf(a, b, 2.6 + h / 60)).join('') + Array.from({ length: 10 }, (_, i) => { const px = x + (i - 4.5) * h * 0.07 + roll() * 4; return leaf(px, ground(px) + 1 + roll() * 3, 3); }).join(''), kind, 0.9, 'leaf')}</g>`);
}

/** A row of trees far back. `up` is the ground: a height, or what slope() gives. */
export function woods(s, from, to, up, h, seed = 5, kind = 'maple') {
  const roll = dice(seed);
  const kinds = [].concat(kind), greens = [];
  let bare = '';
  const grow = (px, pu, long, turn, deep) => {
    const ex = px + Math.sin(turn) * long, eu = pu + Math.cos(turn) * long;
    bare += seg([px, pu], [ex, eu]);
    if (deep < 4) for (const side of [-1, 1]) grow(ex, eu, long * (0.66 + roll() * 0.14), turn * 0.8 + side * (0.34 + roll() * 0.2), deep + 1);
  };
  for (let x = from; x < to; x += h * (0.7 + roll() * 0.4)) {
    const tall = h * (0.75 + roll() * 0.4), r = h * (0.5 + roll() * 0.2);
    const foot = typeof up === 'function' ? up(x) : up;
    greens.push(fill(crown(x, foot + tall * 0.5, r, tall * 0.55, 10, seed + Math.round(x)), kinds[greens.length % kinds.length], 0.8, 'shade'));
    grow(x, foot, tall * 0.3, 0, 0);
  }
  s.add(`<g class="if" data-if="leaves">${greens.join('')}</g><g class="if" data-if="!leaves" opacity=".42">${line(bare, 1.5, 'wood')}</g>`);
}

/** A lamp post, as in the city's parks. */
export function lamp(s, x, foot = 0, h = 62) {
  s.add(fill(rect(x - 1.6, foot, 3.2, h - 12) + rect(x - 4, foot, 8, 7) + rect(x - 4.4, foot + h - 14, 8.8, 3), 'tar'), fill(`M${n(x - 5)} ${n(G - foot - h + 11)}Q${n(x - 6.4)} ${n(G - foot - h)} ${n(x)} ${n(G - foot - h - 3)}Q${n(x + 6.4)} ${n(G - foot - h)} ${n(x + 5)} ${n(G - foot - h + 11)}Z`, 'stone'),
    `<g class="lamps">${raw(disc(x, foot + h - 5, 15), '#fff3c433')}${raw(`M${n(x - 5)} ${n(G - foot - h + 11)}Q${n(x - 6.4)} ${n(G - foot - h)} ${n(x)} ${n(G - foot - h - 3)}Q${n(x + 6.4)} ${n(G - foot - h)} ${n(x + 5)} ${n(G - foot - h + 11)}Z`, '#fffbe8', 1.2)}</g>`);
}

export function bench(s, x, foot = 0, w = 44) {
  s.add(fill(rect(x, foot + 14, w, 3) + rect(x, foot + 9.5, w, 3), 'steel'), fill(rect(x - 1, foot + 7, w + 2, 2.6), 'steel'), line([0.08, 0.5, 0.92].map((part) => seg([x + w * part, foot], [x + w * part, foot + 17])).join(''), 1.8));
  s.snow(cap(x - 1, x + w + 1, foot + 17, 3));
}

/** The colours of the subway's lines, and which letters are dark: from the MTA's open data (data.ny.gov, MTA Colors), December 2026. */
const LINES = [['ACE', '#0062cf'], ['BDFM', '#eb6800'], ['G', '#799534'], ['JZ', '#8e5c33'], ['L', '#7c858c'], ['NQRW', '#f6bc26', COAL], ['123', '#d82233'], ['456', '#009952'], ['7', '#9a38a1']];
const thin = (value) => +value.toFixed(4);
/** The round sign of one line around zero, and with it the bare letter, which shows instead after mount(…, { letters: 'plain' }). */
export function roundel(route, r = 5.8, edge = 0) {
  const island = route === 'SIR', [, color, ink = '#ffffff'] = island ? ['', '#08179c'] : LINES.find(([routes]) => routes.includes(route)), tall = r * (island ? 0.67 : 1.06);
  const letter = (high, fill) => `<path d="${ROUTES[route]}" transform="scale(${thin(high / 100)})" fill="${fill}"/>`, rim = island ? 0.9 : edge;
  return `<g class="round"><circle r="${r}" fill="${color}"${rim ? ` stroke="${COAL}" stroke-width="${rim}"` : ''}/>${letter(tall, ink)}</g><g class="bare">${letter(tall + (island ? 2 : 0), edge ? COAL : '#f7f4e6')}</g>`;
}
/** What has to stay round. A wide screen shows the drawing wider than it is high, so this part is made as much narrower, around its own middle. */
export const even = (x, up, inner) => `<g transform="translate(${n(x)} ${n(G - up)})"><g class="even">${inner}</g></g>`;
/** Several in a row around a middle. */
export const bullets = (routes, x, up, r = 5.8, gap = r * 2 + 1) => even(x, up, routes.map((route, i) => `<g transform="translate(${n((i - (routes.length - 1) / 2) * gap)})">${roundel(route, r)}</g>`).join(''));
/** A station's black sign: its name, and the lines that stop there by day. `x` is the middle, `up` the lower edge. */
export function station(x, up, w, name, routes, { size = 11, r = 5.8, gap = r * 2 + 1 } = {}) {
  const room = 2.4, letters = size * 0.7, h = r * 2 + letters + room * 3 + 2.4; // the same room below the circles, above them, and above the name
  return raw(rect(x - w / 2, up, w, h), COAL, 1) + raw(rect(x - w / 2 + 0.6, up + h - 2.4, w - 1.2, 1.1), '#f7f4e6') + words(name, x, up + r * 2 + room * 2, size) + bullets(routes, x, up + r + room, r, gap);
}

/** The way down to the subway, with the station's sign between two lamps. */
export function subway(s, x, name, routes, { w = 58, size, r } = {}) {
  const lamps = [x, x + w].map((post) => disc(post, 56, 5)).join(''), bars = Math.round(w / 5.3);
  s.add(fill(rect(x, 0, w, 17), 'tar', 0), fill([0, 1, 2, 3].map((i) => rect(x + 3 + i * 9, 8.6 - i * 3.4, w - 6 - i * 9, 3.4)).join(''), 'stone', 0), line(Array.from({ length: bars }, (_, i) => seg([x + (w * (i + 0.5)) / bars, 0], [x + (w * (i + 0.5)) / bars, 17])).join(''), 1.6, 'steel'),
    fill(rect(x - 2, 15, w + 4, 4) + rect(x - 2, 0, w + 4, 3), 'steel'), fill([x, x + w].map((post) => rect(post - 2, 0, 4, 50) + rect(post - 4, 0, 8, 5)).join(''), 'steel'), fill(lamps, '#7fc49b'), `<g class="lamps">${raw(lamps, '#fffbe8', 1.3)}</g>`, station(x + w / 2, 20.5, w - 6, name, routes, { size, r }));
}

/** A round clock that shows the chosen hour. */
export const clock = (x, up, r) => even(x, up, `<circle r="${n(r)}" fill="${c('marble')}" stroke="${COAL}" stroke-width="1.4"/><circle class="lamps" r="${n(r)}" fill="#ffeeb3" stroke="${COAL}" stroke-width="1.4"/>${line(Array.from({ length: 12 }, (_, i) => { const a = (i * Math.PI) / 6; return `M${n(Math.sin(a) * r * 0.74)} ${n(-Math.cos(a) * r * 0.74)}L${n(Math.sin(a) * r * 0.86)} ${n(-Math.cos(a) * r * 0.86)}`; }).join(''), 0.9)}<path class="hh" d="M0 ${n(r * 0.1)}V${n(-r * 0.5)}" stroke="${COAL}" stroke-width="${n(r * 0.17)}" stroke-linecap="round"/><path class="mm" d="M0 ${n(r * 0.1)}V${n(-r * 0.74)}" stroke="${COAL}" stroke-width="${n(r * 0.11)}" stroke-linecap="round"/>`);

/** Columns in a row, each with a foot and a head. */
export function columns(s, { x, w, up, h, count, wide = 7, color = 'marble', order = 'corinthian', edge = 1, kind }) {
  let shafts = '', ends = '', flutes = '';
  for (let i = 0; i < count; i++) {
    const cx = x + (w * (i + 0.5)) / count, half = wide / 2;
    shafts += `M${n(cx - half)} ${n(G - up)}L${n(cx - half * 0.84)} ${n(G - up - h)}h${n(half * 1.68)}L${n(cx + half)} ${n(G - up)}Z`;
    flutes += seg([cx - half * 0.3, up + 3], [cx - half * 0.26, up + h - 4]) + seg([cx + half * 0.36, up + 3], [cx + half * 0.32, up + h - 4]);
    ends += rect(cx - half - 1, up, wide + 2, 2.4) + (order === 'doric' ? rect(cx - half - 1, up + h - 3, wide + 2, 3) : `M${n(cx - half * 0.84)} ${n(G - up - h + wide * 0.95)}Q${n(cx - half)} ${n(G - up - h + 2)} ${n(cx - half - 1.6)} ${n(G - up - h)}h${n(wide + 3.2)}Q${n(cx + half)} ${n(G - up - h + 2)} ${n(cx + half * 0.84)} ${n(G - up - h + wide * 0.95)}Z`);
  }
  s.add(fill(shafts, color, edge, kind), line(flutes, 0.5), fill(ends, color, edge * 0.8, kind));
}
/** The low gable of a temple. */
export function pediment(s, x, w, up, h, color = 'marble', inner) {
  const mid = x + w / 2;
  s.add(fill(poly([x - 5, up], [x - 5, up + 4], [mid, up + h + 4], [x + w + 5, up + 4], [x + w + 5, up]), color));
  s.add(fill(poly([x + 9, up + 4], [mid, up + h - 1.5], [x + w - 9, up + 4]), inner ?? color, 0.9));
  s.snow(fill(poly([x - 6, up + 4], [mid, up + h + 9], [x + w + 6, up + 4], [mid, up + h + 3.4]), 'snow', 1));
}
/** Steps as wide as a building. */
export const steps = (x, w, count, rise = 3, out = 3, color = 'stone') => fill(Array.from({ length: count }, (_, i) => rect(x - (count - i) * out, i * rise, w + 2 * (count - i) * out, rise)).join(''), color, 0.8);
