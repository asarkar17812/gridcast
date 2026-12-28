// The saved forecasts by week, by month and by year, and all days of one kind.
import { type ReactNode, useEffect, useMemo, useRef, useState } from 'react';
import { Platform, Pressable, StyleSheet, View, type ViewInstance } from 'react-native';
import Svg, { Path } from 'react-native-svg';

import { type Average, type DayKind, type Days, type Letter as Data, type Line, type Saved, useApi } from '../api';
import type { Checked } from '../check';
import { useStill } from '../street/moment';
import { COAL, PAPER, ROAD, useColors, useRoom, useTextScale, useWalls, useWide } from '../theme';
import { Block } from './block';
import { Quiet, T, Waiting } from './basics';
import { Shape } from './daily';
import { Curb, Switch, useKeys } from './days';
import { Found } from './found';
import { House, MONTHS } from './house';
import { Letter, Letters, scaleOf } from './letters';
import { usePlace, type View as Name } from './place';
import { type Column, Table } from './table';
import { KINDS, Legend, Mark, type Wish } from './window';

const VIEWS = [['week', 'Week'], ['month', 'Month'], ['year', 'Year']] as const;
const WISHES = ['all', 'worst', 'stormy', 'hot', 'freezing', 'snowy', 'surge', 'drop'] as const;
const FIRST = '2026-01', WORST = 5; // the first month with a forecast, and how many days of a month are its worst
const AVERAGED = 10; // days. The service sends no average of fewer

const nameOf = (wish: Wish, short: boolean) => (wish === 'all' ? (short ? 'All' : 'All days') : wish === 'worst' ? (short ? 'Worst' : 'Worst days') : KINDS[wish][short ? 'short' : 'name']);
const spell = (month: string) => `${MONTHS[Number(month.slice(5)) - 1]} ${month.slice(0, 4)}`;
const later = (month: string, by: number) => { const all = Number(month.slice(0, 4)) * 12 + Number(month.slice(5)) - 1 + by; return `${Math.floor(all / 12)}-${String((all % 12) + 1).padStart(2, '0')}`; };
const shift = (day: string, by: number) => new Date(Date.parse(day) + by * 86400000).toISOString().slice(0, 10);
/** 'December 25 to 28, 2026' */
function span(from: string, to: string) {
  const [a, b] = [from, to].map((day) => `${MONTHS[Number(day.slice(5, 7)) - 1]} ${Number(day.slice(8))}`), same = from.slice(0, 7) === to.slice(0, 7);
  return from === to ? `${a}, ${to.slice(0, 4)}` : `${a}${from.slice(0, 4) === to.slice(0, 4) ? '' : `, ${from.slice(0, 4)}`} to ${same ? Number(to.slice(8)) : b}, ${to.slice(0, 4)}`;
}
const count = (days: number, wish: Wish) => `${days || 'No'} ${wish === 'all' || wish === 'worst' ? (days === 1 ? 'day' : 'days') : KINDS[wish][days === 1 ? 'day' : 'days']}`;

/** The days a reader asked for: all, the worst, or those of one kind, newest first. */
function pick(lines: Line[], wish: Wish, turned: boolean, most = Infinity) {
  if (wish === 'all') return lines;
  const byMiss = (all: Line[], sign: number) => all.filter(({ score }) => score).sort((a, b) => sign * (a.score!.gridcast - b.score!.gridcast) || b.day.localeCompare(a.day));
  if (wish === 'worst') return byMiss(lines, turned ? 1 : -1).slice(0, most);
  const same = lines.filter(({ kinds }) => kinds.includes(wish)).reverse();
  return turned ? [...byMiss(same, -1), ...same.filter(({ score }) => !score)] : same;
}

// Controls ----------------------------------------------------------------------------------------------------------------------

function Arrow({ back, label, off, onPress }: { back?: boolean; label: string; off: boolean; onPress: () => void }) {
  const colors = useColors();
  return (
    <Pressable role="button" aria-label={label} aria-disabled={off} disabled={off} onPress={onPress} style={({ pressed }) => [styles.arrow, { opacity: off ? 0.35 : 1, backgroundColor: pressed ? colors.press : 'transparent' }]}>
      <Svg width={24} height={24} viewBox="0 0 24 24" aria-hidden><Path d={back ? 'M15 4L7 12L15 20' : 'M9 4L17 12L9 20'} fill="none" stroke={colors.ink} strokeWidth={3.4}/></Svg>
    </Pressable>
  );
}

const COLUMNS = ['28%', '25%', '26%', '21%'] as const; // as wide as their words need on a phone

function Wishes({ wish, choose }: { wish: Wish; choose: (wish: Wish) => void }) {
  const colors = useColors(), wide = useRoom(1180), four = useRoom(370), keys = useKeys(WISHES, wish, choose);
  return (
    <View role="radiogroup" aria-label="Which days" style={[styles.wishes, wide && styles.wideWishes]}>
      {WISHES.map((each, i) => (
        <Pressable key={each} role="radio" aria-checked={each === wish} aria-label={nameOf(each, false)} onPress={() => { if (each !== wish) choose(each); }} {...keys(i)}
          style={[styles.wish, !wide && [styles.quarter, { width: four ? COLUMNS[i % 4] : '33.3%' }], { borderColor: each === wish ? colors.ink : 'transparent' }]}>
          <View style={styles.tag}><Mark of={each} size={wide ? 24 : 20}/></View>
          <T kind={wide ? (each === wish ? 'strong' : 'body') : each === wish ? 'smallStrong' : 'small'}>{nameOf(each, !wide)}</T>
        </Pressable>
      ))}
    </View>
  );
}

/** What comes into view fades in from its side: the left is earlier, as on the edge of a letter. */
function Arrive({ mark, from, children }: { mark: string; from: number; children: ReactNode }) {
  const own = useRef<ViewInstance>(null), was = useRef(mark), still = useStill();
  useEffect(() => {
    if (was.current === mark) return;
    was.current = mark;
    if (Platform.OS !== 'web') return;
    const node = own.current as unknown as HTMLElement | null;
    node?.animate?.([{ opacity: 0, transform: still || !from ? 'none' : `translateX(${28 * from}px)` }, { opacity: 1, transform: 'none' }], { duration: 240, easing: 'cubic-bezier(0.2, 0.7, 0.2, 1)' });
  }, [mark, from, still]);
  return <View style={styles.arrive}><View ref={own} style={styles.view}>{children}</View></View>;
}

// Numbers -----------------------------------------------------------------------------------------------------------------------

const WHO = [['gridcast', 'Gridcast'], ['simple_rule', 'Simple rule'], ['operator', 'Grid operator']] as const;

function Averages({ of, color }: { of: NonNullable<Average['miss']>; color?: string }) {
  const wide = useWide();
  return (
    <View role="list" style={[styles.three, wide && styles.wideThree]}>
      {WHO.map(([who, name]) => (
        <View key={who} role="listitem" style={!wide && styles.third}>
          <View style={styles.one}>
            <View style={styles.chip}><Svg width={26} height={26} viewBox="-13 -13 26 26" aria-hidden><Shape who={who} r={7}/></Svg></View>
            <T kind="sign" color={color} style={styles.figure}>{of[who]}</T>
          </View>
          <T kind="small" color={color}>{name}</T>
        </View>
      ))}
    </View>
  );
}

const AFTER = 'Gridcast was run on these days in December 2026, after they were over.';
const OPEN = 'The test runs until December 31, 2027. These figures are unfinished and decide nothing.';
const noteOf = (year: number) => (year === 2026 ? AFTER : OPEN);
const UNIT = <>Average miss in megawatts. <T kind="strong">A smaller number is better.</T></>;

// Views -------------------------------------------------------------------------------------------------------------------------

/** The letters of a month. The newest ones came with the page. */
const useLetters = (month?: string) => useApi<{ days: Data[] }>(month ? `letters/${month}` : undefined);

/** One day's letter by itself, once it is here. */
function Card({ day, checked }: { day: string; checked: Checked }) {
  const { data, failed, retry } = useLetters(day.slice(0, 7)), letter = data?.days.find((each) => each.day === day);
  if (!data) return <View style={styles.space}><Waiting failed={failed} retry={retry}/></View>;
  return letter ? <Letter letter={letter} checked={checked[day]} scale={scaleOf([letter])} room="card"/> : null;
}

const RED = 'The red line is what the city used, by the U.S. Energy Information Administration. Its newest hours can still be corrected. Scores use the grid operator’s own files.';

function Week({ data, back, checked }: { data: Saved; back: number; checked: Checked }) {
  const last = shift(data.last!, -7 * back), first = shift(last, -6);
  const one = useLetters(back ? last.slice(0, 7) : undefined), other = useLetters(back && first.slice(0, 7) !== last.slice(0, 7) ? first.slice(0, 7) : undefined);
  const letters = back ? [...(other.data?.days ?? []), ...(one.data?.days ?? [])].filter(({ day }) => day >= first && day <= last).reverse() : data.newest;
  if (!letters.length) return <Waiting failed={one.failed || other.failed} retry={() => { one.retry(); other.retry(); }}/>;
  const begins = letters.some(({ day }) => day === data.first), late = letters.some(({ day, public: open }) => open && day <= '2026-12-27');
  return (
    <View style={styles.week}>
      <Letters letters={letters} checked={checked}/>
      <View style={styles.notes}>
        <T kind="small">{RED}</T>
        {begins && <T kind="small">The record begins on December 25, 2026. Its days in December are practice for the 2027 test.{late ? ' Forecasts became public on December 27, so those for December 25 to 27 were published late.' : ''}</T>}
      </View>
    </View>
  );
}

/** What stands beside a month's house. */
function MonthWords({ data, month, wish, lines, color }: { data: Days; month: string; wish: Wish; lines: Line[]; color?: string }) {
  const wide = useWide(), own = data.months[Number(month.slice(5)) - 1], kind = wish === 'all' || wish === 'worst' ? undefined : wish;
  const all = kind && data.kinds[kind], shown = all ? all.miss : own.miss, scored = lines.filter(({ score }) => score).length;
  const practice = month === '2026-12';
  return (
    <View style={styles.words}>
      <T kind={wide ? 'large' : 'phoneLarge'} role="heading" aria-level={3} color={color}>
        {wish === 'worst' ? `The ${lines.length} worst days` : kind ? count(lines.length, kind) : practice ? 'Practice' : data.year === 2026 ? `${scored} days, tested later` : `${count(scored, 'all')} scored${own.over ? '' : ' so far'}`}
      </T>
      {practice ? <T color={color}>The record begins on December 25, and its first days are practice for the 2027 test. They get no score. The test on past days ended on November 30.</T> : (
        <>
          {shown && <T color={color}>{kind ? `All ${all!.days} ${KINDS[kind].days} of ${data.year}, average miss in megawatts. ` : wish === 'worst' ? 'All days of the month, average miss in megawatts. ' : 'Average miss in megawatts. '}<T kind="strong" color={color}>A smaller number is better.</T></T>}
          {shown ? <Averages of={shown} color={color}/> : <T color={color}>{kind ? `${count(all!.days, kind)} so far in ${data.year}. An average appears at ${AVERAGED}.` : `An average appears at ${AVERAGED} scored days.`}</T>}
          {data.year > 2026 && <T kind="small" color={color}>{OPEN}</T>}
        </>
      )}
    </View>
  );
}

const columns: Column<Line & { name: string }>[] = [
  ['Day', ({ title }) => title, 1.2],
  ...WHO.map(([who, name]): Column<Line & { name: string }> => [name, ({ score, state }) => (score ? String(score[who]) : state === 'wait' ? 'Not yet' : 'None'), 1]),
  ['Weather', ({ weather }) => weather ?? '', 1.8],
];
const AS_TABLE = 'Average miss in megawatts. A smaller number is better';

function AllDays({ lines, title }: { lines: Line[]; title: string }) {
  const [open, setOpen] = useState(false);
  return (
    <View>
      <Quiet label={open ? 'Hide the table' : 'All days as a table'} aria-expanded={open} onPress={() => setOpen(!open)}/>
      {open && <Table title={title} about={AS_TABLE} columns={columns} rows={lines.map((line) => ({ ...line, name: line.day }))}/>}
    </View>
  );
}

function Month({ data, month, wish, day, checked, go }: { data: Days; month: string; wish: Wish; day?: string; checked: Checked; go: (day?: string) => void }) {
  const beside = useRoom(1180), wide = useWide(), walls = useWalls(), large = useTextScale() >= 1.3;
  const lines = useMemo(() => data.days.filter((line) => line.day.startsWith(month)), [data, month]);
  const some = useMemo(() => pick(lines, wish, false, WORST), [lines, wish]), found = useMemo(() => new Set(some.map((line) => line.day)), [some]);
  const inOrder = wish === 'all' ? [...some].reverse() : some;
  const chosen = day && found.has(day) ? day : (wish === 'worst' ? some[0] : inOrder.find(({ score }) => score) ?? inOrder[0])?.day;
  const words = (color?: string) => <MonthWords {...{ data, month, wish, lines: some, color }}/>, card = chosen && <Card day={chosen} checked={checked}/>;
  const title = `${spell(month)}, every day`;
  if (large) return <View style={styles.inside}><View style={styles.around}>{words()}<Found lines={inOrder} chosen={day} choose={go} card={(each) => <Card day={each} checked={checked}/>}/></View></View>;
  return (
    <>
      <House year={data.year} month={Number(month.slice(5))} {...{ lines, found, chosen }} choose={go}>
        {beside ? (room) => <View style={[styles.panel, room]}>{words(walls.onsky)}{card}</View> : undefined}
      </House>
      <Curb>
        {!beside && !wide && <View style={styles.close}>{card}</View>}
        <Legend lines={lines} wide={wide}/>
      </Curb>
      <View style={[styles.inside, wide && styles.wideInside]}>
        {!beside && <View style={[styles.around, wide && styles.pair]}>{wide && <View style={styles.half}>{card}</View>}<View style={wide && styles.half}>{words()}</View></View>}
        <AllDays lines={lines} title={title}/>
      </View>
    </>
  );
}

const monthColumns: Column<Average & { name: string }>[] = [
  ['Month', ({ name }) => name, 1.3], ['Days', ({ days }) => String(days), 0.7],
  ...WHO.map(([who, name]): Column<Average & { name: string }> => [name, ({ miss }) => (miss ? String(miss[who]) : ''), 1]),
];

function Year({ data, wish, turned, day, checked, go, open }: { data: Days; wish: Wish; turned: boolean; day?: string; checked: Checked; go: (next: { day?: string; turned?: boolean }) => void; open: (month: number) => void }) {
  const wide = useWide(), large = useTextScale() >= 1.3, [table, setTable] = useState(false);
  const some = useMemo(() => pick(data.days, wish, turned), [data, wish, turned]), found = useMemo(() => new Set((wish === 'worst' ? some.slice(0, 20) : some).map((line) => line.day)), [some, wish]);
  const kind = wish === 'all' || wish === 'worst' ? undefined : wish, own = kind ? data.kinds[kind] : data.all, scored = data.all.days;
  const later = data.year === 2026 ? 'tested later' : 'scored so far';
  const rows = data.months.map((month, i) => ({ ...month, name: MONTHS[i] + (month.days && !month.over ? ', so far' : '') })).filter(({ days }) => days);
  const inside = [styles.inside, wide && styles.wideInside];
  const list = wish !== 'all' && ( // on a phone it comes before the street, because it answers the question
    <View style={[inside, styles.listed]}>
      {some.length > 0 ? (
          <View style={styles.around}>
            <View style={styles.sort}>
              <Quiet label={wish === 'worst' ? (turned ? 'See the worst days' : 'See the best days') : turned ? 'Newest first' : 'Worst first'} onPress={() => go({ turned: !turned, day: undefined })}/>
            </View>
            <Found key={`${data.year}${wish}${turned}`} lines={some} chosen={day} choose={(next) => go({ day: next })} card={(each) => <Card day={each} checked={checked}/>}/>
          </View>
        ) : <T style={styles.around}>None so far in {data.year}.</T>}
    </View>
  );
  return (
    <>
      <View style={inside}>
        <View style={[styles.lead, wide && styles.wideLead]}>
          <View style={[styles.words, wide && styles.half]}>
            <T kind={wide ? 'large' : 'phoneLarge'} role="heading" aria-level={2}>{wish === 'worst' ? `${turned ? 'Best' : 'Worst'} days of ${data.year}` : kind ? `${count(some.length, kind)} in ${data.year}` : `${count(scored, 'all')} of ${data.year}, ${later}`}</T>
            {wish === 'worst'
              ? <T>Gridcast's {turned ? 'smallest' : 'largest'} average misses first. {turned ? 'Picked by its own misses, so a comparison with the simple rule here is too kind to Gridcast.' : 'Picked by its own misses, so a comparison with the simple rule here is unfair to Gridcast.'}</T>
              : kind ? <T>{KINDS[kind].rule}</T> : null}
            <T kind="small">{noteOf(data.year)}</T>
          </View>
          {wish !== 'worst' && (
            <View style={[styles.words, wide && styles.half]}>
              {own.miss ? <><T>{UNIT}</T><Averages of={own.miss}/></> : <T>{kind ? `${count(own.days, kind)} scored so far.` : `${count(own.days, 'all')} scored so far.`} An average appears at {AVERAGED}.</T>}
              {kind && own.miss && data.all.miss && <T kind="small">All {scored} days: Gridcast {data.all.miss.gridcast}, simple rule {data.all.miss.simple_rule}, grid operator {data.all.miss.operator}.{own.days < 30 ? ' So few days can differ by luck.' : ''}</T>}
            </View>
          )}
        </View>
      </View>
      {!wide && list}
      {!large && <Block data={data} found={found} open={open}/>}
      {!large && <Curb><View style={styles.legend}><Legend lines={data.days} wide={wide}/><T kind="small" color={PAPER}>{wish === 'worst' ? `The ${Math.min(20, some.length)} ${turned ? 'best' : 'worst'} are lit. ` : ''}Choose a house to open its month.</T></View></Curb>}
      {wide && list}
      <View style={inside}>
        {wish === 'all' && rows.length > 0 && (
          <View>
            <Quiet label={table ? 'Hide the table' : 'All months as a table'} aria-expanded={table} onPress={() => setTable(!table)}/>
            {(table || large) && <Table title={`Average miss in ${data.year}, by month`} about={AS_TABLE} columns={monthColumns} rows={rows}/>}
          </View>
        )}
      </View>
    </>
  );
}

// All of it ---------------------------------------------------------------------------------------------------------------------

export function Views({ data, checked }: { data: Saved; checked: Checked }) {
  const wide = useWide(), beside = useRoom(1180);
  const newest = data.last ?? data.opens.day, [from, setFrom] = useState(0);
  const [{ view, back, month, year, day, wish, turned }, move] = usePlace({ view: 'week', back: 0, month: data.opens.day.slice(0, 7), year: data.opens.year, wish: 'all', turned: false });
  const go = (next: Parameters<typeof move>[0], side = 0) => { setFrom(side); move(next); };
  const end = newest.slice(0, 7), { data: days, failed, retry } = useApi<Days>(view === 'week' ? undefined : `days/${view === 'month' ? Number(month.slice(0, 4)) : year}`);
  const last = shift(newest, -7 * back), start = shift(last, -6), first = data.first && data.first > start ? data.first : start;
  const name = view === 'week' ? span(first, last) : view === 'month' ? spell(month) : String(year);
  const turn = (by: -1 | 1) => go(view === 'week' ? { back: back - by } : view === 'month' ? { month: later(month, by), day: undefined } : { year: year + by, day: undefined }, by);
  const off = (by: -1 | 1) => (view === 'week' ? (by > 0 ? back === 0 : !data.first || start <= data.first) : view === 'month' ? (by > 0 ? month >= end : month <= FIRST) : by > 0 ? year >= Number(end.slice(0, 4)) : year <= 2026);
  const show = (next: Name) => go(next === 'week' ? { view: next, wish: 'all', back: 0, day: undefined } : next === 'month' ? { view: next, day: undefined } : { view: next, year: view === 'month' ? Number(month.slice(0, 4)) : year, day: undefined });
  const words = view === 'week' ? 'week' : view;
  return (
    <View style={styles.all}>
      <View style={[styles.inside, wide && styles.wideInside]}>
        <View style={[styles.bar, wide && styles.wideBar]}>
          <Switch label="How many days" options={VIEWS} chosen={view} onChoose={show} onPage/>
          <View style={[styles.when, !wide && styles.wholeWhen]}>
            <Arrow back label={`Earlier ${words}`} off={off(-1)} onPress={() => turn(-1)}/>
            <View aria-live="polite" style={[styles.period, wide && { minWidth: beside ? 300 : 260 }]}><T kind={wide ? 'sign' : 'phoneSign'} style={styles.center}>{name}</T></View>
            <Arrow label={`Later ${words}`} off={off(1)} onPress={() => turn(1)}/>
          </View>
        </View>
        <Wishes wish={wish} choose={(next) => go({ wish: next, day: undefined, turned: false, ...(view === 'week' && { view: 'year' as const }) })}/>
      </View>
      <Arrive mark={`${view} ${name} ${wish} ${turned}`} from={from}>
        {view === 'week' ? <View style={[styles.inside, wide && styles.wideInside]}><Week data={data} back={back} checked={checked}/></View>
          : !days ? <View style={[styles.inside, wide && styles.wideInside, styles.space]}><Waiting failed={failed} retry={retry}/></View>
            : view === 'month' ? <Month {...{ data: days, month, wish, day, checked }} go={(next) => go({ day: next })}/>
              : <Year {...{ data: days, wish, turned, day, checked, go }} open={(number) => go({ view: 'month', month: `${year}-${String(number).padStart(2, '0')}`, day: undefined })}/>}
      </Arrive>
    </View>
  );
}

const styles = StyleSheet.create({
  all: { gap: 18 },
  inside: { width: '100%', maxWidth: 1280, alignSelf: 'center', paddingHorizontal: 16, gap: 14 },
  wideInside: { paddingHorizontal: 40 },
  bar: { gap: 6 },
  wideBar: { flexDirection: 'row', alignItems: 'center', gap: 28 },
  when: { flexDirection: 'row', alignItems: 'center' },
  wholeWhen: { justifyContent: 'space-between' },
  period: { alignItems: 'center', flexShrink: 1 },
  center: { textAlign: 'center' },
  arrow: { width: 48, height: 48, alignItems: 'center', justifyContent: 'center' },
  wishes: { flexDirection: 'row', flexWrap: 'wrap', rowGap: 6 },
  wideWishes: { columnGap: 24 },
  wish: { flexDirection: 'row', alignItems: 'center', gap: 8, minHeight: 48, paddingBottom: 4, borderBottomWidth: 5, userSelect: 'none' },
  quarter: { gap: 6, minHeight: 44 },
  tag: { padding: 4, backgroundColor: PAPER, borderWidth: 1.4, borderColor: COAL },
  close: { marginTop: 2, marginBottom: 6 }, // on a phone, the chosen day's letter lies right below the house
  arrive: { overflow: 'hidden' },
  view: { gap: 0 },
  week: { gap: 12 },
  notes: { gap: 4, maxWidth: 820 },
  space: { minHeight: 240 },
  words: { gap: 10 },
  three: { flexDirection: 'row' },
  wideThree: { gap: 34 },
  third: { flex: 1 },
  one: { flexDirection: 'row', alignItems: 'center', gap: 9, paddingBottom: 2 },
  chip: { width: 34, height: 34, alignItems: 'center', justifyContent: 'center', backgroundColor: ROAD },
  figure: { fontVariant: ['tabular-nums'] },
  panel: { position: 'absolute', top: 28, gap: 22 },
  around: { paddingTop: 18, gap: 18 },
  pair: { flexDirection: 'row', gap: 40 },
  half: { flex: 1 },
  lead: { gap: 14, paddingBottom: 18 },
  wideLead: { flexDirection: 'row', gap: 56 },
  legend: { gap: 8 },
  sort: { marginBottom: -14 },
  listed: { paddingBottom: 20 },
});
