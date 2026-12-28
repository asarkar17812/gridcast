// Which place the street is, below the picture.
import { type ReactNode, useLayoutEffect, useRef, useState } from 'react';
import { StyleSheet, View, type ViewInstance } from 'react-native';

import { useStill } from '../street/moment';
import { another, useTown, useComing } from '../street/town';
import { PAPER, size, useRoom, useWide } from '../theme';
import { Quiet, T } from './basics';

/** Other words don't jump into place: the old ones go, and then the new ones come. */
function Words({ mark, children }: { mark: string; children: ReactNode }) {
  const still = useStill(), box = useRef<ViewInstance>(null), latest = useRef({ mark, children }), leaves = useRef<Animation>(undefined);
  const [shown, setShown] = useState({ mark, children });
  latest.current = { mark, children };
  const animate = (from: string | number, to: number, duration: number) => (box.current as unknown as HTMLElement).animate([{ opacity: from }, { opacity: to }], { duration, easing: 'ease-out', fill: to ? 'none' : 'forwards' });
  useLayoutEffect(() => {
    if (!leaves.current) return;
    animate(0, 1, 380);
    leaves.current.cancel();
    leaves.current = undefined;
  }, [shown]);
  useLayoutEffect(() => {
    if (mark === shown.mark || leaves.current) return;
    if (still) setShown(latest.current);
    else {
      leaves.current = animate(getComputedStyle(box.current as unknown as HTMLElement).opacity, 0, 180);
      leaves.current.onfinish = () => setShown({ ...latest.current });
    }
  }, [mark, shown, still]);
  return <View ref={box} style={styles.words}>{mark === shown.mark ? children : shown.children}</View>;
}

/** A screen reader speaks up for a place that somebody asked for, not for the one that the page opens with. */
function useNews(coming: ReturnType<typeof useComing>) {
  const asked = useRef(false);
  if (coming) asked.current = true;
  return asked.current ? 'polite' : undefined;
}

const line = ({ name, where }: { name: string; where: string }) => <><T kind="smallStrong" color={PAPER}>{name}.</T> {where}. The numbers are for the whole city.</>;

/** On How it works: a button for the next place, this one, and whose numbers these are. The button comes first, so it never moves. */
export function Where() {
  const place = useTown(), coming = useComing(), wide = useWide(), news = useNews(coming);
  if (!place) return null;
  return (
    <View style={[styles.line, wide && styles.wide]}>
      <Quiet label="Show another place" kind="small" color={PAPER} onPress={another}/>
      <Words mark={coming ?? place.id}>
        <T kind="small" color={PAPER} aria-live={news}>{coming === 'on' ? 'On the way to another place.' : coming ? "That place didn't load. Check your connection." : line(place)}</T>
      </Words>
    </View>
  );
}

/** On the Live page: the place and what there is to see. The text keeps the room of the longest, so that the button stays where it is. */
export function Place() {
  const place = useTown(), coming = useComing(), wide = useWide(), room = useRoom(1200), some = useRoom(wide ? 912 : 358), news = useNews(coming);
  if (!place) return null;
  const mark = coming ?? place.id, lines = wide ? (room ? 3 : some ? 4 : 5) : some ? 4 : 5;
  const button = <Quiet label="Show another place" kind="small" color={PAPER} onPress={another}/>;
  return (
    <View style={wide && styles.place}>
      <View style={!wide && styles.head}>
        <Words mark={mark}><T kind="strong" color={PAPER}>{coming === 'on' ? 'Getting another place' : coming ? "That didn't load" : place.name}</T></Words>
        {!wide && button}
      </View>
      <View aria-live={news} style={[wide && styles.sights, { minHeight: size(20 * lines) }]}>
        <Words mark={mark}><T kind="small" color={PAPER}>{coming ? (coming === 'on' ? ' ' : 'Check your connection.') : `${place.where}. ${place.text}${wide && place.more ? ` ${place.more}` : ''}`}</T></Words>
      </View>
      {wide && button}
    </View>
  );
}

const styles = StyleSheet.create({
  line: { columnGap: 24 },
  wide: { flexDirection: 'row', alignItems: 'center' },
  words: { flexShrink: 1 },
  place: { flexGrow: 1 },
  head: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', columnGap: 16, minHeight: 44 },
  sights: { marginTop: 4, flexGrow: 1 },
});
