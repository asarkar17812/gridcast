// The Lake in Central Park, with Bow Bridge, and the towers of Central Park West behind the trees.
import { at, bench, c, cap, crown, disc, fill, G, house, lamp, line, pane, poly, raw, rect, seg, sheet, slope, tree, woods } from '../draw.js';
import { towers } from '../behind.js';
import { beasts, bolts, drifting, go, layer, only, put, stay, walker, weather } from '../life.js';
import { gleam, meadow, reeds } from '../things.js';
import { COAL } from '../light.js';

const far2 = { kind: 'far', split: false, sill: null, coolers: 0 };
const F = (d, color) => fill(d, color, 0.9, 'far');
const mids = (x, up, cols, rows, dx, dy, w = 4.6, h = 7) => Array.from({ length: cols * rows }, (_, i) => pane(x + (i % cols) * dx, up + Math.floor(i / cols) * dy, w, h, 'far')).join('');

/** Two towers with small round temples on top. */
function sanRemo(s, x) {
  house(s, { ...far2, x, w: 186, floors: 9, cols: 14, storey: 14.6, shop: 20, wall: 'cream', fat: 0.42, tall: 0.52 });
  for (const left of [x + 12, x + 122]) {
    s.add(F(rect(left, 158, 52, 58), 'cream'), mids(left + 7, 164, 4, 4, 11, 13), F(rect(left - 3, 214, 58, 5), 'trim'));
    s.add(F(rect(left + 9, 219, 34, 9), 'cream'), F([0, 1, 2, 3, 4].map((i) => rect(left + 12.5 + i * 6, 228, 3, 15)).join(''), 'trim'), F(rect(left + 9, 243, 34, 4), 'trim'), F(`M${left + 13} ${G - 247}Q${left + 26} ${G - 262} ${left + 39} ${G - 247}Z`, 'copper'), line(seg([left + 26, 255], [left + 26, 266]), 1.4), `<g class="lamps">${raw(rect(left + 12, 228, 28, 15), '#ffd98055')}</g>`);
    s.snow(cap(left - 3, left + 55, 219, 2.5));
  }
}
/** Gables and steep roofs. */
function dakota(s, x) {
  s.add(F(poly([x + 4, 96], [x + 16, 132], [x + 132, 132], [x + 144, 96]), 'steel'));
  house(s, { ...far2, x, w: 148, floors: 5, cols: 11, storey: 15.5, shop: 16, wall: 'tan', fat: 0.44, tall: 0.6, arch: true, lintel: 'brown', parapet: 4, crown: 'brown' });
  for (const [mid, half, high] of [[18, 17, 50], [74, 20, 44], [130, 17, 50]]) s.add(F(poly([x + mid - half, 96], [x + mid - half, 112], [x + mid, 96 + high], [x + mid + half, 112], [x + mid + half, 96]), 'tan'), mids(x + mid - 8, 102, 2, 2, 11, 12, 5, 8), line(seg([x + mid, 96 + high], [x + mid, 96 + high + 9]), 1.2));
  for (const mid of [46, 102]) s.add(F(poly([x + mid - 6, 112], [x + mid - 6, 122], [x + mid, 130], [x + mid + 6, 122], [x + mid + 6, 112]), 'tan'), pane(x + mid - 2.4, 113, 4.8, 8, 'far'));
  s.add(F([38, 60, 88, 112].map((dx) => rect(x + dx, 130, 5, 12)).join(''), 'brown'));
  s.snow(cap(x + 28, x + 66, 132, 2.5), cap(x + 82, x + 120, 132, 2.5));
}
function beresford(s, x) {
  house(s, { ...far2, x, w: 184, floors: 9, cols: 14, storey: 15.4, shop: 20, wall: 'lime', fat: 0.42, tall: 0.52 });
  for (const left of [x - 1, x + 70, x + 141]) { s.add(F(rect(left + 3, 166, 38, 24), 'lime'), mids(left + 10, 171, 3, 1, 10, 0, 5, 12), F(rect(left, 188, 44, 4), 'trim'), F(poly([left + 4, 192], [left + 10, 206], [left + 18, 214], [left + 26, 214], [left + 34, 206], [left + 40, 192]), 'copper'), F(rect(left + 19, 214, 6, 6), 'trim'), line(seg([left + 22, 220], [left + 22, 228]), 1.2)); s.snow(cap(left, left + 44, 192, 2)); }
}
/** Two plain towers, from 1931. */
function majestic(s, x, tip, wall = 'tan') {
  house(s, { ...far2, x, w: 128, floors: 8, cols: 9, storey: 15, shop: 18, wall, fat: 0.6, tall: 0.5 });
  for (const left of [x + 8, x + 82]) {
    s.add(F(rect(left, 144, 38, 62), wall), mids(left + 5, 150, 3, 4, 10.5, 13, 6), F(poly([left + 3, 206], [left + 7, 214], [left + 31, 214], [left + 35, 206]), wall));
    if (tip) s.add(F(poly([left + 9, 214], [left + 12, 224], [left + 19, 238], [left + 26, 224], [left + 29, 214]), 'copper'), line(seg([left + 19, 238], [left + 19, 247]), 1.2));
    s.snow(cap(left + 5, left + 33, 214, 2));
  }
}

/** Bow Bridge. Its deck rises from both shores. */
const deck = (x) => 36 + 30 * (1 - Math.min(1, ((x - 1010) / 240) ** 2));
const along = (from, to, more, step = 12) => { const points = []; for (let x = from; x < to; x += step) points.push([x, deck(x) + more]); points.push([to, deck(to) + more]); return points; };
const soffit = (x) => -2 + 55 * Math.sqrt(Math.max(0, 1 - ((x - 1010) / 222) ** 2)) ** 0.9;
function bridge(s) {
  const under = []; for (let x = 1232; x >= 788; x -= 11.1) under.push([x, soffit(x)]);
  s.add(fill(poly(...along(776, 1244, -3), [1244, -6], [1232, -6], ...under, [788, -6], [776, -6]), 'trim'));
  const rings = []; for (const [x, r] of [[806, 9], [828, 7], [848, 5.4], [866, 3.6], [1214, 9], [1192, 7], [1172, 5.4], [1154, 3.6]]) rings.push(disc(x, (deck(x) + soffit(x)) / 2 + 0.6, r));
  s.add(line(rings.join(''), 1.3));
  s.add(fill(poly(...along(764, 1256, -4), ...along(764, 1256, 1).reverse()), 'lime'));
  let circles = '', posts = '';
  for (let x = 782; x < 1244; x += 9.6) circles += disc(x, deck(x) + 8.6, 6);
  for (const x of [774, 872, 940, 1010, 1080, 1148, 1246]) posts += rect(x - 3, deck(x) + 1, 6, 17);
  s.add(line(circles, 2.6), line(circles, 1.3, 'trim'), fill(posts, 'trim', 1), line(seg(...along(766, 1254, 17)), 4.6), line(seg(...along(766, 1254, 17)), 2.4, 'trim'));
  for (const x of [774, 1246]) s.add(fill(rect(x - 13, -8, 26, 45), 'lime'), fill(rect(x - 15, 35, 30, 4), 'trim'));
  for (const x of [774, 940, 1080, 1246]) { const up = deck(x) + 18; s.add(fill(poly([x - 4, up], [x - 9, up + 9], [x + 9, up + 9], [x + 4, up]), 'trim', 1), only('leaves', '', fill(crown(x, up + 13, 10, 6, 7, x), 'linden', 0.9, 'leaf'), 'g'), only('leaves !autumn', '', fill(disc(x - 5, up + 14, 1.8) + disc(x + 1, up + 17, 1.8) + disc(x + 6, up + 13, 1.8), '#e58fa0', 0.6), 'g')); }
  s.snow(line([[783, 931], [949, 1071], [1089, 1237]].map(([a, b]) => seg(...along(a, b, 20))).join(''), 3.4, 'snow')); // not across the urns
}

const water = (d, color, more = '') => `<path d="${d}" fill="var(--${color})" ${more}/>`;
const ripples = (list) => `<path d="${list.map(([x, up, w]) => `M${x} ${G - up}q${w / 4} -3 ${w / 2} 0t${w / 2} 0`).join('')}" fill="none" stroke="var(--wave)" stroke-width="2" stroke-linecap="round"/>`;
const turtle = `<svg class="own" width="1" height="1"><path d="M8 -4Q13 -8 14 -4.6Q13 -2 8 -2ZM-7 -1L-9 0M6 -1L8 0.4" fill="${c('grass')}" stroke="${COAL}" stroke-width="1.1"/><path d="M-9 -1Q-7 -9 0 -9Q7 -9 9 -1Z" fill="${c('steel')}" stroke="${COAL}" stroke-width="1.1"/><path d="M-3 -8.4L-4 -1.4M3 -8.4L4 -1.4" stroke="${COAL}" stroke-width=".8"/></svg>`;

function draw() {
  const sky = sheet(), s = sheet(), pond = sheet(), front = sheet();
  // to the south the slender towers of 57th Street, then more of the West Side
  sky.add(towers([[60, 34, 222, 'plain'], [322, 40, 214, 'plain'], [412, 34, 196, 'steps'], [640, 40, 212, 'mast'], [724, 34, 194, 'plain'], [846, 40, 214, 'steps'], [1116, 40, 202, 'steps'], [1196, 34, 212, 'plain']], { farther: true }),
    towers([['steinway', 20, 268], ['central', 142, 298], ['park432', 178, 262], [306, 30, 180, 'tank'], [420, 34, 168, 'plain'], [690, 40, 178, 'steps'], [770, 38, 188, 'plain'], [822, 34, 172, 'tank'], [904, 34, 196, 'plain'], [1132, 36, 176, 'tank']], { low: 130 }));
  majestic(sky, 26, false, 'tan'); dakota(sky, 172);
  house(sky, { ...far2, x: 334, w: 92, floors: 8, cols: 7, storey: 15.4, shop: 18, wall: 'stone', fat: 0.44 }); sky.add(F(poly([336, 149], [343, 166], [417, 166], [424, 149]), 'steel'));
  sanRemo(sky, 448);
  house(sky, { ...far2, x: 648, w: 88, floors: 7, cols: 6, storey: 15.4, shop: 18, wall: 'brick', fat: 0.44, lintel: 'trim', cornice: 'lime' });
  house(sky, { ...far2, x: 748, w: 96, floors: 8, cols: 7, storey: 14.6, shop: 18, wall: 'cream', fat: 0.44 });
  house(sky, { ...far2, x: 850, w: 74, floors: 6, cols: 5, storey: 15.4, shop: 18, wall: 'tan', fat: 0.44 });
  beresford(sky, 938);
  house(sky, { ...far2, x: 1130, w: 74, floors: 7, cols: 5, storey: 15, shop: 18, wall: 'stone', fat: 0.44 });
  majestic(sky, 1212, true, 'lime');

  woods(s, -20, 1370, 5, 66, 15, ['maple', 'linden', 'maple', 'cherry', 'linden']);
  tree(s, 330, 116, { kind: 'linden', foot: 14, seed: 41, wide: 0.42 }); tree(s, 470, 98, { kind: 'cherry', foot: 14, seed: 6, wide: 0.44 }); tree(s, 392, 112, { kind: 'pine', foot: 14, wide: 0.3 }); tree(s, 420, 84, { kind: 'pine', foot: 14, wide: 0.3 }); tree(s, 868, 112, { kind: 'linden', foot: 14, seed: 23 }); tree(s, 1120, 118, { kind: 'maple', foot: 14, seed: 28 });
  s.add(fill(`M-4 ${G - 16}Q200 ${G - 28} 420 ${G - 18}T860 ${G - 20}T1350 ${G - 20}V${G + 40}H-4Z`, 'grass'));
  s.snow(fill(`M-4 ${G - 16}Q200 ${G - 28} 420 ${G - 18}T860 ${G - 20}T1350 ${G - 20}V${G + 40}H-4Z`, 'snow'));
  const lake = `M-4 ${G - 10}Q240 ${G - 16} 480 ${G - 10}T900 ${G - 12}T1350 ${G - 11}V${G + 40}H-4Z`;
  pond.add(water(lake, 'water', `stroke="${COAL}" stroke-width="1.3"`), water(`M790 ${G + 4}Q1010 ${G + 54} 1230 ${G + 4}Q1010 ${G + 36} 790 ${G + 4}Z`, 'deep', 'opacity=".55"'));
  pond.add(only('!snow', '', ripples([[326, 5, 34], [420, -10, 46], [560, 5, 30], [640, -22, 40], [890, 5, 40], [1080, -8, 46], [980, -20, 36], [1180, -26, 40], [270, -24, 36], [470, -28, 30], [780, -30, 40]]), 'g'));
  pond.add(only('snow', '', `<path d="${lake}" fill="${c('#e6f0f3')}" stroke="${COAL}" stroke-width="1.3"/><path d="M330 434q60 -6 130 2M530 436q50 -6 100 0M860 434q80 -7 160 1M1090 436q50 -5 100 -1" fill="none" stroke="${c('#a9c3cb')}" stroke-width="2.2" stroke-linecap="round"/>`, 'g'));

  // lights on the lake, leaves on it, and what grows at its edge
  const pads = [[380, -24], [404, -28], [392, -18], [720, -27], [744, -30], [1240, -27], [1216, -31]];
  pond.add(gleam(300, 780, -8, 6, 16), gleam(840, 1200, -8, 4, 12, 21));
  pond.add(only('warm', '', fill(pads.map(([x, up]) => `M${x} ${G - up}l8 -1.6a8.4 2.8 0 1 0 -1 3.2z`).join(''), 'grass', 0.9) + fill([pads[1], pads[4]].map(([x, up]) => `M${x - 6} ${G - up}q-.6 -4 2 -5.4q1 1.4 2 -1.4q1.4 2.8 2.4 1.4q2.4 1.6 1.4 5.4z`).join(''), '#e58fa0', 0.8), 'g'));
  reeds(pond, 236, 9, 9, 20); reeds(pond, 520, 8, 6, 15, 5); reeds(pond, 626, 4, 6, 17, 1);
  pond.add(fill([[452, 7.6, 7], [466, 8, 4.6], [688, 9, 6], [830, 8.6, 8], [846, 9, 5]].map(([x, up, r]) => `M${x - r} ${G - up + 2}q${r * 0.3} ${-r * 0.9} ${r} ${-r * 0.9}t${r} ${r * 0.9}z`).join(''), 'rock', 1));

  bridge(front);
  // the shores at both ends of the bridge
  front.add(fill(`M640 ${G + 6}Q660 ${G - 20} 700 ${G - 30}Q730 ${G - 38} 764 ${G - 36}V${G + 8}Q700 ${G + 16} 640 ${G + 6}Z`, 'grass'), fill(`M1256 ${G - 36}H1350V${G + 22}Q1300 ${G + 18} 1256 ${G + 8}Z`, 'grass'), fill(poly([650, -8], [664, 8], [690, 10], [704, -2], [712, -12]), 'rock'), line(seg([664, 8], [676, -2], [704, -2]) + seg([676, -2], [672, -10]), 0.9));
  front.snow(fill(`M648 ${G - 4}Q664 ${G - 22} 700 ${G - 32}Q730 ${G - 40} 764 ${G - 38}V${G + 8}Q700 ${G + 16} 642 ${G + 6}Z`, 'snow'), fill(poly([650, -8], [664, 8], [690, 10], [704, -2], [712, -12]), 'rock'), fill(`M1256 ${G - 38}H1350V${G + 22}Q1300 ${G + 18} 1256 ${G + 8}Z`, 'snow'));
  tree(front, 700, 146, { kind: 'cherry', foot: 26, seed: 77, wide: 0.42, ground: slope([[640, -8], [662, 14], [700, 27], [764, 32]]) }); tree(front, 1318, 170, { kind: 'linden', foot: 30, seed: 52, wide: 0.4 });
  meadow(front, 668, 752, 24); meadow(front, 1266, 1340, 30, undefined, 8); reeds(front, 1262, 4, 7, 18, 2); lamp(front, 1284, 26, 58);
  // rocks, a bench and a lamp on the near shore
  front.add(fill(poly([-6, -40], [-6, 34], [40, 40], [84, 36], [132, 38], [176, 22], [206, 16], [236, -4], [252, -20], [262, -40]), 'rock'), line(seg([40, 40], [58, 14], [30, -6]) + seg([58, 14], [112, 8], [132, 38]) + seg([112, 8], [150, -14], [206, 16]) + seg([150, -14], [140, -34]) + seg([30, -6], [36, -34]), 1), fill(poly([112, 8], [150, -14], [206, 16], [176, 22], [132, 38]), '#a5a69b', 0));
  front.add(line(seg([112, 8], [150, -14], [206, 16]), 1), fill(poly([264, -4], [274, 5], [282, 7], [303, 7], [312, 3], [318, -4]), 'rock'));
  front.snow(fill(poly([-6, 30], [-6, 40], [40, 46], [84, 42], [132, 44], [176, 28], [206, 21], [170, 20], [128, 32], [84, 30], [40, 33]), 'snow'));
  tree(front, 58, 188, { kind: 'maple', foot: 38, seed: 19, wide: 0.42, low: 0.32, ground: slope([[-6, 32], [40, 36], [84, 33], [132, 34]]) });
  bench(front, 98, 36); lamp(front, 166, 24, 62);
  reeds(front, 252, -22, 6, 17, 6); reeds(front, 318, -4, 4, 13, 2);

  return layer(sky.done()) + bolts() + layer(s.done() + pond.done())
    + only('boats dry', '', go(280, 452, 4, 13, `<div style="transform:scaleX(-1)">${beasts.rowboat('red', 'office', '#c9793a')}</div>`, { way: 'fetch', left: false, after: 0.2 }))
    + only('boats dry', '', go(840, 1180, 4, 11, `<div style="transform:scaleX(-1)">${beasts.rowboat('gold', 'pink', '#3f7f86')}</div>`, { way: 'fetch', left: false, after: 0.7 })) // under the bridge
    + only('light !storm !snow', '', put(584, 0, `<div class="bob">${beasts.duck('#3f7a5a')}</div>`) + put(612, -2, `<div class="bob" style="animation-delay:-1.4s">${beasts.duck('#93613d', 0.9)}</div>`))
    + only('', '7-21', go(690, 1384, 0, 22, walker('blue', { k: 1.02 }), { way: 'bridge', after: 0.3 }))
    + only('dry', '8-19', go(690, 1384, 0, 19, walker('pink', { k: 1.02 }), { way: 'bridge', after: 0.36, left: true, style: 'animation-direction:reverse' }))
    + only('dark', '21-1', go(690, 1384, 0, 20, walker('lilac', { k: 1.02 }), { way: 'bridge', after: 0.4, left: true, style: 'animation-direction:reverse' }))
    + layer(front.done())
    + only('light warm dry', '', put(292, 7, turtle))
    + only('light !storm', '', put(206, 16, beasts.squirrel(), true))
    + only('dark', '', put(103, 146, stay(`<g class="if" data-if="leaves"><path d="M-46 54Q-46 24 -31 8.4" fill="none" stroke="${c('tar')}" stroke-width="4.6"/></g><path d="M-34 9Q-14 4 16 -1M-4 2.6L8 8" fill="none" stroke="${c('tar')}" stroke-width="3.4" stroke-linecap="round"/>`, 1) + beasts.owl()))
    + drifting('maple', 190) + weather();
}

export default {
  id: 'central', name: 'Central Park', where: 'Bow Bridge on the Lake, Manhattan', crop: 446, draw,
  text: 'Rowboats from spring to fall, ice and snow in winter.',
  more: 'After dark an owl sits in the tree on the left, in memory of Flaco, who escaped from the park\'s zoo in 2023 and lived in the city for a year.',
  moments: [['October at 2 PM', { clock: 14, month: 10, weather: 'normal' }], ['Boats on a hot day', { clock: 16, month: 7, weather: 'hot' }], ['Snow at 9 AM', { clock: 9, month: 2, weather: 'snow' }], ['Owl at 11 PM', { clock: 23, month: 6, weather: 'normal' }, 0]],
};
