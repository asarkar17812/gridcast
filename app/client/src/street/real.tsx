// Gridcast's own forecast for a real day of 2026 on the street, and what then happened.
import { useEffect, useState } from 'react';

import type { Hour, Real, RealDay } from '../api';
import { Button, Out, Quiet, T } from '../parts/basics';
import { type Column, Table } from '../parts/table';
import type { Side } from './explore';
import type { Skies } from './light';
import { Moment, near, useMoment } from './moment';
import { about, bandOf, called, cautionOf, mw } from './picture';

export type Shown = Skies & { day: RealDay; hours: Hour[] };
const nameOf = (clock: number) => `${clock % 12 || 12} ${clock < 12 ? 'AM' : 'PM'}`;

/** A day as the street shows it. Its band has no narrower one in it. */
export const onStreet = (day: RealDay, month: number): Shown => ({
  day, month: month + 1, sunrise: day.sunrise, sunset: day.sunset, hot: day.kind === 'hot', snow: day.kind === 'snowy',
  hours: day.levels.map(([q05, q50, q95], clock) => ({
    name: nameOf(clock), clock, q05, q25: q50, q50, q75: q50, q95, outcome: day.used[clock], outside: day.used[clock] < q05 || day.used[clock] > q95, sky: day.sky[clock],
  })),
});

export const leadOf = ({ score, title }: RealDay) => `${score ? 'A test' : "Gridcast's"} forecast for ${title}.`;

/** One hour in words, for a screen reader. */
const spoken = (hour: Hour, happened: boolean) => `${hour.name}: forecast about ${about(hour.q50)} megawatts, likely ${about(hour.q05)} to ${about(hour.q95)}`
  + (happened ? `, what happened ${about(hour.outcome!)}${hour.outside ? ', outside the band' : ''}` : '');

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

const columns = (happened: boolean): Column[] => [
  ['Hour', (hour) => hour.name, 0.9],
  ['Forecast', (hour) => mw(hour.q50), 1],
  ['Band', (hour) => `${mw(hour.q05)} to ${mw(hour.q95)}`, 1.7],
  ...(happened ? [['Real', (hour) => mw(hour.outcome!), 1] satisfies Column] : []),
];

/** The chosen day's forecast, and what the reader can do with it. */
export function useReal({ year }: Real, shown: Shown, moment: Moment, still: boolean, look: () => void): Side {
  const { day, hours } = shown, last = hours.length - 1;
  const [outcome, setOutcome] = useState<'hidden' | 'film' | 'shown'>('hidden'); // stays while the days change
  const [table, setTable] = useState(false);
  const [until] = useState(() => new Moment(0));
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
        moment.glide(day.worst, 700);
      });
    });
  };
  return {
    picture: {
      lead: leadOf(day), hours, peak: day.peak, skies: shown, until, shown: seen[+happened], onMove: takeOver,
      when: (at) => `${called(hours[near(at, hours)])}, whole city, ${day.title.split(', ')[1]}`, spoken: (each) => spoken(each, happened),
      board: { title: day.score ? 'Tested later' : 'Saved in advance', text: day.made, brief: day.score ? 'In December 2026.' : 'Practice.', ask: 'How?', asks: 'How was this forecast made?' },
      band: bandOf(day.busy), note: outcome === 'shown' ? { hour: last - 3, text: 'Red: what happened' } : undefined,
    },
    button: <Button onRoad label={happened ? 'Hide what happened' : 'Show what happened'} onPress={reveal}/>,
    words: outcome === 'shown' ? day.verdict : day.note, caution: cautionOf(day.busy),
    none: (month, kind) => `${month} has no ${kind} day here`,
    asks: <Quiet label={table ? 'Hide the table' : 'All hours as a table'} aria-expanded={table} onPress={() => setTable(!table)}/>,
    below: table && <Table title={`${day.title}, in megawatts`} columns={columns(happened)} rows={hours} at={hour}/>,
    notes: (
      <>
        <T kind="small">Up to November, each day shown is the middle one of its kind that month, by its busiest hour. It was picked without looking at any forecast.</T>
        <T kind="small">What happened: <Out href="https://www.eia.gov/electricity/gridmonitor/" inline>U.S. Energy Information Administration</Out>. Weather: <Out href="https://www.weather.gov/okx/" inline>National Weather Service</Out>.{day.score && ' The drawn sky follows its hourly reports.'}</T>
      </>
    ),
    leave: takeOver,
  };
}
