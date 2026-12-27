// Past days on the street: what the city used on average weekdays, by month and weather. Real numbers.
import { useEffect, useMemo, useState } from 'react';
import { StyleSheet } from 'react-native';

import type { Hour, Month, Typical, Year } from '../api';
import { Out, Quiet, T } from '../parts/basics';
import { Days } from '../parts/days';
import { Months } from '../parts/months';
import { type Column, Table } from '../parts/table';
import { PAPER, useScreenKnown, useWide } from '../theme';
import type { Kind as Choice } from './explore';
import type { Skies, Weather } from './light';
import { Moment, near, useMoment } from './moment';
import { about, called, mw } from './picture';

const NEVER = new Moment(0);
const KINDS = [['normal', 'Normal'], ['hot', 'Hot'], ['stormy', 'Stormy'], ['snowy', 'Snowy']] as const;
type Kind = Typical['kind'];

/** What such a day may look like. The picture has to choose, because an average day has no weather. */
function weather(kind: Kind, month: number, clock: number): Weather {
  if (kind === 'snowy') return 'snow';
  if (kind !== 'stormy') return 'clear';
  return month > 3 && month < 11 && clock > 14 && clock < 19 ? 'storm' : 'rain';
}

const nameOf = (clock: number) => `${clock % 12 || 12} ${clock < 12 ? 'AM' : 'PM'}`;
type Shown = Skies & { date: string; name: string; hours: Hour[]; typical?: Typical };

/** The four kinds of day in one month. Those that it hardly ever has carry no numbers. */
const daysOf = ({ month, sunrise, sunset, kinds }: Month): Shown[] => KINDS.map(([kind, name]) => {
  const typical = kinds.find((each) => each.kind === kind), normal = kinds[0], { q50, q05, q95, q25 = q50, q75 = q50 } = typical ?? normal;
  return {
    date: kind, name, month, sunrise, sunset, hot: kind === 'hot', snow: kind === 'snowy', typical,
    hours: q50.map((middle, clock) => ({ name: nameOf(clock), clock, q05: q05[clock], q25: q25[clock], q50: middle, q75: q75[clock], q95: q95[clock], baseline: normal.q50[clock], sky: weather(kind, month, clock) })),
  };
});

const columns = (compared: boolean): Column[] => [
  ['Hour', (hour) => hour.name, 0.9],
  ['Average', (hour) => mw(hour.q50), 1],
  ['Band', (hour) => `${mw(hour.q05)} to ${mw(hour.q95)}`, 1.7],
  ...(compared ? [['Normal day', (hour) => mw(hour.baseline!), 1.2] satisfies Column] : []),
];

/** Average weekdays of the past. The website's page is written in advance, with July. Then it turns to the reader's month. */
export function usePast({ months, busiest, night, since, until }: Year, moment: Moment, still: boolean): Choice {
  const wide = useWide(), known = useScreenKnown();
  const [season] = useState(() => new Moment(known ? new Date().getMonth() : 6)); // the place on the month's slider, counted from January
  const [wish, setWish] = useState<Kind>('normal'); // stays while the months change, also through one that has no such day
  const [table, setTable] = useState(false), [which, setWhich] = useState(false);
  useEffect(() => { season.still = still; }, [season, still]);
  useEffect(() => () => season.stop(), [season]);
  useEffect(() => {
    if (!known) return;
    const now = new Date().getMonth();
    season.set(now);
    moment.set(months[now].kinds[0].peak);
  }, [known]); // eslint-disable-line react-hooks/exhaustive-deps -- once, when the page wakes up
  const all = useMemo(() => months.map(daysOf), [months]);
  const place = useMoment(season, (at) => near(at, months)), days = all[place], month = months[place];
  const day = days.find(({ date, typical }) => date === wish && typical) ?? days[0], typical = day.typical!, normal = typical.kind === 'normal';
  const hour = useMoment(moment, (at) => near(at, day.hours));
  const shown = useMemo(() => ({ outcome: false, operator: !normal }), [normal]);
  const band = typical.all ? { name: 'From', long: `The yellow band runs from the lowest to the highest of these ${typical.days} days.` }
    : { name: 'Mostly', long: '9 times out of 10, real use was in the yellow band.' };
  return {
    picture: {
      lead: typical.lead, hours: day.hours, peak: typical.peak, skies: day, until: NEVER, shown, band, dashed: 'Normal day', onMove: () => {}, bare: !known,
      when: (at) => `${called(day.hours[near(at, day.hours)])}, whole city, average of ${typical.days} days`,
      spoken: (each) => `${each.name}: about ${about(each.q50)} megawatts on average, ${band.name.toLowerCase()} ${about(each.q05)} to ${about(each.q95)}${normal ? '' : `, normal day ${about(each.baseline!)}`}`,
      board: { title: 'Real averages', text: 'What the city used on past weekdays, from U.S. government data. The street is only a drawing.', brief: 'Past weekdays.', ask: 'Source?', asks: 'Source of the numbers?' },
    },
    full: <Months months={months} moment={season} onMove={() => {}}/>,
    controls: (
      <>
        <Days label="Weather" days={days} day={day} onDay={(next) => setWish(next.date as Kind)} off={({ typical: has }) => !has}/>
        <T aria-live="polite" color={PAPER} style={[styles.words, wide && styles.wordsWide]}>{typical.note}</T>
        <T kind="small" color={PAPER}>{month.missing}</T>
      </>
    ),
    asks: (
      <>
        <Quiet label={table ? 'Hide the table' : 'All hours as a table'} aria-expanded={table} onPress={() => setTable(!table)}/>
        <Quiet label={which ? 'Hide which days are averaged' : 'Which days are averaged?'} aria-expanded={which} onPress={() => setWhich(!which)}/>
      </>
    ),
    below: (
      <>
        {which && <T style={styles.text}>Hot days reached 90°F. Stormy days stayed below that and had at least half an inch of rain and no snow. Snowy days had at least a tenth of an inch of snow. All other days are normal ones. Weekends and federal holidays are left out, because the city uses less electricity then.</T>}
        {table && <Table title={`${typical.title}, in megawatts`} columns={columns(!normal)} rows={day.hours} at={hour}/>}
      </>
    ),
    facts: <T>{busiest} {night}</T>,
    notes: <T kind="small">Electricity: <Out href="https://www.eia.gov/electricity/gridmonitor/" inline>U.S. Energy Information Administration</Out>, {since} to {until}. Weather: <Out href="https://www.weather.gov/okx/" inline>National Weather Service</Out>, Central Park.</T>,
    leave: () => season.stop(),
  };
}

const styles = StyleSheet.create({
  words: { minHeight: 50, maxWidth: 1100 },
  wordsWide: { minHeight: 26 },
  text: { maxWidth: 600 },
});
