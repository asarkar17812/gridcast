// What a reader can choose: signs beside each other, or names with a drawn mark. And the dark strip under the street.
import { type ReactNode, useRef } from 'react';
import { type DimensionValue, type KeyDownEvent, Platform, Pressable, StyleSheet, View, type ViewInstance } from 'react-native';

import { COAL, PAPER, ROAD, useColors, useGutter, useWide } from '../theme';
import { T } from './basics';
import { Mark, type Marked } from './window';

/** A browser expects one stop for the Tab key, arrows from choice to choice, and that Space chooses instead of scrolling.
    `far` says where the arrows up and down lead, if not to the neighbours. */
export function useKeys<One>(all: readonly One[], chosen: One, choose: (one: One) => void, off: (one: One) => boolean = () => false, far?: (i: number, way: 1 | -1) => number) {
  const each = useRef<(ViewInstance | null)[]>([]);
  return (i: number) => ({
    ref: (view: ViewInstance | null) => { each.current[i] = view; },
    ...(Platform.OS === 'web' && {
      tabIndex: (all[i] === chosen ? 0 : -1) as 0 | -1,
      onKeyDown: (event: KeyDownEvent) => {
        const { key } = event.nativeEvent, step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1, ' ': 0 }[key];
        if (step === undefined) return;
        event.preventDefault();
        let next = far && (key === 'ArrowDown' || key === 'ArrowUp') ? far(i, step as 1 | -1) : (i + step + all.length) % all.length;
        while (off(all[next])) next = (next + (step || 1) + all.length) % all.length;
        if (all[next] !== chosen) choose(all[next]);
        each.current[next]?.focus();
      },
    }),
  });
}

/** Names with a drawn mark each. They stand on the page's own ground, or `onRoad` on the dark road. `width` is one's share of a row. */
export function Marks<Name extends Marked>({ label, options, chosen, onChoose, large, onRoad, width }: {
  label: string; options: readonly { name: Name; words: string; said?: string }[]; chosen: Name; onChoose: (name: Name) => void;
  large: boolean; onRoad?: boolean; width?: (i: number) => DimensionValue;
}) {
  const colors = useColors(), ink = onRoad ? PAPER : colors.ink, keys = useKeys(options.map(({ name }) => name), chosen, onChoose);
  return (
    <View role="radiogroup" aria-label={label} style={[styles.marks, large && styles.largeMarks]}>
      {options.map(({ name, words, said = words }, i) => (
        <Pressable key={name} role="radio" aria-checked={name === chosen} aria-label={said} onPress={() => { if (name !== chosen) onChoose(name); }} {...keys(i)} style={[styles.mark, width && { width: width(i) }]}>
          <View style={[styles.label, large && styles.largeLabel, { borderColor: name === chosen ? ink : 'transparent' }]}>
            <View style={styles.tag}><Mark of={name} size={large ? 24 : 20}/></View>
            <View>
              <T aria-hidden kind={large ? 'strong' : 'smallStrong'} style={styles.room}>{words}</T>
              <T kind={large ? (name === chosen ? 'strong' : 'body') : name === chosen ? 'smallStrong' : 'small'} color={ink}>{words}</T>
            </View>
          </View>
        </Pressable>
      ))}
    </View>
  );
}

/** Signs beside each other, of which one is lit. They stand on the dark road, or `onPage` on the page's own ground. */
export function Switch<Name extends string>({ label, options, chosen, onChoose, onPage }: { label: string; options: readonly (readonly [Name, string])[]; chosen: Name; onChoose: (name: Name) => void; onPage?: boolean }) {
  const wide = useWide(), colors = useColors(), line = onPage ? colors.ink : PAPER, ground = onPage ? colors.page : COAL, names = options.map(([name]) => name), keys = useKeys(names, chosen, onChoose);
  return (
    <View role="radiogroup" aria-label={label} style={styles.switch}>
      {options.map(([name, words], i) => (
        <Pressable key={name} role="radio" aria-checked={name === chosen} onPress={() => { if (name !== chosen) onChoose(name); }} {...keys(i)} style={[styles.option, wide && styles.optionWide, i > 0 && styles.next, { borderColor: line }, name === chosen && { backgroundColor: line }]}>
          <T kind={wide ? 'strong' : 'smallStrong'} color={name === chosen ? ground : line} style={styles.middle}>{words}</T>
        </Pressable>
      ))}
    </View>
  );
}

/** The dark strip under the street, with what the reader can do there. `full` reaches from edge to edge. */
export function Curb({ first, full, children }: { first?: ReactNode; full?: ReactNode; children: ReactNode }) {
  const inside = [styles.inside, { paddingHorizontal: useGutter() }];
  return <View style={styles.road}>{first && <View style={inside}>{first}</View>}{full}<View style={inside}>{children}</View></View>;
}

const styles = StyleSheet.create({
  road: { backgroundColor: ROAD, paddingTop: 8, paddingBottom: 18, gap: 10 },
  inside: { gap: 10 },
  marks: { flexDirection: 'row', flexWrap: 'wrap', rowGap: 6 },
  largeMarks: { columnGap: 24 },
  mark: { userSelect: 'none', alignItems: 'flex-start' },
  label: { flexDirection: 'row', alignItems: 'center', gap: 6, minHeight: 44, paddingBottom: 4, borderBottomWidth: 5 },
  largeLabel: { gap: 8, minHeight: 48 },
  tag: { padding: 4, backgroundColor: PAPER, borderWidth: 1.4, borderColor: COAL },
  room: { height: 0, opacity: 0 }, // as wide as the bold name, so that nothing moves aside when it is chosen
  switch: { flexDirection: 'row', alignSelf: 'stretch', marginTop: 2 },
  option: { flex: 1, minHeight: 44, paddingHorizontal: 10, paddingVertical: 8, alignItems: 'center', justifyContent: 'center', borderWidth: 2, userSelect: 'none' },
  next: { marginLeft: -2 },
  optionWide: { flexGrow: 0, flexBasis: 'auto', paddingHorizontal: 22 },
  middle: { textAlign: 'center' },
});
