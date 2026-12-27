// The slider for the month, below the street. Each month has a colour of its season, and its name stands on it. The names can be tapped too.
import { Platform, StyleSheet, useWindowDimensions, View } from 'react-native';
import { Circle } from 'react-native-svg';

import type { Month } from '../api';
import { type Moment, near, useMoment } from '../street/moment';
import { PAINTS } from '../street/plan';
import { Rail, SIDEWAYS, THUMB, useHand } from '../street/rail';
import { COAL, PAPER, size, useScreenKnown, useTextScale, useWide } from '../theme';
import { T } from './basics';

const COLORS = ['#e9f1f2', '#e9f1f2', '#d8ddc4', PAINTS.blossom, PAINTS.fresh, '#7fae5b', '#7fae5b', '#7fae5b', '#c9b95a', PAINTS.amber, '#cf8a5e', '#e9f1f2'];

export function Months({ months, moment, onMove }: { months: Month[]; moment: Moment; onMove: () => void }) {
  const wide = useWide(), scale = useTextScale(), known = useScreenKnown(), { width } = useWindowDimensions();
  const month = useMoment(moment, (at) => near(at, months));
  const count = months.length, margin = Math.max(0, (THUMB / 2 - width / count / 2) / (1 - 1 / count)), cell = (width - 2 * margin) / count; // the thumb stays on the screen
  const place = { width, x: (at: number) => margin + (at + 0.5) * cell, hourAt: (x: number) => Math.max(0, Math.min((x - margin) / cell - 0.5, count - 1)) };
  const hand = useHand(known ? place : undefined, months, moment, onMove);
  if (!known) return <View style={styles.room}/>;
  const long = cell > 92 * scale, short = cell > 29 * scale; // is there room for whole names, or for three letters?
  return (
    <View>
      <View aria-hidden style={[styles.names, SIDEWAYS, Platform.OS === 'web' && ({ cursor: 'pointer' } as object)]} {...hand}>
        {months.map(({ name }, i) => (
          <View key={name} style={[styles.name, { width: i % (count - 1) ? cell : cell + margin, backgroundColor: i === month ? COLORS[i] : `${COLORS[i]}d9` }]}>
            {i === month && <View style={styles.now}/>}
            <T kind={wide ? (i === month ? 'strong' : 'body') : i === month ? 'smallStrong' : 'small'} color={COAL} numberOfLines={1} style={!wide && styles.little}>{long ? name : name.slice(0, short ? 3 : 1)}</T>
          </View>
        ))}
      </View>
      <Rail label="Month" place={place} stops={months} moment={moment} long={() => false} page={3} spoken={({ name }) => name} onMove={onMove}>
        <Circle r={16} fill={COLORS[month]} stroke={COAL} strokeWidth={2.6}/>
      </Rail>
    </View>
  );
}

const styles = StyleSheet.create({
  room: { height: 80 },
  names: { flexDirection: 'row', overflow: 'hidden' },
  name: { alignItems: 'center', paddingVertical: 2, borderRightWidth: 1, borderColor: COAL },
  little: { fontSize: size(13) },
  now: { position: 'absolute', top: 0, bottom: 0, left: -1, right: -2, borderWidth: 3, borderColor: PAPER }, // like the hour in the strip above
});
