// Which place the street is, below the picture.
import { useRef } from 'react';
import { StyleSheet, View } from 'react-native';

import { another, useTown, useComing } from '../street/town';
import { PAPER, size, useRoom, useWide } from '../theme';
import { Quiet, T } from './basics';
import { Words } from './change';

const RIDE = { go: 180, come: 380 }; // they go along with the ride to another place, which takes longer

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
      <Words {...RIDE} mark={coming ?? place.id}>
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
        <Words {...RIDE} mark={mark}><T kind="strong" color={PAPER}>{coming === 'on' ? 'Getting another place' : coming ? "That didn't load" : place.name}</T></Words>
        {!wide && button}
      </View>
      <View aria-live={news} style={[wide && styles.sights, { minHeight: size(20 * lines) }]}>
        <Words {...RIDE} mark={mark}><T kind="small" color={PAPER}>{coming ? (coming === 'on' ? ' ' : 'Check your connection.') : `${place.where}. ${place.text}${wide && place.more ? ` ${place.more}` : ''}`}</T></Words>
      </View>
      {wide && button}
    </View>
  );
}

const styles = StyleSheet.create({
  line: { columnGap: 24 },
  wide: { flexDirection: 'row', alignItems: 'center' },
  place: { flexGrow: 1 },
  head: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', columnGap: 16, minHeight: 44 },
  sights: { marginTop: 4, flexGrow: 1 },
});
