// How far off the three forecasts were in each month of the test: Gridcast dotted, the grid operator dashed. Only the misses are
// shown, not the forecasts. The red line is what happened, as on the road below.
import { useState } from 'react';
import { StyleSheet, View } from 'react-native';
import Svg, { G, Line, Path, Rect } from 'react-native-svg';

import type { Missed, Scores } from '../api';
import { PAINTS } from '../street/plan';
import { DRAWN, PAPER, RED, ROAD, useColors, useMargin, useTextScale, useWide, YELLOW } from '../theme';
import { Inside, Quiet, T } from './basics';
import { Opens } from './change';
import { Shape, useOwn, usePick } from './daily';
import { AZURE } from './road';
import { type Column, Table } from './table';

const WHO = [['operator', 'Grid operator'], ['simple_rule', 'Simple rule'], ['gridcast', 'Gridcast']] as const; // Gridcast is drawn last, on top
type Who = (typeof WHO)[number][0];
export const LINE = {
  operator: { stroke: AZURE, strokeWidth: 3.5, strokeDasharray: '13 8' },
  simple_rule: { stroke: PAPER, strokeWidth: 2 },
  gridcast: { stroke: YELLOW, strokeWidth: 5, strokeDasharray: '0.1 9.5', strokeLinecap: 'round' },
} as const;

/** A line as it looks on the asphalt, beside its name. */
const Key = ({ who, name }: { who: Who; name: string }) => (
  <View style={styles.key}>
    <View style={styles.chip}><Svg width={62} height={26} viewBox="0 -13 62 26" aria-hidden><Line x1={6} x2={58} y1={0} y2={0} {...LINE[who]}/><G transform="translate(31 0)"><Shape who={who} r={6}/></G></Svg></View>
    <T kind="strong" style={styles.named}>{name}</T>
  </View>
);

function Chart({ rows }: { rows: Missed[] }) {
  const wide = useWide(), scale = useTextScale(), own = useOwn() === 'Gridcast' ? 'Gridcast' : 'backup';
  const [width, setWidth] = useState(0);
  const top = 44 * scale, height = wide ? 262 : 190, foot = 32 * scale, left = 72 * scale, right = wide ? 30 : 10;
  const most = Math.ceil(Math.max(...rows.flatMap((row) => WHO.map(([who]) => row[who]))) / 50) * 50, ticks = Array.from({ length: Math.floor(most / 100) + 1 }, (_, i) => i * 100);
  const cell = (width - left - right) / rows.length, x = (i: number) => left + (i + 0.5) * cell, y = (mw: number) => top + height * (1 - mw / most);
  const [at, hands] = usePick(left, cell, rows.length), row = at === undefined ? undefined : rows[at];
  const every = cell < 42 * scale ? (cell < 21 * scale ? 5 : 2) : 1; // with little room, not every month is named
  return (
    <View aria-hidden style={{ height: top + height + foot }} onLayout={({ nativeEvent }) => setWidth(nativeEvent.layout.width)} {...hands}>
      <View pointerEvents="none" style={StyleSheet.absoluteFill}>
        {width > 0 && (
          <Svg width={width} height={top + height + foot}>
            {at !== undefined && <Rect x={x(at) - cell / 2} y={top - 4} width={cell} height={height + 4} fill={PAPER} opacity={0.14}/>}
            {ticks.slice(1).map((mw) => <Line key={mw} x1={left} x2={width} y1={y(mw)} y2={y(mw)} stroke={PAPER} opacity={0.3} strokeWidth={1.5}/>)}
            {WHO.map(([who]) => <Path key={who} d={`M${rows.map((row, i) => `${x(i)} ${y(row[who])}`).join('L')}`} fill="none" strokeLinejoin="round" {...LINE[who]}/>)}
            {WHO.map(([who]) => rows.map((row, i) => <G key={who + row.name} transform={`translate(${x(i)} ${y(row[who])})`}><Shape who={who} r={wide ? 6 : 5}/></G>))}
            <Rect x={0} y={y(0)} width={width} height={8} fill={RED} stroke="#ffffff" strokeWidth={2}/>
          </Svg>
        )}
        <T kind={wide ? 'strong' : 'smallStrong'} color={PAPER} style={[styles.told, { left: wide ? left : 14 }]}>{row ? `${wide ? row.name : row.name.slice(0, 3)}: ${own} ${row.gridcast} MW, simple rule ${row.simple_rule}, ${wide ? 'grid ' : ''}operator ${row.operator}` : 'Choose a month to see its numbers.'}</T>
        {ticks.map((mw) => <T key={mw} kind="small" color={PAPER} style={[styles.scale, { top: y(mw) - (mw ? 10 : 20) * scale, width: left - 8 }]}>{mw}{mw === ticks.at(-1) ? ' MW' : ''}</T>)}
        {width > 0 && rows.map((row, i) => i % every === 0 && (
          <T key={row.name} kind={i === at ? 'smallStrong' : 'small'} color={PAPER} style={[styles.month, { top: y(0) + 10, left: Math.min(x(i) - 20 * scale, width - 40 * scale), width: 40 * scale }]}>{row.name.slice(0, 3)}</T>
        ))}
      </View>
    </View>
  );
}

const columnsOf = (own: string): Column<Missed>[] => [['Month', ({ name }) => name, 1.3], ...WHO.toReversed().map(([who, name]): Column<Missed> => [who === 'gridcast' ? own : name, (row) => String(row[who]), 1])];

export function Monthly({ months: { rows, words } }: { months: Scores['months'] }) {
  const wide = useWide(), colors = useColors(), own = useOwn();
  const margin = useMargin();
  const [table, setTable] = useState(false);
  return (
    <>
      <View style={wide && styles.row}>
        <View style={[styles.words, wide && [styles.wideWords, { width: 360 + margin, paddingLeft: 40 + margin }], { borderColor: colors.rule }]}>
          <T kind="strong">Average miss in each month of 2026</T>
          <View style={wide ? styles.list : styles.pair}>{WHO.toReversed().map(([who, name]) => <Key key={who} who={who} name={who === 'gridcast' ? own : name}/>)}</View>
          <T><T kind="strong">Lower is better:</T> a forecast on the red line would be exactly right. {words}</T>
        </View>
        <View style={[styles.road, wide && styles.wideRoad]}><Chart rows={rows}/></View>
      </View>
      <Inside style={styles.below}>
        <Quiet label={table ? 'Hide the table' : 'All months as a table'} aria-expanded={table} onPress={() => setTable(!table)}/>
        <Opens open={table}><Table title="Average miss in each month of 2026, in megawatts. Lower is better" columns={columnsOf(own)} rows={rows}/></Opens>
      </Inside>
    </>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row' },
  words: { paddingHorizontal: 16, paddingBottom: 14, gap: 10 },
  wideWords: { borderTopWidth: 1.5, paddingVertical: 14, justifyContent: 'center' },
  list: { gap: 8 },
  pair: { flexDirection: 'row', flexWrap: 'wrap', columnGap: 18, rowGap: 8 },
  key: { flexDirection: 'row', alignItems: 'center', gap: 10, maxWidth: '100%' },
  named: { flexShrink: 1 },
  chip: { width: 66, height: 34, alignItems: 'center', justifyContent: 'center', backgroundColor: ROAD },
  road: { ...DRAWN, backgroundColor: ROAD, borderTopWidth: 6, borderColor: PAINTS.stone },
  wideRoad: { flex: 1, borderTopWidth: 3, borderColor: PAPER },
  told: { position: 'absolute', top: 10, right: 10 },
  scale: { position: 'absolute', left: 0, textAlign: 'right' },
  month: { position: 'absolute', textAlign: 'center' },
  below: { paddingTop: 10, paddingBottom: 20, gap: 2 },
});
