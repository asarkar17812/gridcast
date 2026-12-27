import { StyleSheet, View } from 'react-native';

import type { Hour } from '../api';
import { useColors } from '../theme';
import { T } from './basics';

export type Column = [name: string, value: (hour: Hour) => string, flex: number];

/** All hours of a day in numbers. The chosen one is marked. */
export function Table({ title, about, columns, hours, at }: { title: string; about?: string; columns: Column[]; hours: Hour[]; at: number }) {
  const colors = useColors();
  return (
    <View style={[styles.table, { backgroundColor: colors.panel }]}>
      <T kind="strong">{title}</T>
      {about && <T kind="small">{about}</T>}
      <View role="table" aria-label={title}>
        <View role="row" style={[styles.row, { borderColor: colors.ink }]}>
          {columns.map(([name, , flex], i) => <T key={name} role="columnheader" kind="smallStrong" style={[styles.cell, { flex }, i > 0 && styles.number]}>{name}</T>)}
        </View>
        {hours.map((hour, i) => (
          <View key={hour.name} role="row" style={[styles.row, { borderColor: colors.rule, backgroundColor: i === at ? colors.mark : 'transparent' }]}>
            {columns.map(([name, value, flex], j) => <T key={name} role={j ? 'cell' : 'rowheader'} kind={j ? 'small' : 'smallStrong'} style={[styles.cell, { flex }, j > 0 && styles.number]}>{value(hour)}</T>)}
          </View>
        ))}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  table: { padding: 14, gap: 8, marginTop: 8, maxWidth: 960 },
  row: { flexDirection: 'row', alignItems: 'center', gap: 6, paddingVertical: 6, borderBottomWidth: 1 },
  cell: { minWidth: 0 },
  number: { textAlign: 'right', fontVariant: ['tabular-nums'] },
});
