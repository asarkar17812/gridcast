// The slider for the month, below the one for the hour and as wide. Each month has a color of its season. The frame around one of them
// is the thumb, like the frame around the hour in the strip under the street. The names can be tapped too.
import { Platform, StyleSheet, useWindowDimensions, View } from 'react-native';

import type { Month } from '../api';
import { type Moment, near } from '../street/moment';
import { PAINTS } from '../street/plan';
import { SIDEWAYS, useSlider } from '../street/rail';
import { COAL, PAPER, ROAD, size, useGutter, useScreenKnown, useTextScale, useWide } from '../theme';
import { T } from './basics';

const COLORS = ['#e9f1f2', '#e9f1f2', '#d8ddc4', PAINTS.blossom, PAINTS.fresh, '#7fae5b', '#7fae5b', '#7fae5b', '#c9b95a', PAINTS.amber, '#cf8a5e', '#e9f1f2'];
type Props = { months: Month[]; moment: Moment; onMove: () => void };

export function Months(props: Props) {
  return useScreenKnown() ? <Strip {...props}/> : <View style={[styles.strip, styles.room]}/>; // the website's page is written in advance, for no width in particular
}

function Strip({ months, moment, onMove }: Props) {
  const wide = useWide(), scale = useTextScale(), edge = useGutter(), { width } = useWindowDimensions();
  const count = months.length, cell = (width - 2 * edge) / count, month = (at: number) => edge + (at + 0.5) * cell;
  const place = { width, edge, x: month, hourAt: (x: number) => Math.max(0, Math.min((x - edge) / cell - 0.5, count - 1)) };
  const { now, hand, thumb } = useSlider({ place, stops: months, moment, label: 'Month', spoken: ({ name }) => name, onMove, page: 3, reach: cell });
  const over = wide ? 3 : 2; // the frame stands out this far
  const chosen = near(now, months), long = cell > 92 * scale, short = cell > 27 * scale; // is there room for whole names, or for three letters?
  return (
    <View style={[styles.strip, { marginHorizontal: edge }, SIDEWAYS, Platform.OS === 'web' && ({ cursor: 'pointer' } as object)]} {...hand}>
      {months.map(({ name }, i) => (
        <View key={name} aria-hidden style={[styles.name, { backgroundColor: i === chosen ? COLORS[i] : `${COLORS[i]}d9` }, i > 0 && styles.next]}>
          <T kind={wide ? (i === chosen ? 'strong' : 'body') : i === chosen ? 'smallStrong' : 'small'} color={COAL} numberOfLines={1} style={!wide && styles.little}>{long ? name : name.slice(0, short ? 3 : 1)}</T>
        </View>
      ))}
      <View {...thumb} style={[styles.frame, { left: now * cell - over, width: cell + 2 * over, top: -over, bottom: -over, borderWidth: over + 1 }]}/>
    </View>
  );
}

const styles = StyleSheet.create({
  strip: { flexDirection: 'row', height: size(40), marginTop: 2, marginBottom: 8 },
  room: { opacity: 0 },
  name: { flex: 1, alignItems: 'center', justifyContent: 'center' },
  next: { borderLeftWidth: 1, borderColor: ROAD },
  little: { fontSize: size(13) },
  frame: { position: 'absolute', borderColor: PAPER },
});
