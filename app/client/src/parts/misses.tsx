// How far off Gridcast's forecast was on average, beside a simple rule's and the grid operator's.
import type { ReactNode } from 'react';
import { StyleSheet, View } from 'react-native';
import Svg, { G, Path } from 'react-native-svg';

import type { Scores } from '../api';
import { COAL, ROAD, useColors, useRoom, useWide, YELLOW } from '../theme';
import { T } from './basics';
import { Shape, useOwn } from './daily';
import { LINE } from './monthly';

const WAVE = 'C14 18 22 30 36 30S62 12 78 12S100 18 112 20';
const Piece = ({ children }: { children: ReactNode }) => <View style={styles.piece}><Svg width={108} height={44} viewBox="2 0 108 44" aria-hidden>{children}</Svg></View>;
/** Each forecast as it looks elsewhere on the page: the band on the street, and the shapes in the charts below. */
const SAMPLES = {
  gridcast: (
    <Piece>
      <Path d={`M0 22${WAVE}`} fill="none" stroke={COAL} strokeWidth={21}/>
      <Path d={`M0 22${WAVE}`} fill="none" stroke={YELLOW} strokeWidth={18}/>
      <Path d={`M0 22${WAVE}`} fill="none" stroke={COAL} strokeWidth={2.6}/>
    </Piece>
  ),
  simple_rule: <Piece><G transform="translate(56 22)"><Shape who="simple_rule" r={13}/></G></Piece>,
  operator: <Piece><Path d={`M0 22${WAVE}`} fill="none" {...LINE.operator}/><G transform="translate(57 21.5)"><Shape who="operator" r={7}/></G></Piece>,
};

function Side({ of, name, text, mw }: { of: keyof typeof SAMPLES; name: string; text: string; mw: number }) {
  const wide = useWide(), colors = useColors(), tight = !useRoom(1100) && wide; // then the names stand below the samples
  return (
    <View style={[styles.side, wide && styles.half, { borderColor: colors.rule }]}>
      <View style={[styles.head, tight && styles.high]}>{SAMPLES[of]}<T kind={wide ? 'sign' : 'phoneSign'} role="heading" aria-level={3} style={!tight && styles.name}>{name}</T></View>
      {tight ? <View><T kind="huge" style={styles.figure}>{mw}</T><T kind="strong">megawatts off on average</T></View>
        : <T kind="strong"><T kind={wide ? 'huge' : 'phoneHuge'} style={styles.figure}>{mw}</T> megawatts off on average</T>}
      <T>{text}</T>
    </View>
  );
}

/** `brief` where the 2027 test above has already said what the simple rule is. */
export function Misses({ scores: { groups: [all], simple_mw }, brief }: { scores: Scores; brief: boolean }) {
  const own = useOwn();
  return (
    <View style={useWide() ? styles.row : styles.one}>
      <Side of="gridcast" name={own} mw={all.gridcast_mw} text={own === 'Gridcast' ? 'Its forecast is the dark line inside the yellow band.' : 'The earlier model. It still makes a forecast every day, and steps in when the current one is late.'}/>
      <Side of="simple_rule" name="Simple rule" mw={simple_mw} text={`The operator's forecast, corrected for its recent misses.${brief ? '' : " It's made at the same time as Gridcast's, so it's the fairer comparison."}`}/>
      <Side of="operator" name="Grid operator" mw={all.operator_mw} text={`Its forecast helps decide which power plants run.${brief ? '' : " It's fixed about two and a half hours before Gridcast's, with less information."}`}/>
    </View>
  );
}

const styles = StyleSheet.create({
  one: { gap: 18, maxWidth: 600 },
  row: { flexDirection: 'row', gap: 44 },
  half: { flex: 1 },
  side: { gap: 8, borderTopWidth: 1.5, paddingTop: 14 },
  head: { flexDirection: 'row', alignItems: 'center', gap: 14 },
  high: { flexDirection: 'column', alignItems: 'flex-start', gap: 8 },
  name: { flex: 1 },
  piece: { width: 108, height: 44, backgroundColor: ROAD, overflow: 'hidden', flexShrink: 0 },
  figure: { fontVariant: ['tabular-nums'] },
});
