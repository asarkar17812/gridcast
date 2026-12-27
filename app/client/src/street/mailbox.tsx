// The mailbox on the corner. What it says stands on its label, which grows with the text.
import type { ReactNode } from 'react';
import { StyleSheet, View } from 'react-native';
import Svg, { Path } from 'react-native-svg';

import { COAL, PAPER } from '../theme';
import { PAINTS, rect } from './plan';

const LINE = { stroke: COAL, strokeWidth: 3, strokeLinejoin: 'round', vectorEffect: 'non-scaling-stroke' } as const;
const RIVETS = [26, 80, 134, 188, 242, 296].map((x) => `M${x + 16} 0a3 3 0 1 1 6 0a3 3 0 1 1 -6 0Z`);

/** With `full`, tomorrow's letter is in it. */
export function Mailbox({ full, children }: { full: boolean; children: ReactNode }) {
  return (
    <View style={styles.box}>
      <Svg width="100%" height={150} viewBox="0 0 360 150" preserveAspectRatio="none" aria-hidden>
        <Path d="M1.5 152V104Q1.5 2 110 2H250Q358.5 2 358.5 104V152Z" fill={PAINTS.steel} {...LINE}/>
        <Path d="M52 122V74Q52 34 98 34H262Q308 34 308 74V122Z" fill={PAINTS.steel} {...LINE}/>
        <Path d={rect(60, 104, 240, 18)} fill={COAL}/>
        {full && <Path d="M96 122V66H264V122Z" fill={PAPER} {...LINE}/>}
        {full && <Path d="M96 66L180 106L264 66" fill="none" {...LINE} strokeWidth={2}/>}
        <Path d="M44 122H316V136H44Z" fill={PAINTS.stone} {...LINE}/>
        <Path d="M150 52H210V62H150Z" fill={PAINTS.stone} {...LINE} strokeWidth={2}/>
      </Svg>
      <View style={styles.body}>
        <View style={styles.label}>{children}</View>
        <Svg width="100%" height={10} viewBox="0 -5 360 10" preserveAspectRatio="none" aria-hidden><Path d={RIVETS.join('')} fill={PAINTS.stone} stroke={COAL} strokeWidth={1}/></Svg>
      </View>
      <Svg width="100%" height={30} viewBox="0 0 360 30" preserveAspectRatio="none" aria-hidden>
        <Path d={rect(16, -4, 24, 28) + rect(320, -4, 24, 28) + rect(8, 22, 40, 7) + rect(312, 22, 40, 7)} fill={PAINTS.steel} {...LINE}/>
      </Svg>
    </View>
  );
}

const styles = StyleSheet.create({
  box: { width: '100%' },
  body: { marginTop: -2, backgroundColor: PAINTS.steel, borderWidth: 3, borderColor: COAL, borderTopWidth: 0, paddingHorizontal: 18, paddingTop: 8, paddingBottom: 14, gap: 16 },
  label: { backgroundColor: PAPER, borderWidth: 2.5, borderColor: COAL, padding: 16, gap: 8 },
});
