import { useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';
import Svg, { Defs, Path, Pattern, Rect } from 'react-native-svg';

import type { Day, Hour } from '../api';
import { useColors, useWide } from '../theme';
import { Button, T } from './basics';
import { about, Chart, mw, range, type Shown } from './chart';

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

function Choice({ name, chosen, onPress }: { name: string; chosen: boolean; onPress: () => void }) {
  const colors = useColors();
  const wide = useWide();
  return (
    <Pressable role="radio" aria-checked={chosen} onPress={onPress}
      style={({ pressed }) => [styles.day, !wide && styles.halfDay, chosen ? { borderColor: colors.ink, backgroundColor: colors.ink } : { borderColor: colors.control, backgroundColor: pressed ? colors.press : 'transparent' }]}>
      <T kind="strong" color={chosen ? colors.panel : colors.ink} style={styles.dayName}>{name}</T>
    </Pressable>
  );
}

function DayButtons({ days, day, onDay }: { days: Day[]; day: Day; onDay: (day: Day) => void }) {
  const wide = useWide();
  const [more, setMore] = useState(false);
  return (
    <View style={wide && styles.daysOnTop}>
      <View role="radiogroup" aria-label="Example day" style={styles.days}>
        {days.filter((each) => more || !each.odd).map((each) => <Choice key={each.date} name={each.name} chosen={each === day} onPress={() => onDay(each)}/>)}
      </View>
      {!day.odd && <Button quiet label={more ? 'Fewer days' : 'More days'} aria-expanded={more} onPress={() => setMore(!more)}/>}
    </View>
  );
}

/** The chosen hour in numbers. The chart says the same to a screen reader. */
function Reading({ hour, shown }: { hour: Hour; shown: Shown }) {
  const wide = useWide();
  const more = [
    ['Blue band', range(hour.q05, hour.q95)],
    ...(shown.outcome ? [['What happened', about(hour.outcome) + (hour.outside ? ', outside' : '')]] : []),
    ...(shown.operator ? [['Grid operator', about(hour.baseline)]] : []),
  ];
  if (!wide) {
    return (
      <T aria-hidden style={styles.reading}>
        <T kind="strong">{hour.name}: about {about(hour.q50)} MW. </T>{more.map(([name, value]) => `${name}: ${value}.`).join(' ')}
      </T>
    );
  }
  return (
    <View aria-hidden style={styles.panel}>
      <View>
        <T kind="strong">{hour.name}, about</T>
        <T kind="huge">{about(hour.q50)} <T soft>MW</T></T>
      </View>
      {more.map(([name, value]) => <View key={name}><T kind="small" soft>{name}</T><T kind="strong">{value}</T></View>)}
    </View>
  );
}

function Hours({ day, at, shown }: { day: Day; at: number; shown: Shown }) {
  const colors = useColors();
  const wide = useWide();
  type Column = [name: string, value: (hour: Hour) => string, flex: number];
  const columns: Column[] = [
    ['Hour', (hour) => hour.name, 1.1],
    ['Forecast', (hour) => mw(hour.q50), 1],
    ...(wide ? [['Inner band', (hour) => range(hour.q25, hour.q75, mw), 1.8] satisfies Column] : []),
    ['Blue band', (hour) => range(hour.q05, hour.q95, mw), 1.8],
    ...(wide ? [['Grid operator', (hour) => mw(hour.baseline), 1.2] satisfies Column] : []),
    ...(shown.outcome ? [['Happened', (hour) => mw(hour.outcome), 1.1] satisfies Column] : []),
  ];
  return (
    <View role="table" aria-label="All hours, in megawatts">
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

/** One example day: the chart first, and everything else below it. On a wide screen the days are on top. */
export function DayForecast({ days, onDay }: { days: Day[]; onDay: () => void }) {
  const wide = useWide();
  const [date, setDate] = useState(days[0].date);
  const [picked, setPicked] = useState<number>(); // until an hour is picked, the busiest one shows
  const [shown, setShown] = useState<Shown>({ outcome: false, operator: false });
  const [table, setTable] = useState(false);
  const day = days.find((each) => each.date === date) ?? days[0];
  const at = picked ?? day.peak;
  const choose = (next: Day) => {
    setDate(next.date);
    setPicked(undefined);
    setShown({ ...shown, outcome: false });
    onDay();
  };
  const buttons = <DayButtons days={days} day={day} onDay={choose}/>;
  return (
    <>
      {wide && buttons}
      <View aria-live="polite" style={styles.about}>
        <T kind="heading">{day.title}</T>
        <T>{day.note} The real number should land in the blue band 9 times out of 10 (90%).</T>
      </View>
      <View style={wide && styles.columns}>
        <View style={wide && styles.main}><Chart day={day} at={at} shown={shown} height={wide ? 360 : 230} onHour={setPicked}/></View>
        <Reading hour={day.hours[at]} shown={shown}/>
      </View>
      <View style={[styles.reveal, wide && styles.revealWide]}>
        <Button main label={shown.outcome ? 'Hide what happened' : 'Show what happened'} onPress={() => setShown({ ...shown, outcome: !shown.outcome })}/>
        <T aria-live="polite" style={styles.verdict}>{shown.outcome ? day.verdict : 'Move along the chart to read any hour.'}</T>
      </View>
      {day.caution && <T style={styles.caution}>{day.caution}</T>}
      {!wide && <View style={styles.daysBelow}><T kind="strong">Another day</T>{buttons}</View>}
      <View style={wide && styles.linksWide}>
        <Button quiet label={shown.operator ? "Hide the grid operator's line" : 'Compare with the grid operator'} aria-expanded={shown.operator} onPress={() => setShown({ ...shown, operator: !shown.operator })}/>
        <Button quiet label={table ? 'Hide the table' : 'All hours as a table'} aria-expanded={table} onPress={() => setTable(!table)}/>
      </View>
      {shown.operator && <T style={styles.caution}>The dashed line is the grid operator's forecast, which Gridcast starts from and corrects. Here it is made up too.</T>}
      {table && <Hours day={day} at={at} shown={shown}/>}
      <View style={styles.small}>
        <T kind="small" soft>{day.summary}</T>
        <T kind="small" soft>One megawatt (MW) runs roughly 1,000 to 3,000 window air conditioners.</T>
        <T kind="small" soft>The stronger blue in the middle is the inner band. The real number should land there 5 times out of 10.</T>
      </View>
    </>
  );
}

const styles = StyleSheet.create({
  days: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  day: { minHeight: 46, paddingHorizontal: 18, borderWidth: 1, borderRadius: 6, alignItems: 'center', justifyContent: 'center' },
  halfDay: { flexBasis: '40%', flexGrow: 1, paddingHorizontal: 10, paddingVertical: 8 },
  dayName: { textAlign: 'center' },
  daysOnTop: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', columnGap: 20, marginBottom: 20 },
  daysBelow: { gap: 8, marginTop: 22 },
  about: { gap: 4, marginBottom: 18, maxWidth: 680 },
  columns: { flexDirection: 'row', gap: 34 },
  main: { flex: 1 },
  reading: { marginTop: 12 },
  panel: { width: 190, paddingTop: 20, gap: 12 },
  reveal: { gap: 12, marginTop: 14 },
  revealWide: { flexDirection: 'row', alignItems: 'center', gap: 20, marginTop: 18 },
  verdict: { flexShrink: 1, minHeight: 24, maxWidth: 680 },
  caution: { marginTop: 12, maxWidth: 680 },
  linksWide: { marginTop: 10, flexDirection: 'row', flexWrap: 'wrap', columnGap: 32 },
  small: { gap: 4, marginTop: 14, maxWidth: 680 },
  row: { flexDirection: 'row', alignItems: 'center', gap: 6, paddingVertical: 6, borderBottomWidth: 1 },
  cell: { minWidth: 0 },
  number: { textAlign: 'right' },
});
