// Canal Street at Lafayette Street: an iron front from 1857, a tall tower of golden brick, and the shops of Chinatown.
import { at, awning, c, cap, columns, disc, drift, escape, fill, G, house, lamp, line, pane, poly, raw, rect, seg, sheet, shop, subway, words } from '../draw.js';
import { backs, towers } from '../behind.js';
import { beasts, bolts, go, layer, LOOKS, only, put, stander, stay, steam, turns, walker, weather } from '../life.js';
import { curb, roof, shadow, signal } from '../things.js';
import { COAL, paint } from '../light.js';
import { CAKES, FORTUNE, NOODLES, TEA } from '../signs.js';

/** Fifteen floors from 1915: stone below, golden brick, white Gothic terra cotta on top. */
function tower(s, x) {
  const w = 136, a = 48, b = a + 9 * 15.4, top = b + 44, bay = (left, count, wide, up, h) => Array.from({ length: count }, (_, i) => pane(left + i * (wide + 2.6), up, wide, h)).join('');
  const arch = `M${x + 30.5} ${G - b + 13}Q${x + 34} ${G - b + 2.6} ${x + 68.5} ${G - b + 2.4}Q${x + 103} ${G - b + 2.6} ${x + 106.5} ${G - b + 13}`; // from pillar to pillar, under the cornice
  s.add(fill(rect(x, 0, w, a), 'stone'), fill(rect(x, a, w, b - a), '#d9a552'), fill(rect(x, b, w, 44), 'marble'));
  s.add(fill([0, 28, 104, 131].map((dx) => rect(x + dx, a - 4, 5, b - a + 4)).join(''), '#c9913f', 0.9), fill([1, 28.6, 104.6, 131].map((dx) => poly([x + dx - 1.4, a - 10], [x + dx - 1.4, a + 3], [x + dx + 2, a + 10], [x + dx + 5.4, a + 3], [x + dx + 5.4, a - 10])).join(''), 'marble', 0.9));
  for (let f = 0; f < 9; f++) { const up = a + 4 + f * 15.4; s.add(bay(x + 7.6, 2, 8, up, 9.6), bay(x + 37.4, 5, 10, up, 9.6), bay(x + 111.6, 2, 8, up, 9.6)); }
  s.add(`<path d="${arch}" fill="none" stroke="${COAL}" stroke-width="5.4"/><path d="${arch}" fill="none" stroke="${c('marble')}" stroke-width="3"/>`, fill(rect(x + 26.5, b - 17, 8, 4.5) + rect(x + 102.5, b - 17, 8, 4.5), 'marble', 0.9));
  s.add(fill(rect(x - 3, b - 1, w + 6, 4.4), 'trim', 0.9)); for (let f = 0; f < 3; f++) { const up = b + 6 + f * 12.4; s.add(bay(x + 7.6, 2, 8, up, 8), bay(x + 37.4, 5, 10, up, 8), bay(x + 111.6, 2, 8, up, 8)); }
  s.add(fill(`M${x - 3} ${G - top}h${w + 6}v-1h-6v-5h-18l-11 -9l-11 9h-15v5h-20v-5h-15l-11 -9l-11 9h-18v5h-6Z`, 'marble', 1));
  s.add(Array.from({ length: 4 }, (_, i) => fill(`M${x + 9 + i * 31} ${G - 4}V${G - 30}Q${x + 9 + i * 31} ${G - 40} ${x + 21.6 + i * 31} ${G - 43}Q${x + 34 + i * 31} ${G - 40} ${x + 34 + i * 31} ${G - 30}V${G - 4}Z`, 'glass') + `<g class="lamps">${raw(`M${x + 9 + i * 31} ${G - 4}V${G - 30}Q${x + 9 + i * 31} ${G - 40} ${x + 21.6 + i * 31} ${G - 43}Q${x + 34 + i * 31} ${G - 40} ${x + 34 + i * 31} ${G - 30}V${G - 4}Z`, '#f7c873', 1.2)}</g>` + line(seg([x + 21.6 + i * 31, 4], [x + 21.6 + i * 31, 42]) + seg([x + 9 + i * 31, 29], [x + 34 + i * 31, 29]), 0.9)).join(''));
  // a violet flag, and a few people who are always up late
  s.add(line(seg([x + 104, 65], [x + 126, 81]), 1.8), fill(`M${x + 106} ${G - 66.5}l17 -12.4v20l-17 12.4Z`, '#6b3fa0', 1), only('dark', '22-4', raw([[37.4, 3], [62.6, 5], [87.8, 2], [50, 7], [111.6, 6], [7.6, 4]].map(([dx, f]) => rect(x + dx, a + 4 + f * 15.4, dx < 30 || dx > 105 ? 8 : 10, 9.6)).join(''), '#ffcb2e', 1), 'g'));
  s.snow(...[5, 80].map((dx) => drift([[x + dx, top + 7], [x + dx + 16, top + 7], [x + dx + 27, top + 16], [x + dx + 38, top + 7], [x + dx + 51, top + 7]], 3)), cap(x - 3, x + w + 3, b + 3, 2.4));
}

/** Numbers 254 to 260: cast iron, with a column between any two of its round-headed windows. */
function iron(s, x) {
  const w = 226, bays = 9, cell = (w - 12) / bays, shopHigh = 42, storey = 30;
  s.add(fill(rect(x, 0, w, shopHigh + 5 * storey), 'cream'));
  for (let f = 0; f < 4; f++) {
    const up = shopHigh + f * (storey + 3.4);
    s.add(fill(rect(x - 2, up - 1.6, w + 4, 4.4), 'trim', 0.9));
    for (let i = 0; i < bays; i++) { const wx = x + 6 + i * cell + 5, ww = cell - 10, r = ww / 2; s.add(`<path d="M${wx - 2} ${G - up - 19}a${r + 2} ${r + 2} 0 0 1 ${ww + 4} 0Z" fill="${c('trim')}" stroke="${COAL}" stroke-width=".8"/><path class="w" d="M${wx} ${G - up - 4}V${G - up - 19}a${r} ${r} 0 0 1 ${ww} 0V${G - up - 4}Z"/>`, line(seg([wx, up + 14], [wx + ww, up + 14]), 0.9)); }
    columns(s, { x: x + 6 - cell / 2, w: w - 12 + cell, up: up + 3, h: 19, count: bays + 1, wide: 4.4, color: 'marble', edge: 0.8 });
  }
  const top = shopHigh + 4 * (storey + 3.4);
  s.add(fill(rect(x - 3, top - 1, w + 6, 6), 'trim'), fill(Array.from({ length: 21 }, (_, i) => rect(x + 2 + i * 10.7, top + 4, 4, 6)).join(''), 'trim', 0.8), fill(rect(x - 6, top + 9, w + 12, 5), 'trim'), shadow(rect(x + w - 5, shopHigh, 5, top - shopHigh) + rect(x, top - 7, w, 6)));
  roof(s, 'hatch', x + 26, top + 14); roof(s, 'cooler', x + 128, top + 14); roof(s, 'vents', x + 184, top + 14);
  s.snow(cap(x - 6, x + w + 6, top + 14, 5));
}

/** A small house in Chinatown with open galleries and roofs like a pagoda's. */
function pagoda(s, x, w) {
  const roof = (mid, up, half, high, color = 'steel') => { s.add(fill(`M${mid - half} ${G - up - 3}Q${mid - half * 0.7} ${G - up} ${mid - half * 0.55} ${G - up - high * 0.5}L${mid - half * 0.36} ${G - up - high}H${mid + half * 0.36}L${mid + half * 0.55} ${G - up - high * 0.5}Q${mid + half * 0.7} ${G - up} ${mid + half} ${G - up - 3}L${mid + half - 1} ${G - up + 1}Q${mid} ${G - up + 5} ${mid - half + 1} ${G - up + 1}Z`, color), line([-0.3, -0.1, 0.1, 0.3].map((p) => seg([mid + half * p * 1.5, up + 1], [mid + half * p, up + high - 1])).join(''), 0.7)); s.snow(fill(`M${mid - half * 0.62} ${G - up - high * 0.42}L${mid - half * 0.38} ${G - up - high - 2}H${mid + half * 0.38}L${mid + half * 0.62} ${G - up - high * 0.42}q${-half * 0.3} 4 ${-half * 0.62} 0t${-half * 0.62} 0Z`, 'snow')); };
  s.add(fill(rect(x, 0, w, 124), 'tan'));
  for (const up of [46, 88]) {
    s.add(fill(rect(x + 10, up, w - 20, 30), 'glass'), line(rect(x + 10, up, w - 20, 30), 1), Array.from({ length: 5 }, (_, i) => pane(x + 15 + (i * (w - 26)) / 5, up + 3, (w - 26) / 5 - 5, 20)).join(''), line(seg([x + 10, up + 11], [x + w - 10, up + 11]) + Array.from({ length: 21 }, (_, i) => seg([x + 10 + (i * (w - 20)) / 20, up], [x + 10 + (i * (w - 20)) / 20, up + 11])).join(''), 1.2, 'red'));
    s.add(fill([0, 1, 2, 3].map((i) => rect(x + 9 + (i * (w - 22)) / 3, up, 4, 30)).join(''), 'red', 0.9));
  }
  roof(x + w / 2, 78, w / 2 + 8, 9); roof(x + w / 2, 124, w / 2 + 12, 17);
  s.add(fill(rect(x + w / 2 - 21, 140, 42, 26), 'tan'), Array.from({ length: 3 }, (_, i) => pane(x + w / 2 - 16 + i * 11.4, 145, 8, 15)).join('')); roof(x + w / 2, 165, 34, 17); s.add(line(seg([x + w / 2, 182], [x + w / 2, 194]), 1.8), fill(disc(x + w / 2, 194, 2.6), 'yellow', 0.9));
}

/** A sign that hangs from an iron bar, read from top to bottom. */
const hanging = (x, up, marks, color, k = 0.2) => { const size = 100 * k, h = marks.length * size + 6, w = size + 6; return line(seg([x - 1, up + h + 6], [x + w + 1, up + h + 6]) + seg([x + 4, up + h + 6], [x + 4, up + h]) + seg([x + w - 4, up + h + 6], [x + w - 4, up + h]), 1.8) + fill(rect(x, up, w, h), color, 1.4) + marks.map((mark, i) => `<g transform="translate(${x + w / 2} ${G - up - h + 3 + size * (i + 0.5)}) scale(${k * 0.94})"><path d="${mark}" fill="#fff6d8"/></g>`).join('') + `<g class="lamps" opacity=".9">${line(rect(x - 1.6, up - 1.6, w + 3.2, h + 3.2), 1.2, '#ffcb2e')}</g>`; };
const lantern = (x, up, r = 6.4) => fill(`M${x - r} ${G - up}a${r} ${r * 0.86} 0 1 1 ${2 * r} 0a${r} ${r * 0.86} 0 1 1 ${-2 * r} 0Z`, 'red', 1) + line(`M${x - r * 0.45} ${G - up - r * 0.76}q${-r * 0.4} ${r * 0.76} 0 ${r * 1.52}M${x + r * 0.45} ${G - up - r * 0.76}q${r * 0.4} ${r * 0.76} 0 ${r * 1.52}`, 0.6) + fill(rect(x - 2.6, up + r * 0.8, 5.2, 1.8) + rect(x - 2.6, up - r * 0.8 - 1.8, 5.2, 1.8), 'yellow', 0.7) + line(seg([x, up - r * 0.8 - 1.8], [x, up - r * 0.8 - 7]), 1, 'yellow') + line(seg([x, up + r * 0.8 + 1.8], [x, up + 9]), 0.9);

/** A table on the sidewalk, with an umbrella: bags, scarves, hats. */
const stall = (color, goods) => `<path d="M0 -12V-50" stroke="${COAL}" stroke-width="1.8"/><path d="M-26 -13H26V-10H-26Z" fill="${c('wood')}" stroke="${COAL}" stroke-width="1.1"/><path d="M-22 -10V0M22 -10V0" stroke="${COAL}" stroke-width="1.8"/>${goods}<path d="M-30 -44Q-22 -57 0 -58Q22 -57 30 -44Z" fill="${c(color)}" stroke="${COAL}" stroke-width="1.2" stroke-linejoin="round"/><path d="M-11 -44Q-9 -56 0 -58Q9 -56 11 -44Z" fill="${c('trim')}" stroke="${COAL}" stroke-width="1"/>`;
const bags = ['red', 'blue', 'yellow', 'steel', 'ox'].map((color, i) => `<path d="M${-22 + i * 9.4} -13v-6.6h7.4v6.6zM${-20.6 + i * 9.4} -19.6q2.3 -4.6 4.6 0" fill="${c(color)}" stroke="${COAL}" stroke-width=".9"/>`).join('');
const fruit = ['#cf4a34', '#e8a23c', '#93b85a', '#e2b13c'].map((color, i) => `<path d="M${-23 + i * 12} -13q0 -6 5 -6.4q5.4 .4 5.4 6.4z" fill="${paint(color, 'wall')}" stroke="${COAL}" stroke-width=".9"/>`).join('');
/** Boxes on a hand truck. */
const truck = `<path d="M8.6 -15.4L15 -1.6H25" fill="none" stroke="${COAL}" stroke-width="1.7"/><circle cx="15" cy="-2.6" r="2.6" fill="${c('tar')}" stroke="${COAL}"/>${[0, 1, 2].map((i) => `<path d="M${14.4 - i * 3} ${-4 - i * 8.4}h11.6v-8h-11.6z" fill="${c(i === 1 ? 'crate' : 'tan')}" stroke="${COAL}" stroke-width="1"/>`).join('')}`;

/** The lion that dances in the streets at the Lunar New Year. Two people carry it. */
const lion = (pose) => { const hop = pose ? -3 : 0, leg = (x, lean) => `<path d="M${x} -12L${x + lean} -1.4" stroke="${COAL}" stroke-width="5.6" stroke-linecap="round"/><path d="M${x} -12L${x + lean} -1.4" stroke="${paint(P2.gold, 'body')}" stroke-width="3.4" stroke-linecap="round"/>`; const b = (color) => paint(color, 'body');
  return leg(-22, pose ? -3 : 2) + leg(-15, pose ? 3 : -2) + leg(9, pose ? 4 : -1) + leg(16, pose ? -1 : 4)
    + `<g transform="translate(0 ${hop})"><path d="M-30 -14Q-34 -30 -18 -32Q-4 -36 8 -31L10 -11Q4 -7 -1 -11Q-6 -7 -11 -11Q-16 -7 -21 -11Q-26 -8 -30 -14Z" fill="${b(P2.red)}" stroke="${COAL}" stroke-width="1.3" stroke-linejoin="round"/><path d="M-27 -22Q-10 -28 8 -23M-29 -16Q-10 -21 9 -16" fill="none" stroke="${b(P2.gold)}" stroke-width="2.4"/><path d="M-30 -20q-9 -4 -7 -13q5 1 9 6z" fill="${b(P2.gold)}" stroke="${COAL}" stroke-width="1"/>
    <g transform="translate(20 ${pose ? -30 : -26}) rotate(${pose ? -10 : 6})"><path d="M-13 9Q-17 -8 -7 -15Q2 -21 11 -14Q18 -8 16 1L18 8Q10 13 2 11Q-6 13 -13 9Z" fill="${b(P2.red)}" stroke="${COAL}" stroke-width="1.4" stroke-linejoin="round"/><path d="M-3 7Q8 12 19 7L17 ${pose ? 15 : 11}Q8 17 -2 12Z" fill="${b(P2.gold)}" stroke="${COAL}" stroke-width="1.1"/><path d="M-10 9q2 5 -1 9M-6 11q2 5 0 8M-14 6q-1 5 -4 8" stroke="#fffdf4" stroke-width="2.6" stroke-linecap="round"/><path d="M1 -17q3 -8 7 -1" fill="${b(P2.gold)}" stroke="${COAL}" stroke-width="1"/><circle cx="8" cy="-5" r="4.4" fill="#fffdf4" stroke="${COAL}" stroke-width="1.1"/><circle cx="9.4" cy="-5" r="1.9" fill="${COAL}"/><path d="M1 -9.6q6 -5 13 -1" fill="none" stroke="#fffdf4" stroke-width="2.6" stroke-linecap="round"/><circle cx="17" cy="2.4" r="2.6" fill="${b(P2.gold)}" stroke="${COAL}" stroke-width="1"/></g></g>`; };
const P2 = { red: '#d63f2f', gold: '#f2b632' };
/** A big drum, and somebody who beats it. */
const drummer = (pose) => stander(LOOKS.blue, { coat: true, arm: pose ? 'M0.4 -18.4L5 -20L9 -25' : 'M0.4 -18.4L5 -16L10 -17' }) + `<path d="M${pose ? '9 -25L15 -20' : '10 -17L15 -14.6'}" stroke="${COAL}" stroke-width="1.4"/><path d="M11 -14Q9 -7 12 0H26Q29 -7 27 -14Z" fill="${paint(P2.red, 'body')}" stroke="${COAL}" stroke-width="1.2"/><path d="M10 -14.6h18v2.6h-18z" fill="${paint('#f1e8d0', 'body')}" stroke="${COAL}" stroke-width="1"/>`;

function draw() {
  const back = sheet(), s = sheet(), front = sheet();
  back.add(towers([[176, 34, 232, 'mast'], [300, 40, 236, 'steps'], [474, 36, 236, 'plain'], ['spruce', 636, 262], ['trade', 798, 318], ['leonard', 868, 258], [946, 40, 226, 'steps'], [1060, 40, 236, 'mast'], [1230, 40, 218, 'plain']], { farther: true }));
  back.add(towers([[150, 40, 208, 'tank'], [204, 48, 204, 'steps'], [262, 40, 226, 'plain'], [334, 52, 214, 'tank'], [420, 44, 230, 'steps'], [478, 26, 188, 'plain'], ['municipal', 560, 226], [614, 34, 178, 'tank'], ['woolworth', 712, 258], [752, 42, 184, 'steps'], [808, 40, 166, 'tank'], [856, 40, 198, 'plain'], [904, 44, 210, 'steps'], [1000, 56, 204, 'plain'], [1112, 46, 224, 'steps'], [1180, 50, 186, 'tank'], [1300, 44, 214, 'plain']], { low: 92 }));
  backs(back, 472, 890, 2, { low: 88, high: 134 });
  tower(s, 8);
  const top = house(s, { x: 150, w: 92, floors: 4, cols: 4, storey: 33, shop: 42, wall: 'brick', lintel: 'trim', cornice: 'steel', tanks: [[24, 26, 42]], roof: [['washing', 42]] }); escape(s, { left: 166, right: 226, floors: 4, storey: 33, shop: 42, top }); shop(s, { x: 150, w: 92, h: 42, board: 'ox', stripe: 'yellow', text: 'Gold Standard', size: 12, sells: 'jewels' });
  iron(s, 250); shop(s, { x: 250, w: 76, h: 40, board: 'steel', stripe: 'steel', door: 1, sells: 'bags' }); shop(s, { x: 326, w: 76, h: 40, board: 'blue', stripe: 'blue', text: 'Hello Hello', size: 12, door: 0, sells: 'phones' }); shop(s, { x: 402, w: 74, h: 40, board: 'red', stripe: 'red', door: 1, sells: 'cloth' });
  // low shops, one floor high
  s.add(fill(rect(612, 0, 268, 52), 'stone'), fill(rect(608, 50, 276, 5), 'steel'));
  shop(s, { x: 614, w: 92, h: 48, board: 'steel', stripe: 'steel', text: 'Lucky Fruit', size: 13, crates: true, door: 2, sells: 'fruit' }); shop(s, { x: 706, w: 86, h: 48, board: 'blue', stripe: 'blue', text: 'Big Catch', size: 13, door: 0, sells: 'fish' }); shop(s, { x: 792, w: 86, h: 48, board: 'red', stripe: 'yellow', text: 'Slow Steep', size: 13, door: 1, sells: 'teapots' });
  roof(s, 'vents', 640, 55); roof(s, 'cooler', 728, 55); roof(s, 'hatch', 838, 55);
  s.snow(cap(608, 884, 55, 5));
  { const t = house(s, { x: 886, w: 88, floors: 4, cols: 3, storey: 34, shop: 42, wall: 'tan', lintel: 'brick', sill: 'brick', cornice: 'wood', roof: [['chimney', 8], ['aerial', 34]] }); escape(s, { left: 900, right: 960, floors: 4, storey: 34, shop: 42, top: t }); } shop(s, { x: 886, w: 88, h: 42, board: 'red', stripe: 'red', text: 'Golden Bun', size: 13, sells: 'bread' });
  house(s, { x: 974, w: 92, floors: 3, cols: 4, storey: 36, shop: 42, wall: 'ox', lintel: 'stone', sill: 'stone', cornice: 'tar', tanks: [[70, 26, 42]], roof: [['garden', 4]] }); shop(s, { x: 974, w: 92, h: 42, board: 'brown', stripe: 'yellow', text: 'Long Life', size: 13, sells: 'bowls' });
  house(s, { x: 1066, w: 92, floors: 4, cols: 4, storey: 31, shop: 42, wall: 'stone', courses: true, cornice: 'steel', roof: [['solar', 14]] }); shop(s, { x: 1066, w: 92, h: 42, board: 'steel', stripe: 'red', text: 'Ten Roots', size: 13, sells: 'bottles' });
  pagoda(s, 1168, 166); shop(s, { x: 1168, w: 166, h: 42, board: 'red', stripe: 'steel', text: 'Full Moon Dumplings', size: 14, door: 2, sells: 'steamers' });
  front.add(hanging(979, 62, [NOODLES], 'steel', 0.24), hanging(890, 64, [CAKES], 'red', 0.24), hanging(1071, 62, [TEA], 'ox', 0.24));

  // lanterns over the street
  const wires = [[930, 1066], [1066, 1250]], hang = [];
  for (const [a, b] of wires) { const sag = (p) => 142 - 52 * p * (1 - p); front.add(line(Array.from({ length: 13 }, (_, i) => `${i ? 'L' : 'M'}${a + ((b - a) * i) / 12} ${G - sag(i / 12)}`).join(''), 0.9)); for (let i = 1; i < 6; i++) hang.push([a + ((b - a) * i) / 6, sag(i / 6) - 9]); }
  front.add(fill([930, 1066, 1250].map((x) => disc(x, 142, 2.2)).join(''), 'tar', 0), hang.map(([x, up]) => lantern(x, up)).join(''), `<g class="lamps">${raw(hang.map(([x, up]) => disc(x, up, 11)).join(''), '#ffb05a3a')}${raw(hang.map(([x, up]) => `M${x - 6.4} ${G - up}a6.4 5.5 0 1 1 12.8 0a6.4 5.5 0 1 1 -12.8 0Z`).join(''), '#ff7a4a', 1)}</g>`);
  // the corner: two street signs on one post
  const plate = (x, up, w, text) => fill(rect(x, up, w, 12), '#24704f', 1.1) + words(text, x + w / 2, up + 2.9, 9.6);
  front.add(fill(rect(505, 0, 3.4, 92), 'tar', 0.8), plate(508, 78, 55, 'Canal St'), plate(441, 64, 64, 'Lafayette St'));
  subway(front, 517, 'Canal St', ['6', 'N', 'Q', 'R', 'W', 'J', 'Z'], { w: 86, r: 5.2 });
  curb(front, ['hydrant', 484], ['basket', 612], ['bike', 872, 'blue'], ['mailbox', 1160], ['planter', 1176, 'red'], ['planter', 1326, 'red']);
  for (const x of [687.3, 835]) front.add(only('lunar', '', `<g transform="translate(${x} ${G - 11.6})"><path d="M0 -9.4L9.4 0L0 9.4L-9.4 0Z" fill="${c('red')}" stroke="${COAL}" stroke-width="1.1"/><path d="${FORTUNE}" transform="scale(.1)" fill="#ffe08a"/></g>`, 'g'));

  const confetti = Array.from({ length: 60 }, (_, i) => `M${330 + ((i * 97) % 700)} ${G + 2 + ((i * 31) % 26)}l${(i % 3) + 2} ${(i % 2) * 2 - 1}`).join('');
  const street = fill(rect(-4, -40, 1352, 40), '#8f938b') + fill(rect(-4, -9, 1352, 9), 'path', 1) + `<path d="M0 ${G + 25}H1344" stroke="${c('trim')}" stroke-width="1.8" stroke-dasharray="26 20"/>` + `<g class="if" data-if="snow">${fill(rect(-4, -9, 1352, 10), 'snow', 0)}</g>` + only('lunar !snow', '', `<path d="${confetti}" stroke="${c('red')}" stroke-width="1.8" stroke-linecap="round"/>`, 'g');
  const seller = (who, apron) => only('warm', '', stay(stander(LOOKS[who], { apron, arm: 'M0.4 -18.4L4.6 -14L8.6 -13' }))) + only('cold', '', stay(stander(LOOKS[who], { coat: true, apron, arm: 'M0.4 -18.4L4.6 -14L8.6 -13' })));
  return layer(back.done()) + bolts() + layer(s.done() + front.done() + street)
    + only('!storm !snow', '9-19', put(288, -3, stay(stall('red', bags), 1)) + put(326, -3, seller('gold'), true) + put(440, -3, stay(stall('steel', fruit), 1)) + put(402, -3, seller('green')))
    + only('', '8-20', put(744, 0, seller('blue', true)))
    + signal(146)
    + only('lunar !storm', '10-17', go(-80, 1420, -7, 24, turns(lion, 520, 1.12), { after: 0.42 }) + go(-160, 1340, -8, 24, turns(drummer, 300, 1.1), { after: 0.42 }))
    + only('', '7-18', go(1384, -40, -8, 24, walker('green', { push: true, extra: truck }), { after: 0.2 }))
    + only('', '7-21', go(-40, 1384, -4, 26, walker('red'), { after: 0.3 }) + go(1384, -40, -5, 25, walker('pink'), { after: 0.78 }))
    + only('', '8-1', go(-40, 1384, -6, 25, walker('office'), { after: 0.86 }))
    + only('light !storm', '7-18', [[508, 0], [622, 0.5]].map(([x, wait], i) => put(x, -4, `<div style="animation-delay:-${wait}s">${beasts.pigeon()}</div>`, i === 1)).join(''))
    + only('', '23-5', go(900, 610, -3, 30, beasts.rat('bun'), { way: 'sneak', after: 0.4 }))
    + weather();
}

export default {
  id: 'canal', name: 'Canal Street', where: 'At Lafayette Street, Manhattan', crop: 436, draw,
  text: 'The shops of Chinatown. In February a lion dances for the Lunar New Year.',
  more: 'On the left are a tall brick tower from 1915 and a building with an iron front from 1857.',
  moments: [['Lion in February', { clock: 13, month: 2, weather: 'normal' }], ['Shopping on a hot day', { clock: 15, month: 7, weather: 'hot' }, 200], ['Lanterns at 8 PM', { clock: 20, month: 10, weather: 'normal' }, 817], ['Last lights at 1 AM', { clock: 1, month: 11, weather: 'normal' }, 0]],
};
