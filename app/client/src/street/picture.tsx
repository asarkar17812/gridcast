// The street, the chart above it, and the slider below the hours.
import { usePathname } from 'expo-router';
import { type ComponentProps, type Ref, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react';
import { type DimensionValue, type KeyDownEvent, Platform, StyleSheet, useWindowDimensions, View, type ViewInstance } from 'react-native';
import Svg, { Circle, Path } from 'react-native-svg';

import type { Hour } from '../api';
import { CELL, GRID, COMES, Quiet, T } from '../parts/basics';
import { Mark } from '../parts/mark';
import { COAL, FORECAST, PAPER, PLAIN, RED, ROAD, size, type Tones, useGutter, useRoom, useScreenKnown, useTextScale, useWide, YELLOW } from '../theme';
import type { Place } from '../places/all';
import { inkOn, type Light, lightAt, mix, setAbove, type Skies, topOf, turned } from './light';
import { between, last, Moment, near, useMoment } from './moment';
import { PAINTS } from './plan';
import { Rail, SIDEWAYS, THUMB, useHand } from './rail';
import { frame, type Frame, Scene, type Shown, TURN } from './scene';
import { Ride, useFront, useTown } from './town';
import { Pause } from './weather';

export const mw = (value: number) => value.toLocaleString('en-US');
/** To the nearest 10. The band is too wide for the last digit to mean anything. The table has it. */
export const about = (value: number) => mw(Math.round(value / 10) * 10);
export const called = ({ clock, name }: Pick<Hour, 'clock' | 'name'>) => (clock === 12 ? 'Noon' : name);

const BALANCED = Platform.OS === 'web' && ({ textWrap: 'balance' } as object); // no line with a single word
/** The sky behind words that something else would cross. Its edge is soft, like haze, so that it cuts nothing in two. */
const clear = (color: string) => ({ backgroundColor: color, paddingHorizontal: 4, borderRadius: 6, boxShadow: `0 0 7px 4px ${color}` });
const SOFTLY = Platform.OS === 'web' && ({ transition: 'opacity 380ms' } as object), QUICKLY = Platform.OS === 'web' && ({ transition: 'opacity 120ms' } as object);
const LEVELS = ['q05', 'q25', 'q50', 'q75', 'q95', 'baseline', 'outcome'] as const;

/** Another day's numbers don't jump into place: the line and its band move there. The first real ones stand there at once. */
function useMorph(hours: Hour[], still: boolean, bare: boolean) {
  const [shown, setShown] = useState(hours);
  const seen = useRef(hours), from = useRef(hours), began = useRef(!bare);
  useEffect(() => {
    const first = !began.current;
    began.current = !bare;
    if (hours === seen.current) return undefined;
    seen.current = hours;
    const start = from.current, way = new Moment(0);
    way.still = still || first || start.length !== hours.length;
    const watch = way.subscribe(() => setShown(from.current = way.at >= 1 ? hours : hours.map((hour, i) => ({
      ...hour, ...Object.fromEntries(LEVELS.filter((level) => hour[level] !== undefined).map((level) => [level, between([start[i][level] ?? hour[level]!, hour[level]!], way.at)])),
    }))));
    way.glide(1, 550);
    return () => { way.stop(); watch(); };
  }, [hours, still, bare]);
  return shown.length === hours.length ? shown : hours;
}

/** The light around the words turns together with the picture behind them. Their own colour changes on the way. */
function useSoft(lights: Light[], still: boolean) {
  const [shown, setShown] = useState(lights);
  const seen = useRef(lights), from = useRef(lights);
  useEffect(() => {
    if (lights === seen.current) return undefined;
    seen.current = lights;
    const start = from.current, way = new Moment(0);
    way.still = still;
    const watch = way.subscribe(() => setShown(from.current = way.at >= 1 ? lights : lights.map((light, i) => {
      const old = start[Math.min(i, start.length - 1)], part = (of: 'sky' | 'low' | 'far' | 'on') => mix(old[of], light[of], way.at), sky = part('sky');
      return { ...light, sky, low: part('low'), far: part('far'), on: part('on'), ink: inkOn(sky), falls: light.falls ?? old.falls, clouds: [sky, mix(topOf(old), topOf(light), way.at)] };
    })));
    way.glide(1, TURN);
    return () => { way.stop(); watch(); };
  }, [lights, still]);
  return shown;
}

/** The band is yellow for a forecast of Gridcast's and white for everything else. From one to the other it turns while the
    numbers move. */
function usePaint(plain: boolean, still: boolean): Tones {
  const [way] = useState(() => new Moment(plain ? 0 : 1)), yellow = useMoment(way, (at) => at);
  useEffect(() => {
    way.still = still;
    if (way.bound !== +!plain) way.glide(+!plain, 550);
  }, [way, plain, still]);
  useEffect(() => () => way.stop(), [way]);
  return useMemo(() => ({ inner: mix(PLAIN.inner, FORECAST.inner, yellow), outer: mix(PLAIN.outer, FORECAST.outer, yellow) }), [yellow]);
}

/** The colour of words on the sky, right now. */
const useInk = (moment: Moment, lights: Light[]) => useMoment(moment, (at) => (at % 1 ? inkOn(blend(lights, at, ({ sky }) => sky)) : lights[near(at, lights)].ink));

/** A colour of the sky right now, between those of two hours. */
function blend(lights: Light[], at: number, of: (light: Light) => string) {
  const hour = Math.max(0, Math.min(Math.floor(at), lights.length - 1));
  return mix(of(lights[hour]), of(lights[Math.min(hour + 1, lights.length - 1)]), turned(at - hour));
}

/** Rain and snow fall behind the words on the picture, so there they stand on a piece of sky. */
const useDry = (moment: Moment, lights: Light[]) => useMoment(moment, (at) => (
  [Math.floor(at), Math.ceil(at)].some((hour) => lights[hour]?.falls) ? blend(lights, at, ({ sky }) => sky) : ''));

const Key = ({ of, paint: { inner, outer } }: { of: 'band' | 'outcome' | 'normal'; paint: Tones }) => (of === 'normal'
  ? <View style={styles.dots}>{[0, 1, 2].map((i) => <View key={i} style={styles.dot}/>)}</View>
  : <View style={[styles.key, of === 'band' ? [styles.band, { backgroundColor: inner, borderColor: outer }] : [styles.thin, { backgroundColor: RED }]]}/>
);

/** The chosen moment in numbers. The slider says the same to a screen reader. */
function Reading({ hours, moment, shown, lights, when, band, compared, row, paint }: { row: boolean; paint: Tones; hours: Hour[]; moment: Moment; shown: Shown; lights: Light[]; when: (at: number) => string; band: Band; compared: string }) {
  const wide = useWide();
  const known = useScreenKnown(), small = useWindowDimensions().width < 360 && known;
  const ink = useInk(moment, lights), dry = useDry(moment, lights);
  const value = (level: (typeof LEVELS)[number]) => (at: number) => about(between(hours.map((hour) => hour[level] ?? 0), at));
  const title = useMoment(moment, when), middle = useMoment(moment, value('q50'));
  const lines: [name: string, value: string, of: 'band' | 'outcome' | 'normal'][] = [
    [band.name, useMoment(moment, (at) => `${value('q05')(at)} to ${value('q95')(at)}`), 'band'],
    ['What happened', useMoment(moment, value('outcome')), 'outcome'],
    [compared, useMoment(moment, value('baseline')), 'normal'],
  ];
  const figure = <T kind={wide ? 'huge' : small ? 'phoneLarge' : 'phoneHuge'} color={ink} style={styles.figures}>{middle}<T kind="unit" color={ink}>{' MW'}</T></T>;
  const keys = lines.filter(([, , of]) => of === 'band' || shown[of]).map(([name, text, of]) => (
    <View key={name} style={styles.keyLine}><Key of={of} paint={paint}/><T kind={wide ? 'body' : 'small'} color={ink} style={styles.figures}>{name} {text}</T></View>
  ));
  return (
    <View aria-hidden style={wide && !row && dry !== '' && { backgroundColor: dry }}>
      <T kind={wide ? 'strong' : 'smallStrong'} color={ink}>{title}</T>
      {wide && !row ? <>{figure}{keys}</> : <View style={[styles.beside, row && styles.row]}>{figure}<View>{keys}</View></View>}
    </View>
  );
}

/** The chosen hour's name moves with the slider. */
function ChosenHour({ at, hours, moment, y }: { at: Frame; hours: Hour[]; moment: Moment; y: number }) {
  const scale = useTextScale();
  const x = at.x(useMoment(moment, (now) => now)), name = useMoment(moment, (now) => called(hours[near(now, hours)])), half = 34 * scale;
  return <Name x={Math.max(half, Math.min(x, at.width - half))} y={y} strong>{name}</Name>;
}

/** An hour's name under the street. */
function Name({ x, y, strong, children }: { x: number; y: number; strong?: boolean; children: string }) {
  const width = 90 * useTextScale();
  return <View style={[styles.free, { left: x - width / 2, top: y, width }]}><T kind={strong ? 'smallStrong' : 'small'} color={strong ? '#ffffff' : PAPER} style={styles.middle}>{children}</T></View>;
}

type Box = { x: number; y: number; w: number; h: number };

/** Words beside the chart stand where nothing else is: each group takes the first of its places that is free. */
/** How many lines a text needs, when each letter is about so wide. */
const linesOf = (text: string, letter: number, width: number) => text.split(' ').reduce(({ lines, used }, { length }) => (
  used && (used + 1 + length) * letter > width ? { lines: lines + 1, used: length } : { lines, used: used ? used + 1 + length : length }), { lines: 1, used: 0 }).lines;

function useBoxes({ at, place: town, hours, shown, peak, scale, texts: { band, note } }: { at: Frame; place?: Place | null; hours: Hour[]; shown: Shown; peak: number; scale: number; texts: { band?: string; note?: Note } }) {
  const last = useRef<{ of: unknown[]; boxes: Boxes }>(undefined);
  return useMemo(() => {
    const of = [hours, shown, peak, scale, band, note, at.width, at.street, at.top], before = last.current?.of.every((each, i) => each === of[i]) ? last.current.boxes : undefined; // only the place is another one: what can stay stays
    const stood = (text: string) => [before?.note, before?.band, ...before?.marks ?? []].find((each) => each && !each.lost && each.text === text);
    const { narrow, width, x, y, street, plan, marks } = at, sx = width / plan.base;
    const levels = (['q05', 'q95', ...(shown.outcome ? ['outcome'] as const : []), ...(shown.normal ? ['baseline'] as const : [])] as const);
    const chart = hours.map((hour) => { const all = levels.map((level) => y(hour[level]!)); return [Math.min(...all), Math.max(...all)]; });
    const still: Box[] = [
      ...(town && at.town ? [...town.skyline.map((up, i) => ({ x: i * 24, up: 0, w: 24, h: up + 4 })), ...(town.flock ? [town.flock] : [])].map(({ x: from, up, w, h }) => (
        { x: (from - at.town!.left) * at.town!.x, y: street - (up + h) * at.town!.y, w: w * at.town!.x, h: h * at.town!.y })) : plan.buildings.flatMap((each) => {
        const roof = each.shop + each.floors * each.storey + 14;
        const box = (from: number, long: number, up: number) => ({ x: (each.x + from) * sx, y: street - up * at.sy, w: long * sx, h: up * at.sy });
        return [box(0, each.w, roof), ...(each.tanks ?? []).map(([middle, w, h]) => box(middle - w / 2 - 6, w + 12, roof + h))];
      })),
      ...marks.map((mark) => ({ x: mark > 6000 ? at.reading : 0, y: y(mark) - 1, w: width, h: 2 })),
      ...(at.reading ? [{ x: 0, y: at.top - 12, w: at.reading, h: 156 * scale }] : []),
      { ...at.sign },
      { x: x(peak) - 4, y: chart[peak][0], w: 8, h: street - chart[peak][0] }, // the line down to the hour that shows first
    ];
    let taken = still;
    const place = (w: number, h: number, spots: [left: number, up: number][], over = false): Box & { crowded?: boolean; lost?: boolean } => {
      const free = spots.map(([left, up]) => ({ x: left, y: up, w, h })).find((box) => box.x >= 6 && box.x + w <= width - 6 && box.y > at.top - (narrow ? 24 : 32) * scale
        && hours.every((_, i) => x(i) < box.x - at.cell || x(i) > box.x + w + at.cell || box.y + h < chart[i][0] - 5 || box.y > chart[i][1] + 5)
        && taken.every((other) => (over && other.h === 2) || box.x + w <= other.x || other.x + other.w <= box.x || box.y + h <= other.y || other.y + other.h <= box.y));
      if (free) taken = [...taken, free];
      return free ? { ...free, crowded: over } : { x: 0, y: 0, w, h, crowded: true, lost: true };
    };
    /** Beside the chart, as close to an hour as there is room. */
    const beside = (text: string, hour: number, letter: number, widths: number[]) => {
      const long = text.length * letter * scale;
      let box: ReturnType<typeof place> | undefined;
      for (const [most, over] of [...widths.map((width) => [width, false] as const), ...widths.map((width) => [width, true] as const)]) { // rather over a line of the scale than not at all
        const w = Math.min(long + 8, most * scale, width - 12), h = linesOf(text, letter * scale, w - 4) * (narrow ? 20 : 24) * scale, was = stood(text);
        const next = place(w, h, [...(was?.w === w ? [[was.x, was.y] as [number, number]] : []), ...around(hour, w, h)], over);
        if (!next.lost) return { text, ...next };
        box ??= next;
      }
      return { text, ...box! };
    };
    const around = (hour: number, w: number, h: number) => {
      const middles = Array.from({ length: 37 }, (_, i) => hour + (i % 2 ? 1 : -1) * Math.ceil(i / 2) * 0.5);
      return middles.flatMap((middle): [number, number][] => {
        const left = x(middle) - w / 2, over = chart.filter((_, i) => x(i) > left - at.cell && x(i) < left + w + at.cell);
        if (!over.length) return [];
        const top = Math.min(...over.map(([up]) => up)), foot = Math.max(...over.map(([, down]) => down));
        return [...[10, 30, 50].flatMap((gap): [number, number][] => [[left, foot + gap], [left, top - h - gap]]), ...marks.map((mark): [number, number] => [left, y(mark) + 4])];
      });
    };
    const line = 20 * scale, side = narrow ? 8 : 16;
    /** Everything beside the chart, with the scale's numbers below each other on one side. */
    const all = (right: boolean) => {
      taken = still;
      const numbers = marks.map((mark, i): Words => {
        const text = mw(mark) + (i ? '' : ' MW'), w = (text.length * 8.2 + 22) * scale, left = right ? width - side - w : side;
        const [up, down] = narrow ? [y(mark) + 1, y(mark) - line - 1] : [y(mark) - line - 1, y(mark) + 1], box = place(w, line, [[left, up], [left, down]]);
        return { text, right, ...box, ...(box.lost && { x: left, y: up }) }; // better no number than one that covers the band
      });
      const words = band === undefined ? undefined : beside(band, Math.min(13.5, hours.length - 9), narrow ? 6.9 : 7.7, narrow ? [250, 210, 180, 156, 122] : [330]);
      return { marks: numbers, note: note && !narrow ? beside(note.text, note.hour, 7.4, [240]) : undefined, band: words };
    };
    const worth = ({ marks: numbers, band: words }: Boxes) => numbers.filter(({ lost }) => !lost).length + (numbers[0]?.right === before?.marks[0]?.right ? 1.5 : 0) + (words && !words.crowded ? 1.5 : 0); // rather one number less than all of them on the other side
    const right = all(true), left = all(false), boxes = worth(left) > worth(right) ? left : right;
    last.current = { of, boxes };
    return boxes;
  }, [at, town, hours, shown, peak, scale, band, note]);
}

type Words = Box & { text: string; crowded?: boolean; lost?: boolean; right?: boolean };
type Boxes = { marks: Words[]; note?: Words; band?: Words };
/** Words beside the chart. Where something passes behind them, they stand on a piece of sky. */
function Label({ place: { x, y, w, h, text, crowded, lost, right }, gone, of, still, kind, at, hours, moment, ink, back }: { place: Words; gone?: boolean; of?: string; still: boolean; kind: 'small' | 'smallStrong' | 'body'; at: Frame; hours: Hour[]; moment: Moment; ink: string; back: { dry: string; sky: string } }) {
  const crossed = useMoment(moment, (now) => at.x(now) > x - 3 && at.x(now) < x + w + 3 && y + h > at.y(between(hours.map((hour) => hour.q50), now)));
  return (
    <Ride of={of} x={x} y={y} width={at.width} still={still}><View style={[styles.free, right ? styles.right : styles.centre, { left: x, top: y, width: w }, (lost || gone) && styles.unseen, !still && (gone ? QUICKLY : [SOFTLY, gone === false && COMES])]}>
      <T kind={kind} color={ink} style={[styles.middle, BALANCED, (crowded || crossed || back.dry !== '') && clear(back.dry || back.sky)]}>{text}</T>
    </View></Ride>
  );
}

function Labels({ at, place, still, moves, hours, peak, moment, lights, shown, note, band }: { at: Frame; place?: Place | null; still: boolean; moves: boolean; hours: Hour[]; peak: number; moment: Moment; lights: Light[]; shown: Shown; note?: Note; band: Band }) {
  const scale = useTextScale();
  const hour = useMoment(moment, (now) => near(now, hours));
  const { narrow, x } = at, ink = useInk(moment, lights), dry = useDry(moment, lights), sky = useMoment(moment, (now) => blend(lights, now, (light) => light.sky));
  const every = !narrow ? 3 : scale < 1.5 ? 6 : 12, apart = (narrow ? 46 : 60) * scale, foot = at.street + at.strip + 4;
  const texts = useMemo(() => ({ band: narrow ? band.short : band.long, note }), [narrow, band.short, band.long, note]);
  const boxes = useBoxes({ at, place, hours, shown, peak, scale, texts }), meaning = boxes.band && !boxes.band.lost && (!boxes.band.crowded || (narrow && !boxes.note)) ? boxes.band : undefined;
  // While the band moves to another day, the words beside it are gone, and come again where it leaves them room.
  const held = useRef({ meaning, note: boxes.note });
  if (!moves) held.current = { meaning, note: boxes.note };
  const beside = held.current;
  const words = (box: Words, kind: 'small' | 'smallStrong' | 'body', gone?: boolean) => <Label key={box.text} place={box} gone={gone} of={place?.id} still={still} kind={kind} at={at} hours={hours} moment={moment} ink={ink} back={{ dry, sky }}/>;
  return (
    <View aria-hidden style={StyleSheet.absoluteFill} pointerEvents="none">
      {boxes.marks.map((mark) => words(mark, 'small'))}
      {beside.meaning && words(beside.meaning, narrow ? 'small' : 'body', moves)}
      {beside.note && !beside.note.lost && words(beside.note, 'smallStrong', moves)}
      {hours.map((each, i) => each.clock % every === 0 && each.clock !== hours[i - 1]?.clock && Math.abs(x(i) - x(hour)) > apart
        && <Name key={i} x={Math.max(x(i), 26 * scale)} y={foot}>{called(each)}</Name>)}
      <ChosenHour at={at} hours={hours} moment={moment} y={foot}/>
    </View>
  );
}

/** Words above the chart, with room for the longest of those that may come there, so that the chart stays where it is. */
function Steady({ all, ...rest }: { all?: string[] } & ComponentProps<typeof T>) {
  if (!all || Platform.OS !== 'web') return <T {...rest}/>;
  return <View style={GRID}>{all.map((text) => <T key={text} {...rest} aria-hidden role="none" style={[rest.style, CELL, styles.hidden]}>{text}</T>)}<T {...rest} style={[rest.style, CELL]}/></View>;
}

/** The slider below the hours. Its thumb is the sun by day and the moon by night. */
function Slider({ at, hours, moment, lights, label, spoken, onMove, ref }: {
  at: Frame; hours: Hour[]; moment: Moment; lights: Light[]; label: string; spoken: (hour: Hour) => string; onMove: () => void; ref?: Ref<ViewInstance>;
}) {
  const light = lights[useMoment(moment, (now) => near(now, hours))], r = 16;
  return (
    <Rail ref={ref} label={label} place={at} stops={hours} moment={moment} long={({ clock }) => clock % 6 === 0} page={3} spoken={spoken} onMove={onMove} style={{ position: 'absolute', left: 0, right: 0, top: at.height - THUMB - 2 }}>
      <Circle r={r} fill={light.moon ? '#fffbe8' : light.clouds ? '#b9c4be' : YELLOW} stroke={COAL} strokeWidth={2.6}/>
      {light.moon && <Path d={`M${r * 0.25} ${1.6 - r}A${r - 1.4} ${r - 1.4} 0 0 1 ${r * 0.25} ${r - 1.6}A${r * 1.25} ${r * 1.25} 0 0 0 ${r * 0.25} ${1.6 - r}Z`} fill="#b8c4b8"/>}
    </Rail>
  );
}

/** The billboard on the low roof. Where it is too small for its words, it has a question that opens it. */
function Billboard({ at, board }: { at: Frame; board: Board }) {
  const wide = useWide(), scale = useTextScale();
  const [open, setOpen] = useState(false);
  const { x, y, w, h } = at.sign, whole = w > 230 && h >= 112 * scale, flat = h < 56 && !open;
  const title = <T kind={w > 230 && !flat ? 'sign' : 'phoneSign'} color={COAL}>{board.title}</T>;
  if (whole) return <View style={[styles.sign, styles.wholeSign, { left: x + 16, top: y + 4, width: w - 24, height: h - 8 }]}>{title}<T kind="small" color={COAL}>{board.text}</T></View>;
  const place = open ? { left: x, bottom: at.height - y - h, width: wide ? Math.max(w, 330) : at.width - 2 * x } : { left: x, top: y, width: w, height: h };
  return (
    <View {...(open && Platform.OS === 'web' ? { onKeyDown: (event: KeyDownEvent) => { if (event.nativeEvent.key === 'Escape') setOpen(false); } } : {})} style={[styles.sign, styles.smallSign, flat && styles.flatSign, open && styles.openSign, { paddingHorizontal: wide ? 12 : 10 }, place]}>
      {title}
      {open && <T kind="small" color={COAL} aria-live="polite">{board.text}</T>}
      <View style={open ? styles.openShort : flat ? undefined : w > 230 ? styles.short : styles.corner}>{!open && !flat && w > 230 && <T kind="small" color={COAL}>{board.brief}</T>}<Quiet label={open ? 'Close' : board.ask} aria-label={open ? undefined : board.asks} kind="small" color={COAL} aria-expanded={open} onPress={() => setOpen(!open)}/></View>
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
const tall = (wide: boolean, window: number, below = wide ? 176 : 196, least = wide ? 600 : 560) => (Platform.OS === 'web'
  ? `clamp(${least}px, calc(100svh - ${below}px), ${wide ? 'max(830px, 44vw)' : '730px'})` as DimensionValue // a very wide street is taller too
  : Math.max(least, Math.min(window - below, wide ? 830 : 730)));

/** What the band is called beside its numbers, and what it means, with little room and with more. Without the short
    words, a picture that has no room for the long ones does without. */
export type Band = { name: string; short?: string; long: string };
const LIKELY: Band = { name: 'Likely', short: '9 times out of 10, the real number should land in the band', long: '9 times out of 10, the real number should land in the band.' };
/** On days this busy, the band held less often than it should: so many percent of the time. A phone has no room for that on the
    picture, so there it stands below. */
export const cautionOf = (busy: number | null) => (busy ? `In 2026, the band held only ${busy}% of the time on days this busy, not 90%.` : '');
export const bandOf = (busy: number | null) => (busy ? { name: 'Likely', long: cautionOf(busy) } : undefined);
/** True, and for a moment after it no longer is: on the way to another page, this street goes on. */
function useLinger(now: boolean) {
  const [was, setWas] = useState(now);
  if (now && !was) setWas(true);
  useEffect(() => {
    if (now) return undefined;
    const later = setTimeout(() => setWas(false), 600);
    return () => clearTimeout(later);
  }, [now]);
  return now || was;
}

/** How many megawatts the picture shows, for the highest value on it. On cool days it ends lower, so that the band stands above
    the roofs. On the hottest ones it ends higher, so that the band stays below the numbers over it. */
export const topFor = (highest: number, least = 10000) => Math.max(least, Math.ceil(highest * 0.0096) * 100);

type Note = { hour: number; text: string }; // words beside the curve, at some hour. A phone has no room for them
export type Board = { title: string; text: string; brief: string; ask: string; asks: string }; // the billboard: with room for its words, and else with a few of them and a question that opens it, as seen and in full

export type PictureProps = {
  path: string; title: string; lead?: string; titles?: string[]; leads?: string[]; // the longest that may stand there
  hours: Hour[]; peak: number; skies: Skies; moment: Moment; until: Moment; shown: Shown; still: boolean;
  when: (at: number) => string; spoken: (hour: Hour) => string; onMove: () => void; board: Board; note?: Note;
  plain?: boolean; // not a forecast of Gridcast's
  band?: Band; compared?: string; // what the band and the dotted line stand for
  brief?: boolean; // the heading is short, so that on a wide screen the numbers fit beside it
  below?: number; least?: number; // points of the window to leave for what stands around the picture, and how low it may get
  slider?: Ref<ViewInstance>;
  bare?: boolean; // the street alone, before there are numbers
  time?: number; // the clock, while the picture shows this very moment
  most?: number; // megawatts at the top of the picture
};

export function Picture({ path, title, lead, titles, leads, hours, peak, skies, moment, until, shown, still, when, spoken, onMove, board, note, plain = false, band = LIKELY, compared = 'Normal day', brief = false, below, least, slider, bare = false, time, most = 10000 }: PictureProps) {
  const wide = useWide(), gutter = useGutter();
  const scale = useTextScale();
  const here = usePathname() === path, moves = useLinger(here);
  const window = useWindowDimensions(), place = useTown(moves);
  const roomy = scale < 1.3, row = useRoom(least === undefined ? 1160 : 1040) && brief, inside = wide && roomy && !row && least === undefined; // otherwise the numbers stand above the chart, not in it
  const [box, setBox] = useState<{ width: number; height: number }>();
  const [head, setHead] = useState<number>();
  const now = useMorph(hours, still, bare), count = now.length, paint = usePaint(plain, still);
  const at = useMemo(() => (box && head !== undefined
    ? frame(box.width, box.height, head + (wide ? 40 : 20), count, !wide, (wide ? 18 : 16) + 24 * scale + THUMB + 4, inside ? Math.max(box.width * 0.36, gutter + 360 * scale) : 0, scale, most, place) : undefined), [box, head, count, wide, scale, inside, gutter, most, place]);
  const drawn = useMemo(() => skies.hours.map((_, i) => lightAt(skies, i)), [skies]), lights = useSoft(drawn, still);
  const ink = useInk(moment, lights), sky = useMoment(moment, (value) => blend(lights, value, (light) => light.sky));
  const reading = <Reading hours={now} moment={moment} shown={shown} lights={lights} when={when} band={band} compared={compared} row={row} paint={paint}/>;
  const hand = useHand(at, now, moment, onMove);
  useFront(path, moment, here);
  useLayoutEffect(() => (here ? () => { last.clock = hours[near(moment.bound, hours)].clock; } : undefined), [here, hours, moment]);
  return (
    <View testID="picture" style={[styles.picture, { backgroundColor: sky, minHeight: tall(wide, window.height, below, least) }]}
      onLayout={({ nativeEvent: { layout } }) => setBox((old) => (old?.width === layout.width && old.height === layout.height ? old : { width: layout.width, height: layout.height }))}>
      <Above moment={moment} lights={lights} here={here}/>
      {at && <Scene at={at} place={place} hours={now} skies={skies} lights={drawn} soft={lights} time={time} moment={moment} shown={shown} until={until} still={still} sign={roomy && !bare && place !== undefined} here={moves} bare={bare} paint={paint}/>}
      <View testID="head" style={[styles.head, wide && styles.headWide, row && styles.headRow, { paddingLeft: gutter, paddingRight: wide ? gutter + 60 : gutter }]} onLayout={({ nativeEvent: { layout } }) => setHead(layout.height)}>
        {!wide && <View style={styles.name}><Mark size={30} edge={ink}/><T kind="phoneLarge" color={ink}>Gridcast</T></View>}
        <View style={[styles.words, row && styles.half]}>
          <Steady all={titles} kind={wide ? 'title' : 'phoneTitle'} color={ink} style={!wide && styles.narrowTitle}>{title}</Steady>
          {lead && <Steady all={leads} kind={wide ? 'lead' : 'small'} color={ink} style={BALANCED}>{lead}</Steady>}
          {!roomy && !bare && <T kind="strong" color={ink}>{board.title}. {board.text}</T>}
        </View>
        {!inside && <View style={[!row && styles.above, bare && styles.unseen]}>{reading}</View>}
      </View>
      <View style={[styles.air, wide && styles.wideAir, least !== undefined && (row || !wide) && styles.briefAir, !roomy && styles.lowAir, !bare && SIDEWAYS]} {...(bare ? {} : hand)}/>
      {at && !bare && <Labels at={at} place={place} still={still || !moves} moves={now !== hours} hours={hours} peak={peak} moment={moment} lights={lights} shown={shown} note={note} band={band}/>}
      {at && inside && !bare && <View pointerEvents="none" style={[styles.reading, { left: gutter, top: at.top - 8, maxWidth: at.reading - gutter - 12 }]}>{reading}</View>}
      {at && roomy && !bare && place !== undefined && <Ride of={place?.id} x={at.sign.x} y={at.sign.y} width={at.width} still={still || !moves} open><Billboard key={board.title} at={at} board={board}/></Ride>}
      <View style={[styles.pause, { right: Math.max(4, gutter - 11) }]}><Pause color={ink}/></View>
      {at && !bare && <Slider ref={slider} label={`${board.title}: hour of the day`} at={at} hours={now} moment={moment} lights={lights} spoken={spoken} onMove={onMove}/>}
    </View>
  );
}

const styles = StyleSheet.create({
  picture: { overflow: 'hidden' },
  head: { paddingTop: 8, gap: 2 },
  headWide: { paddingTop: 4, gap: 6 },
  headRow: { flexDirection: 'row', gap: 40 },
  words: { gap: 8 },
  half: { flex: 1 },
  row: { columnGap: 24 },
  name: { flexDirection: 'row', alignItems: 'center', gap: 6 },
  narrowTitle: { marginTop: 4 },
  pause: { position: 'absolute', top: 0 },
  air: { flexGrow: 1, flexShrink: 0, minHeight: 374 },
  wideAir: { minHeight: 440 },
  briefAir: { minHeight: 300 },
  lowAir: { minHeight: 520 },
  reading: { position: 'absolute' },
  above: { marginTop: 10 },
  unseen: { opacity: 0 }, // it still keeps its place
  beside: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', columnGap: 16, rowGap: 4, minHeight: 44 },
  figures: { fontVariant: ['tabular-nums'] },
  keyLine: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  key: { width: 20, height: 14, borderWidth: 1.5, borderColor: COAL },
  band: { borderTopWidth: 4, borderBottomWidth: 4, outlineWidth: 1.5, outlineStyle: 'solid', outlineColor: COAL },
  thin: { height: 7, borderColor: '#ffffff' },
  dots: { width: 20, flexDirection: 'row', justifyContent: 'space-between' },
  dot: { width: 5, height: 5, borderRadius: 3, backgroundColor: '#ffffff', outlineWidth: 1.4, outlineStyle: 'solid', outlineColor: COAL },
  hidden: { visibility: 'hidden' } as object,
  centre: { alignItems: 'center' },
  right: { alignItems: 'flex-end', paddingRight: 4 },
  middle: { textAlign: 'center' },
  free: { position: 'absolute' },
  sign: { position: 'absolute' },
  wholeSign: { justifyContent: 'center', gap: 3 },
  smallSign: { paddingTop: 8 },
  flatSign: { paddingTop: 0, flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  openSign: { backgroundColor: PAINTS.board, borderWidth: 2, borderTopWidth: 6, borderBottomWidth: 6, borderColor: COAL, paddingTop: 6, gap: 3 },
  short: { marginTop: -10, flexDirection: 'row', alignItems: 'center', gap: 8 },
  openShort: { marginTop: -4, marginBottom: -4 },
  corner: { position: 'absolute', right: 10, bottom: -4 },
});
