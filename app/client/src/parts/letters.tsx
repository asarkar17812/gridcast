// The saved forecasts as sealed letters. The striped edge is time: the day before, midnight, and the day that is forecast.
import { StyleSheet, View } from 'react-native';
import Svg, { Circle, Path, Rect } from 'react-native-svg';

import type { Entry } from '../api';
import { lightAt } from '../street/light';
import { PAINTS, rect } from '../street/plan';
import { COAL, PAPER, useColors, useRoom, useTextScale, YELLOW } from '../theme';
import { T, Unseen } from './basics';

/** A code as bars, like the ones the post prints on letters: every digit is two bars, each long or short upwards and downwards. */
function Bars({ code, height }: { code: string; height: number }) {
  const bars = [...code].flatMap((digit) => [parseInt(digit, 16) >> 2, parseInt(digit, 16) & 3]);
  return (
    <Svg width="100%" height={height} viewBox={`0 0 ${bars.length * 4} 12`} preserveAspectRatio="none" aria-hidden>
      <Path d={bars.map((bar, i) => rect(i * 4, bar & 2 ? 0 : 4, 2, 4 + (bar & 2 ? 4 : 0) + (bar & 1 ? 4 : 0))).join('')} fill={COAL}/>
    </Svg>
  );
}

const HOURS = Array.from({ length: 24 }, (_, clock) => ({ clock }));

/** The day before and the day itself, in the colours of the sky. */
const Edge = ({ sunrise, sunset }: Entry) => (
  <View aria-hidden style={styles.edge}>
    <Svg width="100%" height={16} viewBox="0 0 48 1" preserveAspectRatio="none">
      {[...HOURS, ...HOURS].map(({ clock }, i) => <Rect key={i} x={i} width={1.05} height={1} fill={lightAt({ month: 1, sunrise, sunset, hours: HOURS }, clock).sky}/>)}
    </Svg>
  </View>
);

/** A clock on the edge, where and when the forecast was saved. */
function Clock({ entry }: { entry: Entry }) {
  const at = entry.hours;
  const hand = (part: number, long: number) => `M15 15L${(15 + long * Math.sin(2 * Math.PI * part)).toFixed(1)} ${(15 - long * Math.cos(2 * Math.PI * part)).toFixed(1)}`;
  return (
    <View aria-hidden style={[styles.clock, { left: `${(100 * Math.max(0, Math.min(at + 24, 48))) / 48}%` }]}>
      <Svg width={30} height={30} viewBox="0 0 30 30">
        <Circle cx={15} cy={15} r={13} fill={PAPER} stroke={COAL} strokeWidth={2.6}/>
        <Path d={hand(at / 12, 6) + hand(at, 9)} stroke={COAL} strokeWidth={2.4} strokeLinecap="round"/>
      </Svg>
    </View>
  );
}

/** A lit window, as a stamp. */
const Stamp = () => (
  <Svg width={50} height={58} viewBox="0 0 50 58" aria-hidden>
    <Path d={`M1 1${'h4a2 2 0 0 0 4 0'.repeat(6)}V57${'h-4a2 2 0 0 0 -4 0'.repeat(6)}Z`} fill={PAPER} stroke={COAL} strokeWidth={1.4}/>
    <Path d={rect(6, 6, 38, 46)} fill={PAINTS.ox}/>
    <Path d={rect(13, 12, 24, 32)} fill={YELLOW} stroke={COAL} strokeWidth={2}/>
    <Path d={rect(10, 44, 30, 4)} fill={PAINTS.trim} stroke={COAL} strokeWidth={1.2}/>
    <Path d="M13 28H37" stroke={COAL} strokeWidth={2.4}/>
  </Svg>
);

function Letter({ entry }: { entry: Entry }) {
  const wide = useRoom(1100);
  const half = [styles.half, wide && styles.wideHalf];
  return (
    <View role="row" style={styles.letter}>
      <Edge {...entry}/>
      <View aria-hidden style={[styles.midnight, { backgroundColor: COAL }]}/>
      <View style={styles.halves}>
        <View style={half}>
          <T role="cell" kind={wide ? 'body' : 'small'} color={COAL}>{entry.made}{entry.in_time ? '' : ', too late'}</T>
          <T role="cell" kind="small" color={COAL}>Check code {entry.checksum.slice(0, 8)}</T>
        </View>
        <View style={[half, wide && styles.beside]}>
          <T role="rowheader" kind={wide ? 'sign' : 'phoneSign'} color={COAL}>{entry.title}</T>
          <Bars code={entry.checksum.slice(0, wide ? 64 : 32)} height={wide ? 20 : 16}/>
        </View>
        {wide && <View style={styles.stamp}><Stamp/></View>}
      </View>
      <Clock entry={entry}/>
    </View>
  );
}

export function Letters({ entries }: { entries: Entry[] }) {
  const colors = useColors();
  const wide = useRoom(1100);
  const scale = useTextScale();
  const half = [styles.half, wide && styles.wideHalf];
  return (
    <View role="table" aria-label="Newest saved forecasts" style={styles.pile}>
      <View aria-hidden style={[styles.midnight, { backgroundColor: colors.ink, top: 26 * scale, bottom: 22 * scale }]}/>
      <View role="row" style={styles.halves}>
        <View style={[half, styles.names]}><T role="columnheader" kind="smallStrong">Saved, New York time</T></View>
        <View role="columnheader"><Unseen>Check code</Unseen></View>
        <View style={[half, styles.names]}><T role="columnheader" kind="smallStrong">Forecast for</T></View>
      </View>
      {entries.map((entry) => <Letter key={entry.day} entry={entry}/>)}
      <T aria-hidden kind="smallStrong" style={styles.name}>Midnight</T>
    </View>
  );
}

const styles = StyleSheet.create({
  pile: { gap: 12 },
  letter: { backgroundColor: PAPER, borderWidth: 2, borderColor: COAL },
  edge: { borderBottomWidth: 2, borderColor: COAL },
  clock: { position: 'absolute', top: -7, marginLeft: -15 },
  halves: { flexDirection: 'row' },
  half: { width: '50%', paddingHorizontal: 12, paddingVertical: 8, gap: 4, justifyContent: 'space-between' },
  wideHalf: { paddingHorizontal: 18, paddingVertical: 10 },
  beside: { paddingRight: 76 },
  names: { paddingVertical: 0 },
  stamp: { position: 'absolute', right: 12, top: 10 },
  midnight: { position: 'absolute', top: 0, bottom: 0, left: '50%', width: 3, marginLeft: -1.5 },
  name: { textAlign: 'center' },
});
