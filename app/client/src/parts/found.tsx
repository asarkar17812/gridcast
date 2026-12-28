// The days of one kind, or the worst ones, in a list. Each opens its letter: beside the list, or below its row on a phone.
import { useState } from 'react';
import { Platform, Pressable, StyleSheet, View } from 'react-native';

import type { Letter as Data, Line } from '../api';
import { COAL, PAPER, useColors, useRoom, useTextScale } from '../theme';
import { Quiet, T } from './basics';
import { lookOf, Mark, told, Window } from './window';

const MORE = 7;

export function Found({ lines, chosen, choose, card }: { lines: Line[]; chosen?: string; choose: (day?: string) => void; card: (day: string) => React.ReactNode }) {
  const beside = useRoom(900), wide = useRoom(600), colors = useColors(), large = useTextScale() >= 1.3;
  const [many, setMany] = useState(MORE);
  const shown = lines.slice(0, Math.max(many, lines.findIndex(({ day }) => day === chosen) + 1)), open = chosen ?? (beside ? shown[0]?.day : undefined);
  return (
    <View style={beside && styles.beside}>
      <View style={styles.list}>
        <View role="list" style={[styles.rows, { borderColor: colors.ink }]}>
          {shown.map((line) => (
            <View key={line.day} role="listitem">
              <Pressable role="button" aria-expanded={line.day === open} aria-label={told(line)} onPress={() => choose(line.day === chosen && !beside ? undefined : line.day)}
                style={({ pressed }) => [styles.row, { borderColor: colors.rule, backgroundColor: line.day === open ? PAPER : pressed ? colors.press : 'transparent' }]}>
                {(({ ink }) => (
                  <>
                    <Window w={wide ? 34 : 28} h={wide ? 42 : 36} look={lookOf(line)}/>
                    <View style={[styles.words, large && styles.stack]}>
                      <View style={styles.day}>
                        <View style={styles.name}>
                          <T kind="strong" color={ink}>{line.title}</T>
                          <View style={styles.marks}>{line.kinds.map((kind) => <View key={kind} style={styles.mark}><Mark of={kind} size={16}/></View>)}</View>
                        </View>
                        {line.weather && <T kind="small" color={ink}>{line.weather}</T>}
                      </View>
                      <View style={large ? undefined : styles.miss}>
                        <T kind="phoneSign" color={ink}>{line.score ? `${line.score.gridcast}\u00a0MW off` : line.state === 'wait' ? 'No score yet' : 'No score'}</T>
                        {line.score && <T kind="small" color={ink}>Simple rule {line.score.simple_rule}</T>}
                      </View>
                    </View>
                  </>
                ))({ ink: line.day === open ? COAL : colors.ink })}
              </Pressable>
              {!beside && line.day === open && <View style={styles.below}>{card(line.day)}</View>}
            </View>
          ))}
        </View>
        {shown.length < lines.length && <Quiet label={`Show ${Math.min(MORE, lines.length - shown.length)} more`} onPress={() => setMany(shown.length + MORE)}/>}
      </View>
      {beside && open && <View style={[styles.card, Platform.OS === 'web' && ({ position: 'sticky' } as object)]}>{card(open)}</View>}
    </View>
  );
}

const styles = StyleSheet.create({
  beside: { flexDirection: 'row', alignItems: 'flex-start', gap: 44 },
  list: { flex: 1, gap: 4 },
  rows: { borderTopWidth: 2 },
  row: { flexDirection: 'row', alignItems: 'center', gap: 10, paddingVertical: 7, paddingHorizontal: 6, borderBottomWidth: 1.5, minHeight: 60, userSelect: 'none' },
  words: { flex: 1, flexDirection: 'row', justifyContent: 'space-between', gap: 10 },
  stack: { flexDirection: 'column', gap: 2 },
  day: { flexShrink: 1 },
  name: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', columnGap: 8 },
  marks: { flexDirection: 'row', gap: 4 },
  mark: { width: 21, height: 21, alignItems: 'center', justifyContent: 'center', backgroundColor: PAPER },
  miss: { alignItems: 'flex-end' },
  below: { paddingVertical: 10 },
  card: { width: 448, top: 16 },
});
