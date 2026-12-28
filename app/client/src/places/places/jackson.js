// Roosevelt Avenue in Jackson Heights: shops below the raised 7 line, which runs all day and all night.
import { at, c, cap, disc, escape, fill, G, house, line, pane, poly, raw, rect, roundel, seg, sheet, shop, station, words } from '../draw.js';
import { towers } from '../behind.js';
import { beasts, bolts, go, layer, LOOKS, only, put, stander, stay, turns, walker, weather } from '../life.js';
import { curb } from '../things.js';
import { COAL } from '../light.js';

const LOW = 92, HIGH = 116; // the steel deck

/** The purple sign of the 7 between two windows, halfway from door to door. On a train to the left the drawing is a mirror image, so the number is turned back. */
const seven = (x, flip) => `<g transform="translate(${x} -24.5)${flip ? ' scale(-1 1)' : ''}"><g class="even">${roundel('7', 5, 0.8)}</g></g>`;
/** One car, 164 long, standing on zero. */
function car(front, back, flip) {
  const w = 160, d = `M${front ? 0 : 0} 0V-34Q0 -41 7 -41H${front ? w - 12 : w - 7}Q${front ? `${w - 2} -40 ${w} -26` : `${w} -41 ${w} -34`}V0Z`;
  const box = (x, y, wide, high) => `M${x} ${y}h${wide}v${high}h${-wide}z`, glass = [];
  for (const x of [22, 72, 122]) glass.push(box(x + 1.5, -31, 6.4, 14), box(x + 10, -31, 6.4, 14));
  for (const x of [5, 94, 108]) glass.push(box(x, -31, 11, 13));
  for (const x of [42.5, 62.5]) glass.push(box(x, -31, 7, 13));
  if (front) glass.push(`M${w - 14} -31H${w - 5}L${w - 1.6} -19H${w - 14}Z`);
  const doors = [22, 72, 122].map((x) => box(x, -34, 18, 31) + `M${x + 9} -34v31`).join('');
  return fill([14, 32, w - 34, w - 16].map((x) => `M${x - 5} 2a5 5 0 1 1 10 0a5 5 0 1 1 -10 0Z`).join(''), 'tar', 1) + fill(d, 'stone', 1.3) + `<path d="M0 -6H${w}M0 -10H${w}" stroke="${COAL}" stroke-width=".7"/>` + line(doors, 1)
    + `<path d="${glass.join('')}" fill="${c('glass')}" stroke="${COAL}" stroke-width="1"/><path class="lamps" d="${glass.join('')}" fill="#ffe08a" stroke="${COAL}" stroke-width="1"/>`
    + (front ? fill(`M${w - 6} -8h5v3h-5z`, '#fffbe8', 0.8) + `<path class="lamps" d="M${w - 2} -8L${w + 90} 6V-24Z" fill="#fff3c42e"/>` : '') + (back ? fill('M-0.6 -8h4v3h-4z', 'red', 0.8) : '') + seven(56, flip);
}
const train = (flip) => `<svg class="own" width="1" height="1">${[0, 1, 2, 3, 4].map((i) => `<g transform="translate(${-164 * (5 - i)} 0)">${car(i === 4, i === 0, flip)}</g>`).join('')}</svg>`;

/** A food cart under an umbrella. */
const cart = fill('M-34 -7H34V-26H-34Z', 'stone') + line('M-34 -22H34M-20 -7V-22M4 -7V-22', 0.8) + fill('M-37 -26H37V-29H-37Z', 'trim', 1.1) + fill('M-26 -2a5 5 0 1 1 10 0a5 5 0 1 1 -10 0ZM16 -2a5 5 0 1 1 10 0a5 5 0 1 1 -10 0Z', 'tar', 1.1)
  + fill('M-24 -29V-37H-8V-29ZM12 -29V-34H26V-29Z', 'tar', 1) + fill('M-26 -39H-6V-37H-26Z', 'stone', 0.9) + line('M4 -29V-62', 1.8) + fill('M-34 -54Q-20 -72 4 -74Q28 -72 42 -54Z', 'red') + fill('M-15 -54Q-10 -68 4 -74Q18 -68 23 -54Z', 'yellow') + line('M4 -74V-54', 0.8) + fill('M-30 -20H-4V-10H-30Z', 'yellow', 1) + `<text x="-17" y="-11.8" font-size="8.6" class="bold" fill="${COAL}">Tacos</text>`;
const steam = (x, y, wait) => `<div class="steam" style="animation-delay:-${wait}s"><svg class="own" width="1" height="1"><path d="M${x} ${y}q5 -5 0 -10t0 -10" fill="none" stroke="#ffffff" stroke-width="2.4" stroke-linecap="round" opacity=".85"/></svg></div>`;
/** Boxes of fruit under a shop window. */
const crates = (s, x, count) => { for (let i = 0; i < count; i++) { const left = x + i * 19; s.add(fill(poly([left, 0], [left, 13], [left + 17, 17], [left + 17, 0]), 'wood', 1), fill([0, 1, 2, 3].map((j) => disc(left + 2.6 + j * 4, 15.6 + j, 2.5)).join(''), ['#e2912f', '#cf4a34', '#5d8a4a', '#e2b13c', '#7a5a9a'][i % 5], 0.8)); } };

function draw() {
  const back = sheet(), s = sheet(), deck = sheet(), front = sheet();
  // Manhattan, across the river
  back.add(towers([['trade', 40, 262], [70, 30, 214], [104, 40, 226], [150, 30, 210], [330, 40, 248, 'steps'], ['empire', 420, 292], [466, 40, 232, 'steps'], [512, 34, 250, 'plain'], ['vanderbilt', 580, 282], ['chrysler', 646, 280], [676, 40, 236, 'steps'], [724, 36, 252, 'mast'], ['citi', 800, 264], [830, 34, 236, 'steps'], ['park432', 888, 296], [910, 36, 240, 'plain'], ['steinway', 972, 290], ['central', 1012, 300], [1040, 36, 238, 'steps'], [1084, 44, 222, 'plain'], [1250, 40, 230, 'steps']], { farther: true }));
  back.add(towers([[0, 60, 204, 'tank'], [116, 44, 216, 'steps'], [222, 52, 208, 'plain'], [452, 52, 214, 'tank'], [520, 44, 206, 'plain'], [700, 50, 222, 'plain'], [860, 48, 212, 'steps'], [1016, 60, 208, 'tank'], [1100, 48, 214, 'plain'], [1252, 50, 212, 'tank'], [1310, 44, 200, 'plain']], { low: 160 }));
  const row = [ // x, width, floors, columns, storey, wall, words and colours of the shop
    [4, 118, 3, 5, 38, 'brick', { cornice: 'steel', lintel: 'trim', roof: [['vents', 10], ['aerial', 48]] }, { sells: 'bread', board: 'ox', stripe: 'ox', text: 'Pan de Luna', tx: 40.5, size: 12 }],
    [122, 96, 3, 4, 33, 'tan', { cornice: 'ox', lintel: 'brick', sill: 'brick', roof: [['solar', 14]] }, { sells: 'phones', board: 'blue', text: 'Ring Ring', stripe: 'yellow' }],
    [218, 132, 4, 6, 34, 'ox', { sill: 'tan', crown: 'tan', tanks: [[100, 28, 46]], roof: [['hatch', 14], ['dish', 58]] }, { sells: 'jewels', board: 'yellow', text: '22 Karat Queen', tx: 272, stripe: 'brick' }],
    [350, 104, 3, 4, 38, 'cream', { cornice: 'wood', lintel: 'tan', sill: 'tan', roof: [['washing', 28]] }, { sells: 'cloth', board: 'red', text: 'Nine Yards', stripe: 'red' }],
    [454, 92, 2, 3, 40, 'brick', { crown: 'trim', lintel: 'trim', fat: 0.7, panes: 2, roof: [['cooler', 50]] }, { sells: 'teapots', board: 'steel' }],
    [546, 140, 4, 6, 35, 'stone', { sill: 'steel', cornice: 'steel', courses: true, fat: 0.6, roof: [['cooler', 12], ['garden', 78]] }, { sells: 'shoes', board: 'steel', stripe: 'steel', bays: 4, door: 2 }],
    [686, 106, 3, 4, 37, 'ox', { cornice: 'steel', lintel: 'trim', tanks: [[30, 28, 44]], roof: [['aerial', 76]] }, { sells: 'bags', board: 'ox', stripe: 'blue' }],
    [792, 124, 3, 5, 36, 'tan', { cornice: 'ox', lintel: 'brick', sill: 'brick', roof: [['chimney', 14], ['vents', 82]] }, { sells: 'steamers', board: 'brick', text: 'Momo Cloud', tx: 881.5, size: 11, stripe: 'yellow' }],
    [916, 100, 4, 4, 33, 'brick', { crown: 'trim', sill: 'trim', lintel: 'trim', shed: [20, 34, 14], roof: [['dish', 74]] }, { sells: 'fruit', board: 'steel', text: 'Mango Mania', stripe: 'steel', door: 0 }],
    [1016, 128, 3, 5, 38, 'cream', { cornice: 'steel', sill: 'steel', roof: [['coop', 14], ['aerial', 90]] }, { sells: 'flowers', board: 'wood', text: 'Petal Pusher', tx: 1050.5, size: 11, stripe: 'red' }],
    [1144, 96, 4, 4, 35, 'ox', { cornice: 'wood', lintel: 'tan', sill: 'tan', roof: [['chimney', 10], ['hatch', 54]] }, { sells: 'records', board: 'blue' }],
    [1240, 100, 3, 4, 37, 'stone', { cornice: 'ox', lintel: 'ox', fat: 0.66, panes: 2, roof: [['solar', 18]] }, { sells: 'books', board: 'red', stripe: 'yellow', text: 'Page Turner', tx: 1279, size: 12 }],
  ];
  for (const [x, w, floors, cols, storey, wall, more, front2] of row) {
    const top = house(s, { x, w, floors, cols, storey, shop: 46, wall, ...more });
    if (x === 4 || x === 686) escape(s, { left: x + 20, right: x + w - 22, floors, storey, shop: 46, top });
    shop(s, { x, w, h: 46, size: 13, ...front2 });
  }
  crates(s, 946, 3); crates(s, 1030, 1); crates(s, 1100, 2);
  curb(s, ['basket', 214], ['bike', 378, 'blue'], ['mailbox', 684], ['hydrant', 786], ['papers', 1246]);

  // the raised line: a girder with rivets, posts with brackets, a railing
  deck.add(raw(rect(0, 0, 1344, LOW + 4), '#12202238'));
  const rails = [], posts = [];
  for (let x = 6; x < 1344; x += 14) posts.push(seg([x, HIGH], [x, HIGH + 13]));
  rails.push(seg([0, HIGH + 13], [1344, HIGH + 13]), seg([0, HIGH + 7], [1344, HIGH + 7]));
  const steel = sheet();
  steel.add(fill(rect(-4, LOW, 1352, HIGH - LOW), 'steel'), fill(rect(-4, HIGH - 4, 1352, 5), 'steel'), fill(rect(-4, LOW - 2, 1352, 5), 'steel'));
  const studs = []; for (let x = 14; x < 1344; x += 28) studs.push(seg([x, LOW + 3], [x, HIGH - 4]));
  steel.add(line(studs.join(''), 1.1), line(Array.from({ length: 96 }, (_, i) => `M${i * 14 + 7} ${G - LOW - 7}h.1M${i * 14 + 7} ${G - HIGH + 8}h.1`).join(''), 1.8));
  for (const x of [84, 336, 588, 840, 1092, 1322]) {
    steel.add(fill(poly([x - 6, LOW - 2], [x - 30, LOW - 2], [x - 6, LOW - 26]) + poly([x + 6, LOW - 2], [x + 30, LOW - 2], [x + 6, LOW - 26]), 'steel'), fill(rect(x - 7, 0, 14, LOW - 2), 'steel'), fill(rect(x - 11, 0, 22, 8), 'steel'));
    let braces = ''; for (let up = 12; up < 80; up += 14) braces += seg([x - 5, up], [x + 5, up + 9]);
    steel.add(line(braces, 0.9));
  }
  steel.snow(cap(-6, 1350, HIGH + 1, 5));
  // the stairs up to the station
  const stair = sheet();
  stair.add(fill(poly([1118, 0], [1130, 0], [1240, LOW + 6], [1228, LOW + 6]), 'steel'), fill(poly([1116, 18], [1228, 112], [1228, 94], [1116, 0]), 'tar'), fill(poly([1108, 56], [1116, 62], [1230, 158], [1238, 158], [1238, 150], [1116, 48]), 'steel'), line(seg([1118, 0], [1118, 56]) + seg([1156, 40], [1156, 88]) + seg([1194, 72], [1194, 120]) + seg([1230, 104], [1230, 152]), 2.4), line([1, 2, 3, 4, 5, 6, 7, 8].map((i) => seg([1116 + i * 12.4, i * 10.4], [1116 + i * 12.4, 18 + i * 10.4])).join(''), 0.8));
  stair.add(station(1106, 47, 86, '74 St–Broadway', ['7', 'E', 'F', 'M', 'R']), `<g class="lamps">${raw(disc(1106, 78.6, 3.4), '#fffbe8', 1)}</g>`);
  stair.snow(line(seg([1138, 79.5], [1232, 157]), 4, 'snow')); // from the sign up

  const stripes = Array.from({ length: 40 }, (_, i) => `M${i * 34 + 6} ${G + 6}h15l-10 26h-15Z`).join('');
  const street = fill(rect(-4, -40, 1352, 40), '#8f938b') + line(seg([0, -7], [1344, -7]), 1.2) + fill(rect(-4, -7, 1352, 7), 'path', 1) + only('dry light', '7-17', `<path d="${stripes}" fill="${c('#c4c4b2')}" transform="translate(0 2)"/>`, 'g') + only('snow', '', fill(rect(-4, -7, 1352, 8), 'snow', 0) + fill(rect(-4, -40, 1352, 8), 'snow', 0), 'g');
  const railing = `<g>${line(posts.join(''), 0.9)}${line(rails.join(''), 1.6)}</g>`;

  return layer(back.done()) + bolts() + layer(s.done() + deck.done())
    + go(-120, 2300, HIGH + 7, 200, train(false), { way: 'pass', wait: 0.6, after: 0.18, left: false })
    + go(1464, -960, HIGH + 7, 200, train(true), { way: 'pass', wait: 0.6, after: 0.68, left: true })
    + layer(railing + steel.done() + stair.done() + street)
    + only('', '10-23,0-1', put(470, -3, stay(stander(LOOKS.gold, { apron: true, arm: 'M0.4 -18.4L4 -14L8 -13' }), 1.08)) + put(500, 3, stay(cart, 1.05) + steam(-18, -40, 0) + steam(-12, -42, 1.6)))
    + only('dry', '11-22', put(556, -4, only('warm', '', stay(stander({ ...LOOKS.blue }, {}))) + only('cold', '', stay(stander(LOOKS.blue, { coat: true }))), true))
    + only('', '6-22', go(-40, 1384, -4, 27, walker('office'), { after: 0.62 }))
    + only('', '7-23', go(1384, -40, -5, 25, walker('red'), { after: 0.42 }))
    + only('', '21-3', go(-40, 1384, -4, 24, walker('lilac'), { after: 0.55 }))
    + only('light !storm', '8-19', put(1010, 0, beasts.catSits()))
    + only('dark', '22-5', go(1060, 640, -2, 52, beasts.rat(false), { way: 'sneak', after: 0.4 }) + go(1092, 672, -2, 52, beasts.cat(), { way: 'sneak', after: 0.36 }))
    + weather();
}

export default {
  id: 'jackson', name: 'Jackson Heights', where: 'Roosevelt Avenue, Queens', crop: 446, draw,
  text: 'The 7 train passes above the shops, day and night, and on sunny days its tracks throw stripes of light on the street. By day a cat sits beside the fruit.',
  moments: [['Stripes of light at noon', { clock: 12, month: 6, weather: 'normal' }], ['Rush hour at 6 PM', { clock: 18, month: 11, weather: 'normal' }], ['Snow at 8 AM', { clock: 8, month: 1, weather: 'snow' }], ['Cat and rat at 2 AM', { clock: 2, month: 8, weather: 'normal' }, 600]],
};
