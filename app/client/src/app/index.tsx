import { useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { type Examples, useApi } from '../api';
import { Screen, T, Waiting } from '../parts/basics';
import { DayButtons, DayForecast, Tape } from '../parts/day';
import { useColors } from '../theme';

const TAB = 'Gridcast';
export const generateMetadata = () => ({
  title: TAB, description: 'How much electricity New York City will use, forecast a day ahead with honest ranges.',
});

export default function Forecast() {
  const colors = useColors();
  const { data, failed, retry } = useApi<Examples>('examples');
  const [chosen, setChosen] = useState<string>();
  const day = data?.days.find((each) => each.date === chosen) ?? data?.days.find((each) => each.date === '2026-07-15') ?? data?.days[0];
  return (
    <Screen tab={TAB} title="How much electricity will New York City use tomorrow?" lead="Gridcast answers every morning, hour by hour, and says how sure it is.">
      <View style={[styles.box, { backgroundColor: colors.panel, borderColor: colors.line }]}>
        <Tape/>
        <View style={[styles.tag, { backgroundColor: colors.tag }]}>
          <T kind="small"><T kind="smallStrong">Made-up days.</T> The real forecasts use the grid operator's data, which may not be shown.</T>
        </View>
        <View style={styles.inside}>
          {data && day
            ? <><DayButtons days={data.days} day={day} onDay={(next) => setChosen(next.date)}/><DayForecast key={day.date} day={day}/></>
            : <Waiting failed={failed} retry={retry}/>}
        </View>
      </View>
    </Screen>
  );
}

const styles = StyleSheet.create({
  box: { borderWidth: 1, borderTopWidth: 0 },
  tag: { paddingHorizontal: 16, paddingVertical: 10 },
  inside: { padding: 16 },
});
