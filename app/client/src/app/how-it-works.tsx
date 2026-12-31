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
export const generateMetadata = () => page(PATH, TAB, 'Pick a month and the weather to see a forecast for a real day of 2026, made afterward, and what New York City used. Also how the forecast is made, step by step.',
  'preview-how.png', "A drawn corner shop called Gridcast. In its windows are the grid operator's forecast, a weather forecast, a calendar and an electricity meter. From its roof somebody lets a yellow band fly over tomorrow's houses.");

/** `official`: whether another model makes the forecasts now, with the one before it as its backup. */
const day = (official: boolean): [string, string][] => [
  ['About 7:30 AM', "New York's grid operator publishes its own forecast for the next day."],
  official ? ['By about 11 AM', "After small corrections, the result is on the Live page. If it doesn't come in time, an earlier model steps in as the backup."]
    : ['By about 10 AM', "Three models build on that forecast, using weather and solar forecasts, the calendar, the latest electricity use and the operator's recent misses. Their average is Gridcast's forecast, shown on the Live page."],
  ['Before midnight', "The forecast and its check code are public, so anyone can see later whether it was changed. The Record page shows them day by day."],
  ['After the forecast day', 'The real numbers come in. The days of 2027 are scored, usually the next morning.'],
];

/** What it can't do, each with the number that shows it. */
const limits = (scores: Scores | undefined, official: boolean): [string, string][] => {
  const band = scores && ` On the ${scores.hottest.days} days expected to be busiest, its yellow band held the real number ${scores.hottest.inside_90}% of the time. It aims for 90%.`, later = 'Part of its lead over the operator comes from running about two and a half hours later, with more information.', begins = 'In forecasts for 2026, made afterward,';
  if (scores && official) {
    const [, other, summer] = scores.groups;
    return [
      ['New days', "Its forecasts for 2026 were made afterward, and the same days helped to choose how it works. So expect it to do less well on new days. The 2027 test will show how it does."],
      ['Hot days', `${begins} it missed by ${summer.gridcast_mw} megawatts on average in summer and by ${other.gridcast_mw} in the other months. In the busiest hours it wasn't clearly better than the operator.${band}`],
      ['Thunderstorms', 'When a thunderstorm breaks the heat, the city uses less than the forecast expects.'],
      ['A later start', `${later} The simple rule runs at the same time as Gridcast. ${begins} Gridcast's misses were ${scores.simple_rule.verdict} than the rule's.`],
    ];
  }
  return [
    ['Hot days', `In 2026 Gridcast wasn't clearly better than the operator in summer or in the busiest hours.${band ?? ''}`],
    ['Thunderstorms', 'When a thunderstorm breaks the heat, the city uses less than both forecasts expect. That accounted for about a tenth of Gridcast\'s misses in summer 2026.'],
    ['A later start', `${later}${scores ? ` Against the simple rule, made at the same time, its misses were only ${scores.simple_rule.verdict}.` : ''}`],
  ];
};

export default function HowItWorks() {
  const wide = useWide();
  const real = useApi<Real>('real'), year = useApi<Year>('year'), scores = useApi<Scores>('scores');
  if (!real.data || !year.data) {
    const missing = real.data ? year : real;
    return <Screen path={PATH} tab={TAB}><Inside style={styles.waiting}><T kind={wide ? 'title' : 'phoneTitle'}>{TITLE}</T><Waiting failed={missing.failed} retry={missing.retry}/></Inside></Screen>;
  }
  const falls = limits(scores.data, real.data.official);
  return (
    <Screen path={PATH} tab={TAB}>
      <Explore path={PATH} title={TITLE} year={year.data} real={real.data}/>
      <Inside style={[styles.part, wide && styles.widePart]}>
        <View style={styles.head}>
          <Section>How a forecast is made</Section>
          <View style={wide ? styles.two : styles.head}>
            <T style={[styles.lines, wide && styles.half]}>{real.data.official ? "Gridcast combines the grid operator's forecast with the city's past electricity use and the weather. It learns from past days where the operator tends to miss, and shows" : "Gridcast starts from the grid operator's forecast, learns from past days where that forecast tends to miss, corrects each hour and shows"} the likely range, which aims to hold the real number 90% of the time.</T>
            {real.data.official && <T style={[styles.lines, wide && styles.half]}>It averages three forecasts made in different ways. Two correct the operator's forecast. The third builds on the city's own past use, the weather and days off.</T>}
          </View>
        </View>
        <Stops label="One day of Gridcast" stops={day(real.data.official)}/>
      </Inside>
      <Inside style={[styles.part, wide && styles.widePart]}>
        <Section>Where it falls short</Section>
        <View style={wide && (falls.length > 3 ? styles.four : styles.three)}>
          {falls.map(([name, text]) => (
            <View key={name} style={[styles.limit, wide && (falls.length > 3 ? styles.pair : styles.half)]}><T kind={wide ? 'sign' : 'phoneSign'}>{name}</T><T style={styles.lines}>{text}</T></View>
          ))}
        </View>
        <View style={styles.kinds}><T kind="strong">Average miss by kind of hour, January to November 2026</T><T kind="small">Gridcast's misses{real.data.official && ' in forecasts made afterward'}, compared with the grid operator's. The range in parentheses allows for chance{real.data.official && ', but not for the model having been chosen on these same days'}. {scores.data && `From top to bottom, the simple rule, made at the same time as Gridcast, missed by ${scores.data.groups.map(({ simple_mw }) => simple_mw).join(', ').replace(/, (\d+)$/, ' and $1')}\u00a0megawatts. `}<T kind="smallStrong">Closer to the red&nbsp;line is&nbsp;better.</T></T></View>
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
  two: { flexDirection: 'row', gap: 72 },
  half: { flex: 1 },
  kinds: { paddingBottom: 12, gap: 8, maxWidth: 600 },
  last: { paddingTop: 14, paddingBottom: 10 },
  three: { flexDirection: 'row', gap: 44 },
  four: { flexDirection: 'row', flexWrap: 'wrap', columnGap: 72, rowGap: 14 },
  pair: { width: '44%', flexGrow: 1 },
  limit: { gap: 8, marginBottom: 14 },
  links: { flexDirection: 'row', flexWrap: 'wrap', columnGap: 34 },
});
