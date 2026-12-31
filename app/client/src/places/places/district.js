// A street for each community district that has no drawing of its own, put together from what the city's lot records (PLUTO) say of it.
// No such street exists. RULE says in one sentence how it is made, and KNOWN adds what the records don't know.
import { at, awning, bench, c, cap, dice, disc, escape, even, fill, G, house, lamp, line, pane, poly, raw, rect, roundel, seg, sheet, shop, slope, station, stoop, subway, tree, woods } from '../draw.js';
import { backs, span, towers } from '../behind.js';
import { beasts, biker, drifting, go, layer, only, put, stay, walker } from '../life.js';
import { curb, gleam, meadow, reeds, roof, shadow } from '../things.js';
import { COAL } from '../light.js';
import { CAKES, NOODLES, TEA } from '../signs.js';

export const RULE = 'Each kind of building gets as much of the street as it has of the district\'s floor space, with about as many floors as it has there on average, and kinds too rare to draw are left out.';

/** Small houses (r: in rows with a stoop, b: brick, wall to wall, d: with a garden and a driveway, t: Tudor), a station and its lines on
    weekdays (MTA's open data, data.ny.gov, December 2026), at most two things that everybody there knows, and the words for them.
    West is on the left: `<` puts the water or the park there. Nothing stands here that isn't sure. */
const KNOWN = {
  101: ['r', 'Bowling Green', '45', 'trade', 'Behind the street stands One World Trade Center.'], 102: ['r', 'Bleecker St', '6'], 103: ['r', 'Delancey St–Essex St', 'FMJZ', 'water williamsburg', 'The Williamsburg Bridge crosses the East River at the end of the street.'],
  104: ['r', '23 St', 'CE', 'garden yards', 'The High Line, a park on old railroad tracks, runs overhead.'], 105: ['r', '28 St', 'RW', 'empire', 'Behind the street stands the Empire State Building.'],
  106: ['r', '51 St', '6', 'chrysler', 'Behind the street stands the Chrysler Building.'], 107: ['r', '79 St', '1', 'park', 'The street ends at Central Park.'], 108: ['r', '86 St', '456', 'water queensboro', 'The Queensboro Bridge crosses the East River at the end of the street.'],
  109: ['r', '125 St', '1', 'el', 'The 1 train runs overhead, as it does at 125th Street.'], 110: ['r', '125 St', 'ABCD'], 111: ['r', '116 St', '6', 'water triborough', 'Across the water stands the Robert F. Kennedy Bridge, still often called the Triborough.'],
  112: ['b', '181 St', '1', 'water< washington', 'The George Washington Bridge crosses the Hudson at the end of the street.'], 201: ['b', '3 Av–149 St', '25'], 202: ['b', 'Intervale Av', '25', 'el', 'The 2 and 5 trains run overhead, as they do at Intervale Avenue.'],
  203: ['b', '', '', 'park', 'The street ends at Crotona Park.'], 204: ['b', '167 St', '4', 'el', 'The 4 train runs overhead, as it does at 167th Street.'], 205: ['b', 'Burnside Av', '4', 'el', 'The 4 train runs overhead, as it does at Burnside Avenue.'],
  206: ['b', '', '', 'park', 'The street ends at Bronx Park.'], 207: ['b', 'Kingsbridge Rd', '4', 'el', 'The 4 train runs overhead, as it does at Kingsbridge Road.'], 208: ['d', '', '', 'park', 'The street ends at Van Cortlandt Park.'],
  209: ['b', 'Parkchester', '6', 'el', 'The 6 train runs overhead, as it does at Parkchester.'], 210: ['d', '', '', 'water throgs', 'The Throgs Neck Bridge crosses the East River at the end of the street.'],
  211: ['bd', '', '', 'mall', 'Trees and a bike path line the street, as on Pelham Parkway.'], 212: ['d', '219 St', '25', 'el', 'The 2 and 5 trains run overhead, as they do at 219th Street.'], 301: ['b', 'Bedford Av', 'L', 'water< williamsburg midtown', 'The Williamsburg Bridge and Manhattan stand at the end of the street.'],
  302: ['r', 'Clark St', '23', 'water< brooklyn', 'The Brooklyn Bridge crosses the East River at the end of the street.'], 303: ['r', 'Nostrand Av', 'AC'], 304: ['b', 'Knickerbocker Av', 'M', 'el', 'The M train runs overhead, as it does at Knickerbocker Avenue.'],
  305: ['b', 'Norwood Av', 'JZ', 'el', 'The J and Z trains run overhead, as they do at Norwood Avenue.'], 306: ['r', 'Carroll St', 'FG'], 307: ['r', '45 St', 'R', 'park downtown', 'Sunset Park looks across to Lower Manhattan.'],
  308: ['r', 'Kingston Av', '3', 'mall', 'Trees and a bike path line the street, as on Eastern Parkway.'], 309: ['r', 'Winthrop St', '25', 'park<', 'The street ends at Prospect Park.'],
  310: ['bd', 'Bay Ridge Av', 'R', 'water< verrazzano', 'The Verrazzano-Narrows Bridge crosses the water at the end of the street.'], 311: ['bd', '79 St', 'D', 'el', 'The D train runs overhead, as it does at 79th Street.'],
  312: ['bd', 'Church Av', 'FG', 'mall', 'Trees and a bike path line the street, as on Ocean Parkway.'], 313: ['b', '', '', 'beach rides', 'The street ends at the boardwalk, the Wonder Wheel and the Parachute Jump.'], 314: ['d', '', ''],
  315: ['bd', '', '', 'water boats', 'The street ends at Sheepshead Bay.'], 316: ['b', 'Rockaway Av', '3', 'el', 'The 3 train runs overhead, as it does at Rockaway Avenue.'], 317: ['b', 'Church Av', '25'], 318: ['bd', '', '', 'water marsh', 'The street ends at the marshes of Jamaica Bay.'],
  401: ['b', '30 Av', 'NW', 'el hellgate', 'The N and W trains run overhead. Behind the street stands the Hell Gate Bridge.'], 402: ['b', '46 St–Bliss St', '7', 'el midtown', 'The 7 train runs overhead. Behind the street stands Midtown Manhattan.'],
  403: ['b', '82 St–Jackson Hts', '7', 'el midtown', 'The 7 train runs overhead. Behind the street stands Midtown Manhattan.'], 404: ['bd', '103 St–Corona Plaza', '7', 'el', 'The 7 train runs overhead, as it does at Corona Plaza.'], 405: ['b', '', ''], 406: ['t', 'Forest Hills–71 Av', 'EFMR'],
  407: ['bd', 'Flushing–Main St', '7', 'water whitestone', 'The Bronx-Whitestone Bridge crosses the East River at the end of the street.'], 408: ['td', '169 St', 'F', 'park', 'The street ends at Cunningham Park.'], 409: ['d', '', '', 'park<', 'The street ends at Forest Park.'],
  410: ['db', '', '', 'water boats', 'The street ends at the water, as in Howard Beach.'], 411: ['dt', '', '', 'water sails', 'The street ends at Little Neck Bay.'], 412: ['d', 'Jamaica Center', 'EJZ'], 413: ['dt', '', ''],
  414: ['d', '', '', 'beach', 'The street ends at the boardwalk and the ocean.'], 501: ['d', '', '', 'water downtown', 'Across the harbor stands Lower Manhattan.'], 502: ['d', '', '', 'beach verrazzano', 'The street ends at the boardwalk, with the Verrazzano-Narrows Bridge behind it.'],
  503: ['d', '', '', 'water sails', 'The street ends at Great Kills Harbor.'],
};
const KINDS = { house: 'houses for one or two families', walkup: 'walk-up apartment buildings', elevator: 'apartment buildings with elevators', loft: 'lofts', office: 'offices and hotels', shops: 'stores', works: 'factories and warehouses', public: 'schools, hospitals, churches and the like' };

/** Invented shops: what is in the window, and the name. */
const SHOPS = [['bread', 'Second Rise'], ['cups', 'Drip Dry'], ['pizza', 'Fold Here'], ['fruit', 'Ripe Now'], ['books', 'Dog Ears'], ['chairs', 'Part Time'], ['flowers', 'Stem Class'], ['cloth', 'Hem &amp; Haw'], ['fish', 'Scale Model'], ['shoes', 'Left &amp; Right'], ['bottles', 'Cork Board'], ['phones', 'Full Bars'], ['records', 'Needle Work'],
  ['lamps', 'Watt Else'], ['boxes', 'Corner Case'], ['bags', 'Bag Check'], ['pies', 'Crust Fund'], ['trains', 'Small Gauge'], ['jewels', 'Nice Ring'], ['bowls', 'Room for More'], ['teapots', 'Steep Street'], ['bread', 'Rye Smile'], ['fruit', 'Peel Deal'], ['chairs', 'Fringe Case'], ['cloth', 'Sock Drawer'], ['boxes', 'Spare Key'], ['cups', 'Cup &amp; Down'], ['pizza', 'Eighth Slice'], ['flowers', 'Petals to Go'], ['bottles', 'Bottle Neck']];

/* ---------- the buildings: each stands at x, is w wide and has f floors ---------- */

/** One floor's height. Many floors are lower ones, so that every roof leaves room for a curve above it. */
const storey = (f) => (f > 1 ? (178 * (1 - Math.exp((1 - f) / 5))) / (f - 1) : 0);

/** A door under a canopy, and windows on both sides. */
function lobby(s, x, w, h, trim, base = 'stone') {
  const mid = x + w / 2; let panes = '';
  for (let dx = 32; dx < w / 2 - 9; dx += 27) panes += pane(mid - dx - 8, 12, 16, h - 22) + pane(mid + dx - 8, 12, 16, h - 22);
  s.add(fill(rect(x, 0, w, h), base), line(seg([x, 7], [x + w, 7]) + seg([x, h - 4], [x + w, h - 4]), 0.7), panes, fill(rect(mid - 13, 0, 26, h - 11), 'glass'), `<g class="lamps">${raw(rect(mid - 13, 0, 26, h - 11), '#f7c873', 1.2)}</g>`, line(seg([mid, 0], [mid, h - 11]), 1.1), fill(rect(mid - 19, h - 12, 38, 6), trim));
}
/** Shops side by side under one roof. */
function shops(s, { x, w }, d, h = 42) {
  const count = Math.max(1, Math.round(w / 88)), each = w / count;
  for (let i = 0; i < count; i++) {
    const [sells, name] = d.names.pop() ?? ['boxes'], size = Math.min(12.5, (each - 8) / ((name ?? '').replace('&amp;', '&').length * 0.56)), half = ((name ?? '').length * size) / 4 + 6, mid = x + (i + 0.5) * each,
      hidden = !name || each < 56 || Math.abs(mid - d.door) < 62 + each / 2 || d.posts.some((post) => Math.abs(post - mid) < half), board = d.other(['steel', 'blue', 'ox', 'red', 'brown', 'tar']), stripe = d.roll() < 0.7 ? d.other(['steel', 'red', 'yellow', 'blue', 'brick']) : undefined;
    shop(s, { x: x + i * each, w: each, h, board, stripe, sells, text: hidden ? undefined : name, size, door: d.roll() < 0.5 ? 0 : 1, crates: sells === 'fruit' });
  }
}
const tops = (d, w, many = 1) => { const all = [], kinds = d.mix(['hatch', 'vents', 'chimney', 'dish', 'aerial', 'cooler', 'solar', 'garden', 'washing', 'coop']); let x = 8 + d.roll() * 12; while (all.length < many && x < w - 52) { all.push([kinds.pop(), x]); x += 58 + d.roll() * 30; } return all; };

const BUILD = {
  walkup(s, { x, w, f, avenue }, d) {
    const wall = d.other(d.rows ? ['brown', 'lime', 'brick', 'ox', 'tan'] : ['brick', 'tan', 'ox', 'cream', 'stone', 'brown']), dark = ['brick', 'ox', 'brown'].includes(wall), trim = dark ? d.of(['trim', 'tan', 'stone']) : d.of(['brick', 'ox', 'steel']), high = storey(f);
    const top = house(s, { x, w, floors: f - 1, cols: Math.max(2, Math.round(w / 26)), storey: high, shop: 42, wall, lintel: trim, sill: trim, arch: d.roll() < 0.3, courses: d.roll() < 0.25, ...(d.roll() < 0.75 ? { cornice: d.other(['steel', 'ox', 'wood', 'tar', dark ? 'trim' : 'brown']) } : { crown: trim }), roof: tops(d, w), tanks: f > 4 && d.roll() < 0.4 ? [[w - 24, 26, 42]] : [] });
    if (f > 3 && d.roll() < 0.6) escape(s, { left: x + w * 0.2, right: x + w * 0.8, floors: f - 1, storey: high, shop: 42, top });
    if (avenue) return shops(s, { x, w }, d);
    const wide = Math.min(w, 76), left = d.roll() < 0.5 ? x : x + w - wide; stoop(s, { x: left, w: wide, h: 40, steps: dark ? wall : 'trim', door: d.of(['steel', 'wood', 'ox']) });
    for (let px = left > x ? x + 9 : x + wide + 4; px + 14 < (left > x ? left : x + w - 3); px += 24) s.add(sash(px, 11, 13, 20));
    return undefined;
  },
  elevator(s, { x, w, f, avenue }, d) {
    // from before the war, with a water tank; a plain slab with wide windows; or one with balconies
    const tall = f > 8, age = d.other(tall ? ['old', 'slab', 'porch'] : ['old', 'old2', 'slab']), old = age[0] === 'o', wall = d.other(old ? ['brick', 'tan', 'ox', 'brown', 'lime'] : ['cream', 'stone', 'brick', 'marble', 'tan']), trim = ['brick', 'ox', 'brown'].includes(wall) ? 'trim' : d.of(['brick', 'ox', 'steel']), high = storey(f), low = old && tall ? Math.round(f * d.of([0.6, 0.75])) : f, cols = Math.round(w / (old ? (tall ? 15 : 19) : 25)), skip = d.of([3, 4, 5]);
    const look = { storey: high, wall, lintel: old && !tall ? trim : undefined, sill: tall ? null : trim, split: old && !tall, panes: old ? 1 : 2, fat: old ? 0.56 : 0.72, tall: old ? 0.58 : 0.5, courses: age === 'slab', coolers: tall ? 0.1 : 0.3, parapet: 8, columns: old ? (col) => (col + 1) % skip !== 0 || col === cols - 1 : undefined };
    let top = house(s, { x, w, floors: low - 1, cols, shop: 40, ...look, ...(old && !tall && d.roll() < 0.5 ? { cornice: trim } : { crown: trim }), tanks: old && low === f && f > 5 ? [[w * 0.27, 30, 44]] : [], shed: old ? undefined : [w * 0.3, w * 0.34, 13], roof: low === f ? [[old ? 'cooler' : 'vents', w * 0.72]] : [] });
    if (low < f) top = house(s, { x: x + w * 0.16, w: w * 0.68, floors: f - low, cols: Math.round(cols * 0.66), shop: 2, foot: top, ...look, crown: trim, columns: undefined, tanks: [[w * 0.34, 28, 38]] });
    if (old && low === f) { s.add(fill(rect(x + w * 0.38, top, w * 0.24, 10), wall), fill(rect(x + w * 0.38 - 2, top + 8, w * 0.24 + 4, 4), trim)); s.snow(cap(x + w * 0.37, x + w * 0.63, top + 12, 3)); }
    if (age === 'porch') { const cell = (w - 16) / cols, on = [1, cols - 2].map((col) => x + 8 + cell * col); s.add(fill(Array.from({ length: f - 1 }, (_, i) => on.map((px) => rect(px - 1, 40 + i * high + high * 0.12, cell + 2, high * 0.36)).join('')).join(''), trim === 'trim' ? 'stone' : 'copper', 0.9)); }
    if (avenue) shops(s, { x, w }, d, 40); else { lobby(s, x, w, 38, d.other(['steel', 'ox', 'blue', 'brown']), old ? d.of(['stone', 'lime', 'stone']) : d.of(['marble', 'stone', 'brown'])); if (d.roll() < 0.5) d.front.push(['planter', x + w / 2 - 27], ['planter', x + w / 2 + 27]); }
  },
  office(s, { x, w, f }, d) {
    const wall = d.other(['#9fbcc2', 'stone', '#7f9ea6', 'marble', 'tar']), high = storey(f);
    house(s, { x, w, floors: Math.max(1, f - 1), cols: Math.max(3, Math.round(w / (f > 8 ? 16 : 22))), storey: Math.max(high, f < 3 ? 34 : 0), shop: 40, wall, kind: 'mid', fat: 0.8, tall: 0.66, split: false, sill: null, coolers: 0, crown: wall === 'stone' ? 'steel' : 'stone', courses: true, margin: 5, roof: [['cooler', w * 0.2], ['vents', w * 0.62]] });
    s.add(fill(rect(x + 4, 0, w - 8, 34), 'glass'), `<g class="lamps">${raw(rect(x + 4, 0, w - 8, 34), '#ffe3a0', 1.2)}</g>`, line(Array.from({ length: Math.round(w / 15) }, (_, i, n = Math.round(w / 15)) => seg([x + 4 + (i * (w - 8)) / n, 0], [x + 4 + (i * (w - 8)) / n, 34])).join('') + seg([x + 4, 24], [x + w - 4, 24]), 0.9));
  },
  shops(s, { x, w, f }, d) {
    const wall = d.other(['brick', 'stone', 'ox', 'tan']);
    if (f > 1) house(s, { x, w, floors: f - 1, cols: Math.max(2, Math.round(w / 34)), storey: storey(f), shop: 46, wall, fat: 0.72, panes: 2, crown: 'trim', coolers: 0.2, roof: tops(d, w, 2) });
    else { s.add(fill(rect(x + 1, 0, w - 2, 51), wall), fill(rect(x - 2, 48, w + 4, 5), d.of(['steel', 'trim', 'ox']))); for (const [what, dx] of tops(d, w, 2)) roof(s, ['hatch', 'vents', 'cooler', 'dish'].includes(what) ? what : 'cooler', x + dx, 53); s.snow(cap(x - 2, x + w + 2, 54, 3)); }
    shops(s, { x: x + 2, w: w - 4 }, d, 46);
  },
  works(s, { x, w, f }, d) {
    const wall = d.other(['brick', 'stone', 'blue', 'tan', 'ox']), h = 58, teeth = Math.max(2, Math.round(w / 46)), each = w / teeth;
    if (f > 1) house(s, { x, w, floors: f - 1, cols: Math.max(3, Math.round(w / 32)), storey: Math.max(28, storey(f)), shop: 44, wall, kind: 'mid', fat: 0.78, tall: 0.66, panes: 3, crown: 'trim', coolers: 0, roof: [['vents', 14]], tanks: w > 120 ? [[w - 40, 30, 48]] : [] });
    else {
      s.add(...Array.from({ length: teeth }, (_, i) => fill(poly([x + i * each, h], [x + i * each, h + 20], [x + (i + 1) * each, h]), 'stone') + fill(poly([x + i * each + 3, h + 2], [x + i * each + 3, h + 15], [x + i * each + each * 0.28, h + 8.6], [x + i * each + each * 0.28, h + 2]), 'glass', 0.9)), fill(rect(x, 0, w, h), wall), fill(rect(x - 1.5, h - 3, w + 3, 5), 'trim'), shadow(rect(x + w - 4.5, 0, 4.5, h)));
      s.snow(...Array.from({ length: teeth }, (_, i) => line(seg([x + i * each + 2, h + 20], [x + (i + 1) * each - 4, h + 3]), 4, 'snow')));
    }
    // a gate that rolls up, a truck before another one, and a small door
    const gates = Math.max(1, Math.floor((w - 26) / 46)), step = (w - 26) / gates;
    for (let i = 0; i < gates; i++) { const left = x + 8 + i * step + (step - 36) / 2; s.add(fill(rect(left, 0, 36, 33), i % 3 ? 'stone' : 'steel'), line([6, 12, 18, 24].map((up) => seg([left, up], [left + 36, up])).join(''), 0.7), fill(rect(left - 2, 32, 40, 4), 'tar', 1)); if (i % 3 === 1 || gates === 1) s.add(at(left + 18, 0, truck(d.of(['blue', 'red', 'steel'])))); }
    s.add(fill(rect(x + w - 19, 0, 12, 24), 'tar'), `<g class="lamps">${raw(disc(x + w - 13, 30, 2.6), '#fff3c4', 0.8)}</g>`);
  },
  public(s, { x, w, f }, d) { (w < 112 && f < 5 ? church : school)(s, x, w, f, d); },
  house(s, { x, w, f, style }, d) {
    if (style === 'd' || style === 't') return home(s, x, w, f, d, style === 't');
    if (style === 'r') { const wall = d.other(['brown', 'lime', 'brick', 'brown', 'ox']); house(s, { x, w, floors: f, cols: w > 74 ? 3 : 2, storey: f > 3 ? 31 : 34, shop: 38, wall, lintel: wall === 'brown' ? 'brown' : 'trim', arch: d.roll() < 0.5, cornice: d.of(['tar', 'brown', 'steel']), coolers: 0.2, roof: tops(d, w) }); stoop(s, { x, w, h: 40, steps: wall === 'brick' ? 'brown' : wall, door: d.of(['wood', 'steel', 'ox']) }); return undefined; }
    // brick, wall to wall: a door beside a wide window, and a strip of garden behind a fence
    const wall = d.id === '405' ? d.other(['tan', '#d9b878', '#e0c48c']) : d.other(['brick', 'tan', 'ox', '#c98a5a']), flip = d.roll() < 0.5, dx = flip ? x + w - 24 : x + 8;
    house(s, { x, w, floors: f, cols: 2, storey: 35, shop: 9, wall, fat: 0.62, panes: 2, lintel: 'trim', ...(d.roll() < 0.6 ? { cornice: d.other(['steel', 'brown', 'trim', 'ox']) } : { crown: 'trim' }), columns: (col, floor) => floor > 0 || col === (flip ? 0 : 1), roof: tops(d, w) });
    s.add(fill(rect(dx, 9, 15, 29), d.of(['steel', 'wood', 'red'])), pane(dx + 4, 24, 7, 9), fill(rect(dx - 4, 0, 23, 4.5) + rect(dx - 2, 4.5, 19, 4.5), 'stone')); awning(s, dx - 4, 38, 23, 7, d.of(['steel', 'red', 'blue']), 'trim', 6);
    s.add(line(Array.from({ length: Math.floor((w - 34) / 5) }, (_, i) => seg([(flip ? x + 4 : x + 32) + i * 5, 0], [(flip ? x + 4 : x + 32) + i * 5, 12])).join('') + seg([flip ? x + 2 : x + 30, 10], [flip ? x + w - 32 : x + w - 2, 10]), 1.2));
    return undefined;
  },
};
BUILD.loft = BUILD.works;

/** A truck, seen from the front. */
const truck = (color) => fill('M-13 -8V-40H13V-8Z', 'marble') + fill('M-11.6 -4V-17L-9 -29H9L11.6 -17V-4Z', color) + fill('M-9 -18L-7.4 -26.6H7.4L9 -18Z', 'glass', 0.9) + fill('M-13 0V-6H-7V0ZM7 0V-6H13V0Z', 'tar', 0.9) + fill('M-10 -9h4v-3.6h-4zM6 -9h4v-3.6h-4z', '#fffbe8', 0.8) + line('M-4.6 -8.6H4.6M-4.6 -11.6H4.6', 1);
/** A car in a driveway, from the front. */
const sedan = (color) => fill('M-11.6 0V-5H-6.6V0ZM6.6 0V-5H11.6V0Z', 'tar', 0.9) + fill('M-12.4 -3V-9.6Q-12.4 -11.6 -9.8 -12L-7.4 -18.4H7.4L9.8 -12Q12.4 -11.6 12.4 -9.6V-3Z', color, 1.2) + fill('M-8 -12L-6.2 -16.8H6.2L8 -12Z', 'glass', 0.8) + fill('M-10.6 -7h4v-2.8h-4zM6.6 -7h4v-2.8h-4z', '#fffbe8', 0.7) + fill('M-3.6 -4.4h7.2v-2.8h-7.2z', 'marble', 0.6);
const sash = (x, up, w = 12, h = 19) => fill(rect(x - 2.4, up - 2.4, w + 4.8, h + 4.8), 'trim', 0.9) + pane(x, up, w, h) + line(seg([x, up + h / 2], [x + w, up + h / 2]), 0.9);

/** A house with a garden, and a car beside it. Its gable, its roof, its porch and its colors differ. */
function home(s, x, w, f, d, tudor) {
  const wide = Math.min(96, w - 36), flip = d.roll() < 0.5, l = flip ? x + w - wide - 7 : x + 7, r = l + wide, mid = (l + r) / 2, eave = 8 + 30 * Math.min(f, 2), roofs = d.other(['tar', 'ox', 'brown', 'steel']), wall = tudor ? 'cream' : d.other(['cream', '#a9bfa6', 'marble', '#9db3bd', 'tan', '#c7a98a']), kind = tudor ? 'tudor' : d.other(['front', 'side', 'barn']), way = flip ? x + 17 : x + w - 17;
  s.add(fill(rect(way - 14, 0, 28, 25), wall), fill(poly([way - 17, 24], [way, 37], [way + 17, 24]), roofs), fill(rect(way - 10, 0, 20, 19), 'trim'), line(seg([way - 10, 6], [way + 10, 6]) + seg([way - 10, 12], [way + 10, 12]), 0.7), fill(rect(way - 15, 0, 30, 2.4), 'path', 0.8));
  if (d.roll() < 0.75) s.add(at(way, 1, sedan(d.other(['red', 'blue', 'steel', 'stone', 'tar']))));
  s.add(fill(rect(flip ? r - 20 : l + 10, eave + 10, 10, 32), 'brick'), fill(rect(l, 5, wide, eave - 5), wall));
  const boards = (up, high) => line(Array.from({ length: Math.floor(high / 5.4) }, (_, i) => seg([l, up + (i + 1) * 5.4], [r, up + (i + 1) * 5.4])).join(''), 0.45);
  const gable = (a, b, high, inner = wall) => { const m = (a + b) / 2, k = high / (m - a); s.add(fill(poly([a, eave - 1], [m, eave + high], [b, eave - 1]), inner), sash(m - 5, eave + high * 0.2, 10, Math.min(16, high * 0.42)), fill(poly([a - 7, eave - 4], [m, eave + high + 6], [b + 7, eave - 4], [b + 0.6, eave - 4], [m, eave + high - 2], [a - 0.6, eave - 4]), roofs)); s.snow(fill(poly([a - 4, eave + 1], [m, eave + high + 10], [b + 4, eave + 1], [b - 2, eave + 4 - k], [m, eave + high + 4.6], [a + 2, eave + 4 - k]), 'snow', 1)); };
  if (kind === 'front') { s.add(boards(5, eave - 8)); gable(l, r, 38); } else if (kind === 'barn') {
    s.add(boards(5, eave - 8), fill(poly([l - 5, eave - 3], [l + 5, eave + 22], [mid, eave + 38], [r - 5, eave + 22], [r + 5, eave - 3]), roofs), fill(poly([l + 2, eave - 3], [l + 10, eave + 19], [mid, eave + 32], [r - 10, eave + 19], [r - 2, eave - 3]), wall), sash(mid - 17, eave + 3), sash(mid + 5, eave + 3));
    s.snow(fill(poly([l + 5, eave + 22], [mid, eave + 38], [r - 5, eave + 22], [r - 6, eave + 27], [mid, eave + 43], [l + 6, eave + 27]), 'snow', 1));
  } else {
    s.add(tudor ? fill(rect(l, 5, wide, 32), 'brick') : boards(5, eave - 8), fill(poly([l - 7, eave - 3], [l + 9, eave + 33], [r - 9, eave + 33], [r + 7, eave - 3]), roofs));
    s.snow(fill(poly([l + 2, eave + 17], [l + 9, eave + 37], [r - 9, eave + 37], [r - 2, eave + 17], [mid, eave + 24]), 'snow', 1));
    if (tudor) { const a = flip ? l + 2 : r - 50, m = a + 24; s.add(fill(rect(a, 5, 48, 32), 'brick'), fill(rect(a, 37, 48, eave - 38), wall)); gable(a, a + 48, 36); s.add(line(seg([a + 1, 37], [a + 47, 37]) + seg([a + 12, 37], [a + 12, eave + 8]) + seg([a + 36, 37], [a + 36, eave + 8]) + seg([a, eave - 2], [a + 48, eave - 2]) + seg([a + 1, 38], [a + 11, eave - 3]) + seg([a + 47, 38], [a + 37, eave - 3]), 2.2, 'wood'), sash(m - 7, 41, 14, 16), sash(m - 8, 13, 16, 17)); } else gable(mid - 17, mid + 17, 25);
  }
  const door = flip ? l + 14 : r - 27, other = flip ? r - 24 : l + 12;
  if (tudor) s.add(fill(`M${flip ? r - 27 : l + 13} ${G - 5}v-20a8 8 0 0 1 16 0v20Z`, 'wood'), sash(flip ? r - 24 : l + 14, 44, 13, 15));
  else {
    s.add(sash(l + 12, eave - 25), sash(r - 24, eave - 25), wide > 84 && kind !== 'side' ? sash(mid - 6, eave - 25) : '', fill(rect(door, 6, 14, 26), d.of(['red', 'steel', 'wood', 'blue'])), sash(other, 13, 14, 17));
    if (d.roll() < 0.7) { // a porch
      const n = Math.round(wide / 24); s.add(fill(rect(l + 1, 3, wide - 2, 5), 'wood'), fill(Array.from({ length: n + 1 }, (_, i) => rect(l + 2 + (i * (wide - 7)) / n, 8, 3, 26)).join(''), 'trim', 0.9), fill(poly([l - 4, 33], [l + 5, 42], [r - 5, 42], [r + 4, 33]), roofs), line(Array.from({ length: Math.floor(wide / 5) - 1 }, (_, i) => l + 4 + i * 5).filter((px) => px < door - 2 || px > door + 16).map((px) => seg([px, 8], [px, 17])).join('') + (flip ? seg([door + 17, 17], [r - 2, 17]) : seg([l + 2, 17], [door - 3, 17])), 1));
      s.snow(cap(l, r, 41, 3));
    }
  }
  s.add(fill(rect(l - 5, 0, wide + 10, 5), 'grass'), fill(poly([door - 3, 0], [door, 5], [door + 14, 5], [door + 17, 0]), 'path', 0.8), fill([0, 9, 19].map((dx) => `M${other + dx - 8} ${G - 4}a7 ${7 + (dx % 4)} 0 0 1 14 0z`).join(''), 'pine', 1, 'leaf'));
  s.snow(fill(rect(l - 5, 1, wide + 10, 5), 'snow', 0));
}

function school(s, x, w, f, d) {
  const wall = d.other(['brick', 'tan', 'ox']), mid = x + w / 2, top = house(s, { x, w, floors: Math.max(1, f - 1), cols: Math.max(3, Math.round(w / 25)), storey: Math.max(storey(f), f < 3 ? 36 : 0), shop: 40, wall, lintel: 'lime', sill: 'lime', fat: 0.72, tall: 0.64, panes: 2, courses: f < 6, coolers: 0.15, crown: 'lime', parapet: 9 });
  if (f < 6) { s.add(fill(poly([mid - 26, top - 1], [mid - 26, top + 8], [mid, top + 21], [mid + 26, top + 8], [mid + 26, top - 1]), 'lime'), line(disc(mid, top + 8, 5), 1)); s.snow(fill(poly([mid - 27, top + 8], [mid, top + 21], [mid + 27, top + 8], [mid + 24, top + 13], [mid, top + 25], [mid - 24, top + 13]), 'snow', 1)); }
  lobby(s, x, w, 38, 'lime', 'lime');
  const fx = x + w * 0.16; // the flag on the roof
  s.add(line(seg([fx, top], [fx, top + 34]), 1.8), fill(`M${fx} ${G - top - 33}q6 -2 11 0t11 0v13q-6 2 -11 0t-11 0Z`, 'trim', 1), line(`M${fx + 1} ${G - top - 29}q5 -2 10 0t10 0m-20 5q5 -2 10 0t10 0`, 1.9, 'red'), fill(rect(fx, top + 25.6, 9, 7), 'blue', 0));
}

function church(s, x, w, f, d) {
  const wall = d.other(['stone', 'brick', 'lime']), trim = wall === 'brick' ? 'trim' : 'brown', flip = d.roll() < 0.5 ? 1 : 0, t = flip ? x + w - 27 : x + 3, a = flip ? x + 3 : x + 28, b = a + w - 31, m = (a + b) / 2, high = 54, up = high + (b - a) * 0.52, arch = (left, foot, wide, h) => `M${left} ${G - foot}V${G - foot - h}Q${left} ${G - foot - h - wide * 0.5} ${left + wide / 2} ${G - foot - h - wide * 0.8}Q${left + wide} ${G - foot - h - wide * 0.5} ${left + wide} ${G - foot - h}V${G - foot}Z`;
  s.add(fill(poly([a, 0], [a, high], [m, up], [b, high], [b, 0]), wall), fill(poly([a - 4, high - 4], [m, up + 6], [b + 4, high - 4], [b - 1, high - 4], [m, up - 1], [a + 1, high - 4]), trim), `<path class="w" d="${disc(m, up - (up - high) * 0.62, 9)}"/>`, line(disc(m, up - (up - high) * 0.62, 12) + seg([m - 9, up - (up - high) * 0.62], [m + 9, up - (up - high) * 0.62]) + seg([m, up - (up - high) * 0.62 - 9], [m, up - (up - high) * 0.62 + 9]), 0.9));
  s.add(fill(arch(m - 11, 3, 22, 24), trim, 1), fill(arch(m - 8, 3, 16, 22), 'wood', 1), line(seg([m, 3], [m, 34]), 0.9), ...[a + 6, b - 15].map((left) => `<path class="w" d="${arch(left, 12, 9, 18)}"/>`), fill(rect(m - 17, 0, 34, 3), 'stone'));
  s.add(fill(rect(t, 0, 24, 92), wall), fill(rect(t - 2, 88, 28, 5) + rect(t - 1, 50, 26, 3), trim), `<path class="w" d="${arch(t + 7, 16, 10, 16)}"/>`, raw(arch(t + 6, 62, 12, 14), '#274247', 1.1), fill(poly([t - 2, 93], [t + 12, 146], [t + 26, 93]), d.of(['copper', 'tar', 'steel'])), line(seg([t + 12, 146], [t + 12, 159]) + seg([t + 8, 154], [t + 16, 154]), 1.7));
  s.snow(fill(poly([a - 2, high], [m, up + 10], [b + 2, high], [b - 3, high], [m, up + 4], [a + 3, high]), 'snow', 1), fill(poly([t + 3, 108], [t + 12, 149], [t + 21, 108], [t + 12, 113]), 'snow', 1));
}

/* ---------- what everybody there knows ---------- */

/** Bridges and towers in the haze. x is where the street ends, and `way` points out over the water, 1 to the right and -1 to the left. */
const hung = (h, road, apart, wide) => (x, way) => { const near = x + way * 150, far = near - way * apart; return span(Math.min(near, far), Math.max(near, far), h, road, { farther: false, wide }); };
const FAR = {
  williamsburg: hung(204, 92, 330, 18), brooklyn: hung(196, 92, 300, 24), washington: hung(244, 112, 380, 24), verrazzano: hung(252, 100, 420, 16), throgs: hung(224, 98, 350, 11), whitestone: hung(232, 100, 360, 10), triborough: hung(208, 94, 310, 14),
  queensboro(x, way) {
    const posts = [-520, -300, -90, 60, 280].map((dx) => x + way * dx).sort((a, b) => a - b), road = 92;
    let chords = '', bars = '';
    posts.forEach((a, i) => { const b = posts[i + 1]; if (!b) return; const top = (p) => 124 + 50 * Math.abs(1 - 2 * p) ** 1.4, n = Math.round((b - a) / 15), on = (j) => [a + ((b - a) * j) / n, top(j / n)]; chords += seg(...Array.from({ length: n + 1 }, (_, j) => on(j))); for (let j = 0; j < n; j++) bars += seg([on(j)[0], road], on(j)) + seg(j < n / 2 ? on(j) : [on(j)[0], road], j < n / 2 ? [on(j + 1)[0], road] : on(j + 1)); });
    return `<path d="${rect(posts[0] - 300, road - 4, 1500, 6)}${posts.map((a) => rect(a - 5, 0, 10, 176) + poly([a - 5, 176], [a, 204], [a + 5, 176])).join('')}" fill="var(--far)"/><path d="${chords}" fill="none" stroke="var(--far)" stroke-width="4"/><path d="${bars}" stroke="var(--far)" stroke-width="1.3"/>`;
  },
  hellgate(x) {
    const half = 190, bow = (p, high) => 60 + high * (1 - p * p), arc = (high) => Array.from({ length: 25 }, (_, i) => [x - half + (i * half) / 12, bow(i / 12 - 1, high)]);
    return `<path d="${rect(x - 700, 122, 1400, 7)}${[-1, 1].map((side) => rect(x + side * (half + 14) - 17, 0, 34, 186) + rect(x + side * (half + 14) - 21, 180, 42, 7) + rect(x + side * (half + 14) - 12, 187, 24, 12)).join('')}${poly(...arc(178), ...arc(150).reverse())}" fill="var(--far)"/><path d="${Array.from({ length: 23 }, (_, i) => { const p = (i + 1) / 12 - 1; return seg([x + p * half, 124], [x + p * half, bow(p, 150)]); }).join('')}" stroke="var(--far)" stroke-width="2"/>`;
  },
  midtown: (x) => towers([[x - 250, 36, 214, 'steps'], [x - 196, 30, 232, 'plain'], [x - 150, 38, 222, 'tank'], ['empire', x - 62, 296], [x - 28, 34, 236, 'steps'], [x + 12, 32, 250, 'plain'], ['chrysler', x + 78, 280], [x + 104, 36, 228, 'steps'], [x + 146, 30, 242, 'mast'], ['citi', x + 204, 262], ['park432', x + 254, 290], [x + 276, 34, 236, 'plain'], ['steinway', x + 334, 284]], { farther: true }),
  downtown: (x) => towers([[x - 118, 26, 168, 'plain'], [x - 84, 24, 190, 'steps'], ['trade', x - 36, 282], [x - 12, 26, 204, 'plain'], ['woolworth', x + 34, 204], [x + 52, 26, 186, 'plain'], [x + 84, 24, 212, 'mast'], ['pine', x + 124, 226], [x + 142, 28, 192, 'steps'], [x + 178, 26, 164, 'plain']], { farther: true }),
  trade: (x) => towers([['trade', x, 326]], { farther: true }), empire: (x) => towers([['empire', x, 322]], { farther: true }), chrysler: (x) => towers([['chrysler', x, 316], ['citi', x + 130, 286]], { farther: true }), yards: (x) => towers([['yards', x, 304], [x - 84, 44, 276, 'slant'], [x + 52, 40, 262, 'plain']], { farther: true }),
};

/** The steel deck of the elevated trains, or of the garden on old tracks. */
const LOW = 92, HIGH = 114, POSTS = [84, 336, 588, 840, 1092, 1322];
function deck(s, garden) {
  const color = garden ? 'tar' : 'steel', along = (step, one) => Array.from({ length: Math.ceil(1344 / step) }, (_, i) => one(i * step + step / 2)).join('');
  s.add(raw(rect(0, 0, 1344, LOW + 4), '#12202230'));
  if (garden) { s.add(`<g class="if" data-if="leaves">${fill(along(84, (x) => `M${x - 30} ${G - HIGH}q2 -13 12 -11q6 -9 15 -3q11 -6 16 4q12 -1 14 10z`), 'linden', 1, 'leaf')}</g>`); for (let x = 30; x < 1344; x += 61) reeds(s, x, HIGH, 5, 15, x % 7); for (const x of [150, 420, 700, 930, 1230]) tree(s, x, 52, { kind: x % 4 ? 'cherry' : 'linden', foot: HIGH, trunk: 'marble' }); }
  s.add(line(along(14, (x) => seg([x, HIGH], [x, HIGH + 12])), 0.9), line(seg([0, HIGH + 12], [1344, HIGH + 12]) + seg([0, HIGH + 6], [1344, HIGH + 6]), 1.5));
  s.add(fill(rect(-4, LOW, 1352, HIGH - LOW), color), fill(rect(-4, HIGH - 4, 1352, 5) + rect(-4, LOW - 2, 1352, 5), color), line(along(28, (x) => seg([x, LOW + 3], [x, HIGH - 4])), 1.1));
  for (const x of POSTS) s.add(fill([-1, 1].map((side) => poly([x + side * 6, LOW - 2], [x + side * 30, LOW - 2], [x + side * 6, LOW - 26])).join('') + rect(x - 7, 0, 14, LOW - 2) + rect(x - 11, 0, 22, 8), color), line([12, 26, 40, 54, 68].map((up) => seg([x - 5, up], [x + 5, up + 9])).join(''), 0.9));
  s.snow(cap(-6, 1350, HIGH + 1, 5));
}
/** Five cars of a train to the right. For one to the left all is a mirror image, so the letter is turned back. */
function train(route, flip) {
  const box = (x, y, w, h) => `M${x} ${y}h${w}v${h}h${-w}z`, glass = [22, 72, 122].map((x) => box(x + 1.5, -31, 6.4, 14) + box(x + 10, -31, 6.4, 14)).join('') + [5, 43, 62, 94, 108].map((x) => box(x, -31, 9, 13)).join('');
  const one = (i) => `<g transform="translate(${-164 * (5 - i)} 0)">${fill([14, 32, 126, 144].map((x) => disc(x, G - 0.5, 4.6).replace(/^M(\S+) \S+/, 'M$1 0')).join(''), 'tar', 1)}${fill('M0 0V-34Q0 -41 7 -41H153Q160 -41 160 -34V0Z', 'stone')}${line(`M0 -6H160M0 -10H160${[22, 72, 122].map((x) => `${box(x, -34, 18, 31)}M${x + 9} -34v31`).join('')}`, 0.9)}<path d="${glass}" fill="${c('glass')}" stroke="${COAL}"/><path class="lamps" d="${glass}" fill="#ffe08a" stroke="${COAL}"/>${i === 4 ? fill('M155 -8h5v3h-5z', '#fffbe8', 0.8) : i ? '' : fill('M0 -8h4v3h-4z', 'red', 0.8)}<g transform="translate(57 -24.5)${flip ? ' scale(-1 1)' : ''}"><g class="even">${roundel(route, 4.6, 0.8)}</g></g></g>`;
  return `<svg class="own" width="1" height="1">${[0, 1, 2, 3, 4].map(one).join('')}</svg>`;
}
/** The stairs up to the trains, with the station's sign. */
function stairs(s, x, name, lines) {
  s.add(fill(poly([x, 0], [x + 12, 0], [x + 122, LOW + 6], [x + 110, LOW + 6]), 'steel'), fill(poly([x - 2, 18], [x + 110, 112], [x + 110, 94], [x - 2, 0]), 'tar'), fill(poly([x - 2, 48], [x - 2, 58], [x + 112, 154], [x + 122, 154], [x + 122, 146]), 'steel'), line([0, 38, 76, 112].map((dx) => seg([x + dx, dx * 0.84], [x + dx, dx * 0.84 + 48])).join(''), 2.4), line(Array.from({ length: 8 }, (_, i) => seg([x + 10 + i * 12.4, 8 + i * 10.4], [x + 10 + i * 12.4, 28 + i * 10.4])).join(''), 0.8));
  const w = Math.max(62, name.length * 5.7 + 10); s.add(station(x - 8, 47, w, name, [...lines]));
}

/** Boats that lie at the quay, and what else is on the water. */
const boat = fill('M-40 -9Q-20 -6 34 -12Q31 4 24 5H-32Q-38 2 -40 -9Z', 'marble') + fill('M-37 -1Q0 2 31 -2L29 2H-34Z', 'red', 0) + fill('M-14 -8V-27H10L14 -9Z', 'cream') + fill('M-10 -16V-24H-2V-16ZM1 -16V-24H8L10 -16Z', 'glass', 0.9) + fill('M-17 -27H13V-30H-17Z', 'steel', 1.1) + line('M-4 -30V-56M-4 -52L-30 -9M-4 -52L26 -11', 1.3) + fill('M-34 -9V-15H-22V-8Z', 'blue', 1);
const sailer = (color) => fill('M-26 -6H28Q22 4 16 5H-20Q-25 2 -26 -6Z', color) + line('M2 -6V-66M2 -12H-20', 1.8) + line('M2 -64L28 -7M2 -64L-26 -7', 0.7) + fill('M1 -13H-20Q-21 -17 -17 -17H1Z', 'blue', 1);
function water(back, s, x, way, end, things) {
  const area = (up, down) => `M${x} ${G - up}H${end}V${G + down}H${x}Z`, on = (dx) => x + way * dx;
  back.add(`<path d="M${x - way * 30} ${G - 20}${Array.from({ length: 10 }, (_, i) => `q${way * 15} ${-7 - ((i * 5) % 9)} ${way * 30} 0`).join('')}V${G - 10}H${x - way * 30}Z" fill="var(--far)"/>`, `<path d="${area(22, 40)}" fill="var(--water)" stroke="${COAL}" stroke-width="1.2"/>`);
  back.add(only('!storm', '', `<path d="${[[40, 13, 40], [120, 5, 50], [205, 15, 34], [170, -4, 44]].map(([dx, up, w]) => `M${on(dx)} ${G - up}q${w / 4} -3 ${w / 2} 0t${w / 2} 0`).join('')}" fill="none" stroke="var(--wave)" stroke-width="2" stroke-linecap="round"/>`, 'g'), gleam(Math.min(x, end) + 10, Math.max(x, end) - 20, 0, 18, 8));
  if (things.includes('marsh')) for (const [dx, up, wide] of [[34, 10, 74], [150, 14, 88], [92, 0, 110]]) { s.add(fill(`M${on(dx) - 6} ${G - up + 3}q${wide / 2} -9 ${wide + 6} 0z`, 'grass', 1)); reeds(s, on(dx) + 2, up, Math.round(wide / 5.4), 20, dx); reeds(s, on(dx) + 3, up + 1, Math.round(wide / 5.4), 14, dx + 3); }
  s.add(fill(rect(Math.min(x, x + way * 9), -40, 9, 46), 'stone'), ...[14, 26].map((dx) => fill(rect(on(dx) - 4, -40, 8, 64), 'wood') + fill(rect(on(dx) - 5, 23, 10, 3), 'tar', 1)), line([0, 14, 28, 42].map((dx) => seg([x - way * dx, 0], [x - way * dx, 15])).join('') + seg([x, 15], [x - way * 44, 15]) + seg([x, 8], [x - way * 44, 8]), 1.6));
}

/** The boardwalk, the sand and the ocean. */
function beach(back, s, x, end, rides) {
  back.add(`<path d="M${x} ${G - 40}H${end}V${G}H${x}Z" fill="var(--water)" stroke="${COAL}" stroke-width="1.2"/>`, only('!storm', '', `<path d="${[[30, 33], [110, 36], [200, 32], [280, 35]].map(([dx, up]) => `M${x + dx} ${G - up}q9 -3 18 0t18 0`).join('')}" fill="none" stroke="var(--wave)" stroke-width="2" stroke-linecap="round"/>`, 'g'));
  s.add(fill(`M${x} ${G - 27}${'q14 -5 28 0t28 0'.repeat(9)}V${G}H${x}Z`, '#ead6a4', 1)); s.snow(fill(rect(x, 12, end - x, 10), 'snow', 0));
  if (rides) {
    const jump = x + 58, wheel = x + 190, turn = (i, n) => (i * Math.PI * 2) / n;
    s.add(fill(poly([jump - 11, 6], [jump - 4, 196], [jump + 4, 196], [jump + 11, 6]), '#c8402f'), line(Array.from({ length: 12 }, (_, i) => { const up = 12 + i * 15.4, half = 10.6 - i * 0.56; return seg([jump - half, up], [jump + half - 0.5, up + 14]) + seg([jump + half, up], [jump - half + 0.5, up + 14]); }).join(''), 1), fill(poly([jump - 5, 194], [jump - 31, 212], [jump - 28, 217], [jump, 206], [jump + 28, 217], [jump + 31, 212], [jump + 5, 194]), '#c8402f'), line([-29, -17, 17, 29].map((dx) => seg([jump + dx, 212], [jump + dx, 203])).join('') + seg([jump, 206], [jump, 226]), 1.6));
    const R = 62, up = 78, ring = (r) => `M${-r} 0a${r} ${r} 0 1 1 ${2 * r} 0a${r} ${r} 0 1 1 ${-2 * r} 0Z`, spokes = Array.from({ length: 16 }, (_, i) => `M0 0L${(Math.sin(turn(i, 16)) * R).toFixed(1)} ${(Math.cos(turn(i, 16)) * R).toFixed(1)}`).join('');
    s.add(even(wheel, up, line(`M0 0L-34 ${up - 8}M0 0L34 ${up - 8}`, 6) + line(`M0 0L-34 ${up - 8}M0 0L34 ${up - 8}`, 3.4, 'steel') + line(spokes, 1.1, 'steel') + line(ring(R) + ring(R - 15), 3.6) + line(ring(R) + ring(R - 15), 1.8, 'steel') + Array.from({ length: 16 }, (_, i) => { const r = i % 3 ? R - 8 : R - 1, a = Math.sin(turn(i + 0.5, 16)) * r, b = Math.cos(turn(i + 0.5, 16)) * r; return fill(`M${(a - 5).toFixed(1)} ${(b - 3).toFixed(1)}h10v7.4q-5 3 -10 0zM${(a - 6).toFixed(1)} ${(b - 3).toFixed(1)}l6 -4l6 4z`, ['red', 'blue', 'yellow'][i % 3], 0.9); }).join('') + `<path class="lamps" d="${ring(R)}" fill="none" stroke="#ffe9a0" stroke-width="2.4" stroke-dasharray="1 8" stroke-linecap="round"/>` + fill('M-7 0a7 7 0 1 1 14 0a7 7 0 1 1 -14 0Z', 'red')));
  }
  const seat = end - 62; // the lifeguard's chair
  s.add(line(seg([seat - 11, 12], [seat - 5, 40]) + seg([seat + 11, 12], [seat + 5, 40]) + seg([seat - 9, 22], [seat + 9, 22]) + seg([seat - 7, 31], [seat + 7, 31]), 3), fill(rect(seat - 8, 39, 16, 3) + rect(seat - 8, 42, 3, 13), 'marble', 1));
  s.add(only('warm dry', '8-19', [['red', 0.36], ['yellow', 0.52], ['blue', 0.66]].map(([color, part], i) => { const px = x + (rides ? 250 : 40) + (end - x - (rides ? 250 : 40)) * (part - 0.2), up = 14 + (i % 2) * 5; return line(seg([px, up], [px, up + 21]), 1.5) + fill(`M${px - 15} ${G - up - 15}Q${px} ${G - up - 31} ${px + 15} ${G - up - 15}Z`, color, 1.1); }).join(''), 'g'));
  const n = Math.round((end - x) / 27); s.add(fill(rect(x - 4, -40, end - x + 8, 41), '#ead6a4', 0), fill(rect(x - 4, 0, end - x + 8, 7), 'wood'), line(Array.from({ length: n * 2 }, (_, i) => seg([x + i * 13.5 + 6, 0], [x + i * 13.5 + 6, 7])).join(''), 0.6), line(Array.from({ length: n + 1 }, (_, i) => seg([x + i * 27, 7], [x + i * 27, 22])).join('') + seg([x, 22], [end, 22]) + seg([x, 15], [end, 15]), 1.8, 'marble'));
}

/** The first hill of a park, with a path between the trees. */
function park(back, s, x, way, end, view, d) {
  const on = (dx) => x + way * dx, size = Math.abs(end - x) + 8, points = [[0, 3], [size * 0.3, 10], [size * 0.7, 34], [size, 44]], up = (px) => slope([[-1, 3], ...points.slice(1), [size + 60, 46]])(Math.max(0, (px - x) * way)), turf = Array.from({ length: 28 }, (_, i) => on((i * size) / 27)).map((px) => [px, up(px)]);
  if (!view) woods(back, Math.min(x, end) - 10, Math.max(x, end) + 20, 14, 92, +d.id, ['linden', 'maple', 'cherry']);
  s.add(fill(poly([x, -40], ...turf, [on(size), -40]), 'grass')); s.snow(fill(poly([x, -40], ...turf, [on(size), -40]), 'snow'));
  const path = (side) => [[40, 0], [90, 9], [150, 18], [size, 22]].map(([dx, high]) => [on(dx) + side * (dx < 60 ? 6 : 1), high + side * 2.4]);
  s.add(fill(poly(...path(-1), ...path(1).reverse()), 'path', 1)); meadow(s, Math.min(on(110), on(size - 20)), Math.max(on(110), on(size - 20)), (px) => up(px) * 0.5, undefined, +d.id);
  for (const [dx, h, kind] of view ? [[size * 0.36, 70, 'linden']] : [[size * 0.3, 118, 'maple'], [size * 0.86, 138, 'linden']]) tree(s, on(dx), h, { kind, foot: up(on(dx)) - 3, ground: (px) => up(px) - 6, wide: 0.36 });
  lamp(s, on(22), 0, 62); bench(s, on(size * 0.62) - 22, up(on(size * 0.62)) - 12);
}

/** Low roofs and trees far away, where no towers stand. */
function suburb(d, from, to, h, tone) {
  let all = ''; for (let x = from; x < to - 40;) { const w = 34 + d.roll() * 26, high = h * (0.8 + d.roll() * 0.3); all += d.roll() < 0.55 ? poly([x, 0], [x, high], [x + w / 2, high + 17], [x + w, high], [x + w, 0]) + rect(x + w * 0.7, high, 4, 19) : `M${x - 5} ${G}V${G - high}q${w * 0.1} -18 ${w * 0.36} -16q${w * 0.3} -11 ${w * 0.5} 3q${w * 0.3} 1 ${w * 0.3} 14V${G}Z`; x += w * 0.94; }
  return `<path d="${all}" fill="var(--${tone})"/>`;
}

/* ---------- the street ---------- */

/** How wide one of them usually is, and how many of them stand together. */
const WIDTH = { r: 74, b: 66, d: 128, t: 132, walkup: 92, elevator: 158, loft: 150, office: 116, shops: 112, works: 178, public: 146 }, RUN = { r: 4, b: 4, d: 2, t: 2, walkup: 2 };
/** The buildings from left to right. A kind that would be narrower than 50 units is left out, and the others share its place. */
function plan(mix, style, from, to, d, start) {
  const all = Object.keys(KINDS).map((kind) => [kind, mix[kind]?.floorarea ?? 0]).filter(([, share]) => share * (to - from) >= 50), whole = all.reduce((sum, [, share]) => sum + share, 0), row = [];
  all.forEach(([kind, share], k) => {
    const room = ((to - from) * share) / whole, types = kind === 'house' ? [...style] : [kind], list = []; let sum = 0;
    for (let g = 0, i = 0; !list.length || sum + WIDTH[types[g % types.length]] / 2 < room;) { const type = types[g % types.length]; list.push({ kind, style: type, g, w: WIDTH[type] }); sum += WIDTH[type]; if (++i >= (RUN[type] ?? 1)) { i = 0; g++; } }
    const phase = (start + k * 0.618) % 1, spread = kind === 'elevator' || kind === 'office' ? 0.4 : 0.22, groups = list.at(-1).g + 1, floors = d.mix(list.map((_, i) => Math.max(1, Math.round(mix[kind].floors * (1 + spread * ((2 * i + 1) / list.length - 1))))));
    list.forEach(({ g, w, ...each }, i) => row.push({ ...each, w: (w * room) / sum, f: floors[i], place: (g + phase) / groups + i / 1e4, avenue: (kind === 'walkup' && (g + (d.id % 2)) % 2 === 0) || (kind === 'elevator' && d.busy && i % 3 === 1) }));
  });
  row.sort((a, b) => a.place - b.place);
  let x = from; for (const each of row) { each.x = x; x += each.w; }
  return row;
}

const SKY = ['midtown', 'downtown', 'trade', 'empire', 'chrysler', 'yards'];
export function district({ id, name, borough, mix }) {
  const [style, stop = '', lines = '', what = '', words = ''] = KNOWN[id], [first, ...rest] = what.split(' '), left = first.endsWith('<'), kind = first.replace('<', ''), known = [kind, ...rest].filter((each) => FAR[each]); let last = {}, dies = dice(+id * 7919);
  const roll = () => dies(), of = (list) => list[Math.floor(roll() * list.length)], shuffled = (list) => list.map((each) => [roll(), each]).sort((a, b) => a[0] - b[0]).map(([, each]) => each);
  const d = { id, roll, of, mix: shuffled, other: (list) => (last[list] = of(list.filter((each) => each !== last[list]))), rows: style === 'r', busy: !!stop, posts: ['el', 'garden'].includes(kind) ? POSTS : [] };
  const room = { water: 236, park: 232, beach: rest.includes('rides') ? 470 : 300 }[kind] ?? 0, from = left ? room : 0, to = left ? 1344 : 1344 - room, edge = left ? from : to, way = left ? -1 : 1, end = left ? -6 : 1350;
  // A phone shows 527 units. Of 24 orders of the same buildings, that one is taken in which some 527 are most like the whole street and have the water or the park in them.
  const unlike = (row, x) => {
    const part = {}; let sum = 0;
    for (const each of row) { const w = Math.max(0, Math.min(each.x + each.w, x + 527) - Math.max(each.x, x)); part[each.kind] = (part[each.kind] ?? 0) + w; sum += w; }
    return Object.keys(part).reduce((far, each) => far + Math.abs(part[each] / sum - mix[each].floorarea), room && 527 - sum < 120 ? 1 : 0);
  };
  let row, crop, best = 9;
  for (let i = 0; i < 24; i++) { const order = plan(mix, style, from, to, d, i / 24); for (let x = 0; x < 818; x += 8) { const far = unlike(order, x); if (far < best - 0.001) { best = far; row = order; crop = x; } } }
  const kinds = [...new Set(row.map((each) => each.kind))].sort((a, b) => mix[b].floorarea - mix[a].floorarea), mid = crop + 264, nearest = (list, at2) => list.reduce((one, each) => (Math.abs(at2(each) - mid) < Math.abs(at2(one) - mid) ? each : one), list[0]);
  // the way to the trains stands before a building that has no shop, and not in somebody's garden
  const el = kind === 'el', wide = Math.min(112, Math.max(62, stop.length * 5.5 + 12)), calm = row.filter((each) => !each.avenue && each.kind !== 'shops' && each.w > 60), large = calm.filter(({ kind: of }) => of !== 'house'), quiet = large.length ? large : calm;
  d.door = !stop ? -999 : el ? nearest(POSTS.slice(0, 5), (x) => x + 98) + 58 : Math.min(to - wide - 60, Math.max(from + 60, nearest(quiet, (each) => each.x + each.w / 2).x + 6)) + wide / 2;
  const share = (each) => `${Math.round(mix[each].floorarea * 100)}%`;

  /** What stands behind the street: the towers and bridges that people know, and roofs as high as the district is dense. */
  function behind() {
    const back = sheet(), level = Object.values(mix).reduce((sum, { floorarea, floors }) => sum + floorarea * floors, 0), a = left && room ? from - 8 : -10, b = room && !left ? to + 8 : 1354, rows = [], inside = row.filter((each) => each.x > crop && each.x + each.w < crop + 527), low = inside.reduce((one, each) => (each.f < one.f ? each : one), inside[0]); // it can be seen above the lowest house
    if (level > 5.4) for (let x = a + roll() * 30; x < b - 40; x += 58 + roll() * 60) rows.push([Math.round(x), 32 + Math.round(roll() * 18), Math.round(110 + Math.min(level, 14) * 8 + roll() * 46)]);
    back.add(towers(rows.filter((_, i) => i % 2), { farther: true }));
    for (const each of known) back.add(`<g class="known">${FAR[each](!room ? Math.max(250, Math.min(1094, low.x + low.w / 2)) : !SKY.includes(each) ? edge : known.length > 1 ? edge - way * 290 : edge + way * 118, way)}</g>`); // measure.js looks for them
    back.add(towers(rows.filter(([x, w], i) => !(i % 2) && x + w < b).map(([x, w, h]) => [x, w, h - 24]), { low: 84 }));
    if (level > 3.4) backs(back, a, b, +id, { low: 56 + level * 4, high: 84 + Math.min(level, 11) * 5 }); else back.add(suburb(d, a, b, 88, 'farther'), suburb(d, a, b, 66, 'far'));
    return back;
  }
  function draw() {
    dies = dice(+id * 7919 + 1); last = {}; d.front = []; d.names = shuffled(SHOPS); // each time the same
    const back = behind(), s = sheet(), over = sheet(), front = sheet(), garden = kind === 'garden', mall = kind === 'mall';
    if (kind === 'water') water(back, s, edge, way, end, rest); else if (kind === 'beach') beach(back, s, edge, end, rest.includes('rides')); else if (kind === 'park') park(back, s, edge, way, end, rest.length > 0, d);
    const green = (each) => each.style === 'd' || each.style === 't', sells = (each) => each.avenue || each.kind === 'shops', joints = row.slice(1).map((each, i) => ({ x: each.x, green: green(each) || green(row[i]), sells: sells(each) || sells(row[i]) }));
    for (const each of joints) if (each.green && roll() < 0.8) tree(s, each.x + roll() * 8 - 4, 96 + roll() * 34, { kind: d.other(['maple', 'linden', 'cherry', 'linden', 'pine']), wide: 0.34, foot: 3 });
    for (const each of row) BUILD[each.kind](s, each, d);

    if (el || garden) deck(over, garden);
    if (el) stairs(over, d.door + 8, stop, lines); else if (stop) subway(front, d.door - wide / 2, stop, [...lines], { w: wide, size: Math.min(11, (wide - 14) / (stop.length * 0.54)) });
    if (mall) { front.add(fill(rect(-4, -6, 1352, 9), 'grass', 1)); for (let x = 70; x < 1330; x += 158) { if (Math.abs(x - d.door) > 84) tree(front, x, 92 + (x % 13), { kind: x % 4 > 1 ? 'linden' : 'maple', wide: 0.32, low: 0.4 }); if (x % 316 < 100) bench(front, x + 58, 0); } }
    const small = ['hydrant', 'mailbox', 'basket', 'bike', 'planter', 'papers'], free = (x, by) => Math.abs(x - d.door) > by && x > from + 50 && x < to - 50;
    joints.forEach((each, i) => { if (!free(each.x, 78)) return; if (!each.green && !each.sells && !el && !mall && roll() < 0.6) tree(front, each.x, 58 + roll() * 20, { kind: d.other(['linden', 'cherry', 'maple']) }); else if (i % 2 && !mall) d.front.push([small[(i + +id) % 6], each.x + 14]); });
    curb(front, ...d.front.filter(([, x]) => free(x, 70)));
    if (id === '103' || id === '407') row.filter((each) => each.avenue).slice(0, 3).forEach(({ x }, i) => front.add(line(seg([x + 5, 98], [x + 37, 98]) + seg([x + 10, 98], [x + 10, 92]) + seg([x + 32, 98], [x + 32, 92]), 1.8), fill(rect(x + 6, 62, 30, 30), ['red', 'steel', 'ox'][i], 1.4), `<g transform="translate(${x + 21} ${G - 77}) scale(.22)"><path d="${[NOODLES, TEA, CAKES][i]}" fill="#fff6d8"/></g>`)); // signs as in Chinatown and Flushing: noodles, tea, cakes
    const on = from - (left && room ? 0 : 4), long = to - from + (room ? 4 : 8), road = fill(rect(on, -40, long, 40), '#8f938b') + fill(rect(on, -9, long, 9), 'path', 1) + `<path d="M${from} ${G + 25}H${to}" stroke="${c('trim')}" stroke-width="1.8" stroke-dasharray="26 20"/><g class="if" data-if="snow">${fill(rect(on, -9, long, 10), 'snow', 0)}</g>`;

    const start = room && left ? from + 50 : -40, stops = room && !left ? to - 50 : 1384, who = shuffled(['office', 'red', 'green', 'blue', 'gold', 'pink']);
    const walk = (look, hours, up, speed, more, home2) => only('', hours, go(home2 ? stops : start, home2 ? start : stops, up, speed, walker(look, more), { after: roll(), ...(room ? { way: 'fetch', left: !!home2 } : {}) }));
    const afloat = (dx, inner, wait, up = -1) => put(edge + way * dx, up, `<div class="bob" style="animation-delay:-${wait}s">${inner}</div>`), pass = { way: 'pass', wait: 0.6 }, ride = roll() * 0.4;
    return layer(back.done()) + layer(s.done())
      + (rest.includes('boats') ? afloat(82, stay(boat), 0) + afloat(176, stay(boat), 1.4) : '') + (rest.includes('sails') ? only('warm', '', afloat(78, stay(sailer('marble')), 0) + afloat(150, stay(sailer('red')), 1.1) + afloat(206, stay(sailer('marble')), 2)) : '') + (rest.includes('marsh') ? afloat(70, beasts.duck(), 0, 4) + afloat(98, beasts.duck('#8a6a4a', 0.9), 1, 2) : '')
      + (el ? go(-120, 2300, HIGH + 7, 200, train(lines[0], false), { ...pass, after: ride, left: false }) + go(1464, -960, HIGH + 7, 200, train(lines.at(-1), true), { ...pass, after: ride + 0.5, left: true }) : '') + (garden ? only('', '7-21', go(-40, 1384, HIGH, 22, walker(who[3]), { after: 0.5 })) : '')
      + layer(over.done() + front.done() + road)
      + (kind === 'water' || kind === 'beach' ? only('light !storm', '', `<div class="at" style="left:${edge + way * 120}px;top:236px">${[0, 1].map((i) => `<div class="flock" style="animation-duration:17s;animation-delay:-${i * 6}s"><div class="at" style="top:${i * 16}px">${beasts.bird('#f7f4e6', { k: 1.4, wait: i * 1.3 })}</div></div>`).join('')}</div>`) : '')
      + (mall ? only('!snow', '7-20', go(-40, 1384, -4, 84, biker('rider'), { after: roll() })) : '')
      + walk(who[0], '6-20', -4, 26) + walk(who[1], '8-22', -5, 24, style.includes('d') ? { dogs: true } : { pram: true }, true) + walk('lilac', '21-1', -4, 24)
      + (borough === 'Staten Island' ? only('dark', '21-5', put(from + 190, 0, beasts.deer())) : style === 'd' ? only('', '1-4', go(from + 120, from + 420, 0, 26, beasts.raccoon(), { way: 'sneak', left: false })) : '')
      + drifting('linden', 230);
  }
  return {
    id, name, where: borough, crop, draw, row,
    text: `In the district, ${share(kinds[0])} of the floor space is in ${KINDS[kinds[0]]} and ${share(kinds[1])} in ${KINDS[kinds[1]]}. ${words}`.trim(),
    ...(kind === 'water' || kind === 'beach' ? { flock: { x: edge + way * 120 - 90, up: 140, w: 186, h: 104 } } : {}),
  };
}
