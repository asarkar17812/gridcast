// The saved forecasts by week, by month and by year, and all days of one kind.
import { type ReactNode, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react';
import { Platform, Pressable, StyleSheet, View, type ViewInstance } from 'react-native';
import Svg, { Path } from 'react-native-svg';

import { type Average, type DayKind, type Days, type Letter as Data, type Line, type Saved, ahead, useApi } from '../api';
import type { Checked } from '../check';
import { useStill } from '../street/moment';
import { COAL, ROAD, useColors, useRoom, useTextScale, useWalls, useWide } from '../theme';
import { Block } from './block';
import { intoView, Quiet, Sub, T, toView, Unseen, Waiting } from './basics';
import { Change, GOES, Opens } from './change';
import { Backups, Shape, useOwn } from './daily';
import { Curb, Marks, Switch } from './days';
import { Found } from './found';
import { House, MONTHS } from './house';
import { Letter, Letters, scaleOf } from './letters';
import { shift, usePlace, type View as Name } from './place';
import { type Column, Table } from './table';
import { KINDS, Legend, type Wish } from './window';

const VIEWS = [['week', 'Week'], ['month', 'Month'], ['year', 'Year']] as const;
const WISHES = ['all', 'worst', 'stormy', 'hot', 'freezing', 'snowy', 'surge', 'drop'] as const;
const FIRST = '2026-01', WORST = 5; // the first month with a forecast, and how many days of a month are its worst
const WAITS = Platform.OS === 'web' && ({ transition: 'opacity 200ms' } as object);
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

/** A week shows all of its days. The other kinds lead from there to a whole year. */
function Wishes({ wish, year, choose }: { wish: Wish; year?: number; choose: (wish: Wish) => void }) {
  const large = useRoom(1180), four = useRoom(430), three = useRoom(350);
  return <Marks label={year ? `Find days of ${year}` : 'Which days'} options={WISHES.map((name) => ({ name, words: nameOf(name, !large), said: nameOf(name, false) }))} chosen={wish} onChoose={choose} large={large}
    width={large ? undefined : (i) => (four ? COLUMNS[i % 4] : three ? '33.3%' : '50%')}/>;
}

// Numbers -----------------------------------------------------------------------------------------------------------------------

const WHO = [['gridcast', 'Gridcast'], ['simple_rule', 'Simple rule'], ['operator', 'Grid operator']] as const;

function Averages({ of, color }: { of: NonNullable<Average['miss']>; color?: string }) {
  const own = useOwn(), wide = useWide(), large = useTextScale() >= 1.3, narrow = !useRoom(360);
  return (
    <View role="list" style={[styles.three, wide && styles.wideThree, large && !wide && styles.stack]}>
      {WHO.map(([who, name]) => (
        <View key={who} role="listitem" style={wide ? who === 'gridcast' && styles.gives : !large && styles.third}>
          <View style={styles.one}>
            <View style={styles.chip}><Svg width={26} height={26} viewBox="-13 -13 26 26" aria-hidden><Shape who={who} r={7}/></Svg></View>
            <T kind={narrow && !large ? 'phoneSign' : 'sign'} color={color} style={styles.figure}>{of[who]}</T>
          </View>
          <T kind="small" color={color} style={!wide && styles.apart}>{who === 'gridcast' ? own : name}</T>
        </View>
      ))}
    </View>
  );
}

const OPEN = 'These scores are unfinished and decide nothing.';
const UNIT = <>Average miss in megawatts. <T kind="strong">Lower&nbsp;is&nbsp;better.</T></>;
const LUCK = 'With so few days, the differences may be luck.', FEW = 30, SOON = `An average needs ${AVERAGED} scored days.`;

// Views -------------------------------------------------------------------------------------------------------------------------

/** The letters of a month. The newest ones came with the page. */
const useLetters = (month?: string) => useApi<{ days: Data[] }>(month ? `letters/${month}` : undefined);

/** One day's letter by itself, once it is here. */
function Card({ day, checked, official, beside, told }: { day: string; checked: Checked; official: boolean; beside?: boolean; told?: boolean }) {
  const { data, failed, retry } = useLetters(day.slice(0, 7)), here = data?.days.find((each) => each.day === day), kept = useRef<Data>(undefined);
  if (here) kept.current = here;
  const letter = here ?? (data || failed ? undefined : kept.current); // the last one stays until this one is here
  return (
    <Change mark={letter?.day ?? (failed ? 'lost' : 'none')}>
      {letter ? <Letter letter={letter} checked={checked[letter.day]} scale={scaleOf([letter])} room="card" official={official} beside={beside} told={told}/> : !data && <View style={styles.wait}><Waiting failed={failed} retry={retry}/></View>}
    </Change>
  );
}

const RED = "The red line is what the city used, from the U.S. Energy Information Administration. Recent hours can change. Scores use the grid operator's files and can differ.";
const OTHERS = "The dashed line is the forecast of NYISO, New York's grid operator, not Gridcast's.";

/** The letters of a week, once all of them are here. */
function useWeek(data: Saved, week?: string) {
  const last = week ?? data.last ?? data.opens.day, first = shift(last, -6), before = first.slice(0, 7) !== last.slice(0, 7);
  const one = useLetters(week ? last.slice(0, 7) : undefined), other = useLetters(week && before ? first.slice(0, 7) : undefined);
  const here = !week || (one.data && (!before || other.data)), letters = useMemo(() => (week ? [...(other.data?.days ?? []), ...(one.data?.days ?? [])].filter(({ day }) => day >= first && day <= last).reverse() : data.newest), [week, one.data, other.data, first, last, data]);
  return { letters: here ? letters : undefined, failed: one.failed || other.failed, retry: () => { one.retry(); other.retry(); } };
}

function Week({ data, letters, name, checked }: { data: Saved; letters: Data[]; name: string; checked: Checked }) {
  const wide = useWide();
  const begins = letters.some(({ day }) => day === data.first), late = letters.some(({ day, public: open }) => open && day <= '2026-12-27');
  return (
    <View style={styles.week}>
      <Unseen role="heading" aria-level={2}>{`The forecasts of ${name}`}</Unseen>
      <Letters letters={letters} checked={checked} official={data.official}/>
      <View style={[styles.notes, wide && styles.columns]}>
        {letters.some(({ used }) => used) && <T kind="small" style={wide && styles.column}>{RED}</T>}
        {letters.some(({ others }) => others) && <T kind="small" style={wide && styles.column}>{OTHERS}</T>}
        {begins && <T kind="small" style={wide && styles.column}>The record begins on December 25, 2026. Its first seven days are practice for the 2027 test and count for nothing.{late ? ' Forecasts became public on December 27, so those for December 25 to 27 were published late.' : ''}</T>}
      </View>
    </View>
  );
}

const practiceOf = ({ how }: Days) => `The record begins on December 25, 2026. Its first seven days are practice for the 2027 test and count for nothing. ${how === 'replayed'
  ? 'Their forecasts are by the earlier model, now the backup. Those for January to November 2026 were made afterward.' : 'The test on past days covers January to November 2026.'}`;
const AFTER = { replayed: 'forecast afterward', 'tested afterward': 'tested afterward' };
/** The year goes on, and so its numbers do. */
const goes = ({ year, months }: Days) => year > 2026 && !months[11].over;

type Told = { data: Days; month: string; wish: Wish; lines: Line[]; color?: string };
/** How many days a month's house shows. */
function MonthHead({ data, month, wish, lines, color }: Told) {
  const wide = useWide(), { over } = data.months[Number(month.slice(5)) - 1], scored = lines.filter(({ score }) => score).length;
  const kind = wish === 'all' || wish === 'worst' ? undefined : wish, open = over || month === '2026-12' ? '' : ' so far';
  return (
    <T {...GOES} kind={wide ? 'large' : 'phoneLarge'} role="heading" aria-level={2} color={color}>
      {kind ? `${count(lines.length, kind)} in ${MONTHS[Number(month.slice(5)) - 1]}${open}`
        : month === '2026-12' ? 'Practice days' : !scored ? 'No days scored yet'
          : wish === 'worst' ? `The ${scored === 1 ? 'only day scored' : `${scored} worst days`}${open}`
            : data.year === 2026 ? `${scored} days, ${AFTER[data.how]}` : `${count(scored, 'all')} scored${open}`}
    </T>
  );
}

/** Three averages, or when they will come. Those of a kind are the year's, because a month has too few of its days. */
function MonthWords({ data, month, wish, color }: Omit<Told, 'lines'>) {
  const kind = wish === 'all' || wish === 'worst' ? undefined : wish, own = kind ? data.kinds[kind] : data.months[Number(month.slice(5)) - 1], practice = month === '2026-12';
  return (
    <View {...GOES} style={styles.words}>
      {practice && <T color={color}>{practiceOf(data)}</T>}
      {wish === 'worst' && !practice && <T color={color}>Gridcast's largest misses of the month. Days picked this way can't show which forecast is better.</T>}
      {kind && <Sub style={[styles.above, color !== undefined && { color }]}>{data.year === 2026 ? `In all of 2026: ${count(own.days, kind)}` : `In ${goes(data) ? `${data.year} so far` : `all of ${data.year}`}: ${own.days || 'no'} scored ${KINDS[kind][own.days === 1 ? 'day' : 'days']}`}</Sub>}
      {(kind || (wish === 'all' && !practice)) && (own.miss
        ? <><T color={color}>Average miss in megawatts. <T kind="strong" color={color}>Lower&nbsp;is&nbsp;better.</T></T><Averages of={own.miss} color={color}/></>
        : own.days > 0 && <T color={color}>{SOON}</T>)}
      {kind && own.miss && own.days < FEW && <T kind="small" color={color}>{LUCK}</T>}
    </View>
  );
}

const columnsOf = (own: string): Column<Line & { name: string }>[] => [
  ['Day', ({ title }) => title, 1.2],
  ...WHO.map(([who, name]): Column<Line & { name: string }> => [who === 'gridcast' ? own : name, ({ score, trial, state }) => (score ?? trial ? String((score ?? trial)![who]) : state === 'wait' ? 'Not yet' : 'None'), 1]),
  ['Weather', ({ weather }) => weather ?? '', 1.8, 'words'],
];
const AS_TABLE = 'Average miss in megawatts. Lower is better';

function AllDays({ lines, title }: { lines: Line[]; title: string }) {
  const [open, setOpen] = useState(false), own = useOwn();
  return (
    <View>
      <Quiet label={open ? 'Hide the table' : 'All days as a table'} aria-expanded={open} onPress={() => setOpen(!open)}/>
      <Opens open={open}><Table title={title} about={AS_TABLE} columns={columnsOf(own)} rows={lines.map((line) => ({ ...line, name: line.day }))}/></Opens>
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
    if (asked.current) intoView(own.current, still, beside);
    asked.current = false;
  }, [chosen, still, beside]);
  const choose = (next?: string, keys = false) => { // the arrow keys go from day to day, and the page stays with them
    if (next === chosen) intoView(own.current, still, beside);
    else asked.current = !keys;
    go(next);
  };
  const head = (color?: string) => <MonthHead {...{ data, month, wish, lines: some, color }}/>, words = (color?: string) => <MonthWords {...{ data, month, wish, color }}/>;
  const averaged = !!(wish === 'all' ? month !== '2026-12' && data.months[Number(month.slice(5)) - 1].miss : wish !== 'worst' && data.kinds[wish].miss); // beside the house, what the numbers are stands above the card
  const card = chosen && <View ref={own}><Card day={chosen} checked={checked} official={data.how === 'replayed'} beside={beside} told={beside && averaged}/></View>, above = !beside; // before the house, because it answers the question, and always, so that the house stays where it is
  if (large) return <View style={[styles.inside, wide && styles.wideInside]}><View style={styles.around}>{head()}{words()}<Found of={wish} lines={inOrder} chosen={day} choose={go} card={(each) => <Card day={each} checked={checked} official={data.how === 'replayed'}/>}/></View></View>;
  return (
    <>
      {above && <View style={[styles.inside, wide && styles.wideInside, styles.first]}>{head()}</View>}
      <House year={data.year} month={Number(month.slice(5))} {...{ lines, found, chosen }} choose={choose}>
        {beside ? <View style={styles.panel}><View style={styles.words}>{head(walls.onsky)}{words(walls.onsky)}</View>{card}</View> : undefined}
      </House>
      <Curb>
        {!beside && !wide && <View style={styles.letter}>{card}</View>}
        <Legend lines={some} wide={wide}/>
      </Curb>
      <View style={[styles.inside, wide && styles.wideInside]}>
        {!beside && <View style={[styles.around, wide && styles.pair]}>{wide && <View style={styles.half}>{card}</View>}<View style={[styles.words, wide && styles.half]}>{!above && head()}{words()}</View></View>}
        <AllDays lines={lines} title={month === '2026-12' ? 'Practice days in December 2026' : `${spell(month)}, every day`}/>
      </View>
    </>
  );
}

const monthColumns: Column<Average & { name: string }>[] = [
  ['Month', ({ name }) => name, 1.3], ['Days', ({ days }) => String(days), 0.7],
  ...WHO.map(([who, name]): Column<Average & { name: string }> => [name, ({ miss }) => (miss ? String(miss[who]) : ''), 1]),
];

function Year({ data, wish, turned, day, checked, go, enter }: { data: Days; wish: Wish; turned: boolean; day?: string; checked: Checked; go: (next: { day?: string; turned?: boolean }) => void; enter: (month: number) => void }) {
  const wide = useWide(), large = useTextScale() >= 1.3, [table, setTable] = useState(false);
  const some = useMemo(() => pick(data.days, wish, turned), [data, wish, turned]), found = useMemo(() => new Set((wish === 'worst' ? some.slice(0, 20) : some).map((line) => line.day)), [some, wish]);
  const kind = wish === 'all' || wish === 'worst' ? undefined : wish, own = kind ? data.kinds[kind] : data.all, scored = data.all.days;
  const open = goes(data) ? ' so far' : '';
  const title = wish === 'worst' ? `${turned ? 'Best' : 'Worst'} days of ${data.year}${open}` : kind ? `${count(some.length, kind)} in ${data.year}${open}`
    : data.year === 2026 ? `${count(scored, 'all')} of 2026, ${AFTER[data.how]}` : `${count(scored, 'all')} scored in ${data.year}${scored ? open : ' yet'}`;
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
        <Found key={`${data.year}${wish}${turned}`} of={wish} lines={some} chosen={day} choose={(next) => go({ day: next })} card={(each) => <Card day={each} checked={checked} official={data.how === 'replayed'}/>}/>
      </View>
    </View>
  );
  return (
    <>
      <View style={inside}>
        <View {...GOES} style={[styles.lead, wide && styles.wideLead]}>
          <View style={[styles.words, wide && styles.half]}>
            <T kind={wide ? 'large' : 'phoneLarge'} role="heading" aria-level={2}>{title}</T>
            {wish === 'worst' ? some.length === 0 ? <T>No days scored yet.</T> : <T>Gridcast's {turned ? 'smallest' : 'largest'} misses first. Days picked this way can't show which forecast is better.</T> : kind ? <T>{KINDS[kind].rule}</T> : null}
            {wish !== 'worst' && !own.miss && own.days > 0 && <T>{SOON}</T>}
            {data.year > 2026 && scored > 0 && <T kind="small">{OPEN}</T>}
          </View>
          {wish !== 'worst' && own.miss && (
            <View style={[styles.words, wide && styles.half]}>
              <T>{UNIT}</T><Averages of={own.miss}/>
              {kind && data.all.miss && <T kind="small">{own.days < FEW ? `${LUCK} ` : ''}All {scored} days: Gridcast {data.all.miss.gridcast}, simple rule {data.all.miss.simple_rule}, grid operator {data.all.miss.operator}.</T>}
            </View>
          )}
        </View>
      </View>
      {!wide && list}
      {!large && <View {...{ dataSet: { stay: 'street' } }}><Block data={data} found={found} open={enter}/><Curb><Legend lines={data.days.filter((line) => found.has(line.day))} wide={wide} note={`${wish === 'worst' && some.length > 20 ? `The windows show only the 20 ${turned ? 'best' : 'worst'}. ` : ''}Choose a house to open its month.`}/></Curb></View>}
      {wide && list}
      <View style={inside}>
        {wish === 'all' && rows.length > 0 && (
          <View>
            <Quiet label={table ? 'Hide the table' : 'All months as a table'} aria-expanded={table} onPress={() => setTable(!table)}/>
            <Opens open={table || large}><Table title={`Average miss in ${data.year}, by month`} about={AS_TABLE} columns={monthColumns} rows={rows}/></Opens>
          </View>
        )}
      </View>
    </>
  );
}

// All of it ---------------------------------------------------------------------------------------------------------------------

/** `top` stands above the views. What it may say depends on whether the days in view were tested afterward. */
export function Views({ data, checked, top }: { data: Saved; checked: Checked; top: (tested: boolean) => ReactNode }) {
  const wide = useWide(), still = useStill();
  const newest = data.last ?? data.opens.day, [from, setFrom] = useState(0), begin = useRef<ViewInstance>(null), opened = useRef(false);
  const [{ view, week: until, month, year, day, wish, turned }, move, settle] = usePlace({ view: 'week', month: data.opens.day.slice(0, 7), year: data.opens.year, wish: 'all', turned: false }, newest, data.first);
  const go = (next: Parameters<typeof move>[0], side = 0) => { setFrom(side); move(next); };
  const end = newest.slice(0, 7), { data: days, failed, retry } = useApi<Days>(view === 'week' ? undefined : `days/${view === 'month' ? Number(month.slice(0, 4)) : year}`);
  const week = useWeek(data, view === 'week' ? until : undefined), mine = view === 'week' ? week : { failed, retry };
  const last = until ?? newest, start = shift(last, -6), first = data.first && data.first > start ? data.first : start;
  const name = view === 'week' ? span(first, last) : view === 'month' ? spell(month) : String(year);
  const turn = (by: -1 | 1) => go(view === 'week' ? { week: shift(last, 7 * by) < newest ? shift(last, 7 * by) : undefined } : view === 'month' ? { month: later(month, by), day: undefined } : { year: year + by, day: undefined }, by);
  const off = (by: -1 | 1) => (view === 'week' ? (by > 0 ? !until : !data.first || start <= data.first) : view === 'month' ? (by > 0 ? month >= end : month <= FIRST) : by > 0 ? year >= Number(end.slice(0, 4)) : year <= 2026);
  /** Another view of what is in sight: a month's year, and a year's last month or the one that was just open. */
  const show = (next: Name) => {
    const here = view === 'week' ? data.opens.day.slice(0, 7) : view === 'month' || month.startsWith(String(year)) ? month : year === Number(end.slice(0, 4)) ? end : `${year}-12`;
    go({ view: next, day: undefined, ...(next === 'week' ? { wish: 'all', week: undefined, turned: false } : next === 'month' ? { month: here } : { year: view === 'week' ? data.opens.year : Number(here.slice(0, 4)) }) });
  };
  useEffect(() => { // who opens a house, far down on a phone, sees its month from the top
    if (opened.current) toView(begin.current, still, wide);
    opened.current = false;
  }, [view, still, wide]);
  // What stands below the buttons stays until the next is here.
  const mark = `${view} ${name} ${wish} ${turned}`, here = view === 'week' ? !!week.letters : !!days, shown = useRef<{ mark: string; name: string; view: Name; month: string; year: number; wish: Wish; turned: boolean; from: number; days?: Days; letters?: Data[]; failed?: boolean }>(undefined);
  if (here || mine.failed || !shown.current) shown.current = { mark: mine.failed && !here ? 'lost' : mark, name, view, month, year, wish, turned, from, days, letters: week.letters, failed: !here };
  const now = shown.current, waits = now.mark !== mark;
  useLayoutEffect(() => { // what the reader had pressed is gone, so the keyboard goes on from the top of the part
    const back = waits ? undefined : settle();
    if (back === false) toView(begin.current, true, true);
    if (back && document.activeElement === document.body) (begin.current as unknown as HTMLElement).focus({ preventScroll: true });
  }, [mark, waits]); // eslint-disable-line react-hooks/exhaustive-deps -- once for each change
  useEffect(() => { // what is one press away is asked for soon after the page has come, and then the neighbours of what is open
    const soon = setTimeout(() => {
      const near = view === 'week' ? [end, later(end, -1)] : view === 'month' ? [later(month, -1), later(month, 1)] : [];
      ahead([...[2026, Number(end.slice(0, 4))].map((each) => `days/${each}`), ...near.filter((each) => each >= FIRST && each <= end).map((each) => `letters/${each}`)]);
    }, 600);
    return () => clearTimeout(soon);
  }, [view, month, end]);
  const inside = [styles.inside, wide && styles.wideInside], some = !off(-1) || !off(1); // of the periods beside this one
  const next = some && <Arrow label={`Later ${view}`} off={off(1)} onPress={() => turn(1)}/>; // beside the other one where there is room, so that neither moves with the length of the name
  return (
    <>
      {top(view === 'month' ? month < '2026-12' : view === 'year' && year === 2026)}
      <View style={styles.all}>
        <View ref={begin} role="group" aria-label={name} tabIndex={-1} {...{ dataSet: { part: '' } }} style={inside}>
          <View style={[styles.bar, wide && styles.wideBar]}>
            <Switch label="Show by" options={VIEWS} chosen={view} onChoose={show} onPage/>
            <View style={[styles.when, !wide && styles.wholeWhen, !wide && !some && styles.lower]}>
              {some && <Arrow back label={`Earlier ${view}`} off={off(-1)} onPress={() => turn(-1)}/>}
              {wide && next}
              <View aria-live="polite" style={[styles.period, wide && some && styles.after]}><T kind={wide ? 'sign' : 'phoneSign'} style={styles.center}>{name}</T></View>
              {!wide && next}
            </View>
          </View>
          <Wishes wish={wish} year={view === 'week' ? data.opens.year : undefined} choose={(next) => next !== wish && go({ wish: next, day: undefined, turned: false, ...(view === 'week' && { view: 'year' as const, year: data.opens.year }) })}/>
        </View>
        <Backups when={data.official && now.view === 'month' && now.month === '2026-12'}><Change mark={now.mark} from={now.from}>
          <View aria-busy={waits && !now.failed} style={[waits && !now.failed && styles.waits, WAITS]}>
            {now.failed ? <View style={[inside, styles.space]}><Waiting failed={mine.failed} retry={mine.retry}/></View>
              : now.view === 'week' ? <View style={inside}><Week data={data} letters={now.letters!} name={now.name} checked={checked}/></View>
                : now.view === 'month' ? <Month {...{ data: now.days!, month: now.month, wish: now.wish, day, checked }} go={(next) => go({ day: next })}/>
                  : <Year {...{ data: now.days!, wish: now.wish, turned: now.turned, day, checked, go }} enter={(number) => { opened.current = true; go({ view: 'month', month: `${now.year}-${String(number).padStart(2, '0')}`, day: undefined }); }}/>}
          </View>
        </Change></Backups>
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
  when: { flexDirection: 'row', alignItems: 'center', flexShrink: 1 }, // the week across New Year has a name of two lines on a tablet
  wholeWhen: { justifyContent: 'space-between' },
  lower: { marginTop: 12 },
  period: { alignItems: 'center', flexShrink: 1 },
  after: { marginLeft: 10 },
  center: { textAlign: 'center' },
  arrow: { width: 48, height: 48, alignItems: 'center', justifyContent: 'center' },
  letter: { marginTop: 2, marginBottom: 6 }, // on a phone, the chosen day's letter lies right below the house
  first: { paddingBottom: 14 },
  above: { paddingTop: 6 },
  waits: { opacity: 0.45, transitionDelay: '250ms', pointerEvents: 'none' } as object, // the numbers of another month than the one above: quiet, but only if it takes a while
  week: { gap: 12 },
  notes: { gap: 6 },
  columns: { flexDirection: 'row', gap: 40 },
  column: { flex: 1 },
  space: { minHeight: 800 }, // about as much as will stand there, so that what is below doesn't jump
  wait: { minHeight: 415 },
  words: { gap: 10 },
  three: { flexDirection: 'row' },
  wideThree: { gap: 34 },
  stack: { flexDirection: 'column', gap: 10 },
  third: { flex: 1 },
  gives: { flexShrink: 1 }, // the longest name takes two lines before the last one leaves the page
  one: { flexDirection: 'row', alignItems: 'center', gap: 9, paddingBottom: 2 },
  apart: { paddingRight: 8 }, // from the next name, in a third of a phone
  chip: { width: 34, height: 34, alignItems: 'center', justifyContent: 'center', backgroundColor: ROAD },
  figure: { fontVariant: ['tabular-nums'] },
  panel: { gap: 22 },
  around: { paddingTop: 18, gap: 18 },
  pair: { flexDirection: 'row', gap: 72 },
  half: { flex: 1 },
  lead: { gap: 14, paddingBottom: 18 },
  wideLead: { flexDirection: 'row', gap: 72 },
  sort: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', columnGap: 14, marginBottom: -14, zIndex: 1 },
  listed: { paddingBottom: 20 },
});
