import { type ReactNode, useEffect, useRef, useState } from 'react';
import { Animated, Platform, type StyleProp, StyleSheet, type ViewStyle } from 'react-native';

import { useStill } from './moment';

/** Comes and goes softly. What has gone is no longer drawn. */
export function Fade({ on, style = StyleSheet.absoluteFill, children }: { on: boolean; style?: StyleProp<ViewStyle>; children: ReactNode }) {
  const still = useStill();
  const [way] = useState(() => new Animated.Value(on ? 1 : 0)), [there, setThere] = useState(on);
  const seen = useRef(children); // while it goes, it stays as it was
  if (on) seen.current = children;
  if (on && !there) setThere(true);
  useEffect(() => {
    if (!there) return undefined;
    const going = Animated.timing(way, { toValue: on ? 1 : 0, duration: still ? 0 : 420, useNativeDriver: Platform.OS !== 'web' });
    going.start(({ finished }) => { if (finished && !on) setThere(false); });
    return () => going.stop();
  }, [on, there, way, still]);
  return there ? <Animated.View style={[style, { opacity: way }]}>{seen.current}</Animated.View> : null;
}
