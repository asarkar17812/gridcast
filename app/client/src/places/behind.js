// What stands behind the street, in the haze: a row of low houses, then towers, then towers farther away, each paler than the
// one before. A whole row is a few long paths, so that it costs the browser no more than one house in front.
import { at, c, dice, disc, fill, G, line, poly, rect, seg } from './draw.js';
import { only } from './life.js';

// A tower is its outline, its parts with windows, [left, width, from, up to], and its top if that is lit in the evening.
const block = (parts, more = '', top = '') => ({ d: parts.map(([x, w, from, up]) => rect(x, from, w, up - from)).join('') + more + top, parts, top });
const needle = (x, from, up, wide = 2.4) => poly([x - wide / 2, from], [x - 0.5, up], [x + 0.5, up], [x + wide / 2, from]);
const barrel = (x, up, k = 1) => [-8, -0.8, 6.4].map((dx) => rect(x + dx * k, up, 1.6 * k, 9 * k)).join('') + rect(x - 9 * k, up + 8 * k, 18 * k, 14 * k) + poly([x - 10.5 * k, up + 21 * k], [x, up + 29 * k], [x + 10.5 * k, up + 21 * k]);

/** Roofs as they are all over the city. x is the left side, h the height of the walls. */
const ROOFS = {
  plain: (x, w, h) => block([[x, w, 0, h]], rect(x + w * 0.22, h, w * 0.34, 7)),
  mast: (x, w, h) => block([[x, w, 0, h]], rect(x + w * 0.3, h, w * 0.4, 8) + needle(x + w * 0.5, h + 8, h + 38)),
  tank: (x, w, h) => block([[x, w, 0, h]], barrel(x + w * 0.34, h, 0.72) + rect(x + w * 0.66, h, w * 0.2, 6)),
  steps: (x, w, h) => block([[x, w, 0, h * 0.72], [x + w * 0.14, w * 0.72, h * 0.72, h * 0.89], [x + w * 0.29, w * 0.42, h * 0.89, h]], rect(x + w * 0.42, h, w * 0.16, 6)),
  peak: (x, w, h) => block([[x, w, 0, h * 0.76], [x + w * 0.16, w * 0.68, h * 0.76, h * 0.92]], poly([x + w * 0.2, h * 0.92], [x + w * 0.42, h * 1.06], [x + w * 0.58, h * 1.06], [x + w * 0.8, h * 0.92]) + needle(x + w * 0.5, h * 1.06, h * 1.06 + 14)),
  slant: (x, w, h) => block([[x, w, 0, h - w * 0.45]], poly([x, h - w * 0.45], [x, h], [x + w, h - w * 0.45])),
};
const OFTEN = ['steps', 'plain', 'tank', 'plain', 'mast', 'steps', 'peak', 'plain', 'tank', 'slant'];

/** Towers that people know. x is the middle, h the very top. */
const KNOWN = {
  empire: (x, h) => { const k = h / 326, part = (w, from, up) => [x - (w * k) / 2, w * k, from * k, up * k]; return block([part(98, 0, 92), part(76, 92, 134), part(56, 134, 226)], needle(x, 278 * k, h, 5 * k), rect(x - 21 * k, 226 * k, 42 * k, 13 * k) + rect(x - 15 * k, 239 * k, 30 * k, 9 * k) + poly([x - 9 * k, 248 * k], [x - 6 * k, 280 * k], [x + 6 * k, 280 * k], [x + 9 * k, 248 * k])); },
  chrysler: (x, h) => { const k = h / 300, y = (up) => G - up * k; return block([[x - 34 * k, 68 * k, 0, 96 * k], [x - 26 * k, 52 * k, 96 * k, 140 * k], [x - 19 * k, 38 * k, 140 * k, 208 * k]], `M${x - 19 * k} ${y(207)}Q${x - 18 * k} ${y(232)} ${x - 9 * k} ${y(244)}Q${x - 3 * k} ${y(254)} ${x} ${y(300)}Q${x + 3 * k} ${y(254)} ${x + 9 * k} ${y(244)}Q${x + 18 * k} ${y(232)} ${x + 19 * k} ${y(207)}Z`, [[15, 209], [11.5, 221], [7.5, 233]].map(([half, up]) => `M${x - half * k} ${y(up)}Q${x} ${y(up + half * 1.7)} ${x + half * k} ${y(up)}h${-3.4 * k}Q${x} ${y(up + half * 1.1)} ${x - (half - 3.4) * k} ${y(up)}Z`).join('')); },
  vanderbilt: (x, h) => { const k = h / 310; return { d: poly([x - 32 * k, 0], [x - 27 * k, 196 * k], [x - 14 * k, 204 * k], [x - 13 * k, 226 * k], [x - 4 * k, 232 * k], [x - 3 * k, 262 * k], [x + 6 * k, 254 * k], [x + 7 * k, 236 * k], [x + 17 * k, 230 * k], [x + 18 * k, 212 * k], [x + 27 * k, 205 * k], [x + 32 * k, 0]) + needle(x, 256 * k, h, 3), parts: [[x - 26 * k, 52 * k, 0, 190 * k]] }; },
  citi: (x, h) => { const w = h * 0.2; return block([[x - w / 2, w, 0, h * 0.83]], poly([x - w / 2, h * 0.82], [x + w * 0.36, h], [x + w / 2, h], [x + w / 2, h * 0.82])); },
  yorker: (x, h) => { const k = h / 200; return block([[x - 44 * k, 88 * k, 0, 120 * k], [x - 34 * k, 68 * k, 120 * k, 148 * k], [x - 24 * k, 48 * k, 148 * k, 172 * k], [x - 15 * k, 30 * k, 172 * k, 190 * k]], rect(x - 8 * k, 190 * k, 16 * k, 10 * k)); },
  yards: (x, h) => ({ d: poly([x - 30, 0], [x - 25, h * 0.86], [x + 6, h], [x + 24, h * 0.9], [x + 30, 0]) + poly([x + 20, h * 0.8], [x + 44, h * 0.8], [x + 24, h * 0.73]), parts: [[x - 24, 47, 0, h * 0.84]] }),
  trade: (x, h) => { const k = h / 334; return { d: poly([x - 30 * k, 0], [x - 30 * k, 66 * k], [x - 16 * k, 288 * k], [x + 16 * k, 288 * k], [x + 30 * k, 66 * k], [x + 30 * k, 0]) + needle(x, 288 * k, h, 5 * k) + rect(x - 8 * k, 288 * k, 16 * k, 3), parts: [[x - 15 * k, 30 * k, 60 * k, 278 * k]] }; },
  woolworth: (x, h) => { const k = h / 240, small = (dx) => poly([x + dx * k - 3 * k, 186 * k], [x + dx * k, 204 * k], [x + dx * k + 3 * k, 186 * k]); return block([[x - 34 * k, 68 * k, 0, 112 * k], [x - 18 * k, 36 * k, 112 * k, 186 * k]], small(-15) + small(15) + needle(x, 218 * k, h, 5 * k), poly([x - 13 * k, 186 * k], [x - 5 * k, 220 * k], [x + 5 * k, 220 * k], [x + 13 * k, 186 * k])); },
  pine: (x, h) => { const k = h / 300; return block([[x - 28 * k, 56 * k, 0, 150 * k], [x - 20 * k, 40 * k, 150 * k, 206 * k], [x - 13 * k, 26 * k, 206 * k, 240 * k]], needle(x, 262 * k, h, 5 * k), rect(x - 8 * k, 240 * k, 16 * k, 14 * k) + rect(x - 5 * k, 254 * k, 10 * k, 10 * k)); },
  spruce: (x, h) => { const w = h * 0.15, y = (up) => G - up, side = (from, way) => Array.from({ length: 6 }, (_, i) => `q${(i % 2 ? 4 : -4)} ${(-way * h) / 12} 0 ${(-way * h) / 6}`).join(''); return { d: `M${x - w / 2} ${y(0)}${side(0, 1)}H${x + w * 0.2}V${y(h * 0.93)}H${x + w / 2}V${y(0)}Z`, parts: [[x - w / 2 + 3, w - 5, 0, h * 0.91]] }; },
  leonard: (x, h) => { const w = h * 0.16, l = x - w / 2; return { d: rect(l, 0, w, h * 0.72) + [[-4, 0.9], [5, 0.94], [-2, 0.8], [7, 0.86], [2, 0.7], [9, 0.6], [6, 0.4]].map(([dx, part], i) => rect(l + dx, h * (0.72 + i * 0.04), w * part, h * 0.042)).join(''), parts: [[l, w, 0, h * 0.7]] }; },
  municipal: (x, h) => { const k = h / 220; return block([[x - 52 * k, 104 * k, 0, 124 * k], [x - 17 * k, 34 * k, 124 * k, 156 * k]], rect(x - 13 * k, 156 * k, 26 * k, 14 * k) + poly([x - 6 * k, 194 * k], [x, 204 * k], [x + 6 * k, 194 * k]) + needle(x, 200 * k, h, 4 * k) + [-46, 46].map((dx) => rect(x + dx * k - 4 * k, 124 * k, 8 * k, 12 * k)).join(''), rect(x - 10 * k, 170 * k, 20 * k, 13 * k) + rect(x - 6 * k, 183 * k, 12 * k, 11 * k)); },
  metlife: (x, h) => { const k = h / 240; return { ...block([[x - 19 * k, 38 * k, 0, 176 * k]], rect(x - 21 * k, 174 * k, 42 * k, 5 * k) + rect(x - 17 * k, 179 * k, 34 * k, 10 * k) + poly([x - 18 * k, 189 * k], [x - 5 * k, 220 * k], [x + 5 * k, 220 * k], [x + 18 * k, 189 * k]) + needle(x, 228 * k, h, 6 * k), rect(x - 4 * k, 220 * k, 8 * k, 9 * k)), face: [x, 150 * k, 11 * k] }; },
  zeckendorf: (x, h) => block([[x - 58, 34, 0, h * 0.86], [x - 17, 34, 0, h * 0.8], [x + 24, 34, 0, h * 0.86]], [-41, 0, 41].map((dx) => poly([x + dx - 17, h * (dx ? 0.86 : 0.8)], [x + dx, h * (dx ? 1 : 0.94)], [x + dx + 17, h * (dx ? 0.86 : 0.8)])).join('') + rect(x - 62, 0, 124, h * 0.34)),
  savings: (x, h) => { const k = h / 256; return { ...block([[x - 27 * k, 54 * k, 0, 150 * k], [x - 18 * k, 36 * k, 150 * k, 204 * k]], rect(x - 11 * k, 204 * k, 22 * k, 12 * k) + needle(x, 234 * k, h, 4 * k), `M${x - 13 * k} ${G - 216 * k}Q${x - 12 * k} ${G - 234 * k} ${x} ${G - 236 * k}Q${x + 12 * k} ${G - 234 * k} ${x + 13 * k} ${G - 216 * k}Z`), face: [x, 186 * k, 10 * k] }; },
  park432: (x, h) => block([[x - 9, 18, 0, h]]),
  steinway: (x, h) => block([[x - 7, 14, 0, h * 0.7]], [[0.7, 11], [0.77, 8.4], [0.84, 6], [0.91, 3.6], [0.97, 1.6]].map(([part, w]) => rect(x - 7, h * part - 1, w, h * 0.08)).join('')),
  central: (x, h) => block([[x - 13, 26, 0, h * 0.8], [x - 10, 23, h * 0.8, h * 0.96]], rect(x - 7, h * 0.96, 17, h * 0.04)),
  crane: (x, h) => ({ d: [-11, 9].map((dx) => rect(x + dx, 0, 2.4, h * 0.7)).join('') + rect(x - 11, h * 0.44, 22, 3) + rect(x - 36, h * 0.68, 62, 3.4) + rect(x + 14, h * 0.7, 9, 7) + poly([x - 5, h * 0.7], [x - 0.4, h], [x + 1.6, h], [x + 6, h * 0.7], [x + 4, h * 0.7], [x + 0.6, h * 0.94], [x - 3, h * 0.7]) + poly([x - 30, h * 0.7], [x, h * 0.99], [x, h * 0.96], [x - 27, h * 0.7]), parts: [] }),
  highbridge: (x, h) => ({ d: poly([x - 11, 0], [x - 8, h * 0.66], [x + 8, h * 0.66], [x + 11, 0]) + rect(x - 10, h * 0.66, 20, 4) + rect(x - 7.5, h * 0.66, 15, h * 0.13) + poly([x - 10, h * 0.79], [x, h * 0.97], [x + 10, h * 0.79]) + needle(x, h * 0.95, h, 2), parts: [] }),
};

/**
 * A row of towers. Each is [left, width, height, roof], or [a known tower, middle, height]. `low` is where the houses in front end:
 * no windows below it. A row that is `farther` away is paler still, and its windows can't be seen.
 */
export function towers(list, { farther = false, low = 60 } = {}) {
  let walls = '', dots = '', bands = '', faces = '', late = '', evening = '', tops = '';
  for (const item of list) {
    const known = typeof item[0] === 'string', roll = dice(Math.round(known ? item[1] * 7 : item[0] * 3 + item[1]));
    const tower = known ? KNOWN[item[0]](item[1], item[2]) : ROOFS[item[3] ?? OFTEN[Math.floor(roll() * OFTEN.length)]](item[0], item[1], item[2]);
    walls += tower.d; tops += tower.top ?? '';
    if (farther) continue;
    const glassy = !known && roll() < 0.3;
    for (const [x, w, from, up] of tower.parts) {
      const foot = Math.max(from, low), cols = Math.floor((w - 5) / 8.5), step = (w - 5) / cols, rows = Math.floor((up - foot - 5) / 11);
      if (cols < 1 || rows < 1) continue;
      for (let i = 0; i < (glassy ? rows : cols); i++) if (glassy) bands += seg([x + 4, up - 8 - i * 11], [x + w - 4, up - 8 - i * 11]); else dots += seg([x + 2.5 + step * (i + 0.5), up - 6], [x + 2.5 + step * (i + 0.5), up - 6 - rows * 11 + 5]);
      for (let i = 0; i < cols; i++) for (let j = 0; j < rows; j++) { const chance = roll(); if (chance < 0.12) { const lamp = rect(x + 2.5 + step * (i + 0.5) - 1.8, up - 6 - j * 11 - 5, 3.6, 5); if (chance < 0.035) late += lamp; else evening += lamp; } }
    }
    if (tower.face) faces += disc(...tower.face);
  }
  const lamps = (d, color = 'far-lit') => (d ? `<path d="${d}" fill="var(--${color})"/>` : '');
  const crowns = tops && `<g class="lamps">${only('', '17-23,0-0', lamps(tops, farther ? 'farther-top' : 'far-top'), 'g')}</g>`; // the city turns them off late at night
  if (farther) return `<path d="${walls}" fill="var(--farther)"/>${crowns}`;
  const marks = (d, more) => (d ? `<path d="${d}" fill="none" stroke="var(--far-mark)" ${more}/>` : '');
  return `<path d="${walls}" fill="var(--far)"/>${marks(dots, 'stroke-width="3.4" stroke-dasharray="5 6"')}${marks(bands, 'stroke-width="3.2"')}${faces ? `<path d="${faces}" fill="var(--far-mark)"/>` : ''}<g class="lamps">${lamps(late)}${only('', '17-23', lamps(evening), 'g')}</g>${crowns}`;
}

const WALLS = ['brick', 'tan', 'stone', 'ox', 'cream', 'brown', 'lime'];
/** A row of low houses between the towers and the street, half in the haze. */
export function backs(s, from, to, seed, { low = 84, high = 128 } = {}) {
  const roll = dice(seed), walls = {};
  let caps = '', glass = '', lamps = '', roofs = '', white = '', last = '';
  for (let x = from; x < to - 20;) {
    const w = Math.min(to - x, 40 + roll() * 36), h = low + roll() * (high - low), cols = Math.max(2, Math.round((w - 8) / 13)), step = (w - 8) / cols, storey = 19 + roll() * 4;
    let wall = last; while (wall === last) wall = WALLS[Math.floor(roll() * WALLS.length)]; last = wall;
    walls[wall] = (walls[wall] ?? '') + rect(x, 0, w, h);
    caps += rect(x - 1.5, h - 4, w + 3, 5); white += rect(x - 1.5, h + 0.6, w + 3, 3);
    const roof = roll();
    if (roof < 0.24) roofs += barrel(x + w * 0.4, h + 1, 0.9); else if (roof < 0.6) roofs += rect(x + w * 0.2, h + 1, 6, 9) + rect(x + w * 0.2 - 1, h + 9, 8, 2.4); else if (roof < 0.8) roofs += rect(x + w * 0.5, h + 1, w * 0.3, 11);
    for (let up = h - storey; up > 30; up -= storey) for (let i = 0; i < cols; i++) { const pane = rect(x + 4 + step * (i + 0.5) - 3, up, 6, storey * 0.56); glass += pane; if (roll() < 0.07) lamps += pane; }
    x += w;
  }
  s.add(roofs && fill(roofs, 'wood', 0.7, 'haze'), ...Object.entries(walls).map(([wall, d]) => fill(d, wall, 0.8, 'haze')), fill(glass, 'glass', 0, 'haze'), `<g class="lamps">${fill(lamps, '#ffcb2e', 0, 'haze')}</g>`, fill(caps, 'trim', 0.7, 'haze'));
  s.snow(fill(white, 'snow', 0, 'haze'));
}

/** A suspension bridge far away: the middles of its two towers, how high they are and where its road hangs. */
export function span(left, right, h, road, { farther = true, wide = 10, out = 150 } = {}) {
  const tone = farther ? 'var(--farther)' : 'var(--far)', cable = (a, b, dip) => `M${a} ${G - h}Q${(a + b) / 2} ${G - dip} ${b} ${G - h}`;
  const tower = (x) => rect(x - wide / 2, 0, wide * 0.3, h) + rect(x + wide * 0.2, 0, wide * 0.3, h) + rect(x - wide / 2, h - 4, wide, 6) + rect(x - wide / 2, h * 0.72, wide, 3) + rect(x - wide / 2, road + (h - road) * 0.3, wide, 3);
  const low = road + 5, ropes = Array.from({ length: Math.floor((right - left) / 12) }, (_, i) => { const p = (i + 1) / (Math.floor((right - left) / 12) + 1); return seg([left + (right - left) * p, road], [left + (right - left) * p, h - 4 * p * (1 - p) * (h - low)]); }).join('');
  return `<path d="${tower(left)}${tower(right)}${rect(left - out, road - 3, right - left + 2 * out, 4)}" fill="${tone}"/><path d="${cable(left, right, 2 * low - h)}M${left} ${G - h}Q${left - out * 0.5} ${G - road - (h - road) * 0.32} ${left - out} ${G - road}M${right} ${G - h}Q${right + out * 0.5} ${G - road - (h - road) * 0.32} ${right + out} ${G - road}" fill="none" stroke="${tone}" stroke-width="2"/><path d="${ropes}" stroke="${tone}" stroke-width=".8"/>`;
}
