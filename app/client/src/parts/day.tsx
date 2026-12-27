import { useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';
import Svg, { Defs, Path, Pattern, Rect } from 'react-native-svg';

import type { Day, Hour } from '../api';
import { useColors, useWide } from '../theme';
import { Button, T } from './basics';
import { Chart, mw, range } from './chart';

/** Everything below it, down to the end of its box, is made up. */
export function Tape() {
  const colors = useColors();
  return (
    <Svg width="100%" height={12} aria-hidden>
      <Defs>
        <Pattern id="tape" width={40} height={12} patternUnits="userSpaceOnUse">
          <Rect width={40} height={12} fill={colors.gap}/>
          <Path d="M12 0H32L20 12H0Z" fill={colors.stripe}/>
        </Pattern>
      </Defs>
      <Rect width="100%" height={12} fill="url(#tape)"/>
    </Svg>
  );
}

export function DayButtons({ days, day, onDay }: { days: Day[]; day: Day; onDay: (day: Day) => void }) {
  const colors = useColors();
  const wide = useWide();
  return (
    <View role="radiogroup" aria-label="Example day" style={styles.days}>
      {days.map((each) => {
        const chosen = each === day;
        return (
          <Pressable key={each.date} role="radio" aria-checked={chosen} onPress={() => onDay(each)}
            style={({ pressed }) => [styles.day, !wide && styles.halfDay, chosen ? { borderColor: colors.ink, backgroundColor: colors.ink } : { borderColor: colors.line, backgroundColor: pressed ? colors.press : 'transparent' }]}>
            <T kind="strong" color={chosen ? colors.panel : colors.ink} style={styles.dayName}>{each.name}</T>
          </Pressable>
        );
      })}
    </View>
  );
}

function Key({ shown }: { shown: boolean }) {
  const colors = useColors();
  const items = [
    ["Gridcast's forecast", { height: 3, backgroundColor: colors.ours }],
    ['5 in 10 chance', { height: 13, backgroundColor: colors.range50 }],
    ['9 in 10 chance', { height: 13, backgroundColor: colors.range90 }],
    ["Grid operator's forecast", { height: 0, borderTopWidth: 2, borderStyle: 'dashed', borderColor: colors.other }],
    ...(shown ? [
      ['What happened', { height: 2, backgroundColor: colors.ink }],
      ['Outside the light band', { width: 10, height: 10, borderRadius: 5, backgroundColor: colors.out }],
    ] as const : []),
  ] as const;
  return (
    <View style={styles.key}>
      {items.map(([name, look]) => <View key={name} style={styles.keyItem}><View style={[styles.mark, look]}/><T kind="small">{name}</T></View>)}
    </View>
  );
}

function Reading({ day, at, shown }: { day: Day; at: number; shown: boolean }) {
  const wide = useWide();
  const hour = day.hours[at];
  const facts = [
    ['9 in 10 chance of', range(hour.q05, hour.q95)],
    ['5 in 10 chance of', range(hour.q25, hour.q75)],
    ['Grid operator', mw(hour.baseline)],
    ...(shown ? [['What happened', mw(hour.outcome) + (hour.outside ? ', outside' : '')]] : []),
  ];
  return ( // the chart says the same to a screen reader
    <View aria-hidden style={wide ? styles.readingWide : styles.reading}>
      <View>
        <T kind="strong">{hour.name}{at === day.peak ? ', the peak' : ''}</T>
        <T kind="huge">{mw(hour.q50)} <T soft>MW</T></T>
      </View>
      <View style={wide ? styles.factsWide : styles.facts}>
        {facts.map(([name, value]) => <View key={name} style={!wide && styles.fact}><T kind="small" soft>{name}</T><T kind="strong">{value}</T></View>)}
      </View>
    </View>
  );
}

function Hours({ day, at, shown }: { day: Day; at: number; shown: boolean }) {
  const colors = useColors();
  const wide = useWide();
  const columns: [string, (hour: Hour) => string, number][] = [
    ['Hour', (hour) => hour.name, 1.1],
    ['Forecast', (hour) => mw(hour.q50), 1],
    ['9 in 10 chance of', (hour) => range(hour.q05, hour.q95), 1.8],
    ...(wide ? [['5 in 10 chance of', (hour: Hour) => range(hour.q25, hour.q75), 1.8] as [string, (hour: Hour) => string, number]] : []),
    ...(wide ? [['Operator', (hour: Hour) => mw(hour.baseline), 1] as [string, (hour: Hour) => string, number]] : []),
    ...(shown ? [['Happened', (hour: Hour) => mw(hour.outcome), 1.1] as [string, (hour: Hour) => string, number]] : []),
  ];
  return (
    <View role="table" aria-label="All hours, in MW">
      <View role="row" style={[styles.row, { borderColor: colors.line }]}>
        {columns.map(([name, , flex], i) => <T key={name} role="columnheader" kind="small" soft style={[styles.cell, { flex }, i > 0 && styles.number]}>{name}</T>)}
      </View>
      {day.hours.map((hour, i) => (
        <View key={hour.name} role="row" style={[styles.row, { borderColor: colors.line, backgroundColor: i === at ? colors.press : 'transparent' }]}>
          {columns.map(([name, value, flex], j) => (
            <T key={name} role={j ? 'cell' : 'rowheader'} kind={j > 1 ? 'small' : 'smallStrong'} style={[styles.cell, { flex }, j > 0 && styles.number]}>{value(hour)}</T>
          ))}
        </View>
      ))}
    </View>
  );
}

export function DayForecast({ day }: { day: Day }) {
  const wide = useWide();
  const [at, setAt] = useState(day.peak);
  const [shown, setShown] = useState(false);
  const [table, setTable] = useState(false);
  return (
    <>
      <View style={styles.about}>
        <T kind="heading">{day.title}</T>
        <T>{day.note}</T>
        <T>{day.summary}</T>
        <T kind="small" soft>The blue line is the forecast. The city's real use should land in the light band 9 times out of 10. One megawatt (MW) runs about 1,000 room air conditioners.</T>
      </View>
      <Key shown={shown}/>
      <View style={wide ? styles.columns : styles.stack}>
        <View style={wide && styles.main}><Chart day={day} at={at} shown={shown} height={wide ? 360 : 270} onHour={setAt}/></View>
        <Reading day={day} at={at} shown={shown}/>
      </View>
      <View style={[wide ? styles.revealWide : styles.stack, styles.reveal]}>
        <Button main label={shown ? 'Hide what happened' : 'Show what happened'} onPress={() => setShown(!shown)}/>
        <T aria-live="polite" style={styles.verdict}>{shown ? day.verdict : 'Move along the chart to read any hour.'}</T>
      </View>
      <View style={styles.table}>
        <Button quiet label={table ? 'Hide the table' : 'All hours as a table'} aria-expanded={table} onPress={() => setTable(!table)}/>
        {table && <Hours day={day} at={at} shown={shown}/>}
      </View>
    </>
  );
}

const styles = StyleSheet.create({
  days: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  day: { flexGrow: 1, maxWidth: 220, minHeight: 46, paddingHorizontal: 12, borderWidth: 1, borderRadius: 6, alignItems: 'center', justifyContent: 'center' },
  halfDay: { flexBasis: '40%', maxWidth: '100%', paddingVertical: 8 },
  dayName: { textAlign: 'center' },
  about: { gap: 6, marginTop: 22, marginBottom: 14, maxWidth: 680 },
  key: { flexDirection: 'row', flexWrap: 'wrap', columnGap: 18, rowGap: 6, marginBottom: 26 },
  keyItem: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  mark: { width: 20 },
  columns: { flexDirection: 'row', gap: 34 },
  main: { flex: 1 },
  stack: { gap: 14 },
  reading: { gap: 8 },
  readingWide: { width: 190, paddingTop: 20, gap: 12 },
  facts: { flexDirection: 'row', flexWrap: 'wrap', rowGap: 8 },
  factsWide: { gap: 9 },
  fact: { width: '50%' },
  reveal: { marginTop: 18 },
  revealWide: { flexDirection: 'row', alignItems: 'center', gap: 20 },
  verdict: { flexShrink: 1, minHeight: 24 },
  table: { gap: 12, marginTop: 14 },
  row: { flexDirection: 'row', alignItems: 'center', gap: 6, paddingVertical: 6, borderBottomWidth: 1 },
  cell: { minWidth: 0 },
  number: { textAlign: 'right' },
});
