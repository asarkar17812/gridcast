// Past days on the street: what the city used on average weekdays, by month and weather. Real numbers.
import { useState } from 'react';
import { StyleSheet } from 'react-native';

import type { Hour, Month, Typical, Year } from '../api';
import { Out, Quiet, T } from '../parts/basics';
import { type Column, Table } from '../parts/table';
import { type Kind, weather } from './choice';
import type { Side } from './explore';
import type { Skies } from './light';
import { Moment, near, useMoment } from './moment';
import { about, called, mw } from './picture';

const NEVER = new Moment(0);
const nameOf = (clock: number) => `${clock % 12 || 12} ${clock < 12 ? 'AM' : 'PM'}`;
export type Averaged = Skies & { hours: Hour[]; typical: Typical };

/** The average day of one kind as the street shows it. */
export const averaged = ({ month, sunrise, sunset, kinds }: Month, kind: Kind): Averaged => {
  const typical = kinds.find((each) => each.kind === kind)!, { q50, q05, q95, q25 = q50, q75 = q50 } = typical;
  return {
    month, sunrise, sunset, hot: kind === 'hot', snow: kind === 'snowy', typical,
    hours: q50.map((middle, clock) => ({ name: nameOf(clock), clock, q05: q05[clock], q25: q25[clock], q50: middle, q75: q75[clock], q95: q95[clock], baseline: kinds[0].q50[clock], sky: weather(kind, month, clock) })),
  };
};

const columns = (compared: boolean): Column[] => [
  ['Hour', (hour) => hour.name, 0.9],
  ['Average', (hour) => mw(hour.q50), 1],
  ['Band', (hour) => `${mw(hour.q05)} to ${mw(hour.q95)}`, 1.7],
  ...(compared ? [['Normal day', (hour) => mw(hour.baseline!), 1.2] satisfies Column] : []),
];
const SEEN = [{ outcome: false, operator: false }, { outcome: false, operator: true }];

/** The chosen average of past weekdays, and what the reader can do with it. */
export function usePast({ busiest, night, since, until }: Year, day: Averaged, moment: Moment): Side {
  const [table, setTable] = useState(false), [which, setWhich] = useState(false);
  const { typical, hours } = day, normal = typical.kind === 'normal', hour = useMoment(moment, (at) => near(at, hours));
  const band = typical.all ? { name: 'From', long: `The band runs from the lowest to the highest of these ${typical.days} days.` }
    : { name: 'Mostly', long: '9 times out of 10, real use was in the band.' };
  return {
    picture: {
      lead: typical.lead, hours, peak: typical.peak, skies: day, until: NEVER, shown: SEEN[+!normal], plain: true, band, dashed: 'Normal day', onMove: () => {},
      when: (at) => `${called(hours[near(at, hours)])}, whole city, average of ${typical.days} days`,
      spoken: (each) => `${each.name}: about ${about(each.q50)} megawatts on average, ${band.name.toLowerCase()} ${about(each.q05)} to ${about(each.q95)}${normal ? '' : `, normal day ${about(each.baseline!)}`}`,
      board: { title: 'Real averages', text: 'What the city used on past weekdays, from U.S. government data.', brief: 'Past weekdays.', ask: 'Source?', asks: 'Source of the numbers?' },
    },
    words: typical.note,
    none: (month, kind) => `Since ${since}, ${month} had fewer than two ${kind} weekdays`,
    asks: (
      <>
        <Quiet label={table ? 'Hide the table' : 'All hours as a table'} aria-expanded={table} onPress={() => setTable(!table)}/>
        <Quiet label={which ? 'Hide which days are averaged' : 'Which days are averaged?'} aria-expanded={which} onPress={() => setWhich(!which)}/>
      </>
    ),
    below: (
      <>
        {which && <T style={styles.text}>All weekdays of their kind since {since}. Weekends and federal holidays are left out, because the city uses less electricity then.</T>}
        {table && <Table title={`${typical.title}, in megawatts`} columns={columns(!normal)} rows={hours} at={hour}/>}
      </>
    ),
    facts: <T>{busiest} {night}</T>,
    notes: <T kind="small">Electricity: <Out href="https://www.eia.gov/electricity/gridmonitor/" inline>U.S. Energy Information Administration</Out>, {since} to {until}. Weather: <Out href="https://www.weather.gov/okx/" inline>National Weather Service</Out>, Central Park.</T>,
    leave: () => {},
  };
}

const styles = StyleSheet.create({ text: { maxWidth: 600 } });
