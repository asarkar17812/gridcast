// Which place the street is, below the picture.
import { StyleSheet, View } from 'react-native';

import { another, useTown } from '../street/town';
import { PAPER, useWide } from '../theme';
import { Quiet, T } from './basics';

/** On the dark strip: the place, whose numbers these are, and a button for the next one. */
export function Where() {
  const place = useTown(), wide = useWide();
  if (!place) return null;
  return (
    <View style={[styles.line, wide && styles.wide]}>
      <T kind="small" color={PAPER} aria-live="polite"><T kind="smallStrong" color={PAPER}>{place.name}.</T> {place.where}. The numbers are for the whole city.</T>
      <Quiet label="Another place" kind="small" color={PAPER} onPress={another}/>
    </View>
  );
}

/** Below it: what there is to see. */
export function Sights() {
  const place = useTown(), wide = useWide();
  return place && <T kind="small">{place.name}: {place.text} {wide && place.more && `${place.more} `}The street shows another place each day.</T>;
}

const styles = StyleSheet.create({
  line: { columnGap: 20 },
  wide: { flexDirection: 'row', alignItems: 'center', flexWrap: 'wrap' },
});
