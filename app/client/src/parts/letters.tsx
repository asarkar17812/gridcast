// The saved forecasts as letters, one report for each day. The striped edge is time: the end of the day before, midnight, and the day
// that is forecast. Its curve stands under the day's own hours, and beside it how far off the forecast was.
import { StyleSheet, View } from 'react-native';
import Svg, { Circle, Path, Rect } from 'react-native-svg';

import type { Letter as Data } from '../api';
import type { Checked } from '../check';
import { lightAt } from '../street/light';
import { stripes } from '../street/stripes';
import { COAL, DRAWN, PAPER, RED, STRIPE, TEAL, useRoom, YELLOW } from '../theme';
import { COMES, T } from './basics';
import { Backups } from './daily';
import { Score } from './score';
import { KINDS, Mark, whole } from './window';

const EVE = 16; // hours of the day before on a wide letter's edge. A narrow one has room for all 24

/** The pens of the two other forecasts: the operator's is dashed, and the simple rule's dotted, each with an edge that keeps it clear of the band. */
const PENS = {
  operator: [[PAPER, 4.4], [TEAL, 2.4]].map(([stroke, strokeWidth]) => ({ stroke: stroke as string, strokeWidth, strokeDasharray: '9 5' })),
  simple: [[COAL, 4.6], [PAPER, 2.8]].map(([stroke, strokeWidth]) => ({ stroke: stroke as string, strokeWidth, strokeDasharray: '0.1 8', strokeLinecap: 'round' as const })),
};

/** The day's forecast, under the hours of the letter's edge, and over it the two others and what the city used. */
function Curve({ band, used, others, low, high, height, every }: Pick<Data, 'used' | 'others'> & Scale & { band: NonNullable<Data['band']>; height: number; every?: number }) {
  const at = (mw: number) => (100 * (high - mw)) / (high - low), y = (mw: number) => at(mw).toFixed(1);
  const line = (level: number) => band.map((hour, i) => `${i} ${y(hour[level])}`);
  const area = `M${[...line(2), ...line(0).reverse()].join('L')}Z`;
  const pen = { stroke: COAL, vectorEffect: 'non-scaling-stroke', strokeLinejoin: 'round' } as const;
  const over = (hours?: (number | null)[]) => hours?.map((mw, i) => (mw === null ? '' : `${i && hours[i - 1] !== null ? 'L' : 'M'}${i} ${y(mw)}`)).join('');
  const real = over(used ?? undefined), [operator, simple] = [0, 1].map((which) => over(others?.map((hour) => hour && hour[which])));
  return (
    <Svg width="100%" height={height} viewBox={`0 -4 ${band.length - 1} 108`} preserveAspectRatio="none" aria-hidden>
      <Path d={area} fill={YELLOW}/>
      {every && <Path d={stripes(band.map((hour) => hour[0]), band.map((hour) => hour[2]), every, (hour) => hour, at)} fill={STRIPE}/>}
      <Path d={area} fill="none" strokeWidth={1} {...pen}/>
      <Path d={`M${line(1).join('L')}`} fill="none" strokeWidth={1.8} {...pen}/>
      {operator && PENS.operator.map((own) => <Path key={own.stroke} d={operator} fill="none" {...pen} {...own}/>)}
      {simple && PENS.simple.map((own) => <Path key={own.stroke} d={simple} fill="none" {...pen} {...own}/>)}
      {real && [[PAPER, 4.4], [RED, 2.4]].map(([color, wide]) => <Path key={color} d={real} fill="none" {...pen} stroke={color as string} strokeWidth={wide}/>)}
    </Svg>
  );
}

/** What the yellow band and the lines are. */
const SWATCH = 'M1 6Q9 -1 15 3T29 2V10Q21 15 15 11T1 13Z';
const NAMES = { band: "Gridcast's likely range", used: 'What the city used', operator: 'Grid operator, NYISO', simple: 'Simple rule' };
const Key = ({ of, color, afterward }: { of: keyof typeof NAMES; color?: string; afterward?: boolean }) => (
  <View style={styles.key}>
    <Svg width={30} height={14} viewBox="0 0 30 14" aria-hidden>
      {of === 'band' ? <><Path d={SWATCH} fill={YELLOW}/>{afterward && <Path d="M4 11.8L7 2.8H10L7 11ZM11 10L14 2.7L17 4L14 10.5ZM18 12.3L21 4.5H24L21 12.8Z" fill={STRIPE}/>}<Path d={SWATCH} fill="none" stroke={COAL} strokeWidth={1}/><Path d="M1 9.5Q9 3 15 7T29 6" fill="none" stroke={COAL} strokeWidth={1.4}/></>
        : of !== 'used' ? PENS[of].map((own) => <Path key={own.stroke} d="M3 7H28" fill="none" {...own}/>)
        : [[PAPER, 5.6], [RED, 2.8]].map(([paint, wide]) => <Path key={paint} d="M2 9Q9 3 15 7T28 6" fill="none" stroke={paint as string} strokeWidth={wide} strokeLinecap="round"/>)}
    </Svg>
    <T kind="small" color={color} style={styles.shrink}>{NAMES[of]}</T>
  </View>
);

const HOURS = Array.from({ length: 24 }, (_, clock) => ({ clock }));

/** The end of the day before, as many hours of it as there is room for, and the day itself, in the colours of the sky. */
const Edge = ({ sunrise, sunset, before }: Data & { before: number }) => (
  <View aria-hidden style={styles.edge}>
    <Svg width="100%" height={16} viewBox={`0 0 ${before + 24} 1`} preserveAspectRatio="none">
      {[...HOURS.slice(-before), ...HOURS].map(({ clock }, i) => <Rect key={i} x={i} width={1.05} height={1} fill={lightAt({ month: 1, sunrise, sunset, hours: HOURS }, clock).sky}/>)}
    </Svg>
  </View>
);

/** A clock on the edge, where and when the forecast was saved. */
function Clock({ at, before }: { at: number; before: number }) {
  const hand = (part: number, long: number) => `M15 15L${(15 + long * Math.sin(2 * Math.PI * part)).toFixed(1)} ${(15 - long * Math.cos(2 * Math.PI * part)).toFixed(1)}`;
  return (
    <View aria-hidden style={[styles.clock, { left: `${(100 * Math.max(0, Math.min(at + before, before + 24))) / (before + 24)}%` }]}>
      <Svg width={30} height={30} viewBox="0 0 30 30">
        <Circle cx={15} cy={15} r={13} fill={PAPER} stroke={COAL} strokeWidth={2.6}/>
        <Path d={hand(at / 12, 6) + hand(at, 9)} stroke={COAL} strokeWidth={2.4} strokeLinecap="round"/>
      </Svg>
    </View>
  );
}

/** The date with the marks of its kinds, and when the forecast was saved and made public. Where the score lies further down, its main number
    stands beside the date. */
function Head({ letter: { title, kinds, saved, public: shown, backup, band, score, trial }, checked, large, off }: { letter: Data; checked?: Checked[string]; large: boolean; off: boolean }) {
  const far = off && (score ?? trial);
  return (
    <View style={styles.few}>
      <View style={styles.name}>
        <T kind={large ? 'sign' : 'phoneSign'} color={COAL} role="heading" aria-level={3}>{title}</T>
        {kinds.map((kind) => <View key={kind} role="img" aria-label={KINDS[kind].name}><Mark of={kind} size={large ? 22 : 18}/></View>)}
        {far && <T kind={large ? 'unit' : 'phoneSign'} color={COAL} style={styles.far}>{far.gridcast}{'\u00a0'}MW off</T>}
      </View>
      {saved && (
        <T kind="small" color={COAL}>
          Saved {whole(saved.made)}{saved.in_time ? '' : ', too late'}. {!shown ? 'Not public yet.' : shown.in_time ? `Public ${whole(shown.when)}.` : `Made public late, on ${whole(shown.when.split(',')[0])}.`}
        </T>
      )}
      {!saved && band && <T kind="small" color={COAL}>Made afterward, in December 2026.</T>}
      {backup && <T kind="small" color={COAL}>{backup}</T>}
      {checked && <T kind="smallStrong" color={COAL} style={COMES}>{checked.good ? `Matches the list. Code\u00a0${checked.code.slice(0, 8)}` : "Its code doesn't match the list"}</T>}
    </View>
  );
}

/** The day's score, or why there is none. */
function Off({ letter: { score, trial, state, why, weather, over }, main, alone }: { letter: Data; main: boolean; alone: boolean }) {
  const far = score ?? trial, soon = over ? 'No score yet.' : 'The score comes once the day is over, usually the next morning.';
  return (
    <View style={styles.few}>
      {far && main && <T kind="unit" color={COAL}>{far.gridcast} MW off on average</T>}
      {far && alone && <T kind="small" color={COAL}>Average miss in megawatts. <T kind="smallStrong" color={COAL}>Lower&nbsp;is&nbsp;better.</T></T>}
      {far && <Score score={far}/>}
      {state === 'practice' ? <T kind="small" color={COAL}>{why} {trial ? "It doesn't count." : soon}</T> : !score && <T kind="small" color={COAL}>{why ?? soon}</T>}
      {over && weather && <T kind="small" color={COAL}>{whole(weather)}</T>}
    </View>
  );
}

export type Scale = { low: number; high: number };
/** Letters beside each other share one scale, so a busy day stands higher. */
export function scaleOf(letters: Data[]): Scale {
  const all = letters.flatMap(({ band, used, others }) => [...(band ?? []).flat(), ...(used ?? []), ...(others ?? []).flat()]).filter((mw) => mw !== null);
  return { low: Math.min(...all), high: Math.max(...all) };
}

/** What the lines on some letters mean. */
function Keys({ letters, color, afterward }: { letters: Data[]; color?: string; afterward?: boolean }) {
  const others = letters.some((letter) => letter.others);
  return (
    <View style={styles.keys}>
      <Key of="band" color={color} afterward={afterward}/>
      {letters.some(({ used }) => used) && <Key of="used" color={color}/>}
      {others && <Key of="operator" color={color}/>}
      {others && <Key of="simple" color={color}/>}
    </View>
  );
}

const STRIP = 'The strip on top runs from the day before to the day itself. The clock marks when the forecast was saved.';

/** One day. A test on a past day has no clock and no sky, because nobody saved it before the day began. */
export function Letter({ letter, checked, scale, room, official, beside = false, told = false }: { letter: Data; checked?: Checked[string]; scale: Scale; room: 'pile' | 'card'; official: boolean;
  beside?: boolean; told?: boolean }) { // a card beside a house has less room, and what its numbers are may be told above it
  const alone = room === 'card', wide = useRoom(1000) && !alone, before = wide ? EVE : 24, { saved, band } = letter, afterward = official && !saved;
  const curve = band && (
    <View style={wide && styles.day}>
      <T kind="small" color={COAL} style={styles.inset}>{whole(letter.peak ?? '')}{!letter.used && (letter.score ?? letter.trial) ? ". The line of what the city used comes later, from another source." : ''}</T>
      <Curve {...{ band, used: letter.used, others: letter.others, ...scale }} height={wide ? 168 : 132} every={afterward ? (wide ? 0.5 : 0.75) : undefined}/>
    </View>
  );
  const off = <Off letter={letter} main={wide} alone={alone && !told}/>;
  return (
    <View role={alone ? undefined : 'listitem'} style={styles.letter}>
      {saved && <Edge {...letter} before={before}/>}
      {saved && <View aria-hidden style={[styles.midnight, { left: `${(100 * before) / (before + 24)}%` }]}/>}
      <View style={wide && styles.beside}>
        <View style={[styles.words, wide && styles.eve]}><Head letter={letter} checked={checked} large={wide || alone} off={!wide}/>{wide && off}</View>
        {curve}
      </View>
      {alone && band && <View style={[styles.words, styles.meaning]}><Keys letters={[letter]} color={COAL} afterward={afterward}/>{saved && !beside && <T kind="small" color={COAL}>{STRIP}</T>}</View>}
      {!wide && <View style={[styles.words, styles.under]}>{off}</View>}
      {saved && <Clock at={saved.hours} before={before}/>}
    </View>
  );
}

export function Letters({ letters, checked, official }: { letters: Data[]; checked: Checked; official: boolean }) {
  const wide = useRoom(1000), scale = scaleOf(letters), has = (what: (letter: Data) => unknown) => letters.some(what); // only what is there is explained
  return (
    <View style={styles.pile}>
      <View style={[styles.top, wide && styles.beside]}>
        <View style={wide && styles.eve}>
          {has(({ score, trial }) => score ?? trial) && <T kind="small">Average miss in megawatts. <T kind="smallStrong">Lower&nbsp;is&nbsp;better.</T></T>}
          {has(({ saved }) => saved) && <T kind="small">{STRIP}</T>}
        </View>
        <View style={wide && styles.lines}>{has(({ band }) => band) && <Keys letters={letters} afterward={official && letters.every(({ saved }) => !saved)}/>}</View>
      </View>
      <View role="list" aria-label="Saved forecasts, newest first" style={styles.pile}>
        {letters.map((letter) => <Backups key={letter.day} when={official && letter.day < '2027'}><Letter letter={letter} checked={checked[letter.day]} scale={scale} room="pile" official={official}/></Backups>)}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  pile: { gap: 16 },
  top: { gap: 10 },
  letter: { ...DRAWN, backgroundColor: PAPER, borderWidth: 2, borderColor: COAL },
  beside: { flexDirection: 'row', gap: 0 },
  eve: { width: `${(100 * EVE) / (EVE + 24)}%`, paddingRight: 28 },
  day: { flex: 1, paddingTop: 10, paddingBottom: 8 },
  lines: { flex: 1, justifyContent: 'flex-end' },
  words: { gap: 10, paddingHorizontal: 14, paddingVertical: 12 },
  inset: { paddingHorizontal: 14 },
  meaning: { paddingVertical: 10, gap: 6 },
  under: { borderTopWidth: 1.5, borderColor: COAL },
  edge: { borderBottomWidth: 2, borderColor: COAL },
  clock: { position: 'absolute', top: -7, marginLeft: -15 },
  midnight: { position: 'absolute', top: 0, height: 16, width: 3, marginLeft: -1.5, backgroundColor: PAPER },
  far: { marginLeft: 'auto' },
  name: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', columnGap: 7 },
  shrink: { flexShrink: 1 },
  key: { flexShrink: 1, flexDirection: 'row', alignItems: 'center', gap: 6 },
  keys: { flexDirection: 'row', flexWrap: 'wrap', columnGap: 18, rowGap: 2 },
  few: { gap: 4 },
});
