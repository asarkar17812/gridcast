import { useState } from 'react';
import { ScrollView, StyleSheet, View } from 'react-native';

import type { Hour } from '../api';
import { useColors, useTextScale } from '../theme';
import { T } from './basics';

const GAP = 6, SPACE = 14; // between columns, and before words that follow a number
type Named = { name: string };
export type Column<Row extends Named = Hour> = [name: string, value: (row: Row) => string, flex: number, words?: 'words']; // numbers stand at the right, words at the left

/** All hours of a day, or all days, in numbers. The chosen one is marked. */
export function Table<Row extends Named = Hour>({ title, about, columns, rows, at, loose }: { loose?: boolean; title: string; about?: string; columns: Column<Row>[]; rows: Row[]; at?: number }) {
  const colors = useColors(), scale = useTextScale();
  const [room, setRoom] = useState(0);
  const cells = rows.map((row) => columns.map(([, value], i) => (i || loose ? value(row) : value(row).replace(/ (?=\S+$)/, '\u00a0')))); // "12 AM" and "Jan 12" stay whole, but not `loose` names, which are longer
  const least = columns.map(([name], i) => (Math.max(...[name, ...cells.map((row) => row[i])].flatMap((text) => text.split(' ').map((word) => word.length))) * 7.6 + 5) * scale + (i && columns[i][3] ? SPACE : 0)); // and so does every word
  const need = least.reduce((sum, width) => sum + width + GAP, -GAP), wider = room > 0 && need > room; // then it scrolls sideways
  const cell = (i: number) => [{ flex: columns[i][2], minWidth: least[i] }, i > 0 && (columns[i][3] ? styles.words : styles.number)];
  return (
    <View style={[styles.table, { backgroundColor: colors.panel }]}>
      <T kind="strong">{title}</T>
      {about && <T kind="small">{about}</T>}
      <ScrollView horizontal contentContainerStyle={{ width: '100%', minWidth: need }} {...(wider ? { tabIndex: 0 } : {})} onLayout={({ nativeEvent }) => setRoom(nativeEvent.layout.width)}>
        <View role="table" aria-label={title} style={styles.whole}>
          <View role="row" style={[styles.row, { borderColor: colors.ink }]}>
            {columns.map(([name], i) => <T key={name} role="columnheader" kind="smallStrong" style={cell(i)}>{name}</T>)}
          </View>
          {rows.map((row, i) => (
            <View key={row.name} role="row" style={[styles.row, { borderColor: colors.rule, backgroundColor: i === at ? colors.mark : 'transparent' }]}>
              {columns.map(([name], j) => <T key={name} role={j ? 'cell' : 'rowheader'} kind={j ? 'small' : 'smallStrong'} style={cell(j)}>{cells[i][j]}</T>)}
            </View>
          ))}
        </View>
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  whole: { width: '100%' },
  table: { padding: 14, gap: 8, maxWidth: 960 },
  row: { flexDirection: 'row', alignItems: 'center', gap: GAP, paddingVertical: 6, borderBottomWidth: 1 },
  number: { textAlign: 'right', fontVariant: ['tabular-nums'] },
  words: { paddingLeft: SPACE },
});
