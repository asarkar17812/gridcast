// One street for a month and a kind of weather, with two sides: Gridcast's forecast for a real day of 2026, and the average of past
// days. The reader goes to and fro between them, and the month, the weather and the hour stay.
import { usePathname } from 'expo-router';
import { type ReactNode, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react';
import { StyleSheet, useWindowDimensions, View, type ViewInstance } from 'react-native';

import type { Real, Year } from '../api';
import { backToTop, Button, Inside, Quiet, Section, T, upTo } from '../parts/basics';
import { Compared, Pair, RULE } from '../parts/compare';
import { Curb, Marks } from '../parts/days';
import { Months } from '../parts/months';
import { Where } from '../parts/where';
import { PAPER, size, useRoom, useScreenKnown, useWide } from '../theme';
import { type Kind, useChoice, WEATHER } from './choice';
import { last, Moment, near, newYork, useStill } from './moment';
import { Picture, type PictureProps, topFor } from './picture';
import { leadOf, onStreet, useReal } from './real';
import { averaged, usePast } from './year';

/** What one side puts on the street, and around it. */
export type Side = {
  picture: Omit<PictureProps, 'number' | 'path' | 'title' | 'moment' | 'still'>;
  button?: ReactNode; words: string; caution?: string; // on the dark strip under the street, larger and smaller
  none: (month: string, kind: Kind) => string; // the start of a sentence, when a month had no such day
  asks: ReactNode; below: ReactNode; // what the reader may open below it, and what then opens
  facts?: ReactNode; notes: ReactNode; // what stands there, larger and smaller
  leave: () => void; // the other side comes: what still runs ends
};

const KINDS = WEATHER.map(([name, words]) => ({ name, words })), COLUMNS = ['28%', '21%', '26%', '25%'] as const; // as wide as their words need on a phone

export function Explore({ path, title, year, real }: { path: string; title: string; year: Year; real: Real }) {
  const wide = useWide(), still = useStill(), known = useScreenKnown(), low = useWindowDimensions().height < 500, here = usePathname() === path, four = useRoom(350);
  const [side, setSide] = useState<'gridcast' | 'past'>('gridcast'), back = useRef<ViewInstance>(null), number = useRef<ViewInstance>(null);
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
  const forecast = useReal(real, useMemo(() => onStreet(day, month), [day, month]), moment, still, () => (wide && !low ? backToTop(path, still ? 'fade' : 'glide', 40) : upTo(number.current, still))), average = usePast(year, useMemo(() => averaged(months[month], ofPast), [months, month, ofPast]), moment);
  const now = side === 'past' ? average : forecast, all = real.kinds[kind];
  const most = useMemo(() => topFor(Math.max(...real.months.flatMap(({ days }) => days.flatMap(({ levels, used }) => [...levels.map(([,, q95]) => q95), ...used])))), [real]); // the same for all days, so that they can be compared
  const leads = useMemo(() => [...real.months.flatMap(({ days }) => days.map(leadOf)), ...months.flatMap(({ kinds }) => kinds.map(({ lead }) => lead))].sort((a, b) => b.length - a.length).slice(0, 3), [real, months]);
  const why = went ? month !== went.to ? '' : `${now.none(names[went.from], wish)}, so this is ${names[went.to]}.` : kind !== wish ? `${now.none(names[month], wish)}, so this is a ${kind} one.` : '';
  const change = (next: typeof side) => { now.leave(); setSide(next); choice.moved(); };
  useEffect(() => { if (side === 'past') (back.current as unknown as HTMLElement | null)?.focus?.({ preventScroll: true }); }, [side]); // the link that led here is gone
  const such = `${all.days} ${kind} days`, score = side === 'gridcast' ? day.score : null, few = all.days < 30;
  const reason = <T kind="small" aria-live="polite" color={PAPER}>{[why, now.caution].filter(Boolean).join(' ')}</T>;
  const kinds = <T kind="small">Hot days reached 90°F. Stormy days stayed below that and had at least half an inch of rain and no measurable snow. Snowy days had at least a tenth of an inch of snow. All other days are normal ones.</T>;
  return (
    <>
      <Picture {...now.picture} number={number} {...(!known && { lead: "Gridcast's forecast of the city's electricity use on a real day." })} leads={leads} path={path} title={title} moment={moment} still={still} bare={!known} most={most}/>
      <Curb full={<Months months={months} moment={season} onMove={choice.moved}/>}>
        <View style={wide ? styles.row : styles.said}>
          <Marks label="Weather" options={KINDS} chosen={went ? wish : kind} onChoose={choice.choose} large={wide} onRoad width={wide ? undefined : (i) => (four ? COLUMNS[i] : '50%')}/>
          {wide && <View style={styles.push}/>}
          {now.button ?? <Button ref={back} onRoad label="Back to Gridcast's forecast" onPress={() => change('gridcast')}/>}
        </View>
        <T aria-live="polite" color={PAPER} style={[styles.words, { minHeight: size(25 * (wide ? 2 : 3)) }]}>{now.words}</T>
        {reason}
        <View style={wide && styles.links}>
          {side === 'gridcast' && <Quiet label="Show the average of past days instead" kind="small" color={PAPER} onPress={() => change('past')}/>}
          <Where/>
        </View>
      </Curb>
      <Inside style={styles.below}>
        <View style={wide && styles.asks}>{now.asks}</View>
        {now.below}
      </Inside>
      <Inside style={styles.far}>
        <Section>How far off were the forecasts?</Section>
        <Pair>{[
          <T key="far">{side === 'past' ? "An average of past days isn't a forecast. This is how far off the forecasts were on such days."
            : day.words ? `${day.words} One day says little${few ? `, and even over ${such} the difference could be luck` : ''}.`
              : `This day has no score yet, so here is the average of the ${such} from January to November ${real.year}.${few ? ' With so few days, the difference could be luck.' : ''}`} {day.saved && side === 'gridcast' ? 'The averages are from a test run' : 'The test was run'} in December 2026, on days already past.</T>, RULE]}</Pair>
      </Inside>
      <Compared when={`on ${kind} days`} rows={[...(score ? [{ name: `${day.title.replace(/^\w+, /, '')}${day.saved ? ', practice' : ''}`, ...score }] : []), { name: `All ${such}, January to November ${real.year}`, ...all.miss }]} most={real.most}/>
      <Inside style={[styles.notes, wide ? styles.two : styles.one]}>
        <View style={[styles.text, wide && styles.half]}>
          {now.facts ?? kinds}
          <T kind="small">Street level is zero, so twice as high is twice as much electricity. One megawatt runs about {year.home.coolers} window air conditioners. The lit windows and the people are just decoration.</T>
        </View>
        <View style={[styles.text, wide && styles.half]}>
          {now.facts && kinds}
          {now.notes}
        </View>
      </Inside>
    </>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'center', flexWrap: 'wrap', gap: 24 },
  push: { flexGrow: 1 },
  said: { gap: 6 },
  links: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', columnGap: 24 },
  words: { maxWidth: 640 },
  below: { paddingTop: 12, gap: 10 },
  asks: { flexDirection: 'row', flexWrap: 'wrap', columnGap: 34 },
  far: { paddingTop: 30, paddingBottom: 16, gap: 12 },
  notes: { paddingTop: 20 },
  one: { gap: 10 },
  two: { flexDirection: 'row', gap: 72 },
  half: { flex: 1 },
  text: { gap: 10, maxWidth: 600 },
});
