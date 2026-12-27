// The street as a drawing: which buildings stand where, and the outlines they are made of.
// Lengths are in units of the plan.

import type { Face } from '../fonts';

export type Paint = keyof typeof PAINTS;
export const PAINTS = {
  brick: '#b8472c', ox: '#8c3b30', tan: '#e0b06a', stone: '#dedccb', trim: '#f1e8d0', steel: '#2d6b55', wood: '#93613d', tar: '#454a46', glass: '#294044',
  leaf: '#5d8a4a', fresh: '#93b85a', blossom: '#f3bccb', amber: '#e2912f', rust: '#b4562b', crate: '#d98a2b', snow: '#f6fafa', water: '#e4f6fa', line: '#142224', board: '#fffdf4', lamp: '#fffbe8', globe: '#7fc49b', warm: '#f7c873',
};

/** An outline: filled with one colour and edged, or only a line of some width. */
export type Shape = { d: string; fill?: Paint; edge?: boolean; line?: number; paint?: Paint };
export type Window = { x: number; y: number; w: number; h: number };
export type Sign = { text: string; face: Face; x: number; y: number; size: number }; // the middle of its foot

type Building = {
  x: number; w: number; floors: number; cols: number; storey: number; shop: number; wall: Paint; ground: 'stoop' | 'shop' | 'cafe' | 'deli' | 'lobby';
  margin?: number; parapet?: number; fat?: number; tall?: number; panes?: number; lintel?: Paint; sill?: Paint; cornice?: Paint; cap?: Paint; courses?: boolean;
  awning?: Paint; steps?: Paint; door?: number; coolers?: number; escape?: [number, number]; mast?: number;
  tanks?: [x: number, w: number, h: number][]; shed?: [x: number, w: number, h: number];
};
export type Plan = {
  base: number; rise: number; // the plan's width, and units for each 1,000 megawatts on the scale above it
  far: [x: number, w: number, h: number][]; buildings: Building[]; train?: [x: number, w: number]; trees: [x: number, h: number][];
  hydrant: number; table: number; subway: number; bags: number; // on the pavement
  board: { x: number; w: number; bottom: number; h: number; roof: number };
};

export const WIDE: Plan = {
  base: 1344, rise: 53.2,
  far: [[0, 60, 214], [52, 54, 232], [120, 60, 140], [176, 34, 196], [214, 70, 158], [290, 60, 192], [345, 44, 214], [420, 50, 236], [470, 60, 206], [540, 60, 262], [600, 48, 232], [640, 70, 216], [700, 40, 276], [760, 60, 246], [820, 70, 226], [900, 44, 282], [980, 60, 250], [1050, 50, 220], [1130, 60, 262], [1200, 50, 236], [1260, 90, 206]],
  board: { x: 106, w: 266, bottom: 80, h: 124, roof: 72 },
  buildings: [
    { x: 4, w: 84, floors: 4, cols: 4, storey: 36, shop: 36, wall: 'ox', lintel: 'trim', cornice: 'steel', ground: 'stoop', shed: [56, 24, 14] },
    { x: 88, w: 298, floors: 0, cols: 0, storey: 0, shop: 66, parapet: 6, wall: 'tan', ground: 'deli', door: 3 },
    { x: 386, w: 84, floors: 4, cols: 3, storey: 39, shop: 42, wall: 'ox', lintel: 'tan', sill: 'tan', cornice: 'wood', ground: 'stoop', steps: 'tan' },
    { x: 470, w: 142, floors: 5, cols: 5, storey: 37, shop: 46, wall: 'brick', lintel: 'trim', cornice: 'steel', ground: 'cafe', awning: 'ox', door: 0, escape: [1, 3], tanks: [[102, 30, 50]] },
    { x: 716, w: 148, floors: 7, cols: 6, storey: 29, shop: 34, wall: 'stone', sill: 'tan', fat: 0.62, coolers: 0.5, cap: 'tan', ground: 'lobby', shed: [20, 46, 18], mast: 54, courses: true },
    { x: 864, w: 120, floors: 5, cols: 4, storey: 37, shop: 44, wall: 'tan', lintel: 'brick', sill: 'brick', cornice: 'ox', ground: 'shop', door: 1, escape: [1, 2], tanks: [[30, 28, 46]] },
    { x: 984, w: 82, floors: 4, cols: 3, storey: 40, shop: 42, wall: 'brick', lintel: 'trim', cornice: 'steel', ground: 'stoop' },
    { x: 1066, w: 142, floors: 5, cols: 5, storey: 41, shop: 46, wall: 'stone', fat: 0.78, tall: 0.68, panes: 2, sill: 'steel', coolers: 0.12, cornice: 'steel', ground: 'shop', door: 1, tanks: [[112, 28, 44]] },
    { x: 1208, w: 132, floors: 8, cols: 6, storey: 27.5, shop: 34, wall: 'ox', sill: 'tan', fat: 0.6, cap: 'tan', ground: 'lobby', shed: [60, 40, 16] },
  ],
  train: [616, 96], trees: [[94, 66], [380, 74], [714, 78], [988, 66], [1206, 74]], hydrant: 652, table: 584, subway: 1104, bags: 956,
};

export const NARROW: Plan = {
  base: 390, rise: 43,
  far: [[0, 30, 120], [24, 22, 146], [60, 40, 112], [96, 18, 152], [130, 30, 132], [150, 30, 176], [200, 40, 196], [232, 20, 220], [290, 30, 206], [330, 20, 226], [352, 40, 190]],
  board: { x: 7, w: 138, bottom: 70, h: 86, roof: 62 },
  buildings: [
    { x: 2, w: 150, floors: 0, cols: 0, storey: 0, shop: 56, parapet: 6, wall: 'tan', ground: 'deli', door: 2 },
    { x: 152, w: 92, floors: 5, cols: 5, storey: 30, shop: 38, margin: 5, wall: 'brick', lintel: 'trim', cornice: 'steel', ground: 'cafe', awning: 'ox', door: 0, escape: [1, 3], tanks: [[66, 24, 42]] },
    { x: 244, w: 84, floors: 8, cols: 6, storey: 23, shop: 26, margin: 4, wall: 'stone', sill: 'tan', fat: 0.62, cap: 'tan', ground: 'lobby', shed: [14, 26, 14], mast: 34, courses: true },
    { x: 328, w: 60, floors: 7, cols: 4, storey: 25.5, shop: 32, margin: 4, wall: 'ox', lintel: 'tan', sill: 'tan', cornice: 'wood', ground: 'stoop', steps: 'tan' },
  ],
  trees: [[149, 66], [330, 62]], hydrant: 252, table: 222, subway: 14, bags: 104,
};

/** The same "random" numbers every time, so that the street always looks the same. */
export function dice(seed: number) {
  let a = seed;
  return () => {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const n = (value: number) => value.toFixed(1);
export const rect = (x: number, y: number, w: number, h: number) => `M${n(x)} ${n(y)}h${n(w)}v${n(h)}h${n(-w)}Z`;

/** Collects outlines. Neighbours of the same kind become one, which keeps the drawing light. */
function pencil() {
  const shapes: Shape[] = [];
  const add = (shape: Shape) => {
    const last = shapes.at(-1);
    if (last && last.fill === shape.fill && last.edge === shape.edge && last.line === shape.line && last.paint === shape.paint) last.d += shape.d;
    else shapes.push(shape);
  };
  return {
    shapes,
    fill: (d: string, fill: Paint, edge = true) => add({ d, fill, edge }),
    line: (d: string, line: number, paint: Paint = 'line') => add({ d, line, paint }),
  };
}
type Pencil = ReturnType<typeof pencil>;

/** Where the billboard hangs that says the numbers are made up. */
export function placeSign({ board, base }: Plan, width: number, street: number, sy: number) {
  const w = Math.max((board.w * width) / base, 154), h = Math.max(board.h * sy, 60); // its words need this much
  const y = Math.max(street - board.bottom * sy - h, Math.min(street - (board.bottom + board.h) * sy, street - board.bottom * sy - h + 7)); // on a small street it hangs lower, out of the way of the chart
  return { x: (board.x * width) / base, y, w, h };
}

/** The whole street, for a screen this wide, standing at this height. `sy` is the points for each unit upwards. */
export function build(plan: Plan, width: number, street: number, sy: number) {
  const sx = width / plan.base;
  const y = (up: number) => street - up * sy;
  const roll = dice(7);
  const walls = pencil(), iron = pencil(), stand = pencil(), glow = pencil(), lamps = pencil(), coolers = pencil(), trunks = pencil(), leaves = pencil(), lastLeaves = pencil(), litter = pencil(), white = pencil();
  const chance = dice(11), roofs: [x: number, w: number, y: number][] = [];
  const windows: Window[] = [], signs: Sign[] = [];

  /** Snow that lies on an edge, and hangs over it a little. */
  const cap = (from: number, to: number, on: number, thick: number) => {
    let d = `M${n(from)} ${n(on + 1)}Q${n(from)} ${n(on - thick)} ${n(from + thick * 1.6)} ${n(on - thick)}H${n(to - thick * 1.6)}Q${n(to)} ${n(on - thick)} ${n(to)} ${n(on + 1)}`;
    const drips = Math.max(1, Math.round((to - from) / 17)), step = (to - from) / drips;
    for (let i = 0; i < drips; i++) d += `q${n(-step / 2)} ${n(thick * (0.5 + chance() * 1.1))} ${n(-step)} 0`;
    white.fill(`${d}Z`, 'snow');
  };

  const tank = (middle: number, base: number, w: number, h: number) => {
    const legs = h * 0.36, cone = h * 0.22, body = h - legs - cone, x = middle - w / 2, top = base - h + cone;
    walls.line(`M${n(x + 2)} ${n(base)}V${n(base - legs)}M${n(x + w - 2)} ${n(base)}V${n(base - legs)}M${n(middle)} ${n(base)}V${n(base - legs)}M${n(x + 2)} ${n(base)}L${n(x + w - 2)} ${n(base - legs)}M${n(x + w - 2)} ${n(base)}L${n(x + 2)} ${n(base - legs)}`, 1.6);
    walls.fill(rect(x, top, w, body), 'wood');
    walls.line([1, 2, 3, 4, 5].map((i) => `M${n(x + (w * i) / 6)} ${n(top)}v${n(body)}`).join(''), 0.6);
    walls.line([0.2, 0.5, 0.8].map((part) => `M${n(x)} ${n(top + body * part)}h${n(w)}`).join(''), 1.5);
    walls.fill(`M${n(x - 3)} ${n(top)}L${n(middle)} ${n(top - cone)}L${n(x + w + 3)} ${n(top)}Z`, 'tar');
    white.fill(`M${n(middle)} ${n(top - cone - 2)}L${n(x + w * 0.88)} ${n(top - cone * 0.3)}q${n(-w * 0.19)} ${n(cone * 0.35)} ${n(-w * 0.38)} 0q${n(-w * 0.19)} ${n(cone * 0.35)} ${n(-w * 0.38)} 0Z`, 'snow');
  };

  const ground = (b: Building, x: number, w: number, top: number) => {
    const h = street - top;
    if (b.ground === 'cafe') {
      const door = w * 0.2, board = Math.max(h * 0.3, 14), panes = 3, pane = (w - door - 22) / panes;
      walls.fill(rect(x + 3, top, w - 6, h), 'wood');
      walls.fill(rect(x + 9, top + board + 7, door - 4, h - board - 7), 'glass');
      const big = Array.from({ length: panes }, (_, i) => rect(x + 12 + door + pane * i, top + board + 7, pane - 3, h - board - 7 - h * 0.2)).join('');
      walls.fill(big, 'glass');
      glow.fill(big + rect(x + 9, top + board + 7, door - 4, h - board - 7), 'warm');
      walls.fill(rect(x, top, w, board), 'steel');
      const stripes = Math.round(w / 9), stripe = (w + 4) / stripes;
      for (const odd of [0, 1]) walls.fill(Array.from({ length: stripes }, (_, i) => (i % 2 === odd ? `M${n(x - 2 + stripe * i)} ${n(top + board)}h${n(stripe)}v6a${n(stripe / 2)} ${n(stripe / 2)} 0 0 1 ${n(-stripe)} 0Z` : '')).join(''), odd ? 'trim' : b.awning ?? 'steel');
      signs.push({ text: 'Café', face: 'sign', x: x + w * 0.34, y: top + board * 0.76, size: board * 0.82 });
    } else if (b.ground === 'shop' || b.ground === 'deli') {
      walls.fill(rect(x + 4, top + h * 0.2, w - 8, h * 0.8), 'tar');
      const bays = Math.max(2, Math.round(w / 46)), bay = (w - 16) / bays;
      for (let i = 0; i < bays; i++) {
        const door = i === (b.door ?? 1), left = x + 8 + bay * i;
        walls.fill(rect(left + 2, top + h * 0.42, bay - 4, h * (door ? 0.58 : 0.4)), 'glass');
        if (b.ground === 'deli' && !door) for (let j = 0; j < 3; j++) walls.fill(rect(left + 4 + (j * (bay - 8)) / 3, street - h * 0.17, (bay - 8) / 3 - 1.5, h * 0.17), j % 2 ? 'leaf' : 'crate');
      }
      const stripes = Math.round(w / 9), stripe = (w + 6) / stripes;
      for (const odd of [0, 1]) {
        let d = '';
        for (let i = odd; i < stripes; i += 2) d += `M${n(x + stripe * i)} ${n(top + h * 0.12)}h${n(stripe)}v${n(h * 0.24)}a${n(stripe / 2)} ${n(stripe / 2)} 0 0 1 ${n(-stripe)} 0Z`;
        walls.fill(d, odd ? 'trim' : b.awning ?? 'steel');
      }
      walls.fill(rect(x, top, w, h * 0.13), b.awning ?? 'steel');
      if (b.floors) cap(x - 1, x + w + 1, top + h * 0.03, 4);
    } else if (b.ground === 'stoop') {
      walls.fill(rect(x + w * 0.56, top - h * 0.1, w * 0.3, h * 0.62), 'steel');
      walls.fill(rect(x + w * 0.6, top, w * 0.09, h * 0.3) + rect(x + w * 0.73, top, w * 0.09, h * 0.3), 'glass', false);
      walls.fill(rect(x + w * 0.52, top - h * 0.18, w * 0.38, h * 0.09), 'trim');
      for (let i = 0; i < 4; i++) walls.fill(rect(x + w * (0.5 - 0.08 * i), top + h * (0.52 + 0.12 * i), w * (0.42 + 0.08 * i), h * (0.48 - 0.12 * i)), b.steps ?? 'trim');
      walls.line(`M${n(x + w * 0.94)} ${n(top + h * 0.52)}V${n(top + h * 0.22)}M${n(x + w * 0.24)} ${n(street)}V${n(street - h * 0.32)}L${n(x + w * 0.5)} ${n(top + h * 0.2)}V${n(top + h * 0.52)}`, 1.8);
      walls.fill(rect(x + w * 0.08, top + h * 0.42, w * 0.12, h * 0.58), 'glass');
      white.fill([0, 1, 2, 3].map((i) => rect(x + w * (0.5 - 0.08 * i), top + h * (0.52 + 0.12 * i) - 1.5, w * (i ? 0.08 : 0.42), 2.5)).join(''), 'snow', false);
    } else {
      walls.fill(rect(x + w * 0.36, top + h * 0.1, w * 0.28, h * 0.9), 'glass');
      walls.line(`M${n(x + w * 0.5)} ${n(top + h * 0.1)}V${n(street)}`, 1);
      walls.fill(rect(x + w * 0.3, top, w * 0.4, h * 0.16), 'steel');
      walls.fill(rect(x + w * 0.08, top + h * 0.25, w * 0.18, h * 0.42) + rect(x + w * 0.74, top + h * 0.25, w * 0.18, h * 0.42), 'glass');
    }
  };

  /** Balconies, and the ladders between them. */
  const escape = (b: Building, left: number, right: number) => {
    const middle = right - left, balcony = b.storey * 0.24 * sy;
    let rails = '', bars = '', ladders = '';
    for (let floor = 0; floor < b.floors; floor++) {
      const at = y(b.shop + floor * b.storey + b.storey * 0.26);
      rails += `M${n(left)} ${n(at)}H${n(right)}M${n(left)} ${n(at - balcony)}H${n(right)}`;
      const count = Math.round(middle / 5.2);
      for (let i = 0; i <= count; i++) bars += `M${n(left + (middle * i) / count)} ${n(at)}v${n(-balcony)}`;
      if (floor < b.floors - 1) {
        const back = floor % 2, up = at - b.storey * sy, from = back ? right - 6 : left + 6, to = back ? left + middle * 0.38 : right - middle * 0.38, wide = back ? -5 : 5;
        ladders += `M${n(from)} ${n(at)}L${n(to)} ${n(up)}M${n(from + wide)} ${n(at)}L${n(to + wide)} ${n(up)}`;
      } else {
        const roof = y(b.shop + b.floors * b.storey + (b.parapet ?? 8)) - 4;
        ladders += `M${n(right - 5)} ${n(at)}V${n(roof)}M${n(right - 10)} ${n(at)}V${n(roof)}`;
      }
    }
    const lowest = y(b.shop + b.storey * 0.26);
    ladders += `M${n(left + 9)} ${n(lowest)}v${n(18 * sy)}M${n(left + 14)} ${n(lowest)}v${n(18 * sy)}`;
    iron.line(rails, 2);
    iron.line(bars, 0.8);
    iron.line(ladders, 1.3);
  };

  const raise = (b: Building) => {
    const x = b.x * sx, w = b.w * sx, height = b.shop + b.floors * b.storey + (b.parapet ?? 8), top = y(height);
    b.tanks?.forEach(([at, wide, high]) => tank((b.x + at) * sx, top, wide * Math.min(sx, sy), high * sy));
    if (b.shed) walls.fill(rect((b.x + b.shed[0]) * sx, top - b.shed[2] * sy, b.shed[1] * sx, b.shed[2] * sy), 'tar');
    if (b.mast) {
      const m = n((b.x + b.mast) * sx);
      walls.line(`M${m} ${n(top)}v${n(-26 * sy)}M${m} ${n(top - 24 * sy)}m-7 0h14M${m} ${n(top - 18 * sy)}m-5 0h10`, 1.2);
    }
    walls.fill(rect(x, top, w, height * sy), b.wall);

    const margin = (b.margin ?? 9) * sx, cell = (w - 2 * margin) / (b.cols || 1), ww = cell * (b.fat ?? 0.56), hh = b.storey * (b.tall ?? 0.6) * sy;
    let courses = '', lintels = '', sills = '', bars = '', drifts = '';
    for (let floor = 0; floor < b.floors; floor++) {
      const wy = y(b.shop + floor * b.storey + b.storey * 0.9);
      if (b.courses && floor) courses += `M${n(x)} ${n(y(b.shop + floor * b.storey))}h${n(w)}`;
      for (let column = 0; column < b.cols; column++) {
        const wx = x + margin + cell * column + (cell - ww) / 2;
        lintels += rect(wx - 2.5, wy - 3.5 * sy, ww + 5, 3.5 * sy);
        sills += rect(wx - 2, wy + hh, ww + 4, 2.6 * sy);
        drifts += rect(wx - 2, wy + hh - 1.5, ww + 4, 2.6);
        bars += `M${n(wx)} ${n(wy + hh * 0.5)}h${n(ww)}`;
        for (let i = 1; i < (b.panes ?? 1); i++) bars += `M${n(wx + (ww * i) / (b.panes ?? 1))} ${n(wy)}v${n(hh)}`;
        windows.push({ x: wx, y: wy, w: ww, h: hh });
        if (roll() < (b.coolers ?? 0.42)) {
          const cw = ww * 0.72, ch = hh * 0.34, cx = wx + (ww - cw) / 2, cy = wy + hh - ch + 1.5;
          coolers.fill(rect(cx, cy, cw, ch), 'stone');
          coolers.line(`M${n(cx + 2)} ${n(cy + ch * 0.4)}h${n(cw - 4)}M${n(cx + 2)} ${n(cy + ch * 0.7)}h${n(cw - 4)}`, 0.8);
        }
      }
    }
    if (courses) walls.line(courses, 0.8);
    if (b.lintel) walls.fill(lintels, b.lintel, false);
    if (sills) walls.fill(sills, b.sill ?? 'trim', false);
    if (bars) iron.line(bars, 1);
    if (b.escape) escape(b, x + margin + cell * b.escape[0] - 1, x + margin + cell * (b.escape[1] + 1) + 1);
    if (b.cornice) {
      const deep = 9 * sy;
      let teeth = '';
      for (let at = x + 4; at < x + w - 4; at += 11 * sx) teeth += rect(at, top - 2 + deep, 4, 5 * sy);
      walls.fill(rect(x - 4, top - 2, w + 8, deep) + teeth + rect(x - 6, top - 5, w + 12, 4), b.cornice);
    } else walls.fill(rect(x - 1.5, top - 2, w + 3, 5 * sy), b.cap ?? 'trim');
    if (drifts) white.fill(drifts, 'snow', false);
    roofs.push([x, w, top]);
    cap(b.cornice ? x - 6 : x - 2, b.cornice ? x + w + 6 : x + w + 2, b.cornice ? top - 4 : top - 1, 6);
    ground(b, x, w, y(b.shop));
  };

  /** The raised line, seen along its track. */
  const train = ([at, wide]: [number, number]) => {
    const x = at * sx, w = wide * sx, tw = w * 0.52, tx = x + (w - tw) / 2, pane = tw * 0.24;
    walls.fill(`M${n(tx)} ${n(y(112))}V${n(y(182))}Q${n(tx)} ${n(y(194))} ${n(tx + 12)} ${n(y(194))}H${n(tx + tw - 12)}Q${n(tx + tw)} ${n(y(194))} ${n(tx + tw)} ${n(y(182))}V${n(y(112))}Z`, 'stone');
    walls.fill([0, 1, 2].map((i) => rect(tx + tw * 0.08 + i * tw * 0.3, y(180), pane, (i === 1 ? 58 : 26) * sy)).join(''), 'glass');
    walls.line([140, 134].map((up) => `M${n(tx)} ${n(y(up))}h${n(tw * 0.36)}M${n(tx + tw * 0.64)} ${n(y(up))}h${n(tw * 0.36)}`).join(''), 1);
    walls.fill([0.16, 0.84].map((part) => `M${n(tx + tw * part - 3.4)} ${n(y(124))}a3.4 3.4 0 1 1 6.8 0a3.4 3.4 0 1 1 -6.8 0Z`).join(''), 'lamp');
    cap(tx + 2, tx + tw - 2, y(193), 5);
    walls.fill(rect(x - 2, y(112), w + 4, 6 * sy) + rect(x - 2, y(88), w + 4, 6 * sy), 'steel');
    const truss = Array.from({ length: 6 }, (_, i) => `M${n(x + (w * i) / 6)} ${n(y(88))}L${n(x + (w * (i + 0.5)) / 6)} ${n(y(106))}L${n(x + (w * (i + 1)) / 6)} ${n(y(88))}`).join('');
    walls.line(truss, 2.6, 'steel');
    walls.line(truss, 0.6);
    for (const column of [x + w * 0.12, x + w * 0.88]) {
      walls.fill(rect(column - 5, y(88), 10, 88 * sy) + rect(column - 8, y(7), 16, 7 * sy), 'steel');
      let braces = '';
      for (let up = 14; up < 80; up += 12) braces += `M${n(column - 4)} ${n(y(up))}L${n(column + 4)} ${n(y(up + 8))}`;
      walls.line(braces, 0.8);
    }
  };

  const tree = ([at, h]: [number, number]) => {
    const x = at * sx, k = (sy * h) / 90, p = (across: number, up: number) => `${n(x + across * k)} ${n(street - up * k)}`;
    const branches = `M${p(0, 0)}L${p(1, 40)}M${p(1, 28)}L${p(-14, 52)}M${p(1, 38)}L${p(15, 62)}M${p(1, 38)}L${p(-3, 70)}M${p(-14, 52)}L${p(-22, 66)}M${p(-14, 52)}L${p(-10, 70)}M${p(15, 62)}L${p(10, 80)}M${p(15, 62)}L${p(24, 74)}M${p(-3, 70)}L${p(-9, 84)}M${p(-3, 70)}L${p(4, 86)}`;
    trunks.line(branches, 2.4 * k ** 0.5, 'tar');
    white.line(`M${p(1, 30)}L${p(-14, 54)}M${p(1, 40)}L${p(15, 64)}M${p(1, 40)}L${p(-3, 72)}M${p(-14, 54)}L${p(-22, 68)}M${p(15, 64)}L${p(24, 76)}M${p(-3, 72)}L${p(-9, 86)}`, 1.7, 'snow');
    leaves.fill(`M${p(-24, 44)}Q${p(-36, 54)} ${p(-28, 66)}Q${p(-30, 82)} ${p(-13, 84)}Q${p(-4, 98)} ${p(9, 88)}Q${p(27, 90)} ${p(27, 74)}Q${p(38, 62)} ${p(27, 50)}Q${p(18, 40)} ${p(5, 46)}Q${p(-10, 36)} ${p(-24, 44)}Z`, 'leaf');
    leaves.line(`M${p(-14, 62)}q${n(6 * k)} ${n(-7 * k)} ${n(12 * k)} 0M${p(4, 72)}q${n(6 * k)} ${n(-7 * k)} ${n(12 * k)} 0M${p(8, 58)}q${n(5 * k)} ${n(-6 * k)} ${n(10 * k)} 0`, 1);
    // In November a few still hang there, and the others lie around the trunk.
    const leaf = (across: number, up: number, size: number) => `M${p(across - size, up)}q${n(size * k)} ${n(-size * 1.5 * k)} ${n(size * 2 * k)} 0q${n(-size * k)} ${n(size * 1.5 * k)} ${n(-size * 2 * k)} 0Z`;
    lastLeaves.fill([[-22, 66], [-12, 58], [-9, 82], [4, 84], [12, 66], [24, 73], [-3, 68], [17, 58]].map(([across, up]) => leaf(across, up, 6)).join(''), 'leaf');
    litter.fill(Array.from({ length: 13 }, (_, i) => leaf((i - 6) * 5.4 + chance() * 4, 1 + chance() * 4, 4)).join(''), 'leaf');
  };

  /** An open hydrant on a hot day. The water has two shapes that take turns. */
  const open = (at: number) => {
    const x = at * sx, hydrant = pencil(), h = 25;
    hydrant.fill(rect(x - 5, street - h + 6, 10, h - 6) + rect(x - 7, street - 4, 14, 4) + rect(x + 5, street - h + 9, 5, 6), 'stone');
    hydrant.fill(`M${n(x - 6)} ${n(street - h + 6)}a6 6 0 0 1 12 0Z`, 'steel');
    const spray = (long: number) => [1, 0.8, 0.58].map((part, i) => `M${n(x + 10)} ${n(street - h + 11 + i)}q${n(long * part * 0.45)} ${n(-13 * part - i)} ${n(long * part)} ${n(h - 12 - i)}`).join('');
    const water = [spray(58), spray(52)].map((d, i) => `${d}M${n(x + 58 - 5 * i)} ${n(street - 2)}m0 0l${i ? '7 -7' : '-6 -8'}m${i ? '6 7l5 -4' : '12 8l6 -6'}`);
    return { hydrant: hydrant.shapes, water };
  };

  /** The way down to the subway: green rails around the stairs, and a lamp on each side. */
  const subway = (at: number) => {
    const x = at * sx, w = 58, rail = 17, sign = placeSign(plan, width, street, sy), lamp = plan.train ? 51 : Math.max(31, Math.min(street - sign.y - sign.h - 3, 51)); // on a phone it stands below the billboard
    stand.fill(rect(x, street - rail, w, rail), 'tar', false);
    stand.fill([0, 1, 2, 3].map((i) => rect(x + 3 + i * 9, street - 12 + i * 3.4, w - 6 - i * 9, 3.4)).join(''), 'stone', false);
    stand.line(Array.from({ length: 11 }, (_, i) => `M${n(x + (w * (i + 0.5)) / 11)} ${n(street - rail)}V${n(street)}`).join(''), 1.6, 'steel');
    stand.fill(rect(x - 2, street - rail - 2, w + 4, 4) + rect(x - 2, street - 3, w + 4, 3), 'steel');
    stand.fill([x, x + w].map((post) => rect(post - 2, street - lamp + 6, 4, lamp - 6) + rect(post - 4, street - 5, 8, 5)).join(''), 'steel');
    const globes = [x, x + w].map((post) => `M${n(post - 5)} ${n(street - lamp + 2)}a5 5 0 1 1 10 0a5 5 0 1 1 -10 0Z`).join('');
    stand.fill(globes, 'globe');
    lamps.fill(globes, 'lamp');
    stand.fill(rect(x + 4, street - lamp + 7, w - 8, 14), 'line');
    signs.push({ text: 'Subway', face: 'bold', x: x + w / 2, y: street - lamp + 17.8, size: 11.5 });
  };

  /** The air above hot roofs. */
  const shimmer = (odd: number) => roofs.filter((_, i) => i % 2 === odd).flatMap(([x, w, top]) => [0.3, 0.5, 0.7].map((share, i) => `M${n(x + w * share)} ${n(top - 12 - (i % 2) * 5)}q6 -5 0 -10t0 -10t0 -10`)).join('');

  /** What holds the billboard up. */
  const legs = () => {
    const sign = placeSign(plan, width, street, sy);
    let d = '';
    for (let i = 0; i <= 4; i++) {
      const step = (sign.w - 16) / 4, at = sign.x + 8 + step * i;
      d += `M${n(at)} ${n(sign.y + sign.h)}V${n(y(plan.board.roof))}`;
      if (i < 4) d += `M${n(at)} ${n(sign.y + sign.h)}L${n(at + step)} ${n(y(plan.board.roof))}`;
    }
    walls.line(d, 2);
  };

  if (plan.train) train(plan.train);
  legs();
  plan.buildings.forEach(raise);
  plan.trees.forEach(tree);
  subway(plan.subway);

  // The windows light up in an order of their own, the same every time.
  const order = windows.map((_, i) => i), shuffle = dice(21);
  for (let i = order.length - 1; i > 0; i--) {
    const j = Math.floor(shuffle() * (i + 1));
    [order[i], order[j]] = [order[j], order[i]];
  }
  cap(-8, width + 8, street - 1, 5);
  const sign = placeSign(plan, width, street, sy);
  cap(sign.x - 3, sign.x + sign.w + 3, sign.y + 1, 6);
  const far = plan.far.map(([x, w, h]) => rect(x * sx, y(h), w * sx + 1, h * sy)).join('');
  return { far, walls: walls.shapes, iron: iron.shapes, stand: stand.shapes, glow: glow.shapes, lamps: lamps.shapes, signs, coolers: coolers.shapes, trunks: trunks.shapes, leaves: leaves.shapes, lastLeaves: lastLeaves.shapes, litter: litter.shapes, white: white.shapes, ...open(plan.hydrant), heat: [shimmer(0), shimmer(1)], windows: order.map((i) => windows[i]) };
}
export type Street = ReturnType<typeof build>;
