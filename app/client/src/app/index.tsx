import { useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { type Examples, useApi } from '../api';
import { Note, Out, Screen, T, Waiting } from '../parts/basics';
import { DayButtons, DayForecast, Tape } from '../parts/day';
import { useColors, useWide } from '../theme';

const TAB = 'Gridcast';
export const generateMetadata = () => ({
  title: TAB, description: 'A daily forecast of how much electricity New York City will use in each hour of the next day.',
});

export default function Forecast() {
  const colors = useColors();
  const wide = useWide();
  const { data, failed, retry } = useApi<Examples>('examples');
  const [chosen, setChosen] = useState<string>();
  const day = data?.days.find((each) => each.date === chosen) ?? data?.days[0];
  return (
    <Screen tab={TAB} title="New York City's electricity use, one day ahead"
      lead="Every morning, Gridcast forecasts how much electricity the city will use in each hour of the next day. It gives a range as well, because the exact number is never certain.">
      <View style={[styles.box, { backgroundColor: colors.panel, borderColor: colors.line }]}>
        <Tape/>
        <View style={[styles.tag, { backgroundColor: colors.tag }]}>
          <T kind="small"><T kind="smallStrong">Examples with made-up numbers,</T> including what happened. The real forecasts contain the grid operator's data, which may not be republished.</T>
        </View>
        <View style={styles.inside}>
          {data && day
            ? <><DayButtons days={data.days} day={day} onDay={(next) => setChosen(next.date)}/><DayForecast key={day.date} day={day}/></>
            : <Waiting failed={failed} retry={retry}/>}
        </View>
      </View>
      <View style={[styles.notes, wide && styles.notesWide]}>
        <View style={wide && styles.half}>
          <Note title="Why forecast it">
            <T>Power plants need time to start. The grid operator, which runs New York State's power grid, plans the day before which ones will run, based on how much electricity it expects people to use.</T>
            <T>If the guess is too low, extra plants must start at short notice, which costs more. If it is too high, some plants run for nothing.</T>
          </Note>
        </View>
        <View style={wide && styles.half}>
          <Note title="How Gridcast does it">
            <T>It starts from the grid operator's own forecast. Then it corrects that forecast, using the weather forecast, the city's recent electricity use and what it learned from past misses.</T>
          </Note>
        </View>
        <View style={wide && styles.half}>
          <Note title="What it does not do">
            <T>It covers one city. In the busiest hours of 2026 it was no better than the grid operator's forecast.</T>
          </Note>
        </View>
        <View style={wide && styles.half}>
          <Note title="Who is behind it">
            <T>Gridcast is an independent project. The grid operator, NYISO, takes no part in it and has not endorsed it.</T>
            <Out href="https://github.com/asarkar17812/gridcast">All of its code is on GitHub</Out>
          </Note>
        </View>
      </View>
    </Screen>
  );
}

const styles = StyleSheet.create({
  box: { borderWidth: 1, borderTopWidth: 0 },
  tag: { paddingHorizontal: 16, paddingVertical: 10 },
  inside: { padding: 16 },
  notes: { gap: 26, marginTop: 34 },
  notesWide: { flexDirection: 'row', flexWrap: 'wrap', columnGap: 48, rowGap: 32 },
  half: { flexBasis: '45%', flexGrow: 1 },
});
