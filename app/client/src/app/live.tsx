import { usePathname } from 'expo-router';
import { useCallback, useEffect, useRef, useState } from 'react';
import { StyleSheet, View, type ViewInstance } from 'react-native';

import { type Hour, type Live, type LiveDay, type Saved, type Scores, useApi } from '../api';
import { page } from '../page';
import { Go, Inside, Out, Quiet, Screen, T, Waiting } from '../parts/basics';
import { Curb, Days } from '../parts/days';
import { type Column, Table } from '../parts/table';
import { Moment, useMoment, useStill } from '../street/moment';
import { about, called, mw, Picture } from '../street/picture';
import { near } from '../street/scene';
import { PAPER, useWide } from '../theme';

const TITLE = 'New York City right now';
const TAB = "New York City's electricity use right now, estimated | Gridcast";
export const generateMetadata = () => page('/live', TAB, "A rough estimate of New York City's electricity use this hour, from public data and the weather. It is not Gridcast's own forecast.");

const NEVER = new Moment(0), SHOWN = { outcome: false, operator: false };
/** The day and the place on its scale at this moment. A number belongs to the middle of its hour. */
function placeOf(days: LiveDay[], seconds: number) {
  const day = days.find(({ hours }) => seconds >= hours[0].start! && seconds < hours.at(-1)!.start! + 3600);
  return day && { day, at: Math.max(0, Math.min((seconds - day.hours[0].start!) / 3600 - 0.5, day.hours.length - 1)) };
}

/** The clock in New York, wherever the reader is: every hour of the day says when it starts. */
function clockOf(hours: Hour[], seconds: number) {
  const hour = hours.find(({ start }) => seconds < start! + 3600) ?? hours[0];
  return hour.name.replace(' ', `:${String(Math.floor((seconds - hour.start!) / 60) % 60).padStart(2, '0')} `);
}

const spoken = (hour: Hour) => `${hour.name}: about ${about(hour.q50)} megawatts, likely ${about(hour.q05)} to ${about(hour.q95)}, ${hour.degrees} degrees${hour.words ? `, ${hour.words.toLowerCase()}` : ''}`;
const weather = (hour: Hour) => `${hour.degrees}°F${hour.words ? `, ${hour.words.toLowerCase()}` : ''}`;
const columns: Column[] = [
  ['Hour', (hour) => hour.name, 0.9],
  ['Estimate', (hour) => mw(hour.q50), 1],
  ['Band', (hour) => `${mw(hour.q05)} to ${mw(hour.q95)}`, 1.7],
  ['Weather', weather, 1.9],
];

function LiveCity({ days }: { days: LiveDay[] }) {
  const wide = useWide(), still = useStill();
  const [seconds, setSeconds] = useState(() => Date.now() / 1000);
  const now = placeOf(days, seconds)!;
  const [moment] = useState(() => new Moment(now.at));
  const [chosen, setChosen] = useState<string>(); // another day than today
  const [moved, setMoved] = useState(false);
  const [table, setTable] = useState(false);
  const slider = useRef<ViewInstance>(null);
  useEffect(() => { moment.still = still; }, [moment, still]);
  useEffect(() => () => moment.stop(), [moment]);
  useEffect(() => {
    const clock = setInterval(() => setSeconds(Date.now() / 1000), 10000);
    return () => clearInterval(clock);
  }, []);

  const named = days.slice(days.indexOf(now.day)).map((each, i) => ({ ...each, name: i ? 'Tomorrow' : 'Today' }));
  const day = named.find((each) => each.date === chosen) ?? named[0], today = day.date === now.day.date, here = today && !moved;
  useEffect(() => { if (here) moment.glide(now.at, 600); }, [here, now.at, moment]);
  const hour = useMoment(moment, (at) => near(at, day.hours));
  const choose = (next: LiveDay) => {
    setChosen(next.date);
    setMoved(false);
    if (next.date !== now.day.date) moment.glide(next.peak, 550);
  };
  const peak = day.hours[day.peak];
  const time = clockOf(now.day.hours, seconds);
  return (
    <>
      <Picture path="/live" title={today ? TITLE : 'New York City tomorrow'} slider={slider}
        lead={today ? `${day.title}, ${time}. ${weather(day.hours[near(now.at, day.hours)])} in Central Park.` : `${day.title}. ${weather(peak)} in Central Park around ${called(peak)}.`}
       
        hours={day.hours} skies={day as never} moment={moment} until={NEVER} shown={SHOWN} still={still}
        when={(at) => (here && Math.abs(at - now.at) < 0.02 ? time : `${today ? '' : `${day.weekday}, `}${called(day.hours[near(at, day.hours)])}`) + ", not Gridcast's forecast"}
        spoken={spoken} onMove={() => setMoved(true)}
        board={{ title: 'Rough estimate', text: `Not Gridcast's forecast: the last three ${day.weekday}s, averaged and adjusted for temperature.`, ask: 'How?', asks: 'How is it estimated?' }}/>
      <Curb>
        <View style={wide && styles.row}>
          <Days label="Day" days={named} day={day} onDay={choose}/>
          {!here && <Quiet label="Back to now" color={PAPER} onPress={() => { setChosen(undefined); setMoved(false); slider.current?.focus(); }}/>}
        </View>
        <T aria-live="polite" color={PAPER} style={styles.words}>
          {`${today ? "Today's" : "Tomorrow's"} electricity use should be highest around ${called(peak)}, at about ${about(peak.q50)} megawatts (MW). Each lit window is ${wide ? 50 : 100} MW.`}
        </T>
      </Curb>
      <Inside style={styles.below}>
        <Quiet label={table ? 'Hide the table' : 'All hours as a table'} aria-expanded={table} onPress={() => setTable(!table)}/>
        {table && <Table title={`${day.title}: live estimate, in megawatts`} columns={columns} hours={day.hours} at={hour}/>}
      </Inside>
    </>
  );
}

export default function LiveScreen() {
  const wide = useWide();
  const { data, failed, retry } = useApi<Live>('live');
  const record = useApi<Saved>('record'), scores = useApi<Scores>('scores');
  const here = usePathname() === '/live';
  const again = useCallback(() => { retry(); }, [retry]);
  useEffect(() => { // the weather and the estimate change every hour
    if (!here) return undefined;
    const clock = setInterval(again, 10 * 60 * 1000);
    return () => clearInterval(clock);
  }, [here, again]);
  const current = data && placeOf(data.days, Date.now() / 1000);
  if (!current) return <Screen path="/live" tab={TAB}><Inside style={styles.waiting}><T kind={wide ? 'title' : 'phoneTitle'}>{TITLE}</T><Waiting failed={failed || !!data} retry={retry}/></Inside></Screen>;
  const all = scores.data?.groups[0];
  return (
    <Screen path="/live" tab={TAB}>
      <LiveCity days={data.days}/>
      <Inside style={[styles.rest, wide && styles.two]}>
        <View style={[styles.text, wide && styles.half]}>
          <T kind="heading">Not Gridcast's own forecast</T>
          <T>{record.data?.last} It stays private, because it contains the grid operator's data.</T>
          <Go href="/record">See the record</Go>
        </View>
        <View style={[styles.text, wide && styles.half]}>
          <T kind="heading">How far off is it?</T>
          <T>Tested on 2026 with measured temperatures, this estimate missed by {data.miss} megawatts on average{all && `, against Gridcast's ${all.gridcast_mw}`}. Its band held {data.inside}% of the hours, but only {data.inside_summer}% in summer. Here it also relies on forecast temperatures, so expect a little worse.</T>
          <T kind="small">Electricity: <Source href="https://www.eia.gov/electricity/gridmonitor/">U.S. Energy Information Administration</Source>, published up to {data.until}. Weather: <Source href="https://www.weather.gov/okx/">National Weather Service</Source>.</T>
        </View>
      </Inside>
    </Screen>
  );
}

const Source = ({ href, children }: { href: string; children: string }) => <Out href={href} inline>{children}</Out>;

const styles = StyleSheet.create({
  waiting: { paddingTop: 8 },
  row: { flexDirection: 'row', alignItems: 'flex-end', flexWrap: 'wrap', columnGap: 24, minHeight: 56 },
  words: { minHeight: 26, maxWidth: 1100 },
  below: { paddingTop: 12 },
  rest: { paddingTop: 26, paddingBottom: 52, gap: 36 },
  two: { flexDirection: 'row', gap: 72 },
  half: { flex: 1 },
  text: { gap: 10, maxWidth: 620 },
});
