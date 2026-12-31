// Gridcast's own forecast for a real day of 2026 on the street, and what then happened.
import { useEffect, useRef, useState } from 'react';

import type { Hour, Real, RealDay } from '../api';
import { Button, Out, Quiet, T } from '../parts/basics';
import { type Column, Table } from '../parts/table';
import { PAPER } from '../theme';
import type { Side } from './explore';
import type { Skies } from './light';
import { Moment, near, useMoment } from './moment';
import { about, called, cautionOf, mw } from './picture';

export type Shown = Skies & { day: RealDay; hours: Hour[] };
const nameOf = (clock: number) => `${clock % 12 || 12} ${clock < 12 ? 'AM' : 'PM'}`;

/** A day as the street shows it. */
export const onStreet = (day: RealDay, month: number): Shown => ({
  day, month: month + 1, sunrise: day.sunrise, sunset: day.sunset, hot: day.kind === 'hot', snow: day.kind === 'snowy',
  hours: day.levels.map(([q05, q50, q95], clock) => ({
    name: nameOf(clock), clock, q05, q50, q95, outcome: day.used[clock], outside: day.used[clock] < q05 || day.used[clock] > q95, sky: day.sky[clock],
  })),
});

export const leadOf = ({ saved, title }: RealDay, official: boolean) => `${saved ? "Gridcast's" : official ? 'A' : 'A test'} forecast of the city's electricity use on ${title}, made ${saved ? 'the day before' : 'afterward'}.`;
const dateOf = ({ title }: RealDay) => title.split(', ')[1]; // 'July 1'

/** One hour in words, for a screen reader. */
const spoken = (hour: Hour, happened: boolean) => `${hour.name}: forecast about ${about(hour.q50)} megawatts, likely ${about(hour.q05)} to ${about(hour.q95)}`
  + (happened ? `, the city used ${about(hour.outcome!)}${hour.outside ? ', outside the band' : ''}` : '');

/** The day in fast motion, up to the biggest miss a little slower: the hour reached after some milliseconds, and how long it takes. */
function film(last: number, worst: number) {
  const reached = Array.from({ length: last }, (_, i) => (i > worst ? 75 : 125)).reduce((sums, each) => [...sums, sums.at(-1)! + each], [0]);
  return {
    long: reached[last],
    path: (passed: number) => {
      const i = Math.max(0, reached.findLastIndex((at) => at <= passed));
      return i >= last ? last : i + (passed - reached[i]) / (reached[i + 1] - reached[i]);
    },
  };
}

/** The button to go from here to the other side of How it works and back is as wide. */
export const SAYS = ['Show what the city used', 'Hide what the city used', "Back to Gridcast's forecast"];

const columns = (happened: boolean): Column[] => [
  ['Hour', (hour) => hour.name, 0.9],
  ['Forecast', (hour) => mw(hour.q50), 1],
  ['Band', (hour) => `${mw(hour.q05)} to ${mw(hour.q95)}`, 1.7],
  ...(happened ? [['Used', (hour) => mw(hour.outcome!), 1] satisfies Column] : []),
];

/** The chosen day's forecast, and what the reader can do with it. */
export function useReal({ year, official }: Real, shown: Shown, moment: Moment, still: boolean, look: () => void): Side {
  const { day, hours } = shown, last = hours.length - 1;
  const [outcome, setOutcome] = useState<'hidden' | 'film' | 'shown'>('hidden'); // stays while the days change
  const [table, setTable] = useState(false);
  const [until] = useState(() => new Moment(0)), latest = useRef(day);
  latest.current = day;
  useEffect(() => { until.still = still; }, [until, still]);
  useEffect(() => () => until.stop(), [until]);
  const hour = useMoment(moment, (at) => near(at, hours)), happened = outcome !== 'hidden';
  const [seen] = useState([{ outcome: false, normal: false }, { outcome: true, normal: false }]);

  /** The reader took over, or chose another day: what is still running comes to its end. */
  const takeOver = () => {
    if (outcome !== 'film') return;
    until.glide(last, 250);
    setOutcome('shown');
  };
  const reveal = () => {
    if (happened) {
      until.stop();
      moment.stop();
      return setOutcome('hidden');
    }
    look();
    const { path, long } = film(last, day.worst);
    setOutcome('film');
    until.set(0);
    const evening = moment.at > shown.sunset; // from there it goes on into the night, instead of back through the whole day
    moment.glide(evening ? last : 0, 450, () => {
      moment.run((passed) => Math.min(path(passed), last), long, last);
      until.run(path, long, last, () => {
        setOutcome('shown');
        moment.glide(latest.current.worst, 700); // the day may have changed since, while the months were still gliding
      });
    });
  };
  return {
    picture: {
      lead: leadOf(day, official), afterward: official && !day.saved, hours, skies: shown, until, shown: seen[+happened], onMove: takeOver,
      when: (at) => `Forecast for ${called(hours[near(at, hours)]).replace('Noon', 'noon')}, ${dateOf(day)}`, label: `Forecast for ${dateOf(day)}`, spoken: (each) => spoken(each, happened),
    },
    button: <Button onRoad label={SAYS[+happened]} all={SAYS} onPress={reveal}/>,
    words: outcome === 'shown' ? day.verdict : day.note, caution: cautionOf(day),
    none: (month, kind) => `${month} has no ${kind} day here`,
    asks: <Quiet label={table ? 'Hide the table' : 'All hours as a table'} kind="small" color={PAPER} aria-expanded={table} onPress={() => setTable(!table)}/>,
    opens: table ? 'table' : '', below: table && <Table title={`${day.title}, in megawatts`} columns={columns(happened)} rows={hours} at={hour}/>,
    notes: (
      <>
        <T kind="small">{!day.saved && 'For January to November, the day shown is the middle one of its kind that month, ranked by busiest hour and picked without looking at any forecast. '}{day.made}</T>
        <T kind="small">What the city used: <Out href="https://www.eia.gov/electricity/gridmonitor/" inline>U.S. Energy Information Administration</Out>. Weather: <Out href="https://www.weather.gov/okx/" inline>National Weather Service</Out>.{!day.saved && ' The drawn sky follows its hourly reports.'}</T>
      </>
    ),
    leave: takeOver,
  };
}
