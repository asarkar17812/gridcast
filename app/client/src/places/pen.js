// The pen: lines, shapes and colours. Lengths are units of a drawing that is 1344 wide. The street is at
// zero, and `up` counts from there.
import { COAL, paint } from './light.js';

export const WIDE = 1344, G = 440, HIGH = 474; // the street's place from the top, and the height of a drawing
export const P = { brick: '#b8472c', ox: '#8c3b30', brown: '#80503a', tan: '#e0b06a', lime: '#e3d3ab', cream: '#efe2c0', stone: '#dedccb', marble: '#f3f1e6', trim: '#f1e8d0', steel: '#2d6b55', wood: '#93613d', tar: '#454a46', glass: '#294044',
  crate: '#d98a2b', snow: '#f6fafa', orange: '#ee7b24', copper: '#7fae97', bronze: '#5d8471', path: '#d8cfb4', grass: '#7fa257', rock: '#8f9086', blue: '#3f6a80', red: '#cf4a34', yellow: '#e2b13c' };
export const n = (value) => +value.toFixed(1);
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
