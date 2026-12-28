// The saved forecasts as letters. The striped edge is time: the day before, midnight, and the day that is forecast.
import { StyleSheet, View } from 'react-native';
import Svg, { Circle, Path, Rect } from 'react-native-svg';

import type { Entry } from '../api';
import type { Checked } from '../check';
import { lightAt } from '../street/light';
import { PAINTS, rect } from '../street/plan';
import { COAL, PAPER, useColors, useRoom, useTextScale, YELLOW } from '../theme';
import { T, Unseen } from './basics';

/** The day's forecast, under the hours of the letter's edge. All letters share one scale, so a busy day stands higher. */
function Curve({ hours, low, high, height }: { hours: [number, number, number][]; low: number; high: number; height: number }) {
  const at = (hour: number, level: number) => `${hour} ${((100 * (high - hours[hour][level])) / (high - low)).toFixed(1)}`;
  const line = (level: number) => hours.map((_, hour) => at(hour, level));
  const pen = { stroke: COAL, vectorEffect: 'non-scaling-stroke', strokeLinejoin: 'round' } as const;
  return (
    <Svg width="100%" height={height} viewBox={`0 -4 ${hours.length - 1} 108`} preserveAspectRatio="none" aria-hidden>
      <Path d={`M${[...line(2), ...line(0).reverse()].join('L')}Z`} fill={YELLOW} strokeWidth={1.2} {...pen}/>
      <Path d={`M${line(1).join('L')}`} fill="none" strokeWidth={2.2} {...pen}/>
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
  <Svg width={43} height={50} viewBox="0 0 50 58" aria-hidden>
    <Path d={`M1 1${'h4a2 2 0 0 0 4 0'.repeat(6)}V57${'h-4a2 2 0 0 0 -4 0'.repeat(6)}Z`} fill={PAPER} stroke={COAL} strokeWidth={1.4}/>
    <Path d={rect(6, 6, 38, 46)} fill={PAINTS.ox}/>
    <Path d={rect(13, 12, 24, 32)} fill={YELLOW} stroke={COAL} strokeWidth={2}/>
    <Path d={rect(10, 44, 30, 4)} fill={PAINTS.trim} stroke={COAL} strokeWidth={1.2}/>
    <Path d="M13 28H37" stroke={COAL} strokeWidth={2.4}/>
  </Svg>
);

/** "5 PM" and "Dec 27" stay on one line. */
const whole = (text: string) => text.replace(/ (?=[AP]M|\d+(,|$))/g, '\u00a0');

function Letter({ entry, checked, low, high }: { entry: Entry; checked?: Checked[string]; low: number; high: number }) {
  const wide = useRoom(1100);
  const half = [styles.half, wide && styles.wideHalf];
  const shown = entry.public;
  return (
    <View role="row" style={styles.letter}>
      <Edge {...entry}/>
      <View aria-hidden style={[styles.midnight, { backgroundColor: COAL }]}/>
      <View style={styles.halves}>
        <View style={half}>
          <T role="cell" kind={wide ? 'body' : 'small'} color={COAL}>{whole(entry.made)}{entry.in_time ? '' : ', too late'}</T>
          <View role="cell">
            <T kind="small" color={COAL}>{!shown ? 'Not public yet' : shown.in_time ? `Public ${whole(shown.when)}` : `Public late, ${whole(shown.when.split(',')[0])}`}</T>
            {checked && <T kind="smallStrong" color={COAL}>{checked.good ? `Matches the list. Code\u00a0${checked.code.slice(0, 8)}` : "Its code doesn't match the list"}</T>}
          </View>
        </View>
        <View style={styles.right}>
          <View style={[half, styles.words, wide && styles.beside]}>
            <T role="rowheader" kind={wide ? 'sign' : 'phoneSign'} color={COAL}>{entry.title}</T>
            <T role="cell" kind="small" color={COAL}>{whole(shown?.peak ?? '')}</T>
          </View>
          {shown && <Curve {...{ hours: shown.hours, low, high }} height={wide ? 48 : 36}/>}
        </View>
        {wide && <View style={styles.stamp}><Stamp/></View>}
      </View>
      <Clock entry={entry}/>
    </View>
  );
}

export function Letters({ entries, checked }: { entries: Entry[]; checked: Checked }) {
  const colors = useColors();
  const wide = useRoom(1100);
  const scale = useTextScale();
  const half = [styles.half, wide && styles.wideHalf];
  const all = entries.flatMap((entry) => entry.public?.hours ?? []);
  const [low, high] = [Math.min(...all.map(([least]) => least)), Math.max(...all.map(([, , most]) => most))];
  return (
    <View role="table" aria-label="Newest saved forecasts" style={styles.pile}>
      <View aria-hidden style={[styles.midnight, { backgroundColor: colors.ink, top: 26 * scale, bottom: 22 * scale }]}/>
      <View role="row" style={styles.halves}>
        <View style={[half, styles.names]}><T role="columnheader" kind="smallStrong">Saved, New York time</T></View>
        <View role="columnheader"><Unseen>Made public</Unseen></View>
        <View style={[half, styles.names]}><T role="columnheader" kind="smallStrong">Electricity forecast</T></View>
        <View role="columnheader"><Unseen>Highest hour</Unseen></View>
      </View>
      {entries.map((entry) => <Letter key={entry.day} entry={entry} checked={checked[entry.day]} {...{ low, high }}/>)}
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
  half: { width: '50%', paddingHorizontal: 12, paddingVertical: 8, gap: 4 },
  wideHalf: { paddingHorizontal: 18, paddingVertical: 10 },
  right: { width: '50%', paddingBottom: 8 },
  words: { width: '100%', paddingBottom: 2, gap: 2 },
  beside: { paddingRight: 76 },
  names: { paddingVertical: 0 },
  stamp: { position: 'absolute', right: 12, top: 9 },
  midnight: { position: 'absolute', top: 0, bottom: 0, left: '50%', width: 3, marginLeft: -1.5 },
  name: { textAlign: 'center' },
});
