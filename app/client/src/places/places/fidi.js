// The Financial District: Trinity Church, Federal Hall, the Stock Exchange, and tables on the cobbles of Stone Street.
import { at, c, cap, columns, disc, fill, G, house, lamp, line, pane, pediment, poly, raw, rect, seg, sheet, shop, steps, subway, tree, words } from '../draw.js';
import { backs, towers } from '../behind.js';
import { beasts, bolts, chess, drifting, go, layer, LOOKS, only, put, stander, stay, walker, weather } from '../life.js';
import { curb, roof, signal, stack } from '../things.js';
import { COAL } from '../light.js';

const pointed = (x, up, w, h) => `M${x} ${G - up}v${-(h - w)}Q${x} ${G - up - h + w * 0.2} ${x + w / 2} ${G - up - h}Q${x + w} ${G - up - h + w * 0.2} ${x + w} ${G - up - h + w}v${h - w}Z`;
/** Trinity Church, brown and pointed, among its old graves. */
function trinity(s, x) {
  const spike = (px, up, w, h) => fill(poly([px - w / 2, up], [px, up + h], [px + w / 2, up]), 'brown', 1);
  // the nave, seen from the side, with buttresses
  s.add(fill(rect(x + 22, 0, 118, 62), 'brown'), fill(poly([x + 22, 62], [x + 28, 86], [x + 134, 86], [x + 144, 62]), 'tar'));
  for (let i = 0; i < 4; i++) { const wx = x + 34 + i * 27; s.add(fill(rect(wx + 19, 0, 6, 68), 'brown', 1), spike(wx + 22, 68, 8, 15), `<path class="w" d="${pointed(wx, 14, 13, 38)}"/>`, line(seg([wx + 6.5, 14], [wx + 6.5, 50]), 0.9)); }
  s.snow(fill(poly([x + 26, 78], [x + 28, 88], [x + 134, 88], [x + 137, 78], [x + 110, 82], [x + 82, 78], [x + 54, 82]), 'snow'));
  // the tower
  s.add(fill(rect(x - 24, 0, 48, 128), 'brown'), fill(rect(x - 27, 0, 8, 118) + rect(x + 19, 0, 8, 118), 'brown', 1), line(seg([x - 24, 40], [x + 24, 40]) + seg([x - 24, 84], [x + 24, 84]), 1));
  s.add(fill(pointed(x - 11, 0, 22, 36), 'wood', 1.2), line(seg([x, 0], [x, 34]), 0.9), fill(pointed(x - 8, 46, 16, 34), 'glass', 1.1), `<path class="w" d="${pointed(x - 8, 46, 16, 34)}"/>`, line(seg([x, 46], [x, 78]), 0.9), fill(disc(x, 101, 10), 'trim'));
  s.add(line([0, 1, 2, 3].map((i) => { const a = (i * Math.PI) / 2; return `M${x + Math.sin(a) * 7} ${G - 101 - Math.cos(a) * 7}L${x + Math.sin(a) * 9} ${G - 101 - Math.cos(a) * 9}`; }).join(''), 1), `<g transform="translate(${x} ${G - 101})"><path class="hh" d="M0 1V-4.6" stroke="${COAL}" stroke-width="1.7" stroke-linecap="round"/><path class="mm" d="M0 1V-7" stroke="${COAL}" stroke-width="1.2" stroke-linecap="round"/></g>`);
  for (const px of [x - 23, x + 23]) s.add(spike(px, 118, 9, 34));
  s.add(fill(poly([x - 17, 128], [x - 3, 226], [x + 3, 226], [x + 17, 128]), 'brown'), line(seg([x - 6, 128], [x - 1, 224]) + seg([x + 6, 128], [x + 1, 224]) + [146, 166, 186, 204].map((up) => seg([x - 17 + (up - 128) * 0.143, up], [x + 17 - (up - 128) * 0.143, up])).join(''), 0.7), line(seg([x, 226], [x, 242]) + seg([x - 5, 236], [x + 5, 236]), 2.2), line(seg([x, 226], [x, 242]) + seg([x - 5, 236], [x + 5, 236]), 1, 'yellow'));
  s.snow(cap(x - 26, x + 26, 128, 3));
}
const grave = (x, up, w, h) => fill(`M${x} ${G - up}v${-h + w / 2}a${w / 2} ${w / 2} 0 0 1 ${w} 0v${h - w / 2}Z`, 'stone', 1);

const washington = fill('M-6 0V-15H6V0Z', 'stone', 1.1) + fill('M-7.4 -15H7.4V-17.4H-7.4Z', 'stone', 1) + fill('M-4.6 -17.4L-4 -29Q-6.6 -35 -4 -39.6Q0 -42 4 -39.6Q7 -34 4.6 -28L5.4 -17.4Z', 'bronze', 1.1) + line('M3 -37L8.4 -32L11.6 -33.4M-3.4 -37L-6.4 -29', 3.4) + line('M3 -37L8.4 -32L11.6 -33.4M-3.4 -37L-6.4 -29', 1.7, 'bronze') + fill('M-3.4 -44.4a3.4 3.4 0 1 1 6.8 0a3.4 3.4 0 1 1 -6.8 0Z', 'bronze', 1);
/** Federal Hall: a Greek temple with Washington on the steps. */
function federal(s, x) {
  const w = 196;
  s.add(steps(x + 26, w - 52, 9, 2.8, 1.6, 'stone'), fill(rect(x - 2, 0, 24, 25) + rect(x + w - 22, 0, 24, 25), 'lime'));
  s.add(fill(rect(x + 4, 25, w - 8, 66), '#a89c80'), [0, 1, 2, 3, 4, 5, 6].map((i) => (i === 3 ? fill(rect(x + w / 2 - 8, 25, 16, 44), 'wood') : pane(x + 16 + i * 25.2, 36, 11, 32))).join(''));
  columns(s, { x, w, up: 25, h: 64, count: 8, wide: 11, color: 'lime', order: 'doric' });
  s.add(fill(rect(x - 3, 89, w + 6, 12), 'lime'), line(Array.from({ length: 24 }, (_, i) => seg([x + 4 + i * 8.2, 92], [x + 4 + i * 8.2, 98])).join(''), 1.1));
  pediment(s, x, w, 101, 24, 'lime');
  s.add(at(x + w / 2, 14, washington, 1));
  s.snow(cap(x - 2, x + 22, 25, 3), cap(x + w - 22, x + w + 2, 25, 3), fill(rect(x + 26, 25, w - 52, 2.4), 'snow', 0));
}

/** The Stock Exchange, with six Corinthian columns and a flag. */
function exchange(s, x) {
  const w = 206;
  s.add(fill(rect(x, 0, w, 136), 'marble'), fill(rect(x - 3, 132, w + 6, 6), 'trim'), line([10, 20].map((up) => seg([x, up], [x + w, up])).join(''), 0.6));
  for (const px of [x + 5, x + w - 19]) s.add([14, 52, 82].map((up) => pane(px, up, 14, up === 14 ? 20 : 18)).join(''));
  for (let i = 0; i < 5; i++) s.add(fill(rect(x + 34 + i * 29.6, 0, 18, 27), 'glass'), `<g class="if lamps" data-if="open">${raw(rect(x + 34 + i * 29.6, 0, 18, 27), '#f7c873', 1.2)}</g>`, line(seg([x + 43 + i * 29.6, 0], [x + 43 + i * 29.6, 27]), 0.8), fill(rect(x + 31 + i * 29.6, 28, 24, 3), 'trim', 0.8));
  s.add(fill(rect(x + 24, 33, w - 48, 5), 'trim'), fill(rect(x + 27, 38, w - 54, 62), 'glass'), `<g class="lamps">${raw(rect(x + 27, 38, w - 54, 62), '#ffdf95', 1.2)}</g>`, line(Array.from({ length: 21 }, (_, i) => seg([x + 27 + i * 7.6, 38], [x + 27 + i * 7.6, 100])).join('') + [54, 70, 86].map((up) => seg([x + 27, up], [x + w - 27, up])).join(''), 0.7));
  columns(s, { x: x + 21, w: w - 42, up: 38, h: 62, count: 6, wide: 10, color: 'marble' });
  s.add(fill(rect(x + 18, 100, w - 36, 10), 'marble'));
  // seven figures under the gable
  const figures = [[-56, 7], [-40, 10], [-21, 14], [0, 18], [21, 14], [40, 10], [56, 7]].map(([dx, h]) => `M${x + w / 2 + dx - 5} ${G - 114}l2 ${-h * 0.6}q3 ${-h * 0.3} 6 0l2 ${h * 0.6}Z` + disc(x + w / 2 + dx, 114 + h * 0.86, 2)).join('');
  pediment(s, x + 20, w - 40, 110, 27, 'marble', 'stone'); s.add(fill(figures, 'marble', 0.8));
  s.add(line(seg([x + w / 2, 139], [x + w / 2, 182]), 1.7));
  s.snow(cap(x - 3, x + 18, 138, 3), cap(x + w - 18, x + w + 3, 138, 3));
}
/** The flag on the Exchange, 34 long. */
const flag = (x, up) => { const w = 36, h = 21, row = h / 7, wave = (y) => `M${x} ${G - up + y}q${w / 4} -3.4 ${w / 2} 0t${w / 2} 0`; return fill(`${wave(0)}v${h}q${-w / 4} 3.4 ${-w / 2} 0t${-w / 2} 0Z`, 'trim', 0) + `<path d="${[0, 1, 2, 3].map((i) => wave(row * (i * 2 + 0.5))).join('')}" fill="none" stroke="${c('red')}" stroke-width="${row}"/>` + fill(`M${x} ${G - up}q${w / 4} -3.4 ${w * 0.42} -1.4v${row * 4}q${-w * 0.2} -2 ${-w * 0.42} 1.4Z`, 'blue', 0) + line(`${wave(0)}v${h}q${-w / 4} 3.4 ${-w / 2} 0t${-w / 2} 0Z`, 1); };

/** The tree that stands before the Exchange in December. */
function fir(s, x) {
  const tier = (up, high, half) => `M${x} ${G - high}L${x + half} ${G - up}q${-half * 0.2} 4 ${-half * 0.4} 0t${-half * 0.4} 0t${-half * 0.4} 0t${-half * 0.4} 0t${-half * 0.4} 0Z`;
  const bulbs = Array.from({ length: 34 }, (_, i) => { const up = 14 + ((i * 37) % 84), half = 27 * (1 - (up - 10) / 100); return disc(x + (((i * 53) % 21) / 10 - 1) * half * 0.86, up, 1.7); });
  s.add(fill(rect(x - 4, 0, 8, 12), 'wood'), fill(tier(9, 58, 31), 'pine', 1.2, 'leaf'), fill(tier(34, 82, 23), 'pine', 1.2, 'leaf'), fill(tier(58, 104, 15), 'pine', 1.2, 'leaf'), ...['#cf4a34', '#e2b13c', '#f1e8d0'].map((color, i) => fill(bulbs.filter((_, j) => j % 3 === i).join(''), color, 0.5)), `<g class="lamps">${raw(bulbs.join(''), '#ffe9a0', 0.5)}</g>`, fill(poly(...Array.from({ length: 10 }, (_, i) => { const r = i % 2 ? 2.6 : 6.6, a = (i * Math.PI) / 5; return [x + Math.sin(a) * r, 107 + Math.cos(a) * r]; })), 'yellow', 1));
}

/** A table with a parasol, and somebody on each side. */
const parasol = (a, b, color, coat) => `<path d="M0 -12V-47" stroke="${COAL}" stroke-width="1.8"/>${chess(a, b, coat)}<path d="M-25 -40Q-18 -53 0 -54Q18 -53 25 -40Z" fill="${c(color)}" stroke="${COAL}" stroke-width="1.2" stroke-linejoin="round"/><path d="M-9 -40Q-7 -52 0 -54Q7 -52 9 -40Z" fill="${c('trim')}" stroke="${COAL}" stroke-width="1"/>`;

function draw() {
  const back = sheet(), s = sheet(), front = sheet(), F = 'mid';
  back.add(towers([[84, 40, 208, 'steps'], [240, 34, 254, 'mast'], [470, 30, 226, 'steps'], ['spruce', 574, 276], [612, 34, 246, 'plain'], [770, 40, 232, 'plain'], [874, 34, 252, 'mast'], [920, 40, 214, 'plain'], [1006, 44, 236, 'steps'], [1110, 34, 224, 'plain'], [1228, 40, 214, 'mast'], [1318, 40, 246, 'plain']], { farther: true }));
  back.add(towers([[-6, 40, 190, 'steps'], [38, 34, 152, 'tank'], ['woolworth', 172, 262], [214, 40, 214, 'steps'], [346, 36, 216, 'slant'], ['trade', 414, 334], [550, 44, 206, 'tank'], [600, 32, 226, 'plain'], [736, 44, 218, 'steps'], ['pine', 824, 298], [872, 50, 182, 'tank'], [930, 40, 216, 'steps'], [980, 44, 178, 'plain'], [1050, 50, 206, 'peak'], [1124, 44, 214, 'steps'], [1184, 50, 186, 'tank'], [1262, 54, 230, 'steps']], { low: 100 }));
  backs(back, 88, 240, 4, { low: 88, high: 124 }); backs(back, 764, 1046, 9, { low: 92, high: 136 });
  // 40 Wall Street behind Federal Hall
  let top = house(back, { x: 266, w: 82, floors: 13, cols: 8, storey: 13.4, shop: 6, wall: 'lime', kind: F, margin: 4, split: false, sill: null, fat: 0.46, coolers: 0, crown: 'lime' });
  top = house(back, { x: 278, w: 58, floors: 3, cols: 5, storey: 13, shop: 4, foot: top, wall: 'lime', kind: F, margin: 4, split: false, sill: null, fat: 0.46, coolers: 0, crown: 'lime', parapet: 3 });
  back.add(fill(poly([280, top], [298, top + 38], [316, top + 38], [334, top]), 'copper', 1, F), fill(poly([302, top + 38], [307, top + 56], [312, top + 38]), 'copper', 1, F), line(seg([307, top + 56], [307, top + 66]), 1.4));
  // a tower with setbacks beside the Exchange
  top = house(back, { x: 634, w: 96, floors: 14, cols: 9, storey: 13.6, shop: 4, wall: 'cream', kind: F, margin: 4, split: false, sill: null, fat: 0.46, coolers: 0, crown: 'cream' });
  top = house(back, { x: 650, w: 64, floors: 3, cols: 6, storey: 13.6, shop: 3, foot: top, wall: 'cream', kind: F, margin: 4, split: false, sill: null, fat: 0.46, coolers: 0, crown: 'cream', parapet: 3 });
  back.add(fill(poly([654, top], [666, top + 16], [698, top + 16], [710, top]), 'steel', 1, F));

  trinity(s, 62);
  federal(s, 236);
  house(s, { x: 448, w: 82, floors: 6, cols: 4, storey: 23, shop: 38, wall: 'tan', arch: true, lintel: 'trim', crown: 'trim', courses: true, fat: 0.5, coolers: 0, roof: [['aerial', 6], ['cooler', 44]] }); shop(s, { x: 448, w: 82, h: 38, board: 'tar', text: 'Bull &amp; Bean', size: 12, door: 1, sells: 'cups' });
  exchange(s, 546);
  // Stone Street: low houses, one floor of taverns before them
  s.add(fill(rect(770, 0, 266, 52), 'brick'), fill(rect(766, 50, 274, 5), 'trim'));
  shop(s, { x: 772, w: 132, h: 48, board: 'steel', text: 'Ticker Tavern', tx: 859, size: 13, door: 2, sells: 'bottles' }); shop(s, { x: 904, w: 130, h: 48, board: 'ox', text: 'Shell Company', tx: 952, size: 13, door: 1, sells: 'shells' });
  roof(s, 'vents', 792, 55); roof(s, 'cooler', 868, 55); roof(s, 'chimney', 1004, 55);
  s.snow(cap(766, 1040, 55, 5));
  house(s, { x: 1042, w: 92, floors: 3, cols: 4, storey: 34, shop: 42, wall: 'ox', lintel: 'stone', sill: 'stone', cornice: 'tar', coolers: 0.1, roof: [['chimney', 8], ['chimney', 72]] }); shop(s, { x: 1042, w: 92, h: 42, board: 'blue', text: 'Pie Chart', size: 13, sells: 'pies' });
  house(s, { x: 1134, w: 100, floors: 3, cols: 4, storey: 36, shop: 42, wall: 'brick', lintel: 'trim', cornice: 'wood', coolers: 0.1, roof: [['garden', 12], ['dish', 78]] }); shop(s, { x: 1134, w: 100, h: 42, board: 'steel', stripe: 'steel', text: 'Petty Cash', tx: 1176, size: 13, sells: 'lamps' });
  // a stepped gable, as the Dutch built them
  { const x = 1234, w = 106; house(s, { x, w, floors: 2, cols: 3, storey: 37, shop: 42, wall: 'tan', lintel: 'ox', sill: 'ox', crown: 'ox', coolers: 0, parapet: 4 }); s.add(fill(`M${x} ${G - 120}v-10h13v-13h13v-13h13v-12h28v12h13v13h13v13h13v10Z`, 'tan'), pane(x + 46, 130, 14, 20)); s.snow(...[[0, 130], [13, 143], [26, 156], [67, 156], [80, 143], [93, 130]].map(([dx, up]) => cap(x + dx, x + dx + 13, up, 2.4)), cap(x + 39, x + 67, 168, 3)); shop(s, { x, w, h: 42, board: 'ox', text: 'Upper Crust', tx: 1299, size: 13, sells: 'bread' }); }

  // the churchyard with its fence
  tree(s, 206, 96, { kind: 'maple', seed: 6 });
  front.add(grave(98, 0, 9, 14), grave(116, 0, 8, 11), grave(136, 0, 10, 15), grave(158, 0, 8, 12), grave(178, 0, 9, 13), line(Array.from({ length: 20 }, (_, i) => seg([92 + i * 6.6, 0], [92 + i * 6.6, 20])).join(''), 1) + line(seg([90, 17], [220, 17]) + seg([90, 4], [220, 4]), 1.6));
  subway(front, 150, 'Wall St', ['4', '5']); lamp(front, 440, 0, 64); lamp(front, 538, 0, 64);
  curb(front, ['basket', 426], ['mailbox', 552], ['hydrant', 764], ['bike', 1136]);
  const cobbles = Array.from({ length: 4 }, (_, row) => Array.from({ length: 56 }, (_, i) => `M${i * 24 + (row % 2) * 12} ${G + 5 + row * 9}q6 -5 12 0`).join('')).join('');
  const street = fill(rect(-4, -40, 1352, 40), '#a8a698') + line(cobbles, 0.6) + `<g class="if" data-if="snow">${fill(rect(-4, -12, 1352, 13), 'snow', 0)}</g>`;
  const star = sheet(); fir(star, 754);
  return layer(back.done()) + bolts() + layer(s.done())
    + `<div class="one" style="animation-duration:1.5s">${layer(flag(650, 181))}</div><div class="two" style="animation-duration:1.5s">${layer(flag(650, 180))}</div>`
    + layer(front.done() + street)
    + only('holiday', '', layer(star.done()))
    + only('!holiday', '', stack(746)) + signal(232)
    + only('dry !cold', '11-23', put(788, -2, stay(parasol('red', 'office', 'steel'))) + put(906, -2, stay(chess('gold', 'pink'))) + put(1026, -2, stay(parasol('blue', 'lilac', 'yellow'))) + put(1232, -2, stay(parasol('green', 'red', 'red'))))
    + only('dry', '9-19', put(388, -4, only('warm', '', stay(stander(LOOKS.pink, { arm: 'M0.4 -18.4L5 -19L7 -23' }))) + only('cold', '', stay(stander(LOOKS.pink, { coat: true, arm: 'M0.4 -18.4L5 -19L7 -23' }))), true))
    + only('light !storm', '7-18', [[252, 0], [284, 0.5], [530, 0.3]].map(([x, wait], i) => put(x, -4, `<div style="animation-delay:-${wait}s">${beasts.pigeon()}</div>`, i === 1)).join(''))
    + only('', '7-9,16-18', go(-40, 1384, -7, 37, walker('office', { ms: 540 }), { after: 0.42 }) + go(1384, -40, -9, 34, walker('blue', { ms: 560 }), { after: 0.3 }))
    + only('', '7-22', go(1384, -40, -5, 25, walker('red'), { after: 0.6 }))
    + only('', '6-20', go(-40, 1384, -8, 26, walker('gold'), { after: 0.24 }))
    + only('', '21-2', go(-40, 1384, -5, 23, walker('lilac'), { after: 0.5 }))
    + only('dark', '22-5', go(1030, 700, -4, 50, beasts.rat(false), { way: 'sneak', after: 0.4 }) + go(1064, 734, -4, 50, beasts.cat(), { way: 'sneak', after: 0.36 }))
    + drifting('maple', 240) + weather();
}

export default {
  id: 'fidi', name: 'Financial District', where: 'Wall Street and Stone Street, Manhattan', crop: 536, draw,
  text: 'Trinity Church, Federal Hall with Washington on its steps, and the Stock Exchange.',
  more: 'When it\'s warm, the tables on Stone Street stay full until late. After that, the street belongs to a cat.',
  moments: [['Tables in June', { clock: 19, month: 6, weather: 'normal' }, 700], ['Tree in December', { clock: 17, month: 12, weather: 'normal' }], ['Fall at 4 PM', { clock: 16, month: 10, weather: 'normal' }, 0], ['Cat at 3 AM', { clock: 3, month: 9, weather: 'normal' }, 640]],
};
