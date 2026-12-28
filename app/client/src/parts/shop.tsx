// What Gridcast does, in one drawing: its shop on the corner has in the windows what today's forecast is made from, and from the
// roof somebody lets the forecast out over tomorrow's houses. The words beside it say the same, so nobody needs to see it.
import { type ReactNode } from 'react';
import Svg, { Circle, G, Path, Text } from 'react-native-svg';

import { face } from '../fonts';
import { PAINTS, rect } from '../street/plan';
import { COAL, PAPER, useColors, YELLOW } from '../theme';

const EDGE = { stroke: COAL, strokeWidth: 2, strokeLinejoin: 'round' } as const, FINE = { ...EDGE, strokeWidth: 1.5 } as const;
const BLUE = '#2b8a99'; // the operator's forecast, dashed as on the record page

/** In the windows. Each stands on zero, with its middle there. */
const GOODS: [lines: string[], drawn: ReactNode][] = [
  [['Operator', 'forecast'], (
    <>
      <Path d="M-21 0V-38H21V0Z" fill={PAINTS.board} {...FINE}/>
      <Path d="M-16 -13L-6 -9L4 -22L16 -26" fill="none" stroke={BLUE} strokeWidth={3} strokeDasharray="6 3.4"/>
      <Path d="M-16 -5H16" stroke={COAL} strokeWidth={1.5}/>
    </>
  )],
  [['Weather', 'forecast'], (
    <>
      <Circle cx={8} cy={-27} r={9.5} fill={PAINTS.amber} {...FINE}/>
      <Path d="M-14 -11a7 7 0 0 1 0 -14a10 10 0 0 1 18 -2a8 8 0 0 1 9 16Z" fill={PAINTS.snow} {...FINE}/>
      <Path d="M-10 -7l-3 6M0 -7l-3 6M10 -7l-3 6" stroke={PAINTS.snow} strokeWidth={2.4} strokeLinecap="round"/>
    </>
  )],
  [['Calendar'], (
    <>
      <Path d="M-18 0V-36H18V0Z" fill={PAINTS.board} {...FINE}/>
      <Path d="M-18 -27V-36H18V-27Z" fill={PAINTS.steel} {...FINE}/>
      <Path d="M-12 -20h4M-2 -20h4M8 -20h4M-12 -13h4M8 -13h4M-12 -6h4M-2 -6h4M8 -6h4" stroke={COAL} strokeWidth={3.6}/>
      <Path d={rect(-4, -17, 8, 8)} fill={PAINTS.steel}/>
    </>
  )],
  [['Latest', 'power use'], ( // an electricity meter
    <>
      <Path d="M-11 0V-10H11V0Z" fill={PAINTS.wood} {...FINE}/>
      <Circle cy={-22} r={16} fill={PAINTS.stone} {...FINE}/>
      <Path d="M-10 -22a10 10 0 0 1 20 0Z" fill={PAINTS.board} {...FINE}/>
      <Path d="M0 -22L5 -29" stroke={COAL} strokeWidth={2.4} strokeLinecap="round"/>
      <Path d="M-7 -15.5h14" stroke={COAL} strokeWidth={3}/>
    </>
  )],
];

type House = [width: number, height: number, wall: keyof typeof PAINTS, trim: keyof typeof PAINTS, columns: number, rows: number];
type Size = { width: number; ground: number; shop: number; pitch: number; letters: number; person: number; post?: number; first: number; houses: House[] };
/** One drawing for each room. A phone has none for the signpost, so there the sign hangs on the mast that holds the forecast. */
const SIZES = {
  wide: { width: 1200, ground: 176, shop: 500, pitch: 104, letters: 15, person: 486, post: 562, first: 640, houses: [[100, 76, 'ox', 'steel', 4, 3], [116, 104, 'stone', 'steel', 5, 4], [96, 84, 'tan', 'ox', 4, 3], [142, 98, 'brick', 'trim', 6, 4], [106, 88, 'ox', 'tan', 4, 3]] },
  middle: { width: 820, ground: 176, shop: 344, pitch: 74, letters: 14, person: 330, post: 400, first: 448, houses: [[96, 76, 'ox', 'steel', 4, 3], [112, 104, 'stone', 'steel', 5, 4], [164, 92, 'brick', 'trim', 6, 3]] },
  phone: { width: 358, ground: 172, shop: 268, pitch: 64, letters: 13, person: 24, first: 300, houses: [[58, 72, 'brick', 'trim', 3, 3]] },
  tiny: { width: 288, ground: 172, shop: 220, pitch: 53, letters: 11, person: 22, first: 246, houses: [[42, 72, 'brick', 'trim', 2, 3]] },
} satisfies Record<string, Size>;

function Shop({ ground, shop, pitch }: { ground: number; shop: number; pitch: number }) {
  const door = 12 + 4 * pitch, count = Math.round(shop / 14), cell = shop / count;
  const awning = (odd: number) => Array.from({ length: count }, (_, i) => (i % 2 === odd ? `M${i * cell} ${ground - 76}h${cell}v9a${cell / 2} 5 0 0 1 ${-cell} 0Z` : '')).join('');
  return (
    <>
      <Path d={rect(0, ground - 104, shop, 104)} fill={PAINTS.tan} {...EDGE}/>
      <Path d={rect(0, ground - 12, shop, 12)} fill={PAINTS.wood} {...EDGE}/>
      <Path d={GOODS.map((_, i) => rect(10 + i * pitch, ground - 72, pitch - 8, 58)).join('')} fill={PAINTS.glass} {...EDGE}/>
      {GOODS.map(([[name], drawn], i) => <G key={name} x={6 + (i + 0.5) * pitch} y={ground - 14}>{drawn}</G>)}
      {shop - door > 24 && (
        <>
          <Path d={rect(door, ground - 72, shop - door - 8, 72)} fill={PAINTS.steel} {...EDGE}/>
          <Path d={rect(door + 8, ground - 52, shop - door - 24, 34)} fill={PAINTS.glass} {...FINE}/>
        </>
      )}
      <Path d={rect(0, ground - 100, shop, 24)} fill={PAINTS.ox} {...EDGE}/>
      <Path d={awning(0)} fill={PAINTS.trim} {...FINE}/>
      <Path d={awning(1)} fill={PAINTS.ox} {...FINE}/>
      <Path d={rect(-2, ground - 106, shop + 4, 7)} fill={PAINTS.trim} {...EDGE}/>
      <Text x={shop / 2} y={ground - 82} fontSize={18} {...face('sign')} textAnchor="middle" fill={PAPER}>Gridcast</Text>
    </>
  );
}

function House({ x, ground, of: [width, height, wall, trim, columns, rows], at }: { x: number; ground: number; of: House; at: number }) {
  const top = ground - height, cell = width / columns, storey = (height - 14) / rows, middle = Math.floor(columns / 2);
  const windows = Array.from({ length: rows * columns }, (_, i) => [Math.floor(i / columns), i % columns]).filter(([row, column]) => row < rows - 1 || column !== middle);
  const dark = ([row, column]: number[]) => (column * 7 + row * 5 + at) % 4 === 0;
  const panes = (some: number[][]) => some.map(([row, column]) => rect(x + (column + 0.5) * cell - 5.5, top + 11 + row * storey, 11, Math.min(16, storey - 6))).join('');
  return (
    <>
      <Path d={rect(x, top, width, height)} fill={PAINTS[wall]} {...EDGE}/>
      <Path d={panes(windows.filter((each) => !dark(each)))} fill={PAINTS.lamp} {...FINE}/>
      <Path d={panes(windows.filter(dark))} fill={PAINTS.glass} {...FINE}/>
      <Path d={rect(x + (middle + 0.5) * cell - 7, ground - 22, 14, 22)} fill={PAINTS.wood} {...FINE}/>
      <Path d={rect(x - 2, top - 3, width + 4, 7)} fill={PAINTS[trim]} {...EDGE}/>
    </>
  );
}

const Limb = ({ d, color, width }: { d: string; color: string; width: number }) => (
  <>
    <Path d={d} fill="none" stroke={COAL} strokeWidth={width + 1.9} strokeLinecap="round" strokeLinejoin="round"/>
    <Path d={d} fill="none" stroke={color} strokeWidth={width} strokeLinecap="round" strokeLinejoin="round"/>
  </>
);
const Person = ({ x, y }: { x: number; y: number }) => (
  <G x={x} y={y} scale={1.4}>
    <Limb d="M0.6 -11L3.2 -1.4" color="#8a7560" width={2.7}/>
    <Limb d="M-0.4 -11L-2.6 -1.4" color="#8a7560" width={2.7}/>
    <Path d="M2.4 -.6h3.2M-3.4 -.6h3" stroke={PAINTS.stone} strokeWidth={2} strokeLinecap="round"/>
    <Path d="M-3.3 -20.2Q-0.4 -22.8 3.2 -20.2L4.2 -10.4H-4Z" fill="#2f7f86" stroke={COAL} strokeWidth={1.1}/>
    <Limb d="M0.4 -18.6L5.4 -18.4L9.6 -22" color="#2f7f86" width={2}/>
    <Circle cx={0.7} cy={-25.4} r={3.7} fill="#b98a62" stroke={COAL} strokeWidth={1.1}/>
    <Path d="M-3.4 -26.4Q-3 -30 .8 -30Q4.6 -30 4.8 -26.6H7V-25.8H-3.4Z" fill={PAINTS.brick} stroke={COAL} strokeWidth={0.9}/>
  </G>
);

/** The forecast: a line in its band, narrow in the hand and wider further off. It is no real day, so it has no scale. */
function band(from: number, to: number, start: number) {
  const knots = [[0, start], [0.2, start + 14], [0.64, start - 18], [1, start]];
  const middle = (at: number) => {
    const next = Math.max(1, knots.findIndex(([each]) => each >= at)), [a, low] = knots[next - 1], [b, high] = knots[next];
    return low + (high - low) * (1 - Math.cos(Math.PI * (at - a) / (b - a))) / 2;
  };
  const points = Array.from({ length: 61 }, (_, i) => i / 60).map((at) => [from + (to - from) * at, middle(at), 2 + 13 * at ** 0.6]);
  const along = (side: number, some = points) => some.map(([x, y, half]) => `${x.toFixed(1)} ${(y + side * half).toFixed(1)}`).join('L');
  return { area: `M${along(-1)}L${along(1, points.toReversed())}Z`, line: `M${along(0)}` };
}

/** One arm of the signpost, with its point to the left or to the right. */
function Arm({ x, y, name, letters, back }: { x: number; y: number; name: string; letters: number; back?: boolean }) {
  const long = name.length * letters * 0.56 + 14, way = back ? -1 : 1;
  return (
    <>
      <Path d={`M${x - way * 8} ${y}h${way * long}l${way * 8} 10l${-way * 8} 10h${-way * long}Z`} fill={PAINTS.steel} {...FINE}/>
      <Text x={x - way * 6 + way * long / 2} y={y + 10 + letters * 0.35} fontSize={letters} {...face('bold')} textAnchor="middle" fill={PAPER}>{name}</Text>
    </>
  );
}

export function Corner({ room }: { room: number }) {
  const { width, ground, shop, pitch, letters, person, post, first, houses }: Size = SIZES[room >= 1000 ? 'wide' : room >= 640 ? 'middle' : room >= 340 ? 'phone' : 'tiny'];
  const colors = useColors(), ends = houses.map(([wide], i) => houses.slice(0, i).reduce((sum, [each]) => sum + each, first)), high = ground - 134;
  const end = width - 10, roof = ground - houses.at(-1)![1], { area, line } = band(person + 13, end, high);
  const height = ground + 50, names = pitch > 60;
  return (
    <Svg width="100%" viewBox={`-3 0 ${width + 6} ${names ? height : ground + 10}`} aria-hidden style={{ aspectRatio: (width + 6) / (names ? height : ground + 10) }}>
      {houses.map((of, i) => <House key={i} x={ends[i]} ground={ground} of={of} at={i}/>)}
      <Path d={rect(end - 2, high - 20, 5, roof - high + 17)} fill={PAINTS.stone} {...FINE}/>
      <Path d={area} fill={YELLOW} {...EDGE}/>
      <Path d={line} fill="none" stroke={COAL} strokeWidth={2.4}/>
      <Path d={rect(-2, ground, width + 4, 8)} fill={PAINTS.stone} {...EDGE}/>
      <Shop ground={ground} shop={shop} pitch={pitch}/>
      <Person x={person} y={ground - 106}/>
      {post ? (
        <>
          <Path d={rect(post - 2.5, ground - 104, 5, 104)} fill={PAINTS.stone} {...FINE}/>
          <Arm x={post} y={ground - 100} name="Tomorrow" letters={letters}/>
          <Arm x={post} y={ground - 76} name="Today" letters={letters} back/>
        </>
      ) : <Arm x={end + 2} y={ground - 101} name="Tomorrow" letters={letters} back/>}
      {names && GOODS.map(([lines], i) => lines.map((text, down) => (
        <Text key={text + i} x={6 + (i + 0.5) * pitch} y={ground + 24 + down * 17} fontSize={letters} {...face('bold')} textAnchor="middle" fill={colors.ink}>{text}</Text>
      )))}
    </Svg>
  );
}
