// How far off Gridcast's forecast is: in the test on 2026, and from January 2027 on day by day.
import { StyleSheet, View } from 'react-native';

import { type Daily as DailyData, type Scores, useApi } from '../api';
import { face } from '../fonts';
import { useWide } from '../theme';
import { Go, Inside, Sub, T, Waiting } from './basics';
import { Daily } from './daily';
import { Misses } from './misses';
import { Monthly } from './monthly';

export function Accuracy({ scores }: { scores: Scores }) {
  const wide = useWide(), daily = useApi<DailyData>('daily');
  const [limit, backup] = scores.limits;
  const begun = !!daily.data?.days.some(({ gridcast }) => gridcast !== null); // from the first score on, the 2027 test stands on top
  return (
    <>
      {begun && <Daily data={daily.data!}/>}
      <Inside style={styles.all}>
        {(begun || scores.official) && <Sub>{scores.official ? 'Forecasts for 2026, made afterward' : 'The 2026 test, on past days'}</Sub>}
        <T kind={wide ? 'lead' : 'body'} style={styles.lead}>{scores.summary} <T kind={wide ? 'lead' : 'body'} style={face('bold')}>Lower&nbsp;is&nbsp;better.</T></T>
        <Misses scores={scores} brief={begun}/>
        <View style={wide ? styles.leads : styles.lines}>
          <View style={[styles.lines, wide && styles.half]}>
            <T>On the {scores.hottest.days} days of 2026 expected to be busiest, the yellow band held the real number {scores.hottest.inside_90}% of the time. It aims for 90%.</T>
            {backup && <T>{limit}</T>}
          </View>
          <View style={[styles.lines, wide && styles.half]}>
            <T>{backup ?? limit}</T>
            <Go href="/how-it-works#technical">More for technical readers</Go>
          </View>
        </View>
      </Inside>
      <Monthly months={scores.months}/>
      {!begun && daily.data && <Daily data={daily.data}/>}
      {!daily.data && <Inside style={styles.lines}><Sub>The 2027 test, day by day</Sub><Waiting failed={daily.failed} retry={daily.retry}/></Inside>}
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
