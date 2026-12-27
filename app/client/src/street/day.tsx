// The forecast for one example day: the picture, and what the reader can do with it.
import { type ReactNode, useEffect, useState } from 'react';
import { StyleSheet, View } from 'react-native';

import type { Day, Hour } from '../api';
import { Button, Quiet, T } from '../parts/basics';
import { Curb, Days } from '../parts/days';
import { PAPER, useWide } from '../theme';
import { Moment, near, useMoment, useStill } from './moment';
import { about, called, Picture } from './picture';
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

export function DayForecast({ path, days, title, lead, onDay, children }: {
  path: string; days: Day[]; title: string; lead: string; onDay: () => void;
  children: (day: Day, hour: number, shown: Shown, compare: () => void) => ReactNode; // what stands below the street
}) {
  const wide = useWide();
  const still = useStill();
  const [date, setDate] = useState(days[0].date);
  const [outcome, setOutcome] = useState<'hidden' | 'film' | 'shown'>('hidden');
  const [operator, setOperator] = useState(false);
  const [more, setMore] = useState(false);
  const [moment] = useState(() => new Moment(days[0].peak)); // until an hour is picked, the busiest one shows
  const [until] = useState(() => new Moment(0));
  useEffect(() => { moment.still = until.still = still; }, [moment, until, still]);
  useEffect(() => () => { moment.stop(); until.stop(); }, [moment, until]);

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
    onDay();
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

  const words = outcome === 'shown' ? day.verdict : `${day.note} MW stands for megawatts.`;
  const button = <Button onRoad label={shown.outcome ? 'Hide what happened' : 'Show what happened'} onPress={reveal}/>;
  const choice = (
    <>
      <Days label="Example day" days={days.filter((each) => more || !each.odd)} day={day} onDay={choose}/>
      {!day.odd && <Quiet label={more ? 'Fewer days' : 'More days'} color={PAPER} aria-expanded={more} onPress={() => setMore(!more)}/>}
    </>
  );
  return (
    <>
      <Picture path={path} title={title} lead={lead} hours={day.hours} peak={day.peak} skies={day} moment={moment} until={until} shown={shown} still={still}
        when={(at) => `${called(day.hours[near(at, day.hours)])}, made-up day`} spoken={(each) => spoken(each, shown)} onMove={takeOver}
        board={{ title: 'Made-up numbers', text: WHY, brief: 'An example day.', ask: 'Why?', asks: 'Why are the numbers made up?' }}
        band={day.busy ? { name: 'Likely', short: `The band held only ${day.busy}% on days like this`, long: `In 2026, the band held only ${day.busy}% of the time on days this busy.` } : undefined}
        note={outcome !== 'shown' ? undefined : day.storm ? { hour: 16.2, text: `6 PM: ${day.storm.text.toLowerCase()}` } : { hour: last - 3, text: 'Red: what happened' }}/>
      <Curb>
        {wide ? <View style={styles.row}>{choice}<View style={styles.push}/>{button}</View> : choice}
        <T aria-live="polite" color={PAPER} style={[styles.words, wide && styles.wordsWide]}>{words}</T>
        {!wide && button}
      </Curb>
      {children(day, hour, shown, () => setOperator(!operator))}
    </>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'flex-end', flexWrap: 'wrap', gap: 24 },
  push: { flexGrow: 1 },
  words: { minHeight: 50 },
  wordsWide: { minHeight: 26, maxWidth: 1100 },
});
