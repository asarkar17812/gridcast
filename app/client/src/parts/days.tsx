// The days a reader can choose from, each with a strip in the colours of its sky.
import { type ReactNode, useMemo } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';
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

export function Days<Day extends Skies & { date: string; name: string }>({ label, days, day, onDay }: { label: string; days: Day[]; day: Day; onDay: (day: Day) => void }) {
  const wide = useWide();
  return (
    <View role="radiogroup" aria-label={label} style={[styles.days, wide && styles.daysWide]}>
      {days.map((each) => (
        <Pressable key={each.date} role="radio" aria-checked={each === day} onPress={() => onDay(each)} style={[styles.day, wide && styles.dayWide, { borderColor: each === day ? PAPER : 'transparent' }]}>
          <SkyStrip skies={each}/>
          <T kind={each === day ? 'strong' : 'body'} color={PAPER}>{each.name}</T>
        </Pressable>
      ))}
    </View>
  );
}

/** The dark strip under the street, with what the reader can do there. */
export function Curb({ children }: { children: ReactNode }) {
  return <View style={[styles.road, { paddingHorizontal: useGutter() }]}>{children}</View>;
}

const styles = StyleSheet.create({
  road: { backgroundColor: ROAD, paddingTop: 8, paddingBottom: 18, gap: 10 },
  days: { flexDirection: 'row', flexWrap: 'wrap', gap: 12 },
  daysWide: { gap: 16 },
  day: { flexBasis: '28%', flexGrow: 1, minHeight: 50, gap: 4, paddingBottom: 4, borderBottomWidth: 5 },
  dayWide: { flexBasis: 'auto', flexGrow: 0, width: 150 },
});
