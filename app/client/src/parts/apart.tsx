// The street's estimate, Gridcast's own forecast and the grid operator's, side by side, so that nobody takes one's results for
// another's.
import type { ReactNode } from 'react';
import { StyleSheet, View } from 'react-native';
import Svg, { G, Path } from 'react-native-svg';

import { type Saved, type Scores, useApi } from '../api';
import { COAL, FORECAST, PLAIN, ROAD, type Tones, useColors, useWide } from '../theme';
import { Sub, T } from './basics';
import { Shape } from './daily';
import { LINE } from './monthly';

const WAVE = 'C14 18 22 30 36 30S62 12 78 12S100 18 112 20';

/** A piece of the band as it looks on the street. */
const Piece = ({ paint: { inner, outer } }: { paint: Tones }) => (
  <View style={styles.piece}>
    <Svg width={108} height={44} viewBox="2 0 108 44" aria-hidden>
      <Path d={`M0 22${WAVE}`} fill="none" stroke={COAL} strokeWidth={21}/>
      <Path d={`M0 22${WAVE}`} fill="none" stroke={outer} strokeWidth={18}/>
      <Path d={`M0 22${WAVE}`} fill="none" stroke={inner} strokeWidth={9}/>
      <Path d={`M0 22${WAVE}`} fill="none" stroke={COAL} strokeWidth={2.6}/>
    </Svg>
  </View>
);

/** The operator's line as it looks on the charts below. */
const Dashes = () => (
  <View style={styles.piece}>
    <Svg width={108} height={44} viewBox="2 0 108 44" aria-hidden><Path d={`M0 22${WAVE}`} fill="none" {...LINE.operator}/><G transform="translate(57 21.5)"><Shape who="operator" r={7}/></G></Svg>
  </View>
);

function Side({ sample, name, text, mw }: { sample: ReactNode; name: string; text: string; mw: number }) {
  const wide = useWide(), colors = useColors();
  return (
    <View style={[styles.side, wide && styles.half, { borderColor: colors.rule }]}>
      <View style={styles.head}>{sample}<T kind={wide ? 'sign' : 'phoneSign'} role="heading" aria-level={4} style={styles.name}>{name}</T></View>
      <T kind="strong"><T kind={wide ? 'huge' : 'phoneHuge'} style={styles.figure}>{mw}</T> megawatts off on average</T>
      <T>{text}</T>
    </View>
  );
}

export function Apart() {
  const wide = useWide(), { data } = useApi<Scores>('scores'), saved = useApi<Saved>('record');
  if (!data) return null;
  return (
    <View style={styles.all}>
      <Sub>The street above doesn't show Gridcast's forecast</Sub>
      <T style={styles.note}>The street shows only the first of these three. Average misses, January to November 2026. <T kind="strong">Lower is better.</T></T>
      <View style={wide ? styles.row : styles.one}>
        <Side sample={<Piece paint={PLAIN}/>} name="On the street: a rough estimate" mw={data.estimate_mw}
          text="The same weekday and hour in the last three weeks, averaged and adjusted for temperature. Made from public data, new every hour."/>
        <Side sample={<Piece paint={FORECAST}/>} name="Gridcast: a private forecast" mw={data.groups[0].gridcast_mw}
          text={`Made every morning for the next day. It contains the grid operator's data, so it can't be shown.${saved.data?.last ? ` ${saved.data.last}` : ''}`}/>
        <Side sample={<Dashes/>} name="The state grid operator's forecast" mw={data.groups[0].operator_mw}
          text="It helps decide which power plants run. It is fixed about two and a half hours before Gridcast's, with less information, so part of the difference is timing."/>
      </View>
      <T kind="small" style={styles.note}>The rough estimate was tested with measured temperatures. The street uses forecast ones, so expect larger misses there.</T>
    </View>
  );
}

const styles = StyleSheet.create({
  all: { gap: 12, paddingTop: 20, paddingBottom: 6 },
  one: { gap: 18 },
  row: { flexDirection: 'row', gap: 44 },
  half: { flex: 1 },
  side: { gap: 8, borderTopWidth: 1.5, paddingTop: 14 },
  head: { flexDirection: 'row', alignItems: 'center', gap: 14 },
  name: { flex: 1 },
  piece: { width: 108, height: 44, backgroundColor: ROAD, overflow: 'hidden', flexShrink: 0 },
  figure: { fontVariant: ['tabular-nums'] },
  note: { maxWidth: 600 },
});
