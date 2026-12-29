import { usePathname } from 'expo-router';
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { StyleSheet, View, type ViewInstance } from 'react-native';

import { type Hour, type Live as Data, type LiveDay, type Scores, useApi, type Year } from '../api';
import { page } from '../page';
import { Accuracy } from '../parts/accuracy';
import { Inside, Out, Part, Quiet, Screen, Steady, T, toTop, Waiting } from '../parts/basics';
import { Bill } from '../parts/bill';
import { Change, Fades } from '../parts/change';
import { Curb, Switch } from '../parts/days';
import { Purpose, What } from '../parts/purpose';
import { type Column, Table } from '../parts/table';
import { Place } from '../parts/where';
import { Moment, near, newYork, useMoment, useStill } from '../street/moment';
import { about, called, cautionOf, mw, Picture, topFor } from '../street/picture';
import { PAPER, useRoom, useScreenKnown, useWide } from '../theme';

const START = "New York City's electricity use ", TITLE = `${START}right now`; // only its end changes
const FORECAST = "Gridcast's forecast, made yesterday. It isn't a measurement.", NEXT = "Gridcast's forecast, made today.";
const BEFORE = "Gridcast's forecast, made yesterday by the earlier model, now the backup. It isn't a measurement."; // on the day on which another model takes over
const ROUGH = "There's no forecast from Gridcast for today. This is a rough estimate from public data.";
const titleOf = (day: 'today' | 'tomorrow') => `${START}${day}`, TITLES = [TITLE, titleOf('today'), titleOf('tomorrow')];
const TAB = "Gridcast forecasts New York City's electricity use";
export const generateMetadata = () => page('/', TAB, 'How much electricity the city is likely to use in each hour of today and tomorrow, drawn over a New York street. A new forecast comes every morning.',
  'preview-live.png', "Lower Manhattan and the Brooklyn Bridge, drawn from midnight to midnight, each hour in its own light. Above them a yellow band: Gridcast's forecast of the city's electricity use for September 18, 2026, made afterward in a test.");

const NEVER = new Moment(0), SHOWN = { outcome: false, normal: false };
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
const columns = (room: boolean, name: string): Column[] => [
  ['Hour', (hour) => hour.name, 0.9],
  [name, (hour) => mw(hour.q50), 1],
  ['Band', (hour) => (room ? whole : String)(`${mw(hour.q05)} to ${mw(hour.q95)}`), 1.7],
  ['Weather', weather, 1.9],
];

function LiveCity({ data: { days, official, next, rough, until }, coolers, more }: { data: Data; coolers?: string; more: () => void }) {
  const wide = useWide(), room = useRoom(350), still = useStill();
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

  const named = days.slice(days.indexOf(now.day));
  const highest = Math.max(...days.flatMap(({ hours }) => hours.map(({ q95 }) => q95))), most = topFor(highest, highest > 7600 ? 10000 : 8000);
  const day = named.find((each) => each.date === chosen) ?? named[0], today = day.date === now.day.date, here = today && !moved;
  useEffect(() => { if (here) moment.glide(now.at, 600); }, [here, now.at, moment]);
  const hour = useMoment(moment, (at) => near(at, day.hours));
  const choose = (date: string) => {
    setChosen(date);
    setMoved(false);
    if (date !== now.day.date) moment.glide(named.find((each) => each.date === date)!.peak, 550);
  };
  const leadOf = ({ date, made, backup }: LiveDay) => (!made ? ROUGH : backup ?? (date !== now.day.date ? NEXT : official && date < '2027' ? BEFORE : FORECAST));
  const leads = [...new Set([FORECAST, NEXT, ...days.map(leadOf)])];
  const said = ({ date, made, hours, peak: top, busy, busy_days }: LiveDay) => `${date === now.day.date ? 'Today' : 'Tomorrow'}'s ${made ? 'forecast' : 'estimate'} for the whole city is highest around ${called(hours[top]).replace('Noon', 'noon')}, at about ${about(hours[top].q50)} megawatts (MW).${coolers ? ` One megawatt runs about ${coolers} window air conditioners.` : ''}${made && busy ? ` ${cautionOf({ busy, busy_days })}` : ''}`;
  const time = clockOf(now.day.hours, seconds);
  const back = <Fades on={!here}><Quiet label="Back to now" color={PAPER} onPress={() => { setChosen(undefined); setMoved(false); slider.current?.focus(); }}/></Fades>;
  return (
    <>
      <Picture path="/" title={here ? TITLE : titleOf(today ? 'today' : 'tomorrow')} titles={TITLES} start={START} leads={leads} slider={slider}
        lead={leadOf(day)} plain={!day.made}
        hours={day.hours} skies={day} moment={moment} until={NEVER} shown={SHOWN} still={still} most={most} time={here ? Math.floor(seconds % 3600 / 60) / 60 + now.day.hours[near(now.at, now.day.hours)].clock : undefined}
        when={(at) => { const each = day.hours[near(at, day.hours)]; return `${here && Math.abs(at - now.at) < 0.02 ? time : called(each)}, ${weather(each)}`; }}
        spoken={spoken} onMove={() => setMoved(true)} label={`${day.made ? "Gridcast's forecast" : 'Rough estimate'} for ${today ? 'today' : 'tomorrow'}`}/>
      <Curb>
        <View style={wide && styles.columns}>
          <View style={wide && [styles.half, styles.row]}>
            {named.length > 1 ? <Switch label="Day" options={named.map(({ date }, i) => [date, i ? 'Tomorrow' : 'Today'] as const)} chosen={day.date} onChoose={choose}/> : next && <T kind="strong" color={PAPER} style={wide && styles.half}>{next}</T>}
          </View>
          <View style={[styles.links, wide && styles.half]}><Quiet label="What is Gridcast?" color={PAPER} onPress={more}/>{back}</View>
        </View>
        <View style={wide ? styles.columns : styles.column}>
          <View style={wide && styles.half}>
            <View style={styles.said}>
              <Steady aria-live="polite" color={PAPER} all={named.map(said)}>{said(day)}</Steady>
              <T kind="small" color={PAPER}>Weather for Central Park, from the <Out href="https://www.weather.gov/okx/" inline color={PAPER}>National Weather Service</Out>.</T>
            </View>
            <Quiet label={table ? 'Hide the table' : 'All hours as a table'} kind="small" color={PAPER} aria-expanded={table} onPress={() => setTable(!table)}/>
          </View>
          <View style={wide && styles.half}><Place/></View>
        </View>
      </Curb>
      <Change mark={table ? 'table' : ''}>{(table || rough) && <Inside style={styles.below}>
        {table && <Table title={`${day.title}: ${day.made ? "Gridcast's forecast" : 'rough estimate'}, in megawatts`} columns={columns(room, day.made ? 'Forecast' : 'Estimate')} rows={day.hours} at={hour}/>}
        {rough && <T style={styles.text}>Today's rough estimate averages the last three {now.day.weekday}s and adjusts for temperature. It uses <Out href="https://www.eia.gov/electricity/gridmonitor/" inline>U.S. government figures</Out> for the city, which run to {until}. {rough}</T>}
      </Inside>}</Change>
    </>
  );
}

/** The street at this hour, while its numbers are on their way or don't come. */
function Street({ year, failed, retry }: { year?: Year; failed: boolean; retry: () => void }) {
  const wide = useWide(), still = useStill(), known = useScreenKnown(); // the website's page is written in advance, at no hour in particular
  const [clock, month] = useMemo(() => {
    const now = known ? newYork() : { month: 6, clock: 12 };
    return [now.clock, now.month];
  }, [known]);
  const day = useMemo(() => {
    const { sunrise, sunset, kinds } = year!.months[month - 1];
    return { month, sunrise, sunset, hours: kinds[0].q50.map((q50, at) => ({ name: '', clock: at, q05: q50, q50, q95: q50 })) };
  }, [year, month]);
  const moment = useMemo(() => new Moment(clock), [clock]);
  return (
    <>
      <Picture path="/" title={TITLE} lead={FORECAST} hours={day.hours} skies={day} bare moment={moment} until={NEVER} shown={SHOWN} still={still}
        when={() => ' '} spoken={() => ''} onMove={() => {}} label=""/>
      <Curb><View style={[styles.wait, wide && styles.wideWait]}>{failed ? <Waiting failed onRoad retry={retry}/> : <T color={PAPER}>Getting the latest numbers.</T>}</View></Curb>
    </>
  );
}

export default function Live() {
  const still = useStill();
  const { data, failed, retry } = useApi<Data>('live');
  const scores = useApi<Scores>('scores'), year = useApi<Year>('year');
  const here = usePathname() === '/';
  const again = useCallback(() => { retry(); }, [retry]);
  useEffect(() => { // the weather changes every hour, and a new forecast comes in the morning
    if (!here) return undefined;
    const clock = setInterval(again, 10 * 60 * 1000);
    return () => clearInterval(clock);
  }, [here, again]);
  const current = data && placeOf(data.days, Date.now() / 1000);
  return (
    <Screen path="/" tab={TAB}>
      {current ? <LiveCity data={data} coolers={year.data?.home.coolers} more={() => toTop('/#gridcast', still ? 'fade' : 'glide')}/> : <Street year={year.data} failed={failed || !!data} retry={retry}/>}
      <Part path="/" name="gridcast" title="What is Gridcast?"><What official={data?.official}/></Part>
      {scores.data && <Part path="/" name="accuracy" title="How far off is Gridcast?"><Accuracy scores={scores.data}/></Part>}
      <Part path="/" name="better" title="What better forecasts could do"><Purpose/></Part>
      {year.data && <Part path="/" name="costs" title="What electricity costs at home"><Bill home={year.data.home}/></Part>}
    </Screen>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'center', minHeight: 48 },
  links: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', columnGap: 16 }, // always there, so that nothing below it jumps
  columns: { flexDirection: 'row', gap: 72 },
  column: { gap: 2 },
  said: { gap: 8, flexGrow: 1 },
  wait: { minHeight: 398 }, // as high as what comes
  wideWait: { minHeight: 208 },
  below: { paddingTop: 24, gap: 12 },
  half: { flex: 1 },
  text: { maxWidth: 600 },
});
