import { StyleSheet, View } from 'react-native';

import { type Real, type Scores, useApi, type Year } from '../api';
import { page } from '../page';
import { Go, Inside, Out, Screen, Section, T, Waiting } from '../parts/basics';
import { Stops } from '../parts/line';
import { Road } from '../parts/road';
import { Technical } from '../parts/technical';
import { Explore } from '../street/explore';
import { useWide } from '../theme';

const PATH = '/how-it-works';
const TITLE = 'How Gridcast works';
const TAB = 'How Gridcast works, and where it falls short';
export const generateMetadata = () => page(PATH, TAB, 'Every morning, Gridcast forecasts how much electricity New York City will use in each hour of the next day. What moves the city\'s use through the year, how the forecast is made, and where it falls short.');

const DAY: [string, string][] = [
  ['About 7:30 AM', "New York's grid operator publishes its own forecast for the next day."],
  ['By about 10 AM', "Three models build on that forecast, using weather and solar forecasts, the calendar, the latest electricity use and the operator's recent misses. Their average is Gridcast's forecast, shown on the Live page."],
  ['Before midnight', "The forecast and its check code are public, so anyone can see later whether it was changed. The Record page has them all."],
  ['After the forecast day', 'The real numbers come in. Starting in 2027, each day gets a score.'],
];

/** What it can't do, each with the number that shows it. */
const limits = (scores?: Scores): [string, string][] => [
  ['Hot days', `In 2026 Gridcast wasn't clearly better than the operator in summer or in the busiest hours.${scores ? ` On the ${scores.hottest.days} days expected to be busiest, its yellow band held the real number ${scores.hottest.inside_90}% of the time. It aims for 90%.` : ''}`],
  ['Thunderstorms', "When a thunderstorm breaks the heat, the city uses less than both forecasts expect. That accounted for about a tenth of Gridcast's misses in summer 2026."],
  ['A later start', `Part of its lead over the operator comes from running about two and a half hours later, with more information.${scores ? ` Against the simple rule, made at the same time, its misses were only ${scores.simple_rule.verdict}.` : ''}`],
  ['Not shown here', "The hourly forecasts of the grid operator and the simple rule. This page only says how far off they were on average."],
];

export default function HowItWorks() {
  const wide = useWide();
  const real = useApi<Real>('real'), year = useApi<Year>('year'), scores = useApi<Scores>('scores');
  if (!real.data || !year.data) {
    const missing = real.data ? year : real;
    return <Screen path={PATH} tab={TAB}><Inside style={styles.waiting}><T kind={wide ? 'title' : 'phoneTitle'}>{TITLE}</T><Waiting failed={missing.failed} retry={missing.retry}/></Inside></Screen>;
  }
  return (
    <Screen path={PATH} tab={TAB}>
      <Explore path={PATH} title={TITLE} year={year.data} real={real.data}/>
      <Inside style={[styles.part, wide && styles.widePart]}>
        <View style={[styles.head, wide && styles.two]}>
          <View style={wide && styles.half}><Section>How a forecast is made</Section></View>
          <T style={[styles.lines, wide && styles.half]}>Gridcast starts from the grid operator's forecast, learns from past days where that forecast tends to miss, corrects each hour and shows the likely range, which aims to hold the real number 90% of the time.</T>
        </View>
        <Stops label="One day of Gridcast" stops={DAY}/>
      </Inside>
      <Inside style={[styles.part, wide && styles.widePart]}>
        <Section>Where it falls short</Section>
        <View style={wide && styles.grid}>
          {limits(scores.data).map(([name, text], i) => (
            <View key={name} style={[styles.limit, wide && [styles.wideLimit, i % 2 === 0 && styles.leftLimit]]}><T kind={wide ? 'sign' : 'phoneSign'}>{name}</T><T style={styles.lines}>{text}</T></View>
          ))}
        </View>
        <View style={styles.kinds}><T kind="strong">Average miss by kind of hour, January to November 2026</T><T kind="small">Gridcast's misses compared with the grid operator's, with the likely range in parentheses. <T kind="smallStrong">Closer to the red line is better.</T></T></View>
      </Inside>
      {scores.data && <Road groups={scores.data.groups}/>}
      <Inside style={styles.last}>
        <View style={styles.links}>
          <Go href="/#accuracy">How far off is Gridcast?</Go>
          <Out href="https://github.com/asarkar17812/gridcast">Code on GitHub</Out>
        </View>
      </Inside>
      <Technical path={PATH}/>
    </Screen>
  );
}

const styles = StyleSheet.create({
  waiting: { paddingTop: 8 },
  lines: { maxWidth: 600 },
  part: { paddingTop: 44, gap: 18 },
  widePart: { paddingTop: 60, gap: 28 },
  head: { gap: 10 },
  two: { flexDirection: 'row', alignItems: 'baseline', gap: 72 },
  half: { flex: 1 },
  kinds: { paddingBottom: 12, gap: 8, maxWidth: 600 },
  last: { paddingTop: 14, paddingBottom: 10 },
  grid: { flexDirection: 'row', flexWrap: 'wrap', rowGap: 26 },
  limit: { gap: 8, marginBottom: 14 },
  wideLimit: { width: '50%', marginBottom: 0, paddingLeft: 36 },
  leftLimit: { paddingLeft: 0, paddingRight: 36 },
  links: { flexDirection: 'row', flexWrap: 'wrap', columnGap: 34 },
});
