// The three forecasts beside each other: how far off each was on average. As in the charts on the Live page, the red line is
// what happened, and each line ends as far from it as that forecast missed.
import { Fragment } from 'react';
import { Platform, StyleSheet, View } from 'react-native';
import Svg, { Line } from 'react-native-svg';

import { type Daily, type Scores, useApi } from '../api';
import { useStill } from '../street/moment';
import { PAINTS } from '../street/plan';
import { DRAWN, PAPER, RED, ROAD, useColors, useRoom, useMargin, useTextScale, useWide, YELLOW } from '../theme';
import { Inside, Pair, Section, Sub, T, Unseen, Waiting } from './basics';
import { Change, glides, GOES } from './change';
import { Shape, useOwn } from './daily';
import { AZURE } from './road';

const WHO = [['gridcast', 'Gridcast', YELLOW], ['simple_rule', 'Simple rule', PAPER], ['operator', 'Grid operator', AZURE]] as const;
type Row = { id?: string; name: string; gridcast: number; simple_rule: number; operator: number };
const TALL = 20, START = 12; // one line, and the middle of the red one

/** Each line is as long as its lane, and stands so far to the left that it ends at its miss. Other misses move it there. */
function Lines({ row, most }: { row: Row; most: number }) {
  const still = useStill();
  return (
    <View aria-hidden style={{ height: TALL * WHO.length }}>
      <View style={styles.red}/>
      <View style={styles.road}>
        {WHO.map(([who, , color], i) => (
          <View key={who} style={[styles.end, { top: TALL * i, transform: [{ translateX: `${(100 * row[who]) / most - 100}%` }] }, glides(still, 550)]}>
            <Svg width="100%" height={TALL}><Line x1={0} x2="100%" y1={TALL / 2} y2={TALL / 2} stroke={color} strokeWidth={who === 'gridcast' ? 5 : 2.5} strokeDasharray={who === 'operator' ? '9 5' : undefined}/></Svg>
            <View style={styles.shape}><Svg width={26} height={TALL} viewBox={`-13 ${-TALL / 2} 26 ${TALL}`}><Shape who={who} r={7}/></Svg></View>
          </View>
        ))}
      </View>
    </View>
  );
}

/** Numbers and lines in one table. `when` tells one table from the other to somebody who can't see them. */
export function Compared({ when, rows, most }: { when: string; rows: Row[]; most: number }) {
  const colors = useColors(), wide = useWide(), beside = useRoom(900), scale = useTextScale();
  const margin = useMargin(), own = useOwn();
  const figures = beside ? 108 * scale : undefined, words = beside ? { width: 300 + 3 * 108 * scale + margin, paddingLeft: 40 + margin } : { paddingHorizontal: wide ? 40 : 16 }; // the edge of the words above
  return (
    <View style={styles.compared}>
      <Inside><T>Average miss in megawatts. <T kind="strong">Lower&nbsp;is&nbsp;better.</T></T></Inside>
      <View role="table" aria-label={`Average miss ${when}, in megawatts. Lower is better`}>
        <View role="row" style={beside && styles.row}>
          <View role="columnheader" style={styles.hidden}><Unseen>Averaged over</Unseen></View>
          <View style={[styles.numbers, styles.heads, words]}>
            {beside && <View style={styles.name}/>}
            {WHO.map(([who, name]) => (
              <View key={who} role="columnheader" style={[styles.head, figures ? { width: figures } : styles.third]}>
                <View style={styles.chip}><Svg width={26} height={22} viewBox="-13 -11 26 22" aria-hidden><Shape who={who} r={7}/></Svg></View>
                <T kind="smallStrong" style={!beside && styles.fits}>{who === 'gridcast' ? own : name}</T>
              </View>
            ))}
          </View>
        </View>
        <Change mark={rows.map(({ id }) => id).join()}>{rows.map((row) => (
          <View key={row.id ?? row.name} role="row" style={beside && styles.row}>
            <View style={[beside ? [styles.numbers, styles.middle] : styles.stack, styles.line, words, { borderColor: colors.rule }]}>
              <T {...GOES} role="rowheader" kind="strong" style={beside && styles.name}>{row.name}</T>
              <View {...GOES} style={beside ? styles.inline : styles.numbers}>
                {WHO.map(([who]) => <T key={who} role="cell" kind={wide ? 'sign' : 'phoneSign'} style={[styles.figure, figures ? { width: figures } : styles.third]}>{row[who]}</T>)}
              </View>
            </View>
            <View style={[styles.asphalt, beside && styles.wideAsphalt, { paddingRight: (wide ? 40 : 16) + margin }]}><Lines row={row} most={most}/></View>
          </View>
        ))}</Change>
      </View>
    </View>
  );
}

const FAIRER = <T>The simple rule is the fairer comparison, because it's made at the same time as Gridcast's forecast. The operator's is fixed about two and a half hours earlier, with less information.</T>; // what the rule is stands at the top of the page
/** Record's top says it too, but only above the days of 2026. */
const past = ({ official, limits }: Scores) => (official ? <T key="past">{limits[0]}</T> : <T key="past"><T kind="strong">These forecasts weren't saved in advance.</T> The test was run in December 2026, on days already past.</T>);

export function Compare() {
  const { data: scores } = useApi<Scores>('scores'), { data: daily, failed, retry } = useApi<Daily>('daily'), wide = useWide();
  if (!scores) return null;
  const far = daily?.so_far;
  const tested = scores.groups.map(({ name, gridcast_mw, simple_mw, operator_mw }): Row => ({ name, gridcast: gridcast_mw, simple_rule: simple_mw, operator: operator_mw }));
  const most = Math.max(...[...tested, ...(far ? [{ name: '', ...far }] : [])].flatMap((row) => WHO.map(([who]) => row[who]))); // both tables have one scale
  return (
    <View style={styles.all}>
      <Inside style={styles.words}>
        <Section>{far || !daily ? 'How the forecasts compare' : 'How the forecasts compare in 2026'}</Section>
        {(far || !daily) && <Sub>The 2027 test</Sub>}
        {!daily && <Waiting failed={failed} retry={retry}/>}
        {far && <Pair>{[<T key="so far">{daily.words}</T>, FAIRER]}</Pair>}
      </Inside>
      {far && <Compared when="in the 2027 test" rows={[{ name: `${far.days} days scored`, ...far }]} most={most}/>}
      <Inside style={[styles.words, (far || !daily) && { paddingTop: wide ? 44 : 28 }]}>
        {(far || !daily) && <Sub>{scores.official ? 'Forecasts for 2026, made afterward' : 'The 2026 test, on past days'}</Sub>}
        <Pair>{far ? [<T key="tested">{scores.summary}</T>, past(scores)] : [<Fragment key="tested"><T>{scores.summary}</T>{past(scores)}</Fragment>, FAIRER]}</Pair>
      </Inside>
      <Compared when="from January to November 2026" rows={tested} most={most}/>
    </View>
  );
}

const styles = StyleSheet.create({
  all: { gap: 16, paddingBottom: 48 },
  words: { gap: 10 },
  compared: { gap: 16 },
  hidden: { position: 'absolute' },
  row: { flexDirection: 'row' },
  numbers: { flexDirection: 'row' },
  inline: { flexDirection: 'row' },
  heads: { paddingRight: 16, paddingBottom: 8 }, // the shapes stand on one line, also where a name needs two
  head: { gap: 5, alignItems: 'flex-start' },
  third: { flex: 1 },
  fits: Platform.OS === 'web' ? ({ fontSize: `min(${15 / 16}rem, 5vw)` } as object) : {}, // the longest word in a third of a phone, also where text is large
  chip: { width: 34, height: 26, alignItems: 'center', justifyContent: 'center', backgroundColor: ROAD },
  name: { flex: 1, paddingRight: 16 },
  stack: { gap: 2 },
  line: { paddingRight: 16, paddingVertical: 8, borderTopWidth: 1.5 },
  middle: { alignItems: 'center' },
  figure: { fontVariant: ['tabular-nums'] },
  asphalt: { ...DRAWN, backgroundColor: ROAD, paddingVertical: 10, borderTopWidth: 6, borderColor: PAINTS.stone },
  wideAsphalt: { flex: 1, borderTopWidth: 3, borderColor: PAPER, justifyContent: 'center' },
  red: { position: 'absolute', top: -10, bottom: -10, left: 0, width: START, backgroundColor: RED, borderColor: '#ffffff', borderRightWidth: 2 },
  road: { position: 'absolute', left: START, right: 0, top: 0, bottom: 0, overflow: 'hidden' },
  end: { position: 'absolute', left: 0, right: 13 },
  shape: { position: 'absolute', right: -13, top: 0 },
});
