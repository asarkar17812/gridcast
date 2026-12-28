// Penn Station: the colonnade of Moynihan Train Hall, the round Garden above the tracks, the glass entrance on 33rd Street,
// and the Empire State Building one avenue on.
import { awning, c, cap, columns, disc, even, fill, G, house, lamp, line, pane, poly, raw, rect, seg, sheet, shop, station, steps, tree, words } from '../draw.js';
import { backs, towers } from '../behind.js';
import { beasts, bolts, go, layer, LOOKS, only, put, runner, stander, stay, steam, turns, walker, weather } from '../life.js';
import { curb, roof, shadow, signal, stack } from '../things.js';
import { COAL } from '../light.js';

/** The old post office: a flight of steps, twenty columns, and a pavilion at each end. */
function farley(s, x) {
  const w = 404, base = 21;
  s.add(steps(x + 44, w - 88, 7, 3, 1.6, 'lime'));
  s.add(fill(rect(x + 40, base, w - 80, 74), '#a89c80'), pane2(x + 48, base + 6, w - 96));
  columns(s, { x: x + 44, w: w - 88, up: base, h: 72, count: 16, wide: 8, color: 'marble' });
  for (const px of [x, x + w - 46]) {
    s.add(fill(rect(px, 0, 46, base + 74), 'lime'), line([10, 20].map((up) => seg([px, up], [px + 46, up])).join(''), 0.6), fill(`M${px + 14} ${G - base}V${G - base - 36}a9 9 0 0 1 18 0V${G - base}Z`, 'glass'), `<path class="w" d="M${px + 14} ${G - base}V${G - base - 36}a9 9 0 0 1 18 0V${G - base}Z"/>`, line(seg([px + 23, base], [px + 23, base + 44]) + seg([px + 14, base + 34], [px + 32, base + 34]), 0.9), fill(rect(px + 3, base, 5, 72) + rect(px + 38, base, 5, 72), 'marble', 0.8));
  }
  s.add(fill(rect(x - 3, base + 73, w + 6, 13), 'lime'), line(seg([x - 3, base + 77], [x + w + 3, base + 77]), 0.6), fill(rect(x - 6, base + 86, w + 12, 4), 'trim'), fill(Array.from({ length: 34 }, (_, i) => rect(x + 2 + i * 12, base + 83, 5, 3)).join(''), 'trim', 0.5));
  s.add(fill(rect(x + 4, base + 90, w - 8, 15), 'lime'), Array.from({ length: 19 }, (_, i) => pane(x + 14 + i * 20.4, base + 93, 9, 8)).join(''), fill(rect(x + 1, base + 104, w - 2, 4), 'trim'));
  // the glass roof of the train hall behind it
  s.snow(cap(x, x + w, base + 108, 5), cap(x - 6, x + w + 6, base + 90, 2.6), fill(rect(x + 46, 0, w - 92, 3), 'snow', 0));
}
const pane2 = (x, up, w) => Array.from({ length: 16 }, (_, i) => pane(x + 3 + (i * w) / 16, up, w / 16 - 9, 26) + pane(x + 3 + (i * w) / 16, up + 34, w / 16 - 9, 20)).join('');
/** The skylights of the train hall: four bows of glass and steel. */
const vaults = (x) => { let d = '', bars = ''; for (let i = 0; i < 4; i++) { const a = x + i * 62; d += `M${a} ${G - 126}Q${a + 31} ${G - 166} ${a + 62} ${G - 126}Z`; for (const p of [0.2, 0.4, 0.6, 0.8]) bars += seg([a + 62 * p, 126], [a + 62 * p, 126 + 160 * p * (1 - p) * 0.5]); } return fill(d, '#a9cdd4', 1.1) + `<g class="lamps">${raw(d, '#ffe3a0', 1.1)}</g>` + line(bars, 0.7); };

/** Madison Square Garden: a drum of concrete ribs. */
function garden(s, x) {
  const w = 268, top = 142, half = w / 2, mid = x + half, rib = (part) => mid + Math.sin(part * 1.42) * (half / Math.sin(1.42));
  s.add(fill(rect(x + 8, 0, w - 16, 40), 'glass'), `<g class="lamps">${raw(rect(x + 8, 0, w - 16, 36), '#f7c873', 1.2)}</g>`, line(Array.from({ length: 13 }, (_, i) => seg([rib(-0.94 + i * 0.1567), 0], [rib(-0.94 + i * 0.1567), 40])).join(''), 1.1));
  s.add(fill(`M${x} ${G - 36}V${G - top}Q${mid} ${G - top - 13} ${x + w} ${G - top}V${G - 36}Q${mid} ${G - 25} ${x} ${G - 36}Z`, '#d9c3a6'));
  s.add(line(Array.from({ length: 27 }, (_, i) => { const part = -1 + i / 13, bow = Math.cos(part * 1.5); return `M${rib(part).toFixed(1)} ${(G - 37 + 5.5 * bow).toFixed(1)}V${(G - top - 6.5 * bow).toFixed(1)}`; }).join(''), 0.8));
  s.add(fill(`M${x - 4} ${G - top + 2}V${G - top - 9}Q${mid} ${G - top - 23} ${x + w + 4} ${G - top - 9}V${G - top + 2}Q${mid} ${G - top - 11} ${x - 4} ${G - top + 2}Z`, 'trim'), fill(`M${x - 4} ${G - 32}V${G - 43}Q${mid} ${G - 32} ${x + w + 4} ${G - 43}V${G - 32}Q${mid} ${G - 21} ${x - 4} ${G - 32}Z`, 'trim'));
  // the big screen above the doors: basketball is played here
  const ball = (color) => even(mid, 67, `<circle r="11" fill="${color}" stroke="${COAL}" stroke-width="1.2"/>${line('M-11 0H11M0 -11V11M-7.6 -8q7.6 8 0 16M7.6 -8q-7.6 8 0 16', 1)}`);
  s.add(fill(rect(mid - 44, 48, 88, 38), 'tar'), raw(rect(mid - 40, 52, 80, 30), '#2f7f86'), ball('#ee7b24'), `<g class="lamps">${raw(rect(mid - 40, 52, 80, 30), '#3fb0b8')}${ball('#ff9a3c')}</g>`, line(rect(mid - 44, 48, 88, 38), 1.2));
  s.snow(fill(`M${x - 4} ${G - top - 8}V${G - top - 13}Q${mid} ${G - top - 28} ${x + w + 4} ${G - top - 13}V${G - top - 8}Q${mid} ${G - top - 22} ${x - 4} ${G - top - 8}Z`, 'snow', 1));
}

/** The entrance on 33rd Street: a sail of glass on slim masts. */
function gateway(s, x) {
  const shell = `M${x} ${G}L${x + 14} ${G - 98}Q${x + 64} ${G - 82} ${x + 132} ${G - 56}L${x + 126} ${G - 44}Q${x + 70} ${G - 62} ${x + 34} ${G - 60}L${x + 30} ${G}Z`;
  s.add(fill(rect(x + 30, 0, 92, 14), 'tar', 0), fill([0, 1, 2, 3].map((i) => rect(x + 36 + i * 10, 9 - i * 2.6, 84 - i * 10, 2.6)).join(''), 'stone', 0), line(seg([x + 34, 15], [x + 122, 15]) + seg([x + 122, 0], [x + 122, 15]) + Array.from({ length: 11 }, (_, i) => seg([x + 38 + i * 8, 0], [x + 38 + i * 8, 15])).join(''), 1.4, 'steel'));
  s.add(line(seg([x + 62, 0], [x + 62, 76]) + seg([x + 108, 0], [x + 108, 58]), 3.4), line(seg([x + 62, 0], [x + 62, 76]) + seg([x + 108, 0], [x + 108, 58]), 1.6, 'stone'));
  s.add(fill(shell, '#a9cdd4', 1.4), `<g class="lamps">${raw(shell, '#ffe7ae', 1.4)}</g>`, line(`M${x + 7} ${G - 53}L${x + 32} ${G - 36}M${x + 3} ${G - 28}L${x + 31} ${G - 18}M${x + 11} ${G - 78}L${x + 34} ${G - 60}M${x + 38} ${G - 91}L${x + 52} ${G - 61}M${x + 64} ${G - 82}L${x + 74} ${G - 59}M${x + 90} ${G - 72}L${x + 96} ${G - 55}M${x + 112} ${G - 64}L${x + 114} ${G - 49}`, 0.9));
  s.add(station(x + 79, 12.5, 84, '34 St–Penn Station', ['1', '2', '3', 'A', 'C', 'E'], { size: 9 }));
  s.snow(fill(`M${x + 14} ${G - 97}Q${x + 64} ${G - 81} ${x + 132} ${G - 55}L${x + 131} ${G - 60}Q${x + 64} ${G - 88} ${x + 13} ${G - 103}Z`, 'snow', 1));
}

/** The Empire State Building. After dark its top is lit. */
function empire(s, x) {
  const F = 'mid', part = (w, up, h, cols, rows) => { s.add(fill(rect(x - w / 2, up, w, h), 'stone', 1.1, F)); const step = (w - 6) / cols; for (let r = 0; r < rows; r++) for (let i = 0; i < cols; i++) s.add(pane(x - w / 2 + 3 + step * i + step * 0.22, up + 5 + (r * (h - 7)) / rows, step * 0.56, ((h - 7) / rows) * 0.62)); };
  part(98, 0, 92, 10, 7); part(76, 92, 42, 8, 4); part(56, 134, 92, 6, 9);
  s.add(line([-10, 10].map((dx) => seg([x + dx, 134], [x + dx, 226])).join(''), 0.8));
  const crown = rect(x - 21, 226, 42, 13) + rect(x - 16, 239, 32, 9), mast = `M${x - 9} ${G - 248}L${x - 7} ${G - 276}Q${x} ${G - 290} ${x + 7} ${G - 276}L${x + 9} ${G - 248}Z`;
  s.add(fill(crown, 'stone', 1.1), fill(mast, 'marble', 1.1), `<g class="lamps">${raw(crown + mast, '#fff3c4', 1.1)}</g>`, line(seg([x - 3, 248], [x - 2.4, 276]) + seg([x + 3, 248], [x + 2.4, 276]), 0.8), line(seg([x, 282], [x, 326]), 1.8), line(seg([x - 2.4, 296], [x + 2.4, 296]) + seg([x - 2, 304], [x + 2, 304]), 1.1));
  s.snow(cap(x - 38, x + 38, 134, 3), cap(x - 28, x + 28, 226, 2.6), cap(x - 21, x + 21, 239, 2));
}

const suitcase = (color) => `<path d="M-13 -13.4L-9.4 -17.6L-4 -13" fill="none" stroke="${COAL}" stroke-width="1.2"/><path d="M-19 -13.6h8.4v11h-8.4z" fill="${c(color, 'body')}" stroke="${COAL}" stroke-width="1.1"/><path d="M-16.6 -13.6v11M-13 -13.6v11" stroke="${COAL}" stroke-width=".6"/><circle cx="-17.4" cy="-1.4" r="1.4" fill="${COAL}"/><circle cx="-12" cy="-1.4" r="1.4" fill="${COAL}"/>`;
/** Somebody who has a train to catch. */
const traveler = (who, color) => walker(who, { extra: suitcase(color) });
const cart = `<path d="M-20 -8V-24H18V-8Z" fill="${c('marble')}" stroke="${COAL}" stroke-width="1.2"/><path d="M-20 -19H18" stroke="${c('red')}" stroke-width="3"/><circle cx="-11" cy="-4.6" r="4" fill="${c('tar')}" stroke="${COAL}"/><circle cx="9" cy="-4.6" r="4" fill="${c('tar')}" stroke="${COAL}"/><path d="M-1 -24V-46" stroke="${COAL}" stroke-width="1.8"/><path d="M-25 -44Q-20 -57 -1 -58Q18 -57 23 -44Z" fill="${c('yellow')}" stroke="${COAL}" stroke-width="1.2"/><path d="M-10 -44Q-8 -56 -1 -58Q6 -56 8 -44Z" fill="${c('steel')}" stroke="${COAL}" stroke-width="1.1"/>${[0, 1, 2].map((i) => `<path d="M${-15 + i * 6.4} -26.6q-2.6 -3 0 -4.4q1.6 -.6 2 1.4q.6 -2 2.2 -1.2q2.4 1.6 -.2 4.2z" fill="none" stroke="${c('wood')}" stroke-width="1.5"/>`).join('')}`;

function draw() {
  const back = sheet(), s = sheet(), front = sheet();
  back.add(towers([[40, 50, 182, 'plain'], [118, 30, 236, 'mast'], [206, 34, 200], [304, 46, 232, 'steps'], [452, 50, 194, 'tank'], [520, 40, 216, 'steps'], [592, 54, 186, 'plain'], ['vanderbilt', 690, 268], [828, 40, 216, 'plain'], [936, 40, 224, 'steps'], [1052, 36, 236, 'mast'], [1150, 40, 226, 'plain'], [1250, 50, 206, 'steps']], { farther: true }));
  back.add(towers([[4, 56, 170, 'tank'], [72, 40, 206, 'steps'], ['yorker', 166, 216], ['yards', 256, 252], [306, 40, 188, 'plain'], [354, 44, 214, 'mast'], [406, 38, 176, 'tank'], [708, 34, 200, 'plain'], [820, 34, 184, 'tank'], ['chrysler', 886, 262], [1062, 44, 194, 'steps'], [1112, 60, 160, 'tank'], [1184, 44, 212, 'steps'], [1236, 56, 178, 'plain'], [1300, 48, 218, 'peak']], { low: 92 }));
  backs(back, 818, 958, 3, { low: 96, high: 138 }); backs(back, 1050, 1350, 8);
  back.add(vaults(92));
  empire(back, 1002);
  farley(s, 14);
  garden(s, 458);
  house(s, { x: 742, w: 76, floors: 4, cols: 3, storey: 32, shop: 40, wall: 'ox', lintel: 'tan', sill: 'tan', cornice: 'wood', roof: [['aerial', 6], ['hatch', 42]] }); shop(s, { x: 742, w: 76, board: 'steel', stripe: 'yellow', text: 'Track 8 Pizza', size: 11, sells: 'pizza' });
  // low shops, one floor high
  s.add(fill(rect(1066, 0, 266, 52), 'cream'), fill(rect(1062, 50, 274, 5), 'steel'));
  shop(s, { x: 1068, w: 88, h: 48, board: 'red', stripe: 'red', text: 'All Aboard', size: 13, door: 1, sells: 'trains' }); shop(s, { x: 1156, w: 88, h: 48, board: 'blue', text: 'Carried Away', size: 13, door: 2, sells: 'bags' }); shop(s, { x: 1244, w: 86, h: 48, board: 'steel', stripe: 'steel', text: '5:15 Deli', size: 13, crates: true, door: 0, sells: 'bread' });
  roof(s, 'cooler', 1092, 55); roof(s, 'vents', 1174, 55); roof(s, 'dish', 1228, 55); roof(s, 'cooler', 1284, 55);
  s.snow(cap(1062, 1336, 55, 5));
  gateway(front, 836);
  tree(front, 438, 76, { kind: 'linden', seed: 4 }); tree(front, 1046, 60, { kind: 'linden', seed: 12 });
  lamp(front, 734, 0, 64);
  curb(front, ['mailbox', 394], ['mailbox', 412], ['basket', 458], ['papers', 676], ['kiosk', 828], ['hydrant', 1066], ['bike', 1322]);

  const street = fill(rect(-4, -40, 1352, 40), '#8f938b') + fill(rect(-4, -9, 1352, 9), 'path', 1) + `<path d="M0 ${G + 25}H1344" stroke="${c('trim')}" stroke-width="1.8" stroke-dasharray="26 20"/>` + `<g class="if" data-if="snow">${fill(rect(-4, -9, 1352, 10), 'snow', 0)}</g>`;
  const busy = '7-9,16-19'; // when most people hurry
  return layer(back.done()) + bolts() + layer(s.done() + front.done() + street)
    + only('', '8-21', put(504, -4, stay(cart, 1.08) + steam(-10, -30, 0) + steam(2, -32, 1.6)) + put(537, -4, only('warm', '', stay(stander(LOOKS.green, { apron: true }))) + only('cold', '', stay(stander(LOOKS.green, { coat: true }))), true))
    + stack(988) + signal(1056)
    + only('light !storm', '7-18', [[120, 0], [146, 0.4], [300, 0.7]].map(([x, wait], i) => put(x, -3, `<div style="animation-delay:-${wait}s">${beasts.pigeon()}</div>`, i === 1)).join(''))
    + only('', '5-23,0-0', go(-40, 1384, -4, 34, traveler('office', 'red'), { after: 0.72 }))
    + only('', '6-22', go(1384, -40, -6, 31, traveler('pink', 'yellow'), { after: 0.42 }))
    + only('', busy, go(-40, 1384, -7, 39, walker('gold', { ms: 520 }), { after: 0.16 }) + go(1384, -40, -3, 37, walker('blue', { ms: 540 }), { after: 0.72 }))
    + only('', '1-4', go(-40, 1384, -4, 24, traveler('lilac', 'blue'), { after: 0.5 }))
    + only('', '23-5', go(1040, 780, -3, 30, beasts.rat(true), { way: 'sneak', after: 0.36 }))
    + weather();
}

export default {
  id: 'penn', name: 'Penn Station', where: 'From Eighth Avenue to Seventh, Manhattan', crop: 806, draw,
  text: 'The round arena above the tracks is Madison Square Garden, and the glass entrance is on 33rd Street. More people hurry by at rush hour.',
  more: 'On the left are the columns of Moynihan Train Hall.',
  moments: [['Rush hour at 8 AM', { clock: 8, month: 5, weather: 'normal' }, 420], ['Empire State at 9 PM', { clock: 21, month: 9, weather: 'normal' }], ['Snow at 5 PM', { clock: 17, month: 1, weather: 'snow' }, 0], ['Pizza rat at 2 AM', { clock: 2, month: 7, weather: 'normal' }]],
};
