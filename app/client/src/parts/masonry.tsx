// What the houses of a month and of a year are built of, and what stands around them.
import { memo } from 'react';
import { G, Path } from 'react-native-svg';

import { dice, rect } from '../street/plan';
import { COAL, PAPER, type Walls } from '../theme';

const n = (x: number) => Math.round(x * 10) / 10;
/** An outline, filled and edged. */
const P = ({ d, fill, edge }: { d: string; fill: string; edge?: number }) => <Path d={d} fill={fill} stroke={edge ? COAL : undefined} strokeWidth={edge} strokeLinejoin="round"/>;
const L = ({ d, wide = 1, color = COAL }: { d: string; wide?: number; color?: string }) => <Path d={d} fill="none" stroke={color} strokeWidth={wide} strokeLinecap="round" strokeLinejoin="round"/>;

export const SKIES = ['cold', 'cold', 'cool', 'mild', 'mild', 'warm', 'warm', 'warm', 'mild', 'mild', 'cold', 'cold'] as const; // by month
export const WALLS = ['ox', 'brown', 'brick'] as const;
export const winter = (month: number) => month < 2 || month === 11; // months count from 0 here

export function Cornice({ x, y, w, fill, high = 10, tooth = 5 }: { x: number; y: number; w: number; fill: string; high?: number; tooth?: number }) {
  let teeth = '';
  for (let at = x + 4; at < x + w - 5; at += 11) teeth += rect(at, y + high, 4, tooth);
  return <P d={rect(x - 3, y, w + 6, high) + teeth + rect(x - 5, y - 4, w + 10, 4)} fill={fill} edge={1.2}/>;
}

/** A water tank on a roof. */
export function Tank({ x, base, w = 28, h = 46, walls }: { x: number; base: number; w?: number; h?: number; walls: Walls }) {
  const legs = h * 0.36, cone = h * 0.22, body = h - legs - cone, top = base - h + cone, a = x - w / 2;
  return (
    <>
      <L d={`M${n(a + 2)} ${base}V${n(base - legs)}M${n(a + w - 2)} ${base}V${n(base - legs)}M${n(a + 2)} ${base}L${n(a + w - 2)} ${n(base - legs)}M${n(a + w - 2)} ${base}L${n(a + 2)} ${n(base - legs)}`} wide={1.6}/>
      <P d={rect(a, top, w, body)} fill={walls.wood} edge={1.2}/>
      <L d={[1, 2, 3, 4, 5].map((i) => `M${n(a + (w * i) / 6)} ${n(top)}v${n(body)}`).join('')} wide={0.6}/>
      <L d={[0.2, 0.5, 0.8].map((part) => `M${n(a)} ${n(top + body * part)}h${w}`).join('')} wide={1.4}/>
      <P d={`M${n(a - 3)} ${n(top)}L${n(x)} ${n(top - cone)}L${n(a + w + 3)} ${n(top)}Z`} fill={walls.tar} edge={1.2}/>
    </>
  );
}

/** A tree in the dress of its month. */
export function Tree({ x, street, h, month, walls }: { x: number; street: number; h: number; month: number; walls: Walls }) {
  const k = h / 90, q = (a: number, b: number) => `${n(x + a * k)} ${n(street - b * k)}`;
  const leaf = month === 3 ? '#f3bccb' : month === 9 ? '#e2912f' : month === 10 ? '#b4562b' : walls.leaf;
  return (
    <>
      <L d={`M${q(0, 0)}L${q(1, 40)}M${q(1, 28)}L${q(-14, 52)}M${q(1, 38)}L${q(15, 62)}M${q(1, 38)}L${q(-3, 70)}M${q(-14, 52)}L${q(-22, 66)}M${q(-14, 52)}L${q(-10, 70)}M${q(15, 62)}L${q(10, 80)}M${q(15, 62)}L${q(24, 74)}M${q(-3, 70)}L${q(-9, 84)}M${q(-3, 70)}L${q(4, 86)}`} wide={n(2.4 * Math.sqrt(k))} color={walls.tar}/>
      {month > 2 && month < 11 && (
        <>
          <P d={`M${q(-24, 44)}Q${q(-36, 54)} ${q(-28, 66)}Q${q(-30, 82)} ${q(-13, 84)}Q${q(-4, 98)} ${q(9, 88)}Q${q(27, 90)} ${q(27, 74)}Q${q(38, 62)} ${q(27, 50)}Q${q(18, 40)} ${q(5, 46)}Q${q(-10, 36)} ${q(-24, 44)}Z`} fill={leaf} edge={1.2}/>
          <L d={`M${q(-14, 62)}q${n(6 * k)} ${n(-7 * k)} ${n(12 * k)} 0M${q(4, 72)}q${n(6 * k)} ${n(-7 * k)} ${n(12 * k)} 0`}/>
        </>
      )}
    </>
  );
}

/** Snow on a ledge. */
export function Snow({ x, y, w, thick = 4 }: { x: number; y: number; w: number; thick?: number }) {
  const drips = Math.max(2, Math.round(w / 17)), one = w / drips, roll = dice(Math.round(x) + 5);
  let d = `M${n(x)} ${n(y + 1)}Q${n(x)} ${n(y - thick)} ${n(x + thick * 1.6)} ${n(y - thick)}H${n(x + w - thick * 1.6)}Q${n(x + w)} ${n(y - thick)} ${n(x + w)} ${n(y + 1)}`;
  for (let i = 0; i < drips; i += 1) d += `q${n(-one / 2)} ${n(thick * (0.5 + roll() * 1.1))} ${n(-one)} 0`;
  return <P d={`${d}Z`} fill="#f6fafa" edge={1}/>;
}

const FAR = [[0, 60, 214], [52, 54, 232], [120, 60, 180], [176, 34, 226], [214, 70, 198], [290, 60, 222], [345, 44, 244], [420, 50, 266], [470, 60, 236], [540, 60, 292], [600, 48, 262], [640, 70, 246], [700, 40, 306], [760, 60, 276],
  [820, 70, 256], [900, 44, 312], [980, 60, 280], [1050, 50, 250], [1130, 60, 292], [1200, 50, 266], [1260, 90, 236]] as const; // on a street of 1344
/** The city behind, as one outline. */
export const Skyline = ({ width, base, share, walls }: { width: number; base: number; share: number; walls: Walls }) => (
  <Path d={FAR.map(([x, w, h]) => rect((x * width) / 1344, base - h * share, (w * width) / 1344 + 1, h * share)).join('')} fill={walls.far}/>
);

/** The glass and the awning of the shop below the windows. Its board, with the name, is text on top. */
export function Shop({ x, y, w, h, board, small, walls }: { x: number; y: number; w: number; h: number; board: number; small?: boolean; walls: Walls }) {
  const count = Math.max(4, Math.round(w / (small ? 9 : 14))), one = w / count, deep = small ? 5 : 8, glass = '#294044';
  const bay = (w - 16) / 6;
  const awning = (odd: number) => Array.from({ length: count }, (_, i) => (i % 2 === odd ? `M${n(x + one * i)} ${n(y + board)}h${n(one)}v${deep - 3}a${n(one / 2)} ${n(one / 2.4)} 0 0 1 ${n(-one)} 0Z` : '')).join('');
  return (
    <>
      <P d={rect(x, y, w, h)} fill={walls.tar} edge={1.2}/>
      <P d={small
        ? rect(x + 6, y + board + deep + 2, w * 0.3, h - board - deep - 5) + rect(x + w - 6 - w * 0.3, y + board + deep + 2, w * 0.3, h - board - deep - 5) + rect(x + w * 0.43, y + board + deep - 1, w * 0.14, h - board - deep + 1)
        : Array.from({ length: 6 }, (_, i) => rect(x + 8 + bay * i + 3, y + board + 4, bay - 6, h - board - (i === 3 ? 4 : 14))).join('')} fill={glass} edge={1.1}/>
      <P d={awning(0)} fill={walls.steel} edge={1}/>
      <P d={awning(1)} fill={PAPER} edge={1}/>
      <P d={rect(x - 1, y, w + 2, board)} fill={walls.steel} edge={1.2}/>
    </>
  );
}

const Box = ({ x, street, walls }: { x: number; street: number; walls: Walls }) => (
  <G transform={`translate(${x} ${street - 62})`}>
    <P d="M6 58H12V62H4V58ZM32 58H38V62H30V58Z" fill={walls.steel} edge={1.3}/>
    <P d="M2 58V18Q2 0 22 0Q42 0 42 18V58Z" fill={walls.steel} edge={1.6}/>
    <P d="M8 24V14Q8 6 22 6Q36 6 36 14V24Z" fill={walls.steel} edge={1.2}/>
    <P d={rect(6, 22, 32, 4)} fill={walls.stone} edge={1.2}/>
    <P d={rect(9, 32, 26, 16)} fill={PAPER} edge={1.2}/>
  </G>
);
const Hydrant = ({ x, street, walls }: { x: number; street: number; walls: Walls }) => (
  <>
    <P d={rect(x - 5, street - 19, 10, 19) + rect(x - 7, street - 4, 14, 4) + rect(x + 5, street - 16, 5, 6)} fill={walls.stone} edge={1.2}/>
    <P d={`M${x - 6} ${street - 19}a6 6 0 0 1 12 0Z`} fill={walls.steel} edge={1.2}/>
  </>
);

/** Behind a month's house: the sky, the city, the house next door, and what stands on its roof and on the street. */
export const Around = memo(({ width, height, month, x, w, top, big, walls }: { width: number; height: number; month: number; x: number; w: number; top: number; big: boolean; walls: Walls }) => {
  const left = x - 12, right = x + w, free = width - right;
  return (
    <>
      <Path d={rect(0, 0, width, height)} fill={walls[SKIES[month]]}/>
      <Skyline width={width} base={height} share={big ? 0.98 : 0.6} walls={walls}/>
      <Path d={rect(0, height - (big ? 252 : 90), width, 252)} fill={walls.far}/>
      {big && (
        <>
          <P d={rect(-10, height - 420, left + 10, 420)} fill={walls.brown} edge={1.3}/>
          <Cornice x={-20} y={height - 428} w={left + 28} fill={walls.wood}/>
          <P d={Array.from({ length: Math.max(0, Math.ceil(left / 62)) }, (_, i) => [0, 1, 2, 3].map((floor) => rect(left - 34 - 62 * i, height - 390 + floor * 84, 22, 44)).join('')).join('')} fill="#294044" edge={1.2}/>
        </>
      )}
      <Tank x={x + w * (big ? 0.86 : 0.8)} base={top - 2} w={big ? 32 : 24} h={big ? 50 : 36} walls={walls}/>
      <P d={rect(x + w * 0.14, top - (big ? 20 : 16), big ? 62 : 40, 20)} fill={walls.tar} edge={1.2}/>
      {free > 420 && (
        <>
          <Tree x={right + 60} street={height} h={118} month={month} walls={walls}/>
          <Box x={right + 128} street={height} walls={walls}/>
          <Hydrant x={right + 214} street={height} walls={walls}/>
          <Tree x={right + 300} street={height} h={104} month={month} walls={walls}/>
          {free > 520 && <Tree x={width - 60} street={height} h={122} month={month} walls={walls}/>}
        </>
      )}
    </>
  );
});
Around.displayName = 'Around';

/** A month that has not begun: posts, floors and a fence. */
export function Scaffold({ x, w, top, base, foot, walls }: { x: number; w: number; top: number; base: number; foot: number; walls: Walls }) {
  const body = base - foot - top;
  return (
    <>
      <L d={[0, 1 / 3, 2 / 3, 1].map((part) => `M${n(x + 3 + (w - 6) * part)} ${base - foot}V${top + 4}`).join('')} wide={2} color={walls.fence}/>
      <L d={Array.from({ length: 7 }, (_, i) => `M${n(x + 1)} ${n(top + 6 + (i * (body - 6)) / 6)}h${n(w - 2)}`).join('')} wide={1.4} color={walls.fence}/>
      <P d={rect(x, base - foot, w, foot)} fill={walls.fence} edge={1.2}/>
      <L d={Array.from({ length: Math.floor(w / 12) }, (_, i) => `M${n(x + 12 * (i + 1))} ${base - foot}v${foot}`).join('')} wide={0.7}/>
    </>
  );
}

/** The mailbox beside the number of saved days. With `full`, tomorrow's letter is in it. */
export const LittleBox = ({ full, walls }: { full: boolean; walls: Walls }) => (
  <>
    <P d="M10 98H20V104H6V98ZM54 98H64V104H50V98Z" fill={walls.steel} edge={1.6}/>
    <P d="M3 98V30Q3 2 36 2Q69 2 69 30V98Z" fill={walls.steel} edge={2}/>
    <P d="M13 42V25Q13 11 36 11Q59 11 59 25V42Z" fill={full ? COAL : walls.steel} edge={1.5}/>
    {full && <P d={rect(19, 18, 34, 24)} fill={PAPER} edge={1.5}/>}
    {full && <L d="M19 18L36 32L53 18" wide={1.4}/>}
    <P d={rect(9, 38, 54, 6)} fill={walls.stone} edge={1.5}/>
    <P d={rect(15, 54, 42, 27)} fill={PAPER} edge={1.5}/>
  </>
);
