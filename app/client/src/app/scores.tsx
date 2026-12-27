import { StyleSheet, View } from 'react-native';

import { type Scores as Data, useApi } from '../api';
import { page } from '../page';
import { Inside, Out, Screen, T, Waiting } from '../parts/basics';
import { B, Post, Says, Sign } from '../parts/post';
import { Road } from '../parts/road';
import { COAL, useWide } from '../theme';

const TAB = 'Accuracy | Gridcast';
const TITLE = 'How far off was it in 2026?';
export const generateMetadata = () => page('/scores', TAB, 'How far off Gridcast was in 2026, next to the grid operator\'s forecast.');

export default function Scores() {
  const wide = useWide();
  const { data, failed, retry } = useApi<Data>('scores');
  const title = <T kind={wide ? 'title' : 'phoneTitle'}>{TITLE}</T>;
  if (!data) return <Screen tab={TAB}><Inside style={styles.top}>{title}<Waiting failed={failed} retry={retry}/></Inside></Screen>;
  const gain = data.groups[0].verdict.match(/\d+%/)?.[0];
  return (
    <Screen tab={TAB}>
      <Inside style={styles.top}>
        {title}
        <View style={wide ? styles.leads : styles.lines}>
          <T kind={wide ? 'lead' : 'body'} style={wide && styles.lead}>{data.summary} Both are about 2% of what the city uses.</T>
          <T style={wide && styles.key}>The red line is what happened. Each forecast stands as far from it as its average miss, January to November, in megawatts. Brackets allow for chance.</T>
        </View>
      </Inside>
      <Road groups={data.groups}/>
      <Post title={`Before you quote ${gain ? `the ${gain}` : 'this'}`} signs={[
        <Sign key="timing"><Says><B>Part of the gain is timing:</B> Gridcast ran about two and a half hours after the operator's forecast. Against a simple fix of that forecast, its misses were only <B>{data.simple_rule.verdict}</B>.</Says></Sign>,
        <Sign key="band" band><Says>The yellow band in the chart held the real number <B>{data.inside_90}% of the time</B> (aim: 90%), but only <B>{data.hottest.inside_90}% on the {data.hottest.days} days</B> expected to be busiest.</Says></Sign>,
        <Sign key="author">
          <Says><B>Only the author can vouch</B> that the model was fixed beforehand. The 2027 test is public.</Says>
          <Out href="https://github.com/asarkar17812/gridcast/blob/main/docs/load_model.md" color={COAL}>Model notes and limits</Out>
        </Sign>,
      ]}/>
    </Screen>
  );
}

const styles = StyleSheet.create({
  top: { paddingTop: 4, paddingBottom: 22, gap: 10 },
  lines: { gap: 10, maxWidth: 680 },
  leads: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-end', gap: 48 },
  lead: { flex: 1, maxWidth: 720 },
  key: { width: 400 },
});
