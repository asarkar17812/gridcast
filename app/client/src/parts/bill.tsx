// What common appliances use and cost, on a receipt like the ones from the corner store.
import type { ReactNode } from 'react';
import { StyleSheet, View } from 'react-native';
import Svg, { Path } from 'react-native-svg';

import type { Year } from '../api';
import { PAINTS, rect } from '../street/plan';
import { COAL, PALE, PAPER, size, TEAL, useRoom, useWide, YELLOW } from '../theme';
import { Inside, Out, Section, T } from './basics';

const EDGE = { stroke: COAL, strokeWidth: 2, strokeLinejoin: 'round' } as const;
const slats = (x: number, y: number, w: number, count: number, gap: number) => Array.from({ length: count }, (_, i) => `M${x} ${y + i * gap}h${w}`).join('');
/** Each stands on the same floor, 44 units down. */
const DRAWN: Record<string, ReactNode> = {
  heater: (
    <>
      <Path d={rect(9, 40, 6, 4) + rect(33, 40, 6, 4)} fill={COAL}/>
      <Path d={rect(6, 12, 36, 28)} fill={PAINTS.steel} {...EDGE}/>
      <Path d={rect(11, 17, 26, 18)} fill={COAL}/>
      <Path d={slats(13, 21, 22, 3, 5)} stroke={PAINTS.amber} strokeWidth={2.6}/>
    </>
  ),
  cooler: (
    <>
      <Path d={rect(4, 4, 40, 40)} fill={PAINTS.brick} {...EDGE}/>
      <Path d={rect(10, 4, 28, 20)} fill={PAINTS.glass} {...EDGE}/>
      <Path d={rect(8, 22, 32, 17)} fill={PAINTS.stone} {...EDGE}/>
      <Path d={slats(12, 27, 15, 3, 4)} stroke={COAL} strokeWidth={1.6}/>
      <Path d={rect(31, 26, 5, 5)} fill={COAL}/>
    </>
  ),
  tank: (
    <>
      <Path d="M18 9V2h-7M30 9V2h7" fill="none" {...EDGE}/>
      <Path d={rect(15, 41, 4, 3) + rect(29, 41, 4, 3)} fill={COAL}/>
      <Path d="M12 13Q12 8 24 8T36 13V41H12Z" fill={PAINTS.stone} {...EDGE}/>
      <Path d="M12 17h24M12 35h24" fill="none" {...EDGE}/>
      <Path d={rect(20, 22, 8, 8)} fill={PAINTS.amber} {...EDGE}/>
    </>
  ),
  dryer: (
    <>
      <Path d={rect(6, 4, 36, 40)} fill={PAINTS.stone} {...EDGE}/>
      <Path d="M6 13h36M11 8.5h8" fill="none" {...EDGE}/>
      <Path d={rect(33, 7, 5, 3)} fill={COAL}/>
      <Path d="M13 28a11 11 0 1 0 22 0a11 11 0 1 0 -22 0" fill={PAINTS.amber} {...EDGE}/>
      <Path d="M19 33q-3 -3 0 -5t0 -5M24 33q-3 -3 0 -5t0 -5M29 33q-3 -3 0 -5t0 -5" fill="none" stroke={COAL} strokeWidth={1.8}/>
    </>
  ),
  washer: (
    <>
      <Path d={rect(6, 4, 36, 40)} fill={PAINTS.trim} {...EDGE}/>
      <Path d="M6 13h36M29 8.5h8" fill="none" {...EDGE}/>
      <Path d={rect(10, 7, 8, 3)} fill={COAL}/>
      <Path d="M13 28a11 11 0 1 0 22 0a11 11 0 1 0 -22 0" fill={PALE} {...EDGE}/>
      <Path d="M13 28q3.7 -4 7.3 0t7.3 0t7.4 0a11 11 0 1 1 -22 0" fill={TEAL} {...EDGE}/>
    </>
  ),
  desktop: (
    <>
      <Path d={rect(34, 10, 12, 34)} fill={PAINTS.steel} {...EDGE}/>
      <Path d="M37.5 16h5M37.5 21h5" fill="none" stroke={PALE} strokeWidth={1.8}/>
      <Path d="M9 43h14M16 35v8" fill="none" {...EDGE} strokeWidth={3}/>
      <Path d={rect(1, 13, 30, 22)} fill={COAL}/>
      <Path d={rect(4, 16, 24, 16)} fill={PALE}/>
      <Path d="M4 28L10 23L17 26L28 20" fill="none" {...EDGE}/>
    </>
  ),
  fridge: (
    <>
      <Path d={rect(12, 2, 24, 42)} fill={PAINTS.trim} {...EDGE}/>
      <Path d="M12 16h24M31 7v5M31 21v9" fill="none" {...EDGE}/>
    </>
  ),
  tv: (
    <>
      <Path d="M16 44h16M24 38v6" fill="none" {...EDGE} strokeWidth={3}/>
      <Path d={rect(2, 11, 44, 27)} fill={COAL}/>
      <Path d={rect(5, 14, 38, 21)} fill={TEAL}/>
      <Path d="M5 35V27L15 19L24 29L31 23L43 35Z" fill={PALE}/>
    </>
  ),
  laptop: (
    <>
      <Path d={rect(9, 16, 30, 21)} fill={COAL}/>
      <Path d={rect(12, 19, 24, 15)} fill={PALE}/>
      <Path d="M12 30L18 25L25 28L36 22" fill="none" {...EDGE}/>
      <Path d="M4 37H44L41 43H7Z" fill={PAINTS.stone} {...EDGE}/>
    </>
  ),
};

const HEADS = [['Appliance', 'name'], ['Electricity', 'kwh'], ['A day', 'day'], ['30 days', 'month']] as const;

export function Bill({ home: { rows, cents, city } }: { home: Year['home'] }) {
  const wide = useWide(), two = useRoom(1150), beside = useRoom(385); // or else the numbers stand below the name
  const paper = (
    <View style={two ? styles.widePaper : wide && styles.onePaper}>
      <View role="table" aria-label="What appliances use and cost" style={[styles.paper, wide && styles.roomy]}>
        <View role="row" style={[styles.row, styles.head]}>
          {beside && <View style={[wide ? styles.wideIcon : styles.icon, styles.none]} aria-hidden/>}
          {HEADS.map(([name, key], i) => (beside || i ? <T key={key} role="columnheader" kind="smallStrong" color={COAL} style={i ? [styles.number, [styles.use, styles.day, styles.month][i - 1], wide && (i === 1 ? styles.wideUse : styles.wideCost), !beside && styles.below] : styles.name}>{name}</T> : null))}
        </View>
        {rows.map((row) => {
          const name = <View role="rowheader" style={beside ? styles.name : styles.whole}><T kind={wide ? 'strong' : 'smallStrong'} color={COAL}>{row.name}</T><T kind="small" color={COAL}>{row.use}</T></View>;
          return (
            <View key={row.key} style={styles.line} role="row">
              {!beside && name}
              <View style={styles.row} role="presentation">
                {beside && <View style={wide ? styles.wideIcon : styles.icon}><Svg width="100%" height="100%" viewBox="0 0 48 46" aria-hidden>{DRAWN[row.key]}</Svg></View>}
                {beside && name}
                <View role="cell" style={[styles.use, wide && styles.wideUse, !beside && styles.below]}>
                  {wide && <View aria-hidden style={styles.room}><View style={[styles.bar, { width: `${100 * row.share}%` }]}/></View>}
                  <T kind={wide ? 'body' : 'small'} color={COAL} style={[styles.number, wide && styles.kwh]}>{row.kwh} kWh</T>
                </View>
                <T role="cell" kind={wide ? 'strong' : 'smallStrong'} color={COAL} numberOfLines={1} style={[styles.number, styles.day, wide && styles.wideCost, !beside && styles.below]}>{row.day}</T>
                <T role="cell" kind={wide ? 'body' : 'small'} color={COAL} numberOfLines={1} style={[styles.number, styles.month, wide && styles.wideCost, !beside && styles.below]}>{row.month}</T>
              </View>
            </View>
          );
        })}
      </View>
      <Svg width="100%" height={12} viewBox="0 0 600 12" preserveAspectRatio="none" aria-hidden style={styles.torn}>
        <Path d={`M1 0${Array.from({ length: 40 }, (_, i) => `L${8.5 + i * 14.95} 10L${Math.min(16 + i * 14.95, 599)} 0`).join('')}`} fill={PAPER} stroke={COAL} strokeWidth={2} strokeLinejoin="round" vectorEffect="non-scaling-stroke"/>
      </Svg>
    </View>
  );
  return (
    <Inside style={[styles.all, wide && styles.wideAll, two && styles.two]}>
      <View style={[styles.words, two && styles.wideWords]}>
        <Section>What electricity costs at home</Section>
        <T>A kilowatt-hour (kWh) costs about {cents}¢ in New York City.</T>
        <T>{city}</T>
        <T>Most homes pay the same price at any hour. But prices are usually highest in summer, when everyone uses more and costlier power plants are added.</T>
        {two && <Sources/>}
      </View>
      {paper}
      {!two && <Sources/>}
    </Inside>
  );
}

const Sources = () => (
  <T kind="small" style={styles.sources}>
    Use: middle values of <Out href="https://data.energystar.gov/" inline>the U.S. government's lists of efficient models</Out>, December 2026. Older ones use more. The space heater is a common 1,500-watt one, and the water heater is the ordinary one in{' '}
    <Out href="https://www.energy.gov/cmei/femp/purchasing-energy-efficient-residential-water-heaters" inline>the U.S. Department of Energy's comparison</Out>. Water heaters and dryers that run on gas use far less electricity. The washer includes heating its water. The computers are on but idle, and games use more. Price: what extra use added to{' '}
    <Out href="https://www.coned.com/-/media/files/coned/documents/rates/electric/average-monthly-electric-bills.pdf" inline>Con Edison's average bills in 2025</Out>, without the fixed monthly charge. Summer prices:{' '}
    <Out href="https://www.eia.gov/energyexplained/electricity/prices-and-factors-affecting-prices.php" inline>U.S. Energy Information Administration</Out>.
  </T>
);

const styles = StyleSheet.create({
  all: { paddingTop: 44, paddingBottom: 48, gap: 18 },
  wideAll: { paddingTop: 60, paddingBottom: 60 },
  two: { flexDirection: 'row', gap: 64, alignItems: 'flex-start' },
  words: { gap: 10, maxWidth: 600 },
  wideWords: { flex: 1 },
  widePaper: { flex: 1.45 },
  onePaper: { width: '100%', maxWidth: 760 },
  sources: { maxWidth: 600 },
  paper: { backgroundColor: PAPER, borderWidth: 2, borderBottomWidth: 0, borderColor: COAL, paddingHorizontal: 12, paddingTop: 10, paddingBottom: 4 },
  roomy: { paddingHorizontal: 24, paddingTop: 16 },
  torn: { marginTop: -1 },
  head: { borderBottomWidth: 2, borderColor: COAL, paddingBottom: 6 },
  line: { paddingVertical: 8, borderBottomWidth: 1, borderColor: '#b9b8a8' },
  row: { flexDirection: 'row', alignItems: 'center', gap: 6 },
  icon: { width: 34, height: 33 },
  wideIcon: { width: 48, height: 46, marginRight: 8 },
  none: { height: 0 },
  name: { flex: 1, minWidth: 0 },
  whole: { flexDirection: 'row', flexWrap: 'wrap', columnGap: 8 },
  use: { width: size(74) },
  wideUse: { width: size(200), flexDirection: 'row', alignItems: 'center', gap: 10 },
  room: { flex: 1, height: 14 },
  bar: { height: 14, minWidth: 3, backgroundColor: YELLOW, borderWidth: 1.5, borderColor: COAL },
  kwh: { width: size(82) },
  day: { width: size(48) },
  month: { width: size(56) },
  wideCost: { width: size(76) },
  below: { flexGrow: 1 },
  number: { textAlign: 'right', fontVariant: ['tabular-nums'] },
});
