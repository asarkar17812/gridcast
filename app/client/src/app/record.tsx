import { StyleSheet, View } from 'react-native';

import { type Saved, useApi } from '../api';
import { Out, Screen, T, Waiting } from '../parts/basics';
import { useColors, useRoom } from '../theme';

const TAB = 'Record | Gridcast';
export const generateMetadata = () => ({ title: TAB, description: 'Every forecast goes on record before its day begins.' });

export default function Record() {
  const colors = useColors();
  const room = useRoom(300);
  const { data, failed, retry } = useApi<Saved>('record');
  if (!data) return <Screen tab={TAB} title="Every forecast goes on record first"><Waiting failed={failed} retry={retry}/></Screen>;
  const { tomorrow } = data;
  return (
    <Screen tab={TAB} title={tomorrow.made ? "Tomorrow's forecast is on record" : "Tomorrow's forecast is not on record yet"}
      lead={tomorrow.made ? `For ${tomorrow.title}. Saved ${tomorrow.made}, New York time.` : `For ${tomorrow.title}. The daily run starts at 9:30 AM, New York time.`}>
      <View style={[styles.box, { backgroundColor: colors.panel, borderColor: colors.line }]}>
        <T kind="strong">{data.days} {data.days === 1 ? 'day' : 'days'} on record. {data.missed || 'None'} missed.</T>
        <View role="table" aria-label="Newest forecasts on record">
          <View role="row" style={[styles.row, { borderColor: colors.line }]}>
            <T role="columnheader" kind="small" soft style={styles.day}>Forecast for</T>
            <T role="columnheader" kind="small" soft style={styles.made}>Saved</T>
            {room && <T role="columnheader" kind="small" soft style={styles.print}>Fingerprint</T>}
          </View>
          {data.newest.map((entry) => (
            <View key={entry.day} role="row" style={[styles.row, { borderColor: colors.line }]}>
              <T role="rowheader" kind="smallStrong" style={styles.day}>{entry.title}</T>
              <T role="cell" kind="small" style={styles.made}>{entry.made}{entry.in_time ? '' : ', too late'}</T>
              {room && <T role="cell" kind="small" style={styles.print}>{entry.checksum.slice(0, 8)}</T>}
            </View>
          ))}
        </View>
      </View>
      <View style={styles.notes}>
        <T kind="heading">Why a record</T>
        <T>The forecasts stay private, but the fingerprint of each file is public before its day begins. A forecast shown later can be checked against it.</T>
        <T>{data.broken
          ? `Entry ${data.broken} does not fit the one before it. One of the two was changed.`
          : `Each entry also holds the fingerprint of the one before it, so a change would show. All ${data.entries} entries fit together.`}</T>
        <T>December 2026 is practice. The test runs over 2027, and its final score comes once, on or after March 1, 2028.</T>
        <Out href="https://github.com/asarkar17812/gridcast/blob/main/forecasts/README.md">Rules of the 2027 test</Out>
      </View>
    </Screen>
  );
}

const styles = StyleSheet.create({
  box: { borderWidth: 1, padding: 16, gap: 8 },
  row: { flexDirection: 'row', alignItems: 'center', gap: 10, paddingVertical: 9, borderBottomWidth: 1 },
  day: { flex: 1, minWidth: 0 },
  made: { flex: 1.3, minWidth: 0 },
  print: { flex: 1, minWidth: 0 },
  notes: { gap: 10, marginTop: 30, maxWidth: 680 },
});
