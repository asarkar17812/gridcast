import { StyleSheet, View } from 'react-native';

import { type Examples, type Scores, useApi, type Year } from '../api';
import { page } from '../page';
import { Go, Inside, Out, Screen, Section, T, toTop, Waiting } from '../parts/basics';
import { Stops } from '../parts/line';
import { Road } from '../parts/road';
import { Technical } from '../parts/technical';
import { Explore } from '../street/explore';
import { useStill } from '../street/moment';
import { useWide } from '../theme';

const PATH = '/how-it-works';
const TITLE = 'How Gridcast works';
const TAB = 'How Gridcast works, and where it falls short';
export const generateMetadata = () => page(PATH, TAB, 'Every morning, Gridcast forecasts how much electricity New York City will use in each hour of the next day. What moves the city\'s use through the year, how the forecast is made, and where it falls short.');

const DAY: [string, string][] = [
  ['About 7:30 AM', "New York's grid operator publishes its own forecast for the next day."],
  ['By about 10 AM', "Three models correct that forecast, using weather and solar forecasts, the calendar, the latest electricity use and the operator's recent misses. Their average is Gridcast's forecast, which then appears on the Live page."],
  ['Before midnight', "The forecast and its check code are public, so anyone can see later whether it was changed. The Record page shows the newest ones."],
  ['After the forecast day', 'The real numbers are out, and the day gets its score.'],
];

/** What it can't do, each with the number that shows it. */
const limits = (scores?: Scores): [string, string][] => [
  ['Hot days', `In 2026 it was not clearly better than the operator's forecast in summer or in the busiest hours.${scores ? ` On the ${scores.hottest.days} days expected to be busiest, its yellow band held the real number ${scores.hottest.inside_90}% of the time, not 90%.` : ''}`],
  ['Storms', "When a thunderstorm ends a hot day early, the city uses less than both forecasts expect. That was about a tenth of Gridcast's misses in summer 2026."],
  ['A later start', `Part of the gain comes from running about two and a half hours later, with more information.${scores ? ` Against a simple rule (the operator's forecast, corrected for its recent misses), Gridcast's misses were only ${scores.simple_rule.verdict}.` : ''}`],
  ['Not shown here', "The operator's own hourly forecast, because its website gives no license to republish it. This site only shows how far off it was."],
];

export default function HowItWorks() {
  const wide = useWide(), still = useStill();
  const examples = useApi<Examples>('examples'), year = useApi<Year>('year'), scores = useApi<Scores>('scores');
  const look = (always = false) => { if (always || !wide) toTop(PATH, still ? 'fade' : 'glide'); }; // on a phone the picture may have scrolled away
  if (!examples.data || !year.data) {
    const missing = examples.data ? year : examples;
    return <Screen path={PATH} tab={TAB}><Inside style={styles.waiting}><T kind={wide ? 'title' : 'phoneTitle'}>{TITLE}</T><Waiting failed={missing.failed} retry={missing.retry}/></Inside></Screen>;
  }
  return (
    <Screen path={PATH} tab={TAB}>
      <Explore path={PATH} title={TITLE} year={year.data} days={examples.data.days} look={look}/>
      <Inside style={[styles.part, wide && styles.widePart]}>
        <View style={[styles.head, wide && styles.two]}>
          <View style={wide && styles.half}><Section>From past days to tomorrow</Section></View>
          <T style={[styles.lines, wide && styles.half]}>From past days, Gridcast learns how the hour, season and weather move the city's use. It then forecasts each hour of tomorrow, and how far off it could be.</T>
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
        <View style={styles.kinds}><T kind="strong">Average miss by kind of hour, January to November 2026</T><T kind="small"><T kind="smallStrong">Closer to the red line is better.</T> The words say how Gridcast's misses compare with the grid operator's. The brackets give the likely range.</T></View>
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
  kinds: { paddingBottom: 12, gap: 2 },
  last: { paddingTop: 14, paddingBottom: 10 },
  grid: { flexDirection: 'row', flexWrap: 'wrap', rowGap: 26 },
  limit: { gap: 8, marginBottom: 14 },
  wideLimit: { width: '50%', marginBottom: 0, paddingLeft: 36 },
  leftLimit: { paddingLeft: 0, paddingRight: 36 },
  links: { flexDirection: 'row', flexWrap: 'wrap', columnGap: 34 },
});
