import { StyleSheet, View } from 'react-native';

import { type Scores as Data, useApi } from '../api';
import { Note, Out, Screen, T, Waiting } from '../parts/basics';
import { size, useColors, useWide } from '../theme';

const TAB = 'Accuracy | Gridcast';
const TITLE = 'How far off was it in 2026?';
export const generateMetadata = () => ({ title: TAB, description: 'How far off Gridcast was in 2026, next to the forecast of the grid operator.' });

function Bar({ name, value, most, color }: { name: string; value: number; most: number; color: string }) {
  return (
    <View style={styles.bar}>
      <T kind="small" style={styles.who}>{name}</T>
      <View style={styles.track}><View style={[styles.fill, { flex: value / most, backgroundColor: color }]}/><T kind="smallStrong">{value}</T></View>
    </View>
  );
}

export default function Scores() {
  const colors = useColors();
  const wide = useWide();
  const { data, failed, retry } = useApi<Data>('scores');
  if (!data) return <Screen tab={TAB} title={TITLE}><Waiting failed={failed} retry={retry}/></Screen>;
  const most = Math.max(...data.groups.flatMap((group) => [group.operator_mw, group.gridcast_mw]));
  return (
    <Screen tab={TAB} title={TITLE} lead={data.summary}>
      <View style={[styles.box, { backgroundColor: colors.panel, borderColor: colors.line }]}>
        <T kind="strong">Average miss in megawatts, January to November. Shorter is better.</T>
        {data.groups.map((group) => (
          <View key={group.name} style={[styles.group, wide && styles.wideGroup, { borderColor: colors.line }]}>
            <View style={wide && styles.names}>
              <T kind="strong">{group.name}</T>
              <T kind="small">{group.verdict}</T>
              <T kind="small" soft>Allowing for chance: {group.interval}</T>
            </View>
            <View style={wide ? styles.bars : styles.narrowBars}>
              <Bar name="Grid operator" value={group.operator_mw} most={most} color={colors.other}/>
              <Bar name="Gridcast" value={group.gridcast_mw} most={most} color={colors.ours}/>
            </View>
          </View>
        ))}
      </View>
      <View style={styles.notes}>
        <Note title="What to keep in mind">
          <T>On average, both forecasts miss by about 2% of what the city uses.</T>
          <T>Part of the gain is timing: Gridcast runs about two and a half hours after the operator's forecast, with newer data. A simple correction of that forecast also gets part of the gain. Compared with the corrected one, Gridcast was {data.simple_rule.verdict}.</T>
          <T>The light band should hold the real figure 9 times out of 10, or 90%. It did so {data.inside_90}% of the time, but only {data.hottest.inside_90}% on the {data.hottest.days} days expected to be busiest.</T>
          <T>The model was fixed before it was scored on 2026. That rests on the author's word, so a second test runs in public over 2027.</T>
          <Out href="https://github.com/asarkar17812/gridcast/blob/main/docs/load_model.md">Notes on the model and its limits</Out>
        </Note>
      </View>
    </Screen>
  );
}

const styles = StyleSheet.create({
  box: { borderWidth: 1, padding: 16 },
  group: { borderTopWidth: 1, marginTop: 14, paddingTop: 14, gap: 8 },
  wideGroup: { flexDirection: 'row', alignItems: 'center', gap: 32 },
  names: { width: 300 },
  bars: { flex: 1, gap: 4 },
  narrowBars: { gap: 4 },
  bar: { flexDirection: 'row', alignItems: 'center' },
  who: { width: size(104) },
  track: { flex: 1, flexDirection: 'row', alignItems: 'center', gap: 8, paddingRight: 34 },
  fill: { height: 18, borderTopRightRadius: 4, borderBottomRightRadius: 4 },
  notes: { marginTop: 30 },
});
