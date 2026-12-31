// A day as a window: its shade is pulled down as far as the forecast missed. The same window stands on a letter, seven times on each
// floor of a month's house, and 365 times on the street of a year.
import { memo } from 'react';
import { StyleSheet, View } from 'react-native';
import Svg, { G, Path } from 'react-native-svg';

import type { DayKind, Line } from '../api';
import { PAINTS, rect } from '../street/plan';
import { COAL, PAPER, useRoom, YELLOW } from '../theme';
import { T } from './basics';

// Megawatts at which the shade comes down one step. Fixed on 28 December 2026, before the 2027 test began.
export const STEPS = [100, 200, 300, 400];
const SHUT = [0.1, 0.3, 0.5, 0.7, 1], SHADES = ['#727390', '#5c5b7e', '#46456a', '#312f54', '#1f1d3b'];
const BOARD = '#a3937c';
const LIGHT = ['#ffc571', '#ffd08a', '#ffdfa9', '#fff0cf'], LAMP = '#ffc56b'; // a lamp behind the shade: apricot, because yellow is Gridcast's forecast
const GLOW = [0.46, 0.34, 0.21]; // its rings of light, as shares of the glass
const stepOf = (miss: number) => STEPS.filter((limit) => miss >= limit).length;

/** How a window looks: `off` is a day of another kind than the chosen one, and `ahead` one that has not come yet. */
export type Look = { state: Line['state'] | 'off' | 'ahead'; miss?: number };
export const lookOf = ({ state, score }: Line, off = false): Look => ({ state: off ? 'off' : state, miss: score?.gridcast });

type Drawn = { d: string; fill?: string; edge?: number; line?: number; paint?: string; clear?: number };

/** The outlines of one window, whose glass is this large. */
function outlines(x: number, y: number, w: number, h: number, { state, miss = 0 }: Look): Drawn[] {
  const big = w > 15, trim = big ? 2.5 : 1, edge = big ? 1.4 : 0;
  if (state === 'off') return [{ d: rect(x, y, w, h), fill: COAL, clear: 0.34 }];
  if (state === 'ahead') return [{ d: rect(x + 0.5, y + 0.5, w - 1, h - 1), line: 1, paint: PAPER, clear: 0.5 }];
  const frame: Drawn = { d: rect(x - trim, y - trim, w + 2 * trim, h + 2 * trim), fill: PAPER, edge: big ? 1.2 : 0 };
  if (state === 'wait' || state === 'practice') return [frame, { d: rect(x, y, w, h), fill: YELLOW, edge }, { d: `M${x} ${y + h / 2}h${w}${big ? '' : `M${x + w / 2} ${y}v${h}`}`, line: big ? 2 : 1.2 }];
  if (state === 'none') return [frame, { d: rect(x, y, w, h), fill: BOARD, edge }, { d: `M${x} ${y}l${w} ${h}M${x + w} ${y}l${-w} ${h}`, line: big ? 2.2 : 1.3 }];
  const step = stepOf(miss), shut = step === 4, down = Math.max(big ? 4 : 2, Math.round(h * SHUT[step]));
  const cord = y + down - (shut ? 5 : 0);
  // The same lamp stands in every room, so its light says nothing about the day. A little of it shines through the shade in front.
  const lamp = (share: number) => `M${x + w * (0.5 - share)} ${y + h / 2}a${w * share} ${h * share} 0 1 0 ${2 * w * share} 0a${w * share} ${h * share} 0 1 0 ${-2 * w * share} 0Z`;
  const through = (share: number) => { // the part of the lamp's light above the hem
    const hem = (down - h / 2) / (h * share), half = w * share * Math.sqrt(Math.max(0, 1 - hem * hem));
    return hem >= 1 ? lamp(share) : hem <= -1 ? '' : `M${x + w / 2 - half} ${y + down}A${w * share} ${h * share} 0 ${hem > 0 ? 1 : 0} 1 ${x + w / 2 + half} ${y + down}Z`;
  };
  return [
    frame, { d: rect(x, y, w, h), fill: LIGHT[big ? 0 : 2], edge },
    ...(big ? GLOW.map((share, i) => ({ d: lamp(share), fill: LIGHT[i + 1] })) : []),
    ...(big && !shut ? [{ d: `M${x} ${y + h / 2}h${w}`, line: 1.4, paint: '#b98a4c' }] : []), // the bar of the sash, quiet, so that nobody takes it for a shade
    { d: rect(x, y, w, down), fill: SHADES[step] },
    ...(big ? GLOW.map((share) => ({ d: through(share), fill: LAMP, clear: 0.13 })) : []),
    ...(big ? [{ d: rect(x, y, w, down), line: edge }] : []),
    ...(w > 30 ? [...(shut ? [{ d: `M${x} ${cord}h${w}`, line: 1.4, paint: PAPER }] : []), { d: `M${x + w / 2 - 2.6} ${cord + (shut ? 0 : 2.4)}a2.6 2.6 0 1 0 5.2 0a2.6 2.6 0 1 0 -5.2 0Z`, fill: PAPER, edge: 1.1 }] : []),
  ];
}

export type Place = { x: number; y: number; w: number; h: number; look: Look };

/** The light that the lit windows throw on the wall around them. It goes under everything that stands on the wall. */
export const Glow = memo(({ all }: { all: Place[] }) => {
  const lit = all.filter(({ look }) => look.state === 'scored');
  return <>{(lit[0]?.w > 15 ? [12, 9.5, 7, 4.5] : [4, 2.5]).map((far) => (
    <Path key={far} d={lit.map(({ x, y, w, h }) => { const r = far * 0.9, across = w + 2 * (far - r), along = h + 2 * (far - r); return `M${x - far + r} ${y - far}h${across}a${r} ${r} 0 0 1 ${r} ${r}v${along}a${r} ${r} 0 0 1 ${-r} ${r}h${-across}a${r} ${r} 0 0 1 ${-r} ${-r}v${-along}a${r} ${r} 0 0 1 ${r} ${-r}Z`; }).join('')} fill={LAMP} opacity={0.17}/>
  ))}</>;
});
Glow.displayName = 'Glow';

/** Many windows with few outlines: what looks the same in all of them is drawn at once, layer by layer. */
export const Panes = memo(({ all }: { all: Place[] }) => {
  const layers: Map<string, Drawn>[] = [];
  for (const { x, y, w, h, look } of all) {
    outlines(x, y, w, h, look).forEach((one, i) => {
      const layer = (layers[i] ??= new Map()), { d, ...pen } = one, key = JSON.stringify(pen), same = layer.get(key);
      if (same) same.d += d;
      else layer.set(key, one);
    });
  }
  return (
    <>
      {layers.flatMap((layer, i) => [...layer].map(([key, { d, fill, edge, line, paint = COAL, clear }]) => (
        <Path key={i + key} d={d} fill={fill ?? 'none'} opacity={clear} stroke={line ? paint : edge ? COAL : undefined} strokeWidth={line ?? edge} strokeLinejoin="round"/>
      )))}
    </>
  );
});
Panes.displayName = 'Panes';

/** One window by itself. */
export const Window = ({ w, h, look }: { w: number; h: number; look: Look }) => (
  <Svg width={w + 8} height={h + 8} aria-hidden><Panes all={[{ x: 4, y: 4, w, h, look }]}/></Svg>
);

// The kinds of day -----------------------------------------------------------------------------------------------------------

const round = (x: number) => Math.round(x * 10) / 10;
const RAYS = Array.from({ length: 16 }, (_, i) => { const r = i % 2 ? 6.6 : 11.4, turn = (i * Math.PI) / 8; return `${round(12 + r * Math.sin(turn))} ${round(12 - r * Math.cos(turn))}`; }).join('L');
const ARM = 'M12 1.5V22.5M8.6 3.2L12 6.6L15.4 3.2M8.6 20.8L12 17.4L15.4 20.8';
export type Wish = 'all' | 'worst' | DayKind;
export type Marked = Wish | 'normal'; // How it works also has normal days

/** The drawn mark of a kind, on a square of 24. */
export function Drawing({ of }: { of: Marked }) {
  const line = { fill: 'none', stroke: COAL, strokeLinecap: 'round', strokeLinejoin: 'round' } as const, edge = { stroke: COAL, strokeWidth: 1.6, strokeLinejoin: 'round' } as const;
  switch (of) {
    case 'all': return <Path d={[[2, 1], [13, 1], [2, 13], [13, 13]].map(([x, y]) => rect(x, y, 9, 10)).join('')} fill={LIGHT[1]} {...edge}/>;
    case 'normal': return <><Path d="M9 1.8a5.4 5.4 0 1 0 0.01 0Z" fill={PAINTS.amber} {...edge}/><Path d="M7 21.4a4.4 4.4 0 0 1 -0.4 -8.8a5.8 5.8 0 0 1 11 -1.2a5 5 0 0 1 0.4 10Z" fill={PAPER} {...edge}/></>;
    case 'worst': return <><Path d={rect(4, 1.5, 16, 21)} fill={SHADES[4]} {...edge}/><Path d="M4 18.5H20" {...line} stroke={PAPER} strokeWidth={1.6}/><Path d="M10 18.5a2 2 0 1 0 4 0a2 2 0 1 0 -4 0Z" fill={PAPER}/></>;
    case 'stormy': return <><Path d="M12 4V1.6M12 12V19.4a2.5 2.5 0 0 0 5 0" {...line} strokeWidth={2}/><Path d="M1.6 13.4A10.4 10.4 0 0 1 22.4 13.4Q19.8 10.6 17.2 13.4Q14.6 10.6 12 13.4Q9.4 10.6 6.8 13.4Q4.2 10.6 1.6 13.4Z" fill={PAINTS.steel} {...edge}/></>;
    case 'hot': return <Path d={`M${RAYS}Z`} fill={PAINTS.amber} {...edge}/>;
    case 'freezing': return <><Path d="M9 13.4V4.4a3 3 0 0 1 6 0V13.4a5.2 5.2 0 1 1 -6 0Z" fill={PAPER} {...edge}/><Path d="M12 14V17.6M9.9 17.6a2.1 2.1 0 1 0 4.2 0a2.1 2.1 0 1 0 -4.2 0" {...line} strokeWidth={2.4} stroke="#2f6f9f"/><Path d="M18.6 4.6H22M18.6 8.4H21M18.6 12.2H22" {...line} strokeWidth={1.6}/></>;
    case 'snowy': return <>{[0, 60, 120].map((turn) => <G key={turn} transform={`rotate(${turn} 12 12)`}><Path d={ARM} {...line} strokeWidth={2.1}/></G>)}</>;
    case 'surge': return <><Path d="M2 20.6H8.4L14 9.6" {...line} strokeWidth={3.2}/><Path d="M18.6 1.6L20.4 12.4L10 7.4Z" fill={COAL} {...edge} strokeWidth={1}/></>;
    case 'drop': return <><Path d="M2 3.4H8.4L14 14.4" {...line} strokeWidth={3.2}/><Path d="M18.6 22.4L20.4 11.6L10 16.6Z" fill={COAL} {...edge} strokeWidth={1}/></>;
  }
}
export const Mark = ({ of, size }: { of: Marked; size: number }) => <Svg width={size} height={size} viewBox="0 0 24 24" aria-hidden><Drawing of={of}/></Svg>;

/** On a button, before days, after a number of them, and the rule. The rules stand in ../api/kinds.py. */
export const KINDS: Record<DayKind, { name: string; short: string; days: string; day: string; rule: string }> = {
  stormy: { name: 'Stormy', short: 'Stormy', days: 'stormy days', day: 'stormy day', rule: 'A stormy day has at least half an inch of rain, no measurable snow, and stays below 90°F.' },
  hot: { name: 'Hot', short: 'Hot', days: 'hot days', day: 'hot day', rule: 'A hot day reaches 90°F in Central Park.' },
  freezing: { name: 'Freezing', short: 'Freezing', days: 'freezing days', day: 'freezing day', rule: 'A freezing day never gets above 32°F in Central Park.' },
  snowy: { name: 'Snowy', short: 'Snowy', days: 'snowy days', day: 'snowy day', rule: 'A snowy day has at least a tenth of an inch of snow.' },
  surge: { name: 'Sudden surge', short: 'Surge', days: 'days with a sudden surge', day: 'day with a sudden surge', rule: 'On these days the busiest hour was at least 10% higher than on the day before and on the last workday (for a weekend or holiday, the last day off).' },
  drop: { name: 'Sudden drop', short: 'Drop', days: 'days with a sudden drop', day: 'day with a sudden drop', rule: 'On these days the busiest hour was at least 10% lower than on the day before and on the last workday (for a weekend or holiday, the last day off).' },
};

/** A day in words, for a screen reader. */
export function told({ title, kinds, state, score, trial, why }: Line) {
  const kind = kinds.map((each) => `${KINDS[each].name}. `).join('');
  const far = score ?? trial;
  return `${title}. ${kind}${trial ? `${why} ` : ''}${far ? `Gridcast ${far.gridcast} megawatts off, simple rule ${far.simple_rule}, grid operator ${far.operator}` : why ?? (state === 'wait' ? 'No score yet.' : 'No score.')}`;
}

/** "5 PM", "Dec 27" and "rain 0.23 in" stay on one line. */
export const whole = (text: string) => text.replace(/ (?=[AP]M|MW)/g, '\u00a0').replace(/\b([A-Z][a-z]{2}) (?=\d)/g, '$1\u00a0').replace(/(rain|snow) ([\d.]+) in/, '$1\u00a0$2\u00a0in');

/** What the windows mean, on the dark strip below a street or a house. `lines` are the days that are lit there. */
export function Legend({ lines, wide, note }: { lines: Line[]; wide: boolean; note?: string }) {
  const some = useRoom(330), w = wide ? 46 : some ? 42 : 34, h = wide ? 44 : 38, gap = some ? 18 : 14, at = (i: number) => 4 + i * (w + gap), has = (which: Line['state']) => lines.some(({ state }) => state === which);
  return (
    <View style={wide ? styles.wideLegend : styles.legend}>
      <View style={styles.told}>
        <T color={PAPER}><T kind="strong" color={PAPER}>Each window is a day.</T> The lower its shade, the further off the forecast was.</T>
        {note && <T kind="small" color={PAPER}>{note}</T>}
      </View>
      <View style={styles.scale}>
        <View role="img" aria-label="Open: off by less than 100 megawatts. Then one step for each 100. Shut: 400 or more">
          <Svg width={at(5) + 24} height={h + 10} aria-hidden>
            <Panes all={[50, 150, 250, 350, 450].map((miss, i) => ({ x: at(i), y: 4, w, h, look: { state: 'scored', miss } }))}/>
            <Path d={STEPS.map((_, i) => `M${at(i + 1) - gap / 2} 4v${h + 4}`).join('')} stroke={PAPER} strokeWidth={1.6}/>
          </Svg>
          <View aria-hidden style={styles.limits}>
            {STEPS.map((limit, i) => <T key={limit} kind="small" color={PAPER} style={[styles.limit, { left: at(i + 1) - gap / 2 - 40 }]}>{limit}</T>)}
            <T kind="small" color={PAPER} style={[styles.limit, { left: at(4) - gap / 2 - 5 }]}>MW</T>
          </View>
        </View>
        <View style={styles.states}>
          {has('practice') && <State look={{ state: 'practice' }}>Practice day</State>}
          {has('wait') && <State look={{ state: 'wait' }}>Forecast saved, no score yet</State>}
          {has('none') && <State look={{ state: 'none' }}>No score</State>}
        </View>
      </View>
    </View>
  );
}

const State = ({ look, children }: { look: Look; children: string }) => (
  <View style={styles.state}><Window w={24} h={36} look={look}/><T kind="small" color={PAPER} style={styles.words}>{children}</T></View>
);

const styles = StyleSheet.create({
  legend: { gap: 10 },
  wideLegend: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', gap: 48 },
  told: { gap: 4, flexShrink: 1 },
  scale: { flexDirection: 'row', flexWrap: 'wrap', columnGap: 48, rowGap: 14 },
  limits: { height: 22 },
  limit: { position: 'absolute', width: 80, textAlign: 'center' },
  states: { flexDirection: 'row', flexWrap: 'wrap', columnGap: 28, rowGap: 8 },
  state: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  words: { maxWidth: 120 },
});
