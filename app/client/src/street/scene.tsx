// The picture behind the forecast: the sky, the street with its lit windows, and the chart that floats above them.
import { type ComponentType, memo, type ReactNode, useEffect, useMemo, useRef, useState } from 'react';
import { Animated, Platform, StyleSheet, View } from 'react-native';
import Svg, { Circle, Line, Path, Rect, Text } from 'react-native-svg';

import type { Hour } from '../api';
import { face } from '../fonts';
import type { Place } from '../places/all';
import { COAL, PAPER, RED, ROAD, type Tones, YELLOW } from '../theme';
import { Fade } from './fade';
import { type Light, lit, mix, type Skies, turned } from './light';
import { between, ease, type Moment, near, useMoment } from './moment';
import { People } from './people';
import { build, dice, NARROW, type Paint, PAINTS, placeSign, type Plan, rect, type Shape, type Street, WIDE, type Window } from './plan';
import { Drawing, Ride } from './town';
import { Drift, Fall, Heat } from './weather';

/** Where everything is on this screen. The street is zero on the scale, so twice as high is twice as much electricity. */
export type Frame = {
  width: number; height: number; street: number; top: number; plan: Plan; narrow: boolean; sy: number; strip: number; cell: number;
  marks: number[]; // the megawatts that have a line across the sky
  reading: number; // up to here the numbers stand in the chart, on a wide screen
  sign: { x: number; y: number; w: number; h: number }; town?: { x: number; y: number; left: number }; // points for each unit of today's drawing, and the unit at the left edge
  x: (hour: number) => number; y: (mw: number) => number; hourAt: (x: number) => number;
};
const EDGE = 24; // the first and the last hour stay this far from the edge, so that a thumb can reach them
/** Where the track of a day's hours begins. */
export const trackEdge = (width: number) => Math.max(EDGE, width / 48);

const HIGH = 37; // units of a drawing of a real place for each 1,000 megawatts
/** How much of today's drawing this screen shows, and how large. The houses keep about the same share of the chart's height everywhere. */
function townOn({ board, small, crop }: Place, width: number, street: number, top: number, perMegawatt: number, scale: number) {
  const whole = width / 1344, fits = (street - top) / 10 / HIGH; // as high as on the usual scale of 10,000 megawatts
  const x = Math.max(whole, Math.min(fits, width / 527), 0.74), y = Math.min(x, Math.max(fits, x * 0.74)), wide = width / x; // on a phone the billboard needs a certain size
  const share = (crop * (1344 - wide)) / 817, left = wide >= 527 ? (share - board.x < 48 ? Math.min(share, board.x - 4) : share) : Math.max(small.x + small.w + 8 - wide, Math.min(crop + (527 - wide) / 2, small.x - 8));
  const seen = board.w * x >= 238 && board.x > left && board.x + board.w < left + wide, flat = wide >= 527 && width > 620 && perMegawatt * 4300 - board.up * y < 60; // in a low window it has one line, below the band
  const box = seen && (flat || board.h * y >= 58) ? board : small, room = box.h * y;
  const h = flat ? 44 : seen && room < 112 * scale ? Math.min(room, 74 * scale) : Math.max(room, 60); // no higher than its few words, unless it has room for all of them
  const foot = box.up * y + (box.hangs ? room - h : 0); // one that hangs is held at the top
  return { town: { x, y, left }, sign: { x: (box.x - left) * x, y: street - foot - h, w: box.w * x, h } };
}

export function frame(width: number, height: number, top: number, hours: number, narrow: boolean, below: number, reading: number, scale: number, most: number, place?: Place | null): Frame {
  const plan = width <= 620 ? NARROW : WIDE, street = height - below, perMegawatt = (street - top) / most, sy = (perMegawatt * 1000) / plan.rise;
  const margin = Math.max(0, (EDGE - width / hours / 2) / (1 - 1 / hours)), cell = (width - 2 * margin) / hours;
  return {
    width, height, street, top, narrow, plan, sy, reading, cell, marks: [10000, 8000, 6000].filter((mw) => mw <= most), strip: narrow ? 16 : 18, ...(place ? townOn(place, width, street, top, perMegawatt, scale) : { sign: placeSign(plan, width, street, sy) }),
    x: (hour) => margin + (hour + 0.5) * cell,
    y: (mw) => street - mw * perMegawatt,
    hourAt: (x) => Math.max(0, Math.min((x - margin) / cell - 0.5, hours - 1)),
  };
}

/** One sheet of the picture. The sheets lie on top of each other, so a change redraws only one of them. */
function Sheet({ at: { width, height }, children }: { at: Frame; children: ReactNode }) {
  return <Svg width="100%" height="100%" viewBox={`0 0 ${width} ${height}`} preserveAspectRatio="none" style={StyleSheet.absoluteFill}>{children}</Svg>;
}

/** `leaf` is the colour that the season gives to leaves. */
const Shapes = memo(({ shapes, light, leaf }: { shapes: Shape[]; light?: Light; leaf?: Paint }) => (
  <>
    {shapes.map(({ d, fill, edge, line, paint = 'line' }, i) => fill
      ? <Path key={i} d={d} fill={light && fill !== 'lamp' ? lit(PAINTS[leaf ?? fill], light) : PAINTS[fill]} stroke={edge ? PAINTS.line : undefined} strokeWidth={1.3}/>
      : <Path key={i} d={d} fill="none" stroke={light && paint !== 'line' ? lit(PAINTS[paint], light) : PAINTS[paint]} strokeWidth={line}/>)}
  </>
));

type Drawn = { at: Frame; drawn: Street; light: Light };

/** Everything behind the windows: the sky, the lines of the scale and, without a drawing of a real place, the houses. */
const Behind = memo(({ at, drawn, light }: { at: Frame; drawn?: Street; light: Light }) => {
  const { width, height, street, top, narrow } = at, haze = drawn ? at.sign.y : at.y(3900), step = (street - haze) / 6; // near the roofs the sky gets lighter in three steps
  return (
    <Sheet at={at}>
      <Rect width={width} height={height} fill={light.sky}/>
      {[1, 2, 3].map((n) => <Rect key={n} y={haze + (n - 1) * step} width={width} height={street - haze - (n - 1) * step} fill={mix(light.sky, light.low, n / 3)}/>)}
      {light.clouds && <Path d={clouds(width, narrow ? top * 1.02 : top - 24, 5, narrow)} fill={light.clouds[0]}/>}
      {light.clouds && <Path d={clouds(width, top * 0.62, 11, narrow)} fill={light.clouds[1]}/>}
      {at.marks.map((mw) => <Line key={mw} x1={mw > 6000 ? at.reading : 0} x2={width} y1={at.y(mw)} y2={at.y(mw)} stroke={light.ink} opacity={drawn ? 0.55 : 0.3}/>)}
      {drawn && <Path d={drawn.far} fill={light.far}/>}
      {drawn && <Shapes shapes={drawn.walls} light={light}/>}
    </Sheet>
  );
});

/** Between the houses of a place the lines of the scale pass in front of the far towers, so that they can be followed. */
function gaps({ marks, reading, width, street, y, town }: Frame, { skyline }: Place) {
  const { left, x, y: high } = town!, step = 24 * x;
  return marks.map((mw) => {
    const up = (street - y(mw)) / high, from = mw > 6000 ? reading : 0;
    return skyline.map((roof, i) => {
      const a = Math.max(from, i * step - left * x), b = Math.min(width, (i + 1) * step - left * x);
      return roof + 3 < up && b > a ? `M${a.toFixed(1)} ${y(mw).toFixed(1)}H${b.toFixed(1)}` : '';
    }).join('');
  }).join('');
}

/** What the trees look like in each month: the colour of their leaves, whether they are only the last ones, and whether they fall. */
const TREES: Record<number, { leaf: Paint; few?: boolean; falls?: 'blossom' | 'amber' | 'rust' }> = {
  4: { leaf: 'blossom', falls: 'blossom' }, 5: { leaf: 'fresh' }, 6: { leaf: 'leaf' }, 7: { leaf: 'leaf' }, 8: { leaf: 'leaf' }, 9: { leaf: 'leaf' },
  10: { leaf: 'amber', falls: 'amber' }, 11: { leaf: 'rust', few: true, falls: 'rust' },
};

/** What hangs on the walls or stands before them. */
const Before = memo(({ at, drawn, light, month, hot }: Drawn & { month: number; hot: boolean }) => {
  const trees = TREES[month];
  return (
    <Sheet at={at}>
      {(hot || (month > 5 && month < 10)) && <Shapes shapes={drawn.coolers} light={light}/>}
      {hot && <Shapes shapes={drawn.hydrant} light={light}/>}
      {trees?.few && <Shapes shapes={drawn.litter} light={light} leaf={trees.leaf}/>}
      <Shapes shapes={drawn.trunks} light={light}/>
      {trees && <Shapes shapes={trees.few ? drawn.lastLeaves : drawn.leaves} light={light} leaf={trees.leaf}/>}
    </Sheet>
  );
});

/** The way down to the subway, and the words on the street. No snow covers them. */
const Signs = memo(({ at, drawn, light }: Drawn) => (
  <Sheet at={at}>
    <Shapes shapes={drawn.stand} light={light}/>
    {drawn.signs.map(({ text, face: kind, x, y, size }) => <Text key={text} x={x} y={y} fontSize={size} {...face(kind)} textAnchor="middle" fill={PAPER}>{text}</Text>)}
  </Sheet>
));

/** Snow on the roofs. It lies there all day, or gathers in the hours in which it falls. */
function White({ at, drawn, light, skies, moment }: { at: Frame; drawn: Street; light: (hour: number) => Light; skies: Skies; moment: Moment }) {
  const last = skies.hours.length - 1;
  const share = useMoment(moment, (now) => (skies.snow ? 1 : Math.min(1, skies.hours.slice(0, near(now, skies.hours) + 1).filter(({ sky }) => sky === 'snow').length / 3)));
  if (!share) return null;
  return <View style={[StyleSheet.absoluteFill, { opacity: share }]}><Glide moment={moment} last={last} light={light}>{(now) => <Sheet at={at}><Shapes shapes={drawn.white} light={now}/></Sheet>}</Glide></View>;
}

export const TURN = 340; // milliseconds
/** Another month or another weather doesn't jump into place: the new picture shows through the old one. */
function Turn({ mark, still, over, children }: { mark: string; still: boolean; over?: boolean; children: ReactNode }) {
  const [sheets, setSheets] = useState<{ mark: string; children: ReactNode; way: Animated.Value }[]>(() => [{ mark, children, way: new Animated.Value(1) }]);
  const now = sheets.at(-1)!;
  if (now.mark !== mark) setSheets(still ? [{ mark, children, way: new Animated.Value(1) }] : [now, { mark, children, way: new Animated.Value(0) }]);
  else if (now.children !== children) now.children = children;
  useEffect(() => {
    if (sheets.length < 2) return undefined;
    const turning = Animated.timing(sheets[1].way, { toValue: 1, duration: TURN, easing: ease, useNativeDriver: Platform.OS !== 'web' });
    turning.start(({ finished }) => { if (finished) setSheets((all) => (all === sheets ? all.slice(1) : all)); });
    return () => turning.stop();
  }, [sheets]);
  return sheets.map((sheet, i) => (
    <Animated.View key={sheet.mark} style={[StyleSheet.absoluteFill, { opacity: i || sheets.length < 2 ? sheet.way : over ? Animated.subtract(1, sheets[1].way) : 1 }]}>{sheet === now ? children : sheet.children}</Animated.View>
  ));
}

/** The light glides from hour to hour: one copy of the sheet shows the even hours, the one above it the odd ones. */
function Glide({ moment, last, light, children }: { moment: Moment; last: number; light: (hour: number) => Light; children: (light: Light) => ReactNode }) {
  const whole = (at: number) => Math.max(0, Math.min(Math.floor(at), last));
  const even = useMoment(moment, (at) => { const hour = whole(at); return hour % 2 ? Math.min(hour + 1, last) : hour; });
  const odd = useMoment(moment, (at) => { const hour = whole(at); return hour % 2 ? hour : Math.min(hour + 1, last); });
  const share = useMoment(moment, (at) => { const hour = whole(at), part = turned(at - hour); return hour % 2 ? 1 - part : part; });
  return (
    <>
      {children(light(even))}
      <View style={[StyleSheet.absoluteFill, { opacity: share }, Platform.OS === 'web' && ({ willChange: 'opacity' } as object)]}>{children(light(odd))}</View>
    </>
  );
}

const panes = (windows: Window[]) => windows.map(({ x, y, w, h }) => rect(x, y, w, h)).join('');

const HOME = [0.3, 0.18, 0.1, 0.07, 0.07, 0.14, 0.4, 0.6, 0.5, 0.35, 0.3, 0.3, 0.3, 0.3, 0.3, 0.35, 0.45, 0.6, 0.75, 0.85, 0.9, 0.85, 0.7, 0.48]; // from midnight on
/** The share of windows that are lit in each hour: many when people are home, awake and in the dark. They follow the use a little,
    but they are no measure of it. At 4 AM the city sleeps, and still uses about 70% of what it uses at its busiest. */
const homes = ({ sunrise, sunset, hours: skies }: Skies, hours: Hour[], happened: boolean) => hours.map(({ clock, outcome, q50 }, i) => {
  const { sky } = skies[i], dark = clock < sunrise || clock > sunset ? 1 : clock === sunrise || clock === sunset ? 0.7 : sky && sky !== 'clear' ? 0.4 : 0.22;
  return HOME[clock] * dark * Math.max(0.6, Math.min(0.7 + (((happened && outcome) || q50) - 5000) / 13000, 1.08));
});

const Windows = memo(({ windows, count, glass }: { windows: Window[]; count: number; glass: string }) => (
  <>
    <Path d={panes(windows.slice(count))} fill={glass} stroke={PAINTS.line} strokeWidth={1.2}/>
    <Path d={panes(windows.slice(0, count))} fill={YELLOW} stroke={PAINTS.line} strokeWidth={1.2}/>
  </>
));

function LitWindows({ at, drawn, hours, shares, moment, light }: { at: Frame; drawn: Street; hours: Hour[]; shares: number[]; moment: Moment; light: (hour: number) => Light }) {
  const count = useMoment(moment, (now) => Math.round(between(shares, now) * drawn.windows.length));
  const glass = useMoment(moment, (now) => lit(PAINTS.glass, light(near(now, hours))));
  return <Sheet at={at}><Windows windows={drawn.windows} count={count} glass={glass}/></Sheet>;
}

/** The lamps at the subway shine while it is dark, the café until it closes at midnight. */
function Lamps({ at, drawn, moment, light, skies }: { at: Frame; drawn: Street; moment: Moment; light: (hour: number) => Light; skies: Skies }) {
  const dark = (hour: number) => { const { moon, bolts } = light(hour); return moon || bolts ? 1 : 0; };
  const open = (hour: number) => skies.hours[Math.min(hour, skies.hours.length - 1)].clock > 5;
  const share = useMoment(moment, (now) => { const hour = Math.max(0, Math.floor(now)), part = turned(now - hour); return dark(hour) * (1 - part) + dark(hour + 1) * part; });
  const cafe = useMoment(moment, (now) => open(near(now, skies.hours)));
  return share ? <View style={[StyleSheet.absoluteFill, { opacity: share }]}><Sheet at={at}>{cafe && <Shapes shapes={drawn.glow}/>}<Shapes shapes={drawn.lamps}/></Sheet></View> : null;
}

/** A row of clouds, flat below and heaped above, no two alike. */
function clouds(width: number, bottom: number, seed: number, narrow: boolean) {
  const roll = dice(seed), size = narrow ? 0.55 : 1;
  let d = '';
  for (let x = -120 * size * roll(); x < width;) {
    const heaps = 3 + Math.floor(roll() * 4), high = (26 + roll() * 30) * size, base = bottom - roll() * 34 * size;
    d += `M${x.toFixed(0)} ${base.toFixed(0)}`;
    let y = base;
    for (let i = 1; i <= heaps; i++) {
      const wide = (44 + roll() * 62) * size, up = i === heaps ? base : base - high * Math.sin((Math.PI * i) / heaps) * (0.55 + roll() * 0.45);
      const round = (Math.hypot(wide, up - y) / 2) * (1.04 + roll() * 0.2);
      x += wide;
      d += `A${round.toFixed(0)} ${round.toFixed(0)} 0 0 1 ${x.toFixed(0)} ${up.toFixed(0)}`;
      y = up;
    }
    d += 'Z';
    x += (roll() * 150 - 40) * size;
  }
  return d;
}

type Level = 'q05' | 'q25' | 'q50' | 'q75' | 'q95' | 'baseline' | 'outcome';
const points = (at: Frame, hours: Hour[], level: Level) => hours.map((hour, i) => `${at.x(i).toFixed(1)} ${at.y(hour[level] ?? 0).toFixed(1)}`);
const line = (at: Frame, hours: Hour[], level: Level) => `M${points(at, hours, level).join('L')}`;
const band = (at: Frame, hours: Hour[], low: Level, high: Level) => `M${[...points(at, hours, high), ...points(at, hours, low).reverse()].join('L')}Z`;

const Band = memo(({ at, hours, paint }: { at: Frame; hours: Hour[]; paint: Tones }) => (
  <>
    <Path d={band(at, hours, 'q05', 'q95')} fill={paint.outer} stroke={COAL} strokeWidth={1.6} strokeLinejoin="round"/>
    <Path d={band(at, hours, 'q25', 'q75')} fill={paint.inner}/>
  </>
));

/** The forecast itself, over the line that it is compared with. */
const Middle = memo(({ at, hours, thin }: { at: Frame; hours: Hour[]; thin: boolean }) => (
  <Path d={line(at, hours, 'q50')} fill="none" stroke={COAL} strokeWidth={(at.narrow ? 2.6 : 3.4) * (thin ? 0.6 : 1)} strokeLinejoin="round" strokeLinecap="round"/>
));

/** What the day is compared with. White dots, because a blue dashed line is the grid operator's everywhere else. */
const Dotted = memo(({ at, hours }: { at: Frame; hours: Hour[] }) => {
  const { narrow } = at, dots = narrow ? '0 8' : '0 11', d = line(at, hours, 'baseline');
  return (
    <>
      <Path d={d} fill="none" stroke={COAL} strokeWidth={narrow ? 6 : 8} strokeDasharray={dots} strokeLinecap="round"/>
      <Path d={d} fill="none" stroke="#ffffff" strokeWidth={narrow ? 3.4 : 4.8} strokeDasharray={dots} strokeLinecap="round"/>
    </>
  );
});

/** What happened, up to some moment of the day. */
function Outcome({ at, hours, until }: { at: Frame; hours: Hour[]; until: Moment }) {
  const { narrow, x, y } = at, now = useMoment(until, (moment) => moment);
  const real = hours.map((hour) => hour.outcome ?? 0), whole = Math.min(Math.floor(now), hours.length - 1);
  let d = line(at, hours.slice(0, whole + 1), 'outcome');
  if (now > whole && whole < hours.length - 1) d += `L${x(now).toFixed(1)} ${y(between(real, now)).toFixed(1)}`;
  return (
    <>
      <Path d={d} fill="none" stroke="#ffffff" strokeWidth={narrow ? 5 : 8} strokeLinejoin="round" strokeLinecap="round"/>
      <Path d={d} fill="none" stroke={RED} strokeWidth={narrow ? 3 : 4} strokeLinejoin="round" strokeLinecap="round"/>
      {hours.slice(0, whole + 1).map((hour, i) => hour.outside
        ? <Circle key={i} cx={x(i)} cy={y(real[i])} r={narrow ? 5 : 7.5} fill="#ffffff" stroke={RED} strokeWidth={narrow ? 2.6 : 3.6}/>
        : <Circle key={i} cx={x(i)} cy={y(real[i])} r={narrow ? 2.4 : 4} fill={RED} stroke="#ffffff" strokeWidth={1.2}/>)}
    </>
  );
}

type Marked = { at: Frame; hours: Hour[]; moment: Moment; light: (hour: number) => Light };
function useMark({ at, hours, moment, light }: Marked) {
  const now = useMoment(moment, (value) => value);
  return { x: at.x(now), y: at.y(between(hours.map((hour) => hour.q50), now)), light: light(near(now, hours)) };
}

/** From the chosen moment on the forecast's line down to its hour. */
function Plumb(marked: Marked) {
  const { x, y, light: { ink } } = useMark(marked), { street } = marked.at;
  return (
    <>
      <Line x1={x} x2={x} y1={y} y2={street} stroke={ink === PAPER ? COAL : PAPER} strokeWidth={4} opacity={0.5}/>
      <Line x1={x} x2={x} y1={y} y2={street} stroke={ink} strokeWidth={1.8}/>
    </>
  );
}

/** The chosen moment on the forecast's line, and its hour. */
function Mark({ paint, ...marked }: Marked & { paint: Tones }) {
  const { x, y, light: { sky } } = useMark(marked), { cell, street, strip, narrow } = marked.at;
  return (
    <>
      <Circle cx={x} cy={y} r={narrow ? 8.5 : 11} fill="#ffffff"/>
      <Circle cx={x} cy={y} r={narrow ? 6 : 8} fill={paint.inner} stroke={COAL} strokeWidth={narrow ? 2.4 : 3}/>
      <Rect x={x - cell / 2 - 1} y={street - 3} width={cell + 2} height={strip + 6} fill={sky} stroke={PAPER} strokeWidth={3}/>
    </>
  );
}

export type Shown = { outcome: boolean; normal: boolean }; // what happened, and a normal day beside another kind

/** What the billboard stands on. */
const legs = ({ x, y, w, h }: Frame['sign'], long: number) => [0, 1, 2, 3, 4].map((i) => {
  const step = (w - 16) / 4, left = x + 8 + i * step;
  return `M${left.toFixed(1)} ${(y + h).toFixed(1)}v${long.toFixed(1)}${i < 4 ? `l${step.toFixed(1)} ${(-long).toFixed(1)}` : ''}`;
}).join('');

/** Hot air above the roofs of a real place. */
const shimmer = ({ town, street }: Frame, { skyline }: Place) => [0, 1].map((odd) => skyline.map((up, i) => (
  i % 5 === 2 && (i % 10 > 4) === !!odd ? [0, 11, 22].map((aside, j) => `M${((i * 24 + aside - town!.left) * town!.x).toFixed(0)} ${(street - up * town!.y - 12 - (j % 2) * 5).toFixed(0)}q6 -5 0 -10t0 -10t0 -10`).join('') : '')).join(''));

export const Scene = memo(({ at, place, hours, skies, lights, soft, moment, shown, until, still, sign, here, bare, time, paint }: {
  at: Frame; hours: Hour[]; skies: Skies; lights: Light[]; moment: Moment; shown: Shown; still: boolean; sign: boolean; here: boolean; bare: boolean; // bare: the street alone, before there are numbers
  paint: Tones; // of the band
  until: Moment; // how far the day has run, when the reader asks what happened
  place?: Place | null; soft: Light[]; time?: number; // today's drawing, null for the street in plan.ts, and undefined until it is known; its light, and its clocks
}) => {
  const { width, height, street, plan, sy, cell, strip } = at, last = hours.length - 1;
  const drawn = useMemo(() => (place === null ? build(plan, width, street, sy) : undefined), [place, plan, width, street, sy]);
  const shares = useMemo(() => homes(skies, hours, shown.outcome), [skies, hours, shown.outcome]);
  const heat = useMemo(() => drawn?.heat ?? (place && at.town ? shimmer(at, place) : undefined), [drawn, place, at]);
  const lines = useMemo(() => (place && at.town ? gaps(at, place) : undefined), [place, at]);
  const light = (hour: number) => lights[Math.min(hour, last)];
  const { month, hot = false } = skies, falls = TREES[month]?.falls, mark = `${width} ${month} ${hot} ${skies.snow} ${skies.sunrise} ${skies.sunset} ${skies.hours.map(({ sky }) => sky?.[0]).join('')}`;
  return (
    <View style={StyleSheet.absoluteFill} pointerEvents="none" aria-hidden>
      <Turn mark={mark} still={still}><Glide moment={moment} last={last} light={light}>{(now) => <Behind at={at} drawn={drawn} light={now}/>}</Glide></Turn>
      {drawn && <LitWindows at={at} drawn={drawn} hours={hours} shares={shares} moment={moment} light={light}/>}
      {drawn && <Iron at={at} drawn={drawn}/>}
      {place && at.town && <Drawing at={at} place={place} skies={skies} lights={soft} moment={moment} homes={shares} still={still} here={here} time={time}/>}
      {lines && <Ride of={place!.id} width={width} still={still || !here}><Glide moment={moment} last={last} light={light}>{(now) => <Sheet at={at}><Path d={lines} fill="none" stroke={now.ink} opacity={0.36}/></Sheet>}</Glide></Ride>}
      {!bare && <Sheet at={at}><Plumb at={at} hours={hours} moment={moment} light={light}/></Sheet>}
      {drawn && <Turn mark={mark} still={still} over>
        <Glide moment={moment} last={last} light={light}>{(now) => <Before at={at} drawn={drawn} light={now} month={month} hot={hot}/>}</Glide>
        <White at={at} drawn={drawn} light={light} skies={skies} moment={moment}/>
        <Glide moment={moment} last={last} light={light}>{(now) => <Signs at={at} drawn={drawn} light={now}/>}</Glide>
        <Lamps at={at} drawn={drawn} moment={moment} light={light} skies={skies}/>
      </Turn>}
      {drawn && here && <People at={at} skies={skies} moment={moment} light={light}/>}
      <Turn mark={mark} still={still} over>
        {here && hot && heat && <Ride of={place?.id} width={width} still={still}><Heat at={at} heat={heat} water={drawn?.water} moment={moment} light={light}/></Ride>}
        {drawn && here && falls && <Drift at={at} paint={falls}/>}
        {here && <Fall at={at} moment={moment} last={last} light={light}/>}
      </Turn>
      {sign && <Ride of={place?.id} x={at.sign.x} y={at.sign.y} width={width} still={still || !here}><Sheet at={at}>
        {place && !place.board.hangs && <Path d={legs(at.sign, 12 * at.town!.y)} fill="none" stroke={COAL} strokeWidth={2}/>}
        <Path d={rect(at.sign.x, at.sign.y, at.sign.w, at.sign.h)} fill={PAINTS.board} stroke={COAL} strokeWidth={2}/>
        <Path d={rect(at.sign.x, at.sign.y, at.sign.w, 5) + rect(at.sign.x, at.sign.y + at.sign.h - 5, at.sign.w, 5)} fill={PAINTS.steel} stroke={COAL} strokeWidth={1.3}/>
      </Sheet></Ride>}
      {!bare && <Sheet at={at}><Band at={at} hours={hours} paint={paint}/></Sheet>}
      <Fade on={shown.normal}><Sheet at={at}><Dotted at={at} hours={hours}/></Sheet></Fade>
      <Sheet at={at}>
        {!bare && <Middle at={at} hours={hours} thin={shown.normal}/>}
        <Rect y={street} width={width} height={height - street} fill={ROAD}/>
        {hours.map((_, i) => {
          const from = i ? at.x(i) - cell / 2 : 0, to = i < last ? at.x(i) + cell / 2 : width;
          return <Rect key={i} x={from} y={street} width={to - from} height={strip} fill={light(i).sky} stroke={COAL} strokeWidth={1.4}/>;
        })}
      </Sheet>
      <Fade on={shown.outcome}><Sheet at={at}><Outcome at={at} hours={hours} until={until}/></Sheet></Fade>
      {!bare && <Sheet at={at}><Mark at={at} hours={hours} moment={moment} light={light} paint={paint}/></Sheet>}
    </View>
  );
});

const Iron: ComponentType<{ at: Frame; drawn: Street }> = memo(({ at, drawn }) => <Sheet at={at}><Shapes shapes={drawn.iron}/></Sheet>);

