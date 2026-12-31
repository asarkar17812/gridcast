// Below the map: how likely it is that people report an outage, beside the usual chance, and the large outages of past years. A house stands for
// the days, and a dark window with a candle for a day with such reports or outages.
import { memo, type ReactNode, useLayoutEffect, useRef, useState } from 'react';
import { Pressable, StyleSheet, View, type ViewInstance } from 'react-native';
import Svg, { Circle, G, Line, Path, Rect, Text } from 'react-native-svg';

import type { Chances as Day, Outages, Past } from '../api';
import { face } from '../fonts';
import { hold, Inside, Out, Sub, T } from '../parts/basics';
import { Words } from '../parts/change';
import { Switch } from '../parts/days';
import { COAL, DRAWN, PAPER, useColors, useWalls, useWide } from '../theme';
import { type Area, areaOf, BOROUGHS } from './areas';

const LAMP = '#ffdfa9', OUT = '#1b2c30', FLAME = '#ffc56b', n = (value: number) => Math.round(value * 10) / 10;
const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
type Pane = [x: number, y: number, w: number, h: number];
const lit = ([x, y, w, h]: Pane) => `M${x} ${y}h${w}v${h}h${-w}z`, bar = ([x, y, w, h]: Pane) => `M${x} ${n(y + h / 2)}h${w}`;
const wax = ([x, y, w, h]: Pane) => `M${n(x + w / 2 - 1.8)} ${n(y + h - 1)}v${n(-h * 0.36)}h3.6v${n(h * 0.36)}z`, flame = ([x, y, w, h]: Pane) => `M${n(x + w / 2)} ${n(y + h * 0.2)}q3.4 ${n(h * 0.2)} 0 ${n(h * 0.34)}q-3.4 ${n(-h * 0.14)} 0 ${n(-h * 0.34)}z`;
const all = (panes: Pane[], draw: (pane: Pane) => string) => panes.map(draw).join('');

/** Windows with light, and those of the days without power. */
const Windows = ({ on, out }: { on: Pane[]; out: Pane[] }) => (
  <>
    <Path d={all(on, lit)} fill={LAMP} stroke={COAL} strokeWidth={1.3}/><Path d={all(on, bar)} stroke={COAL} strokeWidth={1}/>
    <Path d={all(out, lit)} fill={OUT} stroke={COAL} strokeWidth={1.3}/><Path d={all(out, wax)} fill={PAPER}/><Path d={all(out, flame)} fill={FLAME}/>
  </>
);
function House({ width, height, children }: { width: number; height: number; children: ReactNode }) {
  const { brown, stone } = useWalls(), teeth = Array.from({ length: Math.floor((width - 4) / 14) }, (_, i) => `M${5 + i * 14} 9h5v5h-5z`).join('');
  return (
    <View aria-hidden style={[{ aspectRatio: (width + 12) / (height + 9) }, DRAWN]}>
      <Svg width="100%" height="100%" viewBox={`-6 -3 ${width + 12} ${height + 9}`}>
        <Path d={`M0 6H${width}V${height}H0Z`} fill={brown} stroke={COAL} strokeWidth={1.5}/>
        <Path d={`M-4 0h${width + 8}v9h${-width - 8}z${teeth}`} fill={stone} stroke={COAL} strokeWidth={1.2}/>
        {children}
        <Path d={`M-6 ${height}H${width + 6}v5H-6Z`} fill={stone} stroke={COAL} strokeWidth={1.3}/>
      </Svg>
    </View>
  );
}
/** A hundred days like this one. Those with reports come first, so that they can be counted. */
const Hundred = memo(({ out, wide }: { out: number; wide: boolean }) => {
  const cols = wide ? 20 : 10, [w, h, gx, gy] = [15, 21, 7, 8], width = cols * (w + gx) + gx + 6, height = (100 / cols) * (h + gy) + 34;
  const panes = Array.from({ length: 100 }, (_, i): Pane => [3 + gx + (i % cols) * (w + gx), 24 + Math.floor(i / cols) * (h + gy), w, h]);
  return <House width={width} height={height}><Windows on={panes.slice(out)} out={panes.slice(0, out)}/></House>;
});
/** Twelve entrances, one for each month. From the street up, each day without power is a dark window. The house has room for `most` in a month,
    so that the boroughs can be compared. */
const Year = memo(({ days, most, wide }: { days: number[]; most: number; wide: boolean }) => {
  const cols = wide ? 4 : 2, [w, h, gx, gy] = wide ? [13, 15, 5, 5] : [10, 11, 3, 4], floors = Math.ceil(most / cols) + 1, bay = cols * (w + gx) + (wide ? 12 : 4);
  const width = bay * 12, height = floors * (h + gy) + 50, base = height - 26;
  const panes = days.map((_, month) => Array.from({ length: floors * cols }, (__, i): Pane => [n(month * bay + (bay - cols * (w + gx) + gx) / 2 + (i % cols) * (w + gx)), base - (Math.floor(i / cols) + 1) * (h + gy) + gy - 5, w, h]));
  return (
    <House width={width} height={height}>
      <Windows on={panes.flatMap((own, month) => own.slice(days[month]))} out={panes.flatMap((own, month) => own.slice(0, days[month]))}/>
      <Rect x={1} y={base} width={width - 2} height={26} fill={COAL}/>
      <Path d={days.map((_, month) => (month ? `M${month * bay} 14V${height}` : '')).join('')} stroke={COAL} strokeWidth={1.3}/>
      {days.map((count, month) => <Text key={month} x={(month + 0.5) * bay} y={base + 18} textAnchor="middle" fill={PAPER} fontSize={13} {...face('bold')}>{wide ? `${MONTHS[month].slice(0, 3)}: ${count}` : MONTHS[month][0]}</Text>)}
    </House>
  );
});

const nameOf = (id: string) => areaOf(id)?.name ?? (id === '2' ? 'The Bronx' : BOROUGHS[+id - 1]), whole = Math.round, SPACE = '\u00a0';
/** "20 or more", "about 7", "less than 1", and always "in 100" behind it. */
const many = (percent: number, top: boolean, about = '') => `${top ? `${whole(percent)} or more` : percent < 0.5 ? 'less than 1' : `${about}${whole(percent)}`} in 100`.replaceAll(' ', SPACE);
const joined = (words: string[]) => (words.length > 1 ? `${words.slice(0, -1).join(', ')} and ${words.at(-1)}` : words[0]);

const Name = ({ id, on, onPress, ...rest }: { id: string; on: boolean; onPress: (id: string) => void; ref?: (view: ViewInstance | null) => void }) => <Pressable role="button" aria-pressed={on} onPress={() => onPress(id)} {...rest} style={styles.name}><T kind={on ? 'smallStrong' : 'small'} style={styles.link}>{nameOf(id)}</T></Pressable>;

function Chances({ day: { areas, today, why }, area, split, onChoose }: { day: Day; area?: Area; split: number; onChoose: (id: string) => void }) {
  const wide = useWide(), colors = useColors(), day = today ? 'today' : 'tomorrow', id = area?.id, own = id ? areas[id] : undefined;
  const over = (each: string) => whole(areas[each].chance) - whole(areas[each].usual), up = Object.keys(areas).filter((each) => over(each) > 0).sort((a, b) => over(b) - over(a) || areas[b].chance - areas[a].chance);
  const shown = up.slice(0, 5), rows = shown.length && id && !shown.includes(id) ? [...shown, id] : shown, end = Math.max(4, ...rows.map((each) => Math.ceil(Math.max(areas[each].chance, areas[each].usual) / 2) * 2));
  const all = Object.values(areas).sort((a, b) => a.chance - b.chance), range = [all[0], all.at(-1)!].map(({ chance, top }) => many(chance, top));
  const names = useRef(new Map<string, ViewInstance>()), grown = useRef<() => void>(undefined);
  useLayoutEffect(() => { grown.current?.(); grown.current = undefined; }, [id]);
  const pick = (next: string) => { if (next !== id) grown.current = hold(names.current.get(next) ?? null); onChoose(next); }; // the name stays where it was pressed
  const numbers = (each: string) => <T kind="small" style={[styles.figures, wide ? styles.last : styles.under]}>{`${many(areas[each].chance, areas[each].top)}, usually ${many(areas[each].usual, areas[each].often).replace(/.in.100$/, '')}`}</T>;
  return (
    <>
      {id && own && (
        <View style={styles.part}>
          <Words mark={`${id}${day}`}>
            <Sub>{`Chance of reports in ${nameOf(id)}: ${many(own.chance, own.top, 'about ')} ${day}`}</Sub>
            <T style={styles.text}>{own.top === own.often && !over(id) ? 'That is about the usual chance at this time of year.' : `The usual chance at this time of year is ${many(own.usual, own.often)}.`}</T>
          </Words>
          <View style={[styles.pair, wide && styles.beside]}>
            {([[`${day[0].toUpperCase()}${day.slice(1)}`, own.chance, own.top], ['Usual', own.usual, own.often]] as const).map(([title, percent, more]) => (
              <View key={title === 'Usual' ? title : 'day'} style={[styles.house, wide && styles.large]}>
                <T kind="small"><T kind="smallStrong">{title}</T>{` ${many(percent, more)}`}</T>
                <Hundred out={whole(percent)} wide={wide}/>
              </View>
            ))}
          </View>
          <T kind="small" soft style={styles.note}>Each house stands for 100 days. A dark window with a candle is a day with such reports.</T>
        </View>
      )}
      <View style={styles.part}>
        {up.length ? (
          <>
            <Sub>{`Furthest above usual ${day}`}</Sub>
            <T kind="small" soft style={styles.note}>{`The ring is the usual chance, the window is ${day}'s.${rows.length > shown.length ? ` ${nameOf(id!)} is listed to compare.` : ''}`}</T>
            <View role="list" aria-label={`Furthest above usual ${day}`}>
              {rows.map((each) => (
                <View key={each} role="listitem" style={[styles.row, wide && styles.wideRow, { borderColor: colors.rule }]}>
                  <View style={wide ? { width: Math.min(split, 380) } : styles.top}><Name id={each} on={each === id} onPress={pick} ref={(view) => { if (view) names.current.set(each, view); }}/>{!wide && numbers(each)}</View>
                  <View style={[styles.line, wide && styles.grow]}><Way from={areas[each].usual} to={areas[each].chance} end={end}/></View>
                  {wide && numbers(each)}
                </View>
              ))}
            </View>
            {why.length > 0 && <T kind="small">{`What raises the chance across the city: ${joined(why)}.`}</T>}
          </>
        ) : (
          <View>
            <Sub>{`No district has a higher chance than usual ${day}`}</Sub>
            <T style={styles.text}>{`The chances range from ${range[0]} to ${range[1]}. `}{!id && 'Choose a district on the map to see its own.'}</T>
          </View>
        )}
        <T kind="small" soft style={styles.note}>A low chance does not mean that the power will stay on. In a test on 1,822 days from 2022 to 2026, these chances scored only 3.2% better than the season's usual chance. Less than half of that came from the weather.</T>
        <T kind="small" soft style={styles.note}>These are reports, not outages. A fault inside one building counts, and a call to Con Edison alone does not. In some districts people call 311 more often than in others.</T>
      </View>
    </>
  );
}
/** From the usual chance to the one of this day. */
function Way({ from, to, end }: { from: number; to: number; end: number }) {
  const { ink, rule, page } = useColors(), at = (percent: number) => `${n((whole(percent) / end) * 100)}%`, pane: Pane = [-7, 4, 14, 22];
  return (
    <View aria-hidden style={[styles.way, DRAWN]}>
      <Svg width="100%" height={30} style={styles.over}>
        <Line x1="0" x2="100%" y1={15} y2={15} stroke={rule} strokeWidth={1.5}/><Line x1={at(from)} x2={at(to)} y1={15} y2={15} stroke={ink} strokeWidth={3}/>
        <Circle cx={at(from)} cy={15} r={6} fill={page} stroke={ink} strokeWidth={2.5}/>
        <Svg x={at(to)} width={1} height={30} style={styles.over}><G><Windows on={[]} out={[pane]}/></G></Svg>
      </Svg>
    </View>
  );
}

const year = (day: string) => `${MONTHS[+day.slice(5, 7) - 1]} ${day.slice(0, 4)}`, named = (day: string) => `${MONTHS[+day.slice(5, 7) - 1]} ${+day.slice(8)}, ${day.slice(0, 4)}`;
const GAP = 'The record has a gap from November 15, 2017 to September 25, 2019', GAPS: Record<string, string> = { 1: `${GAP}, so the blackout of July 13, 2019 is not in it. `, 5: `${GAP}. ` };
const WHAT = {
  districts: 'people in at least two different buildings of the district told 311 that they had no electricity',
  boroughs: 'at least 1,000 customers in the borough had no electricity at the same time',
};
function Before({ past: { level, from, to, areas }, area }: { past: Past; area?: Area }) {
  const wide = useWide(), ids = Object.keys(areas).sort((a, b) => areas[b].days - areas[a].days), own = area && (level === 'districts' ? area.id : area.id[0]), [picked, setPicked] = useState<{ id: string; at?: string }>(); // a choice here holds until the map's district changes
  const id = picked && picked.at === own ? picked.id : own ?? ids[0];
  if (!areas[id]) return null;
  const pick = (next: string) => setPicked({ id: next, at: own });
  const { months, days, covered, worst } = areas[id], most = Math.max(...months), when = MONTHS.filter((_, month) => months[month] === most), roof = Math.max(...(level === 'boroughs' ? ids : [id]).flatMap((each) => areas[each].months));
  return (
    <View style={styles.part}>
      {level === 'boroughs' && (wide ? <Switch onPage label="Borough" options={Object.keys(areas).map((each) => [each, BOROUGHS[+each - 1]] as const)} chosen={id} onChoose={pick}/>
        : <View style={styles.names}>{Object.keys(areas).map((each) => <Name key={each} id={each} on={each === id} onPress={pick}/>)}</View>)}
      <Words mark={id}>
        <Sub>{`Past ${level === 'boroughs' ? 'large outages' : 'reports'} in ${nameOf(id).replace('The', 'the')}: ${days.toLocaleString('en-US')} of ${covered.toLocaleString('en-US')} days`}</Sub>
        <T style={styles.text}>{`These are the days from ${year(from)} to ${year(to)} when ${WHAT[level]}. ${joined(when)} had the most, with ${most}${when.length > 1 ? ' each' : ''}.${worst ? ` The largest outage was on ${named(worst.day)}, with about ${(Math.round(worst.customers / 1000) * 1000).toLocaleString('en-US')} customers without power.` : ''} This is not a forecast.`}</T>
      </Words>
      <Year days={months} most={roof} wide={wide}/>
      <T kind="small" soft style={styles.note}>{`Each dark window with a candle is one such day${wide ? '' : ', from January on the left to December on the right'}. Lit windows only fill the wall.`}</T>
      {level === 'boroughs' && <T kind="small" soft style={styles.note}>{`${GAPS[id] ?? ''}A customer is an account with a meter of its own: a home, or a whole building. A forecast by borough was tested too. It was not clearly better than a simple rule based on weather warnings, so it is not shown.`}</T>}
    </View>
  );
}

const CON = <Out inline whole href="tel:+18007526633">1-800-752-6633</Out>, PSEG = <Out inline whole href="tel:+18004900075">1-800-490-0075</Out>;
/** `date` is the day that the map shows, and `split` the width of the page's left half. */
export function Outage({ data: { days, past }, area, date, split, onChoose }: { data: Outages; area?: Area; date?: string; split: number; onChoose: (id: string) => void }) {
  const wide = useWide(), day = days.find((each) => each.date === date) ?? days[0];
  return (
    <Inside style={styles.whole}>
      <View style={styles.part}>
        {day && <T style={styles.text}>Here is the chance that people in at least two different buildings of a district tell 311, the city's help line, that they have no electricity. It is only a little better than knowing the usual chance of the season.</T>}
        {wide ? <T style={styles.text}>This is not an official warning. If your power is out, call Con Edison at {CON}. In the Rockaways, call PSEG Long Island at {PSEG}.</T> : (
          <View>
            <T style={styles.text}>This is not an official warning. If your power is out, call:</T>
            {([['Con Edison', CON], ['PSEG Long Island, in the Rockaways', PSEG]] as const).map(([name, number]) => <View key={name} style={styles.call}><T kind="small" style={styles.who}>{name}</T>{number}</View>)}
          </View>
        )}
      </View>
      {day && <Chances day={day} area={area} split={split} onChoose={onChoose}/>}
      {past.map((one) => <Before key={one.level} past={one} area={area}/>)}
    </Inside>
  );
}

const styles = StyleSheet.create({
  whole: { gap: 40 },
  part: { gap: 14 },
  text: { maxWidth: 600, paddingTop: 8 },
  note: { maxWidth: 520 },
  call: { minHeight: 44, flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 12 },
  who: { flexShrink: 1 },
  pair: { flexDirection: 'row', gap: 16 },
  beside: { flexDirection: 'row', gap: 32 },
  large: { maxWidth: 420 },
  house: { flex: 1, gap: 6 },
  row: { borderTopWidth: 1, paddingVertical: 4 },
  wideRow: { flexDirection: 'row', alignItems: 'center', gap: 24, minHeight: 46, paddingVertical: 0 },
  top: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', columnGap: 12 },
  grow: { flex: 1 },
  last: { width: 270, textAlign: 'right' },
  under: { flexShrink: 0 },
  names: { flexDirection: 'row', flexWrap: 'wrap', columnGap: 18 },
  name: { minHeight: 44, justifyContent: 'center', flexShrink: 1 },
  link: { textDecorationLine: 'underline' },
  figures: { fontVariant: ['tabular-nums'] },
  line: { paddingHorizontal: 8 },
  way: { height: 30 },
  over: { overflow: 'visible' },
});
