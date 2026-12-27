import { useEffect, useMemo, useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { type Hour, type Month, type Typical, useApi, type Year } from '../api';
import { page } from '../page';
import { Inside, Out, Quiet, Screen, T, Waiting } from '../parts/basics';
import { Curb, Days } from '../parts/days';
import { Months } from '../parts/months';
import { type Column, Table } from '../parts/table';
import type { Skies, Weather } from '../street/light';
import { Moment, near, useMoment, useStill } from '../street/moment';
import { about, called, mw, Picture } from '../street/picture';
import { PAPER, useScreenKnown, useWide } from '../theme';

const TITLE = "New York City's electricity use through the year";
const TAB = `${TITLE} | Gridcast`;
export const generateMetadata = () => page('/year', TAB, 'How much electricity New York City used on normal, hot, stormy and snowy weekdays of each month, hour by hour, from U.S. government data.');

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

function YearCity({ months, first }: { months: Month[]; first: number }) {
  const wide = useWide(), still = useStill();
  const [season] = useState(() => new Moment(first)); // the place on the month's slider, counted from January
  const [wish, setWish] = useState<Kind>('normal'); // stays while the months change, also through one that has no such day
  const [table, setTable] = useState(false);
  const all = useMemo(() => months.map(daysOf), [months]);
  const place = useMoment(season, (at) => near(at, months)), days = all[place], month = months[place];
  const day = days.find(({ date, typical }) => date === wish && typical) ?? days[0], typical = day.typical!, normal = typical.kind === 'normal';
  const [moment] = useState(() => new Moment(typical.peak));
  useEffect(() => { moment.still = season.still = still; }, [moment, season, still]);
  useEffect(() => () => { moment.stop(); season.stop(); }, [moment, season]);
  const hour = useMoment(moment, (at) => near(at, day.hours));
  const shown = useMemo(() => ({ outcome: false, operator: !normal }), [normal]);
  const band = typical.all ? { name: 'All days', long: `The yellow band runs from the lowest to the highest of these ${typical.days} days.` }
    : { name: 'Most days', long: 'The yellow band leaves out the most unusual 1 day in 10.' };
  const spoken = (each: Hour) => `${each.name}: about ${about(each.q50)} megawatts on average, ${band.name.toLowerCase()} ${about(each.q05)} to ${about(each.q95)}${normal ? '' : `, normal day ${about(each.baseline!)}`}`;
  return (
    <>
      <Picture path="/year" title={typical.title} lead={typical.lead} hours={day.hours} peak={typical.peak} skies={day} brief below={wide ? 290 : 240} least={wide ? 490 : 500} moment={moment} until={NEVER} shown={shown} still={still}
        when={(at) => `${called(day.hours[near(at, day.hours)])}, average of ${typical.days} days`} spoken={spoken} onMove={() => {}} band={band} dashed="Normal day"
        board={{ title: 'Real averages', text: 'What the city used on past weekdays, from U.S. government data. The street is only a drawing.', ask: 'Source?', asks: 'Source of the numbers?' }}/>
      <Curb full={<Months months={months} moment={season} onMove={() => {}}/>}>
        <Days label="Weather" days={days} day={day} onDay={(next) => setWish(next.date as Kind)} off={({ typical: has }) => !has}/>
        <T aria-live="polite" color={PAPER} style={[styles.words, wide && styles.wordsWide]}>{typical.note}</T>
        <T kind="small" color={PAPER}>{month.missing}</T>
      </Curb>
      <Inside style={styles.below}>
        <Quiet label={table ? 'Hide the table' : 'All hours as a table'} aria-expanded={table} onPress={() => setTable(!table)}/>
        {table && <Table title={`${typical.title}, in megawatts`} columns={columns(!normal)} hours={day.hours} at={hour}/>}
      </Inside>
    </>
  );
}

export default function YearScreen() {
  const wide = useWide(), known = useScreenKnown(); // the website's page is written in advance, with July. It opens on the reader's month
  const { data, failed, retry } = useApi<Year>('year');
  if (!data) return <Screen path="/year" tab={TAB}><Inside style={styles.waiting}><T kind={wide ? 'title' : 'phoneTitle'}>{TITLE}</T><Waiting failed={failed} retry={retry}/></Inside></Screen>;
  return (
    <Screen path="/year" tab={TAB}>
      <YearCity key={known ? 'now' : 'written'} months={data.months} first={known ? new Date().getMonth() : 6}/>
      <Inside style={[styles.rest, wide && styles.two]}>
        <View style={[styles.text, wide && styles.half]}>
          <T kind="heading">Summer is the busy season</T>
          <T>{data.busiest}</T>
          <T>{data.night}</T>
        </View>
        <View style={[styles.text, wide && styles.half]}>
          <T kind="heading">Which days are averaged?</T>
          <T>Hot days reached 90°F. Stormy days stayed below that and had at least half an inch of rain and no snow. Snowy days had at least a tenth of an inch of snow. All other days are normal ones.</T>
          <T>Weekends and federal holidays are left out, because the city uses less electricity then.</T>
          <T kind="small">Electricity: <Out href="https://www.eia.gov/electricity/gridmonitor/" inline>U.S. Energy Information Administration</Out>, up to {data.until}. Weather: <Out href="https://www.weather.gov/okx/" inline>National Weather Service</Out>, Central Park.</T>
        </View>
      </Inside>
    </Screen>
  );
}

const styles = StyleSheet.create({
  waiting: { paddingTop: 8 },
  words: { minHeight: 50, maxWidth: 1100 },
  wordsWide: { minHeight: 26 },
  below: { paddingTop: 12 },
  rest: { paddingTop: 26, paddingBottom: 52, gap: 36 },
  two: { flexDirection: 'row', gap: 72 },
  half: { flex: 1 },
  text: { gap: 10, maxWidth: 620 },
});
