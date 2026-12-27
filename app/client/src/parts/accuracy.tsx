// How far off Gridcast and the grid operator were: in the test on 2026, and from January 2027 on day by day.
import { StyleSheet, View } from 'react-native';

import { type Daily as DailyData, type Scores, useApi } from '../api';
import { COAL, useWide } from '../theme';
import { Inside, Out, Sub, T } from './basics';
import { Daily } from './daily';
import { Monthly } from './monthly';
import { B, Post, Says, Sign } from './post';
import { Road } from './road';

export function Accuracy({ scores: { summary, groups, months, simple_rule, inside_90, hottest } }: { scores: Scores }) {
  const wide = useWide(), daily = useApi<DailyData>('daily');
  const begun = !!daily.data?.so_far; // from the first score on, the year that runs stands on top
  const gain = groups[0].verdict.match(/\d+%/)?.[0];
  return (
    <>
      <Inside style={styles.top}><T kind="strong">These are results of the private forecast, not of the street above.</T></Inside>
      {begun && <Daily data={daily.data!}/>}
      <Inside style={styles.test}>
        <Sub>The test on 2026</Sub>
        <View style={wide ? styles.leads : styles.lines}>
          <T kind={wide ? 'lead' : 'body'} style={wide && styles.half}>{summary} Both are about 2% of what the city uses.</T>
          <T style={wide && styles.half}>The operator's forecast is fixed about two hours earlier, with less information. <T kind="strong">Against a simple rule that corrects it at the same time as Gridcast, Gridcast's misses were only {simple_rule.verdict}.</T></T>
        </View>
      </Inside>
      <Monthly months={months}/>
      <Inside style={styles.kinds}><T kind="strong">Average miss by kind of hour</T><T kind="small"><T kind="smallStrong">Lower is better.</T> The words compare Gridcast's misses with the grid operator's. Brackets allow for chance.</T></Inside>
      <Road groups={groups}/>
      {!begun && daily.data && <View style={styles.soon}><Daily data={daily.data}/></View>}
      <Post title={`Before you quote ${gain ? `the ${gain}` : 'this'}`} signs={[
        <Sign key="band" band><Says>Gridcast's yellow band should hold the real number 90% of the time. <B>The closer to 90%, the better:</B> it held <B>{inside_90}%</B>, but only <B>{hottest.inside_90}% on the {hottest.days} days</B> expected to be busiest.</Says></Sign>,
        <Sign key="author">
          <Says><B>The 2026 test was run in December,</B> on days already past. Only the author can vouch that the model was finished before the test. The 2027 test is public.</Says>
          <Out href="https://github.com/asarkar17812/gridcast/blob/main/docs/load_model.md" color={COAL}>Model notes and limits</Out>
        </Sign>,
      ]}/>
    </>
  );
}

const styles = StyleSheet.create({
  top: { paddingBottom: 16 },
  test: { paddingBottom: 22, gap: 8 },
  lines: { gap: 10, maxWidth: 600 },
  leads: { flexDirection: 'row', alignItems: 'baseline', gap: 72 },
  half: { flex: 1 },
  kinds: { paddingTop: 14, paddingBottom: 12 },
  soon: { paddingTop: 34 },
});
