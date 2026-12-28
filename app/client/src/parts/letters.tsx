// The saved forecasts as letters. The striped edge is time: the day before, midnight, and the day that is forecast. What came
// after, how far off the forecast was, stands at the end.
import { StyleSheet, View } from 'react-native';
import Svg, { Circle, Path, Rect } from 'react-native-svg';

import type { Letter as Data } from '../api';
import type { Checked } from '../check';
import { lightAt } from '../street/light';
import { COAL, PAPER, RED, useColors, useRoom, useTextScale, YELLOW } from '../theme';
import { T, Unseen } from './basics';
import { KINDS, lookOf, Mark, Window } from './window';

const LAST = 270; // the width of the end of a letter, where there is room for it beside the rest

/** The day's forecast, under the hours of the letter's edge, and over it what the city used. */
function Curve({ band, used, low, high, height }: { band: NonNullable<Data['band']>; used: Data['used']; low: number; high: number; height: number }) {
  const y = (mw: number) => ((100 * (high - mw)) / (high - low)).toFixed(1);
  const line = (level: number) => band.map((hour, i) => `${i} ${y(hour[level])}`);
  const pen = { stroke: COAL, vectorEffect: 'non-scaling-stroke', strokeLinejoin: 'round' } as const;
  const real = used?.map((mw, i) => (mw === null ? '' : `${i && used[i - 1] !== null ? 'L' : 'M'}${i} ${y(mw)}`)).join('');
  return (
    <Svg width="100%" height={height} viewBox={`0 -4 ${band.length - 1} 108`} preserveAspectRatio="none" aria-hidden>
      <Path d={`M${[...line(2), ...line(0).reverse()].join('L')}Z`} fill={YELLOW} strokeWidth={1} {...pen}/>
      <Path d={`M${line(1).join('L')}`} fill="none" strokeWidth={1.4} {...pen}/>
      {real && [[PAPER, 4.6], [RED, 2.7]].map(([color, wide]) => <Path key={color} d={real} fill="none" {...pen} stroke={color as string} strokeWidth={wide}/>)}
    </Svg>
  );
}

/** What the yellow band and the red line are. */
const Key = ({ of, color }: { of: 'band' | 'used'; color?: string }) => (
  <View style={styles.key}>
    <Svg width={30} height={14} viewBox="0 0 30 14" aria-hidden>
      {of === 'band' ? <><Path d="M1 6Q9 -1 15 3T29 2V10Q21 15 15 11T1 13Z" fill={YELLOW} stroke={COAL} strokeWidth={1}/><Path d="M1 9.5Q9 3 15 7T29 6" fill="none" stroke={COAL} strokeWidth={1.4}/></>
        : [[PAPER, 5.6], [RED, 2.8]].map(([paint, wide]) => <Path key={paint} d="M2 9Q9 3 15 7T28 6" fill="none" stroke={paint as string} strokeWidth={wide} strokeLinecap="round"/>)}
    </Svg>
    <T kind="small" color={color} style={styles.shrink}>{of === 'band' ? 'Likely range' : 'What the city used'}</T>
  </View>
);

const HOURS = Array.from({ length: 24 }, (_, clock) => ({ clock }));

/** The day before and the day itself, in the colours of the sky. */
const Edge = ({ sunrise, sunset }: Data) => (
  <View aria-hidden style={styles.edge}>
    <Svg width="100%" height={16} viewBox="0 0 48 1" preserveAspectRatio="none">
      {[...HOURS, ...HOURS].map(({ clock }, i) => <Rect key={i} x={i} width={1.05} height={1} fill={lightAt({ month: 1, sunrise, sunset, hours: HOURS }, clock).sky}/>)}
    </Svg>
  </View>
);

/** A clock on the edge, where and when the forecast was saved. */
function Clock({ at }: { at: number }) {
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

/** "5 PM" and "Dec 27" stay on one line. */
const whole = (text: string) => text.replace(/ (?=[AP]M|MW)/g, '\u00a0').replace(/\b([A-Z][a-z]{2}) (?=\d)/g, '$1\u00a0');

/** The date, and the marks of its kinds. */
function Name({ letter, large, row }: { letter: Pick<Data, 'title' | 'kinds'>; large: boolean; row: boolean }) {
  return (
    <View role={row ? 'rowheader' : undefined} style={styles.name}>
      <T kind={large ? 'sign' : 'phoneSign'} color={COAL}>{letter.title}</T>
      {letter.kinds.map((kind) => <View key={kind} role="img" aria-label={KINDS[kind].name}><Mark of={kind} size={large ? 22 : 18}/></View>)}
    </View>
  );
}

/** How far off the forecasts were, or why nobody can say. */
function Off({ letter, large, row }: { letter: Data; large?: boolean; row: boolean }) {
  const { score, why, weather, over } = letter;
  return (
    <View style={styles.off}>
      <Window w={large ? 34 : 24} h={large ? 46 : 34} look={lookOf(letter)}/>
      <View role={row ? 'cell' : undefined} style={styles.miss}>
        {score && <T kind={large ? 'unit' : 'phoneSign'} color={COAL}>{score.gridcast} MW off</T>}
        {score && <T kind="small" color={COAL}>Simple rule {score.simple_rule}, grid operator {score.operator}</T>}
        {!score && <T kind={why ? 'body' : 'small'} color={COAL}>{why ?? 'Not over yet. What the city used comes the morning after.'}</T>}
        {over && weather && <T kind="small" color={COAL}>{whole(weather)}</T>}
      </View>
    </View>
  );
}

export type Scale = { low: number; high: number };
/** Letters beside each other share one scale, so a busy day stands higher. */
export function scaleOf(letters: Data[]): Scale {
  const all = letters.flatMap(({ band, used }) => [...(band ?? []).flat(), ...(used ?? [])]).filter((mw) => mw !== null);
  return { low: Math.min(...all), high: Math.max(...all) };
}

/** On a letter by itself. In a pile, the heads of the columns say it. */
const Keys = ({ used, strip }: { used: boolean; strip?: boolean }) => (
  <View style={styles.keys}>
    <View style={styles.pair}><Key of="band" color={COAL}/>{used && <Key of="used" color={COAL}/>}</View>
    {strip && <T kind="small" color={COAL}>On top, the day before is on the left and the day itself on the right. The clock stands where the forecast was saved.</T>}
  </View>
);

/** One day. A test on a past day has no clock and no sky, because nobody saved it before the day began. */
export function Letter({ letter, checked, scale, room }: { letter: Data; checked?: Checked[string]; scale: Scale; room: 'pile' | 'card' }) {
  const row = room === 'pile', wide = useRoom(1100) && row, cell = row ? 'cell' : undefined, { saved, public: shown, band } = letter;
  const half = [styles.half, wide && styles.wideHalf];
  if (!saved && band) {
    return (
      <View style={styles.letter}>
        <View style={[styles.half, styles.words, styles.sheet]}>
          <Name letter={letter} large row={row}/>
          <T kind="small" color={COAL}>{whole(letter.peak ?? '')}. Run in December 2026, after the day was over.</T>
        </View>
        <Curve {...{ band, used: letter.used, ...scale }} height={96}/>
        <Keys used={letter.used !== null}/>
        <View style={[styles.under, styles.high]}><Off letter={letter} large row={row}/></View>
      </View>
    );
  }
  return (
    <View role={row ? 'row' : undefined} style={[styles.letter, wide && styles.beside]}>
      <View style={wide && styles.main}>
        {saved ? <Edge {...letter}/> : null}
        {saved && <View aria-hidden style={[styles.midnight, { backgroundColor: COAL }]}/>}
        <View style={styles.halves}>
          <View style={half}>
            {saved ? (
              <>
                <T role={cell} kind={wide ? 'body' : 'small'} color={COAL}>{whole(saved.made)}{saved.in_time ? '' : ', too late'}</T>
                <View role={cell}>
                  <T kind="small" color={COAL}>{!shown ? 'Not public yet' : shown.in_time ? `Public ${whole(shown.when)}` : `Public late, ${whole(shown.when.split(',')[0])}`}</T>
                  {checked && <T kind="smallStrong" color={COAL}>{checked.good ? `Matches the list. Code\u00a0${checked.code.slice(0, 8)}` : "Its code doesn't match the list"}</T>}
                </View>
              </>
            ) : <T role={cell} kind="small" color={COAL}>Nothing was saved</T>}
          </View>
          <View style={styles.right}>
            <View style={[half, styles.words]}>
              <Name letter={letter} large={wide} row={row}/>
              <T role={cell} kind="small" color={COAL}>{whole(letter.peak ?? '')}</T>
            </View>
            {band && <Curve {...{ band, used: letter.used, ...scale }} height={wide ? 60 : 48}/>}
          </View>
        </View>
        {saved && <Clock at={saved.hours}/>}
      </View>
      {!row && band && <Keys used={letter.used !== null} strip={!!saved}/>}
      <View style={wide ? styles.end : styles.under}><Off letter={letter} large={wide} row={row}/></View>
    </View>
  );
}

export function Letters({ letters, checked }: { letters: Data[]; checked: Checked }) {
  const colors = useColors(), wide = useRoom(1100), scale = useTextScale(), one = scaleOf(letters);
  const half = [styles.half, wide && styles.wideHalf, styles.heads];
  return (
    <View role="table" aria-label="Saved forecasts, newest first" style={styles.pile}>
      <View aria-hidden pointerEvents="none" style={[StyleSheet.absoluteFill, wide && styles.inner]}><View style={[styles.midnight, { backgroundColor: colors.ink, top: 26 * scale, bottom: 22 * scale }]}/></View>
      <View role="row" style={wide && styles.beside}>
        <View style={[styles.halves, wide && styles.main]}>
          <View style={half}><T role="columnheader" kind="smallStrong">Saved, New York time</T></View>
          <View role="columnheader"><Unseen>Made public</Unseen></View>
          <View style={[half, styles.keyed]}><T role="columnheader" kind="smallStrong">Electricity forecast</T><Key of="band"/><Key of="used"/></View>
          <View role="columnheader"><Unseen>Highest hour</Unseen></View>
        </View>
        <View style={wide ? [styles.last, styles.heads, styles.lastHead] : styles.hidden}><T role="columnheader" kind="smallStrong">How far off it was</T></View>
      </View>
      {letters.map((letter) => <Letter key={letter.day} letter={letter} checked={checked[letter.day]} scale={one} room="pile"/>)}
      <View aria-hidden style={wide && styles.inner}><T kind="smallStrong" style={styles.foot}>Midnight</T></View>
    </View>
  );
}

const styles = StyleSheet.create({
  pile: { gap: 12 },
  letter: { backgroundColor: PAPER, borderWidth: 2, borderColor: COAL },
  beside: { flexDirection: 'row' },
  main: { flex: 1 },
  end: { width: LAST, borderLeftWidth: 2, borderColor: COAL, paddingHorizontal: 14, paddingVertical: 12, justifyContent: 'center' },
  last: { width: LAST },
  lastHead: { paddingLeft: 16 },
  inner: { marginRight: LAST },
  under: { borderTopWidth: 1.5, borderColor: COAL, paddingHorizontal: 8, paddingVertical: 6 },
  sheet: { paddingTop: 12, paddingHorizontal: 14 },
  high: { marginTop: 10, paddingHorizontal: 12, paddingVertical: 10 },
  edge: { borderBottomWidth: 2, borderColor: COAL },
  clock: { position: 'absolute', top: -7, marginLeft: -15 },
  halves: { flexDirection: 'row' },
  half: { width: '50%', paddingHorizontal: 12, paddingVertical: 8, gap: 4 },
  wideHalf: { paddingHorizontal: 18, paddingVertical: 10 },
  right: { width: '50%', paddingBottom: 8 },
  words: { width: '100%', paddingBottom: 2, gap: 2 },
  name: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', columnGap: 7 },
  heads: { paddingVertical: 0, flexDirection: 'row', flexWrap: 'wrap', columnGap: 18, rowGap: 2 },
  keyed: { columnGap: 14 },
  shrink: { flexShrink: 1 },
  key: { flexShrink: 1, flexDirection: 'row', alignItems: 'center', gap: 6 },
  keys: { gap: 4, paddingHorizontal: 12, paddingTop: 6 },
  pair: { flexDirection: 'row', flexWrap: 'wrap', columnGap: 18 },
  hidden: { position: 'absolute', width: 1, height: 1, overflow: 'hidden', opacity: 0 },
  off: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  miss: { flex: 1, gap: 1 },
  midnight: { position: 'absolute', top: 0, bottom: 0, left: '50%', width: 3, marginLeft: -1.5 },
  foot: { textAlign: 'center' },
});
