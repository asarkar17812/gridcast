// Which place the street is, below the picture.
import { type ReactNode, useLayoutEffect, useRef, useState } from 'react';
import { StyleSheet, View, type ViewInstance } from 'react-native';

import { LONGEST } from '../places/all';
import { useStill } from '../street/moment';
import { another, useTown, useComing } from '../street/town';
import { PAPER, useWide } from '../theme';
import { Quiet, T } from './basics';

/** Other words don't jump into place: the old ones go, and then the new ones come. There is always room for the longest ones, so
    that nothing around them moves. */
function Words({ mark, room, children }: { mark: string; room: ReactNode; children: ReactNode }) {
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
  return (
    <View style={styles.stack}>
      <View aria-hidden style={[styles.one, styles.unseen]}>{room}</View>
      <View ref={box} style={styles.one}>{mark === shown.mark ? children : shown.children}</View>
    </View>
  );
}

const line = ({ name, where }: { name: string; where: string }) => <><T kind="smallStrong" color={PAPER}>{name}.</T> {where}. The numbers are for the whole city.</>;

/** On the dark strip: the place, whose numbers these are, and a button for the next one. */
export function Where() {
  const place = useTown(), coming = useComing(), wide = useWide();
  if (!place) return null;
  return (
    <View style={[styles.line, wide && styles.wide]}>
      <Words mark={coming ?? place.id} room={<T kind="small">{line(LONGEST)}</T>}>
        <T kind="small" color={PAPER} aria-live="polite">{coming === 'on' ? 'On the way to another place.' : coming ? "That place didn't load. Check your connection." : line(place)}</T>
      </Words>
      <Quiet label="Another place" kind="small" color={PAPER} onPress={another}/>
    </View>
  );
}

/** Below it: what there is to see. */
export function Sights() {
  const place = useTown(), wide = useWide(), ends = 'The street shows another place each day.';
  return place && <Words mark={place.id} room={<T kind="small">{LONGEST.text} {ends}</T>}><T kind="small">{place.text} {wide && place.more && `${place.more} `}{ends}</T></Words>;
}

const styles = StyleSheet.create({
  line: { columnGap: 20 },
  wide: { flexDirection: 'row', alignItems: 'center', flexWrap: 'wrap' },
  stack: { display: 'grid' } as object,
  one: { gridArea: '1 / 1' } as object,
  unseen: { visibility: 'hidden' } as object,
});
