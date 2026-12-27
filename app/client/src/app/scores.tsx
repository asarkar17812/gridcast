import { StyleSheet, View } from 'react-native';

import { type Daily as DailyData, type Scores as Data, useApi } from '../api';
import { page } from '../page';
import { Inside, Out, Screen, Section, T, Waiting } from '../parts/basics';
import { Daily } from '../parts/daily';
import { B, Post, Says, Sign } from '../parts/post';
import { Road } from '../parts/road';
import saved from '../saved.json';
import { COAL, useWide } from '../theme';

const TITLE = 'How far off is Gridcast?', TAB = TITLE;
export const generateMetadata = () => page('/scores', TAB, `In a test on 2026, Gridcast's misses were ${saved.scores.groups[0].verdict} than those of the grid operator's own forecast, but not clearly smaller in summer or in the busiest hours. The 2027 test is scored here day by day.`);

export default function Scores() {
  const wide = useWide();
  const { data, failed, retry } = useApi<Data>('scores'), daily = useApi<DailyData>('daily');
  const title = <T kind={wide ? 'title' : 'phoneTitle'}>{TITLE}</T>;
  if (!data) return <Screen path="/scores" tab={TAB}><Inside style={styles.top}>{title}<Waiting failed={failed} retry={retry}/></Inside></Screen>;
  const begun = !!daily.data?.so_far; // from the first score on, the year that runs stands on top
  const gain = data.groups[0].verdict.match(/\d+%/)?.[0];
  return (
    <Screen path="/scores" tab={TAB}>
      <Inside style={styles.top}>{title}</Inside>
      {begun && <Daily data={daily.data!}/>}
      <Inside style={styles.second}>
        <Section>The test on 2026</Section>
        <View style={wide ? styles.leads : styles.lines}>
          <T kind={wide ? 'lead' : 'body'} style={wide && styles.lead}>{data.summary} Both are about 2% of what the city uses.</T>
          <T style={wide && styles.key}>The red line is what happened, so closer is better. Numbers are average misses in megawatts, January to November. Brackets allow for chance.</T>
        </View>
      </Inside>
      <Road groups={data.groups}/>
      <Post title={`Before you quote ${gain ? `the ${gain}` : 'this'}`} signs={[
        <Sign key="timing"><Says><B>Part of the gain is timing:</B> Gridcast runs about two and a half hours after the operator's forecast, on newer data. Against a simple rule (that forecast, corrected for its recent misses), Gridcast's misses were only <B>{data.simple_rule.verdict}</B>.</Says></Sign>,
        <Sign key="band" band><Says>Gridcast's yellow band held the real number <B>{data.inside_90}% of the time</B> (aim: 90%), but only <B>{data.hottest.inside_90}% on the {data.hottest.days} days</B> expected to be busiest.</Says></Sign>,
        <Sign key="author">
          <Says><B>The 2026 test was run in December,</B> on days already past. Only the author can vouch that the model was finished before the test. The 2027 test is public.</Says>
          <Out href="https://github.com/asarkar17812/gridcast/blob/main/docs/load_model.md" color={COAL}>Model notes and limits</Out>
        </Sign>,
      ]}/>
      {!begun && daily.data && <View style={styles.soon}><Daily data={daily.data}/></View>}
    </Screen>
  );
}

const styles = StyleSheet.create({
  top: { paddingTop: 4, paddingBottom: 18, gap: 10 },
  soon: { paddingTop: 34, paddingBottom: 26 },
  second: { paddingTop: 8, paddingBottom: 22, gap: 10 },
  lines: { gap: 10, maxWidth: 600 },
  leads: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-start', gap: 48 },
  lead: { flex: 1.6, maxWidth: 660 },
  key: { flex: 1, maxWidth: 400 },
});
