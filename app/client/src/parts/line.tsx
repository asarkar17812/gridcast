// One day of Gridcast as a subway line: each stop is a time, with what happens then.
import { StyleSheet, View } from 'react-native';

import { COAL, DRAWN, RED, size, useColors, useRoom, useTextScale } from '../theme';
import { T } from './basics';

export function Stops({ label, stops }: { label: string; stops: [time: string, text: string][] }) {
  const wide = useRoom(1000), colors = useColors(), scale = useTextScale();
  const middle = (wide ? 11 : 14 * scale) - 4; // of the first line of words, on a phone
  return (
    <View role="list" aria-label={label} style={wide ? styles.across : styles.down}>
      {stops.map(([time, text], i) => (
        <View key={time} role="listitem" style={wide ? styles.column : styles.row}>
          <View aria-hidden style={wide ? styles.track : styles.side}>
            {(!wide || i < stops.length - 1) && <View style={[styles.rail, wide ? [styles.level, { left: i ? 0 : 12 }] : [styles.upright, { top: i ? 0 : middle }, i < stops.length - 1 ? styles.on : { height: middle }]]}/>}
            <View style={[styles.stop, wide ? { left: 0, top: 0 } : { left: 0, top: middle - 7 }]}/>
          </View>
          <View style={[styles.words, wide && styles.wideWords]}>
            <T kind={wide ? 'sign' : 'phoneSign'} style={{ lineHeight: size(28) }} color={colors.ink}>{time}</T>
            <T>{text}</T>
          </View>
        </View>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  across: { flexDirection: 'row' },
  down: {},
  column: { flex: 1, gap: 12 },
  row: { flexDirection: 'row', gap: 14 },
  track: { ...DRAWN, height: 22 },
  side: { ...DRAWN, width: 22 },
  rail: { position: 'absolute', backgroundColor: RED },
  level: { top: 7, height: 8, right: 0 },
  upright: { left: 7, width: 8 },
  on: { bottom: 0 },
  stop: { position: 'absolute', width: 22, height: 22, borderRadius: 11, backgroundColor: '#ffffff', borderWidth: 4, borderColor: COAL },
  words: { flex: 1, gap: 8, paddingBottom: 22 },
  wideWords: { paddingRight: 28, paddingBottom: 0 },
});
