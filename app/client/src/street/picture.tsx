// The first screen of the forecast and of the live page: the street, the chart above it, and the slider below the hours.
import { usePathname } from 'expo-router';
import { type ReactNode, useEffect, useMemo, useRef, useState } from 'react';
import { type DimensionValue, type GestureResponderEvent, type KeyDownEvent, Platform, StyleSheet, useWindowDimensions, View } from 'react-native';
import Svg, { Circle, Path } from 'react-native-svg';

import type { Hour } from '../api';
import { T } from '../parts/basics';
import { COAL, GLOW, PAPER, RED, ROAD, TEAL, useGutter, useTextScale, useWide, YELLOW } from '../theme';
import { type Light, lightAt, mix, setAbove, type Skies, topOf } from './light';
import { between, Moment, useMoment } from './moment';
import { frame, type Frame, near, Scene, type Shown } from './scene';

export const mw = (value: number) => value.toLocaleString('en-US');
/** To the nearest 10. The band is too wide for the last digit to mean anything. The table has it. */
export const about = (value: number) => mw(Math.round(value / 10) * 10);
export const called = ({ clock, name }: Pick<Hour, 'clock' | 'name'>) => (clock === 12 ? 'Noon' : name);

const LEVELS = ['q05', 'q25', 'q50', 'q75', 'q95', 'baseline', 'outcome'] as const;

/** Another day's numbers don't jump into place: the line and its band move there. */
function useMorph(hours: Hour[], still: boolean) {
  const [shown, setShown] = useState(hours);
  const seen = useRef(hours), from = useRef(hours);
  useEffect(() => {
    if (hours === seen.current) return undefined;
    seen.current = hours;
    const start = from.current, way = new Moment(0);
    way.still = still || start.length !== hours.length;
    const watch = way.subscribe(() => setShown(from.current = way.at >= 1 ? hours : hours.map((hour, i) => ({
      ...hour, ...Object.fromEntries(LEVELS.filter((level) => hour[level] !== undefined).map((level) => [level, between([start[i][level] ?? hour[level]!, hour[level]!], way.at)])),
    }))));
    way.glide(1, 550);
    return () => { way.stop(); watch(); };
  }, [hours, still]);
  return shown.length === hours.length ? shown : hours;
}

/** The colour of words on the sky, right now. */
const useInk = (moment: Moment, lights: Light[]) => useMoment(moment, (at) => lights[near(at, lights)].ink);

const Key = ({ of }: { of: 'band' | 'outcome' | 'operator' }) => (
  <View style={[styles.key, of === 'band' ? styles.band : [styles.thin, { backgroundColor: of === 'outcome' ? RED : TEAL }]]}/>
);

/** The chosen moment in numbers. The slider says the same to a screen reader. */
function Reading({ hours, moment, shown, lights, when }: { hours: Hour[]; moment: Moment; shown: Shown; lights: Light[]; when: (at: number) => string }) {
  const wide = useWide();
  const ink = useInk(moment, lights);
  const back = useMoment(moment, (at) => { const light = lights[near(at, lights)]; return wide && light.falls === 'rain' ? light.sky : ''; });
  const value = (level: (typeof LEVELS)[number]) => (at: number) => about(between(hours.map((hour) => hour[level] ?? 0), at));
  const title = useMoment(moment, when), middle = useMoment(moment, value('q50'));
  const lines: [name: string, value: string, of: 'band' | 'outcome' | 'operator'][] = [
    ['Likely', useMoment(moment, (at) => `${value('q05')(at)} to ${value('q95')(at)}`), 'band'],
    ['What happened', useMoment(moment, value('outcome')), 'outcome'],
    ['Grid operator', useMoment(moment, value('baseline')), 'operator'],
  ];
  const figure = <T kind={wide ? 'huge' : 'phoneHuge'} color={ink} style={styles.figures}>{middle}<T kind="unit" color={ink}>{' MW'}</T></T>;
  const keys = lines.filter(([, , of]) => of === 'band' || shown[of]).map(([name, text, of]) => (
    <View key={name} style={styles.keyLine}><Key of={of}/><T kind={wide ? 'body' : 'small'} color={ink} style={styles.figures}>{name} {text}</T></View>
  ));
  return (
    <View aria-hidden style={back !== '' && { backgroundColor: back }}>
      <T kind="strong" color={ink}>{title}</T>
      {wide ? <>{figure}{keys}</> : <View style={styles.beside}>{figure}<View>{keys}</View></View>}
    </View>
  );
}

/** Words on the picture, around a point. */
function Label({ x, y, width, kind = 'small', color, back, children }: { x: number; y: number; width: number; kind?: 'small' | 'smallStrong' | 'body'; color: string; back?: string; children: ReactNode }) {
  return <View style={[styles.label, { left: x - width / 2, top: y, width }]}><T kind={kind} color={color} style={[styles.middle, back !== undefined && { backgroundColor: back, paddingHorizontal: 4 }]}>{children}</T></View>;
}

/** The chosen hour's name moves with the slider. */
function ChosenHour({ at, hours, moment, y }: { at: Frame; hours: Hour[]; moment: Moment; y: number }) {
  const scale = useTextScale();
  const x = at.x(useMoment(moment, (now) => now)), name = useMoment(moment, (now) => called(hours[near(now, hours)])), half = 34 * scale;
  return <Label kind="smallStrong" x={Math.max(half, Math.min(x, at.width - half))} y={y} width={90 * scale} color="#ffffff">{name}</Label>;
}

function Labels({ at, hours, moment, lights, shown, note }: { at: Frame; hours: Hour[]; moment: Moment; lights: Light[]; shown: Shown; note?: Note }) {
  const scale = useTextScale();
  const hour = useMoment(moment, (now) => near(now, hours));
  const { narrow, x, y } = at, light = lights[hour], { ink } = light;
  const real = (each: Hour, otherwise: number) => (shown.outcome ? each.outcome ?? otherwise : otherwise);
  const most = (from: number, to: number) => Math.max(...hours.slice(from, to).map((each) => Math.max(each.q95, real(each, 0))));
  const least = (from: number, to: number) => Math.min(...hours.slice(from, to).map((each) => Math.min(each.q05, real(each, 99999))));
  const calm = Math.max(...hours.map((each) => each.q95)) < 7500; // the line stays low all day
  const line = 20 * scale, every = narrow ? 6 : 3, apart = (narrow ? 46 : 60) * scale;
  const foot = at.street + at.strip + 4;
  const evening = hours.length - 4, low = least(evening - 2, evening + 3);
  const back = light.falls === 'rain' ? light.sky : undefined;
  return (
    <View aria-hidden style={StyleSheet.absoluteFill} pointerEvents="none">
      {[10000, 8000, 6000].map((value) => {
        const words = mw(value) + (value === 10000 ? ' MW' : '');
        const middle = narrow && value === 8000 && !calm; // the band is in the way at the right
        return middle ? <Label key={value} x={x(13.6) + 20} y={y(value) + 2} width={70 * scale} color={ink}>{words}</Label>
          : <T key={value} kind="small" color={ink} style={[styles.free, narrow && value === 6000 && calm ? { left: 16 } : { right: narrow ? 8 : 16 }, { top: narrow && value === 10000 ? y(value) + 2 : y(value) - line - 1 }]}>{words}</T>;
      })}
      {narrow
        ? <Label x={calm ? x(8.4) : 80 * scale} y={calm ? Math.min(y(most(4, 17)) - line - 8, y(6000) - 2 * line - 4) : y(least(0, 8)) + 8} width={(calm ? 250 : 140) * scale} color={ink} back={back}>9 times in 10 it lands in the band</Label>
        : <Label kind="body" x={x(calm ? 12.5 : 13.6)} y={calm ? y(most(9, 17)) - 62 * scale : y(least(11, 17)) + 16} width={280 * scale} color={ink} back={back}>9 times out of 10, the real number should land in the yellow band.</Label>}
      {note && !narrow && <Label kind="smallStrong" x={x(note.hour)} y={low < 5600 ? y(most(evening - 3, evening + 3)) - 42 : y(least(note.hour - 2, note.hour + 3)) + 14} width={240 * scale} color={ink} back={back}>{note.text}</Label>}
      {hours.map((each, i) => each.clock % every === 0 && each.clock !== hours[i - 1]?.clock && Math.abs(x(i) - x(hour)) > apart
        && <Label key={i} x={Math.max(x(i), 26 * scale)} y={foot} width={70 * scale} color={PAPER}>{called(each)}</Label>)}
      <ChosenHour at={at} hours={hours} moment={moment} y={foot}/>
    </View>
  );
}

const THUMB = 52;

/** The slider below the hours. Its thumb is the sun by day and the moon by night. */
function Slider({ at, hours, moment, lights, spoken, onMove }: { at: Frame; hours: Hour[]; moment: Moment; lights: Light[]; spoken: (hour: Hour) => string; onMove: () => void }) {
  const now = useMoment(moment, (value) => value), hour = near(now, hours), last = hours.length - 1, light = lights[hour];
  const goal = useRef<number>(undefined); // where the last key press leads, while the thumb is still on its way
  const go = (to: number, duration = 160) => {
    onMove();
    goal.current = Math.max(0, Math.min(to, last));
    moment.glide(goal.current, duration, () => { goal.current = undefined; });
  };
  const finger = ({ nativeEvent }: GestureResponderEvent) => at.hourAt(nativeEvent.pageX);
  const keys = Platform.OS !== 'web' ? {} : {
    tabIndex: 0 as const,
    onKeyDown: (event: KeyDownEvent) => {
      const from = goal.current ?? hour;
      const to = { ArrowRight: from + 1, ArrowUp: from + 1, ArrowLeft: from - 1, ArrowDown: from - 1, PageUp: from + 3, PageDown: from - 3, Home: 0, End: last }[event.nativeEvent.key];
      if (to === undefined) return;
      event.preventDefault();
      go(to);
    },
  };
  const r = 16;
  return (
    <View style={[styles.slider, { top: at.height - THUMB - 2 }, Platform.OS === 'web' && ({ cursor: 'grab', touchAction: 'pan-y', userSelect: 'none' } as object)]}
      onStartShouldSetResponder={() => true} onResponderTerminationRequest={() => false}
      onResponderGrant={(event) => { onMove(); const to = finger(event); if (Math.abs(to - moment.at) > 0.8) moment.glide(to, 220); }}
      onResponderMove={(event) => moment.set(finger(event))}
      onResponderRelease={(event) => go(near(finger(event), hours))}>
      <View aria-hidden style={[styles.track, { left: at.x(0), right: at.width - at.x(last) }]}/>
      {hours.map((each, i) => <View key={i} aria-hidden style={[styles.tick, { left: at.x(i) - 1 }, each.clock % 6 === 0 && styles.long]}/>)}
      <View accessible role="slider" aria-label="Hour of the day" aria-valuemin={0} aria-valuemax={last} aria-valuenow={hour} aria-valuetext={spoken(hours[hour])}
        accessibilityActions={[{ name: 'increment' }, { name: 'decrement' }]}
        onAccessibilityAction={(event) => go(hour + (event.nativeEvent.actionName === 'increment' ? 1 : -1))}
        style={[styles.thumb, { left: at.x(now) - THUMB / 2 }]} {...keys}>
        <Svg width={THUMB} height={THUMB} viewBox="-26 -26 52 52" aria-hidden>
          <Circle r={r + 4} fill={PAPER}/>
          <Circle r={r} fill={light.moon ? '#fffbe8' : light.clouds ? '#b9c4be' : YELLOW} stroke={COAL} strokeWidth={2.6}/>
          {light.moon && <Path d={`M${r * 0.25} ${1.6 - r}A${r - 1.4} ${r - 1.4} 0 0 1 ${r * 0.25} ${r - 1.6}A${r * 1.25} ${r * 1.25} 0 0 0 ${r * 0.25} ${1.6 - r}Z`} fill="#b8c4b8"/>}
          <Path d="M-4 -5l-5 5l5 5M4 -5l5 5l-5 5" fill="none" stroke={COAL} strokeWidth={2.4} strokeLinecap="round" strokeLinejoin="round"/>
        </Svg>
      </View>
    </View>
  );
}

/** Tells the bar above the picture which colour the sky has, while this is the screen that shows. */
function Above({ moment, lights, here }: { moment: Moment; lights: Light[]; here: boolean }) {
  const last = lights.length - 1;
  const back = useMoment(moment, (at) => {
    const hour = Math.max(0, Math.min(Math.floor(at), last));
    return mix(topOf(lights[hour]), topOf(lights[Math.min(hour + 1, last)]), at - hour);
  });
  const ink = useInk(moment, lights);
  useEffect(() => { if (here) setAbove(back, ink); }, [here, back, ink]);
  return null;
}

// On the website a style may say how high the window is, which holds before any script has run.
const tall = (wide: boolean, window: number) => (Platform.OS === 'web'
  ? (wide ? 'clamp(600px, calc(100svh - 176px), 830px)' : 'clamp(590px, calc(100svh - 196px), 730px)') as DimensionValue
  : Math.max(wide ? 600 : 590, Math.min(window - (wide ? 176 : 196), wide ? 830 : 730)));

type Note = { hour: number; text: string }; // words beside the curve, at some hour. A phone has no room for them
export type Board = { title: string; text: string; short: ReactNode }; // the billboard. A phone has room only for something short

export function Picture({ path, title, lead, hours, skies, moment, until, shown, still, when, spoken, onMove, board, note }: {
  path: string; title: string; lead?: string; hours: Hour[]; skies: Skies; moment: Moment; until: Moment; shown: Shown; still: boolean;
  when: (at: number) => string; spoken: (hour: Hour) => string; onMove: () => void; board: Board; note?: Note;
}) {
  const wide = useWide(), gutter = useGutter();
  const scale = useTextScale();
  const window = useWindowDimensions();
  const roomy = scale < 1.3, inside = wide && roomy; // otherwise the numbers stand above the chart, not in it
  const [box, setBox] = useState<{ width: number; height: number }>();
  const [head, setHead] = useState<number>();
  const now = useMorph(hours, still), count = now.length;
  const at = useMemo(() => (box && head !== undefined
    ? frame(box.width, box.height, head + (wide ? 40 : 12), count, !wide, (wide ? 18 : 16) + 24 * scale + THUMB + 4) : undefined), [box, head, count, wide, scale]);
  const lights = useMemo(() => skies.hours.map((_, i) => lightAt(skies, i, shown.outcome)), [skies, shown.outcome]);
  const here = usePathname() === path;
  const ink = useInk(moment, lights), sky = useMoment(moment, (value) => lights[near(value, lights)].sky);
  const reading = <Reading hours={now} moment={moment} shown={shown} lights={lights} when={when}/>;
  const pressed = useRef(0);
  return (
    <View {...({ dataSet: { street: '' } } as object)} style={[styles.picture, { backgroundColor: sky, minHeight: tall(wide, window.height) }]}
      onLayout={({ nativeEvent: { layout } }) => setBox((old) => (old?.width === layout.width && old.height === layout.height ? old : { width: layout.width, height: layout.height }))}>
      <Above moment={moment} lights={lights} here={here}/>
      {at && <Scene at={at} hours={now} skies={skies} lights={lights} moment={moment} shown={shown} until={until} still={still} sign={roomy} here={here}/>}
      <View style={[styles.head, wide && styles.headWide, { paddingHorizontal: gutter }]} onLayout={({ nativeEvent: { layout } }) => setHead(layout.height)}>
        {!wide && <T kind="phoneLarge" color={ink}>Gridcast</T>}
        <T kind={wide ? 'title' : 'phoneTitle'} color={ink} style={!wide && styles.narrowTitle}>{title}</T>
        {lead && <T kind={wide ? 'lead' : 'small'} color={ink}>{lead}</T>}
        {!roomy && <T kind="strong" color={ink}>{board.title}. {board.text}</T>}
        {!inside && <View style={styles.above}>{reading}</View>}
      </View>
      <View style={[styles.air, !roomy && styles.lowAir]} onStartShouldSetResponder={() => true}
        onResponderGrant={({ nativeEvent }) => { pressed.current = nativeEvent.pageX; }}
        onResponderRelease={({ nativeEvent }) => {
          if (!at || Math.abs(nativeEvent.pageX - pressed.current) > 8) return;
          onMove();
          moment.glide(Math.round(at.hourAt(nativeEvent.pageX)), 320);
        }}/>
      {at && <Labels at={at} hours={now} moment={moment} lights={lights} shown={shown} note={note}/>}
      {at && inside && <View pointerEvents="none" style={[styles.reading, { left: gutter, top: at.top - 8 }]}>{reading}</View>}
      {at && roomy && (
        <View style={[styles.sign, !wide && styles.smallSign, { left: at.sign.x + (wide ? 16 : 11), top: at.sign.y + 4, width: at.sign.w - (wide ? 24 : 14), height: at.sign.h - 8 }]}>
          <T kind={at.sign.w > 230 ? 'sign' : 'phoneSign'} color={COAL}>{board.title}</T>
          {at.sign.w > 230 ? <T kind="small" color={COAL}>{board.text}</T> : <View style={styles.short}>{board.short}</View>}
        </View>
      )}
      {at && <Slider at={at} hours={now} moment={moment} lights={lights} spoken={spoken} onMove={onMove}/>}
    </View>
  );
}

const styles = StyleSheet.create({
  picture: { overflow: 'hidden' },
  head: { paddingTop: 8, gap: 2 },
  headWide: { paddingTop: 4, gap: 6 },
  narrowTitle: { marginTop: 4 },
  air: { flexGrow: 1, flexShrink: 0, minHeight: 440 },
  lowAir: { minHeight: 520 },
  reading: { position: 'absolute' },
  above: { marginTop: 10 },
  beside: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', columnGap: 16, minHeight: 44 },
  figures: { fontVariant: ['tabular-nums'] },
  keyLine: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  key: { width: 20, height: 14, borderWidth: 1.5, borderColor: COAL },
  band: { backgroundColor: YELLOW, borderTopWidth: 4, borderBottomWidth: 4, borderTopColor: GLOW, borderBottomColor: GLOW, borderLeftColor: GLOW, borderRightColor: GLOW },
  thin: { height: 7, borderColor: '#ffffff' },
  label: { position: 'absolute', alignItems: 'center' },
  middle: { textAlign: 'center' },
  free: { position: 'absolute' },
  sign: { position: 'absolute', justifyContent: 'center', gap: 3 },
  smallSign: { justifyContent: 'flex-start', paddingTop: 5, gap: 0 },
  short: { marginTop: -8 },
  slider: { position: 'absolute', left: 0, right: 0, height: THUMB, backgroundColor: ROAD },
  track: { position: 'absolute', top: THUMB / 2 - 2, height: 4, borderRadius: 2, backgroundColor: '#8f9992' },
  tick: { position: 'absolute', top: THUMB / 2 - 5, width: 2, height: 10, backgroundColor: '#8f9992' },
  long: { top: THUMB / 2 - 9, height: 18 },
  thumb: { position: 'absolute', top: 0, width: THUMB, height: THUMB, borderRadius: THUMB / 2 },
});
