import { usePathname } from 'expo-router';
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { StyleSheet, View, type ViewInstance } from 'react-native';

import { type Hour, type Live as Data, type LiveDay, type Saved, type Scores, useApi, type Year } from '../api';
import { page } from '../page';
import { Accuracy } from '../parts/accuracy';
import { Button, Inside, Out, Part, Quiet, Screen, Section, T, toTop, Waiting } from '../parts/basics';
import { Bill } from '../parts/bill';
import { Curb, Days } from '../parts/days';
import { Purpose, What } from '../parts/purpose';
import { type Column, Table } from '../parts/table';
import { Sights, Where } from '../parts/where';
import { Moment, near, useMoment, useStill } from '../street/moment';
import { about, called, mw, Picture } from '../street/picture';
import { PAPER, useRoom, useScreenKnown, useWide } from '../theme';

const TITLE = "New York City's electricity use right now", LEAD = "Gridcast forecasts tomorrow's use. This is a rough estimate of today's.";
const TAB = "Gridcast: New York City's electricity use right now";
export const generateMetadata = () => page('/', TAB, "How much electricity New York City is using this hour, estimated from public data and the weather. Also: how far off Gridcast's daily forecast is, what better forecasts could do, and what appliances cost at home.");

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
const whole = (text: string) => text.replaceAll(' ', '\u00a0'); // on one line
const columns = (room: boolean): Column[] => [
  ['Hour', (hour) => hour.name, 0.9],
  ['Estimate', (hour) => mw(hour.q50), 1],
  ['Band', (hour) => (room ? whole : String)(`${mw(hour.q05)} to ${mw(hour.q95)}`), 1.7],
  ['Weather', weather, 1.9],
];

function LiveCity({ days, more }: { days: LiveDay[]; more: () => void }) {
  const wide = useWide(), room = useRoom(350), beside = useRoom(1160), still = useStill();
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
  const most = days.some(({ hours }) => hours.some(({ q95 }) => q95 > 7600)) ? 10000 : 8000; // on cool days the picture ends lower, so that the band stands above the roofs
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
      <Picture path="/" title={here ? TITLE : `New York City's electricity use ${today ? 'today' : 'tomorrow'}`} slider={slider}
        lead={today ? LEAD : "A rough estimate. Gridcast's own forecast is usually closer, but stays private."}
        hours={day.hours} peak={day.peak} skies={day} brief least={beside ? 500 : undefined} moment={moment} until={NEVER} shown={SHOWN} still={still} most={most} time={here ? Math.floor(seconds % 3600 / 60) / 60 + now.day.hours[near(now.at, now.day.hours)].clock : undefined}
        when={(at) => { const each = day.hours[near(at, day.hours)]; return `${day.weekday}, ${here && Math.abs(at - now.at) < 0.02 ? time : called(each)}: ${weather(each)}`; }}
        spoken={spoken} onMove={() => setMoved(true)}
        board={{ title: 'Rough estimate', text: `Not Gridcast's forecast: the last three ${day.weekday}s, averaged and adjusted for temperature.`, brief: "Not Gridcast's forecast.", ask: 'How?', asks: 'How is it estimated?' }}/>
      <Curb>
        <View style={wide && styles.row}>
          <Days label="Day" days={named} day={day} onDay={choose}/>
          {!here && <Quiet label="Back to now" color={PAPER} onPress={() => { setChosen(undefined); setMoved(false); slider.current?.focus(); }}/>}
          {wide && <><View style={styles.push}/><Button onRoad label="What is Gridcast?" onPress={more}/></>}
        </View>
        <T aria-live="polite" color={PAPER} style={styles.words}>
          {`${today ? "Today's" : "Tomorrow's"} electricity use should be highest around ${called(peak)}, at about ${about(peak.q50)} megawatts (MW).`}
        </T>
        <Where/>
      </Curb>
      <Inside style={styles.below}>
        <Quiet label={table ? 'Hide the table' : 'All hours as a table'} aria-expanded={table} onPress={() => setTable(!table)}/>
        {table && <Table title={`${day.title}: live estimate, in megawatts`} columns={columns(room)} rows={day.hours} at={hour}/>}
        <View style={styles.text}><Sights/></View>
      </Inside>
    </>
  );
}

/** The street at this hour, while its numbers are on their way or don't come. */
function Street({ year, failed, retry }: { year?: Year; failed: boolean; retry: () => void }) {
  const still = useStill(), known = useScreenKnown(); // the website's page is written in advance, at no hour in particular
  const [clock, month] = useMemo(() => {
    const [mm, , hh] = known ? new Date().toLocaleString('en-US', { timeZone: 'America/New_York', month: 'numeric', day: 'numeric', hour: 'numeric', hourCycle: 'h23' }).split(/\D+/).map(Number) : [6, 1, 12];
    return [hh || 0, mm || 6];
  }, [known]);
  const day = useMemo(() => {
    const { sunrise, sunset, kinds } = year!.months[month - 1];
    return { month, sunrise, sunset, hours: kinds[0].q50.map((q50, at) => ({ name: '', clock: at, q05: q50, q25: q50, q50, q75: q50, q95: q50 })) };
  }, [year, month]);
  const moment = useMemo(() => new Moment(clock), [clock]);
  return (
    <>
      <Picture path="/" title={TITLE} lead={LEAD} hours={day.hours} peak={clock} skies={day} brief bare moment={moment} until={NEVER} shown={SHOWN} still={still}
        when={() => ' '} spoken={() => ''} onMove={() => {}} board={{ title: '', text: '', brief: '', ask: '', asks: '' }}/>
      <Curb><View style={styles.wait}>{failed ? <Waiting failed onRoad retry={retry}/> : <T color={PAPER}>Getting the latest numbers.</T>}</View></Curb>
    </>
  );
}

export default function Live() {
  const wide = useWide(), still = useStill();
  const { data, failed, retry } = useApi<Data>('live');
  const record = useApi<Saved>('record'), scores = useApi<Scores>('scores'), year = useApi<Year>('year');
  const here = usePathname() === '/';
  const again = useCallback(() => { retry(); }, [retry]);
  useEffect(() => { // the weather and the estimate change every hour
    if (!here) return undefined;
    const clock = setInterval(again, 10 * 60 * 1000);
    return () => clearInterval(clock);
  }, [here, again]);
  const current = data && placeOf(data.days, Date.now() / 1000), all = scores.data?.groups[0];
  return (
    <Screen path="/" tab={TAB}>
      {current ? <LiveCity days={data.days} more={() => toTop('/#gridcast', !still)}/> : <Street year={year.data} failed={failed || !!data} retry={retry}/>}
      <Part path="/" name="gridcast"><What/></Part>
      {scores.data && <Part path="/" name="accuracy"><Accuracy scores={scores.data}/></Part>}
      <Part path="/" name="better"><Purpose/></Part>
      {year.data && <Part path="/" name="costs"><Bill home={year.data.home}/></Part>}
      <Inside style={[styles.rest, wide && styles.two]}>
        <View style={[styles.text, wide && styles.half]}>
          <Section>About the live estimate</Section>
          <T>It is much simpler than Gridcast. The real forecasts stay private, because they contain the grid operator's data. {record.data?.last}</T>
        </View>
        <View style={[styles.text, wide && styles.half]}>
          {data && <T>Tested on 2026 with measured temperatures, it missed by {data.miss} megawatts on average{all && `, against Gridcast's ${all.gridcast_mw}`}. Its band held the real number {data.inside}% of the time, but only {data.inside_summer}% in summer. This page uses forecast temperatures, so expect larger misses.</T>}
          <T kind="small">Electricity: <Out href="https://www.eia.gov/electricity/gridmonitor/" inline>U.S. Energy Information Administration</Out>{data && `, published up to ${data.until}`}. Weather: <Out href="https://www.weather.gov/okx/" inline>National Weather Service</Out>, Central Park.</T>
        </View>
      </Inside>
    </Screen>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'flex-end', flexWrap: 'wrap', columnGap: 24, minHeight: 56 },
  words: { minHeight: 26, maxWidth: 1100 },
  wait: { minHeight: 92 },
  below: { paddingTop: 12, gap: 10 },
  rest: { paddingBottom: 48, gap: 10 },
  two: { flexDirection: 'row', alignItems: 'baseline', gap: 72, paddingBottom: 60 },
  half: { flex: 1 },
  text: { gap: 10, maxWidth: 600 },
  push: { flexGrow: 1 },
});
