// How far off Gridcast's forecast is: in the test on 2026, and from January 2027 on day by day.
import { StyleSheet, View } from 'react-native';

import { type Daily as DailyData, type Scores, useApi } from '../api';
import { face } from '../fonts';
import { useWide } from '../theme';
import { Go, Inside, Sub, T } from './basics';
import { Backups, Daily } from './daily';
import { Misses } from './misses';
import { Monthly } from './monthly';

export function Accuracy({ scores }: { scores: Scores }) {
  const wide = useWide(), daily = useApi<DailyData>('daily');
  const begun = !!daily.data?.days.some(({ gridcast }) => gridcast !== null); // from the first score on, the 2027 test stands on top
  return (
    <>
      {begun && <Daily data={daily.data!}/>}
      <Inside style={styles.all}>
        {begun && <Sub>The 2026 test, on past days</Sub>}
        <T kind={wide ? 'lead' : 'body'} style={styles.lead}>{scores.summary} <T kind={wide ? 'lead' : 'body'} style={face('bold')}>Lower is better.</T></T>
        <Backups when={scores.official}><Misses scores={scores} brief={begun}/></Backups>
        <View style={wide ? styles.leads : styles.lines}>
          <T style={wide && styles.half}>On the {scores.hottest.days} days of 2026 expected to be busiest, {scores.official ? "the backup's" : 'the'} yellow band held the real number {scores.hottest.inside_90}% of the time. It aims for 90%.</T>
          <View style={wide && styles.half}>
            <T>The test was run in December 2026, on days already past, and you only have the author's word that the model was finished beforehand. The 2027 test is public.</T>
            <Go href="/how-it-works#technical">How it was tested, in detail</Go>
          </View>
        </View>
      </Inside>
      <Backups when={scores.official}><Monthly months={scores.months}/></Backups>
      {!begun && daily.data && <Daily data={daily.data}/>}
    </>
  );
}

const styles = StyleSheet.create({
  all: { gap: 14, paddingBottom: 18 },
  lead: { maxWidth: 700 },
  lines: { gap: 6, maxWidth: 600 },
  leads: { flexDirection: 'row', gap: 72 },
  half: { flex: 1 },
});
