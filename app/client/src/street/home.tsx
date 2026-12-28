// The house at night with one lit window. What stands in its panes is the text of the About screen.
import { type ReactNode, useId } from 'react';
import { StyleSheet, View } from 'react-native';
import Svg, { Defs, Path, Pattern, Rect } from 'react-native-svg';

import { GLOW, PAPER, useRoom, useWide, YELLOW } from '../theme';
import { PAINTS, rect } from './plan';

const DARK = '#0d1a1b';

/** Bricks at night, close by. */
export function Wall({ children }: { children: ReactNode }) {
  const id = `bricks${useId().replace(/\W/g, '')}`;
  let mortar = '';
  for (let row = 0; row < 8; row++) {
    mortar += `M0 ${row * 24}H280`;
    for (let x = (row % 2) * 35; x < 280; x += 70) mortar += `M${x} ${row * 24}v24`;
  }
  return (
    <View style={styles.wall}>
      <Svg width="100%" height="100%" style={StyleSheet.absoluteFill} aria-hidden>
        <Defs>
          <Pattern id={id} patternUnits="userSpaceOnUse" width={280} height={192}>
            <Rect width={280} height={192} fill="#4e2418"/>
            <Path d={rect(70, 0, 70, 24) + rect(175, 72, 70, 24) + rect(0, 96, 70, 24) + rect(105, 168, 70, 24)} fill="#5b2c1d"/>
            <Path d={rect(210, 48, 70, 24) + rect(35, 120, 70, 24)} fill="#43200f"/>
            <Path d={mortar} stroke="#30140c" strokeWidth={2}/>
          </Pattern>
        </Defs>
        <Rect width="100%" height="100%" fill={`url(#${id})`}/>
      </Svg>
      {children}
    </View>
  );
}

/** A slab of stone above or below the window. */
export const Stone = ({ children, wider }: { children: ReactNode; wider?: boolean }) => <View style={[styles.stone, wider && styles.wider]}>{children}</View>;

/** The desk behind the glass. What stands on it keeps its shape, however wide the pane is. */
const Desk = ({ height, children }: { height: number; children: ReactNode }) => (
  <View aria-hidden style={styles.desk}>
    <Svg width="100%" height={height} viewBox="0 0 400 190" preserveAspectRatio="xMidYMax meet">{children}</Svg>
  </View>
);
const BLACK = { fill: DARK, stroke: DARK, strokeLinejoin: 'round', strokeLinecap: 'round' } as const;

/** A lamp, a laptop and a cup of coffee: somebody is still working on this. */
const Work = (
  <>
    <Path d="M112 62L22 190H236L146 80Z" fill={GLOW}/>
    <Path d="M66 184H122M94 184L58 108L106 48" {...BLACK} fill="none" strokeWidth={10}/>
    <Path d="M86 40L124 26L160 76L106 98Z" {...BLACK} strokeWidth={6}/>
    <Path d="M196 180L182 92H302L308 180ZM170 180H332V190H170Z" {...BLACK} strokeWidth={6}/>
    <Path d="M352 190L346 138H382L376 190ZM342 128H386V138H342Z" {...BLACK} strokeWidth={3}/>
    <Path d="M349 152H379L377.500 166H350.500Z" fill={YELLOW}/>
  </>
);

/** Books, pencils, and a print of a forecast taped to the glass. */
const Shelf = (
  <>
    <Path d="M216 14H380V142H216Z" fill={PAPER} stroke={DARK} strokeWidth={3}/>
    <Path d="M204 22l24 -18M368 4l24 18" stroke={GLOW} strokeWidth={13}/>
    <Path d="M228 91L234 98L240 101L246 103L252 103L258 98L265 88L271 74L277 64L283 60L289 58L295 58L301 58L307 59L313 60L319 59L325 55L331 47L338 46L344 49L350 54L356 61L362 71L368 83V93L362 83L356 74L350 68L344 64L338 61L331 63L325 70L319 74L313 74L307 74L301 73L295 72L289 72L283 74L277 77L271 85L265 98L258 107L252 112L246 112L240 110L234 107L228 101Z" fill={YELLOW} stroke={DARK} strokeWidth={2}/>
    <Path d="M228 96L234 102L240 106L246 108L252 107L258 103L265 94L271 80L277 71L283 67L289 66L295 65L301 66L307 67L313 68L319 67L325 63L331 56L338 54L344 57L350 61L356 68L362 77L368 88" fill="none" stroke={DARK} strokeWidth={3}/>
    <Path d="M228 128H368" stroke={DARK} strokeWidth={2}/>
    <Path d={rect(22, 168, 126, 22) + rect(34, 148, 104, 18) + rect(18, 122, 116, 24)} fill={DARK}/>
    <Path d="M36 134H54M50 157H64M38 179H60" stroke={YELLOW} strokeWidth={3}/>
    <Path d="M162 190V152H190V190ZM168 150L160 114M176 150V106M183 150L192 120" {...BLACK} strokeWidth={4}/>
  </>
);

/** A window with two panes. On a wide screen there are two such windows, side by side. */
export function LitWindow({ first, second }: { first: ReactNode; second: ReactNode }) {
  const wide = useWide();
  const pair = useRoom(700);
  const rail = <View aria-hidden style={styles.rail}/>;
  if (!pair) {
    return (
      <View style={styles.frame}>
        <View style={styles.pane}><View aria-hidden style={styles.shade}/><View style={styles.text}>{first}</View></View>
        {rail}
        <View style={styles.pane}><View style={styles.text}>{second}</View><Desk height={150}>{Work}</Desk></View>
      </View>
    );
  }
  return (
    <View style={[styles.frame, styles.pair, wide && styles.widePair]}>
      <View style={styles.half}>
        <View style={[styles.pane, styles.grow]}><View aria-hidden style={styles.shade}/><View style={[styles.text, wide && styles.wideText]}>{first}</View></View>
        {rail}
        <View style={styles.pane}><Desk height={wide ? 210 : 150}>{Work}</Desk></View>
      </View>
      <View style={styles.half}>
        <View style={[styles.pane, styles.grow]}><View aria-hidden style={styles.shade}/><View style={[styles.text, wide && styles.wideText]}>{second}</View></View>
        {rail}
        <View style={styles.pane}><Desk height={wide ? 210 : 150}>{Shelf}</Desk></View>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  wall: { backgroundColor: '#4e2418', overflow: 'hidden' },
  stone: { backgroundColor: '#a9b39f', borderWidth: 3, borderColor: DARK, paddingHorizontal: 16, paddingVertical: 8 },
  wider: { marginHorizontal: -8, paddingHorizontal: 24, paddingVertical: 2 },
  frame: { backgroundColor: PAINTS.steel, borderWidth: 3, borderTopWidth: 0, borderBottomWidth: 0, borderColor: DARK, padding: 10, marginHorizontal: 8 },
  pair: { flexDirection: 'row', gap: 14 },
  widePair: { marginHorizontal: 24 },
  half: { flex: 1 },
  pane: { backgroundColor: YELLOW, borderWidth: 3, borderColor: DARK },
  grow: { flexGrow: 1 },
  desk: { borderBottomWidth: 12, borderColor: DARK, paddingTop: 14 },
  rail: { height: 12 },
  shade: { height: 22, backgroundColor: GLOW, borderBottomWidth: 3, borderColor: DARK },
  text: { paddingHorizontal: 14, paddingVertical: 16 },
  wideText: { paddingHorizontal: 28, paddingVertical: 24 },
});
