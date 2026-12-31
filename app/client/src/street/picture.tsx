// The street, the chart above it, and the slider below the hours.
import { usePathname } from 'expo-router';
import { type Ref, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react';
import { type DimensionValue, Platform, StyleSheet, useWindowDimensions, View, type ViewInstance } from 'react-native';
import Svg, { Circle, Path } from 'react-native-svg';

import type { Hour, LiveDay } from '../api';
import { Steady, T } from '../parts/basics';
import { Mark } from '../parts/mark';
import { COAL, DRAWN, PAPER, PLAIN, RED, ROAD, size, STRIPE, useGutter, useRoom, useScreenKnown, useTextScale, useWide, YELLOW } from '../theme';
import type { Place } from '../places/all';
import { inkOn, type Light, lightAt, mix, setAbove, type Skies, topOf, turned } from './light';
import { between, last, Moment, near, useMoment } from './moment';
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
const SOFTLY = Platform.OS === 'web' && ({ transition: 'opacity 380ms' } as object);
const LEVELS = ['q05', 'q50', 'q95', 'baseline', 'outcome'] as const;

/** Another day's numbers don't jump into place: the line and its band move there. The first real ones stand there at once. */
export function useMorph(hours: Hour[], still: boolean, bare: boolean) {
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
export function useSoft(lights: Light[], still: boolean) {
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

/** From 0 to 1 and back, as something begins and ceases to be true. */
function useTurned(on: boolean, still: boolean) {
  const [way] = useState(() => new Moment(+on)), part = useMoment(way, (at) => at);
  useEffect(() => {
    way.still = still;
    if (way.bound !== +on) way.glide(+on, 550);
  }, [way, on, still]);
  useEffect(() => () => way.stop(), [way]);
  return part;
}

/** The band is yellow for a forecast of Gridcast's and white for everything else, and striped if it was made afterward. From one to
    the other it turns while the numbers move. */
function usePaint(plain: boolean, afterward: boolean, still: boolean) {
  const yellow = useTurned(!plain, still), striped = useTurned(afterward, still);
  return useMemo(() => {
    const paint = mix(PLAIN, YELLOW, yellow);
    return { paint, stripe: striped ? mix(paint, STRIPE, striped) : undefined };
  }, [yellow, striped]);
}

/** The colour of words on the sky, right now. */
export const useInk = (moment: Moment, lights: Light[]) => useMoment(moment, (at) => (at % 1 ? inkOn(blend(lights, at, ({ sky }) => sky)) : lights[near(at, lights)].ink));

/** A colour of the sky right now, between those of two hours. */
export function blend(lights: Light[], at: number, of: (light: Light) => string) {
  const hour = Math.max(0, Math.min(Math.floor(at), lights.length - 1));
  return mix(of(lights[hour]), of(lights[Math.min(hour + 1, lights.length - 1)]), turned(at - hour));
}

/** Rain and snow fall behind the words on the picture. The sky's colour around the letters keeps a drop from growing into one. */
export const ringed = (sky: string) => Platform.OS === 'web' && ({ textShadow: [2, 2, 3, 4].map((soft) => `0 0 ${soft}px ${sky}`).join(', ') } as object);
/** That colour while it rains or snows. */
export const useDry = (moment: Moment, lights: Light[]) => useMoment(moment, (at) => (
  [Math.floor(at), Math.ceil(at)].some((hour) => lights[hour]?.falls) ? blend(lights, at, ({ sky }) => sky) : ''));

/** A piece of what it names: the band with the line in it, the red line, or the white dots. */
const Key = ({ of, paint, stripe }: { of: 'band' | 'outcome' | 'normal'; paint: string; stripe?: string }) => (of === 'normal'
  ? <View style={styles.dots}>{[0, 1, 2].map((i) => <View key={i} style={styles.dot}/>)}</View>
  : of === 'band' ? <View style={[styles.mark, { backgroundColor: paint }]}>
      {stripe && <Svg width={17} height={11} viewBox="0 0 17 11" style={styles.striped}><Path d="M0 11L3.500 0H6.500L3 11ZM6 11L9.500 0H12.500L9 11ZM12 11L15.500 0H17V4.700L15 11Z" fill={stripe}/></Svg>}
      <View style={styles.within}/>
    </View> : <View style={[styles.mark, styles.thin, { backgroundColor: RED }]}/>
);

/** The chosen moment in numbers. The slider says the same to a screen reader. */
function Reading({ hours, moment, shown, lights, when, band, compared, row, half, paint, stripe }: { row: boolean; half: boolean; paint: string; stripe?: string; hours: Hour[]; moment: Moment; shown: Shown; lights: Light[]; when: (at: number) => string; band: string; compared: string }) {
  const wide = useWide();
  const known = useScreenKnown(), scale = useTextScale(), { width } = useWindowDimensions();
  const points = row ? 84 : wide ? 60 : known ? Math.max(25, Math.min((width / scale - 237) / 3.25, 47)) : 47; // on a phone, the keys fit beside it
  const room = points * (hours.some(({ q50 }) => q50 >= 9995) ? 3.25 : 2.75) + (row ? 68 : 50); // the keys stay where they are while the numbers change
  const ink = useInk(moment, lights);
  const value = (level: (typeof LEVELS)[number]) => (at: number) => about(between(hours.map((hour) => hour[level] ?? 0), at));
  const title = useMoment(moment, when), middle = useMoment(moment, value('q50'));
  const lines: [name: string, value: string, of: 'band' | 'outcome' | 'normal'][] = [
    [band, useMoment(moment, (at) => `${value('q05')(at)}\u00a0to\u00a0${value('q95')(at)}`), 'band'],
    [wide ? 'The city used' : 'Used', useMoment(moment, value('outcome')), 'outcome'],
    [wide ? compared : compared.replace(/ day$/, ''), useMoment(moment, value('baseline')), 'normal'],
  ];
  const keys = lines.filter(([, , of]) => of === 'band' || shown[of]).map(([name, text, of]) => (
    <View key={name} style={styles.key}><Key of={of} paint={paint} stripe={stripe}/><T kind={wide ? 'body' : 'small'} color={ink} style={styles.figures}>{name}{!wide && of === 'band' ? '\n' : ' '}{text}</T></View>
  ));
  return (
    <View aria-hidden>
      <T kind={wide ? 'strong' : 'smallStrong'} color={ink}>{title}</T>
      <View style={[styles.beside, wide && styles.row, half && styles.based]}>
        <T kind="huge" color={ink} style={[styles.figures, { fontSize: size(points), lineHeight: size(points * 1.06), minWidth: size(room) }]}>{middle}<T kind={row ? 'large' : 'unit'} color={ink}>{' MW'}</T></T>
        <View style={wide && [styles.keys, half && styles.upward]}>{keys}</View>
      </View>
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

/** The scale's numbers stand on their lines where nothing else is: at one edge, or from there as far along the line as they must. */
function useNumbers({ at, place: town, hours, shown, scale }: { at: Frame; place?: Place | null; hours: Hour[]; shown: Shown; scale: number }) {
  const last = useRef<{ of: unknown[]; right: boolean }>(undefined);
  return useMemo(() => {
    const of = [hours, shown, scale, at.width, at.street, at.top], before = last.current?.of.every((each, i) => each === of[i]) ? last.current.right : undefined; // only the place is another one: the side can stay
    const { width, x, y, street, plan, marks } = at, sx = width / plan.base;
    const levels = (['q05', 'q95', ...(shown.outcome ? ['outcome'] as const : []), ...(shown.normal ? ['baseline'] as const : [])] as const);
    const chart = hours.map((hour) => { const all = levels.map((level) => y(hour[level]!)); return [Math.min(...all), Math.max(...all)]; });
    const houses: Box[] = town && at.town ? [...town.skyline.map((up, i) => ({ x: i * 24, up: 0, w: 24, h: up + 4 })), ...(town.flock ? [town.flock] : [])].map(({ x: from, up, w, h }) => (
      { x: (from - at.town!.left) * at.town!.x, y: street - (up + h) * at.town!.y, w: w * at.town!.x, h: h * at.town!.y })) : plan.buildings.flatMap((each) => {
      const roof = each.shop + each.floors * each.storey + 14;
      const box = (from: number, long: number, up: number) => ({ x: (each.x + from) * sx, y: street - up * at.sy, w: long * sx, h: up * at.sy });
      return [box(0, each.w, roof), ...(each.tanks ?? []).map(([middle, w, h]) => box(middle - w / 2 - 6, w + 12, roof + h))];
    });
    const line = 20 * scale, side = at.narrow ? 8 : 16;
    const all = (right: boolean) => marks.map((mark, i): Words => {
      const text = at.names?.[i] ?? mw(mark) + (i ? '' : ' MW'), w = (text.length * 8.2 + 22) * scale, edge = right ? width - side - w : side, up = y(mark) - line - 1;
      const free = (left: number) => hours.every((_, n) => x(n) < left - at.cell || x(n) > left + w + at.cell || up + line < chart[n][0] - 5 || up > chart[n][1] + 5)
        && houses.every((house) => left + w <= house.x || house.x + house.w <= left || up + line <= house.y);
      const ways = Array.from({ length: Math.floor((width - side - w) / STEP) }, (_, step) => step * STEP), away = ways.find((far) => free(right ? edge - far : edge + far));
      return { text, right, x: right ? edge - (away ?? 0) : edge + (away ?? 0), y: up, w, h: line, lost: away === undefined, away: away ?? width }; // better no number than one that covers the band
    });
    const cost = (words: Words[]) => words.reduce((sum, { away }) => sum + away, words[0]?.right === before ? 0 : width / 3); // rather a number further in than all of them on the other side
    const right = all(true), left = all(false), words = cost(left) < cost(right) ? left : right;
    last.current = { of, right: words[0]?.right };
    return words;
  }, [at, town, hours, shown, scale]);
}

type Words = Box & { text: string; lost: boolean; right: boolean; away: number }; // from the edge
const STEP = 12;
/** A number of the scale. Where something passes behind it, it stands on a piece of sky. */
function Label({ place: { x, y, w, h, text, lost, right }, of, still, at, hours, moment, ink, back }: { place: Words; of?: string; still: boolean; at: Frame; hours: Hour[]; moment: Moment; ink: string; back: { dry: string; sky: string } }) {
  const crossed = useMoment(moment, (now) => at.x(now) > x - 3 && at.x(now) < x + w + 3 && y + h > at.y(between(hours.map((hour) => hour.q50), now)));
  return (
    <Ride of={of} x={x} y={y} width={at.width} still={still}><View style={[styles.free, right ? styles.right : styles.centre, { left: x, top: y, width: w }, lost && styles.unseen, !still && SOFTLY]}>
      <T kind="small" color={ink} style={[styles.middle, crossed ? clear(back.sky) : back.dry !== '' && ringed(back.dry)]}>{text}</T>
    </View></Ride>
  );
}

/** `only` the numbers of the scale or the hours, where something moves between the two. */
export function Labels({ at, place, still, hours, moment, lights, shown, onNumbers, only }: { only?: 'scale' | 'hours'; at: Frame; place?: Place | null; still: boolean; hours: Hour[]; moment: Moment; lights: Light[]; shown: Shown; onNumbers: (mw: string) => void }) {
  const scale = useTextScale();
  const hour = useMoment(moment, (now) => near(now, hours));
  const { narrow, x } = at, ink = useInk(moment, lights), dry = useDry(moment, lights), sky = useMoment(moment, (now) => blend(lights, now, (light) => light.sky));
  const every = !narrow ? 3 : scale < 1.5 ? 6 : 12, apart = (narrow ? 46 : 60) * scale, foot = at.street + at.strip + 4;
  const words = useNumbers({ at, place, hours, shown, scale }), numbers = at.marks.filter((_, i) => !words[i].lost).join(' ');
  useLayoutEffect(() => onNumbers(numbers), [numbers, onNumbers]);
  return (
    <View aria-hidden style={StyleSheet.absoluteFill} pointerEvents="none">
      {only !== 'hours' && words.map((each) => <Label key={each.text} place={each} of={place?.id} still={still} at={at} hours={hours} moment={moment} ink={ink} back={{ dry, sky }}/>)}
      {only !== 'scale' && hours.map((each, i) => each.clock % every === 0 && each.clock !== hours[i - 1]?.clock && Math.abs(x(i) - x(hour)) > apart
        && <Name key={i} x={Math.max(x(i), 26 * scale)} y={foot}>{called(each)}</Name>)}
      {only !== 'scale' && <ChosenHour at={at} hours={hours} moment={moment} y={foot}/>}
    </View>
  );
}

/** The slider below the hours. Its thumb is the sun by day and the moon by night. */
export function Slider({ at, hours, moment, lights, label, spoken, onMove, ref }: {
  at: Frame; hours: Hour[]; moment: Moment; lights: Light[]; label: string; spoken: (hour: Hour) => string; onMove: () => void; ref?: Ref<ViewInstance>;
}) {
  const light = lights[useMoment(moment, (now) => near(now, hours))], r = 16;
  return (
    <Rail ref={ref} label={label} place={at} stops={hours} moment={moment} marked={({ clock }) => clock % (at.narrow ? 6 : 3) === 0} page={3} spoken={spoken} onMove={onMove} style={{ position: 'absolute', left: 0, right: 0, top: at.height - THUMB - 2 }}>
      <Circle r={r} fill={light.moon || light.clouds ? '#fffbe8' : YELLOW} stroke={COAL} strokeWidth={2.6}/>
      {light.moon && <Path d={`M${r * 0.25} ${1.6 - r}A${r - 1.4} ${r - 1.4} 0 0 1 ${r * 0.25} ${r - 1.6}A${r * 1.25} ${r * 1.25} 0 0 0 ${r * 0.25} ${1.6 - r}Z`} fill="#b8c4b8"/>}
    </Rail>
  );
}

/** Tells the bar above the picture which colour the sky has, while this is the screen that shows. */
export function Above({ moment, lights, here }: { moment: Moment; lights: Light[]; here: boolean }) {
  const back = useMoment(moment, (at) => blend(lights, at, ({ sky }) => sky)); // clouds stand further down, so the bar goes over into the picture without an edge
  const ink = useInk(moment, lights);
  useEffect(() => { if (here) setAbove(back, ink); }, [here, back, ink]);
  return null;
}

/** How high the picture is: the same on every page, so that the street stays where it is when the reader goes to another one.
    Below it there is room for the switches of How it works, and above the street for the longest title. On the website a style may
    say how high the window is, which holds before any script has run. */
function tall(wide: boolean, row: boolean, window: number) {
  const below = row ? 260 : wide ? 200 : 210, least = row ? 520 : wide ? 640 : 592; // on a tablet the number stands under the title, and needs its height too
  return Platform.OS === 'web'
    ? `clamp(${least}px, calc(100svh - ${below}px), ${wide ? 'max(830px, 44vw)' : '730px'})` as DimensionValue // a very wide street is taller too
    : Math.max(least, Math.min(window - below, wide ? 830 : 730));
}

/** On days this busy, the band held less often than it should: so many percent of the time. That stands below the picture, which
    doesn't always have room for it. */
export const cautionOf = ({ busy, busy_days }: Pick<LiveDay, 'busy' | 'busy_days'>) => (busy ? `In forecasts for 2026, made afterward, the yellow band held the real number only ${busy}% of the time on the ${busy_days} days expected to be this busy. It aims for 90%.` : '');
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

export type PictureProps = {
  path: string; title: string; start?: string; lead?: string; titles?: string[]; leads?: string[]; // the longest that may stand there
  hours: Hour[]; skies: Skies; moment: Moment; until: Moment; shown: Shown; still: boolean;
  when: (at: number) => string; spoken: (hour: Hour) => string; onMove: () => void;
  label: string; // what the slider moves through, for a screen reader
  plain?: boolean; // not a forecast of Gridcast's
  afterward?: boolean; // made after the day, which stripes in the band show
  band?: string; compared?: string; // what the band and the dotted line are called beside their numbers
  slider?: Ref<ViewInstance>; number?: Ref<ViewInstance>; // the large one, with its keys
  bare?: boolean; // the street alone, before there are numbers
  time?: number; // the clock, while the picture shows this very moment
  most?: number; // megawatts at the top of the picture
};

export function Picture({ path, title, start, lead, titles, leads, hours, skies, moment, until, shown, still, when, spoken, onMove, label, plain = false, afterward = false, band = 'Likely', compared = 'Normal day', slider, number, bare = false, time, most = 10000 }: PictureProps) {
  const wide = useWide(), gutter = useGutter();
  const scale = useTextScale();
  const here = usePathname() === path, moves = useLinger(here);
  const window = useWindowDimensions(), place = useTown(moves);
  const roomy = scale < 1.3, row = useRoom(1130), half = useRoom(1240); // the numbers fit beside the title, and then in the page's second column
  const apart = useRoom(350) && !wide && path === '/', lines = (text: string) => (apart ? text.replace(/\. (?=[A-Z])/g, '.\n') : text); // on a phone, each sentence on a line of its own
  const [box, setBox] = useState<{ width: number; height: number }>();
  const [head, setHead] = useState<number>();
  const [numbers, setNumbers] = useState(''); // the lines of the scale that have their number: the others aren't drawn
  const now = useMorph(hours, still, bare), count = now.length, { paint, stripe } = usePaint(plain, afterward, still);
  const at = useMemo(() => (box && head !== undefined
    ? frame(box.width, box.height, head + Math.max(wide ? 40 : 26, 20 * scale + 6), count, !wide, (wide ? 18 : 16) + 24 * scale + THUMB + 4, scale, most, place) : undefined), [box, head, count, wide, scale, most, place]);
  const drawn = useMemo(() => skies.hours.map((_, i) => lightAt(skies, i)), [skies]), lights = useSoft(drawn, still);
  const ink = useInk(moment, lights), sky = useMoment(moment, (value) => blend(lights, value, (light) => light.sky)), dry = useDry(moment, lights);
  const reading = <Reading hours={now} moment={moment} shown={shown} lights={lights} when={when} band={band} compared={compared} row={row} half={half} paint={paint} stripe={stripe}/>;
  const hand = useHand(at, now, moment, onMove);
  useFront(path, moment, here);
  useLayoutEffect(() => (here ? () => { last.clock = hours[near(moment.bound, hours)].clock; } : undefined), [here, hours, moment]);
  return (
    <View testID="picture" style={[styles.picture, { backgroundColor: sky, minHeight: tall(wide, row, window.height) }]}
      onLayout={({ nativeEvent: { layout } }) => setBox((old) => (old?.width === layout.width && old.height === layout.height ? old : { width: layout.width, height: layout.height }))}>
      <Above moment={moment} lights={lights} here={here}/>
      {at && <Scene at={at} place={place} hours={now} skies={skies} lights={drawn} soft={lights} time={time} moment={moment} shown={shown} until={until} still={still} here={moves} bare={bare} paint={paint} stripe={stripe} numbers={numbers}/>}
      <View testID="head" style={[styles.head, wide && styles.headWide, row && [styles.headRow, half && styles.columns], dry !== '' && ringed(dry), { paddingLeft: gutter, paddingRight: wide && !half ? gutter + 60 : gutter }]} onLayout={({ nativeEvent: { layout } }) => setHead(layout.height)}>
        {!wide && <View style={styles.name}><Mark size={30} edge={ink}/><T kind="phoneLarge" color={ink}>Gridcast</T></View>}
        <View style={[styles.words, row && styles.half]}>
          <Steady all={titles} start={start} kind={wide ? 'title' : 'phoneTitle'} color={ink} style={!wide ? styles.narrowTitle : row && styles.lowerTitle}>{title}</Steady>
          {lead && <Steady all={leads?.map(lines)} kind={wide ? 'lead' : 'small'} color={ink} style={BALANCED}>{lines(lead)}</Steady>}
        </View>
        <View ref={number} style={[!row && styles.above, half && styles.half, bare && styles.unseen]}>{reading}</View>
      </View>
      <View style={[styles.air, !roomy && (window.width > 620 ? styles.lowAir : styles.lowestAir), !bare && SIDEWAYS]} {...(bare ? {} : hand)}/>
      {at && !bare && <Labels at={at} place={place} still={still || !moves} hours={hours} moment={moment} lights={lights} shown={shown} onNumbers={setNumbers}/>}
      <View style={[styles.pause, { right: Math.max(4, gutter - 11) }]}><Pause color={ink}/></View>
      {at && !bare && <Slider ref={slider} label={`${label}: hour of the day`} at={at} hours={now} moment={moment} lights={lights} spoken={spoken} onMove={onMove}/>}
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
  columns: { gap: 72 },
  row: { columnGap: 24 },
  based: { alignItems: 'flex-end' }, // the likely range stands on the line of the large number, and more lines come above it
  upward: { flexDirection: 'column-reverse' },
  name: { flexDirection: 'row', alignItems: 'center', gap: 6 },
  narrowTitle: { marginTop: 4 },
  lowerTitle: { fontSize: size(40), lineHeight: size(45) },
  pause: { position: 'absolute', top: 0 },
  air: { flexGrow: 1, flexShrink: 0, minHeight: 288 },
  lowAir: { minHeight: 390 }, // large text needs more room, but the number and the slider should fit on one screen
  lowestAir: { minHeight: 330 },
  above: { marginTop: 10 },
  unseen: { opacity: 0 }, // it still keeps its place
  beside: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', columnGap: 16, rowGap: 4, minHeight: 60 },
  figures: { fontVariant: ['tabular-nums'] },
  keys: { minWidth: size(212) },
  key: { flexDirection: 'row', gap: 8 },
  mark: { ...DRAWN, width: 20, height: 14, borderWidth: 1.5, borderColor: COAL, marginTop: size(3) },
  striped: { position: 'absolute', left: 0, top: 0 },
  within: { position: 'absolute', left: 0, right: 0, top: 4.2, height: 2.6, backgroundColor: COAL },
  thin: { height: 7, borderColor: '#ffffff', marginTop: size(8) },
  dots: { ...DRAWN, width: 20, flexDirection: 'row', justifyContent: 'space-between', marginTop: size(9) },
  dot: { width: 5, height: 5, borderRadius: 3, backgroundColor: '#ffffff', outlineWidth: 1.4, outlineStyle: 'solid', outlineColor: COAL },
  centre: { alignItems: 'center' },
  right: { alignItems: 'flex-end', paddingRight: 4 },
  middle: { textAlign: 'center' },
  free: { position: 'absolute' },
});
