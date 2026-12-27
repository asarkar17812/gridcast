// What Gridcast is, and what better forecasts could do: for the whole city, and for one person in it.
import { StyleSheet, View } from 'react-native';
import Svg, { Circle, Path } from 'react-native-svg';

import { PAINTS, rect } from '../street/plan';
import { COAL, PALE, PAPER, TEAL, useColors, useWide, YELLOW } from '../theme';
import { Apart } from './apart';
import { Go, Inside, Out, Sub, T } from './basics';

const EDGE = { stroke: COAL, strokeWidth: 2, strokeLinejoin: 'round' } as const;
/** Each stands on the same floor, 44 units down, like the appliances on the receipt. */
const DRAWN = {
  plant: ( // a power plant at work
    <>
      <Path d="M12 44L14 14H20L22 44ZM26 44L28 20H34L36 44Z" fill={PAINTS.brick} {...EDGE}/>
      <Path d="M14 14H20L20.4 20H13.6ZM28 20H34L34.4 26H27.6Z" fill={PAPER} {...EDGE}/>
      <Path d={rect(4, 32, 40, 12)} fill={PAINTS.tan} {...EDGE}/>
      <Path d={rect(9, 36, 6, 4) + rect(21, 36, 6, 4) + rect(33, 36, 6, 4)} fill={YELLOW} stroke={COAL} strokeWidth={1.4}/>
    </>
  ),
  backup: ( // a generator that waits, with its switch
    <>
      <Path d={`${rect(8, 38, 7, 7)}${rect(33, 38, 7, 7)}M31 14V3H40V8H36V14Z`} fill={PAINTS.stone} {...EDGE}/>
      <Path d={rect(4, 14, 40, 26)} fill={PAINTS.steel} {...EDGE}/>
      <Path d="M9 21h12M9 26h12M9 31h12" stroke={COAL} strokeWidth={2.4}/>
      <Path d={rect(27, 19, 12, 16)} fill={PAPER} {...EDGE}/>
      <Path d="M33 31V23" stroke={COAL} strokeWidth={3.4}/>
    </>
  ),
  air: ( // a street tree
    <>
      <Path d={rect(21, 26, 6, 19)} fill={PAINTS.wood} {...EDGE}/>
      <Path d="M24 4C32 3 37 8 36 13C43 15 43 25 36 28C32 32 28 31 24 30C20 31 16 32 12 28C5 25 5 15 12 13C11 8 16 3 24 4Z" fill={PAINTS.leaf} {...EDGE}/>
    </>
  ),
  bill: (
    <>
      <Path d="M10 4H38V42L33.3 38L28.7 42L24 38L19.3 42L14.7 38L10 42Z" fill={PAPER} {...EDGE}/>
      <Path d="M15 12h18M15 18h18M15 24h10" stroke={COAL} strokeWidth={2}/>
      <Path d={rect(28, 27, 5, 5)} fill={YELLOW} stroke={COAL} strokeWidth={1.4}/>
    </>
  ),
  notice: ( // a message on a phone
    <>
      <Path d={rect(11, 2, 26, 42)} fill={PAINTS.trim} {...EDGE}/>
      <Path d={rect(14, 7, 20, 31)} fill={COAL}/>
      <Path d="M24 12L32.5 28H15.5Z" fill={YELLOW} {...EDGE}/>
      <Path d="M24 17.5V22.5M24 24.4V26.4" stroke={COAL} strokeWidth={2.4}/>
      <Path d="M17 33h14" stroke={PAPER} strokeWidth={2}/>
    </>
  ),
  washer: (
    <>
      <Path d={rect(7, 4, 34, 40)} fill={PAINTS.stone} {...EDGE}/>
      <Path d="M7 13H41" {...EDGE}/>
      <Path d={rect(12, 7, 10, 3)} fill={COAL}/>
      <Circle cx={34} cy={8.5} r={1.8} fill={COAL}/>
      <Circle cx={24} cy={28} r={11} fill={PALE} {...EDGE}/>
      <Path d="M15 29Q19.5 25 24 29T33 29A9 9 0 0 1 15 29Z" fill={TEAL}/>
    </>
  ),
};

type Point = [drawn: keyof typeof DRAWN, name: string, text: string];
const CITY: Point[] = [
  ['plant', 'Fewer plants started for nothing', 'A forecast that is too high starts power plants that nobody needs. One that is too low means buying expensive power at short notice.'],
  ['backup', 'Less power kept on standby', 'Rules approved in 2025 let past misses help decide how much backup the grid holds. Smaller misses could mean less of it.'],
  ['air', 'Perhaps cleaner air', 'Plants kept for busy hours tend to emit more sulfur dioxide for the same electricity. Fewer surprises could mean using them less.'],
];
const YOU: Point[] = [
  ['bill', 'A slightly lower bill', 'Con Edison adds no profit to what it pays for electricity, so savings could reach your bill.'],
  ['notice', 'Earlier word on a very hot day', "On June 24, 2025, New Yorkers were asked to use less that same evening. A better forecast could mean more notice. Gridcast isn't better on the busiest days yet."],
  ['washer', 'A better hour for laundry', "You could run the washer outside tomorrow's busiest hours. That helps the grid, but saves most homes no money."],
];

/** Three things on one pavement, each with its name. The words are below it, as in the street on top. */
function Row({ name, points }: { name: string; points: Point[] }) {
  const wide = useWide(), colors = useColors(), high = wide ? 60 : 50;
  return (
    <View style={styles.row}>
      <Sub>{name}</Sub>
      <View role="list" style={wide ? styles.three : styles.one}>
        {points.map(([drawn, title, text], i) => (
          <View key={title} role="listitem" style={[styles.point, wide && styles.third]}>
            <View style={[styles.stands, wide && i < 2 && styles.on, { borderColor: colors.ink }]}>
              <Svg width={high * 48 / 44} height={high} viewBox="0 0 48 44" aria-hidden>{DRAWN[drawn]}</Svg>
              <T kind={wide ? 'phoneSign' : 'strong'} style={styles.name}>{title}</T>
            </View>
            <T>{text}</T>
          </View>
        ))}
      </View>
    </View>
  );
}

/** What Gridcast is, before its scores. */
export function What() {
  const wide = useWide();
  return (
    <Inside style={styles.what}>
      <View style={[styles.both, wide && [styles.two, styles.level]]}>
        <T kind={wide ? 'lead' : 'body'} style={[styles.line, wide && styles.half]}>A computer model that forecasts how much electricity New York City will use in each hour of tomorrow.</T>
        <View style={[styles.words, wide && styles.half]}>
          <Sub>What it improves</Sub>
          <T>The state grid operator's forecast, which helps decide which power plants run tomorrow. Gridcast corrects it with newer weather and electricity data.</T>
        </View>
      </View>
      <Apart/>
      <View style={styles.links}>
        <Go href="/how-it-works">How it works</Go>
        <Go href="/#accuracy">How far off is Gridcast?</Go>
        <Go href="/#better">What better forecasts could do</Go>
        <Go href="/#costs">Costs at home</Go>
      </View>
    </Inside>
  );
}

/** What that could be good for, after its scores. */
export function Purpose() {
  const wide = useWide();
  return (
    <Inside style={[styles.all, wide && styles.wideAll]}>
      <T kind={wide ? 'lead' : 'body'}>None of this has happened: the operator doesn't use Gridcast. Savings would be small.</T>
      <Row name="For all of New York City" points={CITY}/>
      <Row name="For you" points={YOU}/>
      <T kind="small" style={styles.sources}>
        Sources: <Out href="https://doi.org/10.1109/59.801894" inline>a study of forecast errors</Out> (1999), <Out href="https://nyisoviewer.etariff.biz/ViewerDocLibrary/FercOrders/20250702-3042_ER25-1998-000_37303.htm" inline>the federal order on New York's backup</Out> (2025), <Out href="https://www.gao.gov/products/gao-24-106145" inline>a federal report on plants for busy hours</Out> (2024), <Out href="https://www.coned.com/en/accounts-billing/your-bill/how-to-read-your-bill" inline>Con Edison</Out> and <Out href="https://www.governor.ny.gov/news/statement-governor-kathy-hochul-88" inline>the governor's request</Out> (2025).
      </T>
    </Inside>
  );
}

const styles = StyleSheet.create({
  what: { gap: 8 },
  both: { gap: 14 },
  all: { gap: 24 },
  wideAll: { gap: 28 },
  two: { flexDirection: 'row', gap: 72 },
  level: { alignItems: 'baseline' },
  half: { flex: 1 },
  links: { flexDirection: 'row', flexWrap: 'wrap', columnGap: 34 },
  words: { gap: 10, maxWidth: 600 },
  line: { maxWidth: 600 },
  row: { gap: 10 },
  three: { flexDirection: 'row', gap: 40 },
  one: { gap: 22, maxWidth: 600 },
  point: { gap: 10 },
  third: { flex: 1 },
  on: { marginRight: -40 }, // to where the next one stands
  stands: { flexDirection: 'row', alignItems: 'flex-end', gap: 12, borderBottomWidth: 2 },
  name: { flex: 1, paddingBottom: 8 },
  sources: { maxWidth: 784 },
});
