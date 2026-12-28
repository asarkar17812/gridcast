// The days a reader can choose from, each with a strip in the colours of its sky.
import { type ReactNode, useMemo, useRef } from 'react';
import { type KeyDownEvent, Platform, Pressable, StyleSheet, View, type ViewInstance } from 'react-native';
import Svg, { Rect } from 'react-native-svg';

import { lightAt, type Skies } from '../street/light';
import { COAL, PAPER, ROAD, size, useColors, useGutter, useWide } from '../theme';
import { T } from './basics';

function SkyStrip({ skies }: { skies: Skies }) {
  const colors = useMemo(() => skies.hours.map((_, i) => lightAt(skies, i).sky), [skies]);
  return (
    <Svg width="100%" height={14} viewBox={`0 0 ${colors.length} 1`} preserveAspectRatio="none" aria-hidden>
      {colors.map((color, i) => <Rect key={i} x={i} width={1.03} height={1} fill={color}/>)}
    </Svg>
  );
}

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

export function Days<Day extends Skies & { date: string; name: string }>({ label, days, day, onDay, off = () => false }: {
  label: string; days: Day[]; day: Day; onDay: (day: Day) => void;
  off?: (day: Day) => boolean; // can't be chosen now
}) {
  const wide = useWide(), small = !wide, four = days.length === 4;
  const keys = useKeys(days, day, onDay, off);
  return (
    <View role="radiogroup" aria-label={label} style={[styles.days, wide && styles.daysWide]}>
      {days.map((one, i) => (
        <Pressable key={one.date} role="radio" aria-checked={one === day} disabled={off(one)} onPress={() => onDay(one)} {...keys(i)} style={[styles.day, { flexBasis: size(four ? 62 : 90) }, wide && styles.dayWide, off(one) && styles.off, { borderColor: one === day ? PAPER : 'transparent' }]}>
          <SkyStrip skies={one}/>
          <T kind={small ? (one === day ? 'smallStrong' : 'small') : one === day ? 'strong' : 'body'} color={PAPER}>{one.name}</T>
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
  days: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'flex-start', columnGap: 8, rowGap: 12 },
  daysWide: { gap: 16 },
  day: { flexGrow: 1, minHeight: 50, gap: 4, paddingBottom: 4, borderBottomWidth: 5, userSelect: 'none' },
  off: { opacity: 0.58 },
  dayWide: { flexBasis: 'auto', flexGrow: 0, width: 150 },
  switch: { flexDirection: 'row', alignSelf: 'stretch', marginTop: 2 },
  option: { flex: 1, minHeight: 44, paddingHorizontal: 10, paddingVertical: 8, alignItems: 'center', justifyContent: 'center', borderWidth: 2, userSelect: 'none' },
  next: { marginLeft: -2 },
  optionWide: { flexGrow: 0, flexBasis: 'auto', paddingHorizontal: 22 },
  middle: { textAlign: 'center' },
});
