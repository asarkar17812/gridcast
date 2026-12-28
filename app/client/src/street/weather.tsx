// What moves in the picture by itself: people, rain, lightning, snow, falling leaves and blossom, hot air, and the water of an
// open hydrant. A browser moves all of it without any script, and the reader can stop it.
import { type ReactNode, useEffect, useMemo, useRef } from 'react';
import { Animated, Easing, Platform, Pressable, StyleSheet, View, type ViewStyle } from 'react-native';
import Svg, { Circle, Path } from 'react-native-svg';

import { COAL } from '../theme';
import { Fade } from './fade';
import { brightness, type Light } from './light';
import { letRun, type Moment, useMoment, useRuns } from './moment';
import { dice, PAINTS } from './plan';
import type { Frame } from './scene';

const TILE = 240; // whatever falls repeats itself after this many points
type Stop = [at: number, change: { x?: number; y?: number; opacity?: number; along?: number }]; // `along` is a share of the way that somebody goes
const WAYS = { // how long one round takes, in milliseconds, and where it leads
  rain: [760, [[0, {}], [1, { x: -72, y: TILE }]]],
  snow: [6400, [[0, {}], [1, { x: -24, y: TILE }]]],
  leaves: [7600, [[0, {}], [1, { x: -110, y: TILE }]]],
  bolt: [17000, [[0, { opacity: 0 }], [0.002, { opacity: 1 }], [0.007, { opacity: 0.2 }], [0.012, { opacity: 0.9 }], [0.03, { opacity: 0 }], [1, { opacity: 0 }]]],
  first: [420, [[0, { opacity: 1 }], [0.499, { opacity: 1 }], [0.5, { opacity: 0 }], [0.999, { opacity: 0 }], [1, { opacity: 1 }]]], // two drawings that take turns
  second: [420, [[0, { opacity: 0 }], [0.499, { opacity: 0 }], [0.5, { opacity: 1 }], [0.999, { opacity: 1 }], [1, { opacity: 0 }]]],
  east: [40000, [[0, { along: 0 }], [1, { along: 1 }]]],
  west: [40000, [[0, { along: 1 }], [1, { along: 0 }]]],
  sneak: [13000, [[0, { along: 0 }], [0.3, { along: 0 }], [0.36, { along: 0.42 }], [0.56, { along: 0.42 }], [0.66, { along: 1 }], [0.67, { along: 1, opacity: 0 }], [1, { along: 0, opacity: 0 }]]],
  heat: [3600, [[0, { opacity: 0, y: 8 }], [0.4, { opacity: 0.75, y: 0 }], [0.8, { opacity: 0, y: -10 }], [1, { opacity: 0, y: -10 }]]],
  haze: [4700, [[0, { opacity: 0, y: 8 }], [0.3, { opacity: 0, y: 8 }], [0.65, { opacity: 0.75, y: 0 }], [1, { opacity: 0, y: -10 }]]],
} as const satisfies Record<string, readonly [number, readonly Stop[]]>;
type Way = keyof typeof WAYS;

/** The same ways for the website's style sheet: see app/+html.tsx. */
export const keyframes = Object.entries(WAYS).map(([name, [, stops]]) => `@keyframes ${name}{${(stops as readonly Stop[]).map(([at, { x = 0, y = 0, along, opacity = 1 }]) => (
  `${at * 100}%{transform:translate(${along === undefined ? `${x}px` : `${along * 100}%`},${y}px);opacity:${opacity}}`)).join('')}}`).join('');

/** Stops the street, or lets it go on. */
export function Pause({ color }: { color: string }) {
  const runs = useRuns();
  return (
    <Pressable role="button" aria-label={runs ? 'Pause the street animation' : 'Play the street animation'} style={styles.pause} onPress={() => letRun(!runs)}>
      <Svg width={34} height={34} viewBox="0 0 34 34" aria-hidden><Circle cx={17} cy={17} r={15.5} fill="none" stroke={color} strokeWidth={1.8}/><Path d={runs ? 'M11 10h4v14h-4ZM19 10h4v14h-4Z' : 'M13 9.5L25 17L13 24.5Z'} fill={color}/></Svg>
    </Pressable>
  );
}

/** Repeats one way for as long as it is wanted. */
export function Loop({ way, lasts, after = 0, far = 0, style, children }: {
  way: Way; children: ReactNode; style?: ViewStyle;
  lasts?: number; // milliseconds for one round, if not the usual ones
  after?: number; // the share of the round that has passed at first
  far?: number; // how long the way is, in points. On the website this view is as wide
}) {
  const runs = useRuns(), [usual, stops] = WAYS[way] as readonly [number, readonly Stop[]], duration = Math.round(lasts ?? usual);
  const part = useRef(new Animated.Value(0)).current;
  useEffect(() => {
    if (Platform.OS === 'web' || !runs) return undefined;
    const going = Animated.loop(Animated.timing(part, { toValue: 1, duration, easing: Easing.linear, useNativeDriver: true }));
    going.start();
    return () => going.stop();
  }, [part, runs, duration]);
  if (Platform.OS === 'web') return <View style={[StyleSheet.absoluteFill, { animation: `${way} ${duration}ms linear ${-Math.round(after * duration)}ms infinite`, animationPlayState: runs ? 'running' : 'paused' } as object, style]}>{children}</View>;
  // The round begins somewhere within it: up to there it runs from that point on, and then from the start.
  const now = part.interpolate(after ? { inputRange: [0, 1 - after, 1 - after + 1e-6, 1], outputRange: [after, 1, 0, after] } : { inputRange: [0, 1], outputRange: [0, 1] });
  const follow = (value: (change: Stop[1]) => number) => now.interpolate({ inputRange: stops.map(([at]) => at), outputRange: stops.map(([, change]) => value(change)) });
  return (
    <Animated.View style={[StyleSheet.absoluteFill, { opacity: follow(({ opacity = 1 }) => opacity), transform: [{ translateX: follow(({ x = 0, along = 0 }) => x + along * far) }, { translateY: follow(({ y = 0 }) => y) }] }, style]}>
      {children}
    </Animated.View>
  );
}

/** Drops, flakes, leaves or petals between two heights of the picture, from one edge to the other. */
function Falling({ at: { width }, way, from, to, apart, paint, thick, shape, soft = 0 }: {
  at: Frame; way: 'rain' | 'snow' | 'leaves'; from: number; to: number; paint: string; shape: (roll: () => number) => string;
  apart: number; // each has about this many square points for itself
  thick?: number[]; // lines of these widths, or else a filled shape
  soft?: number; // over how many points they come into sight at the top
}) {
  const [, { x: drift }] = WAYS[way][1][1], high = to - from;
  const sizes = thick?.length ?? 1;
  const paths = useMemo(() => {
    const roll = dice(3), rounds = Math.ceil(high / TILE) + 1, wide = width + rounds * Math.abs(drift) + 60; // each round starts farther to the side, so the last one begins well outside
    const all = Array<string>(sizes).fill('');
    for (let i = 0; i < (wide * TILE) / apart; i++) {
      const x = roll() * wide - 30, y = roll() * TILE, one = shape(roll);
      for (let j = -1; j * TILE < high; j++) all[i % sizes] += `M${(x + drift * j).toFixed(0)} ${(y + TILE * j).toFixed(0)}${one}`;
    }
    return all;
  }, [width, high, apart, drift, shape, sizes]);
  return (
    <View style={[styles.between, { top: from, height: high }, soft > 0 && Platform.OS === 'web' && ({ maskImage: `linear-gradient(transparent, #000 ${soft}px)` } as object)]}>
      <Loop way={way}>
        <Svg width={width} height={high} viewBox={`0 0 ${width} ${high}`} style={styles.free}>
          {paths.map((d, i) => <Path key={i} d={d} fill={thick ? 'none' : paint} stroke={thick ? paint : COAL} strokeWidth={thick?.[i] ?? 0.7} strokeLinecap="round"/>)}
        </Svg>
      </Loop>
    </View>
  );
}

const drop = (roll: () => number) => { const long = 0.5 + roll() * 0.6; return `l${(-9 * long).toFixed(1)} ${(30 * long).toFixed(1)}`; };
const flake = () => 'l.1 0';
const leaf = (roll: () => number) => { const turn = roll() * 6.3, x = 5 * Math.cos(turn), y = 5 * Math.sin(turn); return `q${(x - y * 0.8).toFixed(1)} ${(y + x * 0.8).toFixed(1)} ${(2 * x).toFixed(1)} ${(2 * y).toFixed(1)}q${(-x + y * 0.8).toFixed(1)} ${(-y - x * 0.8).toFixed(1)} ${(-2 * x).toFixed(1)} ${(-2 * y).toFixed(1)}Z`; };

/** Rain and snow are grey, so that they stay behind the words: a lighter grey on a dark sky than on a pale one. */
const GREYS = { rain: { pale: '#73807f', dark: '#8d9a98' }, snow: { pale: '#87928f', dark: '#aab4b1' } };

/** Rain or snow, in the hours that have it. It fills the whole picture, down to the street. */
export function Fall({ at, moment, last, light }: { at: Frame; moment: Moment; last: number; light: (hour: number) => Light }) {
  const of = (now: number, side: 0 | 1) => light(Math.max(0, Math.min(Math.floor(now) + side, last)));
  const kind = useMoment(moment, (now) => of(now, 0).falls ?? (now % 1 ? of(now, 1).falls : undefined) ?? '');
  const share = useMoment(moment, (now) => { const part = now - Math.floor(now); return (of(now, 0).falls ? 1 - part : 0) + (of(now, 1).falls ? part : 0); });
  const bolts = useMoment(moment, (now) => !!of(now, now % 1 > 0.5 ? 1 : 0).bolts);
  const tone = useMoment(moment, (now) => (brightness(of(now, now % 1 > 0.5 ? 1 : 0).sky) > 0.195 ? 'pale' : 'dark'));
  if (!kind) return null;
  const { narrow, street } = at, soft = narrow ? 0 : 36; // on a wide screen it comes out from under the bar
  return (
    <View style={[StyleSheet.absoluteFill, { opacity: share }]}>
      {bolts && <Bolts at={at}/>}
      {kind === 'rain' ? <Falling at={at} way="rain" from={0} to={street} soft={soft} apart={narrow ? 2600 : 3200} paint={GREYS.rain[tone]} thick={[1.1, 1.6]} shape={drop}/>
        : <Falling at={at} way="snow" from={0} to={street} soft={soft} apart={narrow ? 1700 : 2200} paint={GREYS.snow[tone]} thick={narrow ? [2.4, 3.4, 4.4] : [2.8, 4, 5.4]} shape={flake}/>}
    </View>
  );
}

/** Far lightning behind the roofs, first here and then there. The two never keep the same time. */
const BOLTS = [
  { at: 0.42, slim: 0.36, lasts: 17000, after: 0.94, d: 'M0 0L-7 22L3 25L-9 50L1 53L-16 100M3 25L15 44L11 47L20 64' },
  { at: 0.7, slim: 0.15, lasts: 29000, after: 0.62, d: 'M0 0L8 26L-3 30L9 58L2 61L12 100M-3 30L-14 48L-9 51L-18 70' },
];
function Bolts({ at: { width, height, top, street, sy, plan, narrow } }: { at: Frame }) {
  const foot = street - (plan.rise * 5.4) * sy, high = foot - top;
  return BOLTS.map(({ at, slim, lasts, after, d }) => (
    <Loop key={at} way="bolt" lasts={lasts} after={after}>
      <Svg width={width} height={height} style={styles.free}>
        <Path transform={`translate(${width * (narrow ? slim : at)} ${top}) scale(${high / 100})`} d={d} fill="none" stroke="#fffbe0" strokeWidth={2.2 / (high / 100)} strokeLinejoin="round" strokeLinecap="round"/>
      </Svg>
    </Loop>
  ));
}

/** What the season lets fall from the trees. */
export function Drift({ at, paint }: { at: Frame; paint: 'blossom' | 'amber' | 'rust' }) {
  const { street, narrow } = at;
  return <Falling at={at} way="leaves" from={street - (narrow ? 150 : 190)} to={street} apart={narrow ? 9500 : 15000} paint={PAINTS[paint]} shape={leaf}/>;
}

/** By day, hot air above the roofs, and the water that cools the street. */
export function Heat({ at: { width, height }, heat, water, moment, light }: { at: Frame; heat: string[]; water?: string[]; moment: Moment; light: (hour: number) => Light }) {
  const sunny = useMoment(moment, (now) => { const { falls, moon } = light(Math.max(0, Math.round(now))); return !falls && !moon; });
  const line = (d: string, color: string, wide: number, edge?: number) => (
    <Svg width={width} height={height} style={styles.free}>
      {edge && <Path d={d} fill="none" stroke={COAL} strokeWidth={edge} strokeLinecap="round"/>}
      <Path d={d} fill="none" stroke={color} strokeWidth={wide} strokeLinecap="round"/>
    </Svg>
  );
  return (
    <Fade on={sunny}>
      <Loop way="heat">{line(heat[0], '#ffffff', 2.6)}</Loop>
      <Loop way="haze">{line(heat[1], '#ffffff', 2.6)}</Loop>
      {water && <Loop way="first">{line(water[0], PAINTS.water, 2.6, 4.6)}</Loop>}
      {water && <Loop way="second">{line(water[1], PAINTS.water, 2.6, 4.6)}</Loop>}
    </Fade>
  );
}

const styles = StyleSheet.create({
  pause: { width: 44, height: 44, alignItems: 'center', justifyContent: 'center' },
  between: { position: 'absolute', left: 0, right: 0, overflow: 'hidden' },
  free: { position: 'absolute', overflow: 'visible' },
});
