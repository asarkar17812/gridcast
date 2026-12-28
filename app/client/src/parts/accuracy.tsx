// How far off Gridcast's forecast is: in the test on 2026, and from January 2027 on day by day.
import { StyleSheet, View } from 'react-native';

import { type Daily as DailyData, type Scores, useApi } from '../api';
import { useWide } from '../theme';
import { Go, Inside, T } from './basics';
import { Daily } from './daily';
import { Misses } from './misses';
import { Monthly } from './monthly';

export function Accuracy({ scores }: { scores: Scores }) {
  const wide = useWide(), daily = useApi<DailyData>('daily');
  const begun = !!daily.data?.so_far; // from the first score on, the year that runs stands on top
  return (
    <>
      {begun && <Daily data={daily.data!}/>}
      <Inside style={styles.all}>
        <T kind={wide ? 'lead' : 'body'} style={styles.lead}>{scores.summary}</T>
        <T kind="strong">Lower is better.</T>
        <Misses scores={scores}/>
        <View style={wide ? styles.leads : styles.lines}>
          <T style={wide && styles.half}>On the {scores.hottest.days} days expected to be busiest, the yellow band held the real number {scores.hottest.inside_90}% of the time, not 90%. The test was run in December 2026, on days already past. Only the author can vouch that the model was finished before it. The 2027 test is public.</T>
          <View style={wide && styles.half}><Go href="/how-it-works#technical">How it was tested, in detail</Go></View>
        </View>
      </Inside>
      <Monthly months={scores.months}/>
      {!begun && daily.data && <Daily data={daily.data}/>}
    </>
  );
}

const styles = StyleSheet.create({
  all: { gap: 14, paddingBottom: 18 },
  lead: { maxWidth: 860 },
  lines: { gap: 6, maxWidth: 600 },
  leads: { flexDirection: 'row', alignItems: 'baseline', gap: 72 },
  half: { flex: 1 },
});
