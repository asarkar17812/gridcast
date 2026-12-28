// A slider with a stop for each hour or month. The thumb moves smoothly, and comes to rest on a stop.
import { type ReactNode, type Ref, useImperativeHandle, useRef } from 'react';
import { type AccessibilityActionEvent, type GestureResponderEvent, type KeyDownEvent, Platform, StyleSheet, View, type ViewInstance, type ViewStyle } from 'react-native';
import Svg, { Circle, Path } from 'react-native-svg';

import { COAL, DRAWN, PAPER, ROAD } from '../theme';
import { type Moment, near, useMoment } from './moment';

export const THUMB = 52;
/** Where each stop is on the screen, and which one is closest to a finger. The track begins and ends `edge` from the sides. */
export type Place = { width: number; edge: number; x: (stop: number) => number; hourAt: (x: number) => number };

/** Dragging sideways moves the thumb, also when it begins on the picture. Up and down belongs to the page, which scrolls. */
export function useHand(at: Place | undefined, stops: unknown[], moment: Moment, onMove: () => void, thumb = 0, tapped?: () => void) {
  const hand = useRef<{ x: number; y: number; apart: number; held: boolean; drags: boolean }>(undefined);
  if (!at) return {};
  const place = ({ nativeEvent }: GestureResponderEvent, apart = 0) => at.hourAt(nativeEvent.pageX + apart);
  return {
    onStartShouldSetResponder: () => true,
    onResponderTerminationRequest: () => !hand.current?.drags,
    onResponderGrant: ({ nativeEvent: { pageX, pageY } }: GestureResponderEvent) => {
      const apart = at.x(moment.at) - pageX, held = Math.abs(apart) <= thumb / 2;
      hand.current = { x: pageX, y: pageY, apart: held ? apart : 0, held, drags: false };
      if (held && moment.moving) { moment.stop(); onMove(); }
    },
    onResponderMove: (event: GestureResponderEvent) => {
      const now = hand.current, { pageX, pageY } = event.nativeEvent;
      if (!now) return;
      if (!now.drags) {
        const aside = Math.abs(pageX - now.x);
        if (aside < 5 || aside < Math.abs(pageY - now.y)) return;
        now.drags = true;
        onMove();
      }
      if (now.held) moment.set(place(event, now.apart));
      else moment.follow(place(event));
    },
    onResponderRelease: (event: GestureResponderEvent) => {
      const now = hand.current, { pageX, pageY } = event.nativeEvent;
      hand.current = undefined;
      if (now?.drags) moment.follow(near(place(event, now.apart), stops));
      else if (now && Math.hypot(pageX - now.x, pageY - now.y) < 10) { onMove(); moment.glide(near(place(event), stops), 280); }
      tapped?.();
    },
    onResponderTerminate: () => { hand.current = undefined; moment.follow(near(moment.bound, stops)); },
  };
}
export const SIDEWAYS = Platform.OS === 'web' && ({ touchAction: 'pan-y', userSelect: 'none' } as object);

type Slider<Stop> = {
  place: Place; stops: Stop[]; moment: Moment; label: string; spoken: (stop: Stop) => string; onMove: () => void; ref?: Ref<ViewInstance>;
  page: number; // stops for each press of Page Up
};

/** What every slider does, whatever it looks like: `hand` goes on all that can be dragged, `thumb` on the part that moves. */
export function useSlider<Stop>({ place, stops, moment, label, spoken, onMove, page, ref, reach = THUMB }: Slider<Stop> & { reach?: number }) {
  const now = useMoment(moment, (value) => value), last = stops.length - 1;
  const stop = near(moment.bound, stops); // a screen reader says where it goes, not each stop on the way
  const own = useRef<ViewInstance>(null);
  useImperativeHandle(ref, () => own.current!, []);
  const hand = useHand(place, stops, moment, onMove, reach, () => own.current?.focus()); // the arrow keys go on from where a finger or a mouse left it
  const go = (to: number) => {
    onMove();
    moment.follow(near(to, stops));
  };
  const keys = Platform.OS !== 'web' ? {} : {
    tabIndex: 0 as const,
    onKeyDown: (event: KeyDownEvent) => {
      const from = near(moment.bound, stops);
      const to = { ArrowRight: from + 1, ArrowUp: from + 1, ArrowLeft: from - 1, ArrowDown: from - 1, PageUp: from + page, PageDown: from - page, Home: 0, End: last }[event.nativeEvent.key];
      if (to === undefined) return;
      event.preventDefault();
      go(to);
    },
  };
  return {
    now, hand, thumb: {
      ref: own, accessible: true, role: 'slider', 'aria-label': label, 'aria-valuemin': 0, 'aria-valuemax': last, 'aria-valuenow': stop, 'aria-valuetext': spoken(stops[stop]),
      accessibilityActions: [{ name: 'increment' }, { name: 'decrement' }],
      onAccessibilityAction: (event: AccessibilityActionEvent) => go(near(moment.bound, stops) + (event.nativeEvent.actionName === 'increment' ? 1 : -1)),
      ...keys,
    } as const,
  };
}

export function Rail<Stop>({ marked, style, children, ...slider }: Slider<Stop> & {
  marked: (stop: Stop) => boolean; // which stops have a tick
  style?: ViewStyle; children: ReactNode; // the thumb, drawn around the middle
}) {
  const { place, stops } = slider, { now, hand, thumb } = useSlider(slider);
  return (
    <View style={[styles.rail, SIDEWAYS, Platform.OS === 'web' && ({ cursor: 'grab' } as object), style]} {...hand}>
      <View aria-hidden style={[styles.track, { left: place.edge, right: place.edge }]}/>
      {stops.map((each, i) => marked(each) && <View key={i} aria-hidden style={[styles.tick, { left: place.x(i) - 1 }]}/>)}
      <View {...thumb} style={[styles.thumb, { left: place.x(now) - THUMB / 2 }]}>
        <Svg width={THUMB} height={THUMB} viewBox="-26 -26 52 52" aria-hidden>
          <Circle r={20} fill={PAPER}/>
          {children}
          <Path d="M-4 -5l-5 5l5 5M4 -5l5 5l-5 5" fill="none" stroke={COAL} strokeWidth={2.4} strokeLinecap="round" strokeLinejoin="round"/>
        </Svg>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  rail: { ...DRAWN, height: THUMB, backgroundColor: ROAD },
  track: { position: 'absolute', top: THUMB / 2 - 2, height: 4, borderRadius: 2, backgroundColor: '#8f9992' },
  tick: { position: 'absolute', top: THUMB / 2 - 7, width: 2, height: 14, backgroundColor: '#8f9992' },
  thumb: { position: 'absolute', top: 0, width: THUMB, height: THUMB, borderRadius: THUMB / 2 },
});
