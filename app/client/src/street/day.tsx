// An example forecast on the street, with made-up numbers.
import { useEffect, useState } from 'react';
import { StyleSheet, View } from 'react-native';

import type { Day, Hour } from '../api';
import { Button, Quiet, T } from '../parts/basics';
import { Days } from '../parts/days';
import { type Column, Table } from '../parts/table';
import { PAPER, useWide } from '../theme';
import type { Kind } from './explore';
import { Moment, near, useMoment } from './moment';
import { about, called, mw } from './picture';
import type { Shown } from './scene';

const WHY = "The real forecasts contain the grid operator's data, which can't be republished.";

/** One hour in words, for a screen reader. */
const spoken = (hour: Hour, shown: Shown) => `${hour.name}: forecast about ${about(hour.q50)} megawatts, likely ${about(hour.q05)} to ${about(hour.q95)}`
  + (shown.outcome ? `, what happened ${about(hour.outcome!)}${hour.outside ? ', outside the band' : ''}` : '')
  + (shown.operator ? `, grid operator ${about(hour.baseline!)}` : '');

/** The day in fast motion, slower while a storm breaks: the hour reached after some milliseconds, and how long it takes. */
function film({ hours, storm, worst }: Day) {
  const last = hours.length - 1, breaks = storm ? hours.findIndex((hour) => hour.clock === storm.clock) - 1 : -9;
  const pace = Array.from({ length: last }, (_, i) => (i >= breaks && i < breaks + 2 ? 420 : i > worst ? 75 : 125)); // milliseconds for each hour
  const reached = pace.reduce((sums, each) => [...sums, sums.at(-1)! + each], [0]);
  return {
    long: reached[last],
    path: (passed: number) => {
      const i = Math.max(0, reached.findLastIndex((at) => at <= passed));
      return i >= last ? last : i + (passed - reached[i]) / pace[i];
    },
  };
}

const columns = (wide: boolean, shown: Shown): Column[] => [
  ['Hour', (hour) => hour.name, 1],
  ['Forecast', (hour) => mw(hour.q50), 1],
  ...(wide ? [['Narrow band', (hour) => `${mw(hour.q25)} to ${mw(hour.q75)}`, 1.8] satisfies Column] : []),
  ['Band', (hour) => `${mw(hour.q05)} to ${mw(hour.q95)}`, 1.8],
  ...(wide ? [['Grid operator', (hour) => mw(hour.baseline!), 1.2] satisfies Column] : []),
  ...(shown.outcome ? [['Real', (hour) => mw(hour.outcome!), 1.3] satisfies Column] : []),
];

/** The forecast for an example day, and what the reader can do with it. `look` brings the picture back into view. */
export function useExample(days: Day[], moment: Moment, still: boolean, look: (always?: boolean) => void): Kind {
  const wide = useWide();
  const [date, setDate] = useState(days[0].date);
  const [outcome, setOutcome] = useState<'hidden' | 'film' | 'shown'>('hidden');
  const [operator, setOperator] = useState(false);
  const [more, setMore] = useState(false), [table, setTable] = useState(false);
  const [until] = useState(() => new Moment(0));
  useEffect(() => { until.still = still; }, [until, still]);
  useEffect(() => () => until.stop(), [until]);

  const day = days.find((each) => each.date === date) ?? days[0], last = day.hours.length - 1;
  const hour = useMoment(moment, (at) => near(at, day.hours));
  const shown: Shown = { outcome: outcome !== 'hidden', operator };

  /** The reader took over: what is still running comes to its end. */
  const takeOver = () => {
    if (outcome !== 'film') return;
    until.glide(last, 250);
    setOutcome('shown');
  };
  const choose = (next: Day) => {
    until.stop();
    setDate(next.date);
    setOutcome('hidden');
    if (next.hours.length === day.hours.length) moment.glide(next.peak, 550);
    else moment.set(next.peak);
    look();
  };
  const reveal = () => {
    if (outcome !== 'hidden') {
      until.stop();
      moment.glide(day.peak, 400);
      return setOutcome('hidden');
    }
    const { path, long } = film(day);
    setOutcome('film');
    until.set(0);
    moment.glide(0, 450, () => {
      moment.run((passed) => Math.min(path(passed), last), long, last);
      until.run(path, long, last, () => {
        setOutcome('shown');
        moment.glide(day.worst, 700);
      });
    });
  };

  const now = day.hours[hour], apart = Math.round((now.baseline! - now.q50) / 10) * 10;
  const words = outcome === 'shown' ? day.verdict : operator && !day.odd ? `The dashed line is the grid operator's forecast. At ${called(now).replace('Noon', 'noon')} it's ${apart ? `${mw(Math.abs(apart))} MW ${apart > 0 ? 'higher' : 'lower'}` : 'the same'}.` : `${day.note} MW stands for megawatts.`;
  const button = <Button onRoad label={shown.outcome ? 'Hide what happened' : 'Show what happened'} onPress={reveal}/>;
  const choice = (
    <>
      <Days label="Example day" days={days.filter((each) => more || !each.odd)} day={day} onDay={choose}/>
      {!day.odd && <Quiet label={more ? 'Fewer days' : 'More days'} color={PAPER} aria-expanded={more} onPress={() => setMore(!more)}/>}
    </>
  );
  const { caution } = day;
  return {
    picture: {
      lead: 'Then it forecasts the next day. This is an example with made-up numbers.', hours: day.hours, peak: day.peak, skies: day, until, shown, onMove: takeOver,
      when: (at) => `${called(day.hours[near(at, day.hours)])}, whole city, made-up day`, spoken: (each) => spoken(each, shown),
      board: { title: 'Made-up numbers', text: WHY, brief: 'An example day.', ask: 'Why?', asks: 'Why are the numbers made up?' },
      band: day.busy ? { name: 'Likely', caution: `In 2026 the band held only ${day.busy}% on such days.`, long: `In 2026, the band held only ${day.busy}% of the time on days this busy, not 90%.` } : undefined,
      note: outcome !== 'shown' ? undefined : day.storm ? { hour: 16.2, text: `6 PM: ${day.storm.text.toLowerCase()}` } : { hour: last - 3, text: 'Red: what happened' },
    },
    controls: (
      <>
        {wide ? <View style={styles.row}>{choice}<View style={styles.push}/>{button}</View> : choice}
        <T aria-live={operator && outcome !== 'shown' ? 'off' : 'polite'} color={PAPER} style={[styles.words, wide && styles.wordsWide]}>{words}</T>
        {!wide && button}
      </>
    ),
    asks: (
      <>
        <Quiet label={operator ? "Hide the grid operator's line" : 'Compare with the grid operator'} aria-expanded={operator} onPress={() => { setOperator(!operator); if (!operator) look(true); }}/>
        <Quiet label={table ? 'Hide the table' : 'All hours as a table'} aria-expanded={table} onPress={() => setTable(!table)}/>
      </>
    ),
    below: (
      <>
        {operator && <T style={styles.text}>The dashed line is the grid operator's forecast, which Gridcast starts from. In this example it's made up too.</T>}
        {table && <Table title={`${day.title}: made-up numbers, in megawatts`} about={wide ? 'The narrow band, the darker yellow, should hold the real number half the time.' : undefined}
          columns={columns(wide, shown)} rows={day.hours} at={hour}/>}
      </>
    ),
    facts: caution ? <T>{caution}</T> : null,
    leave: takeOver,
  };
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'flex-end', flexWrap: 'wrap', gap: 24 },
  push: { flexGrow: 1 },
  text: { maxWidth: 600 },
  words: { minHeight: 50 },
  wordsWide: { minHeight: 26, maxWidth: 1100 },
});
