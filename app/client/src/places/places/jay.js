// Downtown Brooklyn: 370 Jay Street above its subway station, the old fire headquarters, and MetroTech Commons.
import { at, awning, bullets, c, cap, clock, columns, disc, fill, G, house, lamp, line, pane, pediment, poly, raw, rect, seg, sheet, shop, steps, tree, words } from '../draw.js';
import { backs, span, towers } from '../behind.js';
import { beasts, biker, bolts, chess, drifting, go, layer, LOOKS, only, put, stander, stay, turns, walker, weather } from '../life.js';
import { curb, roof, shadow, signal } from '../things.js';
import { COAL, paint } from '../light.js';

/** 370 Jay Street: a plain block of white limestone, with its windows flush in the wall and a hall below. */
function jay(s, x) {
  const w = 306, foot = 38, floors = 11, cols = 17, cell = (w - 10) / cols, row = 13.2, top = foot + floors * row + 5;
  s.add(fill(rect(x, 0, w, foot), 'glass'), `<g class="lamps">${raw(rect(x, 0, w, foot), '#ffe3a0', 1.2)}</g>`);
  // the way down to the trains
  for (const [px, side] of [[x + 52, 1], [x + 198, 1]]) s.add(fill(rect(px, 0, 56, 15), 'tar', 0), fill([0, 1, 2, 3].map((i) => rect(px + 3 + i * 10 * side, 9.4 - i * 3, 50 - i * 10, 3)).join(''), 'stone', 0), line(Array.from({ length: 9 }, (_, i) => seg([px + 3 + i * 6.3, 0], [px + 3 + i * 6.3, 15])).join('') + seg([px, 15.6], [px + 56, 15.6]), 1.5, 'steel'), line(seg([px, 15.6], [px + 56, 15.6]), 2.4, 'steel'));
  s.add(fill(Array.from({ length: 8 }, (_, i) => rect(x + (i * (w - 11)) / 7, 0, 11, foot)).join(''), 'marble', 1.1));
  s.add(raw(rect(x + 72, 20.5, 162, 15.2), COAL, 1), raw(rect(x + 72.6, 33.6, 160.8, 1.1), '#f7f4e6'), words('Jay St-MetroTech', x + 127, 23.3, 11), bullets(['A', 'C', 'F', 'R'], x + 204.5, 27.1, 5.2, 12)); // one sign over the middle of the hall
  s.add(fill(rect(x, foot, w, top - foot), 'marble'), line(Array.from({ length: floors }, (_, f) => seg([x, foot + (f + 0.06) * row + 1], [x + w, foot + (f + 0.06) * row + 1])).join(''), 0.35));
  for (let f = 0; f < floors; f++) for (let i = 0; i < cols; i++) s.add(pane(x + 5 + i * cell + cell * 0.2, foot + 4.4 + f * row, cell * 0.6, row * 0.58));
  s.add(fill(rect(x - 1.5, top - 1, w + 3, 3.4), 'tar', 1), fill(rect(x + 110, top + 2, 86, 11), 'stone', 1), shadow(rect(x + w - 5, foot, 5, top - foot) + rect(x, top - 7, w, 6) + rect(x, foot - 5, w, 5)));
  roof(s, 'cooler', x + 18, top + 2); roof(s, 'cooler', x + 50, top + 2); roof(s, 'aerial', x + 160, top + 13); roof(s, 'solar', x + 216, top + 2);
  for (const px of [x + 92, x + 246]) s.add(line(seg([px, 65], [px + 22, 80]), 1.8), fill(`M${px + 2} ${G - 66.4}l17 -11.6v21l-17 11.6Z`, '#6b3fa0', 1));
  s.snow(cap(x - 1, x + w + 1, top + 2, 4), cap(x + 110, x + 196, top + 13, 3));
}

const round = (x, up, w, h) => `M${x} ${G - up}V${G - up - h + w / 2}a${w / 2} ${w / 2} 0 0 1 ${w} 0V${G - up}Z`;
/** The headquarters of Brooklyn's fire department, from 1892: a great round arch, a tower, and roofs of red tile. */
function firehouse(s, x) {
  const w = 104, tower = 36;
  s.add(fill(rect(x + tower, 0, w - tower, 126), 'brown'), fill(rect(x + tower, 0, w - tower, 30), '#a88c70'), line([8, 16, 24].map((up) => seg([x, up], [x + w, up])).join(''), 0.6));
  s.add(fill(`M${x + tower + 4} ${G}V${G - 18}a30 28 0 0 1 60 0V${G}Z`, '#a88c70', 1.2), fill(`M${x + tower + 11} ${G}V${G - 17}a23 22 0 0 1 46 0V${G}Z`, 'ox', 1.2), line(seg([x + tower + 34, 0], [x + tower + 34, 38]) + seg([x + tower + 11, 17], [x + tower + 57, 17]), 1), line(Array.from({ length: 9 }, (_, i) => { const a = (i / 8) * Math.PI; return `M${x + tower + 34 - Math.cos(a) * 23} ${G - 18 - Math.sin(a) * 21.4}L${x + tower + 34 - Math.cos(a) * 30} ${G - 18 - Math.sin(a) * 27.6}`; }).join(''), 0.8));
  for (const up of [54, 78]) s.add([0, 1, 2].map((i) => pane(x + tower + 8 + i * 18.6, up, 13, 16)).join(''), fill(rect(x + tower, up - 4, w - tower, 3), 'tan', 0.7));
  s.add([0, 1, 2].map((i) => `<path class="w" d="${round(x + tower + 8 + i * 18.6, 102, 13, 19)}"/>`).join(''), fill(rect(x + tower, 97, w - tower, 3), 'tan', 0.7));
  // the steep roof with its dormer
  s.add(fill(poly([x + tower - 2, 126], [x + tower + 20, 174], [x + tower + 48, 174], [x + w + 2, 126]), '#a8452f'), line([138, 150, 162].map((up) => seg([x + tower + (up - 126) * 0.44, up], [x + w + 1 - (up - 126) * 0.42, up])).join(''), 0.6), fill(poly([x + tower + 22, 126], [x + tower + 22, 144], [x + tower + 34, 157], [x + tower + 46, 144], [x + tower + 46, 126]), 'brown', 1.1), pane(x + tower + 28, 129, 12, 13));
  s.add(fill(poly([x + w - 9, 84], [x + w + 2, 84], [x + w, 73], [x + w - 4, 73]), 'tan', 0.9), fill(rect(x + w - 9, 84, 11, 58), 'brown', 1.1), fill(poly([x + w - 10.6, 142], [x + w - 3.5, 158], [x + w + 3.6, 142]), '#a8452f', 1));
  // the lookout
  s.add(fill(rect(x, 0, tower, 180), 'brown'), fill(rect(x, 0, tower, 30), '#a88c70'), line([8, 16, 24].map((up) => seg([x, up], [x + tower, up])).join(''), 0.6), fill(rect(x + 11, 0, 14, 24), 'wood', 1), pane(x + 12, 48, 12, 18), pane(x + 12, 78, 12, 18), fill(rect(x - 1.6, 106, tower + 3.2, 4), 'tan', 0.8), line(seg([x, 118], [x + tower, 118]) + Array.from({ length: 7 }, (_, i) => seg([x + 3 + i * 5, 110], [x + 3 + i * 5, 118])).join(''), 0.9), `<path class="w" d="${disc(x + tower / 2, 134, 9)}"/>`, line(disc(x + tower / 2, 134, 12) + seg([x + tower / 2 - 9, 134], [x + tower / 2 + 9, 134]), 0.9), raw(round(x + 6, 156, 9, 18) + round(x + 21, 156, 9, 18), '#274247', 1));
  s.add(fill(rect(x - 2, 178, tower + 4, 4), 'tan', 0.9), fill(poly([x - 4, 182], [x + tower / 2, 220], [x + tower + 4, 182]), '#a8452f'), line(seg([x + tower / 2, 220], [x + tower / 2, 230]), 1.5));
  s.snow(fill(poly([x + 3, 190], [x + tower / 2, 223], [x + tower - 3, 190], [x + tower / 2, 200]), 'snow'), cap(x + tower + 20, x + tower + 48, 174, 3));
}

/** The Wunsch Building, a church from 1847: a brick temple between tall halls of the campus. */
function wunsch(s, x) {
  const w = 150;
  s.add(fill(rect(x, 0, w, 62), '#b5583f'), line([14, 28, 42].map((up) => seg([x, up], [x + w, up])).join(''), 0.3), fill(rect(x, 0, w, 9), 'brown', 1));
  for (const px of [x, x + 36, x + w - 45, x + w - 9]) s.add(fill(rect(px, 9, 9, 53), 'brown', 1));
  for (const px of [x + 13, x + w - 33]) s.add(fill(rect(px - 1, 13, 22, 42), 'brown', 1), pane(px + 3, 16, 14, 34), line(seg([px + 10, 16], [px + 10, 50]) + [24, 33, 42].map((up) => seg([px + 3, up], [px + 17, up])).join(''), 0.8));
  s.add(fill(rect(x + 45, 9, 60, 53), '#59342a', 1), fill(rect(x + 66, 9, 18, 34), 'wood', 1), pane(x + 68, 46, 14, 9), `<g class="lamps">${raw(rect(x + 45, 9, 60, 53), '#ffc96a40')}</g>`);
  columns(s, { x: x + 42, w: 66, up: 9, h: 53, count: 2, wide: 8, color: 'brown', order: 'doric' });
  s.add(steps(x + 45, 60, 3, 3, 3, 'brown'), fill(rect(x - 3, 61, w + 6, 7), 'brown'));
  pediment(s, x - 1, w + 2, 68, 25, 'cream', '#b5583f');
}
/** A white hall of the campus. */
function hall(s, x) {
  house(s, { x, w: 158, floors: 4, cols: 7, storey: 27, shop: 40, wall: 'marble', fat: 0.8, tall: 0.62, split: false, panes: 2, sill: null, coolers: 0, crown: 'stone', courses: true, margin: 5, roof: [['solar', 10], ['solar', 78]] });
  s.add(fill(rect(x + 5, 0, 148, 33), 'glass'), `<g class="lamps">${raw(rect(x + 5, 0, 148, 33), '#ffe3a0', 1.2)}</g>`, line(Array.from({ length: 11 }, (_, i) => seg([x + 5 + i * 14.8, 0], [x + 5 + i * 14.8, 33])).join('') + seg([x + 5, 22], [x + 153, 22]), 0.9));
}
/** The red gable of steel before its door, on two posts. */
function gate(s, x) { const d = seg([x + 40, 30], [x + 118, 30], [x + 79, 66], [x + 40, 30]) + seg([x + 79, 30], [x + 79, 66]) + seg([x + 59, 48], [x + 99, 48]) + seg([x + 46, 0], [x + 46, 30]) + seg([x + 112, 0], [x + 112, 30]); s.add(line(d, 6), line(d, 3.4, 'red')); }

/** Red chairs under the trees. */
const seat = (x, flip = 1) => at(x, 0, line('M-8 0L-5 -9H6L8 0M-5 -8L-11 -20M7 -12H-7M6 -12V-9', 4.4) + line('M-8 0L-5 -9H6L8 0M-5 -8L-11 -20M7 -12H-7M6 -12V-9', 2.6, 'red'), 1.05, flip);
/** Somebody who leans back in one, with a book. */
const reader = (who) => { const look = LOOKS[who], b = (color) => paint(color, 'body'), ink = (d, color, wide) => `<path d="${d}" fill="none" stroke="${COAL}" stroke-width="${wide + 1.9}" stroke-linecap="round" stroke-linejoin="round"/><path d="${d}" fill="none" stroke="${b(color)}" stroke-width="${wide}" stroke-linecap="round" stroke-linejoin="round"/>`;
  return ink('M-3 -11L6 -13L11 -2', look.legs, 2.7) + `<path d="M-10 -21Q-7 -24 -4 -21L-0.6 -10H-7Z" fill="${b(look.top)}" stroke="${COAL}" stroke-width="1.1"/>` + ink('M-6 -19L-1 -14.6L3 -17', look.skin, 2) + `<path d="M1 -17.6l7 -3.6l1 3.4l-7 3.4z" fill="${b('#f1e8d0')}" stroke="${COAL}" stroke-width=".9"/><circle cx="-8.6" cy="-26" r="3.7" fill="${b(look.skin)}" stroke="${COAL}" stroke-width="1.1"/><path d="M-12.4 -24.6Q-13.4 -30 -9 -30.2Q-5.4 -30.4 -5 -27.6Q-8 -28.4 -9.6 -26.6Q-10.2 -24.4 -12.4 -24.6Z" fill="${b(look.hair)}" stroke="${COAL}" stroke-width=".7"/>`; };
/** A small robot from the laboratory. It follows its student. */
const robot = (pose) => { const b = (color) => paint(color, 'body'); return `<path d="M5 -17V-25" stroke="${b('#9a9f97')}" stroke-width="1.4"/><circle cx="5" cy="-26" r="1.9" fill="${pose ? '#ffcb2e' : b('#cf4a34')}" stroke="${COAL}" stroke-width=".9"/><path d="M-10 -5V-15Q-10 -17.4 -7.6 -17.4H7.6Q10 -17.4 10 -15V-5Z" fill="${b('#f3f1e6')}" stroke="${COAL}" stroke-width="1.2"/><path d="M0 -14.6H10V-9H0Z" fill="#274247" stroke="${COAL}" stroke-width=".9"/><circle cx="4" cy="-11.8" r="1.3" fill="#8fe0e6"/><circle cx="8" cy="-11.8" r="1.3" fill="#8fe0e6"/><path d="M-10 -8.6H10" stroke="${b('#6b3fa0')}" stroke-width="2"/>${[-6.6, 0, 6.6].map((x) => `<circle cx="${x}" cy="-3" r="3" fill="${b('#454a46')}" stroke="${COAL}"/><path d="M${x} ${pose ? -5 : -3}v${pose ? 4 : 0}h${pose ? 0 : 2}" stroke="${b('#dedccb')}" stroke-width=".9"/>`).join('')}`; };

function draw() {
  const back = sheet(), high = sheet(), red = sheet(), s = sheet(), front = sheet(), F = 'mid';
  back.add(span(282, 584, 196, 92), towers([[486, 30, 176, 'plain'], [668, 34, 214, 'steps'], [826, 36, 232, 'mast'], [980, 40, 220, 'plain'], [1080, 34, 224, 'steps'], [1230, 36, 236, 'mast']], { farther: true }));
  back.add(towers([[334, 36, 202, 'tank'], [440, 36, 168, 'steps'], [626, 36, 184, 'tank'], [670, 40, 208, 'mast'], [716, 34, 180, 'plain'], [796, 40, 212, 'steps'], [848, 38, 180, 'tank'], [892, 42, 190, 'plain'], [942, 40, 226, 'steps'], [1066, 40, 200, 'plain'], [1112, 54, 176, 'tank'], [1176, 46, 230, 'slant'], [1240, 50, 188, 'steps'], [1304, 44, 214, 'plain']], { low: 90 }));
  backs(back, 436, 760, 10, { low: 86, high: 126 });
  // the Brooklyn Tower, slender and dark
  const tall = [[60, 0, 120], [48, 120, 66], [36, 186, 58], [22, 244, 40]];
  for (const [w, up, h] of tall) high.add(fill(rect(762 - w / 2, up, w, h), '#4c4540', 1, F), line(Array.from({ length: Math.round(w / 6) - 1 }, (_, i) => seg([762 - w / 2 + (i + 1) * (w / Math.round(w / 6)), up], [762 - w / 2 + (i + 1) * (w / Math.round(w / 6)), up + h])).join(''), 0.8, '#b08a5a'), Array.from({ length: Math.floor(h / 18) }, (_, i) => [0, 2, 4].filter((j) => j * 2 < Math.round(w / 6)).flatMap((j) => [-1, 1].map((side) => pane(760 + side * (w / 2 - (j + 0.5) * (w / Math.round(w / 6))), up + 6 + i * 18, 4, 9, 'far')))).flat().join(''));
  // the clock tower of the old Williamsburgh Savings Bank
  let top = house(high, { x: 1000, w: 62, floors: 12, cols: 6, storey: 12.4, shop: 6, wall: 'tan', kind: F, margin: 4, split: false, sill: null, fat: 0.44, coolers: 0, crown: 'tan' });
  top = house(high, { x: 1010, w: 42, floors: 1, cols: 4, storey: 11, shop: 26, foot: top, wall: 'tan', kind: F, margin: 3, split: false, sill: null, fat: 0.44, coolers: 0, crown: 'tan', parapet: 3 });
  high.add(clock(1031, top - 24.4, 10.4), fill(rect(1020, top, 22, 12), 'tan', 1, F), fill(`M1018 ${G - top - 12}Q1018 ${G - top - 28} 1031 ${G - top - 30}Q1044 ${G - top - 28} 1044 ${G - top - 12}Z`, 'yellow', 1, F), line(seg([1031, top + 30], [1031, top + 38]), 1.3));
  // halls of red brick behind the temple
  house(red, { x: 926, w: 210, floors: 5, cols: 12, storey: 25, shop: 14, wall: 'ox', kind: F, margin: 6, split: false, sill: 'tan', fat: 0.5, coolers: 0, crown: 'tan' });

  jay(s, 6);
  firehouse(s, 326);
  // a low café at the edge of the square
  s.add(fill(rect(440, 0, 268, 52), 'stone'), fill(rect(436, 50, 276, 5), 'steel'));
  shop(s, { x: 442, w: 264, h: 48, board: 'tar', stripe: 'steel', text: 'Office Hours Coffee', size: 13, bays: 8, door: 4, sells: 'cups' });
  roof(s, 'cooler', 470, 55); roof(s, 'vents', 540, 55); roof(s, 'garden', 632, 55);
  s.snow(cap(436, 712, 57, 3));
  wunsch(s, 966);
  hall(s, 1180); gate(front, 1180);

  for (const [x, h, seed] of [[738, 122, 4], [800, 130, 12], [862, 124, 21], [924, 128, 33]]) tree(front, x, h, { kind: 'cherry', seed, wide: 0.32, low: 0.36, trunk: 'brown' });
  tree(front, 1150, 84, { kind: 'linden', seed: 6 });
  front.add(only('!snow', '', seat(770) + seat(832, -1) + seat(892) + seat(908 + 40, -1), 'g'));
  lamp(front, 716, 0, 64); lamp(front, 1326, 0, 64);
  curb(front, ['hydrant', 322], ['bike', 456], ['bike', 484, 'blue'], ['basket', 706], ['planter', 984], ['planter', 1122], ['kiosk', 1172]);
  const paving = fill(rect(-4, -40, 1352, 40), 'path') + line([-13, -27].map((up) => seg([434, up], [1344, up])).join('') + Array.from({ length: 30 }, (_, i) => seg([440 + i * 32, 0], [440 + i * 32, -13]) + seg([456 + i * 32, -13], [456 + i * 32, -27])).join(''), 0.6)
    + fill(poly([-6, -10], [434, -10], [424, -40], [-6, -40]), '#5f9a6a', 1) + `<path d="M0 ${G + 25}H424" stroke="${c('trim')}" stroke-width="1.6" stroke-dasharray="16 14"/>` + `<g class="if" data-if="snow">${fill(rect(-4, -9, 1352, 10), 'snow', 0)}</g>`;
  return layer(back.done() + high.done() + red.done()) + bolts() + layer(s.done())
    + only('dry !cold', '9-20', put(832, 0, stay(reader('gold'), 1.06), true))
    + layer(front.done() + paving)
    + only('dry !cold', '9-20', put(770, 0, stay(reader('lilac'), 1.06)))
    + signal(434)
    + only('!snow', '7-21', go(-40, 1384, 0, 84, biker('rider', '#2f7f86'), { after: 0.2 }))
    + only('dry', '10-19', put(1070, -5, only('warm', '', stay(chess('office', 'pink'))) + only('cold', '', stay(chess('office', 'pink', true)))))
    + only('!storm !snow', '9-21', go(300, 1384, -9, 21, walker('red'), { after: 0.5 }) + go(262, 1346, -9, 21, turns(robot, 900, 1), { after: 0.5 }))
    + only('', '7-23', go(-40, 1384, -5, 26, walker('office'), { after: 0.2 }) + go(1384, -40, -7, 25, walker('blue'), { after: 0.36 }))
    + only('', '8-19', go(1384, -40, -4, 27, walker('green'), { after: 0.84 }))
    + only('', '23-2', go(1384, -40, -6, 24, walker('lilac'), { after: 0.3 }))
    + only('light !storm', '', put(880, -5, beasts.squirrel()))
    + only('light !storm', '7-18', [[560, 0], [590, 0.4]].map(([x, wait], i) => put(x, -5, `<div style="animation-delay:-${wait}s">${beasts.pigeon()}</div>`, i === 1)).join(''))
    + only('dark', '23-5', go(720, 440, -3, 30, beasts.rat(true), { way: 'sneak', after: 0.4 }))
    + drifting('cherry', 230) + weather();
}

export default {
  id: 'jay', name: 'Downtown Brooklyn', where: 'Jay Street and MetroTech Commons', crop: 186, draw,
  text: '370 Jay Street above its subway station, and the old fire headquarters.',
  more: 'Red chairs stand under the trees of MetroTech Commons, and the small robot belongs to a student.',
  moments: [['Blossom in April', { clock: 13, month: 4, weather: 'normal' }, 690], ['Robot in October', { clock: 11, month: 10, weather: 'normal' }, 640], ['Windows at 7 PM', { clock: 19, month: 12, weather: 'normal' }, 0], ['Snow at 9 AM', { clock: 9, month: 1, weather: 'snow' }, 690]],
};
