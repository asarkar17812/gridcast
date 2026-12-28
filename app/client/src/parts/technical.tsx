// For readers who know statistics: what goes into Gridcast, how it was tested and what is fixed for 2027. It stays closed
// until somebody opens it, or follows a link to /how-it-works#technical, so that the page stays short for everybody else.
import { useLocalSearchParams, usePathname } from 'expo-router';
import { type ReactNode, type Ref, useEffect, useRef, useState } from 'react';
import { Platform, StyleSheet, View, type ViewInstance } from 'react-native';
import Svg, { Line } from 'react-native-svg';

import { type Method, useApi } from '../api';
import { COAL, DRAWN, PAPER, ROAD, useColors, useRoom, useTextScale, YELLOW } from '../theme';
import { useStill } from '../street/moment';
import { Button, Inside, Out, Part, Quiet, Sub, T, toTop, toView, Unseen } from './basics';
import { Change, CURVE, Opens, Words } from './change';
import { Switch } from './days';
import { AZURE } from './road';
import { type Column, Table } from './table';

const CODE = 'https://github.com/asarkar17812/gridcast/blob/main';
/** Below this, the names stand above what they name. */
const useTwo = () => useRoom(1180);

const FORECAST: [string, string][] = [
  ['Target', 'Hourly electricity load in New York City (NYISO Zone J), in megawatts.'],
  ['Made at', '10 AM New York time the day before, 14 to 37 hours ahead. Forecasts published after 10 AM count as missing, in training too.'],
  ['Output', 'Seven quantiles for each hour, from 5% to 95%. The 50% level is the forecast. The outer two are the edges of the yellow band.'],
  ['Inputs', "NYISO's load forecast and its recent misses, the latest load, weather forecasts by NYISO and the National Weather Service for Central Park, LaGuardia and JFK, NYISO's rooftop solar forecast, and the calendar. In the tests, past load is NYISO's final version, so live results could be slightly worse."],
];

const MODELS: [string, string][] = [
  ['Linear', "Ridge regression on the operator's miss. Its coefficients change smoothly over the hours of the day."],
  ['Boosted trees', 'LightGBM on the same miss, with small trees and strong regularization.'],
  ['Weather-driven', "Ridge regressions, one for each hour, forecast the load from weather, calendar and the latest load. They don't see the operator's forecast. Learned weights then blend the two."],
];

const TEST: [string, string][] = [
  ['Question', 'Is the frozen model better than the simple rule made at the same time?'],
  ['Counts as yes if', 'Average miss and range loss are both lower over the year, each with a 95% interval wholly on the better side. Anything else is reported as not shown.'],
  ['Days that count', 'Those with a complete forecast by the frozen code, whose checksum was on GitHub before the day began. With fewer than 300 of them, the result is reported as incomplete.'],
  ['Final score', 'Made once, on or after March 1, 2028. One interim score, for January to April 2027, may be quoted before. The daily scores decide nothing.'],
];

/** One question of the reader: its name at the left, the answer at the right. */
function Row({ title, text, jump, children }: { title: string; text?: ReactNode; jump: Ref<ViewInstance>; children?: ReactNode }) {
  const wide = useTwo(), colors = useColors();
  return (
    <View ref={jump} tabIndex={-1} style={[styles.row, wide && styles.wideRow, { borderColor: colors.rule }]}>
      <View style={wide ? styles.left : styles.top}><Sub>{title}</Sub>{text && <T>{text}</T>}</View>
      {children && <View style={wide ? styles.right : styles.top}>{children}</View>}
    </View>
  );
}

/** Names with what they mean. */
function Facts({ facts }: { facts: [string, string][] }) {
  const wide = useRoom(620);
  return (
    <View style={styles.facts}>
      {facts.map(([name, text]) => (
        <View key={name} style={wide && styles.fact}><T kind="strong" style={wide && styles.name}>{name}</T><T style={[styles.lines, wide && styles.half]}>{text}</T></View>
      ))}
    </View>
  );
}

const Dashes = () => <Svg width="100%" height={8}><Line x1={0} x2="100%" y1={4} y2={4} stroke={AZURE} strokeWidth={5} strokeDasharray="13 8"/></Svg>;

/** How the forecast is made, as a subway map: two models leave the operator's line, the third meets it later, and all three end in Gridcast's. */
function Lines() {
  const wide = useRoom(1000);
  const ends = [["The grid operator's forecast", 'Two models correct it. The third is blended with it.'], ['Gridcast', 'The plain average of the three, quantile by quantile.']] as const;
  const End = ({ at }: { at: 0 | 1 }) => <View style={[styles.words, wide && styles.across]}><T kind={wide ? 'sign' : 'phoneSign'} color={PAPER}>{ends[at][0]}</T><T color={PAPER}>{ends[at][1]}</T></View>;
  if (wide) {
    return (
      <View style={styles.map}>
        <End at={0}/>
        <View style={styles.columns}>
          {MODELS.map(([name, text], i) => (
            <View key={name} style={[styles.column, i === 2 && styles.third]}>
              {i < 2 && <View aria-hidden style={[styles.along, styles.above, i === 1 && styles.turn]}><Dashes/></View>}
              {i < 2 && <View aria-hidden style={[styles.along, styles.below]}/>}
              <View aria-hidden style={[styles.down, i === 2 && styles.later]}/>
              {i === 2 && <View aria-hidden style={styles.beyond}><Svg width={8} height="100%"><Line x1={4} x2={4} y1={0} y2="100%" stroke={AZURE} strokeWidth={5} strokeDasharray="13 8"/></Svg></View>}
              <View aria-hidden style={[styles.stop, i === 2 ? styles.own : styles.enter]}/>{i === 2 && <View aria-hidden style={[styles.stop, styles.blend]}/>}<View aria-hidden style={[styles.stop, styles.leave]}/>
              <T kind="sign" color={PAPER}>{name}</T><T color={PAPER}>{text}</T>
            </View>
          ))}
        </View>
        <End at={1}/>
      </View>
    );
  }
  const Tracks = ({ on, first, last }: { on?: number; first?: boolean; last?: boolean }) => ( // side by side: one for each model, and the operator's own
    <View aria-hidden style={styles.side}>
      {MODELS.map(([name], i) => (i < 2 || on === 2 || last) && <View key={name} style={[styles.narrow, { left: 4 + 13 * i }, (first || (i === 2 && on === 2)) && styles.starts, last ? styles.stops : styles.through]}/>)}
      {!last && <View style={[styles.narrow, styles.operator, first && styles.starts, on === 2 ? styles.joins : styles.through]}/>}
      {on !== undefined && <View style={[styles.stop, styles.small, styles.begins, { left: 13 * on - 1 }]}/>}
      {on === 2 && <View style={[styles.stop, styles.small, styles.both]}/>}
      {(first || last) && <View style={[styles.meet, { backgroundColor: first ? AZURE : YELLOW }]}/>}
    </View>
  );
  return (
    <View style={[styles.map, styles.mapNarrow]}>
      <View style={styles.leg}><Tracks first/><End at={0}/></View>
      {MODELS.map(([name, text], i) => (
        <View key={name} style={styles.leg}><Tracks on={i}/><View style={styles.words}><T kind="phoneSign" color={PAPER}>{name}</T><T color={PAPER}>{text}</T></View></View>
      ))}
      <View style={styles.leg}><Tracks last/><End at={1}/></View>
    </View>
  );
}

const signed = (x: number, digits = 1) => `${x < 0 ? '−' : ''}${Math.abs(x).toFixed(digits)}`;
const within = ([middle, low, high]: number[], unit: string) => `${signed(middle)}${unit} (${signed(low)}\u00a0to\u00a0${signed(high)})`;
const cut = (values: number[]) => within(values, '%'), megawatts = (values: number[]) => within(values, '\u00a0MW');

/** Results as upright marks, each with its 95% interval as a bar. The strong upright line is no difference. */
function Intervals<Choice extends string>({ title, options, chosen, onChoose, names, rows, from, to, ticks, unit, sides }: {
  title: string; options: readonly (readonly [Choice, string])[]; chosen: Choice; onChoose: (choice: Choice) => void; names: [string, string];
  rows: { name: string; values: number[] }[]; from: number; to: number; ticks: number[]; unit: '%' | 'MW'; sides?: [string, string];
}) {
  const wide = useRoom(900), scale = useTextScale(), still = useStill();
  const travels = Platform.OS === 'web' && !still && ({ transition: `left 550ms ${CURVE}, right 550ms ${CURVE}` } as object); // the same row with other results
  const half = (unit === '%' ? 24 : 14) * scale; // of a number below the chart
  const at = (x: number) => `${(100 * (x - from)) / (to - from)}%` as const, share = (x: number) => (100 * (x - from)) / (to - from);
  return (
    <View style={styles.cuts}>
      <View><Words mark={title}><T kind="strong" color={PAPER}>{title}</T></Words><T kind="small" color={PAPER}>Upright mark: the result. Bar: its 95% interval.</T></View>
      <Switch label="What is compared" options={options} chosen={chosen} onChoose={onChoose}/>
      <View role="table" aria-label={title}>
        <View role="row" style={styles.hidden}>{names.map((name) => <View key={name} role="columnheader"><Unseen>{name}</Unseen></View>)}</View>
        {sides && (
          <View aria-hidden style={wide && styles.lane}>
            {wide && <View style={styles.label}/>}
            <View style={styles.sides}><T kind="small" color={PAPER} style={[styles.worse, { width: at(0) }]}>{sides[0]}</T><T kind="small" color={PAPER} style={styles.better}>{sides[1]}</T></View>
          </View>
        )}
        <Change words mark={rows.map(({ name }) => name).join()}>{rows.map(({ name, values }) => (
          <View key={name} role="row" style={wide ? styles.lane : styles.stacked}>
            <View style={wide ? styles.label : styles.beside}>
              <T role="rowheader" kind={wide ? 'body' : 'small'} color={PAPER} style={!wide && styles.fit}>{name}</T>
              <T role="cell" kind={wide ? 'strong' : 'smallStrong'} color={PAPER} style={[styles.figure, !wide && styles.last]}>{(unit === '%' ? cut : megawatts)(values)}</T>
            </View>
            <View aria-hidden style={[styles.plot, wide && styles.widePlot]}>
              {ticks.map((x) => <View key={x} style={[x ? styles.tick : styles.zero, { left: at(x) }]}/>)}
              <View style={[styles.interval, { left: at(values[1]), right: `${100 - share(values[2])}%` }, travels]}/>
              <View style={[styles.mark, { left: at(values[0]) }, travels]}/>
            </View>
          </View>
        ))}</Change>
        <View aria-hidden style={wide && styles.lane}>
          {wide && <View style={styles.label}/>}
          <View style={[wide && styles.axis, { height: 26 * scale }]}>{ticks.map((x) => <T key={x} kind="small" color={PAPER} style={[styles.number, { left: at(x), width: 2 * half, marginLeft: -half }]}>{signed(x, 0)}{unit === '%' && '%'}</T>)}</View>
        </View>
      </View>
    </View>
  );
}

const LOSSES = [['miss', 'Average miss'], ['loss', 'Range loss']] as const;

/** How much smaller Gridcast's misses are than the simple rule's. */
function Cuts({ kinds }: { kinds: Method['kinds'] }) {
  const [loss, setLoss] = useState<'miss' | 'loss'>('miss');
  return (
    <Intervals title={`How much smaller Gridcast's ${loss === 'miss' ? 'average miss' : 'range loss'} was than the simple rule's, 2026`} options={LOSSES} chosen={loss} onChoose={setLoss}
      names={['Hours', 'Cut, with its 95% interval']} rows={kinds.map((kind) => ({ name: kind.name, values: kind[loss] }))} from={-12} to={12} ticks={[-10, -5, 0, 5, 10]} unit="%" sides={['Rule better', 'Gridcast better']}/>
  );
}

const WAYS = [['inputs', 'By input'], ['models', 'By model']] as const;

/** What each part of the forecast takes off the average miss. */
function Adds({ adds }: { adds: Method['adds'] }) {
  const [way, setWay] = useState<'inputs' | 'models'>('inputs');
  return (
    <>
      <Intervals title={`Megawatts taken off the ${way === 'inputs' ? "operator's" : "simple rule's"} average miss, 2025 and 2026`} options={WAYS} chosen={way} onChoose={setWay}
        names={['Part', 'Gain, with its 95% interval']} rows={adds[way].map(({ name, adds: values }) => ({ name, values }))} from={-2} to={22} ticks={[0, 5, 10, 15, 20]} unit="MW"/>
      <Change words mark={way}><T kind="small" style={styles.lines}><T kind="smallStrong">Further right is better.</T> {way === 'inputs' ? 'The three models were fitted again with every combination of inputs hidden.' : 'Every combination of the three models was averaged.'} Each part has its average gain over every order in which the parts can be added, so the parts add up to the whole. 2026 ends in November.{way === 'inputs' && " Some of the calendar's part is the usual weather of the season."}</T></Change>
    </>
  );
}

const years: Column<Method['years'][number]>[] = [
  ['Year', ({ name }) => (name === '2026' ? '2026, the test' : `${name}, used to build`), 1.6],
  ['Cut in average miss', ({ miss }) => cut(miss), 2], ['Cut in range loss', ({ loss }) => cut(loss), 2], ['In the 90% range', ({ inside_90 }) => `${inside_90}%`, 1.2],
];
const held: Column<Method['held'][number]>[] = [
  ['Expected peak', ({ name }) => name, 2], ['Days', ({ days }) => String(days), 1],
  ...['50%', '80%', '90%'].map((name, i): Column<Method['held'][number]> => [`${name} range`, (row) => `${row.held[i]}%`, 1]),
];
const parts: Column<Method['parts'][number]>[] = [['Forecast', ({ name }) => name, 2.4], ...['2024', '2025', '2026'].map((name, i): Column<Method['parts'][number]> => [name, ({ misses }) => misses[i].toFixed(1), 1])];

const JUMPS = ['Inputs', 'Models', 'Test', 'Years', 'Ranges', 'Each model', 'Each part', '2027 rules', 'Code'];

function Details({ method, hide }: { method: Method; hide: () => void }) {
  const wide = useTwo(), still = useStill();
  const rows = useRef<(ViewInstance | null)[]>([]), jump = (i: number) => (row: ViewInstance | null) => { rows.current[i] = row; };
  const all = method.held[0], busiest = method.held.at(-1)!, [first, low, high] = method.first_rule;
  return (
    <View style={styles.details}>
      {Platform.OS === 'web' && <View role="group" aria-label="Go to" style={styles.jumps}>{JUMPS.map((name, i) => <Quiet key={name} label={name} kind="strong" onPress={() => toView(rows.current[i], still)}/>)}</View>}
      <Row jump={jump(0)} title="Target and inputs"><Facts facts={FORECAST}/></Row>
      <View style={styles.whole}>
        <Row jump={jump(1)} title="Three models, one average" text="All three are fitted again every month, on all days from February 2023 to two days before the month."/>
        <Lines/>
        <View style={wide ? styles.pair : styles.top}>
          <T style={[styles.lines, wide && styles.half]}><T kind="strong">Ranges.</T> Each model also predicts the size of its miss. Past misses, from periods left out of the fit, are divided by their predicted size. The quantiles of those ratios, times the new predicted size, give the range.</T>
          <T style={[styles.lines, wide && styles.half]}><T kind="strong">Caps.</T> The linear model may move the operator's forecast by about 8%, the trees by 6%. The weather-driven one first takes out the operator's mean miss of the last 28 days, and then moves it by at most about the largest step seen in training.</T>
        </View>
      </View>
      <Row jump={jump(2)} title="Against a simple rule" text={`The rule corrects the operator's forecast for its recent misses, which fade out with a half-life of 20 days, and for a quarter of this morning's unusual miss. It is made at the same time as Gridcast, with the same load data. It became the main benchmark a day after the 2026 score was seen. Against the easier rule fixed before, the cut was ${signed(first)}% (${signed(low)} to ${signed(high)}).`}>
        <Cuts kinds={method.kinds}/>
        <T kind="small" style={styles.lines}><T kind="smallStrong">Further right is better.</T> January to November 2026, {method.hours.toLocaleString('en-US')} hours. Peak and busiest hours are as forecast the day before. Average miss is the mean absolute error. Range loss is the pinball loss, averaged over the seven quantiles, which also punishes ranges that are too wide. The intervals come from 4,000 resamples of whole weeks and are slightly too narrow. The rule's ranges are its own misses of the past year by hour of the day, scaled with the square of the day's expected peak.</T>
      </Row>
      <Row jump={jump(3)} title="Three years" text="Each month was forecast from earlier days only. The model was built and chosen on 2024 and 2025, so only 2026 is a test. It was run on December 24, 2026, on days already past, and two small fits had been run on 2026 before. That the model was fixed first rests on the author's word.">
        <Table title="Cuts against the simple rule, and hours inside the 90% range" about="Larger cuts are better. For the range, the closer to 90%, the better. 95% intervals are in parentheses. 2026 ends in November." columns={years} rows={method.years}/>
      </Row>
      <Row jump={jump(4)} title="Does the range hold?" text={<>In 2026 as a whole, nearly: {all.held[2]}% of hours fell inside the 90% range. On the {busiest.days} days expected to be busiest it was {busiest.held[2]}%, and {method.below}% came in below. The operator's forecast ran too high in the busiest hours, and Gridcast's higher still. {method.weakest.month} held only {method.weakest.inside_90}%. In stand-in forecasts for 2010 to 2019, with other weather data, the range held 91% on the busiest days. <Out href={`${CODE}/docs/range_width.md`} inline>Study of the range</Out></>}>
        <Table title="Hours inside each range in 2026" about="The closer to the percentage above the column, the better." columns={held} rows={method.held}/>
      </Row>
      <Row jump={jump(5)} title="Each model alone" text="The average was chosen, narrowly, for its range loss in 2024 and 2025. Alone, the weather-driven model had a smaller average miss in 2024 and 2026, but switching to it after that would mean choosing on the test. Most of the skill is the operator's: in 2025 a plain model without its forecast missed by 50% more than the operator did.">
        <Table title="Average miss in megawatts" about="Lower is better. The operator's forecast is fixed about two and a half hours earlier, with less information." columns={parts} rows={method.parts} at={method.parts.length - 1}/>
      </Row>
      <Row jump={jump(6)} title="What each part adds" text={<>In 2025 and 2026 Gridcast missed by {megawatts(method.adds.whole)} less than the operator, partly because it runs about two and a half hours later. About half of that is a fixed correction: the operator's forecast has a steady error for each hour of the day. Past misses, the operator's other forecasts and the boosted trees add too little to be sure of. 2025 was used to build the model. In 2026 alone the gain was {megawatts(method.adds.tested)}. In June to August of both years it was {megawatts(method.adds.summers)}. <Out href={`${CODE}/docs/what_each_part_adds.md`} inline>Study of the parts</Out></>}>
        <Adds adds={method.adds}/>
      </Row>
      <Row jump={jump(7)} title="The 2027 test" text="The model, its packages and these rules were fixed in December 2026.">
        <Facts facts={TEST}/>
        {method.backup && <T style={styles.lines}>Over the {method.backup.days} days scored so far, the average miss was {method.backup.gridcast} MW for Gridcast's forecast, {method.backup.backup} MW for the backup model and {method.backup.simple_rule} MW for the simple rule. <T kind="strong">Lower is better.</T> The score is unfinished and decides nothing.</T>}
      </Row>
      <Row jump={jump(8)} title="Check it yourself" text="Code, scores and rules are public, with the commands that make these numbers from public data. So is each of Gridcast's own hourly forecasts since late December 2026.">
        <View style={wide && styles.links}>
          <Out href={`${CODE}/docs/load_model.md`}>Model notes and limits</Out>
          <Out href="https://github.com/asarkar17812/gridcast/tree/main/src/gridcast/load_models">Code of the three models</Out>
          <Out href="https://github.com/asarkar17812/gridcast/tree/public-forecast">The hourly forecasts</Out>
          <Out href={`${CODE}/docs/reproduce.md`}>Commands to run it again</Out>
          <Out href={`${CODE}/forecasts/README.md`}>Rules of the 2027 test</Out>
          <Out href={`${CODE}/docs/under_test.md`}>Exactly what is fixed for 2027</Out>
          <Out href={`${CODE}/docs/README.md`}>All studies, including the failed ones</Out>
        </View>
      </Row>
      <View style={styles.end}><Quiet label="Hide the technical details" kind="strong" onPress={hide}/></View>
    </View>
  );
}

export function Technical({ path }: { path: string }) {
  const [open, setOpen] = useState(false), { data } = useApi<Method>('method');
  const still = useStill(), button = useRef<ViewInstance>(null), follows = useRef(false);
  const called = useLocalSearchParams()['#'] === 'technical' && usePathname() === path, shown = open && data !== undefined;
  useEffect(() => {
    if (called) setOpen(true);
    follows.current = called;
  }, [called]);
  useEffect(() => { // who followed a link here begins at the top of the part, which only now is long enough for that
    if (!shown) return;
    if (follows.current) toTop(`${path}#technical`);
    follows.current = false;
  }, [shown, path]);
  const hide = () => toTop(`${path}#technical`, still ? 'fade' : 'glide', () => { // it closes when the reader is back at its top, so that the page doesn't jump
    setOpen(false);
    button.current?.focus();
  });
  return (
    <Part path={path} name="technical" title="For technical readers">
      <Inside style={styles.all}>
        <T style={styles.lines}>You don't need this to follow the forecast. It covers inputs, models, tests, where the ranges fail, and the rules for 2027.</T>
        <Button ref={button} outlined label={open ? 'Hide the technical details' : 'Show the technical details'} aria-expanded={open} onPress={() => setOpen(!open)}/>
        <View style={styles.details}><Opens open={shown}>{data && <Details method={data} hide={hide}/>}</Opens></View>
      </Inside>
    </Part>
  );
}

const styles = StyleSheet.create({
  all: { paddingBottom: 56, gap: 14, alignItems: 'flex-start' },
  details: { alignSelf: 'stretch' },
  lines: { maxWidth: 600 },
  jumps: { flexDirection: 'row', flexWrap: 'wrap', columnGap: 22 },
  end: { marginTop: 22 },
  links: { flexDirection: 'row', flexWrap: 'wrap', columnGap: 34, marginTop: -8 },
  row: { borderTopWidth: 1.5, paddingTop: 16, marginTop: 26, gap: 16 },
  wideRow: { flexDirection: 'row', gap: 72, paddingTop: 20, marginTop: 40 },
  top: { gap: 10 },
  left: { width: 340, gap: 10 },
  right: { flex: 1, gap: 14 },
  facts: { gap: 14 },
  fact: { flexDirection: 'row', gap: 20 },
  name: { width: 140, flexShrink: 0 },
  whole: { gap: 18 },
  pair: { flexDirection: 'row', gap: 72 },
  half: { flex: 1 },
  map: { ...DRAWN, backgroundColor: ROAD, paddingHorizontal: 28, paddingVertical: 24 },
  mapNarrow: { paddingHorizontal: 14, paddingTop: 18, paddingBottom: 0 },
  words: { flex: 1, gap: 6, paddingBottom: 20 },
  across: { flexDirection: 'row', alignItems: 'baseline', gap: 14, paddingBottom: 0 },
  columns: { flexDirection: 'row', gap: 36, marginTop: 22, marginBottom: 24 },
  column: { flex: 1, paddingLeft: 42, paddingTop: 28, paddingBottom: 34, gap: 6 },
  third: { paddingLeft: 62 },
  along: { position: 'absolute', left: 11, right: -47, height: 8 }, // to the next column's line
  above: { top: -4 },
  turn: { right: -72 }, // to where the operator's line goes down, in the last column
  below: { bottom: -4, backgroundColor: YELLOW },
  down: { position: 'absolute', left: 7, top: 0, bottom: 0, width: 8, backgroundColor: PAPER },
  later: { top: 42 },
  beyond: { position: 'absolute', left: 32, top: -2.5, bottom: 34, width: 8 },
  stop: { position: 'absolute', left: 0, width: 22, height: 22, borderRadius: 11, backgroundColor: '#ffffff', borderWidth: 4, borderColor: COAL },
  enter: { top: -11 },
  own: { top: 31 },
  blend: { bottom: 26, width: 47 },
  leave: { bottom: -11 },
  leg: { flexDirection: 'row', gap: 14 },
  side: { width: 53 },
  narrow: { position: 'absolute', top: 0, width: 6, backgroundColor: PAPER },
  operator: { left: 43, backgroundColor: AZURE },
  starts: { top: 8 },
  through: { bottom: 0 },
  joins: { bottom: 14 },
  stops: { height: 10 },
  small: { width: 16, height: 16, borderRadius: 8, borderWidth: 3 },
  begins: { top: 2 },
  both: { bottom: 8, left: 25, width: 29 },
  meet: { position: 'absolute', top: 1, left: 0, width: 53, height: 18, borderRadius: 9, borderWidth: 3, borderColor: COAL, zIndex: 1 },
  cuts: { ...DRAWN, backgroundColor: ROAD, padding: 16, gap: 12 },
  hidden: { position: 'absolute' },
  lane: { flexDirection: 'row', alignItems: 'stretch', gap: 18 },
  stacked: { paddingTop: 8 },
  label: { width: 236, paddingVertical: 8 },
  beside: { flexDirection: 'row', justifyContent: 'space-between', gap: 10 },
  fit: { flexShrink: 1 },
  last: { textAlign: 'right' },
  figure: { fontVariant: ['tabular-nums'] },
  sides: { flex: 1, flexDirection: 'row' },
  worse: { textAlign: 'right', paddingRight: 12 },
  better: { paddingLeft: 12 },
  plot: { height: 30 },
  widePlot: { flex: 1, height: 'auto' },
  tick: { position: 'absolute', top: 0, bottom: 0, width: 1.5, marginLeft: -0.75, backgroundColor: PAPER, opacity: 0.3 },
  zero: { position: 'absolute', top: 0, bottom: 0, width: 4, marginLeft: -2, backgroundColor: PAPER },
  interval: { position: 'absolute', top: '50%', height: 6, marginTop: -3, backgroundColor: YELLOW, outlineWidth: 2, outlineStyle: 'solid', outlineColor: COAL },
  mark: { position: 'absolute', top: '50%', width: 9, height: 22, marginTop: -11, marginLeft: -4.5, backgroundColor: YELLOW, borderWidth: 2, borderColor: COAL },
  axis: { flex: 1 },
  number: { position: 'absolute', top: 4, textAlign: 'center' },
});
