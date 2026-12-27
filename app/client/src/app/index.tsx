import { useRef, useState } from 'react';
import { type ScrollViewInstance, StyleSheet, View } from 'react-native';

import { type Examples, type Saved, useApi } from '../api';
import { page } from '../page';
import { Button, Go, Note, Out, Screen, T, Waiting } from '../parts/basics';
import { DayForecast, Tape } from '../parts/day';
import { useColors, useWide } from '../theme';

const TITLE = "New York City's electricity use, one day ahead";
const TAB = `Gridcast: ${TITLE}`;
const LEAD = 'Every morning, Gridcast forecasts how much the city will use in each hour of the next day.';
export const generateMetadata = () => page('/', TAB, LEAD);

function MadeUp() {
  const colors = useColors();
  const wide = useWide();
  const [asked, setAsked] = useState(false);
  return (
    <View style={[styles.tag, { backgroundColor: colors.tag }]}>
      <View style={styles.tagLine}>
        <T kind="smallStrong">An example with made-up numbers.</T>
        {!wide && <Button quiet small label={asked ? 'Close' : 'Why?'} aria-expanded={asked} onPress={() => setAsked(!asked)}/>}
      </View>
      {(wide || asked) && <T kind="small">The real forecasts contain the grid operator's data, which may not be republished. What happened is made up too, by a fixed rule.</T>}
    </View>
  );
}

export default function Forecast() {
  const colors = useColors();
  const wide = useWide();
  const examples = useApi<Examples>('examples');
  const record = useApi<Saved>('record');
  const screen = useRef<ScrollViewInstance>(null);
  const [box, setBox] = useState(0);
  return (
    <Screen ref={screen} tab={TAB} title={TITLE} lead={LEAD}>
      <View style={[styles.box, { backgroundColor: colors.panel, borderColor: colors.line }]} onLayout={(event) => setBox(event.nativeEvent.layout.y)}>
        <Tape/>
        <MadeUp/>
        <View style={styles.inside}>
          {examples.data
            // on a phone the buttons are below the chart, so choosing a day brings the chart back into view
            ? <DayForecast days={examples.data.days} onDay={() => { if (!wide) screen.current?.scrollTo({ y: box, animated: false }); }}/>
            : <Waiting failed={examples.failed} retry={examples.retry}/>}
        </View>
      </View>
      <View style={styles.real}>
        <T>{record.data?.last ?? 'A real forecast is made and saved every morning.'}</T>
        <Go href="/record">See the record</Go>
      </View>
      <View style={[styles.notes, wide && styles.notesWide]}>
        <Note title="Why forecast it" style={wide && styles.half}>
          <T>Power plants need time to start, so the grid operator, which runs New York State's power grid, decides the day before which ones will run.</T>
          <T>If its forecast is too low, it has to buy expensive power at short notice. If it is too high, plants start that are not needed.</T>
        </Note>
        <Note title="How Gridcast does it" style={wide && styles.half}>
          <T>It starts from the grid operator's own forecast. Then it corrects that forecast, using the weather forecast, the city's recent electricity use and what it learned from past misses.</T>
        </Note>
        <Note title="What it does not do" style={wide && styles.half}>
          <T>It covers one city. In the summer of 2026, and in the busiest hours, it was no better than the grid operator's forecast.</T>
          <Go href="/scores">See how far off it was</Go>
        </Note>
        <Note title="Who is behind it" style={wide && styles.half}>
          <T>Gridcast is an independent project by Ayush Sarkar. The grid operator, NYISO, takes no part in it, has not endorsed it and does not use it.</T>
          <Go href="/about">About Gridcast</Go>
          <Out href="https://github.com/asarkar17812/gridcast">Code on GitHub</Out>
        </Note>
      </View>
    </Screen>
  );
}

const styles = StyleSheet.create({
  box: { borderWidth: 1, borderTopWidth: 0 },
  tag: { paddingHorizontal: 16, paddingVertical: 8 },
  tagLine: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', columnGap: 8 },
  inside: { padding: 16 },
  real: { gap: 4, marginTop: 20, maxWidth: 680 },
  notes: { gap: 26, marginTop: 34 },
  notesWide: { flexDirection: 'row', flexWrap: 'wrap', columnGap: 48, rowGap: 32 },
  half: { flexBasis: '45%', flexGrow: 1 },
});
