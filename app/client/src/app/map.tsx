import { usePathname } from 'expo-router';
import { type ReactNode, useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react';
import { type DimensionValue, Platform, Pressable, StyleSheet, View, type ViewInstance } from 'react-native';
import Svg, { Path } from 'react-native-svg';

import { type Hour, type Live, type LiveDay, type Local, type Outages, useApi, type Year } from '../api';
import { type Area, AREAS, areaOf, boroughOf, hoodsOf } from '../map/areas';
import { useChoice } from '../map/choice';
import { CityMap, Key, Sign, Stops, type Use, whole } from '../map/city';
import { Find } from '../map/find';
import { keyAt } from '../map/ground';
import { Hover, useHover } from '../map/hover';
import { bandOf, busy, FULL, highest, lineOf, marksOf, ranked, say, topOver } from '../map/numbers';
import { Outage } from '../map/outages';
import { footOf, Hours, type Line, Low, Street, useFrame } from '../map/street';
import { useStreet } from '../map/streets';
import { page } from '../page';
import { CELL, GRID, Inside, Part, Quiet, Screen, T, upTo, Waiting } from '../parts/basics';
import { Change, Fades, Words } from '../parts/change';
import { Curb, Switch } from '../parts/days';
import { Mark } from '../parts/mark';
import { type Column, Table } from '../parts/table';
import type { Place } from '../places/all';
import { type Light, lightAt, type Skies } from '../street/light';
import { between, last, Moment, near, newYork, useMoment, useStill } from '../street/moment';
import { about, Above, called, Labels, mw, ringed, Slider, useDry, useInk, useSoft } from '../street/picture';
import { useFront } from '../street/town';
import { COAL, PAPER, size, useGutter, usePage, useRoom, useScreenKnown, useTextScale, useWide, YELLOW } from '../theme';

const TAB = "Where New York City uses electricity, by district | Gridcast", PATH = '/map';
export const generateMetadata = () => page(PATH, TAB, "A map of New York City's 59 community districts, coloured by how much electricity each is likely to use in every hour of today and tomorrow. An estimate that splits Gridcast's forecast for the city.",
  'preview-map.png', 'A map of New York City. Midtown and the districts beside it have the lightest colours, for the most electricity use for their size. Staten Island and eastern Queens have the darkest.');
const TITLE = 'Where the city uses electricity', LEAD = "An estimate that splits Gridcast's forecast for the whole city by district.";
const SHOWN = { outcome: false, normal: false }, nothing = () => {};

const noon = (hour: Hour) => called(hour).replace('Noon', 'noon').replace('12 AM', 'midnight');
const heightOf = (beside: boolean) => (Platform.OS === 'web' ? (beside ? 'clamp(540px, calc(100svh - 190px), 860px)' : 'clamp(560px, calc(100svh - 176px), 760px)') : 640) as DimensionValue;

/** The number of the district or the city at this moment, and what belongs to it. */
function Reading({ hours, mw: own, area, moment, ink, small, when }: { hours: Hour[]; mw?: number[]; area?: Area; moment: Moment; ink: string; small: boolean; when: (hour: Hour) => string }) {
  const hour = useMoment(moment, (at) => near(at, hours)), title = when(hours[hour]);
  const now = useMoment(moment, (at) => (area ? (own ? say(between(own, at)) : '–') : about(between(hours.map(({ q50 }) => q50), at))));
  const range = useMoment(moment, (at) => `${about(between(hours.map(({ q05 }) => q05), at))} to ${about(between(hours.map(({ q95 }) => q95), at))}`);
  const lines = area ? (own ? [`${say(own[hour] / area.sqmi)} MW per square mile`, `${say((100 * own[hour]) / hours[hour].q50)}% of the city's use`] : ['Another utility serves it', 'Not part of this forecast']) : [`Likely ${range}`];
  const kind = small ? 'small' : 'body', points = small ? 40 : 56;
  return (
    <View aria-hidden style={styles.reading}>
      <T kind="huge" color={ink} style={[styles.figures, { fontSize: size(points), lineHeight: size(points * 1.06) }]}>{now}<T kind="unit" color={ink}>{' MW'}</T></T>
      <View style={styles.beside}>
        <T kind={small ? 'smallStrong' : 'strong'} color={ink}>{title}</T>
        {lines.map((line, i) => <View key={i} style={styles.row}>{!area && <View style={styles.key}><View style={styles.within}/></View>}<T kind={kind} color={ink} style={styles.figures}>{line}</T></View>)}
      </View>
    </View>
  );
}

const Arrow = () => <Svg width={14} height={14} viewBox="0 0 16 16" aria-hidden><Path d="M10 2L4 8l6 6" fill="none" stroke={COAL} strokeWidth={2.8}/></Svg>;
const Back = ({ onPress }: { onPress: () => void }) => (
  <Pressable role="button" onPress={onPress} style={styles.back}><Arrow/><T kind="smallStrong" color={COAL}>Whole city</T></Pressable>
);

type Day = LiveDay | (Pick<LiveDay, 'hours' | 'month' | 'sunrise' | 'sunset' | 'hot'> & { date: '' });
type Shown = { day: Day; days: LiveDay[]; use?: Use; draft?: string; bare: boolean; wait?: ReactNode; outages?: Outages; onDay: (date: string) => void; start: number };

function City({ day, days, use, draft, bare, wait, onDay, start, outages }: Shown) {
  const wide = useWide(), beside = useRoom(980), still = useStill(), scale = useTextScale(), gutter = useGutter(), width = usePage(), here = usePathname() === PATH;
  const [area, open] = useChoice(), [hover] = useState(() => new Hover()), [moment] = useState(() => new Moment(start));
  const [box, setBox] = useState<{ width: number; height: number }>(), [head, setHead] = useState<number>(), [table, setTable] = useState(false);
  const slider = useRef<ViewInstance>(null), narrow = !beside;
  useEffect(() => { moment.still = still; }, [moment, still]);
  useEffect(() => () => moment.stop(), [moment]);
  useLayoutEffect(() => { if (!bare) moment.set(start); }, [bare]); // eslint-disable-line react-hooks/exhaustive-deps -- once, when there are numbers
  useFront(PATH, moment, here);
  const { hours } = day, own = area && use?.[area.id];
  useLayoutEffect(() => (here ? () => { last.clock = hours[near(moment.bound, hours)].clock; } : undefined), [here, hours, moment]);

  const lights = useMemo(() => hours.map((_, i) => lightAt(day, i)), [day, hours]), soft = useSoft(lights, still);
  const place = useStreet(area?.id, here), ink = useInk(moment, soft), water = useMoment(moment, (at) => keyAt(soft, at)), dry = useDry(moment, soft);
  const line = useMemo((): Line => {
    if (!area || !own) {
      const most = Math.max(...hours.map(({ q95 }) => q95)), top = Math.ceil((most * 1.08) / 1000) * 1000, marks = marksOf(top);
      return { hours: bandOf(hours, top), marks: area ? [] : marks.map((mark) => (mark / top) * FULL), names: marks.map((mark, i) => mw(mark) + (i ? '' : ' MW')), alone: false };
    }
    const top = topOver(Math.max(...own)), marks = marksOf(top);
    return { hours: lineOf(hours, own, top, 85), marks: marks.map((mark) => (mark / top) * FULL), names: marks.map((mark, i) => mw(mark) + (i ? '' : ' MW')), alone: true };
  }, [area, own, hours]);

  const when = useCallback((hour: Hour) => `${called(hour)}${'degrees' in hour ? `, ${hour.degrees}°F` : ''}`, []);
  const choose = useCallback((id?: string) => { hover.set(); open(id); }, [hover, open]);
  useEffect(() => {
    if (Platform.OS !== 'web' || !here) return undefined;
    const press = (event: KeyboardEvent) => { if (event.key === 'Escape' && !event.defaultPrevented && !(event.target instanceof HTMLInputElement)) choose(undefined); };
    window.addEventListener('keydown', press);
    return () => window.removeEventListener('keydown', press);
  }, [here, choose]);
  const said = useCallback((each: Area) => {
    const numbers = use?.[each.id], hour = near(moment.at, hours);
    return `${each.name}, ${boroughOf(each)}: ${numbers ? `about ${say(numbers[hour])} megawatts at ${noon(hours[hour])}, ${say(numbers[hour] / each.sqmi)} per square mile` : 'no number, another utility serves it'}`;
  }, [use, hours, moment]);
  const spoken = (hour: Hour) => { const i = hours.indexOf(hour), of = i < 0 ? 0 : i; return `${hour.name}: ${own ? `about ${say(own[of])} megawatts in ${area!.name}` : `about ${about(hours[of].q50)} megawatts in the whole city`}`; };

  // The map's part of the picture, and the street's
  const foot = footOf(narrow, scale), W = box?.width ?? 0, H = box?.height ?? 0;
  const column = beside ? Math.round(Math.max(W * 0.44, Math.min(gutter + 250 * scale + 0.47 * Math.min(H - 28, 900) + 16, W * 0.54))) : W;
  const top = beside ? 0 : head ?? 0, high = beside ? H : Math.max(0, H - top - foot), low = Math.round(high * 0.62);
  const base = useFrame(beside ? W - column : W, H, top, hours.length, narrow, undefined), camera = useMemo(() => whole(column, high, beside), [column, high, beside]);
  const [rise] = useState(() => new Moment(0)), up = !beside && !!area;
  useLayoutEffect(() => { rise.still = still || beside; rise.glide(+up, up ? 420 : 320); }, [up, still, beside, rise]);
  useEffect(() => () => rise.stop(), [rise]);

  const reading = (of?: Area) => <Reading hours={hours} mw={of && use?.[of.id]} area={of} moment={moment} ink={ink} small={!beside} when={when}/>;
  const title = <View style={styles.words}><T kind={wide ? 'heading' : 'phoneTitle'} role="heading" aria-level={1} color={ink}>{TITLE}</T><T kind="small" color={ink}>{LEAD}</T></View>;
  const heading = (of?: Area) => <T kind={beside ? 'heading' : 'phoneLarge'} role="heading" aria-level={2} color={ink} style={!beside && styles.phoneName}>{of?.name ?? 'The whole city'}</T>;
  const sizes = W > 0 && (beside || head !== undefined), street = (box2: { width: number; height: number; top: number }) => (
    <Street {...box2} narrow={narrow} line={line} place={place} skies={day} lights={lights} soft={soft} moment={moment} still={still} here={here} bare={bare || (!!area && !own)}/>);
  return (
    <>
      {draft && <View style={styles.draft}><T kind="smallStrong" color={COAL}>{`Draft: the districts' numbers are ${draft}`}</T></View>}
      <View testID="picture" style={[styles.picture, { backgroundColor: water.split(' ')[0], minHeight: heightOf(beside) }]}
        onLayout={({ nativeEvent: { layout } }) => setBox((old) => (old?.width === layout.width && old.height === layout.height ? old : { width: layout.width, height: layout.height }))}>
        <Above moment={moment} lights={soft} here={here}/>
        {sizes && base && <>
          <View style={[styles.free, { left: 0, top, width: column, height: high }]}>
            <CityMap width={column} height={high} beside={beside} still={still} lights={soft} hover={hover} chosen={area} onChoose={choose} own={beside ? high : high - low} use={use} moment={moment}/>
            <Fades on={!up} style={[styles.free, styles.key_, beside ? { right: 14, bottom: 10 } : { left: gutter - 6, top: 60 }]}><Key small={!beside} color={ink}/></Fades>
          </View>
          {beside ? <><View style={[styles.free, styles.pane, { left: column, top: 0, width: W - column, height: H }]}>{street({ width: W - column, height: H, top: (head ?? 130) + 34 })}</View><View style={[styles.free, styles.edge, { left: column - 3, top: 0, height: base.street }]}/></>
            : <><Low><Hours at={base} lights={lights} moment={moment} hours={hours}/></Low><Rising rise={rise} height={low + foot}>{street({ width: W, height: low + foot, top: 30 })}</Rising></>}
        </>}
        {beside ? <>
          <View style={[styles.free, { left: gutter, top: 6, width: 250 * scale }]}>{title}<View style={styles.find}><Find onChoose={choose}/></View></View>
          <View testID="head" onLayout={({ nativeEvent: { layout } }) => setHead(layout.height)} style={[styles.free, styles.head, dry !== '' && ringed(dry), { left: column + 24, right: gutter, top: 6 }]}>
            <View style={styles.name}>{heading(area)}{area && <Back onPress={() => choose(undefined)}/>}</View>
            {reading(area)}
          </View>
          {sizes && <Sign hover={hover} chosen={area} camera={camera} width={column} height={high} corner={{ right: gutter + 250 * scale + 12, bottom: 170 * scale }} use={use} moment={moment} hourName={(hour) => noon(hours[hour])}/>}
        </> : (
          <View testID="head" onLayout={({ nativeEvent: { layout } }) => setHead(layout.height)} style={[styles.phoneHead, dry !== '' && ringed(dry), { paddingHorizontal: gutter }]}>
            {!wide && <View style={styles.brand}><Mark size={30} edge={ink}/><T kind="phoneLarge" color={ink}>Gridcast</T></View>}
            <Peek hover={hover} chosen={area} title={title} heading={heading} reading={reading} back={<Back onPress={() => choose(undefined)}/>}/>
          </View>
        )}
        {sizes && !beside && !area && <View style={[styles.free, { left: gutter - 6, top: top + 6, width: 178 * scale }]}><Find onChoose={choose}/></View>}
        {sizes && <Stops hover={hover} chosen={area} camera={{ ...camera, y: camera.y + top }} said={said} onChoose={choose}/>}
        {sizes && base && !bare && <View pointerEvents="box-none" style={[styles.free, { left: beside ? column : 0, top: 0, width: beside ? W - column : W, height: H }]}>
          <Labels at={base} still={still} hours={hours} moment={moment} lights={lights} shown={SHOWN} onNumbers={nothing} only="hours"/>
          <Slider ref={slider} at={base} hours={hours} moment={moment} lights={lights} label={`${area?.name ?? 'The whole city'}: hour of the day`} spoken={spoken} onMove={nothing}/>
        </View>}
      </View>
      <Curb>
        {wait ?? <Below area={area} use={use} day={day as LiveDay} days={days} moment={moment} place={place} choose={(id) => { choose(id); if (!beside) upTo(slider.current, still); }} onDay={onDay} table={table} setTable={setTable}/>}
      </Curb>
      <Change mark={table ? 'table' : ''}>{table && use && <Inside style={styles.below}><All use={use} day={day as LiveDay} moment={moment}/></Inside>}</Change>
      {!!outages && outages.chance.length + outages.past.length > 0 && <Part path={PATH} name="outages" title="Could the power go out?"><Outage data={outages} area={area} date={day.date} onChoose={choose}/></Part>}
    </>
  );
}

/** On a phone the street comes up from below, in front of the map. */
function Rising({ rise, height, children }: { rise: Moment; height: number; children: ReactNode }) {
  const part = useMoment(rise, (at) => at), foot = footOf(true, useTextScale());
  return <View pointerEvents="none" style={[styles.rising, { height, transform: [{ translateY: (1 - part) * (height - foot) }], opacity: part ? 1 : 0 }]}>{children}</View>;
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
function All({ use, day, moment }: { use: Use; day: LiveDay; moment: Moment }) {
  const hour = useMoment(moment, (at) => near(at, day.hours)), rows = useMemo(() => AREAS.map((area) => ({ name: area.name, area })), []);
  return <Table title={`${day.title}, ${noon(day.hours[hour])}: an estimate for each district, in megawatts (MW)`} columns={columns(hour, use, day.hours)} rows={rows}/>;
}

/** One line of a list, which opens its district. */
function Row({ area, value, onPress }: { area: Area; value: string; onPress: () => void }) {
  return <Pressable role="button" onPress={onPress} style={styles.item}><T kind="small" color={PAPER} style={styles.link}>{area.name}</T><T kind="small" color={PAPER} style={styles.figures}>{value}</T></Pressable>;
}

function Below({ area, use = {}, day, days, moment, place, choose, onDay, table, setTable }: { area?: Area; use?: Use; day: LiveDay; days: LiveDay[]; moment: Moment; place?: Place | null; choose: (id: string) => void; onDay: (date: string) => void; table: boolean; setTable: (open: boolean) => void }) {
  const wide = useWide(), { hours } = day, hour = useMoment(moment, (at) => near(at, hours)), time = noon(hours[hour]);
  const counted = AREAS.filter(({ id }) => use[id]), at = counted.filter(({ id }) => busy(use[id], hour)).length, own = area && use[area.id];
  const beside = area?.next.map((id) => areaOf(id)!) ?? [], list = beside.length ? beside : ranked(AREAS, use, hour).slice(0, 5); // the Rockaways have only water around them
  const top = counted.map(({ id }) => highest(use[id])), [first, latest] = [Math.min(...top), Math.max(...top)].map((i) => (counted.length ? noon(hours[i]) : ''));
  const words = !area ? `${at ? `${at} of ${counted.length} districts ${at > 1 ? 'are' : 'is'}` : 'No district is'} close to ${at > 1 ? 'their' : 'its'} busiest hour at ${time}. ${first === latest ? `All are busiest around ${first}.` : `The busiest hours lie between ${first} and ${latest}.`}`
    : own ? `Busiest around ${noon(hours[highest(own)])}, at about ${say(Math.max(...own))} megawatts.` : 'The Long Island Power Authority brings electricity to the Rockaways. Gridcast forecasts the rest of the city.';
  return (
    <>
      <View style={[styles.tools, wide && styles.toolsWide]}>
        {days.length > 1 ? <Switch label="Day" options={days.map(({ date }, i) => [date, i ? 'Tomorrow' : 'Today'] as const)} chosen={day.date} onChoose={onDay}/> : <T kind="strong" color={PAPER}>Today</T>}
        <Quiet label={table ? 'Hide the table' : 'All districts as a table'} kind="small" color={PAPER} aria-expanded={table} onPress={() => setTable(!table)}/>
      </View>
      <View style={wide ? styles.columns : styles.stack}>
        <View style={[wide && styles.half, styles.said]}>
          <T color={PAPER}>{words}</T>
          {area && <Words mark={area.id}><T kind="small" color={PAPER}>{`${hoodsOf(area).join(', ') === area.name ? '' : `Includes ${hoodsOf(area).join(', ')}. `}${place?.text && place.name === area.name ? `The street is drawn from the district's buildings. ${place.text}` : ''}`}</T></Words>}
        </View>
        <View style={wide && styles.half}>
          <T kind="strong" color={PAPER}>{beside.length ? `Next to it at ${time}` : `The most for their size at ${time}`}</T>
          {list.map((each) => <Row key={each.id} area={each} value={use[each.id] ? `${say(use[each.id][hour])} MW, ${say(use[each.id][hour] / each.sqmi)} per sq mi` : 'No number'} onPress={() => choose(each.id)}/>)}
        </View>
      </View>
    </>
  );
}

export default function LocalMap() {
  const live = useApi<Live>('live'), local = useApi<Local>('local'), year = useApi<Year>('year'), outages = useApi<Outages>('outages').data, known = useScreenKnown();
  const [chosen, setChosen] = useState<string>();
  const days = useMemo(() => live.data?.days.filter(({ date }) => local.data?.days.some((each) => each.date === date)) ?? [], [live.data, local.data]);
  const now = Date.now() / 1000, day = days.find(({ date }) => date === chosen) ?? days[0], use = local.data?.days.find(({ date }) => date === day?.date)?.areas;
  const none = useMemo((): Day => { // the map at this hour, while its numbers are on their way or don't come
    const { month } = known ? newYork() : { month: 6 }, { sunrise, sunset, kinds } = year.data!.months[month - 1];
    return { date: '', month, sunrise, sunset, hot: false, hours: kinds[0].q50.map((q50, clock) => ({ name: `${clock % 12 || 12} ${clock < 12 ? 'AM' : 'PM'}`, clock, q05: q50, q50, q95: q50 })) };
  }, [known, year.data]);
  const start = day ? Math.max(0, day.hours.findIndex(({ start: from }) => now < from! + 3600)) : known ? newYork().clock : 12, failed = local.failed || live.failed || (!!local.data && !!live.data && !days.length);
  return (
    <Screen path={PATH} tab={TAB}>
      <City day={day ?? none} days={days} use={use} draft={local.data?.draft} outages={outages} bare={!day} start={start} onDay={setChosen}
        wait={day ? undefined : <View style={styles.wait}>{failed ? <Waiting failed onRoad retry={() => { live.retry(); local.retry(); }}/> : <T color={PAPER}>Getting the latest numbers.</T>}</View>}/>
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
  words: { gap: 4 },
  find: { marginTop: 10, width: 210 },
  head: { gap: 0 },
  phoneName: { fontSize: size(21), lineHeight: size(25) },
  phoneHead: { paddingTop: 8, gap: 2 },
  brand: { flexDirection: 'row', alignItems: 'center', gap: 6 },
  name: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 14, minHeight: 66 },
  end: { justifyContent: 'space-between', alignItems: 'flex-start', gap: 4, paddingTop: 8 },
  unseen: { opacity: 0 },
  back: { minHeight: 44, flexDirection: 'row', alignItems: 'center', gap: 6, paddingLeft: 10, paddingRight: 14, backgroundColor: PAPER, borderWidth: 1.5, borderColor: COAL, userSelect: 'none' },
  reading: { flexDirection: 'row', alignItems: 'center', columnGap: 16, minHeight: 76 },
  beside: { flexShrink: 1 },
  row: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  figures: { fontVariant: ['tabular-nums'] },
  key: { width: 20, height: 14, borderWidth: 1.5, borderColor: COAL, backgroundColor: YELLOW },
  within: { position: 'absolute', left: 0, right: 0, top: 4.2, height: 2.6, backgroundColor: COAL },
  draft: { alignItems: 'center', backgroundColor: PAPER, paddingVertical: 4 },
  tools: { gap: 2 },
  toolsWide: { flexDirection: 'row', alignItems: 'center', gap: 24 },
  columns: { flexDirection: 'row', gap: 72 },
  stack: { gap: 16 },
  half: { flex: 1 },
  said: { gap: 8 },
  item: { minHeight: 44, flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 14, borderTopWidth: 1, borderColor: '#5b6968' },
  link: { textDecorationLine: 'underline', flexShrink: 1 },
  below: { paddingTop: 24 },
  wait: { minHeight: 220 },
});
