// The Brooklyn Heights Promenade: a walk above the harbor, with Lower Manhattan and the Brooklyn Bridge across the East River.
import { at, bench, c, disc, dice, fill, G, house, lamp, line, pane, poly, raw, rect, seg, sheet, tree } from '../draw.js';
import { span, towers } from '../behind.js';
import { beasts, bolts, drifting, go, layer, LOOKS, only, put, runner, stander, stay, walker, weather } from '../life.js';
import { COAL } from '../light.js';

const SHORE = 50; // where Manhattan stands, above the walk
const F = 'far';

const block = (s, x, w, h, wall, { cols, floors, fat = 0.5, tall = 0.56, crown = 'trim', foot = SHORE } = {}) => {
  const rows = floors ?? Math.round((h - 8) / 11);
  const one = sheet(), top = house(one, { x, w, floors: rows, cols: cols ?? Math.max(2, Math.round(w / 9)), storey: (h - 8) / rows, shop: 6, parapet: 2, foot, wall, kind: F, margin: 2.5, split: false, sill: null, fat, tall, coolers: 0, crown });
  s.add(one.done()); // with its own snow, so that the houses before it hide it
  return top;
};
/** A white office tower that gets narrower towards the top, like a wedding cake. */
function cake(s, x, w, parts, wall) { let foot = SHORE; for (const [share, h] of parts) { const wide = w * share; block(s, x + (w - wide) / 2, wide, h, wall, { foot, fat: 0.44 }); foot += h; } return foot; }

function skyline(s) {
  block(s, 344, 58, 108, 'stone', { cols: 9, floors: 9, fat: 0.42, tall: 0.66 });
  block(s, 398, 26, 92, 'ox', { cols: 3 });
  block(s, 420, 34, 120, 'steel', { cols: 4, fat: 0.66 });
  cake(s, 456, 60, [[1, 44], [0.74, 24], [0.5, 22]], 'marble');
  // 40 Wall Street with its green roof
  let top = block(s, 512, 34, 104, 'lime', { cols: 4 }); s.add(fill(poly([513, top], [523, top + 26], [535, top + 26], [545, top]), 'copper', 0.9, F), fill(poly([526, top + 26], [529, top + 42], [532, top + 26]), 'copper', 0.9, F));
  block(s, 544, 40, 122, 'blue', { cols: 6, floors: 11, fat: 0.6 });
  // 70 Pine Street, an art deco spire
  top = cake(s, 584, 40, [[1, 62], [0.7, 34], [0.44, 16]], 'tan'); s.add(fill(poly([598, top], [601, top + 14], [607, top + 14], [610, top]), 'marble', 0.9, F), line(seg([604, top + 14], [604, top + 30]), 1.3));
  // One World Trade Center: eight tall triangles of glass
  s.add(fill(poly([640, SHORE], [640, SHORE + 24], [651, 230], [677, 230], [688, SHORE + 24], [688, SHORE]), '#8fb4bf', 1, F), fill(poly([664, SHORE + 24], [651, 230], [677, 230]), '#b5d2d8', 0.8, F), fill(poly([640, SHORE + 24], [664, SHORE + 24], [651, 230]), '#7ba4b1', 0.8, F), fill(rect(650, 228, 28, 4), 'stone', 0.8, F), line(seg([664, SHORE + 24], [688, SHORE + 24]), 0.8), line(seg([664, 232], [664, 270]), 2), line(seg([660, 236], [668, 236]) + seg([661, 243], [667, 243]), 0.8));
  s.add([0, 1, 2, 3, 4, 5, 6, 7].map((i) => pane(660.5, 126 + i * 13, 7, 5, F)).join(''), `<g class="lamps">${raw(disc(664, 270, 3), '#ff9a6a', 0.6)}</g>`);
  block(s, 622, 30, 84, 'cream', { cols: 3 }); block(s, 680, 30, 112, 'glass', { cols: 4, fat: 0.7, crown: 'steel' });
  // the Woolworth Building
  top = block(s, 712, 26, 98, 'marble', { cols: 3 }); s.add(fill(poly([714, top], [721, top + 22], [729, top + 22], [736, top]), 'copper', 0.9, F), line(seg([725, top + 22], [725, top + 32]), 1.2));
  // 8 Spruce Street, a tower in waves of steel
  const wave = Array.from({ length: 9 }, (_, i) => `M${744 + i * 3.4} ${G - SHORE}q${i % 2 ? 4 : -4} -18 0 -36t0 -36t0 -36t0 -22`).join('');
  s.add(fill(`M742 ${G - SHORE}q-4 -18 0 -36t0 -36t0 -36V${G - 182}H774V${G - 158}q4 18 0 36t0 36t0 36Z`, '#cfd6d6', 1, F), line(wave, 0.6)); for (let i = 0; i < 9; i++) s.add([0, 1, 2].map((j) => pane(747 + j * 9, 60 + i * 13, 5, 5, F)).join(''));
  block(s, 776, 38, 70, 'lime', { cols: 5, fat: 0.42 }); s.add(fill(rect(789, 120, 12, 14), 'lime', 0.9, F), fill(poly([788, 134], [795, 146], [802, 134]), 'copper', 0.9, F));
  // the old seaport and its piers
  block(s, 812, 40, 30, 'brick', { cols: 5, floors: 2, tall: 0.5 }); block(s, 850, 34, 24, 'ox', { cols: 4, floors: 2, tall: 0.5 });
  for (const [x, w, wall] of [[470, 60, 'brick'], [560, 74, 'stone'], [700, 90, 'blue']]) s.add(fill(rect(x, SHORE - 4, w, 15), wall, 0.9, F), fill(rect(x - 2, SHORE + 10, w + 4, 3), 'trim', 0.8, F));
}

const A = { x: 906, half: 19, top: 158, deck: 92 }, B = { x: 1212, half: 27, top: 192, deck: 108 }; // the tower in Manhattan, and the nearer one in Brooklyn
/** A tower of granite and limestone with two pointed arches. */
function pier({ x, half, top, deck }, foot) {
  const w = half * 2, hole = half * 0.52, low = deck + 5, arch = (mid) => { const high = top - half * 0.62; return `M${mid - hole / 2} ${G - low}V${G - high + hole * 0.9}Q${mid - hole / 2} ${G - high + hole * 0.3} ${mid} ${G - high}Q${mid + hole / 2} ${G - high + hole * 0.3} ${mid + hole / 2} ${G - high + hole * 0.9}V${G - low}Z`; };
  const holes = arch(x - half * 0.43) + arch(x + half * 0.43);
  return fill(`${rect(x - half * 1.12, foot, w * 1.12, deck - foot - 8)}`, '#b09a7c') + fill(rect(x - half, deck - 10, w, top - deck + 6), '#b8a283') + raw(holes, 'var(--sky)', 1.2) + fill(rect(x - half - 3, top - 6, w + 6, 6) + rect(x - half - 1.4, top - 10, w + 2.8, 4), '#c9b594')
    + line(Array.from({ length: Math.floor((deck - foot - 12) / 8) }, (_, i) => seg([x - half * 1.12, foot + 8 + i * 8], [x + half * 1.12, foot + 8 + i * 8])).join(''), 0.5) + line(seg([x - half * 0.86, low], [x - half * 0.86, top - 11]) + seg([x, low], [x, top - 11]) + seg([x + half * 0.86, low], [x + half * 0.86, top - 11]), 0.6);
}
const deckAt = (x) => A.deck + ((B.deck - A.deck) * (x - A.x)) / (B.x - A.x);
/** The big cable, from tower to tower and down to both shores. */
function cable(x) {
  if (x < A.x) { const part = (A.x - x) / 116; return A.top - (A.top - deckAt(x) + 4) * (1 - (1 - part) ** 2) * 0.98; }
  if (x > B.x) { const part = (x - B.x) / 190; return B.top - (B.top - deckAt(x)) * (1 - (1 - Math.min(1, part)) ** 2); }
  const part = (x - A.x) / (B.x - A.x), low = 0.46, dip = part < low ? ((low - part) / low) ** 2 : ((part - low) / (1 - low)) ** 2;
  const floor = deckAt(x) + 7;
  return floor + ((part < low ? A.top : B.top) - floor) * dip;
}
function bridge(s) {
  const span = (from, to, step) => Array.from({ length: Math.floor((to - from) / step) + 1 }, (_, i) => from + i * step), all = span(792, 1350, 6);
  s.add(pier(A, 36), pier(B, 26));
  s.add(line(span(800, 1348, 7).filter((x) => Math.abs(x - A.x) > A.half && Math.abs(x - B.x) > B.half).map((x) => seg([x, deckAt(x)], [x, cable(x)])).join(''), 0.55));
  const stays = [A, B].map(({ x, top }) => [-1, 1].map((side) => [34, 52, 70, 88, 106].filter((out) => cable(x + (side * out) / 2) > (top + deckAt(x + side * out)) / 2 - 1.5).map((out) => seg([x, top - 3], [x + side * out, deckAt(x + side * out)])).join('')).join('')).join('');
  s.add(line(stays, 0.5));
  s.add(line(seg(...all.map((x) => [x, cable(x)])), 2.6), line(seg(...all.map((x) => [x, cable(x)])), 1.1, 'stone'));
  s.add(fill(poly([780, deckAt(780) - 7], [780, deckAt(780)], [1352, deckAt(1352)], [1352, deckAt(1352) - 9]), '#8b7a62'), line(span(784, 1348, 9).map((x) => seg([x, deckAt(x) - 7], [x + 4.5, deckAt(x)], [x + 9, deckAt(x) - 7])).join(''), 0.7));
  s.add(fill(rect(774, SHORE - 2, 30, 34), '#b09a7c'), line([8, 16, 24].map((up) => seg([774, SHORE + up], [804, SHORE + up])).join(''), 0.5)); // the anchorage, where the road reaches Manhattan
  s.add(line(seg([A.x, A.top], [A.x, A.top + 16]) + seg([B.x, B.top], [B.x, B.top + 20]), 1.3), ...[A, B].map(({ x, top }, i) => { const u = top + (i ? 20 : 16); return fill(`M${x} ${G - u}h${12 + i * 3}v${8 + i}h${-12 - i * 3}Z`, 'trim', 0.8) + line(seg([x + 1, u - 3], [x + 11 + i * 3, u - 3]) + seg([x + 1, u - 5.6], [x + 11 + i * 3, u - 5.6]), 1.3, 'red') + fill(rect(x, u - 4.4, 5, 4.4), 'blue', 0); }));
  // on the shores: the piers that carry the road
  s.add(fill([1290, 1330].map((x) => rect(x, 26, 16, deckAt(x) - 33)).join(''), '#b09a7c'));
  const beads = span(800, 1344, 14).map((x) => disc(x, cable(x), 1.5)).join('');
  s.add(`<g class="lamps">${raw(beads, '#fff3b8')}${raw([A, B].map(({ x, half, top, deck }) => rect(x - half, deck, 2 * half, top - deck - 10)).join(''), '#ffd98a2e')}</g>`);
  const over = [A, B].map(({ x, half, top }) => fill(rect(x - half - 2, top - 1, 2 * half + 4, 4), 'snow', 0.9)).join('');
  s.snow(over, line(seg([780, deckAt(780) + 1.4], [1350, deckAt(1350) + 1.4]), 2.4, 'snow'));
}

/** A ferry of the East River, 96 long. */
function boat() {
  const box = (x, y, w, h) => `M${x} ${y}h${w}v${h}h${-w}z`, glass = Array.from({ length: 9 }, (_, i) => box(-36 + i * 8, -15, 5.6, 4.6)).join('') + Array.from({ length: 6 }, (_, i) => box(-24 + i * 8, -25, 5.6, 4.6)).join('');
  return fill('M-46 -8L-42 0H38Q46 -2 52 -8Z', 'blue', 1.1) + fill('M-42 -8V-18H36L46 -8Z', 'marble', 1.1) + fill('M-32 -18V-28H20L28 -18Z', 'marble', 1.1) + fill('M8 -28V-35H20L24 -28Z', 'marble', 1) + `<path d="${glass}${box(12, -33.4, 7, 4)}" fill="${c('glass')}" stroke="${COAL}" stroke-width=".8"/><path class="lamps" d="${glass}" fill="#ffe08a" stroke="${COAL}" stroke-width=".8"/>` + line('M4 -28V-40M-32 -28v-5h36', 1);
}
const sail = fill('M-14 0Q-12 6 -6 6H9Q14 5 16 0Z', 'ox', 1) + line('M0 0V-36', 1.4) + fill('M1.6 -35Q13 -18 13 -4H1.6Z', 'marble', 1) + fill('M-1.6 -31Q-9 -18 -12 -4H-1.6Z', 'marble', 1);
const liberty = fill('M-12 0L-10 -8H10L12 0Z', 'stone', 0.8, F) + fill('M-5 -8L-4 -24H4L5 -8Z', 'stone', 0.8, F) + fill('M-3.6 -24Q-4.4 -38 -2.6 -44L-5.6 -58L-4 -59L-0.6 -48Q3 -47 3.4 -42Q5 -34 4 -24Z', 'copper', 0.8, F) + fill('M-0.8 -49.4a2.3 2.3 0 1 1 4.6 0a2.3 2.3 0 1 1 -4.6 0Z', 'copper', 0.8, F) + line('M0 -51.4L-1 -53.6M1.5 -51.8V-54.4M3 -51.4L4 -53.6', 0.8) + `<path d="M-4.8 -58.6q-2.4 -3 0 -6q2.4 3 0 6Z" fill="#ffcb2e" stroke="${COAL}" stroke-width=".6"/>`;

function draw() {
  const back = sheet(), s = sheet(), front = sheet(), near = sheet(), roll = dice(9);
  // the cranes of the harbor, more of downtown, and Midtown far beyond the bridges
  back.add(towers([['crane', 118, 112], ['crane', 162, 104], ['crane', 206, 112], [236, 26, 74, 'plain'], [348, 22, 158, 'steps'], [392, 26, 178, 'plain'], [440, 22, 196, 'mast'], [488, 26, 186, 'plain'], [566, 24, 204, 'steps'], [694, 26, 196, 'plain'], [736, 20, 210, 'mast'], [770, 26, 162, 'steps'], [812, 26, 132, 'plain'], [846, 20, 112, 'steps'],
    [938, 20, 100, 'steps'], [962, 16, 112, 'plain'], ['empire', 1010, 158], [1030, 18, 108, 'steps'], ['vanderbilt', 1064, 146], ['chrysler', 1090, 146], [1104, 18, 116, 'plain'], [1126, 16, 126, 'steps'], ['citi', 1156, 134], ['park432', 1180, 150], [1240, 18, 112, 'plain'], [1262, 18, 98, 'steps'], [1286, 20, 104, 'plain']], { farther: true }), span(1002, 1176, 122, 76, { farther: false, out: 110 }));
  const shore = `M-8 ${G - SHORE + 6}V${G - 58}Q40 ${G - 68} 96 ${G - 60}T210 ${G - 57}T338 ${G - SHORE}V${G - SHORE + 6}Z`;
  back.add(fill(shore, 'grass', 0.9, F), only('snow', '', fill(shore, 'snow', 0.9, F), 'g'), at(312, SHORE, liberty, 1));
  skyline(back);
  const river = `<path d="M-8 ${G - SHORE}H1352V${G}H-8Z" fill="var(--water)" stroke="${COAL}" stroke-width="1.2"/>`;
  const gleam = Array.from({ length: 26 }, () => { const x = 350 + roll() * 480, up = 24 + roll() * 20; return `M${x.toFixed(0)} ${(G - up).toFixed(0)}h${(4 + roll() * 9).toFixed(0)}`; }).join('');
  const ripples = `<path d="${[[60, 34, 40], [180, 26, 34], [330, 38, 30], [470, 30, 44], [640, 40, 34], [760, 28, 40], [960, 38, 36], [1060, 28, 44], [1130, 42, 28], [250, 44, 24]].map(([x, up, w]) => `M${x} ${G - up}q${w / 4} -3 ${w / 2} 0t${w / 2} 0`).join('')}" fill="none" stroke="var(--wave)" stroke-width="1.8" stroke-linecap="round"/><g class="lamps"><path d="${gleam}" stroke="#ffd977" stroke-width="2" stroke-linecap="round" opacity=".6"/></g>`;
  bridge(s);

  // the walk with its railing
  const rail = line(Array.from({ length: 169 }, (_, i) => seg([i * 8, 6], [i * 8, 31])).join(''), 1) + line(seg([-4, 31], [1350, 31]), 3) + line(seg([-4, 10], [1350, 10]), 1.8) + fill(Array.from({ length: 15 }, (_, i) => rect(i * 96 - 3, 4, 6, 31)).join(''), 'tar', 0.9);
  front.add(fill(rect(-6, -40, 1356, 46), 'path'), line(seg([0, -8], [1344, -8]) + seg([0, -24], [1344, -24]) + Array.from({ length: 57 }, (_, i) => seg([i * 24 + 6, 6], [i * 24, -8]) + seg([i * 24 + 12, -8], [i * 24 + 4, -24])).join(''), 0.6), rail);
  front.snow(fill(rect(-6, -10, 1356, 16), 'snow', 0), line(seg([-4, 33], [1350, 33]), 2.6, 'snow'));
  tree(near, 1316, 132, { kind: 'cherry', seed: 5, wide: 0.36 }); tree(near, 6, 120, { kind: 'linden', seed: 8, wide: 0.34 });
  for (const x of [330, 748, 1100]) lamp(near, x, 0, 64);
  for (const x of [404, 566, 846, 1168]) bench(near, x, 0, 46);

  return layer(back.done()) + bolts() + layer(river + ripples)
    + only('warm dry', '9-19', go(1400, 240, 33, 7, at0(sail, 0.95), { left: false, after: 0.72 }))
    + layer(s.done())
    + only('', '6-22', go(-120, 1420, 20, 26, `<div class="bob">${stay(boat(), 1)}</div>`, { after: 0.2 }))
    + only('light !storm', '', `<div class="at" style="left:220px;top:236px">${[0, 1, 2].map((i) => `<div class="flock" style="animation-duration:17s;animation-delay:-${i * 4.6}s"><div class="at" style="top:${i * 14}px">${beasts.bird('#f7f4e6', 1.4)}</div></div>`).join('')}</div>`)
    + layer(front.done() + near.done())
    + only('', '6-20', go(-40, 1384, -14, 58, runner('gold', 1.16), { after: 0.6 }))
    + only('', '7-23', go(-40, 1384, -5, 25, walker('office'), { after: 0.44 }))
    + only('', '7-22', go(1384, -40, -8, 24, walker('red', { dogs: '#c58a4a' }), { after: 0.42 }))
    + only('dry', '9-22', put(700, -1, only('warm', '', stay(stander(LOOKS.pink, { arm: 'M0.4 -18.4L5 -19L7 -23' }))) + only('cold', '', stay(stander(LOOKS.pink, { coat: true, arm: 'M0.4 -18.4L5 -19L7 -23' })))) + put(716, -1, only('warm', '', stay(stander(LOOKS.blue, {}))) + only('cold', '', stay(stander(LOOKS.blue, { coat: true })))))
    + only('dark', '23-4', go(1090, 860, -3, 28, beasts.rat(false), { way: 'sneak', after: 0.4 }))
    + drifting('cherry', 230) + weather();
}
const at0 = (inner, k) => stay(inner, k);

export default {
  id: 'promenade', name: 'Brooklyn Promenade', where: 'Brooklyn Heights, above the East River', crop: 634, draw,
  board: { x: 28, up: 44, w: 265, h: 66 }, small: { x: 942, up: 44, w: 210, h: 82 },
  text: 'Lower Manhattan and the Brooklyn Bridge from the walk above the harbor. After dark the towers light their windows, and the bridge its cables.',
  flock: { x: 135, up: 145, w: 185, h: 102 },
  moments: [['Sunset in September', { clock: 19, month: 9, weather: 'normal' }], ['Lights at 9 PM', { clock: 21, month: 6, weather: 'normal' }, 640], ['Runners at 8 AM', { clock: 8, month: 4, weather: 'normal' }, 640], ['Snow at 3 PM', { clock: 15, month: 1, weather: 'snow' }]],
};
