import { StyleSheet, View } from 'react-native';

import { type Scores as Data, useApi } from '../api';
import { Out, Screen, T, Waiting } from '../parts/basics';
import { size, useColors, useWide } from '../theme';

const TAB = 'Scores | Gridcast';
export const generateMetadata = () => ({ title: TAB, description: 'How far Gridcast missed in 2026, next to the grid operator.' });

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
  if (!data) return <Screen tab={TAB} title="How good is it?"><Waiting failed={failed} retry={retry}/></Screen>;
  const most = Math.max(...data.groups.flatMap((group) => [group.operator_mw, group.gridcast_mw]));
  const [all, , summer] = data.groups;
  return (
    <Screen tab={TAB} title={`${all.verdict} than the grid operator`} lead={`In summer: ${summer.verdict.toLowerCase()}. The model was frozen, then scored once on January to November 2026.`}>
      <View style={[styles.box, { backgroundColor: colors.panel, borderColor: colors.line }]}>
        <T kind="strong">Average miss in megawatts. Shorter is better.</T>
        {data.groups.map((group) => (
          <View key={group.name} style={[styles.group, wide && styles.wideGroup, { borderColor: colors.line }]}>
            <View style={wide && styles.names}>
              <T kind="strong">{group.name}</T>
              <T kind="small">{group.verdict}</T>
              <T kind="small" soft>95% interval: {group.interval}</T>
            </View>
            <View style={wide ? styles.bars : styles.narrowBars}>
              <Bar name="Grid operator" value={group.operator_mw} most={most} color={colors.other}/>
              <Bar name="Gridcast" value={group.gridcast_mw} most={most} color={colors.ours}/>
            </View>
          </View>
        ))}
      </View>
      <View style={styles.notes}>
        <T kind="heading">What to keep in mind</T>
        <T>Gridcast runs about two and a half hours after the operator, with slightly newer data. Against a simple fix of the operator's forecast it was {data.simple_rule.verdict}.</T>
        <T>Its 90% ranges held the real figure {data.inside_90}% of the time, but only {data.hottest.inside_90}% on the {data.hottest.days} days expected to be busiest.</T>
        <Out href="https://github.com/asarkar17812/gridcast/blob/main/docs/load_model.md">Notes on the model and its limits</Out>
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
  notes: { gap: 10, marginTop: 30, maxWidth: 680 },
});
