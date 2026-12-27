import { useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { type Examples, type Scores, useApi, type Year } from '../api';
import { page } from '../page';
import { Go, Inside, Out, Quiet, Screen, T, toTop, Waiting } from '../parts/basics';
import { Stops } from '../parts/line';
import { type Column, Table } from '../parts/table';
import { DayForecast } from '../street/day';
import { useStill } from '../street/moment';
import { mw } from '../street/picture';
import type { Shown } from '../street/scene';
import { YearCity } from '../street/year';
import { useScreenKnown, useWide } from '../theme';

const PATH = '/how-it-works';
const TITLE = 'How Gridcast forecasts tomorrow';
const TAB = 'How Gridcast works, and where it falls short';
export const generateMetadata = () => page(PATH, TAB, 'Every morning, Gridcast forecasts how much electricity New York City will use in each hour of the next day. How it does that, what moves the city\'s use through the year, and where the forecast falls short.');

const columns = (wide: boolean, shown: Shown): Column[] => [
  ['Hour', (hour) => hour.name, 1],
  ['Forecast', (hour) => mw(hour.q50), 1],
  ...(wide ? [['Narrow band', (hour) => `${mw(hour.q25)} to ${mw(hour.q75)}`, 1.8] satisfies Column] : []),
  ['Band', (hour) => `${mw(hour.q05)} to ${mw(hour.q95)}`, 1.8],
  ...(wide ? [['Grid operator', (hour) => mw(hour.baseline!), 1.2] satisfies Column] : []),
  ...(shown.outcome ? [['Real', (hour) => mw(hour.outcome!), 1.3] satisfies Column] : []),
];

const DAY: [string, string][] = [
  ['About 7:30 AM', "New York's grid operator publishes its own forecast for the next day."],
  ['By about 10 AM', "Three models correct that forecast, each in its own way. They look at the weather and solar forecasts, the calendar, the latest electricity use and the operator's recent misses. Their average is saved as Gridcast's forecast."],
  ['Before midnight', "The forecast's check code goes public. It shows later whether a digit was changed."],
  ['After the forecast day', 'The real numbers are out, and the day gets its score.'],
];

/** What it can't do, each with the number that shows it. */
const limits = (scores?: Scores): [string, string][] => [
  ['Hot days', "In 2026 it was not clearly better than the operator's forecast in summer or in the busiest hours."],
  ['Storms', "When a thunderstorm ends a hot day early, the city uses less than both forecasts expect. That was about a tenth of Gridcast's misses in summer 2026."],
  ['A later start', `It starts from the operator's forecast and runs later, on newer data. ${scores ? `Against a simple rule (that forecast, corrected for its recent misses), Gridcast's misses were only ${scores.simple_rule.verdict}.` : ''}`],
  ['Kept private', "The real forecasts contain the operator's data, which can't be republished. Only their check codes and their scores are public."],
];

export default function HowItWorks() {
  const wide = useWide(), known = useScreenKnown(), still = useStill(); // the website's page is written in advance, with July. It opens on the reader's month
  const examples = useApi<Examples>('examples'), year = useApi<Year>('year'), scores = useApi<Scores>('scores');
  const [table, setTable] = useState(false), [which, setWhich] = useState(false);
  const look = () => { if (!wide) toTop(PATH, !still); }; // on a phone the picture may have scrolled away
  if (!examples.data || !year.data) {
    const missing = examples.data ? year : examples;
    return <Screen path={PATH} tab={TAB}><Inside style={styles.waiting}><T kind={wide ? 'title' : 'phoneTitle'}>{TITLE}</T><Waiting failed={missing.failed} retry={missing.retry}/></Inside></Screen>;
  }
  return (
    <Screen path={PATH} tab={TAB}>
      <DayForecast path={PATH} days={examples.data.days} title={TITLE} lead="Every morning, for each hour of the next day. The day below is a made-up example." onDay={look}>
        {(day, hour, shown, compare) => (
          <Inside style={styles.below}>
            <View style={styles.lines}>
              {day.caution && <T>{day.caution}</T>}
              <T>The street is zero, so twice as high is twice as much electricity. One megawatt runs about {year.data!.home.coolers} window air conditioners. The windows and the people are only drawn.</T>
            </View>
            <View style={wide && styles.asks}>
              <Quiet label={shown.operator ? "Hide the grid operator's line" : 'Compare with the grid operator'} aria-expanded={shown.operator} onPress={() => { compare(); if (!shown.operator) toTop(PATH, !still); }}/>
              <Quiet label={table ? 'Hide the table' : 'All hours as a table'} aria-expanded={table} onPress={() => setTable(!table)}/>
            </View>
            {shown.operator && <T style={styles.lines}>The dashed line is the grid operator's forecast, which Gridcast starts from. It's made up too.</T>}
            {table && <Table title={`${day.title}: made-up numbers, in megawatts`} about={wide ? 'The narrow band, the darker yellow, should hold the real number half the time.' : undefined}
              columns={columns(wide, shown)} rows={day.hours} at={hour}/>}
          </Inside>
        )}
      </DayForecast>
      <Inside style={[styles.part, wide && styles.widePart]}>
        <View style={wide && styles.two}>
          <T kind={wide ? 'large' : 'phoneLarge'} role="heading" aria-level={2} style={wide && styles.half}>Why forecast it?</T>
          <T style={[styles.lines, wide && styles.answer]}>Power plants need a head start, so the state's grid operator decides today which ones run tomorrow. If its forecast is off, it may buy expensive power at short notice or start plants it doesn't need. Gridcast tests whether that forecast can be improved. In a test on 2026, its misses were {scores.data?.groups[0].verdict ?? 'smaller'} overall.</T>
        </View>
        <T kind={wide ? 'large' : 'phoneLarge'} role="heading" aria-level={2}>One day of Gridcast</T>
        <Stops label="One day of Gridcast" stops={DAY}/>
      </Inside>
      <Inside style={[styles.intro, wide && styles.two]}>
        <T kind={wide ? 'large' : 'phoneLarge'} role="heading" aria-level={2} style={wide && styles.half}>What moves the city's use</T>
        <T style={[styles.lines, wide && styles.answer]}>Above all the hour, the season and the weather. Choose a month and a kind of day. These numbers are real: averages of past weekdays.</T>
      </Inside>
      <YearCity path={PATH} key={known ? 'now' : 'written'} months={year.data.months} first={known ? new Date().getMonth() : 6}/>
      <Inside style={[styles.rest, wide && styles.pair]}>
        <View style={[styles.text, wide && styles.half]}>
          <T>{year.data.busiest}</T>
          <T>{year.data.night}</T>
        </View>
        <View style={[styles.text, wide && styles.half]}>
          <Quiet label={which ? 'Hide which days are averaged' : 'Which days are averaged?'} aria-expanded={which} onPress={() => setWhich(!which)}/>
          {which && <T>Hot days reached 90°F. Stormy days stayed below that and had at least half an inch of rain and no snow. Snowy days had at least a tenth of an inch of snow. All other days are normal ones. Weekends and federal holidays are left out, because the city uses less electricity then.</T>}
          <T kind="small">Electricity: <Out href="https://www.eia.gov/electricity/gridmonitor/" inline>U.S. Energy Information Administration</Out>, up to {year.data.until}. Weather: <Out href="https://www.weather.gov/okx/" inline>National Weather Service</Out>, Central Park.</T>
        </View>
      </Inside>
      <Inside style={[styles.part, styles.last]}>
        <T kind={wide ? 'large' : 'phoneLarge'} role="heading" aria-level={2}>Where it falls short</T>
        <View style={wide && styles.grid}>
          {limits(scores.data).map(([name, text], i) => (
            <View key={name} style={[styles.limit, wide && [styles.wideLimit, i % 2 === 0 && styles.leftLimit]]}><T kind={wide ? 'sign' : 'phoneSign'}>{name}</T><T>{text}</T></View>
          ))}
        </View>
        <View style={styles.links}>
          <Go href="/scores">How far off it was</Go>
          <Out href="https://github.com/asarkar17812/gridcast/blob/main/docs/load_model.md">Model notes</Out>
          <Out href="https://github.com/asarkar17812/gridcast">Code on GitHub</Out>
        </View>
      </Inside>
    </Screen>
  );
}

const styles = StyleSheet.create({
  waiting: { paddingTop: 8 },
  below: { paddingTop: 20, gap: 6 },
  lines: { maxWidth: 760, gap: 8 },
  asks: { flexDirection: 'row', flexWrap: 'wrap', columnGap: 34 },
  part: { paddingTop: 34, gap: 16 },
  widePart: { paddingTop: 56, gap: 26 },
  two: { flexDirection: 'row', gap: 72 },
  pair: { flexDirection: 'row', gap: 72 },
  half: { flex: 1 },
  answer: { flex: 2 },
  intro: { paddingTop: 40, paddingBottom: 22, gap: 10 },
  rest: { paddingTop: 26, gap: 34 },
  text: { gap: 10, maxWidth: 620 },
  last: { paddingTop: 48, paddingBottom: 48 },
  grid: { flexDirection: 'row', flexWrap: 'wrap', rowGap: 26 },
  limit: { gap: 4, marginBottom: 14 },
  wideLimit: { width: '50%', marginBottom: 0, paddingLeft: 36 },
  leftLimit: { paddingLeft: 0, paddingRight: 36 },
  links: { flexDirection: 'row', flexWrap: 'wrap', columnGap: 34 },
});
