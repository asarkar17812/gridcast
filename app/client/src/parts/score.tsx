// A day's score: how far off each of the three forecasts was on average, as a distance from the red line, which is what the city used.
import { StyleSheet, View } from 'react-native';
import Svg, { G, Line } from 'react-native-svg';

import type { Letter } from '../api';
import { COAL, RED, size, useTextScale } from '../theme';
import { T } from './basics';
import { Shape, useOwn } from './daily';
import { STEPS } from './window';

const NAMES = [['gridcast', 'Gridcast'], ['simple_rule', 'Simple rule'], ['operator', 'Grid operator']] as const;
const USUAL = STEPS.at(-1)!; // the scale ends here, so that days can be compared, unless one of the three was further off
const LANE = 24, NAMED = 119; // the longest name's width, so that the red line stands in the same place in every report

export function Score({ score }: { score: NonNullable<Letter['score']> }) {
  const own = useOwn(), WHO = NAMES.map(([who, name]) => [who, who === 'gridcast' ? own : name] as const);
  const scale = useTextScale(), most = Math.max(USUAL, 100 * Math.ceil(Math.max(...WHO.map(([who]) => score[who])) / 100));
  const at = (mw: number) => `${(100 * mw) / most}%` as const, lane = Math.max(LANE, 22 * scale);
  return (
    <View role="img" aria-label={`Average miss in megawatts: ${WHO.map(([who, name]) => `${name} ${score[who]}`).join(', ')}. Lower is better`} style={styles.score}>
      <View style={{ width: size(NAMED) }}>{WHO.map(([who, name]) => <View key={who} style={[styles.lane, { height: lane }]}><T kind="small" color={COAL} numberOfLines={1}>{name}</T></View>)}</View>
      <View style={[styles.plot, { marginRight: 40 * scale }]}>
        <Svg width="100%" height={3 * lane} style={styles.over}>
          <Line x1={0} x2={0} y1={0} y2={3 * lane} stroke={RED} strokeWidth={5}/>
          {WHO.map(([who], i) => <G key={who} y={(i + 0.5) * lane}><Line x1={3} x2={at(score[who])} y1={0} y2={0} stroke={COAL} strokeWidth={2} strokeDasharray="4 3"/><Svg x={at(score[who])} style={styles.over}><Shape who={who} r={6.5}/></Svg></G>)}
        </Svg>
        {WHO.map(([who], i) => <View key={who} style={[styles.number, { left: at(score[who]), top: i * lane, height: lane }]}><T kind="smallStrong" color={COAL} style={styles.figures} numberOfLines={1}>{score[who]}</T></View>)}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  score: { flexDirection: 'row', gap: 10 },
  lane: { justifyContent: 'center' },
  plot: { flex: 1, minWidth: 60 },
  over: { overflow: 'visible' },
  number: { position: 'absolute', marginLeft: 14, justifyContent: 'center' },
  figures: { fontVariant: ['tabular-nums'] },
});
