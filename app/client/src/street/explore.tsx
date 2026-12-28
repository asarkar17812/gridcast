// One street for a month and a kind of weather, with two sides: Gridcast's forecast for a real day of 2026, and the average of past
// days. The reader goes to and fro between them, and the month, the weather and the hour stay.
import { usePathname } from 'expo-router';
import { type ReactNode, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react';
import { StyleSheet, View } from 'react-native';

import type { Real, Year } from '../api';
import { Inside, Section, T, toTop } from '../parts/basics';
import { Compared, Pair, RULE } from '../parts/compare';
import { Curb, Days, Switch } from '../parts/days';
import { Months } from '../parts/months';
import { Sights, Where } from '../parts/where';
import { PAPER, useScreenKnown, useWide } from '../theme';
import { type Kind, useChoice, WEATHER, weather } from './choice';
import { last, Moment, near, newYork, useStill } from './moment';
import { Picture, type PictureProps, topFor } from './picture';
import { leadOf, onStreet, useReal } from './real';
import { averaged, usePast } from './year';

/** What one side puts on the street, and around it. */
export type Side = {
  picture: Omit<PictureProps, 'path' | 'title' | 'moment' | 'still'>;
  button?: ReactNode; words: string; caution?: string; // on the dark strip under the street, and what a phone's picture has no room for
  none: (month: string, kind: Kind) => string; // the start of a sentence, when a month had no such day
  asks: ReactNode; below: ReactNode; // what the reader may open below it, and what then opens
  facts?: ReactNode; notes: ReactNode; // what stands there, larger and smaller
  leave: () => void; // the other side comes: what still runs ends
};

const SIDES = [['gridcast', "Gridcast's forecast"], ['past', 'Average past days']] as const;
const CLOCKS = Array.from({ length: 24 }, (_, clock) => clock);

export function Explore({ path, title, year, real }: { path: string; title: string; year: Year; real: Real }) {
  const wide = useWide(), still = useStill(), known = useScreenKnown(), here = usePathname() === path;
  const [side, setSide] = useState<(typeof SIDES)[number][0]>('gridcast');
  const [moment] = useState(() => new Moment(year.months[6].kinds[0].peak));
  useEffect(() => { moment.still = still; }, [moment, still]);
  useEffect(() => () => moment.stop(), [moment]);
  const came = useRef<number>(undefined); // the street goes on from the hour that it showed last, unless the reader has chosen another one here
  useLayoutEffect(() => {
    if (known && here && (came.current === undefined || came.current === moment.bound)) moment.set(came.current = last.clock ?? newYork().clock);
  }, [known, here, moment]);

  const { months } = year, names = useMemo(() => months.map(({ name }) => name), [months]);
  const has = (month: number, kind: Kind) => (side === 'past' ? months[month].kinds : real.months[month].days).some((each) => each.kind === kind);
  const choice = useChoice(names, has, known, still), { season, month, wish, kind, went } = choice;
  const ofPast = months[month].kinds.some((each) => each.kind === wish) ? wish : 'normal';
  const day = real.months[month].days.find((each) => each.kind === kind) ?? real.months.flatMap(({ days }) => days).at(-1)!; // only before December's first day is over
  const forecast = useReal(real, useMemo(() => onStreet(day, month), [day, month]), moment, still, () => { if (!wide) toTop(path, still ? 'fade' : 'glide'); }), average = usePast(year, useMemo(() => averaged(months[month], ofPast), [months, month, ofPast]), moment);
  const now = side === 'past' ? average : forecast, all = real.kinds[kind];
  const buttons = useMemo(() => WEATHER.map(([each, name]) => ({
    ...months[month], date: each, name, hot: each === 'hot', snow: each === 'snowy', hours: CLOCKS.map((clock) => ({ clock, sky: weather(each, month + 1, clock) })),
  })), [months, month]);
  const most = useMemo(() => topFor(Math.max(...real.months.flatMap(({ days }) => days.flatMap(({ levels, used }) => [...levels.map(([,, q95]) => q95), ...used])))), [real]); // the same for all days, so that they can be compared
  const leads = useMemo(() => [...real.months.flatMap(({ days }) => days.map(leadOf)), ...months.flatMap(({ kinds }) => kinds.map(({ lead }) => lead))].sort((a, b) => b.length - a.length).slice(0, 3), [real, months]);
  const why = went ? month !== went.to ? '' : `${now.none(names[went.from], wish)}, so this is ${names[went.to]}.` : kind !== wish ? `${now.none(names[month], wish)}, so this is a ${kind} one.` : '';
  const change = (next: typeof side) => { now.leave(); setSide(next); choice.moved(); };
  const such = `${all.days} ${kind} days`, score = side === 'gridcast' ? day.score : null;
  return (
    <>
      <Picture brief below={wide ? 300 : 210} least={wide ? 490 : 560} {...now.picture} {...(!known && { lead: "Gridcast's forecast for a real day." })} leads={leads} path={path} title={title} moment={moment} still={still} bare={!known} most={most}/>
      <Curb first={<Switch label="What the street shows" options={SIDES} chosen={side} onChoose={change}/>} full={<Months months={months} moment={season} onMove={choice.moved}/>}>
        <View style={wide && styles.row}>
          <Days label="Weather" days={buttons} day={buttons.find(({ date }) => date === (went ? wish : kind))!} onDay={(next) => choice.choose(next.date)}/>
          {wide && <View style={styles.push}/>}
          {wide && now.button}
        </View>
        <T aria-live="polite" color={PAPER} style={[styles.words, wide && styles.wordsWide]}>{now.words}</T>
        {!wide && now.button}
        <T kind="small" aria-live="polite" color={PAPER} style={styles.why}>{[why, !wide && now.caution].filter(Boolean).join(' ')}</T>
        <Where/>
      </Curb>
      <Inside style={styles.below}>
        <View style={wide && styles.asks}>{now.asks}</View>
        {now.below}
      </Inside>
      <Inside style={styles.far}>
        <Section>How far off were the forecasts?</Section>
        <Pair>{[
          <T key="far">{side === 'past' ? "An average of past days isn't a forecast. This is how far off the forecasts were on such days."
            : `${day.words ? `${day.words} One day says little, so the average of all ${such} in the test stands below it.` : `This practice day has no score, so here is the average of all ${such} in the test.`}${all.days < 30 ? ' Even so few can differ by luck.' : ''}`} The test was run in December 2026, on days already past.</T>, RULE]}</Pair>
      </Inside>
      <Compared when={`on ${kind} days`} rows={[...(score ? [{ name: day.title.replace(/^\w+, /, ''), ...score }] : []), { name: `All ${such}, January to November ${real.year}`, ...all.miss }]} most={real.most}/>
      <Inside style={[styles.notes, wide && now.facts ? styles.two : styles.one]}>
        {now.facts && <View style={[styles.text, wide && styles.half]}>{now.facts}</View>}
        <View style={[styles.text, wide && now.facts ? styles.half : undefined]}>
          <T kind="small">Hot days reached 90°F. Stormy days stayed below that and had at least half an inch of rain and no measurable snow. Snowy days had at least a tenth of an inch of snow. All other days are normal ones.</T>
          {now.notes}
          <T kind="small">The street is zero, so twice as high is twice as much electricity. One megawatt runs about {year.home.coolers} window air conditioners. The windows and the people are only drawn.</T>
          <Sights/>
        </View>
      </Inside>
    </>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'flex-end', flexWrap: 'wrap', gap: 24 },
  push: { flexGrow: 1 },
  words: { minHeight: 75, maxWidth: 1100 }, // three lines, so that the button below stays under the finger
  why: { minHeight: 20 },
  wordsWide: { minHeight: 26 },
  below: { paddingTop: 12, gap: 10 },
  asks: { flexDirection: 'row', flexWrap: 'wrap', columnGap: 34 },
  far: { paddingTop: 30, paddingBottom: 16, gap: 12 },
  notes: { paddingTop: 20 },
  one: { gap: 10 },
  two: { flexDirection: 'row', gap: 72 },
  half: { flex: 1 },
  text: { gap: 10, maxWidth: 600 },
});
