import { useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { type Examples, type Saved, type Scores, useApi } from '../api';
import { page } from '../page';
import { Go, Inside, Quiet, Screen, T, toTop, Waiting } from '../parts/basics';
import { Road } from '../parts/road';
import { type Column, Table } from '../parts/table';
import { DayForecast } from '../street/day';
import { useStill } from '../street/moment';
import { mw } from '../street/picture';
import type { Shown } from '../street/scene';
import { useWide } from '../theme';

const TITLE = "New York City's electricity use, one day ahead";
const TAB = `Gridcast: ${TITLE}`;
export const generateMetadata = () => page('/', TAB, 'Every morning, Gridcast forecasts how much electricity New York City will use in each hour of the next day. The days shown here are made-up examples.');

const columns = (wide: boolean, shown: Shown): Column[] => [
  ['Hour', (hour) => hour.name, 1],
  ['Forecast', (hour) => mw(hour.q50), 1],
  ...(wide ? [['Narrow band', (hour) => `${mw(hour.q25)} to ${mw(hour.q75)}`, 1.8] satisfies Column] : []),
  ['Band', (hour) => `${mw(hour.q05)} to ${mw(hour.q95)}`, 1.8],
  ...(wide ? [['Grid operator', (hour) => mw(hour.baseline!), 1.2] satisfies Column] : []),
  ...(shown.outcome ? [['Happened', (hour) => mw(hour.outcome!), 1.3] satisfies Column] : []),
];

export default function Forecast() {
  const wide = useWide();
  const examples = useApi<Examples>('examples');
  const record = useApi<Saved>('record');
  const scores = useApi<Scores>('scores');
  const still = useStill();
  const [table, setTable] = useState(false);
  const look = () => { if (!wide) toTop('/', !still); }; // on a phone the picture may have scrolled away
  if (!examples.data) return <Screen path="/" tab={TAB}><Inside><T kind="title">{TITLE}</T><Waiting failed={examples.failed} retry={examples.retry}/></Inside></Screen>;
  return (
    <Screen path="/" tab={TAB}>
      <DayForecast days={examples.data.days} title={TITLE} lead={wide ? 'Gridcast forecasts it every morning, hour by hour. In a test on 2026, it missed by about 2% on average.' : 'Gridcast was off by about 2% in a 2026 test.'} onDay={look}>
        {(day, hour, shown, compare) => (
          <Inside style={styles.below}>
            <View style={styles.lines}>
              {day.caution && <T>{day.caution}</T>}
              <T>The street is zero, so twice as high is twice as much electricity. The windows and the people are only drawn. One megawatt runs roughly 1,000 to 3,000 window air conditioners.</T>
            </View>
            <View style={wide && styles.asks}>
              <Quiet label={shown.operator ? "Hide the grid operator's line" : 'Compare with the grid operator'} aria-expanded={shown.operator} onPress={() => { compare(); if (!shown.operator) toTop('/', !still); }}/>
              <Quiet label={table ? 'Hide the table' : 'All hours as a table'} aria-expanded={table} onPress={() => setTable(!table)}/>
            </View>
            {shown.operator && <T style={styles.lines}>The dashed line is the grid operator's forecast, which Gridcast starts from. It's made up too.</T>}
            {table && <Table title={`${day.title}: made-up numbers, in megawatts`} about={wide ? 'The narrow band, the darker yellow, should hold the real number half the time.' : undefined}
              columns={columns(wide, shown)} hours={day.hours} at={hour}/>}
          </Inside>
        )}
      </DayForecast>
      <Inside style={[styles.rest, wide && styles.two]}>
        <View style={[styles.text, wide && styles.half]}>
          <T kind={wide ? 'large' : 'phoneLarge'}>{record.data?.last ?? 'A real forecast is saved every morning.'}</T>
          <Go href="/record">See the record</Go>
        </View>
        <View style={[styles.text, wide && styles.half]}>
          <T kind="heading">Why bother?</T>
          <T>Power plants need a head start, so the state's grid operator decides today which ones run tomorrow. If its forecast is off, it may buy expensive power at short notice or start plants it doesn't need.</T>
          <T>Gridcast starts from that forecast and adjusts it for the weather, recent electricity use and past misses. In 2026 that didn't help in summer, or in the busiest hours.</T>
        </View>
      </Inside>
      {scores.data && (
        <>
          <Inside style={styles.miss}>
            <T kind="heading">Average miss in 2026, in megawatts</T>
            <T>The red line is what happened, so closer is better. Brackets allow for chance.</T>
          </Inside>
          <Road groups={scores.data.groups.slice(0, 1)}/>
        </>
      )}
      <Inside style={styles.end}>
        <Go href="/scores">How far off was it?</Go>
        <T kind="small" style={styles.lines}>NYISO, the grid operator, has no part in Gridcast and doesn't use it.</T>
      </Inside>
    </Screen>
  );
}

const styles = StyleSheet.create({
  below: { paddingTop: 20, gap: 6 },
  lines: { maxWidth: 760, gap: 8 },
  asks: { flexDirection: 'row', flexWrap: 'wrap', columnGap: 34 },
  rest: { paddingTop: 34, paddingBottom: 34, gap: 34 },
  two: { flexDirection: 'row', gap: 72 },
  half: { flex: 1 },
  text: { gap: 10, maxWidth: 620 },
  miss: { paddingBottom: 12, gap: 6 },
  end: { paddingTop: 12, paddingBottom: 44, gap: 8 },
});
