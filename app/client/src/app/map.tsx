import { usePathname } from 'expo-router';
import { type ReactNode, useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react';
import { type DimensionValue, Platform, Pressable, StyleSheet, View, type ViewInstance } from 'react-native';
import Svg, { Path } from 'react-native-svg';

import { type Hour, type Live, type LiveDay, type Local, type Outages, useApi, type Year } from '../api';
import { type Area, AREAS, areaOf, boroughOf, hoodsOf } from '../map/areas';
import { useChoice } from '../map/choice';
import { CityMap, Key, Sign, Stops, type Use, whole } from '../map/city';
import { Find } from '../map/find';
import { Hover, useHover } from '../map/hover';
import { bandOf, FULL, highest, lineOf, marksOf, peaks, ranked, say, topOver } from '../map/numbers';
import { Outage } from '../map/outages';
import { footOf, Hours, type Line, Low, Street, useFrame } from '../map/street';
import { useStreet } from '../map/streets';
import { page } from '../page';
import { CELL, GRID, Inside, Out, Part, Quiet, Screen, T, upTo, Waiting } from '../parts/basics';
import { Change, Fades, Words } from '../parts/change';
import { Curb, Switch } from '../parts/days';
import { Mark } from '../parts/mark';
import { type Column, Table } from '../parts/table';
import type { Place } from '../places/all';
import { type Light, lightAt, type Skies } from '../street/light';
import { between, dateOf, last, Moment, near, newYork, useMoment, useStill } from '../street/moment';
import { about, Above, blend, called, Labels, mw, ringed, Slider, useDry, useInk, useSoft } from '../street/picture';
import { useFront } from '../street/town';
import { COAL, PAPER, size, useGutter, usePage, useRoom, useScreenKnown, useTextScale, useWide, YELLOW } from '../theme';

const TAB = "Where New York City uses electricity, by district | Gridcast", PATH = '/map';
export const generateMetadata = () => page(PATH, TAB, "A map of electricity use in New York City's community districts, for every hour of today and tomorrow.",
  'preview-map.png', 'A map of New York City. Midtown and the districts beside it have the lightest colors: they use the most electricity for their size.');
const TITLE = 'Where the city uses electricity', LEAD = "An estimate that splits Gridcast's forecast for the whole city by district. Choose one to see its day.";
const SHOWN = { outcome: false, normal: false }, nothing = () => {};

const noon = (hour: Hour) => called(hour).replace('Noon', 'noon').replace('12 AM', 'midnight');
const heightOf = (beside: boolean, least: number) => (Platform.OS === 'web' ? (beside ? 'clamp(540px, calc(100svh - 190px), 860px)' : `max(clamp(560px, calc(100svh - 176px), 760px), ${Math.round(least)}px)`) : 640) as DimensionValue;

/** The number of the district or the city at this moment, and what belongs to it. */
function Reading({ hours, mw: own, area, moment, ink, points, small, tight, when }: { hours: Hour[]; mw?: number[]; area?: Area; moment: Moment; ink: string; points: number; small: boolean; tight: boolean; when: (hour: Hour) => string }) {
  const hour = useMoment(moment, (at) => near(at, hours)), title = when(hours[hour]), none = !!area && !own, kind = small ? 'small' : 'body';
  const now = useMoment(moment, (at) => (none ? 'No number' : own ? say(between(own, at)) : about(between(hours.map(({ q50 }) => q50), at))));
  const range = useMoment(moment, (at) => `${about(between(hours.map(({ q05 }) => q05), at))}\u00a0to\u00a0${about(between(hours.map(({ q95 }) => q95), at))}`);
  const lines = none ? ['Served by PSEG Long Island', 'Not part of this forecast'] : area ? [`${say(own![hour] / area.sqmi)} MW per square mile`] : [];
  return (
    <View aria-hidden style={[styles.reading, tight && styles.wraps]}>
      <T kind="huge" color={ink} style={[styles.figures, styles.number, { fontSize: size(none ? points * 0.6 : points), lineHeight: size(points * 1.06) }]}>{now}{!none && <T kind="unit" color={ink}>{'\u00a0MW'}</T>}</T>
      <View style={styles.beside}>
        <T kind={small ? 'smallStrong' : 'strong'} color={ink}>{title}</T>
        {lines.map((line) => <T key={line} kind={kind} color={ink} style={styles.figures}>{line}</T>)}
        {!none && <View style={styles.row}>
          <View style={[styles.key, !!area && styles.estimate]}>{!area && <View style={styles.within}/>}</View>
          <T kind={kind} color={ink} style={[styles.figures, styles.beside]}>{area ? 'An estimate, without a range' : `Likely ${range}`}</T>
        </View>}
      </View>
    </View>
  );
}

const Arrow = () => <Svg width={14} height={14} viewBox="0 0 16 16" aria-hidden><Path d="M10 2L4 8l6 6" fill="none" stroke={COAL} strokeWidth={2.8}/></Svg>;
const Back = ({ onPress }: { onPress: () => void }) => (
  <Pressable role="button" onPress={onPress} style={styles.back}><Arrow/><T kind="smallStrong" color={COAL}>Whole city</T></Pressable>
);

const WEB = Platform.OS === 'web', WHOLE = { dataSet: { whole: '' } } as object; // on paper: see +html.tsx
type Day = LiveDay | (Pick<LiveDay, 'hours' | 'month' | 'sunrise' | 'sunset' | 'hot'> & { date: '' });
type Shown = { day: Day; days: LiveDay[]; use?: Use; homes?: Local['homes']; bare: boolean; wait?: ReactNode; outages?: Outages; onDay: (date: string) => void; start: number; today: string };

function City({ day, days, use, homes, bare, wait, onDay, start, today, outages }: Shown) {
  const wide = useWide(), beside = useRoom(980), still = useStill(), scale = useTextScale(), gutter = useGutter(), width = usePage(), here = usePathname() === PATH;
  const [area, open] = useChoice(), [hover] = useState(() => new Hover()), chosen = useRef<string>(undefined), [moment] = useState(() => new Moment(start));
  const [box, setBox] = useState<{ width: number; height: number }>(), [head, setHead] = useState<number>(), [table, setTable] = useState(false);
  const slider = useRef<ViewInstance>(null), narrow = !beside;
  useEffect(() => { moment.still = still; }, [moment, still]);
  useEffect(() => () => moment.stop(), [moment]);
  const clock = useRef({ start: -1, date: '' }), { date } = day;
  useLayoutEffect(() => { // the page opens at this hour and goes on with the clock, until the reader picks another
    const was = clock.current;
    if (bare || (date !== today && was.date)) return;
    clock.current = { start, date };
    if (was.date !== date || moment.bound === was.start) moment.set(start);
  }, [bare, date, today, start, moment]);
  useFront(PATH, moment, here);
  const { hours } = day, own = area && use?.[area.id];
  useLayoutEffect(() => (here ? () => { last.clock = hours[near(moment.bound, hours)].clock; } : undefined), [here, hours, moment]);

  const lights = useMemo(() => hours.map((_, i) => lightAt(day, i)), [day, hours]), soft = useSoft(lights, still);
  const place = useStreet(area?.id), ink = useInk(moment, soft), sky = useMoment(moment, (at) => blend(soft, at, (light) => light.sky)), dry = useDry(moment, soft);

  // The map's part of the picture, and the street's
  const foot = footOf(narrow, scale), W = box?.width ?? 0, H = box?.height ?? 0, room = (W || width) / scale, large = narrow && scale >= 1.3; // with large text, what would lie on the map stands above it
  const column = beside ? Math.round(Math.max(W * 0.44, Math.min(gutter + 250 * scale + 0.47 * Math.min(H - 28, 900) + 16, W * 0.54))) : W;
  const top = beside ? 0 : head ?? 0, high = beside ? H : Math.max(0, H - top - foot), low = Math.round(high * 0.62), over = beside ? 176 * scale : 30;
  const base = useFrame(beside ? W - column : W, H, top, hours.length, narrow, undefined), camera = useMemo(() => whole(column, high, beside), [column, high, beside]);
  const [rise] = useState(() => new Moment(0)), up = !beside && !!area;
  useLayoutEffect(() => { rise.still = still || beside; rise.glide(+up, up ? 420 : 320); }, [up, still, beside, rise]);
  useEffect(() => () => rise.stop(), [rise]);

  const apart = narrow && low ? (22 * scale) / Math.max(60, low - over) : 0;
  const line = useMemo((): Line => {
    const top2 = own ? topOver(Math.max(...own)) : Math.ceil((Math.max(...hours.map(({ q95 }) => q95)) * 1.08) / 1000) * 1000, marks = area && !own ? [] : marksOf(top2, apart);
    return { hours: own ? lineOf(hours, own, top2, 85) : bandOf(hours, top2), marks: marks.map((mark) => (mark / top2) * FULL), names: marks.map((mark, i) => mw(mark) + (i ? '' : ' MW')), alone: !!own };
  }, [area, own, hours, apart]);

  const when = useCallback((hour: Hour) => `${called(hour)}${'degrees' in hour ? `, ${hour.degrees}°F` : ''}`, []);
  const stops = useRef<(id: string) => void>(null), keys = useRef<string>(undefined); // the district whose place on the map gets the keyboard, if the button that was pressed goes away
  const choose = useCallback((id?: string) => {
    if (Platform.OS === 'web' && document.activeElement?.matches(':focus-visible')) keys.current = id ?? chosen.current;
    hover.set();
    open(id);
  }, [hover, open]);
  useEffect(() => {
    chosen.current = area?.id;
    if (keys.current && document.activeElement === document.body) stops.current?.(keys.current);
    keys.current = undefined;
  }, [area]);
  useEffect(() => {
    if (Platform.OS !== 'web' || !here) return undefined;
    const press = (event: KeyboardEvent) => { if (event.key === 'Escape' && !event.defaultPrevented && !(event.target instanceof HTMLInputElement)) choose(undefined); };
    window.addEventListener('keydown', press);
    return () => window.removeEventListener('keydown', press);
  }, [here, choose]);
  const said = useCallback((each: Area) => {
    const numbers = use?.[each.id], hour = near(moment.at, hours);
    return `${each.name}, ${boroughOf(each)}: ${numbers ? `about ${say(numbers[hour])} megawatts at ${noon(hours[hour])}, ${say(numbers[hour] / each.sqmi)} per square mile` : 'no number, served by PSEG Long Island'}`;
  }, [use, hours, moment]);
  const spoken = (hour: Hour) => { const i = hours.indexOf(hour), of = i < 0 ? 0 : i; return `${hour.name}: ${own ? `about ${say(own[of])} megawatts in ${area!.name}` : `about ${about(hours[of].q50)} megawatts in the whole city`}`; };

  const points = room < 350 ? 26 : room < 385 ? 36 : narrow ? 40 : room < 1100 ? 48 : 56, side = (room < 1024 ? 232 : 250) * scale;
  const reading = (of?: Area) => <Reading hours={hours} mw={of && use?.[of.id]} area={of} moment={moment} ink={ink} points={points} small={!beside} tight={room < 300} when={when}/>;
  const title = <View style={styles.words}><T kind={wide ? 'heading' : 'phoneTitle'} role="heading" aria-level={1} color={beside ? PAPER : ink}>{TITLE}</T><T kind="small" color={beside ? PAPER : ink}>{LEAD}</T></View>;
  const heading = (of?: Area) => <T kind={beside ? 'heading' : 'phoneLarge'} role="heading" aria-level={2} color={ink} style={[styles.place, !beside ? styles.phoneName : room < 1100 && (room < 1060 ? styles.leastName : styles.smallName)]}>{of?.name ?? 'The whole city'}</T>;
  const split = beside ? column + 24 - gutter : 0, sizes = W > 0 && (beside || head !== undefined), street = (box2: { width: number; height: number; top: number }) => (
    <Street {...box2} narrow={narrow} line={line} place={place} skies={day} lights={lights} soft={soft} moment={moment} still={still} here={here} bare={bare || (!!area && !own)}/>);
  return (
    <>
      <View testID="picture" {...WHOLE} style={[styles.picture, WEB && { '--wide': `${W}px`, '--high': `${H}px`, '--paper': Math.min(1, 730 / Math.max(1, W)).toFixed(3) } as object, { backgroundColor: sky, minHeight: heightOf(beside, (head ?? 0) + foot + 300 * Math.min(scale, 1.5)) }]}
        onLayout={({ nativeEvent: { layout } }) => setBox((old) => (old?.width === layout.width && old.height === layout.height ? old : { width: layout.width, height: layout.height }))}>
        <Above moment={moment} lights={soft} here={here}/>
        {sizes && base && <>
          <View style={[styles.free, { left: 0, top, width: column, height: high }]}>
            <CityMap width={column} height={high} beside={beside} still={still} lights={soft} hover={hover} chosen={area} onChoose={choose} own={beside ? high : high - low} use={use} moment={moment}/>
            {!large && <Fades on={!up} style={[styles.free, styles.key_, beside ? { right: 14, bottom: 10 } : { left: gutter, top: 60 }]}><Key small={!beside} tight={room < 350} color={PAPER}/></Fades>}
          </View>
          {beside ? <><View style={[styles.free, styles.pane, { left: column, top: 0, width: W - column, height: H }]}>{street({ width: W - column, height: H, top: over })}</View><View style={[styles.free, styles.edge, { left: column - 3, top: 0, height: base.street }]}/></>
            : <><Low><Hours at={base} lights={lights} moment={moment} hours={hours}/></Low><Rising rise={rise} height={low + foot}>{street({ width: W, height: low + foot, top: over })}</Rising></>}
        </>}
        {beside ? <>
          <View style={[styles.free, { left: gutter, top: 10, width: side }]}>{title}<View style={[styles.find, { width: (room < 1024 ? 190 : 210) * scale }]}><Find onChoose={choose}/></View></View>
          <View testID="head" onLayout={({ nativeEvent: { layout } }) => setHead(layout.height)} style={[styles.free, styles.head, dry !== '' && ringed(dry), { left: column + 24, right: gutter, top: 10 }]}>
            <View style={styles.name}>{heading(area)}{area && <Back onPress={() => choose(undefined)}/>}</View>
            {reading(area)}
          </View>
          {sizes && <Sign hover={hover} camera={camera} width={column} height={high} corner={{ right: gutter + side + 12, bottom: 190 * scale }} use={use} moment={moment}/>}
        </> : (
          <View testID="head" onLayout={({ nativeEvent: { layout } }) => setHead(layout.height)} style={[styles.phoneHead, dry !== '' && ringed(dry), { paddingHorizontal: gutter, minHeight: wide ? 199 * scale : undefined }]}>
            {!wide && <View style={styles.brand}><Mark size={30} edge={ink}/><T kind="phoneLarge" color={ink}>Gridcast</T></View>}
            <Peek hover={hover} chosen={area} title={title} heading={heading} reading={reading} back={<Back onPress={() => choose(undefined)}/>}/>
            {large && !area && <View style={styles.flow}><Find onChoose={choose}/><Key small color={ink}/></View>}
          </View>
        )}
        {sizes && !beside && !area && !large && <View style={[styles.free, { left: gutter, top: top + 8, width: 178 * scale }]}><Find onChoose={choose} onOpen={(view) => { if (window.innerHeight < 720) upTo(view, still); }}/></View>}
        {sizes && <Stops hover={hover} chosen={area} camera={{ ...camera, y: camera.y + top }} said={said} onChoose={choose} to={stops}/>}
        {sizes && base && !bare && <View pointerEvents="box-none" style={[styles.free, { left: beside ? column : 0, top: 0, width: beside ? W - column : W, height: H }]}>
          <Labels at={base} still={still} hours={hours} moment={moment} lights={lights} shown={SHOWN} onNumbers={nothing} only="hours"/>
          <Slider ref={slider} at={base} hours={hours} moment={moment} lights={lights} label={`${area?.name ?? 'The whole city'}: hour of the day`} spoken={spoken} onMove={nothing}/>
        </View>}
      </View>
      <Curb>
        {wait ?? <Below area={area} use={use} homes={homes} split={split} day={day as LiveDay} days={days} today={today} moment={moment} place={place} choose={(id) => { choose(id); if (!beside) upTo(slider.current, still); }} onDay={onDay} table={table} setTable={setTable}/>}
      </Curb>
      <Change mark={table ? 'table' : ''}>{table && use && <Inside style={styles.below}><All use={use} day={day as LiveDay} moment={moment} narrow={room < 350}/></Inside>}</Change>
      {!!outages && outages.days.length + outages.past.length > 0 && <Part path={PATH} name="outages" title="Power outages"><Outage data={outages} area={area} date={day.date} split={split} onChoose={choose}/></Part>}
      <Part path={PATH} name="numbers" title="Where the numbers come from"><Made outages={!!outages}/></Part>
    </>
  );
}

/** On a phone the street comes up from below, in front of the map. Until then nothing in it moves unseen. */
function Rising({ rise, height, children }: { rise: Moment; height: number; children: ReactNode }) {
  const part = useMoment(rise, (at) => at), foot = footOf(true, useTextScale());
  return <View pointerEvents="none" style={[styles.rising, { height, transform: [{ translateY: (1 - part) * (height - foot) }], display: part ? 'flex' : 'none' }]}>{children}</View>;
}

/** The words above a phone's map: the page's title, the chosen district, or the one under the finger. */
function Peek({ hover, chosen, title, heading, reading, back }: { hover: Hover; chosen?: Area; title: ReactNode; back: ReactNode; heading: (area?: Area) => ReactNode; reading: (area?: Area) => ReactNode }) {
  const area = areaOf(useHover(hover, ({ id }) => id)) ?? chosen;
  return (
    <>
      <View style={GRID}><View style={[CELL, area && styles.unseen]}>{title}</View>{area && <View style={[CELL, styles.end]}>{area === chosen ? back : <View/>}{heading(area)}</View>}</View>
      {reading(area)}
    </>
  );
}

const columns = (hour: number, use: Use, hours: Hour[]): Column<{ name: string; area: Area }>[] => [
  ['District', ({ name }) => name, 2.6],
  ['MW', ({ area: { id } }) => (use[id] ? say(use[id][hour]) : '–'), 0.7],
  ['Per square mile', ({ area: { id, sqmi } }) => (use[id] ? say(use[id][hour] / sqmi) : '–'), 0.9],
  ['Busiest around', ({ area: { id } }) => (use[id] ? noon(hours[highest(use[id])]) : '–'), 1],
];
function All({ use, day, moment, narrow }: { use: Use; day: LiveDay; moment: Moment; narrow: boolean }) {
  const hour = useMoment(moment, (at) => near(at, day.hours)), rows = useMemo(() => AREAS.map((area) => ({ name: area.name, area })), []);
  return <Table title={`${day.title}, ${noon(day.hours[hour])}: an estimate for each district, in megawatts (MW)`} columns={columns(hour, use, day.hours).slice(0, narrow ? 3 : 4)} rows={rows} loose/>;
}

/** One line of a list, which opens its district. */
function Row({ area, value, tight, onPress }: { area: Area; value: string; tight: boolean; onPress: () => void }) {
  return <Pressable role="button" onPress={onPress} style={[styles.item, tight && styles.wraps]}><T kind="small" color={PAPER} style={styles.link}>{area.name}</T><T kind="small" color={PAPER} style={[styles.figures, styles.value]}>{value}</T></Pressable>;
}

const percent = (part: number) => `${part < 0.95 ? part.toFixed(1) : Math.round(part)}%`;
/** What there is to say about the whole city or the chosen district, and others to compare it with. */
function Below({ area, use = {}, homes = {}, split, day, days, today, moment, place, choose, onDay, table, setTable }: { area?: Area; use?: Use; homes?: Local['homes']; split: number; day: LiveDay; days: LiveDay[]; today: string; moment: Moment; place?: Place | null; choose: (id: string) => void; onDay: (date: string) => void; table: boolean; setTable: (open: boolean) => void }) {
  const wide = useWide(), roomy = useRoom(300), { hours } = day, hour = useMoment(moment, (at) => near(at, hours)), time = noon(hours[hour]), own = area && use[area.id];
  const beside = area?.next.map((id) => areaOf(id)!) ?? [], list = beside.length ? beside : ranked(AREAS, use, hour).slice(0, 5); // the Rockaways have only water around them
  const all = useMemo(() => {
    const each = AREAS.flatMap(({ id }) => (use[id] ? [use[id]] : []));
    if (!each.length) return '';
    const { most, count, rest } = peaks(each), at = (list2: number[], word: string) => [...new Set(list2.map((i) => noon(hours[i])))].join(` ${word} `);
    return `${count} of ${each.length} districts are busiest around ${at(most, 'or')}${rest.length ? `, the others ${rest[0] === rest[1] ? 'around' : 'between'} ${at(rest, 'and')}` : ''}.`;
  }, [use, hours]);
  const words = !area ? all : own ? `Busiest around ${noon(hours[highest(own)])}, at about ${say(Math.max(...own))} megawatts. At ${time}, it uses about ${percent((100 * own[hour]) / hours[hour].q50)} of the city's electricity.${homes[area.id] ? ` Homes use about ${homes[area.id]}% of its electricity over a year.` : ''}`
    : 'PSEG Long Island serves the Rockaways for the Long Island Power Authority. They are not part of this forecast.';
  const hoods = area ? hoodsOf(area).join(', ') : '', drawn = !place ? '' : place.name === area?.name ? `This street is made up, but its mix of buildings is the district's. ${place.text}` : `The street is a drawing of ${place.name}.`;
  return (
    <>
      <View style={[styles.tools, wide && styles.toolsWide]}>
        {days.length > 1 ? <Switch label="Day" options={days.map(({ date }) => [date, date === today ? 'Today' : 'Tomorrow'] as const)} chosen={day.date} onChoose={onDay}/> : <T kind="strong" color={PAPER}>{day.date && day.date !== today ? 'Tomorrow' : 'Today'}</T>}
        <Quiet label={table ? 'Hide the table' : 'All districts as a table'} kind="small" color={PAPER} aria-expanded={table} onPress={() => setTable(!table)}/>
      </View>
      <View style={wide ? styles.columns : styles.stack}>
        <View style={[wide && (split ? { width: split - 48, maxWidth: '55%' } : styles.half), styles.said]}>
          <T color={PAPER} style={styles.wording}>{words}</T>
          <Words mark={area?.id ?? ''}><T kind="small" color={PAPER} style={styles.small}>{area ? `${hoods === area.name ? '' : `Includes ${hoods}. `}${drawn}`
            : "No hourly electricity use is published for any part of the city, so these numbers are estimates. The districts, the airports, the subway and other uses add up to Gridcast's forecast for the city."}</T></Words>
        </View>
        <View style={wide && styles.half}>
          <T kind="strong" color={PAPER} style={styles.list}>{beside.length ? `Neighboring districts at ${time}` : `Most electricity for their size at ${time}`}</T>
          {list.map((each) => <Row key={each.id} area={each} tight={!roomy} value={use[each.id] ? `${say(use[each.id][hour])} MW, ${say(use[each.id][hour] / each.sqmi)} per sq mi` : 'No number'} onPress={() => choose(each.id)}/>)}
        </View>
      </View>
    </>
  );
}

const METHOD = 'https://github.com/asarkar17812/gridcast/blob/main/docs';
/** How the numbers are made, how well they did, and whose data are in them. */
const Made = ({ outages }: { outages: boolean }) => (
  <Inside style={styles.made}>
    <T style={styles.wording}>How much each district uses comes from Con Edison's measured use by ZIP code and month. Tested on a year it hadn't seen, a typical ZIP code area's part of the city was off by about 4%.</T>
    <T style={styles.wording}>The hours come from models of typical buildings and can't be checked hour by hour. In summer, the busiest hour fits the times that Con Edison publishes for 55 of 66 local grids. The city's own busiest hour fits 50. Nothing checks the hours in winter. <Out inline href={`${METHOD}/local_demand.md`}>Method and tests</Out></T>
    <T kind="small" soft style={styles.wording}>{`Data for the map: New York State's Utility Energy Registry (NYSERDA), NYC Open Data, U.S. Energy Information Administration, and ComStock and ResStock (National Laboratory of the Rockies, U.S. Department of Energy).${outages ? ' For outages: reports to 311 (NYC Open Data), forecasts by the National Weather Service, and EAGLE-I (Oak Ridge National Laboratory, CC BY 4.0), counted by day and month.' : ''}`}</T>
  </Inside>
);

/** The time in seconds, new with every hour. A reader's clock can be hours or days off, so the service's counts then. */
function useClock(service?: number) {
  const [seconds, setSeconds] = useState(() => Date.now() / 1000);
  useEffect(() => {
    const look = () => setSeconds((was) => (Math.floor(was / 3600) === Math.floor(Date.now() / 3600000) ? was : Date.now() / 1000));
    const clock = setInterval(look, 30000); // a computer that slept is late for anything longer
    return () => clearInterval(clock);
  }, []);
  const off = useMemo(() => { const by = service ? service - Date.now() / 1000 : 0; return Math.abs(by) > 900 ? by : 0; }, [service]);
  return seconds + off;
}

export default function LocalMap() {
  const live = useApi<Live>('live'), local = useApi<Local>('local'), year = useApi<Year>('year'), reports = useApi<Outages>('outages').data, known = useScreenKnown();
  const [chosen, setChosen] = useState<string>(), now = useClock(live.data?.now), today = dateOf(now);
  // At midnight, in a page that was left open, a day ends and the next one is today
  const days = useMemo(() => live.data?.days.filter(({ date }) => date >= today && local.data?.days.some((each) => each.date === date)) ?? [], [live.data, local.data, today]);
  const outages = useMemo(() => reports && { ...reports, days: reports.days.filter(({ date }) => date >= today).map((each) => ({ ...each, today: each.date === today })) }, [reports, today]);
  const day = days.find(({ date }) => date === chosen) ?? days[0], use = local.data?.days.find(({ date }) => date === day?.date)?.areas;
  const none = useMemo((): Day => { // the map at this hour, while its numbers are on their way or don't come
    const { month } = known ? newYork() : { month: 6 }, { sunrise, sunset, kinds } = year.data!.months[month - 1];
    return { date: '', month, sunrise, sunset, hot: false, hours: kinds[0].q50.map((q50, clock) => ({ name: `${clock % 12 || 12} ${clock < 12 ? 'AM' : 'PM'}`, clock, q05: q50, q50, q95: q50 })) };
  }, [known, year.data]);
  const start = day?.date === today ? Math.max(0, day.hours.findIndex(({ start: from }) => now < from! + 3600)) : known ? newYork().clock : 12, failed = local.failed || live.failed, here = !!local.data && !!live.data;
  return (
    <Screen path={PATH} tab={TAB}>
      <City day={day ?? none} days={days} use={use} homes={local.data?.homes} outages={outages} bare={!day} start={start} today={today} onDay={setChosen}
        wait={day ? undefined : <View style={styles.wait}>{failed ? <Waiting failed onRoad retry={() => { live.retry(); local.retry(); }}/> : <T color={PAPER}>{here ? 'There are no numbers for the map right now. This page looks for new ones every hour.' : 'Getting the latest numbers.'}</T>}</View>}/>
    </Screen>
  );
}

const styles = StyleSheet.create({
  picture: { overflow: 'hidden' },
  free: { position: 'absolute' },
  pane: { overflow: 'hidden' },
  edge: { width: 3, backgroundColor: COAL },
  key_: { pointerEvents: 'none' },
  rising: { position: 'absolute', left: 0, right: 0, bottom: 0, overflow: 'hidden', borderTopWidth: 3, borderColor: COAL },
  words: { gap: 8 },
  find: { marginTop: 10 },
  flow: { gap: 10, paddingVertical: 8 },
  head: { gap: 0 },
  place: { flexShrink: 1 },
  leastName: { fontSize: size(20), lineHeight: size(24) },
  smallName: { fontSize: size(22), lineHeight: size(26) },
  phoneName: { fontSize: size(21), lineHeight: size(25) },
  phoneHead: { paddingTop: 8, gap: 2 },
  brand: { flexDirection: 'row', alignItems: 'center', gap: 6 },
  name: { flexDirection: 'row', alignItems: 'flex-start', justifyContent: 'space-between', gap: 14, minHeight: size(60) },
  end: { justifyContent: 'space-between', alignItems: 'flex-start', paddingTop: 4 },
  unseen: { opacity: 0 },
  back: { minHeight: 44, flexDirection: 'row', alignItems: 'center', gap: 6, paddingLeft: 10, paddingRight: 14, backgroundColor: PAPER, borderWidth: 1.5, borderColor: COAL, userSelect: 'none' },
  reading: { flexDirection: 'row', alignItems: 'center', columnGap: 16, minHeight: 76 },
  number: { flexShrink: 0, ...(Platform.OS === 'web' && { textWrap: 'nowrap' } as object) },
  wraps: { flexWrap: 'wrap' },
  beside: { flexShrink: 1 },
  row: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  figures: { fontVariant: ['tabular-nums'] },
  key: { width: 20, height: 14, borderWidth: 1.5, borderColor: COAL, backgroundColor: YELLOW },
  estimate: { height: 9, backgroundColor: PAPER },
  within: { position: 'absolute', left: 0, right: 0, top: 4.2, height: 2.6, backgroundColor: COAL },
  tools: { gap: 2 },
  toolsWide: { flexDirection: 'row', alignItems: 'center', gap: 24 },
  columns: { flexDirection: 'row', gap: 48 },
  stack: { gap: 16 },
  half: { flex: 1 },
  said: { gap: 8 },
  item: { minHeight: 44, flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 14, borderTopWidth: 1, borderColor: '#5b6968' },
  link: { textDecorationLine: 'underline', flexShrink: 1 },
  value: { flexShrink: 0 },
  wording: { maxWidth: 600 },
  small: { maxWidth: 520 },
  list: { paddingBottom: 8 },
  made: { gap: 14 },
  below: { paddingTop: 24 },
  wait: { minHeight: 220 },
});
