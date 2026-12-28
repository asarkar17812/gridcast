// The saved forecasts by week, by month and by year, and all days of one kind.
import { type ReactNode, useEffect, useMemo, useRef, useState } from 'react';
import { Platform, Pressable, StyleSheet, View, type ViewInstance } from 'react-native';
import Svg, { Path } from 'react-native-svg';

import { type Average, type DayKind, type Days, type Letter as Data, type Line, type Saved, useApi } from '../api';
import type { Checked } from '../check';
import { useStill } from '../street/moment';
import { COAL, PAPER, ROAD, useColors, useRoom, useTextScale, useWalls, useWide } from '../theme';
import { Block } from './block';
import { intoView, Quiet, Sub, T, toView, Waiting } from './basics';
import { Shape } from './daily';
import { Curb, Switch, useKeys } from './days';
import { Found } from './found';
import { House, MONTHS } from './house';
import { Letter, Letters, scaleOf } from './letters';
import { shift, usePlace, type View as Name } from './place';
import { type Column, Table } from './table';
import { KINDS, Legend, Mark, type Wish } from './window';

const VIEWS = [['week', 'Week'], ['month', 'Month'], ['year', 'Year']] as const;
const WISHES = ['all', 'worst', 'stormy', 'hot', 'freezing', 'snowy', 'surge', 'drop'] as const;
const FIRST = '2026-01', WORST = 5; // the first month with a forecast, and how many days of a month are its worst
const AVERAGED = 10; // days. The service sends no average of fewer

const nameOf = (wish: Wish, short: boolean) => (wish === 'all' ? (short ? 'All' : 'All days') : wish === 'worst' ? (short ? 'Worst' : 'Worst days') : KINDS[wish][short ? 'short' : 'name']);
const spell = (month: string) => `${MONTHS[Number(month.slice(5)) - 1]} ${month.slice(0, 4)}`;
const later = (month: string, by: number) => { const all = Number(month.slice(0, 4)) * 12 + Number(month.slice(5)) - 1 + by; return `${Math.floor(all / 12)}-${String((all % 12) + 1).padStart(2, '0')}`; };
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

/** At the end of its way it stays a stop for the keyboard, so that nobody who presses it loses their place. */
function Arrow({ back, label, off, onPress }: { back?: boolean; label: string; off: boolean; onPress: () => void }) {
  const colors = useColors(), own = useRef<ViewInstance>(null);
  // A button that is `disabled` would lose the keyboard's focus, and Pressable drops an aria-disabled of ours.
  useEffect(() => { (own.current as unknown as Element | null)?.setAttribute?.('aria-disabled', String(off)); }, [off]);
  return (
    <Pressable ref={own} role="button" aria-label={label} aria-disabled={off} onPress={off ? undefined : onPress} style={({ pressed }) => [styles.arrow, { opacity: off ? 0.35 : 1, backgroundColor: pressed && !off ? colors.press : 'transparent' }]}>
      <Svg width={24} height={24} viewBox="0 0 24 24" aria-hidden><Path d={back ? 'M15 4L7 12L15 20' : 'M9 4L17 12L9 20'} fill="none" stroke={colors.ink} strokeWidth={3.4}/></Svg>
    </Pressable>
  );
}

const COLUMNS = ['28%', '25%', '26%', '21%'] as const; // as wide as their words need on a phone

function Wishes({ wish, choose }: { wish: Wish; choose: (wish: Wish) => void }) {
  const colors = useColors(), wide = useRoom(1180), four = useRoom(370), three = useRoom(290), keys = useKeys(WISHES, wish, choose);
  return (
    <View role="radiogroup" aria-label="Which days" style={[styles.wishes, wide && styles.wideWishes]}>
      {WISHES.map((each, i) => (
        <Pressable key={each} role="radio" aria-checked={each === wish} aria-label={nameOf(each, false)} onPress={() => { if (each !== wish) choose(each); }} {...keys(i)}
          style={[styles.wish, !wide && { width: four ? COLUMNS[i % 4] : three ? '33.3%' : '50%' }]}>
          <View style={[styles.label, !wide && styles.close, { borderColor: each === wish ? colors.ink : 'transparent' }]}>
            <View style={styles.tag}><Mark of={each} size={wide ? 24 : 20}/></View>
            <T kind={wide ? (each === wish ? 'strong' : 'body') : each === wish ? 'smallStrong' : 'small'}>{nameOf(each, !wide)}</T>
          </View>
        </Pressable>
      ))}
    </View>
  );
}

/** What comes into view glides in from its side: the left is earlier, as on the edge of a letter. The page never goes empty in
    between, and nothing moves when only other windows light up. */
function Arrive({ mark, from, children }: { mark: string; from: number; children: ReactNode }) {
  const own = useRef<ViewInstance>(null), was = useRef(mark), still = useStill();
  useEffect(() => {
    if (was.current === mark) return;
    was.current = mark;
    if (Platform.OS !== 'web') return;
    const node = own.current as unknown as HTMLElement | null;
    node?.animate?.([{ opacity: 0.4, transform: still || !from ? 'none' : `translateX(${20 * from}px)` }, { opacity: 1, transform: 'none' }], { duration: 260, easing: 'cubic-bezier(0.2, 0.7, 0.2, 1)' });
  }, [mark, from, still]);
  return <View style={styles.arrive}><View ref={own} style={styles.view}>{children}</View></View>;
}

// Numbers -----------------------------------------------------------------------------------------------------------------------

const WHO = [['gridcast', 'Gridcast'], ['simple_rule', 'Simple rule'], ['operator', 'Grid operator']] as const;

function Averages({ of, color }: { of: NonNullable<Average['miss']>; color?: string }) {
  const wide = useWide(), large = useTextScale() >= 1.3, narrow = !useRoom(360);
  return (
    <View role="list" style={[styles.three, wide && styles.wideThree, large && !wide && styles.stack]}>
      {WHO.map(([who, name]) => (
        <View key={who} role="listitem" style={!wide && !large && styles.third}>
          <View style={styles.one}>
            <View style={styles.chip}><Svg width={26} height={26} viewBox="-13 -13 26 26" aria-hidden><Shape who={who} r={7}/></Svg></View>
            <T kind={narrow && !large ? 'phoneSign' : 'sign'} color={color} style={styles.figure}>{of[who]}</T>
          </View>
          <T kind="small" color={color}>{name}</T>
        </View>
      ))}
    </View>
  );
}

const OPEN = 'The test runs until December 31, 2027. These figures are unfinished and decide nothing.';
const UNIT = <>Average miss in megawatts. <T kind="strong">A smaller number is better.</T></>;
const LUCK = 'So few days can differ by luck.', FEW = 30, SOON = `An average appears at ${AVERAGED} days.`;

// Views -------------------------------------------------------------------------------------------------------------------------

/** The letters of a month. The newest ones came with the page. */
const useLetters = (month?: string) => useApi<{ days: Data[] }>(month ? `letters/${month}` : undefined);

/** One day's letter by itself, once it is here. */
function Card({ day, checked }: { day: string; checked: Checked }) {
  const { data, failed, retry } = useLetters(day.slice(0, 7)), letter = data?.days.find((each) => each.day === day);
  if (!data) return <View style={styles.wait}><Waiting failed={failed} retry={retry}/></View>;
  return letter ? <Letter letter={letter} checked={checked[day]} scale={scaleOf([letter])} room="card"/> : null;
}

const RED = 'The red line is what the city used, from the U.S. Energy Information Administration. Recent hours can change. Scores use the grid operator’s files and can differ.';
const STRIP = 'The strip on top of each forecast is time: the day before on the left, the day itself on the right. The clock stands where it was saved.';

function Week({ data, back, checked }: { data: Saved; back: number; checked: Checked }) {
  const last = shift(data.last!, -7 * back), first = shift(last, -6);
  const one = useLetters(back ? last.slice(0, 7) : undefined), other = useLetters(back && first.slice(0, 7) !== last.slice(0, 7) ? first.slice(0, 7) : undefined);
  const letters = back ? [...(other.data?.days ?? []), ...(one.data?.days ?? [])].filter(({ day }) => day >= first && day <= last).reverse() : data.newest;
  if (!letters.length) return <View style={styles.space}><Waiting failed={one.failed || other.failed} retry={() => { one.retry(); other.retry(); }}/></View>;
  const begins = letters.some(({ day }) => day === data.first), late = letters.some(({ day, public: open }) => open && day <= '2026-12-27');
  return (
    <View style={styles.week}>
      <Letters letters={letters} checked={checked}/>
      <View style={styles.notes}>
        <T kind="small">{STRIP}</T>
        <T kind="small">{RED}</T>
        {begins && <T kind="small">The record begins on December 25, 2026. Its days in December are practice for the 2027 test and get no score.{late ? ' Forecasts became public on December 27, so those for December 25 to 27 were published late.' : ''}</T>}
      </View>
    </View>
  );
}

const PRACTICE = 'The record begins on December 25, with practice days for the 2027 test. They get no score. The test on past days covers January to November.';

type Told = { data: Days; month: string; wish: Wish; lines: Line[]; color?: string };
/** How many days a month's house shows. */
function MonthHead({ data, month, wish, lines, color }: Told) {
  const wide = useWide(), { over } = data.months[Number(month.slice(5)) - 1], scored = lines.filter(({ score }) => score).length;
  const kind = wish === 'all' || wish === 'worst' ? undefined : wish, open = over || month === '2026-12' ? '' : ' so far';
  return (
    <T kind={wide ? 'large' : 'phoneLarge'} role="heading" aria-level={2} color={color}>
      {kind ? `${count(lines.length, kind)} in ${MONTHS[Number(month.slice(5)) - 1]}${open}`
        : month === '2026-12' ? 'Practice days' : !scored ? 'No days scored yet'
          : wish === 'worst' ? (scored === 1 ? 'The only day scored' : `The ${scored} worst days`)
            : data.year === 2026 ? `${scored} days, tested later` : `${count(scored, 'all')} scored${open}`}
    </T>
  );
}

/** Three averages, or when they will come. Those of a kind are the year's, because a month has too few of its days. */
function MonthWords({ data, month, wish, color }: Omit<Told, 'lines'>) {
  const kind = wish === 'all' || wish === 'worst' ? undefined : wish, own = kind ? data.kinds[kind] : data.months[Number(month.slice(5)) - 1], practice = month === '2026-12';
  return (
    <View style={styles.words}>
      {practice && <T color={color}>{PRACTICE}</T>}
      {wish === 'worst' && !practice && <T color={color}>Gridcast's largest misses of the month. Days picked this way can't show which forecast is better.</T>}
      {kind && <Sub style={[styles.above, color !== undefined && { color }]}>{data.year === 2026 ? `In all of 2026: ${count(own.days, kind)}` : `In ${data.year} so far: ${own.days || 'no'} scored ${KINDS[kind][own.days === 1 ? 'day' : 'days']}`}</Sub>}
      {(kind || (wish === 'all' && !practice)) && (own.miss
        ? <><T color={color}>Average miss in megawatts. <T kind="strong" color={color}>A smaller number is better.</T></T><Averages of={own.miss} color={color}/></>
        : <T color={color}>{SOON}</T>)}
      {kind && own.miss && own.days < FEW && <T kind="small" color={color}>{LUCK}</T>}
      {data.year > 2026 && <T kind="small" color={color}>{OPEN}</T>}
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
  const beside = useRoom(1180), wide = useWide(), walls = useWalls(), large = useTextScale() >= 1.3, still = useStill();
  const lines = useMemo(() => data.days.filter((line) => line.day.startsWith(month)), [data, month]);
  const some = useMemo(() => pick(lines, wish, false, WORST), [lines, wish]), found = useMemo(() => new Set(some.map((line) => line.day)), [some]);
  const inOrder = wish === 'all' ? [...some].reverse() : some;
  const chosen = day && found.has(day) ? day : (wish === 'worst' ? some[0] : inOrder.find(({ score }) => score) ?? inOrder[0])?.day;
  const own = useRef<ViewInstance>(null), asked = useRef(false);
  useEffect(() => { // the letter lies below the house, so on a phone it would change out of sight
    if (asked.current) intoView(own.current, still);
    asked.current = false;
  }, [chosen, still]);
  const choose = (next?: string) => { asked.current = true; go(next); };
  const head = (color?: string) => <MonthHead {...{ data, month, wish, lines: some, color }}/>, words = (color?: string) => <MonthWords {...{ data, month, wish, color }}/>;
  const card = chosen && <View ref={own}><Card day={chosen} checked={checked}/></View>, above = !beside && wish !== 'all'; // before the house, because it answers the question
  if (large) return <View style={[styles.inside, wide && styles.wideInside]}><View style={styles.around}>{head()}{words()}<Found lines={inOrder} chosen={day} choose={go} card={(each) => <Card day={each} checked={checked}/>}/></View></View>;
  return (
    <>
      {above && <View style={[styles.inside, wide && styles.wideInside, styles.first]}>{head()}</View>}
      <House year={data.year} month={Number(month.slice(5))} {...{ lines, found, chosen }} choose={choose}>
        {beside ? (room) => <View style={[styles.panel, room]}><View style={styles.words}>{head(walls.onsky)}{words(walls.onsky)}</View>{card}</View> : undefined}
      </House>
      <Curb>
        {!beside && !wide && <View style={styles.letter}>{card}</View>}
        <Legend lines={some} wide={wide}/>
      </Curb>
      <View style={[styles.inside, wide && styles.wideInside]}>
        {!beside && <View style={[styles.around, wide && styles.pair]}>{wide && <View style={styles.half}>{card}</View>}<View style={[styles.words, wide && styles.half]}>{!above && head()}{words()}</View></View>}
        <AllDays lines={lines} title={`${spell(month)}, every day`}/>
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
  const title = wish === 'worst' ? `${turned ? 'Best' : 'Worst'} days of ${data.year}${data.year > 2026 ? ' so far' : ''}` : kind ? `${count(some.length, kind)} in ${data.year}${data.year > 2026 ? ' so far' : ''}`
    : data.year === 2026 ? `${count(scored, 'all')} of 2026, tested later` : `${count(scored, 'all')} scored in ${data.year} so far`;
  const rows = data.months.map((month, i) => ({ ...month, name: MONTHS[i] + (month.days && !month.over ? ', so far' : '') })).filter(({ days }) => days);
  const inside = [styles.inside, wide && styles.wideInside];
  const other = wish === 'worst' ? (turned ? 'See the worst days' : 'See the best days') : turned ? 'Show the newest first' : 'Show the worst first';
  const list = wish !== 'all' && some.length > 0 && ( // on a phone it comes before the street, because it answers the question
    <View style={[inside, styles.listed]}>
      <View style={styles.around}>
        <View style={styles.sort}>
          {wish !== 'worst' && <T>{turned ? 'Worst first.' : 'Newest first.'}</T>}
          <Quiet label={other} onPress={() => go({ turned: !turned, day: undefined })}/>
        </View>
        <Found key={`${data.year}${wish}${turned}`} lines={some} chosen={day} choose={(next) => go({ day: next })} card={(each) => <Card day={each} checked={checked}/>}/>
      </View>
    </View>
  );
  return (
    <>
      <View style={inside}>
        <View style={[styles.lead, wide && styles.wideLead]}>
          <View style={[styles.words, wide && styles.half]}>
            <T kind={wide ? 'large' : 'phoneLarge'} role="heading" aria-level={2}>{title}</T>
            {wish === 'worst' ? some.length === 0 ? <T>No days scored yet.</T> : <T>Gridcast's {turned ? 'smallest' : 'largest'} misses first. Days picked this way can't show which forecast is better.</T> : kind ? <T>{KINDS[kind].rule}</T> : null}
            {data.year > 2026 && <T kind="small">{OPEN}</T>}
          </View>
          {wish !== 'worst' && (
            <View style={[styles.words, wide && styles.half]}>
              {own.miss ? <><T>{UNIT}</T><Averages of={own.miss}/></> : <T>{SOON}</T>}
              {kind && own.miss && data.all.miss && <T kind="small">{own.days < FEW ? `${LUCK} ` : ''}All {scored} days: Gridcast {data.all.miss.gridcast}, simple rule {data.all.miss.simple_rule}, grid operator {data.all.miss.operator}.</T>}
            </View>
          )}
        </View>
      </View>
      {!wide && list}
      {!large && <Block data={data} found={found} open={open}/>}
      {!large && <Curb><View style={styles.legend}><Legend lines={data.days.filter((line) => found.has(line.day))} wide={wide}/><T kind="small" color={PAPER}>{wish === 'worst' && some.length > 20 ? `The 20 ${turned ? 'best' : 'worst'} are lit. ` : ''}Choose a house to open its month.</T></View></Curb>}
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

/** `top` stands above the views. What it may say depends on whether the days in view were tested later. */
export function Views({ data, checked, top }: { data: Saved; checked: Checked; top: (tested: boolean) => ReactNode }) {
  const wide = useWide(), beside = useRoom(1180), still = useStill();
  const newest = data.last ?? data.opens.day, [from, setFrom] = useState(0), begin = useRef<ViewInstance>(null), opened = useRef(false);
  const [{ view, back, month, year, day, wish, turned }, move] = usePlace({ view: 'week', back: 0, month: data.opens.day.slice(0, 7), year: data.opens.year, wish: 'all', turned: false }, newest, data.first);
  const go = (next: Parameters<typeof move>[0], side = 0) => { setFrom(side); move(next); };
  const end = newest.slice(0, 7), { data: days, failed, retry } = useApi<Days>(view === 'week' ? undefined : `days/${view === 'month' ? Number(month.slice(0, 4)) : year}`);
  const last = shift(newest, -7 * back), start = shift(last, -6), first = data.first && data.first > start ? data.first : start;
  const name = view === 'week' ? span(first, last) : view === 'month' ? spell(month) : String(year);
  const turn = (by: -1 | 1) => go(view === 'week' ? { back: back - by } : view === 'month' ? { month: later(month, by), day: undefined } : { year: year + by, day: undefined }, by);
  const off = (by: -1 | 1) => (view === 'week' ? (by > 0 ? back === 0 : !data.first || start <= data.first) : view === 'month' ? (by > 0 ? month >= end : month <= FIRST) : by > 0 ? year >= Number(end.slice(0, 4)) : year <= 2026);
  /** Another view of what is in sight: a month's year, and a year's last month or the one that was just open. */
  const show = (next: Name) => {
    const here = view === 'week' ? data.opens.day.slice(0, 7) : view === 'month' || month.startsWith(String(year)) ? month : year === Number(end.slice(0, 4)) ? end : `${year}-12`;
    go({ view: next, day: undefined, ...(next === 'week' ? { wish: 'all', back: 0, turned: false } : next === 'month' ? { month: here } : { year: view === 'week' ? data.opens.year : Number(here.slice(0, 4)) }) });
  };
  useEffect(() => { // who opens a house, far down on a phone, sees its month from the top
    if (opened.current) toView(begin.current, still);
    opened.current = false;
  }, [view, still]);
  const inside = [styles.inside, wide && styles.wideInside];
  return (
    <>
      {top(view === 'month' ? month < '2026-12' : view === 'year' && year === 2026)}
      <View style={styles.all}>
        <View ref={begin} role="group" aria-label={name} tabIndex={-1} {...{ dataSet: { part: '' } }} style={inside}>
          <View style={[styles.bar, wide && styles.wideBar]}>
            <Switch label="How many days" options={VIEWS} chosen={view} onChoose={show} onPage/>
            <View style={[styles.when, !wide && styles.wholeWhen]}>
              <Arrow back label={`Earlier ${view}`} off={off(-1)} onPress={() => turn(-1)}/>
              <View aria-live="polite" style={[styles.period, wide && { minWidth: beside ? 300 : 260 }]}><T kind={wide ? 'sign' : 'phoneSign'} style={styles.center}>{name}</T></View>
              <Arrow label={`Later ${view}`} off={off(1)} onPress={() => turn(1)}/>
            </View>
          </View>
          <Wishes wish={wish} choose={(next) => go({ wish: next, day: undefined, turned: false, ...(view === 'week' && { view: 'year' as const, year: data.opens.year }) })}/>
        </View>
        <Arrive mark={`${view} ${name} ${wish} ${turned}`} from={from}>
          {view === 'week' ? <View style={inside}><Week data={data} back={back} checked={checked}/></View>
            : !days ? <View style={[inside, styles.space]}><Waiting failed={failed} retry={retry}/></View>
              : view === 'month' ? <Month {...{ data: days, month, wish, day, checked }} go={(next) => go({ day: next })}/>
                : <Year {...{ data: days, wish, turned, day, checked, go }} open={(number) => { opened.current = true; go({ view: 'month', month: `${year}-${String(number).padStart(2, '0')}`, day: undefined }); }}/>}
        </Arrive>
      </View>
    </>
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
  wish: { userSelect: 'none', alignItems: 'flex-start' },
  label: { flexDirection: 'row', alignItems: 'center', gap: 8, minHeight: 48, paddingBottom: 4, borderBottomWidth: 5 },
  close: { gap: 6, minHeight: 44 },
  tag: { padding: 4, backgroundColor: PAPER, borderWidth: 1.4, borderColor: COAL },
  letter: { marginTop: 2, marginBottom: 6 }, // on a phone, the chosen day's letter lies right below the house
  first: { paddingBottom: 14 },
  above: { paddingTop: 6 },
  arrive: Platform.select<object>({ web: { overflowX: 'clip' }, default: { overflow: 'hidden' } }), // nothing may cut off a focus ring below
  view: { gap: 0 },
  week: { gap: 12 },
  notes: { gap: 4, maxWidth: 820 },
  space: { minHeight: 800 }, // about as much as will stand there, so that what is below doesn't jump
  wait: { minHeight: 240 },
  words: { gap: 10 },
  three: { flexDirection: 'row' },
  wideThree: { gap: 34 },
  stack: { flexDirection: 'column', gap: 10 },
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
  sort: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', columnGap: 14, marginBottom: -14, zIndex: 1 },
  listed: { paddingBottom: 20 },
});
