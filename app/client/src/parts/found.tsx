// The days of one kind, or the worst ones, in a list. Each opens its letter: beside the list, or below its row on a phone.
import { useEffect, useLayoutEffect, useRef, useState } from 'react';
import { Platform, Pressable, StyleSheet, View, type ViewInstance } from 'react-native';

import { ahead, type Line } from '../api';
import { useStill } from '../street/moment';
import { COAL, DRAWN, PAPER, useColors, useRoom, useTextScale } from '../theme';
import { intoView, Quiet, T } from './basics';
import { Change, Comes, Opens } from './change';
import { lookOf, Mark, told, whole, Window, type Wish } from './window';

const MORE = 7;

/** Where all days are of one kind (`of`), only the other kinds have their marks. */
export function Found({ lines, of, chosen, choose, card }: { lines: Line[]; of?: Wish; chosen?: string; choose: (day?: string) => void; card: (day: string) => React.ReactNode }) {
  const beside = useRoom(900), wide = useRoom(600), colors = useColors(), large = useTextScale() >= 1.3;
  const [many, setMany] = useState(MORE);
  const shown = lines.slice(0, Math.max(many, lines.findIndex(({ day }) => day === chosen) + 1)), open = chosen ?? (beside ? shown[0]?.day : undefined);
  const still = useStill(), rows = useRef<Record<string, ViewInstance | null>>({}), letter = useRef<ViewInstance>(null);
  const pressed = useRef<{ day: string; top: number }>(undefined), next = useRef<string>(undefined);
  const nodeOf = (day: string) => (Platform.OS === 'web' ? rows.current[day] as unknown as HTMLElement | null : null);
  const press = (day: string) => {
    pressed.current = { day, top: nodeOf(day)?.getBoundingClientRect().top ?? 0 };
    choose(day === chosen && !beside ? undefined : day);
  };
  useLayoutEffect(() => { // a letter that closes above the pressed row must not pull it away
    const { day, top } = pressed.current ?? {}, node = day === undefined ? null : nodeOf(day), main = node?.closest('main');
    if (main) main.scrollTop += node!.getBoundingClientRect().top - top!;
  }, [chosen]);
  useEffect(() => {
    if (pressed.current && chosen && !beside) intoView(letter.current, still);
    pressed.current = undefined;
  }, [chosen, beside, still]);
  useEffect(() => { // the button has gone or moved on, so the keyboard goes on from the first new row
    if (next.current) nodeOf(next.current)?.focus({ preventScroll: true });
    next.current = undefined;
  }, [many]);
  useEffect(() => { ahead(shown.slice(0, MORE).map(({ day }) => `letters/${day.slice(0, 7)}`)); }, [lines]); // eslint-disable-line react-hooks/exhaustive-deps -- once for each list
  return (
    <View style={beside && styles.beside}>
      <View style={styles.list}>
        <View role="list" style={[styles.rows, { borderColor: colors.ink }]}>
          <Change mark={String(shown.length)}>{shown.map((line) => (
            <View key={line.day} role="listitem">
              <Pressable ref={(view: ViewInstance | null) => { rows.current[line.day] = view; }} role="button" aria-expanded={line.day === open} aria-label={told(line)} onPress={() => press(line.day)}
                style={({ pressed }) => [styles.row, line.day === open && DRAWN, { borderColor: colors.rule, backgroundColor: line.day === open ? PAPER : pressed ? colors.press : 'transparent' }]}>
                {(({ ink }) => (
                  <>
                    <Window w={wide ? 34 : 28} h={wide ? 42 : 36} look={lookOf(line)}/>
                    <View style={[styles.words, large && styles.stack]}>
                      <View style={styles.day}>
                        <View style={styles.name}>
                          <T kind="strong" color={ink}>{line.title}</T>
                          <View style={styles.marks}>{line.kinds.filter((kind) => kind !== of).map((kind) => <View key={kind} style={styles.mark}><Mark of={kind} size={16}/></View>)}</View>
                        </View>
                        {line.weather && <T kind="small" color={ink}>{whole(line.weather)}</T>}
                      </View>
                      <View style={large ? undefined : styles.miss}>
                        <T kind="phoneSign" color={ink}>{line.score ? `${line.score.gridcast}\u00a0MW off` : line.state === 'wait' ? 'No score yet' : 'No score'}</T>
                        {line.score && <T kind="small" color={ink}>Simple rule {line.score.simple_rule}</T>}
                      </View>
                    </View>
                  </>
                ))({ ink: line.day === open ? COAL : colors.ink })}
              </Pressable>
              {!beside && <Opens open={line.day === open}><View ref={letter} style={styles.below}>{card(line.day)}</View></Opens>}
            </View>
          ))}</Change>
        </View>
        {shown.length < lines.length && <Comes key={shown.length} on={many > MORE}><Quiet label={`Show ${Math.min(MORE, lines.length - shown.length)} more`} onPress={() => { next.current = lines[shown.length].day; setMany(shown.length + MORE); }}/></Comes>}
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
  mark: { ...DRAWN, width: 21, height: 21, alignItems: 'center', justifyContent: 'center', backgroundColor: PAPER },
  miss: { alignItems: 'flex-end' },
  below: { paddingVertical: 10 },
  card: { width: 448, top: 16 },
});
