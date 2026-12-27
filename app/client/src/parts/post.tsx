// A post with street signs, like the ones New Yorkers read before they park: here they say what to know before quoting a number.
import type { ReactNode } from 'react';
import { StyleSheet, Text, View } from 'react-native';
import Svg, { Path } from 'react-native-svg';

import { face } from '../fonts';
import { PAINTS } from '../street/plan';
import { COAL, PALE, PAPER, ROAD, size, useRoom, useWide, YELLOW } from '../theme';
import { Inside, T } from './basics';

const ARMS = 700; // from this width on, the signs hang on both sides of the post

/** The words that count within a sentence. */
export const B = ({ children }: { children: ReactNode }) => <Text style={face('bold')}>{children}</Text>;

// A piece of the band as the chart draws it, for no day in particular.
const CURVE = [36, 38, 39, 40, 40, 39, 36, 32, 29, 26, 24, 22, 21, 19, 18, 16, 15, 15, 16, 18, 21, 25, 30, 35];
const strip = (half: number) => `M${[...CURVE.map((y, i) => `${10 * i} ${y - half - i / 8}`), ...CURVE.map((y, i) => `${10 * i} ${y + half + i / 8}`).reverse()].join('L')}Z`;

/** What holds a sign on the post. */
const Clamps = ({ side }: { side: 'left' | 'right' }) => (
  <>{(['top', 'bottom'] as const).map((edge) => <View key={edge} aria-hidden style={[styles.clamp, { [edge]: 18, [side]: -16 }]}/>)}</>
);

/** One sign. With `band`, it carries a piece of the chart's yellow band. */
export function Sign({ band, dark, children }: { band?: boolean; dark?: boolean; children: ReactNode }) {
  const wide = useWide();
  const bolts = !useRoom(ARMS) || dark; // on an arm it has clamps instead
  return (
    <View style={[styles.sign, dark && styles.dark]}>
      <View style={[styles.face, wide && styles.wideFace, dark && styles.darkFace]}>
        {band && (
          <Svg width="100%" height={56} viewBox="0 0 230 56" preserveAspectRatio="none" aria-hidden>
            <Path d={strip(9)} fill={PALE} stroke={COAL} strokeWidth={1.6} strokeLinejoin="round" vectorEffect="non-scaling-stroke"/>
            <Path d={strip(4)} fill={YELLOW}/>
            <Path d={`M${CURVE.map((y, i) => `${10 * i} ${y}`).join('L')}`} fill="none" stroke={COAL} strokeWidth={3} strokeLinejoin="round" vectorEffect="non-scaling-stroke"/>
          </Svg>
        )}
        {children}
        {bolts && (['top', 'bottom'] as const).map((edge) => <View key={edge} aria-hidden style={[styles.bolt, { [edge]: 4 }]}/>)}
      </View>
    </View>
  );
}

/** The text of a sign. */
export const Says = ({ children }: { children: ReactNode }) => <T kind={useWide() ? 'lead' : 'body'} color={COAL}>{children}</T>;

/** On a wide screen the signs hang to the left and the right of the post, like street names. On a phone they hang on it in a row. */
export function Post({ title, signs: [first, second, third] }: { title: string; signs: [ReactNode, ReactNode, ReactNode] }) {
  const wide = useWide();
  const arms = useRoom(ARMS);
  const top = <Sign dark><T kind="heading" color={PAPER} style={wide && styles.big}>{title}</T></Sign>;
  return (
    <>
      <Inside style={[styles.post, wide && styles.widePost]}>
        <View aria-hidden style={styles.pole}/>
        {arms ? (
          <>
            <View style={styles.top}>{top}</View>
            <View style={styles.arms}>
              <View style={[styles.arm, styles.left]}><View>{first}<Clamps side="right"/></View><View>{third}<Clamps side="right"/></View></View>
              <View style={[styles.arm, styles.right]}><View>{second}<Clamps side="left"/></View></View>
            </View>
          </>
        ) : <>{top}{first}{second}{third}</>}
      </Inside>
      <View aria-hidden style={styles.kerb}/>
    </>
  );
}

const styles = StyleSheet.create({
  post: { paddingTop: 34, paddingBottom: 30, gap: 14 },
  widePost: { paddingTop: 60, paddingBottom: 70, gap: 20 },
  pole: { position: 'absolute', top: 18, bottom: 0, left: '50%', marginLeft: -8, width: 16, backgroundColor: PAINTS.steel, borderWidth: 2, borderColor: COAL },
  sign: { backgroundColor: PAPER, borderWidth: 2, borderColor: COAL, padding: 5 },
  dark: { backgroundColor: COAL },
  face: { borderWidth: 2, borderColor: COAL, paddingHorizontal: 14, paddingVertical: 18, gap: 12 },
  wideFace: { paddingVertical: 18, paddingHorizontal: 22 },
  darkFace: { borderColor: PAPER, paddingTop: 17, paddingBottom: 27 },
  top: { alignSelf: 'center' },
  big: { fontSize: size(50), lineHeight: size(54) },
  arms: { flexDirection: 'row' },
  arm: { width: '50%', gap: 34 },
  left: { paddingRight: 8 },
  right: { paddingLeft: 8, paddingTop: 64 },
  clamp: { position: 'absolute', width: 20, height: 12, backgroundColor: PAINTS.stone, borderWidth: 2, borderColor: COAL },
  bolt: { position: 'absolute', left: '50%', marginLeft: -4.5, width: 9, height: 9, borderRadius: 4.5, backgroundColor: PAINTS.stone, borderWidth: 1.5, borderColor: COAL },
  kerb: { height: 40, backgroundColor: ROAD, borderTopWidth: 8, borderColor: PAINTS.stone },
});
