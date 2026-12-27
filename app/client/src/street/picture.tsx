// The first screen of the forecast and of the live page: the street, the chart above it, and the slider below the hours.
import { usePathname } from 'expo-router';
import { type ReactNode, type Ref, useEffect, useMemo, useRef, useState } from 'react';
import { type DimensionValue, type GestureResponderEvent, type KeyDownEvent, Platform, StyleSheet, useWindowDimensions, View, type ViewInstance } from 'react-native';
import Svg, { Circle, Path } from 'react-native-svg';

import type { Hour } from '../api';
import { Quiet, T } from '../parts/basics';
import { COAL, PALE, PAPER, RED, ROAD, TEAL, useGutter, useScreenKnown, useTextScale, useWide, YELLOW } from '../theme';
import { type Light, lightAt, mix, setAbove, type Skies, topOf } from './light';
import { between, Moment, useMoment } from './moment';
import { PAINTS } from './plan';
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

/** A colour of the sky right now, between those of two hours. */
function blend(lights: Light[], at: number, of: (light: Light) => string) {
  const hour = Math.max(0, Math.min(Math.floor(at), lights.length - 1));
  return mix(of(lights[hour]), of(lights[Math.min(hour + 1, lights.length - 1)]), at - hour);
}

/** Rain runs behind the words on the picture, so there they stand on a piece of sky. */
const useDry = (moment: Moment, lights: Light[]) => useMoment(moment, (at) => (
  [Math.floor(at), Math.ceil(at)].some((hour) => lights[hour]?.falls === 'rain') ? blend(lights, at, ({ sky }) => sky) : ''));

const Key = ({ of }: { of: 'band' | 'outcome' | 'operator' }) => (
  <View style={[styles.key, of === 'band' ? styles.band : [styles.thin, { backgroundColor: of === 'outcome' ? RED : TEAL }]]}/>
);

/** The chosen moment in numbers. The slider says the same to a screen reader. */
function Reading({ hours, moment, shown, lights, when }: { hours: Hour[]; moment: Moment; shown: Shown; lights: Light[]; when: (at: number) => string }) {
  const wide = useWide();
  const known = useScreenKnown(), small = useWindowDimensions().width < 360 && known;
  const ink = useInk(moment, lights), dry = useDry(moment, lights);
  const value = (level: (typeof LEVELS)[number]) => (at: number) => about(between(hours.map((hour) => hour[level] ?? 0), at));
  const title = useMoment(moment, when), middle = useMoment(moment, value('q50'));
  const lines: [name: string, value: string, of: 'band' | 'outcome' | 'operator'][] = [
    ['Likely', useMoment(moment, (at) => `${value('q05')(at)} to ${value('q95')(at)}`), 'band'],
    ['What happened', useMoment(moment, value('outcome')), 'outcome'],
    ['Grid operator', useMoment(moment, value('baseline')), 'operator'],
  ];
  const figure = <T kind={wide ? 'huge' : small ? 'phoneLarge' : 'phoneHuge'} color={ink} style={styles.figures}>{middle}<T kind="unit" color={ink}>{' MW'}</T></T>;
  const keys = lines.filter(([, , of]) => of === 'band' || shown[of]).map(([name, text, of]) => (
    <View key={name} style={styles.keyLine}><Key of={of}/><T kind={wide ? 'body' : 'small'} color={ink} style={styles.figures}>{name} {text}</T></View>
  ));
  return (
    <View aria-hidden style={wide && dry !== '' && { backgroundColor: dry }}>
      <T kind={wide ? 'strong' : 'smallStrong'} color={ink}>{title}</T>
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

function Labels({ at, hours, moment, lights, shown, note, busy }: { at: Frame; hours: Hour[]; moment: Moment; lights: Light[]; shown: Shown; note?: Note; busy?: number | null }) {
  const scale = useTextScale();
  const hour = useMoment(moment, (now) => near(now, hours));
  const { narrow, x, y } = at, ink = useInk(moment, lights), back = useDry(moment, lights) || undefined;
  const real = (each: Hour, otherwise: number) => (shown.outcome ? each.outcome ?? otherwise : otherwise);
  const most = (from: number, to: number) => Math.max(...hours.slice(from, to).map((each) => Math.max(each.q95, real(each, 0))));
  const least = (from: number, to: number) => Math.min(...hours.slice(from, to).map((each) => Math.min(each.q05, real(each, 99999))));
  const calm = Math.max(...hours.map((each) => each.q95)) < 7500; // the line stays low all day
  const line = 20 * scale, every = narrow ? 6 : 3, apart = (narrow ? 46 : 60) * scale;
  const foot = at.street + at.strip + 4;
  const evening = hours.length - 4, low = least(evening - 2, evening + 3);
  let above = y(most(9, 17)) - 62 * scale; // where the words stand over a low line, clear of the scale's
  if (y(8000) > above - 4 && y(8000) < above + 52 * scale) above = y(8000) - 56 * scale;
  return (
    <View aria-hidden style={StyleSheet.absoluteFill} pointerEvents="none">
      {[10000, 8000, 6000].map((value) => {
        const words = mw(value) + (value === 10000 ? ' MW' : '');
        const middle = narrow && value === 8000 && !calm; // the band is in the way at the right
        return middle ? <Label key={value} x={x(13.6) + 20} y={y(value) + 2} width={70 * scale} color={ink}>{words}</Label>
          : <T key={value} kind="small" color={ink} style={[styles.free, narrow && value === 6000 && calm ? { left: 16 } : { right: narrow ? 8 : 16 }, { top: narrow && value === 10000 ? y(value) + 2 : y(value) - line - 1 }]}>{words}</T>;
      })}
      {narrow
        ? calm ? <Label x={x(8.4)} y={Math.min(y(most(4, 17)) - line - 8, y(6000) - 2 * line - 4)} width={260 * scale} color={ink} back={back}>The band should hold 9 hours in 10</Label>
          : <T kind="small" color={ink} style={[styles.free, { left: 16, top: y(10000) + 6, width: Math.min(170, at.width * 0.43) * scale }]}>{busy ? `In 2026, the band held only ${busy}% on days this busy.` : 'The band should hold 9 hours in 10'}</T>
        : <Label kind="body" x={x(calm ? 12.5 : 13.6)} y={calm ? above : y(least(11, 17)) + 16} width={280 * scale} color={ink} back={back}>{busy ? `In 2026, the band held only ${busy}% of the time on days this busy.` : '9 times out of 10, the real number should land in the yellow band.'}</Label>}
      {note && !narrow && <Label kind="smallStrong" x={x(note.hour)} y={low < 5600 ? y(most(evening - 3, evening + 3)) - 42 : y(least(note.hour - 2, note.hour + 3)) + 14} width={240 * scale} color={ink} back={back}>{note.text}</Label>}
      {hours.map((each, i) => each.clock % every === 0 && each.clock !== hours[i - 1]?.clock && Math.abs(x(i) - x(hour)) > apart
        && <Label key={i} x={Math.max(x(i), 26 * scale)} y={foot} width={70 * scale} color={PAPER}>{called(each)}</Label>)}
      <ChosenHour at={at} hours={hours} moment={moment} y={foot}/>
    </View>
  );
}

const THUMB = 52;

/** Dragging sideways moves the hour, also when it begins on the picture. Up and down belongs to the page, which scrolls. */
function useHand(at: Frame | undefined, hours: Hour[], moment: Moment, onMove: () => void, thumb = 0) {
  const hand = useRef<{ x: number; y: number; apart: number; held: boolean; drags: boolean }>(undefined);
  if (!at) return {};
  const place = ({ nativeEvent }: GestureResponderEvent, apart = 0) => at.hourAt(nativeEvent.pageX + apart);
  return {
    onStartShouldSetResponder: () => true,
    onResponderTerminationRequest: () => !hand.current?.drags,
    onResponderGrant: ({ nativeEvent: { pageX, pageY } }: GestureResponderEvent) => {
      const apart = at.x(moment.at) - pageX, held = Math.abs(apart) <= thumb / 2;
      hand.current = { x: pageX, y: pageY, apart: held ? apart : 0, held, drags: false };
      if (held && moment.moving) { moment.stop(); onMove(); }
    },
    onResponderMove: (event: GestureResponderEvent) => {
      const now = hand.current, { pageX, pageY } = event.nativeEvent;
      if (!now) return;
      if (!now.drags) {
        const aside = Math.abs(pageX - now.x);
        if (aside < 5 || aside < Math.abs(pageY - now.y)) return;
        now.drags = true;
        onMove();
      }
      if (now.held) moment.set(place(event, now.apart));
      else moment.follow(place(event));
    },
    onResponderRelease: (event: GestureResponderEvent) => {
      const now = hand.current, { pageX, pageY } = event.nativeEvent;
      hand.current = undefined;
      if (now?.drags) moment.follow(near(place(event, now.apart), hours));
      else if (now && Math.hypot(pageX - now.x, pageY - now.y) < 10) { onMove(); moment.glide(near(place(event), hours), 280); }
    },
    onResponderTerminate: () => { hand.current = undefined; moment.follow(near(moment.bound, hours)); },
  };
}
const SIDEWAYS = Platform.OS === 'web' && ({ touchAction: 'pan-y', userSelect: 'none' } as object);

/** The slider below the hours. Its thumb is the sun by day and the moon by night. */
function Slider({ at, hours, moment, lights, label, spoken, onMove, ref }: {
  at: Frame; hours: Hour[]; moment: Moment; lights: Light[]; label: string; spoken: (hour: Hour) => string; onMove: () => void; ref?: Ref<ViewInstance>;
}) {
  const now = useMoment(moment, (value) => value), hour = near(now, hours), last = hours.length - 1, light = lights[hour];
  const hand = useHand(at, hours, moment, onMove, THUMB);
  const go = (to: number) => {
    onMove();
    moment.follow(near(to, hours));
  };
  const keys = Platform.OS !== 'web' ? {} : {
    tabIndex: 0 as const,
    onKeyDown: (event: KeyDownEvent) => {
      const from = near(moment.bound, hours);
      const to = { ArrowRight: from + 1, ArrowUp: from + 1, ArrowLeft: from - 1, ArrowDown: from - 1, PageUp: from + 3, PageDown: from - 3, Home: 0, End: last }[event.nativeEvent.key];
      if (to === undefined) return;
      event.preventDefault();
      go(to);
    },
  };
  const r = 16;
  return (
    <View style={[styles.slider, { top: at.height - THUMB - 2 }, SIDEWAYS, Platform.OS === 'web' && ({ cursor: 'grab' } as object)]} {...hand}>
      <View aria-hidden style={[styles.track, { left: at.x(0), right: at.width - at.x(last) }]}/>
      {hours.map((each, i) => <View key={i} aria-hidden style={[styles.tick, { left: at.x(i) - 1 }, each.clock % 6 === 0 && styles.long]}/>)}
      <View ref={ref} accessible role="slider" aria-label={label} aria-valuemin={0} aria-valuemax={last} aria-valuenow={hour} aria-valuetext={spoken(hours[hour])}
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

/** The billboard on the low roof. Where it is too small for its words, it has a question that opens it. */
function Billboard({ at, board }: { at: Frame; board: Board }) {
  const wide = useWide(), scale = useTextScale();
  const [open, setOpen] = useState(false);
  const { x, y, w, h } = at.sign, whole = w > 230 && h >= 112 * scale;
  const title = <T kind={w > 230 ? 'sign' : 'phoneSign'} color={COAL}>{board.title}</T>;
  if (whole) return <View style={[styles.sign, styles.wholeSign, { left: x + 16, top: y + 4, width: w - 24, height: h - 8 }]}>{title}<T kind="small" color={COAL}>{board.text}</T></View>;
  const place = open ? { left: x, bottom: at.height - y - h, width: wide ? Math.max(w, 330) : at.width - 2 * x } : { left: x, top: y, width: w, height: h };
  return (
    <View style={[styles.sign, styles.smallSign, open && styles.openSign, { paddingHorizontal: wide ? 12 : 10 }, place]}>
      {title}
      {open && <T kind="small" color={COAL} aria-live="polite">{board.text}</T>}
      <View style={open ? styles.openShort : w > 230 ? styles.short : styles.corner}><Quiet label={open ? 'Close' : board.ask} aria-label={open ? undefined : board.asks} kind="small" color={COAL} aria-expanded={open} onPress={() => setOpen(!open)}/></View>
    </View>
  );
}

/** Tells the bar above the picture which colour the sky has, while this is the screen that shows. */
function Above({ moment, lights, here }: { moment: Moment; lights: Light[]; here: boolean }) {
  const back = useMoment(moment, (at) => blend(lights, at, topOf));
  const ink = useInk(moment, lights);
  useEffect(() => { if (here) setAbove(back, ink); }, [here, back, ink]);
  return null;
}

// On the website a style may say how high the window is, which holds before any script has run.
const tall = (wide: boolean, window: number) => (Platform.OS === 'web'
  ? (wide ? 'clamp(600px, calc(100svh - 176px), 830px)' : 'clamp(560px, calc(100svh - 196px), 730px)') as DimensionValue
  : Math.max(wide ? 600 : 560, Math.min(window - (wide ? 176 : 196), wide ? 830 : 730)));

type Note = { hour: number; text: string }; // words beside the curve, at some hour. A phone has no room for them
export type Board = { title: string; text: string; ask: string; asks: string }; // the billboard, and the question that opens it: as seen, and in full

export function Picture({ path, title, lead, hours, skies, moment, until, shown, still, when, spoken, onMove, board, note, busy, slider }: {
  path: string; title: string; lead?: string; hours: Hour[]; skies: Skies; moment: Moment; until: Moment; shown: Shown; still: boolean;
  when: (at: number) => string; spoken: (hour: Hour) => string; onMove: () => void; board: Board; note?: Note;
  busy?: number | null; // on days this busy the band held less than it should: how often, in percent
  slider?: Ref<ViewInstance>;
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
  const hand = useHand(at, now, moment, onMove);
  return (
    <View testID="picture" style={[styles.picture, { backgroundColor: sky, minHeight: tall(wide, window.height) }]}
      onLayout={({ nativeEvent: { layout } }) => setBox((old) => (old?.width === layout.width && old.height === layout.height ? old : { width: layout.width, height: layout.height }))}>
      <Above moment={moment} lights={lights} here={here}/>
      {at && <Scene at={at} hours={now} skies={skies} lights={lights} moment={moment} shown={shown} until={until} still={still} sign={roomy} here={here}/>}
      <View testID="head" style={[styles.head, wide && styles.headWide, { paddingHorizontal: gutter }]} onLayout={({ nativeEvent: { layout } }) => setHead(layout.height)}>
        {!wide && <T kind="phoneLarge" color={ink}>Gridcast</T>}
        <T kind={wide ? 'title' : 'phoneTitle'} color={ink} style={!wide && styles.narrowTitle}>{title}</T>
        {lead && <T kind={wide ? 'lead' : 'small'} color={ink}>{lead}</T>}
        {!roomy && <T kind="strong" color={ink}>{board.title}. {board.text}</T>}
        {!inside && <View style={styles.above}>{reading}</View>}
      </View>
      <View style={[styles.air, wide && styles.wideAir, !roomy && styles.lowAir, SIDEWAYS]} {...hand}/>
      {at && <Labels at={at} hours={hours} moment={moment} lights={lights} shown={shown} note={note} busy={busy}/>}
      {at && inside && <View pointerEvents="none" style={[styles.reading, { left: gutter, top: at.top - 8 }]}>{reading}</View>}
      {at && roomy && <Billboard key={board.title + title} at={at} board={board}/>}
      {at && <Slider ref={slider} label={`${board.title}: hour of the day`} at={at} hours={now} moment={moment} lights={lights} spoken={spoken} onMove={onMove}/>}
    </View>
  );
}

const styles = StyleSheet.create({
  picture: { overflow: 'hidden' },
  head: { paddingTop: 8, gap: 2 },
  headWide: { paddingTop: 4, gap: 6 },
  narrowTitle: { marginTop: 4 },
  air: { flexGrow: 1, flexShrink: 0, minHeight: 388 },
  wideAir: { minHeight: 440 },
  lowAir: { minHeight: 520 },
  reading: { position: 'absolute' },
  above: { marginTop: 10 },
  beside: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', columnGap: 16, minHeight: 44 },
  figures: { fontVariant: ['tabular-nums'] },
  keyLine: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  key: { width: 20, height: 14, borderWidth: 1.5, borderColor: COAL },
  band: { backgroundColor: YELLOW, borderTopWidth: 4, borderBottomWidth: 4, borderTopColor: PALE, borderBottomColor: PALE, borderLeftColor: PALE, borderRightColor: PALE },
  thin: { height: 7, borderColor: '#ffffff' },
  label: { position: 'absolute', alignItems: 'center' },
  middle: { textAlign: 'center' },
  free: { position: 'absolute' },
  sign: { position: 'absolute' },
  wholeSign: { justifyContent: 'center', gap: 3 },
  smallSign: { paddingTop: 8 },
  openSign: { backgroundColor: PAINTS.board, borderWidth: 2, borderTopWidth: 6, borderBottomWidth: 6, borderColor: COAL, paddingTop: 6, gap: 3 },
  short: { marginTop: -10 },
  openShort: { marginTop: -4, marginBottom: -4 },
  corner: { position: 'absolute', right: 10, top: 14 },
  slider: { position: 'absolute', left: 0, right: 0, height: THUMB, backgroundColor: ROAD },
  track: { position: 'absolute', top: THUMB / 2 - 2, height: 4, borderRadius: 2, backgroundColor: '#8f9992' },
  tick: { position: 'absolute', top: THUMB / 2 - 5, width: 2, height: 10, backgroundColor: '#8f9992' },
  long: { top: THUMB / 2 - 9, height: 18 },
  thumb: { position: 'absolute', top: 0, width: THUMB, height: THUMB, borderRadius: THUMB / 2 },
});
