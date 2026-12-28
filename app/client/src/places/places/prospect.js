// Prospect Park West at Grand Army Plaza: row houses, the Soldiers' and Sailors' Arch, and a meadow of the park.
import { at, bench, c, cap, disc, drift, fill, G, house, lamp, line, P, pane, poly, rect, seg, sheet, shop, slope, stoop, subway, tree, woods } from '../draw.js';
import { backs, towers } from '../behind.js';
import { beasts, biker, child, drifting, free, go, layer, only, picnic, put, stay, walker, weather, bolts } from '../life.js';
import { curb, meadow, roof, signal } from '../things.js';

const horse = (lift) => fill('M-11 -13Q-13 -20 -5 -20H4L9 -31L12 -33L18 -28L16 -25.6L12 -25.6L8 -13Z', 'bronze', 1) + line(`M-9 -13L-11 0M-6 -13L-5 0M4 -13L4 0M7 -13L${lift ? '14 -10L13 -4' : '9 0'}M-12 -18Q-18 -16 -17 -7M9 -31Q5 -26 4 -20`, 1.6);
/** Soldiers and sailors in bronze, crowded together. */
const man = (x, y, lean = 0) => fill(`M${x - 5} ${y + 17}L${x - 4.4} ${y + 4}Q${x} ${y} ${x + 4.4} ${y + 4}L${x + 5} ${y + 17}Z`, 'bronze', 1) + fill(`M${x - 3 + lean} ${y}a3 3 0 1 1 6 0a3 3 0 1 1 -6 0Z`, 'bronze', 1);
const heroes = line('M4 -40L14 -60M-7 -30L-16 -46', 1.5) + fill('M14 -60Q8 -64 2 -58Q-3 -56 -6 -58L-4 -47Q2 -45 9 -49Z', 'bronze', 1) + man(2, -42) + man(-8, -32) + man(11, -31) + man(1, -27) + fill('M-17 0L-15 -14Q-12 -19 -9 -13L-4 -17Q0 -20 4 -15L10 -19Q14 -18 15 -12L17 0Z', 'bronze', 1) + line('M-9 -12L-11 -2M-1 -15L-2 -2M7 -14L8 -2M4 -26L12 -22', 1);

function arch(s, x) {
  const half = 80, hole = 37, spring = 62;
  s.add(fill(rect(x - half - 16, 0, 2 * half + 32, 6), 'stone'));
  s.add(fill(`M${x - half} ${G - 6}V${G - 134}H${x + half}V${G - 6}H${x + hole}V${G - spring}A${hole} ${hole} 0 0 0 ${x - hole} ${G - spring}V${G - 6}Z`, 'lime'));
  s.add(line(`M${x + hole + 6} ${G - 6}V${G - spring}A${hole + 6} ${hole + 6} 0 0 0 ${x - hole - 6} ${G - spring}V${G - 6}`, 1));
  s.add(fill(rect(x - half - 4, 124, 2 * half + 8, 9) + rect(x - half - 7, 131, 2 * half + 14, 4), 'trim'), fill(rect(x - half + 3, 135, 2 * half - 6, 24), 'lime'), fill(rect(x - half - 2, 159, 2 * half + 4, 6), 'trim'));
  s.add(line([-52, -26, 0, 26, 52].map((dx) => rect(x + dx - 9, 140, 18, 13)).join(''), 0.8), fill(poly([x - 6, 98], [x + 6, 98], [x + 9, 114], [x - 9, 114]), 'trim'));
  for (const side of [-1, 1]) {
    const px = x + side * 60;
    s.add(fill(rect(px - 21, 6, 42, 30), 'lime'), fill(rect(px - 23, 34, 46, 5), 'trim'), at(px, 39, heroes, 1.02, side), line(rect(px - 14, 12, 28, 16), 0.8), line(disc(px, 114, 5), 0.9));
  }
  s.add(at(x - 34, 165, horse(1), 0.92, -1), at(x + 34, 165, horse(1), 0.92), at(x - 17, 165, horse(0), 0.92, -1), at(x + 17, 165, horse(0), 0.92),
    at(x, 165, fill('M-9 0V-12H9V0Z', 'bronze', 1) + line('M9 -30V-62', 1.6) + fill('M9 -61Q17 -64 21 -59Q26 -56 31 -59L30 -46Q25 -43 20 -46Q15 -50 9 -47Z', 'bronze', 1) + fill('M-6 -10Q-8 -26 -3 -33Q0 -36 3 -33Q8 -26 6 -10Z', 'bronze', 1) + fill('M-3.4 -39a3.4 3.4 0 1 1 6.8 0a3.4 3.4 0 1 1 -6.8 0Z', 'bronze', 1) + line('M3 -30L9 -36M-3 -30L-9 -22', 2)));
  s.snow(cap(x - half - 7, x + half + 7, 135, 3), cap(x - half - 2, x + half + 2, 165, 4), cap(x - 83, x - 37, 39, 3), cap(x + 37, x + 83, 39, 3));
}

/** A tall column with a bronze eagle, at the entrance to the park. */
function eagle(s, x, h = 92) {
  s.add(fill(rect(x - 10, 0, 20, 12), 'lime'), fill(poly([x - 6.4, 12], [x + 6.4, 12], [x + 5.2, h], [x - 5.2, h]), 'lime'), line([-2.4, 0, 2.4].map((dx) => seg([x + dx, 14], [x + dx, h - 2])).join(''), 0.6), fill(rect(x - 8, h, 16, 5), 'trim'), fill(disc(x, h + 9, 5), 'bronze'),
    at(x, h + 12, fill('M-3 0Q-5 -8 -14 -14Q-16 -20 -13 -24Q-6 -20 -2 -15L-1 -19Q2 -22 4 -18L6.6 -17L3.8 -15.6Q8 -20 14 -24Q16 -19 14 -14Q6 -8 4 0Z', 'bronze', 1)));
  s.snow(cap(x - 8, x + 8, h + 5, 2));
}

/** The round tower of a corner house. */
function tower(s, x, up, r, h, wall) {
  s.add(fill(rect(x - r, 0, 2 * r, up + h), wall), pane(x - r * 0.62, 11, r * 0.42, 20), pane(x + r * 0.2, 11, r * 0.42, 20), fill(rect(x - r - 1.5, up - 7, 2 * r + 3, 4), 'trim'));
  for (const row of [0.1, 0.42, 0.72]) s.add([-0.72, -0.18, 0.36].map((part) => pane(x + r * part, up + h * row, r * 0.36, h * 0.18)).join(''), line(seg([x - r, up + h * row - 5], [x + r, up + h * row - 5]), 0.8));
  s.add(fill(rect(x - r - 3, up + h - 3, 2 * r + 6, 6), 'trim'), fill(`M${x - r - 4} ${G - up - h - 3}Q${x - r * 0.4} ${G - up - h - 20} ${x} ${G - up - h - 50}Q${x + r * 0.4} ${G - up - h - 20} ${x + r + 4} ${G - up - h - 3}Z`, 'copper'), line(seg([x, up + h + 50], [x, up + h + 60]), 1.6));
  s.snow(fill(`M${x - r * 0.62} ${G - up - h - 13}Q${x - r * 0.3} ${G - up - h - 24} ${x} ${G - up - h - 52}Q${x + r * 0.3} ${G - up - h - 24} ${x + r * 0.62} ${G - up - h - 13}q${-r * 0.3} 5 ${-r * 0.6} 0q${-r * 0.3} 5 ${-r * 0.64} 0Z`, 'snow'));
}

const HILL = [[884, 0], [960, 8], [1040, 30], [1120, 54], [1200, 72], [1290, 80], [1352, 80]];
const ground = slope(HILL);
function draw() {
  const back = sheet(), s = sheet(), front = sheet();
  back.add(towers([[50, 40, 214, 'steps'], [140, 40, 222, 'plain'], [318, 40, 214, 'plain'], [412, 30, 246, 'mast'], [500, 40, 220, 'steps'], [574, 36, 200, 'plain'], [742, 40, 178, 'steps'], [806, 44, 160, 'plain']], { farther: true }));
  back.add(towers([[0, 60, 204, 'tank'], [94, 40, 210, 'steps'], [190, 50, 206, 'plain'], [294, 40, 184, 'tank'], ['savings', 372, 260], [414, 44, 194, 'steps'], [468, 34, 230, 'mast'], [512, 46, 176, 'tank'], [566, 44, 190, 'plain'], [702, 46, 158, 'tank'], [760, 40, 146, 'plain']], { low: 96 }));
  backs(back, 298, 612, 7, { low: 92, high: 138 });
  woods(back, 560, 900, 0, 62, 4); woods(back, 890, 1370, (x) => ground(x) - 4, 84, 9, 'linden');
  tree(back, 1244, 176, { kind: 'maple', foot: 74, seed: 31, ground }); tree(back, 1064, 150, { kind: 'linden', foot: 34, seed: 8, ground });

  const hill = `M884 ${G}${HILL.slice(1).map(([x, up], i) => { const [a, b] = HILL[i]; return `C${(a + x) / 2} ${G - b} ${(a + x) / 2} ${G - up} ${x} ${G - up}`; }).join('')}V${G}Z`;
  s.add(fill(hill, 'grass'), line('M1000 424q5 -5 9 0M1090 404q5 -5 9 0M1180 392q5 -5 9 0M1262 402q5 -5 9 0M1120 426q5 -5 9 0M1310 420q5 -5 9 0', 1));
  { const way = (half) => [[902, 0], [960, 5], [1030, 19], [1104, 38], [1172, 50], [1250, 52], [1352, 46]].map(([x, up]) => [x, up + half]); s.add(fill(poly(...way(-3), ...way(4).reverse()), 'path', 1)); }
  meadow(s, 1010, 1340, (x) => ground(x) * 0.62); meadow(s, 940, 1080, 7, undefined, 9);
  s.snow(fill(hill, 'snow'), `<path d="${[4, 9].map((deep) => `M${Array.from({ length: 33 }, (_, i) => `${980 + i * 10} ${(G - Math.max(2, ground(980 + i * 10) - deep)).toFixed(1)}`).join('L')}`).join('')}" fill="none" stroke="${c('#a9bfc4')}" stroke-width="1.4"/>`);

  house(s, { x: 4, w: 82, floors: 4, cols: 3, storey: 33, shop: 38, wall: 'brown', lintel: 'brown', cornice: 'tar', coolers: 0.2, roof: [['chimney', 8], ['hatch', 46]] }); stoop(s, { x: 4, w: 82, h: 40, steps: 'brown', door: 'wood' });
  house(s, { x: 86, w: 88, floors: 4, cols: 3, storey: 35, shop: 40, wall: 'lime', arch: true, lintel: 'trim', cornice: 'lime', courses: true, coolers: 0.2, roof: [['solar', 14]] }); stoop(s, { x: 86, w: 88, h: 42, steps: 'lime', door: 'steel' });
  house(s, { x: 174, w: 82, floors: 4, cols: 3, storey: 35, shop: 40, wall: 'brick', arch: true, lintel: 'trim', cornice: 'steel', courses: true, coolers: 0.15, roof: [['chimney', 10], ['aerial', 34]] }); stoop(s, { x: 174, w: 82, h: 42, steps: 'lime', door: 'wood' });
  tower(s, 274, 42, 19, 136, 'brick');
  // low shops
  s.add(fill(rect(302, 0, 180, 50), 'ox')); s.add(fill(rect(298, 48, 188, 5), 'lime'));
  shop(s, { x: 302, w: 90, h: 46, board: 'steel', stripe: 'steel', text: 'Stoop Books', size: 12.5, sells: 'books' }); shop(s, { x: 392, w: 90, h: 46, board: 'yellow', stripe: 'red', text: 'Schmear Here', size: 12.5, door: 1, sells: 'bread' });
  roof(s, 'vents', 322, 53); roof(s, 'cooler', 420, 53);
  s.snow(cap(298, 486, 54, 3));

  arch(s, 672);
  eagle(s, 806); eagle(s, 868);
  tree(s, 540, 92, { kind: 'linden' }); tree(s, 172, 70, { kind: 'linden' }); tree(s, 270, 64, { kind: 'cherry' }); tree(s, 8, 72, { kind: 'cherry' });
  tree(s, 1336, 150, { kind: 'maple', foot: 30, seed: 12, wide: 0.36 });
  tree(front, 938, 128, { kind: 'cherry', seed: 5, wide: 0.42 });
  subway(front, 488, 'Grand Army Plaza', ['2', '3'], { w: 90, size: 9.6 }); lamp(front, 838, 0, 64); lamp(front, 1158, 4, 64); bench(front, 966, 2); bench(front, 1092, 4);
  curb(front, ['bike', 118], ['hydrant', 298], ['planter', 474], ['planter', 630, 'marble'], ['planter', 752, 'marble']);
  front.add(at(1034, 2, fill('M-7 0V-17H7V0Z', 'steel') + line('M-4 -2V-15M0 -2V-15M4 -2V-15', 1) + fill('M-8 -17H8V-20H-8Z', 'tar'))); // a bin

  const road = fill(rect(-4, -40, WIDE8, 40), 'path') + fill(rect(-4, -31, WIDE8, 20), '#5f9a6a', 1) + `<path d="M0 ${G + 21}H1344" stroke="${c('trim')}" stroke-width="1.6" stroke-dasharray="16 14"/>` + `<g class="if" data-if="snow">${fill(rect(-4, -10, WIDE8, 10), 'snow', 0)}</g>`;
  const tilt = Math.atan2(74, 330) * -57.3;
  return layer(back.done()) + bolts() + layer(s.done())
    + only('snow', '9-17', `<div class="at" style="transform:translate(960px,${G - 6}px) rotate(${tilt}deg)">${go(330, -6, G, 62, beasts.sled(), { way: 'once', wait: 0.42, left: true })}</div>`)
    + only('snow', '9-17', go(1000, 1250, 30, 11, child('pink', true), { after: 0.3, way: 'climb' }))
    + only('dry !cold', '11-19', put(1196, 44, stay(picnic, 1.05)))
    + layer(front.done() + road)
    + signal(778)
    + only('!snow', '7-19', go(-40, 1384, -21, 92, biker('rider', '#2f7f86'), { after: 0.18 }))
    + only('dry', '8-18', go(1384, -40, -13, 78, biker('lilac', '#cf4a34'), { after: 0.62 }))
    + only('', '6-20', go(-40, 1384, -3, 27, walker('office'), { after: 0.52 }))
    + only('', '9-18', go(1384, -40, -3, 24, walker('red', { pram: true }), { after: 0.2 }))
    + only('dry', '6-8', go(930, 1300, 8, 120, free('#c58a4a'), { way: 'fetch', left: false }) + go(910, 1270, 3, 116, free('#5e4a3c'), { way: 'fetch', after: 0.94, left: false }))
    + only('dry', '21-24,0-0', go(930, 1300, 8, 120, free('#c58a4a'), { way: 'fetch', left: false }) + go(910, 1270, 3, 116, free('#e6dcc4'), { way: 'fetch', after: 0.94, left: false }))
    + only('', '1-4', go(1050, 1230, 0, 26, beasts.raccoon(), { way: 'sneak', left: false }))
    + drifting('cherry', 230) + weather();
}
const WIDE8 = 1352;

export default {
  id: 'prospect', name: 'Prospect Park', where: 'Grand Army Plaza, Brooklyn', crop: 284, draw,
  text: 'Row houses, the arch, and the meadow behind it. Bikes keep to their green lane. Before 9 AM and after 9 PM dogs can be off-leash here.',
  moments: [['Dogs at 7 AM in May', { clock: 7, month: 5, weather: 'normal' }, 817], ['Blossom in April', { clock: 13, month: 4, weather: 'normal' }], ['Sledding in January', { clock: 15, month: 1, weather: 'snow' }, 817], ['Raccoon at 2 AM', { clock: 2, month: 9, weather: 'normal' }, 817]],
};
