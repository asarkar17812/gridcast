// The 2027 test, day by day. As on the road below it, the red line is what happened: the closer to it, the better.
import { createContext, type ReactNode, useContext, useState } from 'react';
import { type GestureResponderEvent, Platform, StyleSheet, View } from 'react-native';
import Svg, { Circle, G, Line, Path, Rect } from 'react-native-svg';

import type { Daily as Data, DailyDay } from '../api';
import { PAINTS } from '../street/plan';
import { COAL, DRAWN, PAPER, RED, ROAD, TEAL, useColors, useMargin, useTextScale, useWide, YELLOW } from '../theme';
import { Inside, Pair, Quiet, Sub, T } from './basics';
import { Opens } from './change';
import { type Column, Table } from './table';

const WHO = [['gridcast', 'Gridcast'], ['simple_rule', 'Simple rule'], ['operator', 'Grid operator']] as const;
type Who = (typeof WHO)[number][0];
export const RULE = <T>The simple rule is the operator's forecast, corrected for its recent misses. It's made at the same time as Gridcast's, so it's the fairer comparison. The operator's own is fixed about two and a half hours earlier, with less information.</T>;

/** Which model the 2026 test was run with, once another one makes the forecasts. It follows "The test was run in December 2026, on days already past". */
export const byBackup = (official: boolean) => (official ? ", with an earlier model that is now Gridcast's backup" : '');

const Own = createContext('Gridcast');
/** Around numbers of the backup model, so that they carry its name and not that of the forecasts made now. */
export const Backups = ({ when, children }: { when: boolean; children: ReactNode }) => <Own.Provider value={when ? "Gridcast's backup" : 'Gridcast'}>{children}</Own.Provider>;
/** What the yellow one of the three is called here. */
export const useOwn = () => useContext(Own);

/** Each has a shape of its own, not only a colour. */
export function Shape({ who, r }: { who: Who; r: number }) {
  if (who === 'gridcast') return <Circle r={r} fill={YELLOW} stroke={COAL} strokeWidth={r / 3}/>;
  if (who === 'operator') return <Rect x={-r * 0.85} y={-r * 0.85} width={r * 1.7} height={r * 1.7} fill={TEAL} stroke="#ffffff" strokeWidth={r / 3.4}/>;
  return <Rect x={-r * 1.35} y={-r * 0.38} width={r * 2.7} height={r * 0.76} fill={PAPER} stroke={COAL} strokeWidth={r / 6}/>;
}

/** Which column of a chart the reader points at, or has tapped. */
export function usePick(left: number, cell: number, count: number) {
  const [at, setAt] = useState<number>();
  const choose = (from: number) => setAt(Math.max(0, Math.min(Math.floor((from - left) / cell), count - 1)));
  const touch = ({ nativeEvent }: GestureResponderEvent) => choose(nativeEvent.locationX);
  const hover = Platform.OS === 'web' ? { onPointerMove: ({ nativeEvent }: { nativeEvent: { offsetX: number } }) => choose(nativeEvent.offsetX), onPointerLeave: ({ nativeEvent }: { nativeEvent: PointerEvent }) => { if (nativeEvent.pointerType === 'mouse') setAt(undefined); } } as object : {}; // what a finger chose stays
  return [at === undefined ? undefined : Math.min(at, count - 1), { onStartShouldSetResponder: () => true, onResponderGrant: touch, onResponderMove: touch, ...hover }] as const;
}

/** How many of the newest days the chart has room for. The table has all of them. */
const newestOf = (wide: boolean) => (wide ? 30 : 14);

/** One day in words. */
function told(day: DailyDay) {
  if (!day.counts) return `${day.title} doesn't count: ${day.why}`;
  if (day.gridcast === null) return `${day.title} has no score: ${day.why ?? 'too few usable hours'}`;
  return `${day.title}: Gridcast ${day.gridcast} MW, simple rule ${day.simple_rule}, grid operator ${day.operator}`;
}

function Chart({ days }: { days: DailyDay[] }) {
  const wide = useWide(), scale = useTextScale(), many = newestOf(wide);
  const [width, setWidth] = useState(0);
  const newest = days.slice(-many);
  const top = (wide ? 44 : 64) * scale, // on a phone the words may need two lines
     height = wide ? 210 : 170, foot = 30 * scale, left = 72 * scale, right = wide ? 30 : 14;
  const most = Math.max(100, Math.ceil(Math.max(...newest.flatMap((day) => WHO.map(([who]) => day[who] ?? 0))) / 50) * 50), step = most > 400 ? 200 : most > 150 ? 100 : 50;
  const slots = Math.max(newest.length, wide ? 10 : 7), cell = (width - left - right) / slots, x = (i: number) => left + (i + 0.5) * cell, y = (mw: number) => top + height * (1 - mw / most), r = Math.max(3, Math.min(cell * 0.17, 6)), apart = Math.min(cell * 0.29, 16);
  const [at, hands] = usePick(left, cell, newest.length), chosen = newest[at ?? newest.length - 1];
  return (
    <View aria-hidden style={{ height: top + height + foot }} onLayout={({ nativeEvent }) => setWidth(nativeEvent.layout.width)} {...hands}>
      <View pointerEvents="none" style={StyleSheet.absoluteFill}>
        {width > 0 && (
          <Svg width={width} height={top + height + foot}>
            {at !== undefined && <Rect x={x(at) - cell / 2} y={top - 4} width={cell} height={height + 4} fill={PAPER} opacity={0.14}/>}
            {Array.from({ length: Math.floor(most / step) }, (_, i) => y((i + 1) * step)).map((up) => <Line key={up} x1={left} x2={width} y1={up} y2={up} stroke={PAPER} opacity={0.3} strokeWidth={1.5}/>)}
            {newest.map((day, i) => (day.gridcast === null
              ? <Path key={day.day} d={`M${x(i) - 4} ${y(0) - 18}l8 8m0 -8l-8 8`} stroke={PAPER} strokeWidth={2} opacity={0.8}/>
              : (
                <G key={day.day}>
                  {WHO.map(([who], n) => (
                    <G key={who} transform={`translate(${x(i) + (n - 1) * apart} ${y(day[who]!)})`}>
                      <Line x1={0} x2={0} y1={0} y2={y(0) - y(day[who]!)} stroke={n ? PAPER : YELLOW} opacity={n ? 0.45 : 1} strokeWidth={n ? 1.5 : 2.5}/>
                      <Shape who={who} r={r}/>
                    </G>
                  ))}
                </G>
              )))}
            <Rect x={0} y={y(0)} width={width} height={8} fill={RED} stroke="#ffffff" strokeWidth={2}/>
          </Svg>
        )}
        <T kind={wide ? 'strong' : 'smallStrong'} color={PAPER} style={[styles.told, { left: wide ? left : 14 }]}>{told(chosen)}</T>
        {Array.from({ length: Math.floor(most / step) + 1 }, (_, i) => i * step).map((mw) => (
          <T key={mw} kind="small" color={PAPER} style={[styles.scale, { top: y(mw) - (mw ? 10 : 20) * scale, width: left - 8 }]}>{mw}{mw === step * Math.floor(most / step) ? ' MW' : ''}</T>
        ))}
        {width > 0 && [0, newest.length - 1].filter((i, n) => !n || (i - 0) * cell > 90 * scale).map((i) => (
          <T key={i} kind="small" color={PAPER} style={[styles.day, { top: y(0) + 10, left: Math.min(Math.max(x(i) - 50 * scale, 4), width - 104 * scale), width: 100 * scale }]}>{newest[i].title.split(', ')[1]}</T>
        ))}
      </View>
    </View>
  );
}

const columns: Column<DailyDay & { name: string }>[] = [
  ['Day', ({ title }) => title, 1.2],
  ...WHO.map(([who, name]): Column<DailyDay & { name: string }> => [name, (day) => (day[who] === null ? (day.counts ? 'No score' : 'Not counted') : String(day[who])), 1]),
];

export function Daily({ data: { words: said, result, so_far: far, days } }: { data: Data }) {
  const wide = useWide(), colors = useColors(), many = newestOf(wide);
  const margin = useMargin();
  const [table, setTable] = useState(false);
  const without = days.filter((day) => day.gridcast === null), begun = without.length < days.length;
  const words = (
    <Inside style={styles.words}>
      <Sub>The 2027 test, day by day</Sub>
      {begun ? <Pair>{[<T key="said">{said} {result}</T>, RULE]}</Pair> : <T style={styles.line}>{said}</T>}
    </Inside>
  );
  if (!begun) return words;
  return (
    <>
      {words}
      <View style={wide && styles.row}>
        <View style={[styles.means, wide && [styles.wideMeans, { width: 360 + margin, paddingLeft: 40 + margin }], { borderColor: colors.rule }]}>
          <T kind="small">Average miss {far ? `over ${far.days} days` : 'on each day'}, in megawatts. <T kind="smallStrong">Lower is better.</T></T>
          <View style={wide ? styles.list : styles.three}>
            {WHO.map(([who, name]) => (
              <View key={who} style={[styles.mean, !wide && styles.close]}>
                <View style={[styles.chip, !wide && styles.little]}><Svg width={26} height={26} viewBox="-13 -13 26 26" aria-hidden><Shape who={who} r={7}/></Svg></View>
                <View style={wide && styles.beside}>{far && <T kind={wide ? 'sign' : 'phoneSign'} style={styles.figure}>{far[who]}</T>}<T kind={wide ? 'body' : 'small'}>{name}</T></View>
              </View>
            ))}
          </View>
          {(!far || without.length > 0 || days.length > many) && <T kind="small">{[!far && 'An average needs 10 scored days.', without.length > 0 && '× marks a day without a score.', days.length > many && `The chart shows the ${many} newest days. The averages cover every scored day.`].filter(Boolean).join(' ')}</T>}
        </View>
        <View style={[styles.road, wide && styles.wideRoad]}><Chart days={days}/></View>
      </View>
      <Inside style={styles.below}>
        <Quiet label={table ? 'Hide the table' : 'All days as a table'} aria-expanded={table} onPress={() => setTable(!table)}/>
        <Opens open={table}>
          <Table title="Average miss on each day of 2027, in megawatts. Lower is better" columns={columns} rows={days.map((day) => ({ ...day, name: day.title })).reverse()}/>
          {without.map((day) => <T key={day.day} kind="small">{told(day)}.</T>)}
        </Opens>
      </Inside>
    </>
  );
}

const styles = StyleSheet.create({
  words: { gap: 8, paddingBottom: 18 },
  line: { maxWidth: 600 },
  row: { flexDirection: 'row' },
  means: { paddingHorizontal: 16, paddingBottom: 14, gap: 8 },
  wideMeans: { borderTopWidth: 1.5, paddingTop: 14, justifyContent: 'center' },
  three: { flexDirection: 'row', flexWrap: 'wrap', columnGap: 14, rowGap: 8 },
  list: { gap: 8 },
  mean: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  beside: { flexDirection: 'row', alignItems: 'baseline', gap: 10 },
  figure: { fontVariant: ['tabular-nums'] },
  close: { gap: 6 },
  chip: { width: 34, height: 34, alignItems: 'center', justifyContent: 'center', backgroundColor: ROAD },
  little: { width: 28 },
  road: { ...DRAWN, backgroundColor: ROAD, borderTopWidth: 6, borderColor: PAINTS.stone },
  wideRoad: { flex: 1, borderTopWidth: 3, borderColor: PAPER },
  told: { position: 'absolute', top: 10, right: 10 },
  scale: { position: 'absolute', left: 0, textAlign: 'right' },
  day: { position: 'absolute', textAlign: 'center' },
  below: { paddingTop: 8, paddingBottom: 26, gap: 4 },
});
