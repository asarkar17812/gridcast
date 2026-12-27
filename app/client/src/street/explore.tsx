// One street for two kinds of days: past ones with their real averages, and an example of a forecast. The reader goes to
// and fro between them, and the hour stays.
import { usePathname } from 'expo-router';
import { type ReactNode, useEffect, useLayoutEffect, useRef, useState } from 'react';
import { StyleSheet, View } from 'react-native';

import type { Day, Year } from '../api';
import { Inside, T } from '../parts/basics';
import { Curb, Switch } from '../parts/days';
import { Sights, Where } from '../parts/where';
import { useScreenKnown, useWide } from '../theme';
import { useExample } from './day';
import { last, Moment, near, newYork, useStill } from './moment';
import { Picture, type PictureProps } from './picture';
import { usePast } from './year';

/** What one kind of day puts on the street, and around it. */
export type Kind = {
  picture: Omit<PictureProps, 'path' | 'title' | 'moment' | 'still'>;
  full?: ReactNode; controls: ReactNode; // on the dark strip under the street, from edge to edge and within the page
  asks: ReactNode; below: ReactNode; // what the reader may open below it, and what then opens
  facts: ReactNode; notes?: ReactNode; // what stands there, larger and smaller
  leave: () => void; // the other kind comes: what still runs ends
};

const KINDS = [['past', 'Real past days'], ['example', 'Example forecast']] as const;

export function Explore({ path, title, year, days, look }: { path: string; title: string; year: Year; days: Day[]; look: (always?: boolean) => void }) {
  const wide = useWide(), still = useStill(), known = useScreenKnown(), here = usePathname() === path;
  const [kind, setKind] = useState<(typeof KINDS)[number][0]>('past');
  const [moment] = useState(() => new Moment(year.months[6].kinds[0].peak));
  useEffect(() => { moment.still = still; }, [moment, still]);
  useEffect(() => () => moment.stop(), [moment]);
  const came = useRef<number>(undefined); // the street goes on from the hour that it showed last, unless the reader has chosen another one here
  useLayoutEffect(() => {
    if (known && here && (came.current === undefined || came.current === moment.bound)) moment.set(came.current = last.clock ?? newYork().clock);
  }, [known, here, moment]);
  const kinds = { past: usePast(year, moment, still), example: useExample(days, moment, still, look) }, now = kinds[kind];
  const change = (next: typeof kind) => {
    now.leave();
    const { hours, peak } = kinds[next].picture;
    if (hours.length === now.picture.hours.length) moment.glide(near(moment.bound, hours), 250);
    else moment.set(peak); // on the days when the clocks change
    setKind(next);
    look();
  };
  return (
    <>
      <Picture brief below={wide ? 300 : 210} least={wide ? 490 : 560} {...now.picture} path={path} title={title} moment={moment} still={still}/>
      <Curb first={<Switch label="Which days" options={KINDS} chosen={kind} onChoose={change}/>} full={now.full}>{now.controls}<Where/></Curb>
      <Inside style={styles.below}>
        <View style={wide && styles.asks}>{now.asks}</View>
        {now.below}
        <View style={wide && now.facts ? styles.two : styles.one}>
          {now.facts && <View style={[styles.text, wide && styles.half]}>{now.facts}</View>}
          <View style={[styles.text, wide && styles.half]}>
            {now.notes}
            <T kind="small">The street is zero, so twice as high is twice as much electricity. One megawatt runs about {year.home.coolers} window air conditioners. The windows and the people are only drawn.</T>
            <Sights/>
          </View>
        </View>
      </Inside>
    </>
  );
}

const styles = StyleSheet.create({
  below: { paddingTop: 12, gap: 10 },
  asks: { flexDirection: 'row', flexWrap: 'wrap', columnGap: 34 },
  one: { gap: 10 },
  two: { flexDirection: 'row', gap: 72 },
  half: { flex: 1 },
  text: { gap: 10, maxWidth: 600 },
});
