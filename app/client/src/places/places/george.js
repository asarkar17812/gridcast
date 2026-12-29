// St. George on Staten Island: houses on the hill, Borough Hall with its clock, and the ferry on the Upper Bay.
import { at, bench, c, cap, clock, disc, fill, G, house, lamp, line, pane, poly, raw, rect, seg, sheet, shop, slope, station, tree, woods, words } from '../draw.js';
import { towers } from '../behind.js';
import { beasts, bolts, drifting, go, layer, only, put, stay, walker, weather } from '../life.js';
import { curb, gleam, meadow, roof } from '../things.js';
import { COAL } from '../light.js';

/** The ground, from the top of the hill down to the quay. */
const HILL = [[-6, 92], [110, 88], [230, 70], [350, 48], [470, 26], [560, 14], [700, 12], [812, 12]];
const ground = slope(HILL), lawn = (x) => ground(x) - 11;
const turf = Array.from({ length: 83 }, (_, i) => [i * 10 - 6, ground(i * 10 - 6)]);

const shingles = (x, up, w, h, step = 6) => { let d = ''; for (let row = 0; row * step < h - 2; row++) for (let i = 0; i * 8 + (row % 2) * 4 < w - 7; i++) d += `M${x + i * 8 + (row % 2) * 4} ${G - up - row * step - 4}q4 4 8 0`; return line(d, 0.5); };
const boards = (x, up, w, h, step = 5) => line(Array.from({ length: Math.floor(h / step) }, (_, i) => seg([x, up + (i + 1) * step], [x + w, up + (i + 1) * step])).join(''), 0.45);
const sash = (x, up, w = 13, h = 21) => fill(rect(x - 2.5, up - 2.5, w + 5, h + 5), 'trim', 0.9) + pane(x, up, w, h) + line(seg([x, up + h / 2], [x + w, up + h / 2]), 0.9);
/** A porch: posts, a railing, a roof. */
function porch(s, x, up, w, roof, h = 34) {
  s.add(fill(rect(x, up, w, 9), 'wood'), fill(Array.from({ length: Math.round(w / 24) + 1 }, (_, i) => rect(x + 1 + (i * (w - 5)) / Math.round(w / 24), up + 9, 3, h - 9)).join(''), 'trim', 0.9), line(seg([x, up + 19], [x + w, up + 19]) + Array.from({ length: Math.floor(w / 5) }, (_, i) => seg([x + 3 + i * 5, up + 9], [x + 3 + i * 5, up + 19])).join(''), 1, 'trim'), fill(poly([x - 5, up + h], [x + 6, up + h + 11], [x + w - 6, up + h + 11], [x + w + 5, up + h]), roof));
  s.snow(cap(x + 2, x + w - 2, up + h + 9, 4));
}
/** The stone under a house, down to the ground where that falls. */
const footing = (s, x, w, up) => s.add(fill(poly([x, up + 3], [x + w, up + 3], [x + w, ground(x + w) - 2], [x, Math.min(up, ground(x)) - 2]), 'stone'));
/** A wooden house of the 1880s, with a gable and a round corner tower. */
function anne(s, x, up, wall, roof, trim) {
  footing(s, x + 1, 92, up);
  s.add(fill(rect(x + 72, up + 104, 9, 34), 'brick'));
  s.add(fill(rect(x, up, 94, 82), wall), boards(x, up + 4, 94, 40), shingles(x + 1, up + 46, 92, 34));
  s.add(fill(poly([x - 6, up + 80], [x + 40, up + 128], [x + 92, up + 128], [x + 102, up + 80]), roof), fill(poly([x + 26, up + 80], [x + 60, up + 122], [x + 94, up + 80]), trim), shingles(x + 42, up + 82, 34, 20), sash(x + 54, up + 86, 12, 17));
  s.snow(fill(poly([x + 22, up + 107], [x + 40, up + 131], [x + 92, up + 131], [x + 90, up + 126], [x + 62, up + 126], [x + 27, up + 85], [x + 26, up + 102]), 'snow'));
  s.add(sash(x + 40, up + 50), sash(x + 68, up + 50), sash(x + 66, up + 14), fill(rect(x + 38, up + 9, 17, 29), 'steel'));
  s.add(fill(rect(x - 16, up, 36, 100), wall), shingles(x - 15, up + 48, 34, 14), line(seg([x - 16, up + 44], [x + 20, up + 44]), 1), pane(x - 11, up + 16, 10, 21), pane(x + 4, up + 16, 10, 21), pane(x - 11, up + 66, 10, 20), pane(x + 4, up + 66, 10, 20), fill(rect(x - 19, up + 97, 42, 5), 'trim'), fill(`M${x - 21} ${G - up - 101}Q${x - 4} ${G - up - 116} ${x + 2} ${G - up - 146}Q${x + 8} ${G - up - 116} ${x + 25} ${G - up - 101}Z`, roof), line(seg([x + 2, up + 146], [x + 2, up + 156]), 1.4));
  s.snow(fill(`M${x - 13} ${G - up - 108}Q${x - 3} ${G - up - 119} ${x + 2} ${G - up - 147}Q${x + 7} ${G - up - 119} ${x + 17} ${G - up - 108}q-7 4 -15 0t-15 0Z`, 'snow'));
  porch(s, x + 22, up, 76, roof);
}
/** A low shingle house with one wide roof. */
function shingle(s, x, up, wall, roof) {
  footing(s, x + 1, 96, up);
  s.add(fill(rect(x + 14, up + 84, 9, 30), 'brick'), fill(rect(x, up, 98, 46), wall), shingles(x + 1, up + 2, 96, 42), fill(poly([x - 8, up + 44], [x + 26, up + 98], [x + 72, up + 98], [x + 106, up + 44]), roof), fill(poly([x + 24, up + 44], [x + 49, up + 86], [x + 74, up + 44]), wall), shingles(x + 34, up + 47, 30, 18), sash(x + 34, up + 50, 11, 16), sash(x + 53, up + 50, 11, 16));
  s.add(sash(x + 8, up + 14, 14, 20), sash(x + 76, up + 14, 14, 20), fill(rect(x + 42, up, 16, 30), 'ox'), pane(x + 45, up + 16, 10, 10));
  s.snow(fill(poly([x, up + 57], [x + 26, up + 101], [x + 72, up + 101], [x + 98, up + 57], [x + 84, up + 64], [x + 62, up + 92], [x + 36, up + 92], [x + 14, up + 64]), 'snow'));
}
/** Brick below, beams above. */
function tudor(s, x, up) {
  footing(s, x + 1, 84, up);
  s.add(fill(rect(x + 70, up + 80, 11, 34), 'brick'), fill(rect(x, up, 86, 40), 'brick'), fill(rect(x, up + 40, 86, 32), 'cream'), fill(poly([x - 6, up + 70], [x + 18, up + 104], [x + 72, up + 104], [x + 92, up + 70]), 'tar'), fill(poly([x + 2, up + 40], [x + 2, up + 72], [x + 26, up + 108], [x + 50, up + 72], [x + 50, up + 40]), 'cream'));
  s.add(line(seg([x + 14, up + 40], [x + 14, up + 88]) + seg([x + 38, up + 40], [x + 38, up + 88]) + seg([x + 2, up + 72], [x + 50, up + 72]) + seg([x + 14, up + 72], [x + 26, up + 100], [x + 38, up + 72]) + seg([x + 62, up + 40], [x + 62, up + 70]) + seg([x + 62, up + 40], [x + 84, up + 70]), 2.6, 'wood'), pane(x + 18, up + 46, 16, 20), line(seg([x + 26, up + 46], [x + 26, up + 66]) + seg([x + 18, up + 56], [x + 34, up + 56]), 0.9), sash(x + 8, up + 12, 14, 18), sash(x + 60, up + 12, 14, 18), fill(`M${x + 33} ${G - up}v-22a8 8 0 0 1 16 0v22Z`, 'wood'));
  s.snow(fill(poly([x + 3, up + 76], [x + 26, up + 111], [x + 49, up + 76], [x + 43, up + 78], [x + 26, up + 103], [x + 9, up + 78]), 'snow'), cap(x + 34, x + 70, up + 104, 4));
}
/** Borough Hall, from 1906: brick and limestone, a steep roof, and a tower with a clock. */
function hall(s, x) {
  const up = 12;
  s.add(fill(rect(x - 6, up, 184, 7), 'stone'), fill(rect(x, up + 7, 172, 84), 'brick'), fill(rect(x, up + 7, 172, 26), 'lime'), line(seg([x, up + 16], [x + 172, up + 16]) + seg([x, up + 25], [x + 172, up + 25]), 0.6));
  s.add(fill(poly([x - 4, up + 94], [x + 12, up + 130], [x + 160, up + 130], [x + 176, up + 94]), 'copper'), fill(rect(x - 5, up + 89, 182, 7), 'trim'));
  for (let i = 0; i < 7; i++) { const wx = x + 9 + i * 23.4; if (i === 1) continue; s.add(fill(rect(wx - 2.5, up + 38, 17, 42), 'lime', 0.9), pane(wx, up + 41, 12, 34), line(seg([wx, up + 61], [wx + 12, up + 61]) + seg([wx + 6, up + 41], [wx + 6, up + 75]), 0.8), pane(wx + 1, up + 11, 10, 15)); }
  for (const i of [3, 5]) { const wx = x + 9 + i * 23.4; s.add(fill(poly([wx - 5, up + 96], [wx - 5, up + 112], [wx + 6, up + 121], [wx + 17, up + 112], [wx + 17, up + 96]), 'lime', 1), pane(wx + 1, up + 98, 10, 13)); }
  s.snow(cap(x + 58, x + 162, up + 130, 4));
  const t = x + 38;
  s.add(fill(rect(t - 19, up + 7, 38, 158), 'brick'), fill([-19, 14].map((dx) => rect(t + dx, up + 7, 5, 158)).join(''), 'lime', 0.9), pane(t - 5, up + 44, 10, 26), pane(t - 5, up + 84, 10, 22), fill(rect(t - 23, up + 117, 46, 5), 'trim'), clock(t, up + 142, 12), fill(rect(t - 24, up + 163, 48, 6), 'trim'), fill(rect(t - 14, up + 169, 28, 17), 'lime'), raw(rect(t - 9, up + 171, 6, 13) + rect(t + 3, up + 171, 6, 13), '#274247', 1), fill(poly([t - 18, up + 186], [t - 10, up + 206], [t - 4, up + 224], [t + 4, up + 224], [t + 10, up + 206], [t + 18, up + 186]), 'copper'), line(seg([t, up + 224], [t, up + 246]), 1.6), fill(`M${t} ${G - up - 245}h15l-4 4l4 4h-15Z`, 'blue', 0.9));
  s.snow(cap(t - 24, t + 24, up + 169, 3));
  s.add(fill([0, 1, 2].map((i) => rect(x + 74 - i * 5, up, 38 + i * 10, 9 - i * 3)).join(''), 'stone'), fill(rect(x + 84, up + 7, 18, 24), 'wood'));
}

/** The ferry looks the same from both ends. 300 long, on the water at zero. */
function ferry() {
  const box = (x, y, w, h) => `M${x} ${y}h${w}v${h}h${-w}z`, row = (y, from, to, w, h, gap) => { let d = ''; for (let x = from; x + w <= to; x += w + gap) d += box(x, y, w, h); return d; };
  const glass = row(-31, -112, 112, 11, 8, 5) + row(-46, -104, 104, 9, 8, 4);
  return fill('M-150 -16Q-146 -2 -132 6H132Q146 -2 150 -16Z', 'orange') + line('M-146 -9H146', 0.8) + fill('M-134 -16V-34H134V-16Z', 'orange') + `<path d="${box(-134, -28, 16, 12)}${box(118, -28, 16, 12)}" fill="${c('glass')}" stroke="${COAL}"/>` + fill('M-122 -34V-50H122V-34Z', 'orange') + fill(box(-128, -36, 256, 3) + box(-126, -52, 252, 3), 'trim', 1)
    + `<path d="${glass}" fill="${c('glass')}" stroke="${COAL}" stroke-width=".9"/><path class="lamps" d="${glass}" fill="#ffe08a" stroke="${COAL}" stroke-width=".9"/>`
    + [-1, 1].map((side) => `<g transform="scale(${side} 1)">${fill('M78 -52V-64H104L101 -52Z', 'orange', 1.1)}${fill(box(75, -67, 33, 3), 'trim', 1)}<path d="M82 -62h6v6h-6zM91 -62h9l-1.4 6H91z" fill="${c('glass')}" stroke="${COAL}" stroke-width=".9"/></g>`).join('') + fill('M-17 -52L-14 -76H14L17 -52Z', 'orange') + fill('M-14.6 -71H14.6L14 -76H-14Z', 'tar', 1) + line('M-50 -52V-84M50 -52V-84M-50 -78h8M50 -78h-8', 1.4) + `<g class="lamps"><circle cx="-50" cy="-84" r="2.4" fill="#fffbe8"/><circle cx="50" cy="-84" r="2.4" fill="#fffbe8"/></g>` + line(row(-20, -100, 100, 14, 0, 12).replace(/v0h-14z/g, ''), 1);
}
const liberty = fill('M-15 0L-13 -9H13L15 0Z', 'stone', 0.9, 'far') + fill('M-7 -9L-5.4 -34H5.4L7 -9Z', 'stone', 0.9, 'far') + fill('M-7 -34H7V-37H-7Z', 'stone', 0.9, 'far') + fill('M-5 -37Q-6 -54 -3.4 -61L-4.4 -64Q-5.4 -73 -7.6 -80L-5.4 -81Q-2 -73 -1.6 -65Q3 -65 4 -60Q6.4 -50 5.4 -37Z', 'copper', 0.9, 'far') + fill('M-2.6 -67a2.8 2.8 0 1 1 5.6 0a2.8 2.8 0 1 1 -5.6 0Z', 'copper', 0.9, 'far') + line('M-2.4 -69L-4 -72M0 -70L0 -73.6M2.6 -69L4.4 -72', 0.9) + `<path d="M-6.6 -80q-3.4 -4 0 -8q3.4 4 0 8Z" fill="#ffcb2e" stroke="${COAL}" stroke-width=".7"/>`;
/** A buoy that rocks on the waves. */
const buoy = fill('M-7 0Q-6 5 0 5T7 0Z', 'red', 1.1) + fill('M-4.4 0L-2 -15H2L4.4 0Z', 'red', 1.1) + line('M-3.4 -6H3.4M-2.6 -11H2.6', 1) + fill('M-2 -15h4v-4h-4z', 'marble', 1) + '<circle class="lamps" cx="0" cy="-17" r="3.4" fill="#ff9a6a"/>';

function draw() {
  const back = sheet(), s = sheet(), quay = sheet(), near = sheet();
  // Lower Manhattan, five miles away
  back.add(towers([[816, 14, 40, 'plain'], [834, 12, 52, 'steps'], [850, 14, 46, 'plain'], [868, 12, 70, 'peak'], [884, 14, 50, 'plain'], [960, 14, 48, 'plain'], [980, 12, 62, 'steps'], ['empire', 1008, 116], [1024, 14, 84, 'plain'], [1064, 14, 98, 'mast'], [1106, 16, 104, 'plain'], [1132, 12, 118, 'steps'], [1160, 14, 108, 'plain'], [1186, 14, 96, 'mast'], [1230, 16, 78, 'plain'], [1262, 16, 58, 'steps'], [1284, 18, 48, 'plain'], [1308, 16, 56, 'steps'], [1328, 20, 44, 'plain']], { farther: true }),
    towers([[1016, 20, 62, 'steps'], [1038, 16, 84, 'plain'], [1056, 20, 74, 'tank'], ['trade', 1096, 180], [1078, 14, 100, 'plain'], [1116, 16, 112, 'steps'], [1134, 16, 94, 'plain'], ['pine', 1158, 128], [1172, 20, 100, 'plain'], [1196, 14, 74, 'steps'], [1212, 18, 88, 'mast'], [1234, 14, 64, 'plain'], [1250, 24, 54, 'steps'], [1278, 16, 46, 'plain'], [1296, 60, 36, 'plain']], { low: 24 }));
  back.add(at(918, 18, liberty, 1.1), fill(`M880 ${G - 14}Q896 ${G - 22} 918 ${G - 21}T960 ${G - 14}Z`, 'grass', 0.9, 'far'));
  const bay = `M790 ${G - 16}H1350V${G + 40}H790Z`;
  back.add(`<path d="${bay}" fill="var(--water)" stroke="${COAL}" stroke-width="1.2"/>`);
  back.add(only('!storm', '', `<path d="${[[900, 8, 40], [1010, 2, 50], [1120, 9, 44], [1230, 4, 40], [1290, 10, 36], [960, -6, 44]].map(([x, up, w]) => `M${x} ${G - up}q${w / 4} -3 ${w / 2} 0t${w / 2} 0`).join('')}" fill="none" stroke="var(--wave)" stroke-width="2" stroke-linecap="round"/>`, 'g'));

  back.add(gleam(960, 1340, -6, 12, 15));

  woods(s, -30, 540, (x) => Math.min(60, ground(x) - 4), 78, 21, ['maple', 'linden', 'cherry']);
  s.add(fill(poly([-6, -40], ...turf, [812, -40]), 'grass'));
  s.snow(fill(poly([-6, -40], ...turf, [812, -40]), 'snow'));
  s.add(line('M20 404q5 -5 9 0M300 416q5 -5 9 0M210 428q5 -5 9 0M420 432q5 -5 9 0', 1));
  anne(s, 34, ground(80), '#a9bfa6', 'ox', 'cream'); shingle(s, 176, ground(224), 'brown', 'tar'); tudor(s, 282, ground(322));
  hall(s, 584);
  // a path down from the houses, and what grows beside it
  const way = (side) => [[126, 86], [168, 66], [236, 52], [300, 34], [352, 16], [376, 0]].map(([x, up]) => [x + side, up]);
  s.add(fill(poly(...way(-5), ...way(5).reverse()), 'path', 1)); s.snow(line(seg(...way(0)), 6, 'snow'));
  meadow(s, 14, 120, (x) => ground(x) - 16); meadow(s, 176, 250, (x) => ground(x) - 34, undefined, 7); meadow(s, 392, 560, (x) => ground(x) - 1, undefined, 12);
  tree(s, 158, 116, { kind: 'maple', foot: ground(158) - 2, seed: 4, ground: lawn }); tree(s, 264, 76, { kind: 'cherry', foot: ground(264) - 6, seed: 9, ground: lawn }); tree(s, 372, 78, { kind: 'linden', foot: ground(372) - 6, seed: 15, ground: lawn }); tree(s, 6, 124, { kind: 'pine', foot: 88, wide: 0.3 });

  // low shops by the ferry
  quay.add(fill(rect(384, -4, 192, 54), '#d9a55c'), fill(rect(380, 48, 200, 5), 'steel'));
  shop(quay, { x: 384, w: 96, h: 46, board: 'blue', sells: 'bags' }); // the terminal, with the island's own railway
  shop(quay, { x: 480, w: 96, h: 46, board: 'steel', stripe: 'steel', text: 'Next Boat Café', size: 11.5, tx: 524, door: 0, sells: 'cups' });
  roof(quay, 'vents', 396, 53); roof(quay, 'cooler', 520, 53);
  near.add(station(432, 20, 66, 'St George', ['SIR'], { r: 7 }));
  quay.snow(cap(380, 580, 54, 3));
  // the quay, with piles of wood
  quay.add(fill(rect(-6, -40, 822, 40), 'path'), line(seg([0, -14], [816, -14]), 0.9), fill(rect(-6, -40, 822, 24), '#7d827c'), fill(rect(804, -40, 14, 56), 'stone'));
  for (const x of [830, 842, 854]) quay.add(fill(rect(x, -40, 8, 66), 'wood'), fill(rect(x - 1, 25, 10, 3), 'tar', 1));
  quay.add(line(seg([828, 12], [864, 12]) + seg([828, -6], [864, -6]), 3), line(seg([828, 12], [864, 12]) + seg([828, -6], [864, -6]), 1.4, 'wood'));
  quay.snow(fill(rect(-6, -14, 824, 15), 'snow', 0), cap(828, 864, 28, 3));
  quay.add(line(Array.from({ length: 12 }, (_, i) => seg([700 + i * 9.4, 0], [700 + i * 9.4, 15])).join('') + seg([698, 15], [806, 15]), 1.5));
  lamp(near, 579, 0, 60); lamp(near, 790, 0, 60); bench(quay, 736, 0);
  curb(near, ['mailbox', 594], ['planter', 622, 'marble'], ['planter', 690, 'marble'], ['basket', 718], ['bollard', 808]);
  const waves = (y, color, wait) => `<div class="roll" style="animation-delay:-${wait}s"><svg class="own" width="1" height="1"><path d="M740 ${G + y}${'q14 -8 28 0t28 0'.repeat(13)}V${G + 60}H740Z" fill="var(--${color})" stroke="${COAL}" stroke-width="1.1"/></svg></div>`;

  return layer(back.done()) + bolts()
    + `<div class="harbor">${go(966, 1600, -2, 20, `<div class="bob">${stay(ferry(), 1)}</div>`, { way: 'cross', left: false, after: 0.12 })}<div class="calm">${waves(6, 'water', 0)}</div>${only('storm', '', waves(-6, 'deep', 0.7) + waves(4, 'water', 0))}</div>`
    + put(1004, -12, `<div class="bob">${stay(buoy)}</div>`)
    + only('light !storm', '', `<div class="at" style="left:1130px;top:250px">${[0, 1, 2].map((i) => `<div class="flock" style="animation-duration:17s;animation-delay:-${i * 4.6}s">${`<div class="at" style="top:${i * 14}px">${beasts.bird('#f7f4e6', { k: 1.5, wait: i * 1.3 })}</div>`}</div>`).join('')}</div>`)
    + layer(s.done() + quay.done() + near.done())
    + only('light !storm', '7-18', put(236, 44, beasts.turkey()) + put(266, 34, `<div style="animation-delay:-.5s">${beasts.turkey(0.9)}</div>`) + put(204, 54, beasts.turkey(0.86), true))
    + only('dark', '20-5', put(228, 46, beasts.deer()) + put(150, 60, `<div>${beasts.deer()}</div>`, true))
    + only('', '6-20', go(-40, 784, -4, 13, walker('gold'), { way: 'fetch', left: false, after: 0.38 }))
    + only('', '7-22', go(-40, 690, -6, 12, walker('red'), { way: 'fetch', left: false, after: 0.74 }))
    + drifting('cherry', 230) + weather();
}

export default {
  id: 'george', name: 'St. George', where: 'Borough Hall and the ferry, Staten Island', crop: 372, draw,
  text: 'The orange ferry crosses the harbor day and night. Borough Hall\'s clock shows the hour you choose.',
  more: 'Wild turkeys walk on the hill by day, and deer come out after dark.',
  flock: { x: 1045, up: 130, w: 185, h: 102 },
  moments: [['Turkeys at 10 AM', { clock: 10, month: 4, weather: 'normal' }, 60], ['Ferry at sunset', { clock: 19, month: 9, weather: 'normal' }, 817], ['Storm on the bay', { clock: 15, month: 8, weather: 'storm' }, 817], ['Deer at 10 PM', { clock: 22, month: 11, weather: 'normal' }, 100]],
};
