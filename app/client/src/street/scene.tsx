// The picture behind the forecast: the sky, the street with its lit windows, and the chart that floats above them.
import { type ComponentType, memo, type ReactNode, useEffect, useMemo, useRef } from 'react';
import { Animated, Easing, Platform, StyleSheet, View } from 'react-native';
import Svg, { Circle, Line, Path, Rect } from 'react-native-svg';

import type { Hour } from '../api';
import { COAL, PALE, PAPER, RED, ROAD, TEAL, YELLOW } from '../theme';
import { type Light, lit, type Skies } from './light';
import { between, type Moment, useMoment } from './moment';
import { build, dice, NARROW, PAINTS, placeSign, type Plan, rect, type Shape, type Street, WIDE, type Window } from './plan';

/** Where everything is on this screen. The street is zero on the scale, so twice as high is twice as much electricity. */
export type Frame = {
  width: number; height: number; street: number; top: number; plan: Plan; narrow: boolean; sy: number; strip: number; cell: number;
  sign: { x: number; y: number; w: number; h: number }; x: (hour: number) => number; y: (mw: number) => number; hourAt: (x: number) => number;
};
const EDGE = 24; // the first and the last hour stay this far from the edge, so that a thumb can reach them

export function frame(width: number, height: number, top: number, hours: number, narrow: boolean, below: number): Frame {
  const plan = width <= 620 ? NARROW : WIDE, street = height - below, perMegawatt = (street - top) / 10000, sy = (perMegawatt * 1000) / plan.rise;
  const margin = Math.max(0, (EDGE - width / hours / 2) / (1 - 1 / hours)), cell = (width - 2 * margin) / hours;
  return {
    width, height, street, top, narrow, plan, sy, cell, strip: narrow ? 16 : 18, sign: placeSign(plan, width, street, sy),
    x: (hour) => margin + (hour + 0.5) * cell,
    y: (mw) => street - mw * perMegawatt,
    hourAt: (x) => Math.max(0, Math.min((x - margin) / cell - 0.5, hours - 1)),
  };
}

/** One sheet of the picture. The sheets lie on top of each other, so a change redraws only one of them. */
function Sheet({ at: { width, height }, children }: { at: Frame; children: ReactNode }) {
  return <Svg width="100%" height="100%" viewBox={`0 0 ${width} ${height}`} preserveAspectRatio="none" style={StyleSheet.absoluteFill}>{children}</Svg>;
}

const Shapes = memo(({ shapes, light }: { shapes: Shape[]; light?: Light }) => (
  <>
    {shapes.map(({ d, fill, edge, line, paint = 'line' }, i) => fill
      ? <Path key={i} d={d} fill={light && fill !== 'lamp' ? lit(PAINTS[fill], light) : PAINTS[fill]} stroke={edge ? PAINTS.line : undefined} strokeWidth={1.3}/>
      : <Path key={i} d={d} fill="none" stroke={light && paint !== 'line' ? lit(PAINTS[paint], light) : PAINTS[paint]} strokeWidth={line}/>)}
  </>
));

type Drawn = { at: Frame; drawn: Street; light: Light };

/** Everything behind the windows. */
const Behind = memo(({ at, drawn, light }: Drawn) => {
  const { width, height, street, top, narrow, sign } = at;
  return (
    <Sheet at={at}>
      <Rect width={width} height={height} fill={light.sky}/>
      <Rect y={sign.y} width={width} height={street - sign.y} fill={light.low}/>
      {light.clouds && <Path d={clouds(width, top * 1.02, 5, narrow)} fill={light.clouds[0]}/>}
      {light.clouds && <Path d={clouds(width, top * 0.62, 11, narrow)} fill={light.clouds[1]}/>}
      {[10000, 8000, 6000].map((mw) => <Line key={mw} x1={mw > 6000 && !narrow ? width * 0.36 : 0} x2={width} y1={at.y(mw)} y2={at.y(mw)} stroke={light.ink} opacity={0.55}/>)}
      <Path d={drawn.far} fill={light.far}/>
      <Shapes shapes={drawn.walls} light={light}/>
    </Sheet>
  );
});

/** What hangs on the walls or stands before them. */
const Before = memo(({ at, drawn, light, summer, green }: Drawn & { summer: boolean; green: boolean }) => (
  <Sheet at={at}>
    {summer && <Shapes shapes={drawn.coolers} light={light}/>}
    <Shapes shapes={drawn.trunks} light={light}/>
    {green && <Shapes shapes={drawn.leaves} light={light}/>}
  </Sheet>
));

/** The light glides from hour to hour: one copy of the sheet shows the even hours, the one above it the odd ones. */
function Glide({ moment, last, light, children }: { moment: Moment; last: number; light: (hour: number) => Light; children: (light: Light) => ReactNode }) {
  const whole = (at: number) => Math.max(0, Math.min(Math.floor(at), last));
  const even = useMoment(moment, (at) => { const hour = whole(at); return hour % 2 ? Math.min(hour + 1, last) : hour; });
  const odd = useMoment(moment, (at) => { const hour = whole(at); return hour % 2 ? hour : Math.min(hour + 1, last); });
  const share = useMoment(moment, (at) => { const hour = whole(at), part = Math.max(0, Math.min(1, at - hour)); return hour % 2 ? 1 - part : part; });
  return (
    <>
      {children(light(even))}
      <View style={[StyleSheet.absoluteFill, { opacity: share }, Platform.OS === 'web' && ({ willChange: 'opacity' } as object)]}>{children(light(odd))}</View>
    </>
  );
}

const panes = (windows: Window[]) => windows.map(({ x, y, w, h }) => rect(x, y, w, h)).join('');

/** Lit windows are electricity in use. Once the day has happened, the difference to the forecast shows too. */
const Windows = memo(({ windows, forecast, used, glass }: { windows: Window[]; forecast: number; used: number; glass: string }) => {
  const both = Math.min(forecast, used), most = Math.max(forecast, used);
  return (
    <>
      <Path d={panes(windows.slice(most))} fill={glass} stroke={PAINTS.line} strokeWidth={1.2}/>
      <Path d={panes(windows.slice(0, both))} fill={YELLOW} stroke={PAINTS.line} strokeWidth={1.2}/>
      {used < forecast && <Path d={panes(windows.slice(used, forecast))} fill={glass} stroke={YELLOW} strokeWidth={2.6}/>}
      {used > forecast && <Path d={panes(windows.slice(forecast, used))} fill={RED} stroke="#ffffff" strokeWidth={1.6}/>}
    </>
  );
});

function LitWindows({ at, drawn, hours, moment, happened, light }: { at: Frame; drawn: Street; hours: Hour[]; moment: Moment; happened: boolean; light: (hour: number) => Light }) {
  const count = (level: 'q50' | 'outcome') => (now: number) => Math.round(between(hours.map((hour) => hour[level] ?? 0), now) / at.plan.unit);
  const forecast = useMoment(moment, count('q50')), used = useMoment(moment, count(happened ? 'outcome' : 'q50'));
  const glass = useMoment(moment, (now) => lit(PAINTS.glass, light(near(now, hours))));
  return <Sheet at={at}><Windows windows={drawn.windows} forecast={forecast} used={used} glass={glass}/></Sheet>;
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

/** Rain or snow. It falls for a few seconds and then hangs still, so that nothing keeps moving beside the text. */
const Falling = memo(({ at, kind, still }: { at: Frame; kind: 'rain' | 'snow'; still: boolean }) => {
  const { width, street, narrow, top } = at, rain = kind === 'rain', drift = rain ? -72 : -24, high = narrow ? top : top * 0.75;
  const fall = useRef(new Animated.Value(0)).current;
  useEffect(() => {
    if (still) return undefined;
    const falling = Animated.loop(Animated.timing(fall, { toValue: 1, duration: rain ? 800 : 4200, easing: Easing.linear, useNativeDriver: Platform.OS !== 'web' }), { iterations: rain ? 5 : 1 });
    falling.start();
    return () => falling.stop();
  }, [fall, still, rain]);
  const d = useMemo(() => {
    const roll = dice(3), tile = 240;
    let drops = '';
    for (let i = 0; i < ((width + 300) * tile) / (narrow ? 3600 : 4600); i++) {
      const x = roll() * (width + 300), y = roll() * tile, long = 0.5 + roll() * 0.6;
      const drop = rain ? `l${(-9 * long).toFixed(1)} ${(30 * long).toFixed(1)}` : 'l.1 0';
      for (let j = -1; j * tile < street; j++) drops += `M${(x + drift * j).toFixed(0)} ${(y + tile * j).toFixed(0)}${drop}`;
    }
    return drops;
  }, [width, street, narrow, rain, drift]);
  return (
    <View style={[styles.falling, { top: high, height: street - high }]}>
      <Animated.View style={[StyleSheet.absoluteFill, { transform: [{ translateX: fall.interpolate({ inputRange: [0, 1], outputRange: [0, drift] }) }, { translateY: fall.interpolate({ inputRange: [0, 1], outputRange: [0, 240] }) }] }]}>
        <Svg width={width} height={street} viewBox={`0 0 ${width} ${street}`} style={styles.free}><Path d={d} stroke={rain ? '#dfe9e4' : '#ffffff'} strokeWidth={rain ? 1.3 : narrow ? 4 : 5} strokeLinecap="round"/></Svg>
      </Animated.View>
    </View>
  );
});

function Fall({ at, moment, last, light, still }: { at: Frame; moment: Moment; last: number; light: (hour: number) => Light; still: boolean }) {
  const falls = (now: number, side: 0 | 1) => light(Math.max(0, Math.min(Math.floor(now) + side, last))).falls;
  const kind = useMoment(moment, (now) => falls(now, 0) ?? (now % 1 ? falls(now, 1) : undefined) ?? '');
  const share = useMoment(moment, (now) => { const part = now - Math.floor(now); return (falls(now, 0) ? 1 - part : 0) + (falls(now, 1) ? part : 0); });
  return kind ? <View style={[StyleSheet.absoluteFill, { opacity: share }]}><Falling key={kind} at={at} kind={kind} still={still}/></View> : null;
}

type Level = 'q05' | 'q25' | 'q50' | 'q75' | 'q95' | 'baseline' | 'outcome';
const points = (at: Frame, hours: Hour[], level: Level) => hours.map((hour, i) => `${at.x(i).toFixed(1)} ${at.y(hour[level] ?? 0).toFixed(1)}`);
const line = (at: Frame, hours: Hour[], level: Level) => `M${points(at, hours, level).join('L')}`;
const band = (at: Frame, hours: Hour[], low: Level, high: Level) => `M${[...points(at, hours, high), ...points(at, hours, low).reverse()].join('L')}Z`;

const Forecast = memo(({ at, hours, operator }: { at: Frame; hours: Hour[]; operator: boolean }) => {
  const { narrow } = at, dashes = narrow ? '7 6' : '11 9';
  return (
    <>
      <Path d={band(at, hours, 'q05', 'q95')} fill={PALE} stroke={COAL} strokeWidth={1.6} strokeLinejoin="round"/>
      <Path d={band(at, hours, 'q25', 'q75')} fill={YELLOW}/>
      <Path d={line(at, hours, 'q50')} fill="none" stroke={COAL} strokeWidth={narrow ? 2.6 : 3.4} strokeLinejoin="round" strokeLinecap="round"/>
      {operator && <Path d={line(at, hours, 'baseline')} fill="none" stroke="#ffffff" strokeWidth={narrow ? 5 : 7} strokeDasharray={dashes}/>}
      {operator && <Path d={line(at, hours, 'baseline')} fill="none" stroke={TEAL} strokeWidth={narrow ? 3 : 4} strokeDasharray={dashes}/>}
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
      <Path d={d} fill="none" stroke="#ffffff" strokeWidth={narrow ? 6.5 : 8} strokeLinejoin="round" strokeLinecap="round"/>
      <Path d={d} fill="none" stroke={RED} strokeWidth={narrow ? 3 : 4} strokeLinejoin="round" strokeLinecap="round"/>
      {hours.slice(0, whole + 1).map((hour, i) => hour.outside
        ? <Circle key={i} cx={x(i)} cy={y(real[i])} r={narrow ? 5 : 7.5} fill="#ffffff" stroke={RED} strokeWidth={narrow ? 2.6 : 3.6}/>
        : <Circle key={i} cx={x(i)} cy={y(real[i])} r={narrow ? 2.4 : 4} fill={RED} stroke="#ffffff" strokeWidth={1.2}/>)}
    </>
  );
}

/** Which hour is this moment closest to? */
export const near = (at: number, hours: unknown[]) => Math.max(0, Math.min(Math.round(at), hours.length - 1));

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
function Mark(marked: Marked) {
  const { x, y, light: { sky } } = useMark(marked), { cell, street, strip, narrow } = marked.at;
  return (
    <>
      <Circle cx={x} cy={y} r={narrow ? 8.5 : 11} fill="#ffffff"/>
      <Circle cx={x} cy={y} r={narrow ? 6 : 8} fill={YELLOW} stroke={COAL} strokeWidth={narrow ? 2.4 : 3}/>
      <Rect x={x - cell / 2 - 1} y={street - 3} width={cell + 2} height={strip + 6} fill={sky} stroke={PAPER} strokeWidth={3}/>
    </>
  );
}

export type Shown = { outcome: boolean; operator: boolean };

export const Scene = memo(({ at, hours, skies, lights, moment, shown, until, still, sign, here }: {
  at: Frame; hours: Hour[]; skies: Skies; lights: Light[]; moment: Moment; shown: Shown; still: boolean; sign: boolean; here: boolean;
  until: Moment; // how far the day has run, when the reader asks what happened
}) => {
  const { width, height, street, plan, sy, cell, strip } = at, last = hours.length - 1;
  const drawn: Street = useMemo(() => build(plan, width, street, sy), [plan, width, street, sy]);
  const summer = skies.sunset > 18 && skies.sunrise < 7, green = skies.sunrise < 7 && skies.sunset > 16;
  const light = (hour: number) => lights[Math.min(hour, last)];
  return (
    <View style={StyleSheet.absoluteFill} pointerEvents="none" aria-hidden>
      <Glide moment={moment} last={last} light={light}>{(now) => <Behind at={at} drawn={drawn} light={now}/>}</Glide>
      <LitWindows at={at} drawn={drawn} hours={hours} moment={moment} happened={shown.outcome} light={light}/>
      <Iron at={at} drawn={drawn}/>
      <Glide moment={moment} last={last} light={light}>{(now) => <Before at={at} drawn={drawn} light={now} summer={summer} green={green}/>}</Glide>
      {here && <Fall at={at} moment={moment} last={last} light={light} still={still}/>}
      <Sheet at={at}><Plumb at={at} hours={hours} moment={moment} light={light}/></Sheet>
      <Sheet at={at}>
        {sign && <Path d={rect(at.sign.x, at.sign.y, at.sign.w, at.sign.h)} fill={PAINTS.board} stroke={COAL} strokeWidth={2}/>}
        {sign && <Path d={rect(at.sign.x, at.sign.y, at.sign.w, 5) + rect(at.sign.x, at.sign.y + at.sign.h - 5, at.sign.w, 5)} fill={PAINTS.steel} stroke={COAL} strokeWidth={1.3}/>}
        <Forecast at={at} hours={hours} operator={shown.operator}/>
        <Rect y={street} width={width} height={height - street} fill={ROAD}/>
        {hours.map((_, i) => {
          const from = i ? at.x(i) - cell / 2 : 0, to = i < last ? at.x(i) + cell / 2 : width;
          return <Rect key={i} x={from} y={street} width={to - from} height={strip} fill={light(i).sky} stroke={COAL} strokeWidth={1.4}/>;
        })}
      </Sheet>
      {shown.outcome && <Sheet at={at}><Outcome at={at} hours={hours} until={until}/></Sheet>}
      <Sheet at={at}><Mark at={at} hours={hours} moment={moment} light={light}/></Sheet>
    </View>
  );
});

const Iron: ComponentType<{ at: Frame; drawn: Street }> = memo(({ at, drawn }) => <Sheet at={at}><Shapes shapes={drawn.iron}/></Sheet>);

const styles = StyleSheet.create({
  falling: { position: 'absolute', left: 0, right: 0, overflow: 'hidden' },
  free: { overflow: 'visible' },
});
