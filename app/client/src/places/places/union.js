// Union Square: lofts on its west side, Washington on his horse, the market, and Con Edison's clock tower behind 14th Street.
import { at, awning, c, cap, clock, disc, escape, fill, G, house, lamp, line, pane, poly, raw, rect, seg, sheet, shop, subway, tree, woods, words } from '../draw.js';
import { backs, towers } from '../behind.js';
import { beasts, bolts, chess, drifting, go, layer, LOOKS, only, put, stander, stay, walker, weather } from '../life.js';
import { busker, curb, roof, signal } from '../things.js';

/** The tower of the electric company: a clock on each side, a temple, a stepped roof and a lantern. */
function edison(s, x) {
  const w = 72, left = x - w / 2;
  s.add(fill(rect(left, 150, w, 78), 'lime'));
  s.add([0, 1, 2, 3, 4].map((i) => pane(left + 7 + i * 12.4, 175, 7, 12)).join(''));
  s.add(line(seg([left, 194], [left + w, 194]), 0.8), fill(rect(left - 4, 226, w + 8, 6), 'trim'), clock(x, 210, 13.5));
  for (const side of [-1, 1]) s.add(fill(poly([x + side * 33, 232], [x + side * 31, 249], [x + side * 29, 232]), 'lime', 1));
  s.add(fill(rect(x - 25, 232, 50, 5), 'trim'), raw(rect(x - 21, 237, 42, 24), '#274247', 1.2), `<g class="lamps">${raw(rect(x - 21, 237, 42, 24), '#8fd0d8', 1.2)}</g>`,
    fill([0, 1, 2, 3, 4, 5].map((i) => rect(x - 22 + i * 8, 237, 4, 24)).join(''), 'trim', 1), fill(rect(x - 25, 261, 50, 5), 'trim'), fill([[20, 5], [15, 5], [10, 5]].map(([half, high], i) => rect(x - half, 266 + i * 5, 2 * half, high)).join(''), 'lime', 1),
    fill(rect(x - 5, 281, 10, 9), 'bronze', 1), `<g class="lamps">${raw(disc(x, 287, 15), '#fff3c440')}${raw(rect(x - 5, 281, 10, 9), '#fff0b0', 1)}</g>`, fill(poly([x - 7, 290], [x, 299], [x + 7, 290]), 'bronze', 1));
  s.snow(cap(left - 4, left + w + 4, 232, 3), cap(x - 25, x + 25, 266, 3));
  house(s, { x: x - 92, w: 184, floors: 6, cols: 12, storey: 21, shop: 30, wall: 'lime', kind: 'mid', split: false, sill: null, fat: 0.5, coolers: 0, crown: 'trim' }); // in front of the tower
}

/** A narrow house with Moorish arches. */
function decker(s, x, w) {
  const top = house(s, { x, w, floors: 7, cols: 3, storey: 20, shop: 40, wall: 'cream', arch: true, lintel: 'crate', sill: 'crate', split: false, fat: 0.62, coolers: 0, crown: 'crate', parapet: 4 });
  s.add(fill(rect(x + 3, top + 2, w - 6, 24), 'cream'));
  for (let i = 0; i < 4; i++) { const wx = x + 8 + i * ((w - 16) / 4); s.add(`<path class="w" d="M${wx + 1.5} ${G - top - 5}v-10a4.6 4.6 0 0 1 9.2 0v10z"/>`); }
  s.add(fill(rect(x - 1, top + 26, w + 2, 5), 'crate'), fill(poly([x + w / 2 - 13, top + 31], [x + w / 2 - 7, top + 42], [x + w / 2 + 7, top + 42], [x + w / 2 + 13, top + 31]), 'cream'), fill(poly([x + w / 2 - 5, top + 42], [x + w / 2, top + 54], [x + w / 2 + 5, top + 42]), 'crate'));
  s.add(fill(rect(x - 3, 96, w + 6, 4), 'trim'), line(Array.from({ length: 12 }, (_, i) => seg([x + (w * i) / 11, 100], [x + (w * i) / 11, 109])).join('') + seg([x - 2, 109], [x + w + 2, 109]), 1));
  s.snow(cap(x - 1, x + w + 1, top + 31, 3), cap(x - 3, x + w + 3, 100, 2.5));
}

const washington = line('M-14 -18L-17 -9L-14 0M-10 -18L-9 -9L-11 0M11 -20L12 -9L11 0M13 -21L20 -16L18 -8', 3.6) + line('M-14 -18L-17 -9L-14 -0.6M-10 -18L-9 -9L-11 -0.6M11 -20L12 -9L11 -0.6M13 -21L20 -16L18 -8', 1.8, 'bronze') + fill('M-17 -25Q-25 -22 -23 -9L-20 -11Q-20 -18 -15 -22Z', 'bronze', 1)
  + fill('M-16 -17Q-20 -26 -12 -28Q-2 -26 8 -29Q12 -38 17 -44L17 -47.6L20 -45L28 -38L26.4 -34.6L20 -36Q18 -26 14 -20Q4 -16 -16 -17Z', 'bronze', 1.1) + fill('M-6 -26L-4 -42Q0 -45.6 4.4 -42L5.6 -27Z', 'bronze', 1.1) + line('M1 -28L6 -21L4 -13', 3.8) + line('M1 -28L6 -21L4 -13', 2, 'bronze') + line('M2 -40L11 -43L18 -41', 3.4) + line('M2 -40L11 -43L18 -41', 1.7, 'bronze') + fill('M-2.6 -48a3.4 3.4 0 1 1 6.8 0a3.4 3.4 0 1 1 -6.8 0Z', 'bronze', 1);

const heap = (x, up, color, count = 5, r = 3) => fill(Array.from({ length: count }, (_, i) => disc(x + i * r * 1.7, up + (i % 2 ? 1.4 : 0), r)).join(''), color, 0.9);
/** A farmer's stand. What lies on it changes with the season. */
function stand(x, i) {
  const w = 74, s = sheet();
  s.add(fill(rect(x + 3, 0, 3, 46) + rect(x + w - 6, 0, 3, 46), 'stone'));
  s.add(fill(rect(x + 6, 0, w - 12, 15), ['steel', 'blue', 'wood'][i % 3]), fill(rect(x + 4, 15, w - 8, 3), 'wood'));
  for (let j = 0; j < 3; j++) s.add(fill(rect(x + 8 + j * 20, 18, 18, 6), 'tan'));
  const goods = { spring: [['#f3bccb', '#e2b13c', '#b79ad0'], ['#93b85a', '#cf4a34', '#93b85a']], summer: [['#cf4a34', '#e2b13c', '#5d8a4a'], ['#e58fa0', '#93b85a', '#7a5a9a']], autumn: [['#e0762a', '#cf4a34', '#e0a03a'], ['#93b85a', '#e0762a', '#8c3b30']], bare: [['#cf4a34', '#e6dcc4', '#93613d'], ['#5d8a4a', '#e0a03a', '#e6dcc4']] };
  for (const [season, sets] of Object.entries(goods)) { const when = { spring: 'spring', summer: 'summer !spring !autumn', autumn: 'autumn', bare: 'bare' }[season]; s.add(only(when, '', sets[i % 2].map((color, j) => heap(x + 11 + j * 20, 26, color, 3, 3.6)).join(''), 'g')); }
  s.add(only('autumn', '', i % 2 ? '' : [0, 1].map((j) => fill(`M${x + 14 + j * 26} ${G}q-9 -1 -8 -7q1 -6 8 -6q8 0 9 6q0 6 -9 7Z`, 'orange') + line(`M${x + 14 + j * 26} ${G}q-3 -6 0 -13M${x + 14.6 + j * 26} ${G}q4 -6 0 -13M${x + 14.4 + j * 26} ${G - 13}l1 -3`, 0.9)).join(''), 'g'));
  s.add(fill(poly([x - 3, 46], [x + w * 0.5, 63], [x + w + 3, 46]), 'marble'), line(seg([x + w * 0.5, 63], [x + w * 0.24, 46]) + seg([x + w * 0.5, 63], [x + w * 0.76, 46]), 0.7), fill(rect(x - 3, 41, w + 6, 5), 'marble'));
  s.snow(fill(poly([x + 4, 50], [x + w * 0.5, 65], [x + w - 4, 50]), 'snow'));
  return s.done();
}
/** A booth of the holiday market, red and white. */
function booth(x, i) {
  const w = 66, s = sheet();
  s.add(fill(rect(x, 0, w, 44), 'red'));
  for (let j = 1; j < 8; j += 2) s.add(fill(rect(x + (w * j) / 8, 0, w / 8, 44), 'trim', 0));
  s.add(line(rect(x, 0, w, 44), 1.3), fill(rect(x + 7, 14, w - 14, 21), 'wood'), `<g class="lamps">${raw(rect(x + 7, 14, w - 14, 21), '#f7c873', 1.3)}</g>`);
  s.add(i % 2 ? heap(x + 12, 17, '#e2b13c', 4, 2.6) + heap(x + 38, 17, '#5d8a4a', 3, 3) : fill(poly([x + 11, 14], [x + 17, 27], [x + 23, 14]), 'steel', 0.9) + heap(x + 32, 17, '#cf4a34', 4, 2.8), fill(rect(x + 4, 11, w - 8, 3), 'trim'));
  awning(s, x - 3, 36, w + 6, 8, 'red', 'trim', 8);
  s.add(fill(poly([x - 3, 44], [x + 9, 58], [x + w - 9, 58], [x + w + 3, 44]), 'red'), line([0.25, 0.5, 0.75].map((part) => seg([x + w * part, 44], [x + 9 + (w - 18) * part, 58])).join(''), 0.7));
  s.snow(cap(x + 7, x + w - 7, 58, 5));
  return s.done();
}

function draw() {
  const back = sheet(), s = sheet(), front = sheet();
  back.add(towers([[60, 40, 256, 'mast'], [172, 40, 236, 'steps'], [352, 36, 212, 'plain'], [462, 40, 232, 'steps'], [610, 34, 240, 'mast'], [660, 50, 206, 'plain'], [764, 34, 238, 'steps'], [872, 40, 226, 'plain'], [940, 40, 236, 'steps'], [1080, 40, 240, 'plain'], [1216, 40, 246, 'mast']], { farther: true }));
  back.add(towers([[0, 56, 238, 'steps'], [196, 50, 214, 'tank'], [336, 44, 166, 'tank'], ['metlife', 416, 258], [452, 44, 178, 'steps'], ['empire', 560, 298], [620, 46, 186, 'plain'], [676, 40, 216, 'mast'], [722, 46, 188, 'steps'], ['zeckendorf', 838, 214], [1130, 46, 240, 'steps'], [1186, 50, 218, 'tank'], [1290, 54, 244, 'peak']], { low: 100 }));
  backs(back, 346, 770, 5, { low: 104, high: 146 }); backs(back, 768, 920, 12, { low: 84, high: 124 });
  edison(back, 1010);
  woods(back, 350, 780, 0, 84, 6, 'linden');

  house(s, { x: 4, w: 88, floors: 6, cols: 4, storey: 25, shop: 44, wall: 'brick', fat: 0.76, tall: 0.66, panes: 2, lintel: 'trim', cornice: 'steel', coolers: 0.1, tanks: [[60, 28, 46]], roof: [['vents', 10]] });
  shop(s, { x: 4, w: 88, h: 44, board: 'steel', stripe: 'red', sells: 'cloth' });
  decker(s, 92, 60); shop(s, { x: 92, w: 60, h: 40, board: 'crate', door: 0, sells: 'pies' });
  house(s, { x: 152, w: 104, floors: 5, cols: 5, storey: 27, shop: 46, wall: 'stone', fat: 0.72, tall: 0.66, panes: 2, sill: 'steel', cornice: 'stone', courses: true, coolers: 0.1, roof: [['solar', 8], ['aerial', 80]] });
  shop(s, { x: 152, w: 104, h: 46, board: 'ox', stripe: 'ox', sells: 'books' });
  const top = house(s, { x: 256, w: 92, floors: 4, cols: 4, storey: 34, shop: 42, wall: 'ox', lintel: 'tan', sill: 'tan', cornice: 'wood', tanks: [[24, 26, 42]], roof: [['hatch', 56]] });
  escape(s, { left: 272, right: 332, floors: 4, storey: 34, shop: 42, top }); shop(s, { x: 256, w: 92, h: 42, board: 'steel', stripe: 'steel', crates: true, sells: 'fruit' });

  // low shops
  s.add(fill(rect(768, 0, 144, 50), 'tan'), fill(rect(764, 48, 152, 5), 'ox'));
  shop(s, { x: 768, w: 72, h: 46, board: 'ox', text: 'Sole Food', size: 12, sells: 'shoes' }); shop(s, { x: 840, w: 72, h: 46, board: 'steel', stripe: 'steel', text: 'Grounded', size: 12, door: 0, sells: 'cups' });
  roof(s, 'cooler', 784, 53); roof(s, 'vents', 872, 53);
  s.snow(cap(764, 916, 54, 3));
  house(s, { x: 914, w: 186, floors: 1, cols: 8, storey: 32, shop: 42, wall: 'marble', fat: 0.74, tall: 0.62, coolers: 0, crown: 'tar', parapet: 6, roof: [['garden', 116]] }); shop(s, { x: 914, w: 186, h: 42, board: 'tar', text: 'B-Side Records', size: 13, bays: 6, door: 2, sells: 'records' });
  house(s, { x: 1100, w: 108, floors: 4, cols: 4, storey: 34, shop: 42, wall: 'brick', lintel: 'trim', cornice: 'steel', tanks: [[78, 28, 46]], roof: [['washing', 10]] }); shop(s, { x: 1100, w: 108, h: 42, board: 'steel', stripe: 'brick', text: 'Rise &amp; Shine', tx: 1162, size: 13, sells: 'bread' });
  house(s, { x: 1208, w: 132, floors: 5, cols: 6, storey: 28, shop: 40, wall: 'ox', sill: 'tan', fat: 0.6, crown: 'tan', shed: [60, 40, 15], roof: [['chimney', 10], ['aerial', 30], ['dish', 110]] }); shop(s, { x: 1208, w: 132, board: 'wood', stripe: 'yellow', text: 'Slurp Street', size: 13, door: 2, sells: 'bowls' });

  s.add(fill(poly([536, 0], [540, 8], [642, 8], [646, 0]), 'stone'), fill(rect(552, 8, 78, 7), 'stone'), fill(poly([561, 15], [564, 58], [618, 58], [621, 15]), 'lime'), fill(rect(557, 58, 68, 6), 'trim'), line(rect(574, 26, 34, 20), 0.8), at(590, 64, washington, 1.12));
  s.snow(cap(557, 625, 64, 3), cap(540, 642, 8, 3));
  tree(s, 420, 128, { kind: 'linden', seed: 14 }); tree(s, 500, 104, { kind: 'maple', seed: 3 }); tree(s, 742, 118, { kind: 'maple', seed: 9 }); tree(s, 668, 92, { kind: 'cherry', seed: 2 });
  tree(s, 1088, 74, { kind: 'linden', trunk: 'brown' });
  lamp(front, 530); lamp(front, 650); subway(front, 662, '14 St–Union Sq', ['4', '5', '6', 'L', 'N', 'Q', 'R', 'W'], { w: 102, r: 5.2 });
  curb(front, ['basket', 516], ['mailbox', 1106], ['hydrant', 914], ['bike', 1318, 'blue']);

  const tents = [0, 1, 2, 3, 4, 5], ground = fill(rect(-4, -40, 1352, 40), 'path') + line([-12, -24].map((up) => seg([0, up], [1344, up])).join('') + Array.from({ length: 43 }, (_, i) => seg([i * 32 + 8, 0], [i * 32 + 8, -12]) + seg([i * 32 + 24, -12], [i * 32 + 24, -24]) + seg([i * 32 + 8, -24], [i * 32 + 8, -40])).join(''), 0.6) + `<g class="if" data-if="snow">${fill(rect(-4, -14, 1352, 14), 'snow', 0)}</g>`;
  const wires = Array.from({ length: 6 }, (_, i) => `M${20 + i * 82} ${G - 78}q41 20 82 0`).join(''), bulbs = Array.from({ length: 24 }, (_, i) => { const part = (i % 4 + 0.5) / 4, x = 20 + Math.floor(i / 4) * 82 + part * 82; return disc(x, 78 - 40 * part * (1 - part) - 2, 2); }).join('');
  return layer(back.done()) + bolts() + layer(s.done() + front.done())
    + only('!holiday', '8-17', layer(tents.map((i) => stand(18 + i * 82, i)).join('')) + tents.slice(0, 5).filter((i) => i % 2 === 0).map((i) => put(100 + i * 82 - 4, 2, only('cold', '', stay(stander(LOOKS[['green', 'gold', 'blue'][i / 2]], { coat: true, arm: 'M0.4 -18.4L-4 -14.6L-8 -16' }))) + only('warm', '', stay(stander(LOOKS[['green', 'gold', 'blue'][i / 2]], { apron: true, arm: 'M0.4 -18.4L-4 -14.6L-8 -16' }))))).join(''))
    + only('holiday', '', layer(tents.map((i) => booth(26 + i * 82, i)).join('') + line(Array.from({ length: 7 }, (_, i) => seg([20 + i * 82, 0], [20 + i * 82, 79])).join(''), 1.6) + line(wires, 0.9) + raw(bulbs, '#e9d9a0', 0.7) + `<g class="lamps">${raw(bulbs, '#ffe07a', 0.7)}</g>`))
    + layer(ground)
    + only('dry', '10-20', put(832, -2, only('warm', '', stay(chess('green', 'office'))) + only('cold', '', stay(chess('green', 'office', true)))) + put(906, -2, only('warm', '', stay(chess('lilac', 'blue'))) + only('cold', '', stay(chess('lilac', 'blue', true)))))
    + signal(1204) + only('dry', '12-22', put(590, -3, busker('lilac')))
    + only('dry', '12-21', go(-40, 1384, -14, 74, beasts.skater(), { after: 0.36 }))
    + only('', '6-20', go(-40, 1384, -3, 27, walker('office'), { after: 0.82 }))
    + only('', '8-22', go(1384, -40, -5, 25, walker('red'), { after: 0.56 }))
    + only('light !storm', '7-18', [[470, 0], [486, 0.3], [662, 0.6]].map(([x, wait], i) => put(x, -4, `<div style="animation-delay:-${wait}s">${beasts.pigeon()}</div>`, i === 1)).join(''))
    + only('', '23-4', go(956, 690, -2, 30, beasts.rat(true), { way: 'sneak', after: 0.3 }))
    + only('', '21-1', go(1384, -40, -4, 24, walker('lilac'), { after: 0.2 }))
    + drifting('linden', 240) + weather();
}

export default {
  id: 'union', name: 'Union Square', where: '14th Street, Manhattan', crop: 530, draw,
  text: 'The clock on Con Edison\'s tower shows the hour you choose.',
  more: 'Farmers sell here by day, and in November and December a red and white holiday market takes over.',
  moments: [['Pumpkins at 10 AM', { clock: 10, month: 10, weather: 'normal' }, 0], ['Holiday market at 5 PM', { clock: 17, month: 12, weather: 'normal' }, 0], ['Thunder in July', { clock: 16, month: 7, weather: 'storm' }], ['Pizza rat at 1 AM', { clock: 1, month: 6, weather: 'normal' }, 600]],
};
