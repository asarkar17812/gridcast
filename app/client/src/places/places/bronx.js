// The Grand Concourse near Joyce Kilmer Park: apartment houses of the 1930s and the marble Lorelei fountain.
import { at, bench, c, cap, disc, fill, G, lamp, line, pane, poly, raw, rect, seg, sheet, shop, subway, dice, tank, tree, woods, words } from '../draw.js';
import { backs, towers } from '../behind.js';
import { beasts, bolts, chess, child, drifting, go, layer, LOOKS, only, put, stander, stay, turns, walker, weather } from '../life.js';
import { curb, lived, roof, shadow } from '../things.js';
import { COAL } from '../light.js';

/** A house of the 1930s: wide windows that run around the corners, bands of darker brick, and a stepped top. */
function deco(s, { x, w, floors, storey = 32, shop = 36, wall, band, bays, round, piers = [], door, steps = [] }) {
  const top = shop + floors * storey + 8;
  const body = round ? `M${x} ${G}V${G - top}H${x + w - 26}Q${x + w} ${G - top} ${x + w} ${G - top + 26}V${G}Z` : rect(x, 0, w, top);
  for (const [from, to, high] of steps) s.add(fill(rect(x + from, top - 2, to - from, high + 2), wall), fill(rect(x + from - 1.5, top + high - 2, to - from + 3, 4), band));
  s.add(fill(round ? rect(x, 0, w, top) : body, wall));
  const panes = [], roll = dice(x + 7);
  for (let floor = 0; floor < floors; floor++) {
    const low = shop + floor * storey + 7, high = storey * 0.56;
    for (const [from, to, corner] of bays) {
      s.add(fill(rect(x + from, low - 4.5, to - from, 3.4) + rect(x + from, low + high + 1.2, to - from, 3.4), band, 0));
      const count = Math.max(2, Math.round((to - from) / 11)), each = (to - from) / count;
      for (let i = 0; i < count; i += 2) { const wide = Math.min(2, count - i) * each; s.add(pane(x + from + i * each, low, wide, high)); panes.push([x + from + i * each, low, wide, high]); }
      s.add(line(Array.from({ length: count + 1 }, (_, i) => seg([x + from + i * each, low], [x + from + i * each, low + high])).join('') + seg([x + from, low + high * 0.66], [x + to, low + high * 0.66]), 0.8));
      if (corner) s.add(line(seg([corner > 0 ? x + to : x + from, low - 5], [corner > 0 ? x + to : x + from, low + high + 5]), 2));
    }
  }
  for (const [from, to] of piers) { s.add(fill(rect(x + from, shop, to - from, top - shop + 8), wall, 1), fill([0.2, 0.5, 0.8].map((part) => rect(x + from + (to - from) * part - 1.2, shop + 4, 2.4, top - shop)).join(''), band, 0), fill(poly([x + from, top + 8], [(2 * x + from + to) / 2, top + 14], [x + to, top + 8]), band, 1)); }
  s.add(fill(rect(x, 0, w, shop - 5), 'stone'), line(seg([x, shop * 0.4], [x + w, shop * 0.4]), 0.7), fill(rect(x, shop - 6, w, 4), band, 1));
  let ground = ''; for (let at2 = x + 12; at2 < x + w - 20; at2 += 34) if (!door || Math.abs(at2 + 9 - x - door) > 34) ground += pane(at2, 10, 19, 15);
  const { inside, outside } = lived(panes, roll);
  s.add(ground, inside, outside, shadow(rect(x + w - 5, shop, 5, top - shop) + rect(x, top - 8, w, 6)), fill(rect(x - 1.5, top - 2, w + 3, 4), band, 1.1));
  const parts = steps.length ? steps.map(([from, to, high]) => cap(x + from - 2, x + to + 2, top + high + 2, 4)) : [];
  s.snow(cap(x - 2, x + w + 2, top + 2, 4), ...parts);
  return top;
}
const fish = (color) => `<path d="M-9 0Q-3 -7 5 -4Q9 -2 10 0Q9 2 5 4Q-3 7 -9 0L-14 -5V5Z" fill="${c(color)}" stroke="${COAL}" stroke-width=".8" stroke-linejoin="round"/><circle cx="6" cy="-1" r=".9" fill="${COAL}"/>`;
/** The entrance with the mosaic of an aquarium. */
function aquarium(s, x) {
  s.add(fill(rect(x - 58, 0, 116, 56), '#e9b7a4'), fill(rect(x - 54, 4, 34, 48) + rect(x + 20, 4, 34, 48), '#3f9aa3'));
  s.add(line([-48, -30, 26, 44].map((dx) => `M${x + dx} ${G - 4}q5 -8 0 -15t2 -13`).join(''), 2.2, 'grass'), at(x - 38, 38, fish('#f2994f')), at(x - 34, 22, fish('#f6d36b'), 0.8, -1), at(x + 38, 33, fish('#e58fa0'), 1, -1), at(x + 35, 16, fish('#f2994f'), 0.75), line(disc(x - 26, 44, 1.4) + disc(x + 46, 44, 1.5) + disc(x + 28, 25, 1.2), 0.8, 'trim'));
  s.add(fill(rect(x - 17, 0, 34, 34), 'glass'), line(seg([x, 0], [x, 34]) + seg([x - 17, 22], [x + 17, 22]), 1), `<g class="lamps">${raw(rect(x - 16, 1, 32, 32), '#f7c873')}${line(seg([x, 0], [x, 34]) + seg([x - 17, 22], [x + 17, 22]), 1)}</g>`, fill(`M${x - 25} ${G - 34}H${x + 25}V${G - 42}Q${x + 25} ${G - 46} ${x + 20} ${G - 46}H${x - 20}Q${x - 25} ${G - 46} ${x - 25} ${G - 42}Z`, 'stone'), line([38, 42].map((up) => seg([x - 25, up], [x + 25, up])).join(''), 0.8));
  s.snow(cap(x - 26, x + 26, 46, 3));
}

/** The Lorelei fountain, white marble from 1899. */
const arm = (d) => line(d, 3.6) + line(d, 1.8, 'marble');
function lorelei(s, x) {
  const girl = (dx, flip) => at(x + dx, 13, fill('M-8 0Q-12 -8 -5 -11Q-6 -18 -2 -21Q2 -23 5 -20Q6 -14 4 -9Q10 -6 14 -1Q17 2 20 -3Q19 5 12 4Q4 3 -8 0Z', 'marble', 1) + fill('M-2 -25a3.2 3.2 0 1 1 6.4 0a3.2 3.2 0 1 1 -6.4 0Z', 'marble', 1) + arm('M2 -17L8 -19'), 1, flip);
  s.add(fill(rect(x - 78, 0, 156, 5), 'stone'), fill(`M${x - 68} ${G - 5}V${G - 16}H${x + 68}V${G - 5}Z`, 'marble'), fill(rect(x - 72, 15, 144, 4), 'marble'));
  s.add(girl(-38, -1), girl(38, 1), fill(poly([x - 22, 19], [x - 16, 34], [x - 15, 56], [x + 15, 56], [x + 16, 34], [x + 22, 19]), 'marble'), fill(rect(x - 19, 55, 38, 5), 'marble'), line(rect(x - 9, 32, 18, 17), 0.8));
  s.add(at(x, 60, fill('M-13 0Q-14 -10 -8 -14Q-8 -24 -3 -28H5Q8 -24 7 -16Q14 -12 14 0Z', 'marble', 1.1) + fill('M-3 -32a4 4 0 1 1 8 0a4 4 0 1 1 -8 0Z', 'marble', 1.1) + fill('M-3 -34Q-9 -30 -8 -18L-4 -20Q-4 -28 0 -36Q-2 -37 -3 -34Z', 'marble', 0.9) + arm('M4 -26L11 -27L6 -33M2 -25L8 -18') + line('M-6 -12Q2 -8 10 -12', 1.1)));
  s.snow(cap(x - 73, x - 24, 19, 3), cap(x + 24, x + 73, 19, 3), cap(x - 19, x - 12, 60, 2), cap(x + 13, x + 19, 60, 2));
}
const jets = (part) => `<path d="${[-1, 1].map((side) => `M${776 + side * 46} ${G - 32}q${side * 10 * part} ${-10 * part} ${side * 20 * part} 13M${776 + side * 15} ${G - 38}q${side * 8 * part} -4 ${side * 13 * part} 18`).join('')}" fill="none" stroke="${COAL}" stroke-width="3.6" stroke-linecap="round"/><path d="${[-1, 1].map((side) => `M${776 + side * 46} ${G - 32}q${side * 10 * part} ${-10 * part} ${side * 20 * part} 13M${776 + side * 15} ${G - 38}q${side * 8 * part} -4 ${side * 13 * part} 18`).join('')}" fill="none" stroke="#e4f6fa" stroke-width="2" stroke-linecap="round"/>`;

/** A cart with shaved ice, under an umbrella of many colours. */
const ices = line('M0 -30V-60', 1.8) + ['#cf4a34', '#e2b13c', '#5d8a4a', '#3f6a80', '#b79ad0'].map((color, i) => { const a = -30 + i * 12, top = -74; return fill(`M0 ${top}Q${a * 0.7} ${top + 6} ${a} -58H${a + 12}Q${(a + 12) * 0.7} ${top + 6} 0 ${top}Z`, color, 1); }).join('') + fill('M-24 -8H24V-28H-24Z', 'marble') + fill('M-24 -14H24V-18H-24Z', 'red', 0) + fill('M-27 -28H27V-31H-27Z', 'wood', 1) + ['#cf4a34', '#e2b13c', '#5d8a4a', '#e58fa0', '#3f9aa3'].map((color, i) => fill(`M${-22 + i * 7} -31v-7l1.6 -3h2l1.6 3v7Z`, color, 0.8)).join('') + fill('M16 -31h10v-8h-10z', '#e6f4f6', 1) + fill('M-20 -5a5 5 0 1 1 10 0a5 5 0 1 1 -10 0ZM10 -5a5 5 0 1 1 10 0a5 5 0 1 1 -10 0Z', 'tar', 1.1) + line('M24 -20L33 -17', 2);

const hydrant = fill('M-5 0V-19H5V0ZM-7 0V-4H7V0ZM5 -10H10V-16H5Z', 'stone') + fill('M-6 -19a6 6 0 0 1 12 0Z', 'red');
const spray = (long) => { const d = [1, 0.8, 0.58].map((part, i) => `M10 ${-14 + i}q${long * part * 0.45} ${-15 * part - i} ${long * part} ${13 - i}`).join(''); return `<path d="${d}" fill="none" stroke="${COAL}" stroke-width="4.6" stroke-linecap="round"/><path d="${d}" fill="none" stroke="#e4f6fa" stroke-width="2.6" stroke-linecap="round"/>`; };

/** The ballpark two streets away: a wall with tall arches, and the white frieze along the top of the stands. */
function stadium(s, from, to) {
  const w = to - from, arches = [], teeth = [], step = w / 10, tooth = w / 17;
  for (let i = 0; i < 10; i++) arches.push(`M${from + step * (i + 0.24)} ${G - 60}V${G - 122}a${step * 0.26} ${step * 0.26} 0 0 1 ${step * 0.52} 0V${G - 60}Z`);
  for (let i = 0; i < 17; i++) teeth.push(`M${from + tooth * i} ${G - 178}h${tooth}v14q${-tooth / 2} -15 ${-tooth} 0Z`);
  s.add(fill(rect(from, 0, w, 144), 'lime', 0.8, 'haze'), fill(arches.join(''), 'glass', 0, 'haze'), fill(rect(from - 2, 142, w + 4, 5), 'trim', 0.7, 'haze'), fill(rect(from + 5, 147, w - 10, 24), 'blue', 0.7, 'haze'), fill(teeth.join(''), 'marble', 0.7, 'haze'), fill(rect(from - 2, 177, w + 4, 5), 'marble', 0.7, 'haze'),
    fill([0.14, 0.38, 0.62, 0.86].map((part) => rect(from + w * part - 1, 182, 2, 7) + rect(from + w * part - 13, 188, 26, 8)).join(''), 'steel', 0.7, 'haze'));
  s.snow(fill(rect(from - 2, 181, w + 4, 2.4), 'snow', 0.7, 'haze'));
}

function draw() {
  const back = sheet(), s = sheet(), front = sheet();
  back.add(towers([[210, 40, 216, 'plain'], [470, 40, 214, 'plain'], [534, 34, 226, 'tank'], [600, 44, 198, 'plain'], [716, 40, 220, 'plain'], [800, 40, 206, 'steps'], [1070, 40, 222, 'plain']], { farther: true }));
  back.add(towers([[232, 40, 208, 'plain'], [488, 40, 186, 'plain'], [566, 38, 202, 'plain'], [636, 44, 176, 'tank'], [694, 36, 194, 'plain'], ['highbridge', 764, 198], [796, 46, 172, 'steps'], [844, 40, 196, 'plain'], [1076, 32, 206, 'plain']], { low: 90 }));
  stadium(back, 484, 712); backs(back, 712, 872, 6, { low: 92, high: 128 });
  woods(back, 690, 870, 0, 78, 12, ['linden', 'maple', 'cherry']);
  tank(s, 60, 196); tank(s, 1300, 190, 30, 50);
  deco(s, { x: 4, w: 236, floors: 6, storey: 25, wall: 'tan', band: 'brick', bays: [[2, 46, -1], [66, 98], [138, 170], [190, 234, 1]], piers: [[104, 132]], steps: [[88, 148, 14]], door: 118 });
  s.add(fill(rect(98, 0, 48, 34), 'brick'), fill(rect(106, 0, 32, 28), 'glass'), line(seg([122, 0], [122, 28]), 1), fill(rect(94, 28, 56, 7), 'trim'));
  deco(s, { x: 258, w: 232, floors: 6, storey: 24, wall: 'cream', band: 'crate', bays: [[2, 48, -1], [66, 92], [140, 166], [184, 230, 1]], piers: [[50, 64], [98, 134], [168, 182]], steps: [[92, 140, 12]], door: 116 });
  aquarium(s, 374);
  const top = deco(s, { x: 868, w: 212, floors: 6, storey: 25, wall: 'brick', band: 'cream', bays: [[2, 44, -1], [58, 90], [122, 154], [168, 210, 1]], piers: [[95, 117]], steps: [[84, 128, 14]], door: 106 });
  s.add(fill(rect(954, 0, 40, 32), 'cream'), fill(rect(961, 0, 26, 26), 'glass'), line(seg([974, 0], [974, 26]), 1), fill(rect(948, 27, 52, 6), 'steel'));
  s.add(fill(rect(888, top + 2, 44, 20), 'wood'), fill(poly([885, top + 22], [889, top + 28], [931, top + 28], [935, top + 22]), 'tar'), line([896, 904, 912, 920].map((x) => seg([x, top + 3], [x, top + 21])).join(''), 0.8)); // the pigeons' house on the roof
  deco(s, { x: 1102, w: 238, floors: 6, storey: 24, wall: 'stone', band: 'blue', bays: [[2, 50, -1], [70, 102], [136, 168], [188, 236, 1]], piers: [[106, 132]], steps: [[60, 178, 10], [92, 146, 20]], door: 119 });
  s.add(fill(rect(1196, 0, 50, 36), 'blue'), fill(rect(1204, 0, 34, 28), 'glass'), line(seg([1221, 0], [1221, 28]), 1), fill(rect(1190, 29, 62, 7), 'trim'));

  tree(s, 726, 96, { kind: 'linden', seed: 33 }); tree(s, 838, 124, { kind: 'maple', seed: 44, wide: 0.36 });
  // low shops
  s.add(fill(rect(492, 0, 198, 50), 'brick'), fill(rect(490, 48, 204, 5), 'cream'));
  shop(s, { x: 492, w: 66, h: 46, board: 'blue', stripe: 'blue', text: 'Big Slice', size: 12, sells: 'pizza' }); shop(s, { x: 558, w: 66, h: 46, board: 'ox', text: 'Chop Chop', stripe: 'yellow', size: 11.5, crates: true, door: 0, sells: 'fruit' }); shop(s, { x: 624, w: 66, h: 46, board: 'steel', text: 'Clean Cut', size: 11.5, tx: 653, sells: 'chairs' });
  roof(s, 'cooler', 516, 53); roof(s, 'vents', 600, 53); roof(s, 'dish', 660, 53);
  s.snow(cap(490, 694, 54, 3));
  lorelei(front, 776);
  tree(front, 246, 78, { kind: 'linden' }); tree(front, 1090, 82, { kind: 'linden' }); tree(front, 10, 74, { kind: 'maple' }); lamp(front, 699); lamp(front, 858); subway(front, 426, '161 St', ['4', 'B', 'D']);
  curb(front, ['planter', 94], ['planter', 150], ['bike', 210, 'blue'], ['mailbox', 266], ['pole', 684], ['planter', 944, 'steel'], ['planter', 1006, 'steel'], ['basket', 1100], ['planter', 1188, 'blue'], ['planter', 1254, 'blue']);
  const ground = fill(rect(-4, -40, 1352, 40), 'path') + line(seg([0, -13], [1344, -13]) + Array.from({ length: 28 }, (_, i) => seg([i * 48 + 20, 0], [i * 48 + 14, -13])).join(''), 0.7) + fill(rect(-4, -40, 1352, 26), '#7d827c') + `<path d="M0 ${G + 28}H1344" stroke="${c('trim')}" stroke-width="2.4" stroke-dasharray="26 22"/>` + `<g class="if" data-if="snow">${fill(rect(-4, -13, 1352, 13), 'snow', 0)}</g>`;

  return layer(back.done()) + bolts() + layer(s.done() + front.done())
    + only('!cold !storm', '8-22', `<div class="one" style="animation-duration:560ms">${layer(jets(1))}</div><div class="two" style="animation-duration:560ms">${layer(jets(0.82))}</div>`)
    + layer(ground)
    + only('light !storm', '7-18', `<div class="at" style="left:985px;top:178px">${[0, 1, 2, 3, 4, 5, 6].map((i) => `<div class="flock" style="animation-delay:-${(i * 0.42 + (i % 2) * 0.2).toFixed(2)}s">${`<div class="at" style="top:${(i * 7) % 19}px">${beasts.bird(i % 3 ? '#e8e6da' : '#8a94a0', { k: 1.25, wait: i * 0.13, glides: false })}</div>`}</div>`).join('')}</div>`)
    + only('summer dry', '11-21', put(1052, -2, stay(ices, 1.05)) + put(1096, -2, stay(stander(LOOKS.gold, { apron: true }), 1.12), true))
    + only('hot', '9-20', put(873, 0, stay(hydrant, 1.15) + `<div class="one" style="animation-duration:420ms">${stay(spray(66))}</div><div class="two" style="animation-duration:420ms">${stay(spray(58))}</div>`) + go(898, 1016, -4, 62, child('pink'), { way: 'fetch', left: false }) + go(912, 1010, -8, 54, child('gold'), { way: 'fetch', after: 0.5, left: false }))
    + only('warm dry', '16-22', put(560, -7, stay(chess('green', 'gold'))))
    + only('', '6-20', go(-40, 1384, -4, 27, walker('blue'), { after: 0.12 }))
    + only('', '8-21', go(1384, -40, -6, 25, walker('green', { dogs: '#e6dcc4' }), { after: 0.52 }))
    + only('', '21-1', go(-40, 1384, -4, 24, walker('lilac'), { after: 0.55 }))
    + only('', '23-5', go(700, 470, -3, 30, beasts.rat(false), { way: 'sneak', after: 0.4 }))
    + drifting('linden', 230) + weather();
}

export default {
  id: 'bronx', name: 'Grand Concourse', where: 'At Joyce Kilmer Park, the Bronx', crop: 332, draw,
  text: '1930s apartment houses with corner windows, a mosaic of fish at one door, and the marble Lorelei fountain.',
  more: 'Pigeons circle above their coop on the roof.',
  flock: { x: 900, up: 210, w: 180, h: 95 },
  moments: [['Open hydrant on a hot day', { clock: 15, month: 7, weather: 'hot' }, 700], ['June evening at 8 PM', { clock: 20, month: 6, weather: 'normal' }, 540], ['Fall at 4 PM', { clock: 16, month: 10, weather: 'normal' }], ['Snow at 7 PM', { clock: 19, month: 2, weather: 'snow' }]],
};
