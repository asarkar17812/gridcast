// The days a reader can choose from, each with a strip in the colours of its sky.
import { type ReactNode, useMemo, useRef } from 'react';
import { type KeyDownEvent, Platform, Pressable, StyleSheet, View, type ViewInstance } from 'react-native';
import Svg, { Rect } from 'react-native-svg';

import { lightAt, type Skies } from '../street/light';
import { PAPER, ROAD, useGutter, useWide } from '../theme';
import { T } from './basics';

function SkyStrip({ skies }: { skies: Skies }) {
  const colors = useMemo(() => skies.hours.map((_, i) => lightAt(skies, i).sky), [skies]);
  return (
    <Svg width="100%" height={14} viewBox={`0 0 ${colors.length} 1`} preserveAspectRatio="none" aria-hidden>
      {colors.map((color, i) => <Rect key={i} x={i} width={1.03} height={1} fill={color}/>)}
    </Svg>
  );
}

export function Days<Day extends Skies & { date: string; name: string }>({ label, days, day, onDay, off = () => false }: {
  label: string; days: Day[]; day: Day; onDay: (day: Day) => void;
  off?: (day: Day) => boolean; // can't be chosen now
}) {
  const wide = useWide();
  const each = useRef<(ViewInstance | null)[]>([]);
  // A browser expects one stop for the Tab key, arrows from day to day, and that Space chooses instead of scrolling.
  const keys = (i: number) => (Platform.OS !== 'web' ? {} : {
    tabIndex: (days[i] === day ? 0 : -1) as 0 | -1,
    onKeyDown: (event: KeyDownEvent) => {
      const { key } = event.nativeEvent, step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1, ' ': 0 }[key];
      if (step === undefined) return;
      event.preventDefault();
      let next = (i + step + days.length) % days.length;
      while (off(days[next])) next = (next + (step || 1) + days.length) % days.length;
      if (days[next] !== day) onDay(days[next]);
      each.current[next]?.focus();
    },
  });
  return (
    <View role="radiogroup" aria-label={label} style={[styles.days, wide && styles.daysWide]}>
      {days.map((one, i) => (
        <Pressable key={one.date} ref={(view) => { each.current[i] = view; }} role="radio" aria-checked={one === day} disabled={off(one)} onPress={() => onDay(one)} {...keys(i)} style={[styles.day, days.length === 4 && styles.four, wide && styles.dayWide, off(one) && styles.off, { borderColor: one === day ? PAPER : 'transparent' }]}>
          <SkyStrip skies={one}/>
          <T kind={one === day ? 'strong' : 'body'} color={PAPER}>{one.name}</T>
        </Pressable>
      ))}
    </View>
  );
}

/** The dark strip under the street, with what the reader can do there. */
export function Curb({ full, children }: { full?: ReactNode; children: ReactNode }) {
  return <View style={styles.road}>{full}<View style={[styles.inside, { paddingHorizontal: useGutter() }]}>{children}</View></View>;
}

const styles = StyleSheet.create({
  road: { backgroundColor: ROAD, paddingTop: 8, paddingBottom: 18, gap: 10 },
  inside: { gap: 10 },
  days: { flexDirection: 'row', flexWrap: 'wrap', gap: 12 },
  daysWide: { gap: 16 },
  day: { flexBasis: '28%', flexGrow: 1, minHeight: 50, gap: 4, paddingBottom: 4, borderBottomWidth: 5, userSelect: 'none' },
  four: { flexBasis: '20%' },
  off: { opacity: 0.45 },
  dayWide: { flexBasis: 'auto', flexGrow: 0, width: 150 },
});
