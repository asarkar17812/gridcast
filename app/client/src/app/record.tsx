import { StyleSheet, View } from 'react-native';

import { type Saved, useApi } from '../api';
import { Note, Out, Screen, T, Waiting } from '../parts/basics';
import { useColors, useRoom } from '../theme';

const TAB = 'Record | Gridcast';
export const generateMetadata = () => ({ title: TAB, description: 'Each forecast is saved before its day begins, so it can be checked later.' });
const TITLE = 'Each forecast is saved before its day begins';

export default function Record() {
  const colors = useColors();
  const room = useRoom(300);
  const { data, failed, retry } = useApi<Saved>('record');
  if (!data) return <Screen tab={TAB} title={TITLE}><Waiting failed={failed} retry={retry}/></Screen>;
  const { tomorrow } = data;
  return (
    <Screen tab={TAB} title={TITLE} lead="It can then be compared with what really happened, and a later change would show.">
      <View style={[styles.box, { backgroundColor: colors.panel, borderColor: colors.line }]}>
        <T kind="strong">{data.days} {data.days === 1 ? 'day' : 'days'} saved. {data.missed || 'None'} missed.</T>
        <T>{tomorrow.made
          ? `Tomorrow's forecast, for ${tomorrow.title}, is saved.`
          : `Tomorrow's forecast, for ${tomorrow.title}, is not saved yet. The daily run starts at 9:30 AM, New York time.`}</T>
        <View role="table" aria-label="Newest saved forecasts">
          <View role="row" style={[styles.row, { borderColor: colors.line }]}>
            <T role="columnheader" kind="small" soft style={styles.day}>Forecast for</T>
            <T role="columnheader" kind="small" soft style={styles.made}>Saved</T>
            {room && <T role="columnheader" kind="small" soft style={styles.print}>Check code</T>}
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
        <Note title="How the check works">
          <T>The forecasts stay private, because they contain the grid operator's data. A short code worked out from each file is public. If one digit of a forecast changes, its code no longer matches.</T>
          <T>{data.broken
            ? `Entry ${data.broken} does not fit the one before it. One of the two was changed.`
            : `Each entry also holds the code of the one before it, so a change to an old entry would show. All ${data.entries} entries fit together.`}</T>
          <T>The times are New York time, from the author's computer. GitHub keeps its own list of when each entry arrived.</T>
          <Out href="https://github.com/asarkar17812/gridcast/activity">GitHub's list of uploads</Out>
        </Note>
        <Note title="The test in 2027">
          <T>December 2026 is practice. The test runs over 2027, and its final score comes once, on or after March 1, 2028.</T>
          <Out href="https://github.com/asarkar17812/gridcast/blob/main/forecasts/README.md">Rules of the 2027 test</Out>
        </Note>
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
  notes: { gap: 30, marginTop: 30 },
});
