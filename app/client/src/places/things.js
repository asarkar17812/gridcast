// Small things that make a street: what the shops sell, who is at home, what stands on the roofs and along the curb.
// Everything stands or hangs on something. Things of one colour are one path, so that a full window costs the browser little.
import { LOOKS, only, put, stander, stay, turns } from './life.js';
import { COAL } from './light.js';
import { c, cap, dice, disc, fill, G, line, n, poly, raw, rect, seg } from './pen.js';

const dome = (x, up, w, h) => `M${n(x)} ${n(G - up)}a${n(w / 2)} ${n(h)} 0 0 1 ${n(w)} 0z`;
const bowl = (x, up, w, h) => `M${n(x)} ${n(G - up)}h${n(w)}a${n(w / 2)} ${n(h)} 0 0 1 ${n(-w)} 0z`;
const mix = (i, ...colors) => colors[i % colors.length];
/** Things of the same colour become one path. */
const grouped = (parts, edge) => { const all = {}; for (const [color, d] of parts) all[color] = (all[color] ?? '') + d; return Object.entries(all).map(([color, d]) => fill(d, color, edge)).join(''); };
/** A shadow, in any light. */
export const shadow = (d, part = 0.16) => (d ? `<path d="${d}" fill="#0b1a1c" opacity="${part}"/>` : '');

/** What a shop has in its window: how wide one of them is, and its parts. */
const GOODS = {
  bread: [9.4, (x, up, i) => [[mix(i, 'crate', 'wood'), dome(x, up, 8.6, 5.4)], ['tan', dome(x + 1.6, up + 5, 5.6, 3.6)]]],
  pizza: [14, (x, up) => [['stone', rect(x + 5.6, up, 1.4, 5) + rect(x + 3, up, 6.6, 1)], ['tan', rect(x, up + 5, 12.6, 1.8)], ['red', dome(x + 0.8, up + 6.8, 11, 1.8)]]],
  pies: [13, (x, up, i) => [['stone', rect(x + 4.8, up, 1.4, 4) + rect(x + 2.4, up, 6.2, 1) + rect(x, up + 4, 11, 1)], [mix(i, 'crate', 'ox', 'tan'), dome(x + 0.8, up + 5, 9.4, 4)]]],
  cups: [7.6, (x, up, i) => [[mix(i, 'marble', 'steel', 'red'), poly([x + 0.8, up], [x, up + 5.4], [x + 5, up + 5.4], [x + 4.2, up]) + rect(x + 4.6, up + 1.8, 1.6, 2.2)], ['wood', rect(x - 0.8, up + 5.4, 6.6, 0.9)]]],
  books: [3.1, (x, up, i) => [[mix(i * 3 + (i >> 2), 'red', 'cream', 'blue', 'yellow', 'steel', 'tan'), rect(x, up, 3, 7 + ((i * 7) % 5))]]],
  records: [9.6, (x, up, i) => [['tar', disc(x + 4.4, up + 4.4, 4.4)], [mix(i, 'red', 'yellow', 'copper'), disc(x + 4.4, up + 4.4, 1.6)]]],
  shoes: [11, (x, up, i) => [[mix(i, 'red', 'marble', 'blue', 'yellow'), `M${n(x)} ${n(G - up)}v-5h3.4q1 2.4 4.6 2.8q1.8 .4 1.6 2.2z`]]],
  bottles: [4.8, (x, up, i) => [[mix(i, 'steel', 'wood', 'crate', 'copper'), `M${n(x)} ${n(G - up)}v-5.6q0 -1.6 1.1 -2.2v-3h1.4v3q1.1 .6 1.1 2.2v5.6z`]]],
  phones: [6.6, (x, up, i) => [['tar', rect(x, up, 4.8, 8.4)], [mix(i, '#8fc4cf', '#e58fa0', 'yellow'), rect(x + 0.8, up + 1.6, 3.2, 5.6)]]],
  jewels: [10, (x, up) => [['ox', `M${n(x)} ${n(G - up)}q.4 -5 2.6 -5.6v-3h3v3q2.2 .6 2.6 5.6z`], ['yellow', `M${n(x + 2)} ${n(G - up - 5)}q2.1 5 4.2 0q-.4 6.6 -2.1 6.6t-2.1 -6.6z`]]],
  flowers: [8, (x, up, i) => [['brick', poly([x + 1.2, up], [x + 0.6, up + 3.4], [x + 6, up + 3.4], [x + 5.4, up])], ['grass', dome(x, up + 3.4, 6.6, 3.6)], [mix(i, '#e58fa0', 'yellow', 'marble', '#b79ad0'), disc(x + 1.6, up + 6.6, 1.7) + disc(x + 5, up + 6.4, 1.7) + disc(x + 3.3, up + 8.4, 1.7)]]],
  fish: [14, (x, up, i) => [['marble', poly([x - 0.8, up], [x + 0.6, up + 3.6], [x + 13, up + 3.6], [x + 13.6, up])], [mix(i, 'blue', '#c98f86', 'copper'), `M${n(x + 1)} ${n(G - up - 5)}q3.8 -4.4 8 0l2.8 -2.2v4.6l-2.8 -2.4q-4.2 4 -8 0z`]]],
  steamers: [11.4, (x, up, i) => [['tan', [0, 1, 2].slice(i % 2).map((row) => rect(x, up + (row - (i % 2)) * 3, 10, 3)).join('')], ['crate', dome(x + 0.6, up + (3 - (i % 2)) * 3, 8.8, 2.2)]]],
  cloth: [4.6, (x, up, i) => [[mix(i, 'red', 'yellow', 'blue', '#e58fa0', 'steel', 'cream'), `M${n(x)} ${n(G - up)}v${n(-7.4 - ((i * 5) % 3))}a1.9 1.7 0 0 1 3.8 0v${n(7.4 + ((i * 5) % 3))}z`]]],
  bags: [10, (x, up, i) => [[mix(i, 'tan', 'red', 'steel', 'yellow'), `M${n(x)} ${n(G - up)}l.7 -5.8h1.1q.2 -3.8 2.5 -3.8t2.5 3.8h1.1l.7 5.8zM${n(x + 2.8)} ${n(G - up - 5.8)}h3q-.2 -2.4 -1.5 -2.4t-1.5 2.4z`]]],
  trains: [17, (x, up, i) => [[mix(i, 'red', 'steel'), rect(x, up + 1.8, 9, 5) + rect(x + 9, up + 1.8, 6, 3.4) + rect(x + 11.6, up + 5.2, 1.8, 2.4)], ['tar', disc(x + 2.4, up + 1.4, 1.4) + disc(x + 6.6, up + 1.4, 1.4) + disc(x + 12, up + 1.4, 1.4)]]],
  teapots: [12, (x, up, i) => [[mix(i, 'copper', 'marble', 'brick'), `M${n(x + 2.2)} ${n(G - up)}q-2.4 -6.6 3 -7v-1.2h1.4v1.2q3.4 .4 3.6 3l1.6 -1.6v2.4q-.8 2.4 -3 3.2zM${n(x + 2)} ${n(G - up - 1.6)}q-2.6 -.4 -1.4 -3.4l1.2 .4q-.6 1.6 .6 2z`]]],
  bowls: [11.6, (x, up, i) => [['stone', rect(x + 3, up, 4, 1.2)], [mix(i, 'marble', 'red', 'blue'), bowl(x, up + 5, 10, 4)], ['tan', dome(x + 1, up + 5, 8, 1.8)]]],
  shells: [9, (x, up, i) => [[mix(i, 'marble', '#e58fa0', 'tan'), `M${n(x + 3)} ${n(G - up)}L${n(x)} ${n(G - up - 4.6)}q1 -2 2 -1q.8 -1.8 2 -.4q1.2 -1.4 2 .4q1 -1 2 1L${n(x + 5)} ${n(G - up)}z`]]],
  fruit: [5.2, (x, up, i) => [[mix(i >> 1, 'crate', 'red', 'grass', 'yellow'), disc(x + 2.4, up + 2.4, 2.4) + (i % 2 ? disc(x - 0.2, up + 6.4, 2.4) : '')]]],
  chairs: [22, (x, up) => [['stone', rect(x + 7, up, 6, 1.2) + rect(x + 9.2, up, 1.6, 4)], ['ox', rect(x + 4, up + 4, 11, 2.4) + rect(x + 3, up + 5.4, 2.6, 7)]]],
  boxes: [8.6, (x, up, i) => [[mix(i * 2 + 1, 'cream', 'red', 'steel', 'tan'), rect(x, up, 7.6, 4 + ((i * 5) % 4))]]],
  lamps: [13, (x, up, i) => [['stone', rect(x + 4.6, up, 1.2, 5) + rect(x + 2.6, up, 5.2, 1)], [mix(i, 'yellow', 'red', 'copper'), poly([x + 0.6, up + 5], [x + 3, up + 10], [x + 7.4, up + 10], [x + 9.8, up + 5])]]],
};
export const goods = (kind, x, up, w) => {
  const [step, one] = GOODS[kind], count = Math.max(1, Math.floor(w / step)), from = x + (w - count * step) / 2 + step * 0.06;
  return grouped(Array.from({ length: count }, (_, i) => one(from + i * step, up, i)).flat(), 0.7);
};

/** The people behind the windows: blinds, curtains, a box of flowers, a plant, a cat, somebody who looks out. Those are dark, so they show when the light is on. */
export function lived(panes, roll) {
  let recess = '', cloth = '', dark = '', green = '', bloom = '', box = '';
  for (const [x, up, w, h] of panes) {
    const what = roll(), high = up + h, mid = x + w * (0.34 + roll() * 0.32);
    recess += rect(x, high - h * 0.1, w, h * 0.1);
    if (what < 0.26) { const long = h * (0.2 + roll() * 0.4); cloth += rect(x, high - long, w, long); } else if (what < 0.44) {
      for (const [side, way] of [[x, 1], [x + w, -1]]) cloth += `M${n(side)} ${n(G - high)}h${n(way * w * 0.4)}q${n(-way * w * 0.05)} ${n(h * 0.6)} ${n(-way * w * 0.4)} ${n(h * 0.8)}z`;
    } else if (what < 0.52) dark += rect(mid - 1.7, up, 3.4, h * 0.16) + dome(mid - 3.4, up + h * 0.16, 6.8, h * 0.4); // a plant
    else if (what < 0.57 && w > 7) dark += `M${n(mid - 3)} ${n(G - up)}q-.6 -5 1.4 -6.4l-.2 -3.4l1.5 1.3h1.2l1.5 -1.3l-.2 3.4q2 1.6 1.2 6.4z`; // a cat
    else if (what < 0.64 && w > 6) dark += disc(mid, up + h * 0.56, h * 0.13) + dome(mid - h * 0.21, up, h * 0.42, h * 0.4); // somebody
    else if (what < 0.7) dark += rect(mid - 0.4, up + h * 0.66, 0.8, h * 0.34) + dome(mid - 2.8, up + h * 0.52, 5.6, h * 0.16); // a lamp that hangs from the ceiling
    else if (what > 0.95 && w > 7) { box += rect(x - 1, up - 2.6, w + 2, 4); green += dome(x, up + 1.4, w * 0.56, 2.8) + dome(x + w * 0.44, up + 1.4, w * 0.56, 3.2); bloom += [0.18, 0.5, 0.82].map((part, i) => disc(x + w * part, up + 3 + (i % 2), 1.3)).join(''); }
  }
  return { inside: `${cloth && `<g opacity=".42">${fill(cloth, 'trim', 0)}</g>`}${shadow(dark, 0.62)}${shadow(recess, 0.45)}`,
    outside: box && only('warm', '', fill(green, 'grass', 0.7) + fill(bloom, '#e58fa0', 0.6) + fill(box, 'wood', 0.8), 'g') };
}

/** Short marks that say brick, in groups of three. */
export function bricks(x, foot, w, h, roll) {
  let d = '';
  for (let i = Math.round((w * h) / 900); i > 0; i--) { const left = x + 4 + roll() * (w - 20), up = foot + 6 + roll() * (h - 14); d += `M${n(left)} ${n(G - up)}h4.6m2 0h4.6m-8 3.4h4.6`; }
  return `<path d="${d}" fill="none" stroke="#0b1a1c" stroke-width=".9" opacity=".3"/>`;
}

/* ---------- on the roofs ---------- */

/** What stands on a roof: its left side and the height of the roof. */
const ROOF = {
  hatch: (x, up) => fill(poly([x, up], [x, up + 17], [x + 24, up + 12], [x + 24, up]), 'brown') + fill(rect(x + 6, up, 8, 11), 'tar', 0.8) + line(seg([x - 2, up + 18.6], [x + 26, up + 12.8]), 2.2),
  vents: (x, up) => fill([0, 9, 17].map((dx, i) => rect(x + dx, up, 3, 8 + (i % 2) * 4) + rect(x + dx - 1.4, up + 8 + (i % 2) * 4, 5.8, 2.6)).join(''), 'stone', 1),
  chimney: (x, up) => fill(rect(x, up, 13, 16), 'ox') + fill(rect(x - 1.4, up + 14, 15.8, 3), 'trim', 1) + fill(rect(x + 1.6, up + 17, 3.6, 5) + rect(x + 7.8, up + 17, 3.6, 5), 'brick', 1),
  dish: (x, up) => line(seg([x + 6, up], [x + 6, up + 9]) + seg([x + 2, up], [x + 6, up + 5], [x + 10, up]), 1.6) + `<g transform="translate(${n(x + 6)} ${n(G - up - 12)}) rotate(-38)">${fill(`M-8 ${0}a8 5.4 0 0 0 16 0z`, 'stone', 1)}${line('M0 0V-6', 1.2)}</g>`,
  aerial: (x, up) => line(seg([x + 8, up], [x + 8, up + 25]) + [[25, 8], [21, 6.4], [17, 5]].map(([high, half]) => seg([x + 8 - half, up + high], [x + 8 + half, up + high])).join(''), 1.4),
  cooler: (x, up) => fill(rect(x, up + 2, 27, 13) + rect(x + 2, up, 3, 2) + rect(x + 22, up, 3, 2), 'stone', 1.1) + fill(disc(x + 8.4, up + 8.6, 4.4) + disc(x + 19, up + 8.6, 4.4), 'tar', 0.8) + line([8.4, 19].map((dx) => `M${n(x + dx - 3)} ${n(G - up - 8.6)}h6M${n(x + dx)} ${n(G - up - 11.6)}v6`).join(''), 0.8, 'stone'),
  solar: (x, up) => line([0, 20, 40].map((dx) => seg([x + dx + 3, up], [x + dx + 3, up + 6]) + seg([x + dx + 17, up], [x + dx + 17, up + 6])).join(''), 1.5) + fill([0, 20, 40].map((dx) => poly([x + dx, up + 3], [x + dx + 3, up + 14], [x + dx + 21, up + 14], [x + dx + 18, up + 3])).join(''), '#2f5674', 1.1) + line([0, 20, 40].map((dx) => seg([x + dx + 1.5, up + 8.5], [x + dx + 19.5, up + 8.5]) + seg([x + dx + 6, up + 3], [x + dx + 9, up + 14]) + seg([x + dx + 12, up + 3], [x + dx + 15, up + 14])).join(''), 0.7, '#8fc4cf'),
  garden: (x, up) => fill(rect(x, up, 15, 6) + rect(x + 34, up, 15, 6), 'wood', 1) + `<g class="if" data-if="leaves">${fill(dome(x - 1, up + 6, 9, 8) + dome(x + 6, up + 6, 10, 6) + dome(x + 33, up + 6, 9, 6) + dome(x + 39, up + 6, 11, 9), 'linden', 1, 'leaf')}</g>` + line(seg([x + 3, up], [x + 3, up + 23]) + seg([x + 46, up], [x + 46, up + 23]) + `M${n(x + 3)} ${n(G - up - 23)}q21.5 13 43 0`, 1.1)
    + (() => { const bulbs = [0.14, 0.32, 0.5, 0.68, 0.86].map((part) => disc(x + 3 + 43 * part, up + 23 - 26 * part * (1 - part) - 1.8, 1.7)).join(''); return raw(bulbs, '#e9d9a0', 0.6) + `<g class="lamps">${raw(bulbs, '#ffe07a', 0.6)}</g>`; })(),
  washing: (x, up) => line(seg([x, up], [x, up + 20]) + seg([x + 46, up], [x + 46, up + 20]) + `M${n(x)} ${n(G - up - 19)}q23 4 46 0`, 1.3)
    + only('dry !dark', '', grouped([['marble', `M${n(x + 6)} ${n(G - up - 18)}l9 .8v11h-9z`], ['red', `M${n(x + 19)} ${n(G - up - 17.2)}h8l2 3.4l-2 1v6.4h-8v-6.4l-2 -1z`], ['blue', `M${n(x + 33)} ${n(G - up - 17.4)}l7 -.5l.6 11h-2.6l-1.2 -7l-1.2 7h-2.6z`]], 1), 'g'),
  coop: (x, up) => fill(rect(x, up, 30, 16), 'wood') + fill(poly([x - 2, up + 16], [x + 4, up + 22], [x + 32, up + 18], [x + 32, up + 16]), 'tar') + fill([4, 13, 22].map((dx) => `M${n(x + dx)} ${n(G - up - 5)}v-4a2.4 2.4 0 0 1 4.8 0v4z`).join(''), 'glass', 0.8) + line(seg([x + 2, up + 4.4], [x + 28, up + 4.4]), 1.2),
};
/** What drifts of snow lie on it: from, to and height. */
const WHITE = { hatch: [-1, 25, 15.5], cooler: [0, 27, 15], coop: [0, 31, 19.5], chimney: [-1, 14, 17] };
export function roof(s, kind, x, up) { s.add(ROOF[kind](x, up)); if (WHITE[kind]) { const [from, to, high] = WHITE[kind]; s.snow(cap(x + from, x + to, up + high, 2.4)); } }

/* ---------- along the curb ---------- */

const wheel = (x) => `M${n(x - 6.8)} ${n(G - 7.4)}a6.8 6.8 0 1 1 13.6 0a6.8 6.8 0 1 1 -13.6 0`;
const CURB = {
  hydrant: (x) => fill(rect(x - 3.4, 1.8, 6.8, 9) + rect(x - 5.6, 5.4, 11.2, 3.2), 'tar', 1) + fill(rect(x - 4.8, 0, 9.6, 2) + rect(x - 4.2, 10.4, 8.4, 1.6) + dome(x - 3.2, 12, 6.4, 3.6), 'stone', 1),
  mailbox: (x) => fill(rect(x - 6.6, 0, 2.6, 4) + rect(x + 4, 0, 2.6, 4), 'tar', 0.9) + fill(`M${n(x - 7.6)} ${n(G - 3)}V${n(G - 17)}a7.6 6.4 0 0 1 15.2 0V${n(G - 3)}z`, '#2f5f93') + line(seg([x - 5, 16.6], [x + 5, 16.6]) + seg([x - 7.6, 6], [x + 7.6, 6]), 1),
  basket: (x) => fill(poly([x - 5, 0], [x - 6.8, 15], [x + 6.8, 15], [x + 5, 0]), 'steel') + line([-3.4, 0, 3.4].map((dx) => seg([x + dx, 0], [x + dx * 1.3, 15])).join('') + seg([x - 6, 8], [x + 6, 8]), 0.8) + line(seg([x - 7.4, 15], [x + 7.4, 15]), 2.2),
  papers: (x) => fill([0, 11.4, 22.8].map((dx) => rect(x + dx + 1, 0, 1.8, 4) + rect(x + dx + 7.2, 0, 1.8, 4)).join(''), 'tar', 0.7) + ['red', 'yellow', 'blue'].map((color, i) => fill(rect(x + i * 11.4, 3.4, 10, 13), color, 1.1)).join('') + fill([0, 11.4, 22.8].map((dx) => rect(x + dx + 1.8, 9, 6.4, 5)).join(''), 'marble', 0.7),
  bike: (x, color = 'red') => line(`M${n(x - 6)} ${G}v-13a6 5 0 0 1 12 0v13`, 2.6, 'stone') + line(wheel(x - 11) + wheel(x + 11), 1.7) + line(`M${n(x - 11)} ${n(G - 7.4)}L${n(x - 5.6)} ${n(G - 16)}H${n(x + 6.4)}L${n(x - 0.6)} ${n(G - 7.4)}ZM${n(x - 0.6)} ${n(G - 7.4)}L${n(x - 6.2)} ${n(G - 18)}M${n(x + 11)} ${n(G - 7.4)}L${n(x + 6)} ${n(G - 19)}`, 2, color) + line(`M${n(x - 9)} ${n(G - 18.4)}h5.4M${n(x + 5)} ${n(G - 19.2)}l4.6 -1`, 2.2),
  planter: (x, color = 'stone') => fill(poly([x - 9, 0], [x - 10.4, 9], [x + 10.4, 9], [x + 9, 0]), color) + fill(dome(x - 9.6, 9, 10, 8) + dome(x - 0.6, 9, 10, 7) + dome(x - 5.4, 9, 10.8, 11), 'pine', 1, 'leaf') + only('warm', '', fill([[-6, 13], [0, 17], [5.6, 13]].map(([dx, up]) => disc(x + dx, up, 1.7)).join(''), '#e58fa0', 0.7), 'g'),
  viewer: (x) => fill(rect(x - 1.8, 0, 3.6, 17) + rect(x - 5, 0, 10, 3), 'stone', 1) + fill(`M${n(x - 7)} ${n(G - 21)}q0 -6.6 7 -6.6t7 6.6q0 5 -7 5t-7 -5z`, 'steel', 1.1) + fill(disc(x - 3, 21.6, 2.2) + disc(x + 3, 21.6, 2.2), 'tar', 0.8),
  bollard: (x) => fill(rect(x - 3.4, 0, 6.8, 8) + rect(x - 5, 7.4, 10, 3.4), 'tar', 1),
  kiosk: (x) => fill(rect(x - 5.4, 0, 10.8, 47), 'stone') + fill(rect(x - 3.9, 13, 7.8, 31), '#4f93a6', 0.9) + `<g class="lamps">${raw(rect(x - 3.9, 13, 7.8, 31), '#9fd8e4', 0.9)}</g>` + line(seg([x - 2, 33], [x + 2, 33]) + seg([x - 2, 29.6], [x + 1, 29.6]) + seg([x - 2, 26.2], [x + 2, 26.2]), 1.1),
  pole: (x) => fill(rect(x - 6.6, 12, 13.2, 27) + rect(x - 6.6, 39, 13.2, 1), 'marble') + fill(dome(x - 5, 39, 10, 5) + rect(x - 7.6, 9, 15.2, 3.4), 'stone', 1) + fill([0, 1, 2].map((i) => poly([x - 6.6, 14 + i * 9], [x + 6.6, 20 + i * 9], [x + 6.6, 24.4 + i * 9 > 39 ? 39 : 24.4 + i * 9], [x - 6.6, 18.4 + i * 9])).join(''), 'red', 0),
};
/** Where snow lies on them: from, to and height. */
const SNOWY = { mailbox: [-6, 6, 22.6], papers: [0, 33, 16.4], basket: [-6, 6, 15], hydrant: [-3, 3, 14.6], kiosk: [-5.6, 5.6, 47], planter: [-8, 8, 16] };
/** Things on the sidewalk: [kind, x, …]. */
export function curb(s, ...all) {
  for (const [kind, x, ...more] of all) { s.add(CURB[kind](x, ...more)); if (SNOWY[kind]) { const [from, to, up] = SNOWY[kind]; s.snow(cap(x + from, x + to, up, 2.4)); } }
}

/** The light for people on foot: a white walker and an orange hand take turns. */
export const signal = (x, up = 0) => put(x, up, turns((stop) => `<path d="M-1.4 0V-58H1.4V0Z" fill="#39443f" stroke="${COAL}" stroke-width="1"/><path d="M-6 -58V-72H6V-58Z" fill="${COAL}" stroke="${COAL}" stroke-width="1.6"/>${stop
  ? '<path d="M-2.8 -60.4v-5h1.1v-3.6h1.1v-.8h1.1v.8h1.1v3l1.2 -.9v4.2l-1.6 2.3z" fill="#ff8a2a"/>' : '<circle cx=".4" cy="-69.4" r="1.2" fill="#fff"/><path d="M.2 -67.6L-.2 -64.4L-2.2 -60.6M0 -64.4L2.2 -60.6M-2.4 -65L.2 -67L2.4 -65" fill="none" stroke="#fff" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"/>'}`, 14000, 1));

/** The orange and white pipe over an open steam main. In the cold its steam can be seen from far away. */
export const stack = (x, up = 0) => put(x, up, `${[0, 1.5, 3].map((wait, i) => `<div class="steam" style="animation-duration:4.5s;animation-delay:-${wait}s;--rise:-46px;--wide:1.9"><svg class="own" width="1" height="1"><path d="M${-4 + i} -34q-5 -1 -4 -5.4q1 -4.4 5.6 -3.6q2 -4 6 -2q3.6 2 1.8 5.6q3 3.4 -1.4 5.4z" fill="#f7f4e6" opacity=".72"/></svg></div>`).join('')}<svg class="own" width="1" height="1">${[0, 1, 2, 3].map((i) => `<path d="M-5.4 ${-i * 8.6}h10.8v-8.6h-10.8z" fill="${i % 2 ? '#f1e8d0' : '#ee7b24'}" stroke="${COAL}" stroke-width="1.1"/>`).join('')}<path d="M-8 0h16v-3h-16z" fill="#39443f" stroke="${COAL}" stroke-width="1"/></svg>`);

/* ---------- people with something to do ---------- */

const GUITAR = `<path d="M3.4 -15.4L15.4 -21.4" stroke="${COAL}" stroke-width="2.6" stroke-linecap="round"/><path d="M-4.4 -9.4Q-6.6 -13.6 -2.4 -15Q-.2 -16 .8 -17.2Q3.6 -18.8 5 -15.8Q6 -13 3.4 -11.8Q2.2 -11 1.8 -9.4Q-1.4 -5.6 -4.4 -9.4Z" fill="${c('crate', 'body')}" stroke="${COAL}" stroke-width="1.1"/><circle cx="1" cy="-13" r="1.5" fill="${COAL}"/>`;
/** Somebody with a guitar. The open case lies on the ground. */
export const busker = (who) => {
  const play = (coat) => turns((down) => stander(LOOKS[who], { coat, arm: 'M0.4 -18.4L7 -15L11.4 -19' }) + GUITAR + `<path d="M-1 -18.2L-3.4 -14.6L${down ? '1.4 -11.4' : '1 -14'}" fill="none" stroke="${COAL}" stroke-width="3.9" stroke-linecap="round" stroke-linejoin="round"/><path d="M-1 -18.2L-3.4 -14.6L${down ? '1.4 -11.4' : '1 -14'}" fill="none" stroke="${c(coat ? LOOKS[who].top : LOOKS[who].skin, 'body')}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>`, 420);
  return stay(`<path d="M13 0L15 -4H35L37 0Z" fill="${c('ox')}" stroke="${COAL}" stroke-width="1.1"/><path d="M16 -4L18 -10H34L35 -4Z" fill="${c('tar')}" stroke="${COAL}" stroke-width="1.1"/><path d="M20 -1.6h2M25 -2h2M30 -1.4h2" stroke="${c('yellow')}" stroke-width="1.6" stroke-linecap="round"/>`) + only('warm', '', play(false)) + only('cold', '', play(true));
};
/** Somebody who paints what is behind the railing. */
export const painter = (who) => {
  const at = (coat) => stay(stander(LOOKS[who], { coat, arm: 'M0.4 -18.4L5 -17L10 -20' }));
  return stay(`<path d="M12 0L17 -30M24 0L18 -30M18 -12L20 0" fill="none" stroke="${COAL}" stroke-width="1.8" stroke-linecap="round"/><path d="M10.4 -28.4L24.6 -26.6L23.6 -14.4L9.4 -16.2Z" fill="${c('marble', 'body')}" stroke="${COAL}" stroke-width="1.1"/><path d="M10 -18.8L23.7 -17.1L23.5 -14.6L9.5 -16.3Z" fill="${c('blue', 'body')}"/><path d="M11.4 -18.7v-3.4h2v3.6zM14.8 -18.3v-6h2v6.2zM18.2 -17.8v-4h2.2v4.2z" fill="${c('ox', 'body')}"/>`) + only('warm', '', at(false)) + only('cold', '', at(true));
};

/* ---------- by the water and in the grass ---------- */

/** Reeds, green in summer and straw in winter. */
export function reeds(s, x, up, count = 7, h = 18, seed = 3) {
  let stems = '', heads = '';
  for (let i = 0; i < count; i++) { const px = x + i * 3.4, high = h * (0.66 + (((i * 7 + seed) % 5) / 5) * 0.5), lean = ((i * 5 + seed) % 7) - 3; stems += `M${n(px)} ${n(G - up)}q${n(lean * 0.2)} ${n(-high * 0.6)} ${n(lean)} ${n(-high)}`; if ((i + seed) % 3 === 0) heads += `M${n(px + lean)} ${n(G - up - high)}v-5.4`; }
  s.add(`<g class="if" data-if="leaves">${line(stems, 2, 'steel')}</g><g class="if" data-if="!leaves">${line(stems, 1.6, 'tan')}</g>`, line(heads, 3.2, 'brown'));
}
/** Flowers in the grass, while it is warm. `up` is a height or what slope() gives. */
export function meadow(s, from, to, up, colors = ['marble', 'yellow', '#e58fa0'], seed = 4) {
  const roll = dice(seed), all = {}; let stems = '';
  for (let x = from; x < to; x += 9 + roll() * 16) { const foot = (typeof up === 'function' ? up(x) : up) - 2 - roll() * 9, high = 4 + roll() * 3, color = colors[Math.floor(roll() * colors.length)]; stems += seg([x, foot], [x, foot + high]); all[color] = (all[color] ?? '') + disc(x, foot + high + 1, 1.7); }
  s.add(only('warm', '', line(stems, 1, 'pine') + Object.entries(all).map(([color, d]) => fill(d, color, 0.6)).join(''), 'g'));
}
/** Lights of the houses on the water at night: from, to, lowest and highest. */
export function gleam(from, to, low, high, count, seed = 9) {
  const roll = dice(seed);
  return `<g class="lamps"><path d="${Array.from({ length: count }, () => `M${n(from + roll() * (to - from))} ${n(G - low - roll() * (high - low))}h${n(4 + roll() * 9)}`).join('')}" stroke="#ffd977" stroke-width="2" stroke-linecap="round" opacity=".6"/></g>`;
}
