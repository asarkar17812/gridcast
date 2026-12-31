// Below the map: how likely a power outage is, beside the usual chance, and the outages of past years. A house stands for the days, and a dark
// window with a candle for a day without power.
import { memo, type ReactNode, useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';
import Svg, { Circle, G, Line, Path, Rect, Text } from 'react-native-svg';

import type { Chance, Level, Outages, Past } from '../api';
import { face } from '../fonts';
import { Inside, Out, Sub, T } from '../parts/basics';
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
/** A hundred days like this one. Those without power come first, so that they can be counted. */
const Hundred = memo(({ out, wide }: { out: number; wide: boolean }) => {
  const cols = 20, [w, h, gx, gy] = wide ? [17, 24, 9, 10] : [11, 17, 5, 7], width = cols * (w + gx) + gx + 6, height = 5 * (h + gy) + 34;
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

const nameOf = (id: string) => areaOf(id)?.name ?? (id === '2' ? 'The Bronx' : BOROUGHS[+id - 1]), whole = Math.round;
const many = (percent: number, top = false) => (top ? `${whole(percent)} or more` : percent < 0.5 ? 'less than 1' : `${whole(percent)}`);
/** What the page is about to that level: the chosen district, or its borough. */
const ownOf = (level: Level, area?: Area) => (area ? (level === 'districts' ? area.id : area.id[0]) : undefined);
const joined = (words: string[]) => (words.length > 1 ? `${words.slice(0, -1).join(', ')} and ${words.at(-1)}` : words[0]);
const EVENT = {
  districts: 'people in at least two buildings of the district report to 311, the city\'s help line, that they have no electricity',
  boroughs: 'at least 1,000 customers in the borough have no electricity at the same time',
};

const Name = ({ id, on, onPress }: { id: string; on: boolean; onPress: (id: string) => void }) => <Pressable role="button" aria-pressed={on} onPress={() => onPress(id)} style={styles.name}><T kind={on ? 'smallStrong' : 'small'} style={styles.link}>{nameOf(id)}</T></Pressable>;

function Chances({ chance: { level, days }, area, date, onChoose }: { chance: Chance; area?: Area; date?: string; onChoose: (id: string) => void }) {
  const wide = useWide(), colors = useColors(), { areas, today } = days.find((each) => each.date === date) ?? days[0], day = today ? 'today' : 'tomorrow';
  const over = (id: string) => whole(areas[id].chance) - whole(areas[id].usual), up = Object.keys(areas).filter((id) => over(id) > 0).sort((a, b) => over(b) - over(a) || areas[b].chance - areas[a].chance);
  const [picked, setPicked] = useState<string>(), id = ownOf(level, area) ?? (picked && areas[picked] ? picked : up[0] ?? Object.keys(areas)[0]), own = areas[id];
  const rows = [...new Set([...up.slice(0, 5), ...(up.length ? [id] : [])])].filter((each) => areas[each]), end = Math.max(4, ...rows.map((each) => Math.ceil(Math.max(areas[each].chance, areas[each].usual) / 2) * 2));
  const pick = (next: string) => { setPicked(next); if (level === 'districts') onChoose(next); };
  const numbers = (each: string) => <T kind="small" style={[styles.figures, wide && styles.last]}>{`${many(areas[each].chance, areas[each].top)} in 100, usually ${many(areas[each].usual)}`}</T>;
  const { chance = 0, usual = 0, top = false } = own ?? {}, apart = whole(chance) - whole(usual);
  return (
    <View style={styles.part}>
      <Words mark={`${id}${day}`}>
        <Sub>{own ? `${nameOf(id)}: ${top || chance < 0.5 ? '' : 'about '}${many(chance, top)} in 100 ${day}` : `${nameOf(id)}: no number`}</Sub>
        <T style={styles.text}>{`This is the chance that ${EVENT[level]}. ${!own ? '' : apart ? `It is ${apart > 0 ? 'more' : 'less'} than usual at this time of the year, which is ${many(usual)} in 100.` : 'It is as usual at this time of the year.'}`}</T>
      </Words>
      {own && <View style={[styles.pair, wide && styles.beside]}>
        {([[`${day[0].toUpperCase()}${day.slice(1)}`, chance, top], ['A usual day', usual, false]] as const).map(([title, percent, more]) => (
          <View key={title === 'A usual day' ? 'usual' : 'day'} style={[styles.house, wide && styles.half]}>
            <T><T kind="strong">{title}</T>{`  ${many(percent, more)} of 100 days`}</T>
            <Hundred out={whole(percent)} wide={wide}/>
          </View>
        ))}
      </View>}
      <T kind="small" soft>{`Each window is a day like this one. A dark window with a candle is a day with ${level === 'districts' ? 'such reports' : 'such an outage'}.`}</T>
      {up.length ? (
        <View style={styles.list}>
          <Sub>{`Furthest above the usual chance ${day}`}</Sub>
          <T kind="small" soft>{`The ring is the usual chance, the window the one for ${day}.`}</T>
          <View role="list" aria-label={`Chance ${day}`}>
            {rows.map((each) => (
              <View key={each} role="listitem" style={[styles.row, wide && styles.wideRow, { borderColor: colors.rule }]}>
                <View style={wide ? styles.first : styles.top}><Name id={each} on={each === id} onPress={pick}/>{!wide && numbers(each)}</View>
                <View style={[styles.line, wide && styles.grow]}><Way from={areas[each].usual} to={areas[each].chance} end={end}/></View>
                {wide && numbers(each)}
              </View>
            ))}
          </View>
        </View>
      ) : <T>{`No ${level === 'districts' ? 'district' : 'borough'} stands out ${day}: each chance is as usual or lower.`}</T>}
      {level === 'districts' && <T kind="small" soft style={styles.text}>These are reports, not outages. A fault inside a building counts, and a call to Con Edison alone does not. In some districts people call 311 more often than in others. In a test on 1,822 days from 2022 to 2026, the forecast was only a little better than the usual chance: its score was 3.2% better, and less than half of that came from the weather.</T>}
    </View>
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
const GAP = "The record has a gap from November 15, 2017 to September 25, 2019", GAPS: Record<string, string> = { 1: `${GAP}, so the blackout of July 13, 2019 is not in it.`, 5: `${GAP}.` };
function Before({ past: { level, from, to, areas }, area }: { past: Past; area?: Area }) {
  const wide = useWide(), ids = Object.keys(areas).sort((a, b) => areas[b].days - areas[a].days), own = ownOf(level, area), [picked, setPicked] = useState<{ id: string; at?: string }>(); // a choice here holds until the map's district changes
  const id = picked && picked.at === own ? picked.id : own ?? ids[0];
  if (!areas[id]) return null;
  const pick = (next: string) => setPicked({ id: next, at: own });
  const { months, days, covered, worst } = areas[id], most = Math.max(...months), when = MONTHS.filter((_, month) => months[month] === most), roof = Math.max(...(level === 'boroughs' ? ids : [id]).flatMap((each) => areas[each].months));
  return (
    <View style={styles.part}>
      <Words mark={id}>
        <Sub>{`${level === 'boroughs' ? 'Large outages in' : 'Reports in'} ${nameOf(id).replace('The', 'the')}: ${days.toLocaleString('en-US')} of ${covered.toLocaleString('en-US')} days`}</Sub>
        <T style={styles.text}>{`On so many days from ${year(from)} to ${year(to)}, ${EVENT[level].replace('have no', 'had no').replace('report to', 'reported to').replace('they have', 'they had')}. The most were in ${joined(when)}, with ${most}${when.length > 1 ? ' each' : ''}.${worst ? ` The largest was on ${named(worst.day)}, with about ${(Math.round(worst.customers / 1000) * 1000).toLocaleString('en-US')} customers.` : ''} This is no forecast.`}</T>
      </Words>
      {level === 'boroughs' && (wide ? <Switch onPage label="Borough" options={Object.keys(areas).map((each) => [each, BOROUGHS[+each - 1]] as const)} chosen={id} onChoose={pick}/>
        : <View style={styles.names}>{Object.keys(areas).map((each) => <Name key={each} id={each} on={each === id} onPress={pick}/>)}</View>)}
      <Year days={months} most={roof} wide={wide}/>
      <T kind="small" soft>{`Each dark window with a candle is one such day${wide ? '' : ', from January at the left to December'}. Lit windows only fill the wall.`}</T>
      {level === 'boroughs' && <T kind="small" soft style={styles.text}>{`${GAPS[id] ? `${GAPS[id]} ` : ''}A customer is an account with a meter of its own: a home, or a whole building. A forecast by borough was tested too. It was not clearly better than a simple rule from weather warnings, so it is not shown.`}</T>}
    </View>
  );
}

/** `date` is the day that the map shows. */
export const Outage = ({ data: { chance, past, draft }, area, date, onChoose }: { data: Outages; area?: Area; date?: string; onChoose: (id: string) => void }) => (
  <Inside style={styles.whole}>
    {draft && <T kind="smallStrong">{`Draft: the numbers of this part are ${draft}.`}</T>}
    <T style={styles.text}>This is not an official warning. If your power is out, call Con Edison at <Out inline href="tel:+18007526633">1-800-752-6633</Out>, or in the Rockaways PSEG Long Island at <Out inline href="tel:+18004900075">1-800-490-0075</Out>.</T>
    {chance.map((one) => <Chances key={one.level} chance={one} area={area} date={date} onChoose={onChoose}/>)}
    {past.map((one) => <Before key={one.level} past={one} area={area}/>)}
  </Inside>
);

const styles = StyleSheet.create({
  whole: { gap: 40 },
  part: { gap: 14 },
  text: { maxWidth: 640, paddingTop: 4 },
  pair: { gap: 20 },
  beside: { flexDirection: 'row', gap: 40 },
  half: { flex: 1 },
  house: { gap: 8 },
  list: { gap: 4, paddingTop: 14 },
  row: { borderTopWidth: 1, paddingVertical: 4 },
  wideRow: { flexDirection: 'row', alignItems: 'center', gap: 24, minHeight: 46, paddingVertical: 0 },
  first: { width: 300 },
  top: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 12 },
  grow: { flex: 1 },
  last: { width: 200, textAlign: 'right' },
  names: { flexDirection: 'row', flexWrap: 'wrap', columnGap: 18 },
  name: { minHeight: 44, justifyContent: 'center', flexShrink: 1 },
  link: { textDecorationLine: 'underline' },
  figures: { fontVariant: ['tabular-nums'] },
  line: { paddingHorizontal: 8 },
  way: { height: 30 },
  over: { overflow: 'visible' },
});
