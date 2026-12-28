import { type Href, router, usePathname } from 'expo-router';
import { TabList, type TabListProps, Tabs, TabSlot, type TabsSlotRenderOptions, TabTrigger, type TabTriggerSlotProps } from 'expo-router/ui';
import { type ComponentProps, createContext, type ReactNode, use, useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react';
import { Animated, Easing, Platform, Pressable, StatusBar, StyleSheet, View, type ViewInstance } from 'react-native';
import { SafeAreaProvider, useSafeAreaInsets } from 'react-native-safe-area-context';
import { Screen as Native } from 'react-native-screens';

import { useAppFonts } from '../fonts';
import { T, toPart, toTop } from '../parts/basics';
import { Mark } from '../parts/mark';
import { useAbove } from '../street/light';
import { useStill, WALK } from '../street/moment';
import { PAPER, RED, ROAD, useColors, useGutter, useRoom, useScreenKnown, useTextScale, useWide } from '../theme';

const STREET = ['/', '/how-it-works', '/record', '/about']; // the screens, side by side in this order
const NAMES = STREET.map((path) => path.slice(1) || 'index');
const PICTURES = STREET.slice(0, 2); // here the frame is part of the sky, which changes with the hour

const STEP = 28; // points that the new screen glides
type Walk = { from?: number; to: number };
const WalkContext = createContext<Walk & { all: boolean }>({ to: 0, all: false });

/** Remembers which screen the reader comes from until the new one stands in its place. */
function useWalk(): Walk {
  const to = STREET.indexOf(usePathname());
  const [walk, setWalk] = useState<Walk>(() => ({ to }));
  if (to !== walk.to) setWalk({ from: to < 0 || walk.to < 0 ? undefined : walk.to, to });
  useEffect(() => {
    if (walk.from === undefined) return undefined;
    const end = setTimeout(() => setWalk((now) => (now === walk ? { to: walk.to } : now)), WALK + 60);
    return () => clearTimeout(end);
  }, [walk]);
  return walk;
}

/** The drawing of the city on a website's screen, if it is in sight and at rest. */
function drawn(page: HTMLElement) {
  const all = page.querySelectorAll('.place'), box = all[0]?.getBoundingClientRect();
  return all.length === 1 && box.bottom > 160 && box.top + box.height * 0.9 < window.innerHeight ? box : undefined;
}
/** Moves a screen so that its drawing lies on the other one. */
function onto(page: HTMLElement, own: DOMRect, other: DOMRect) {
  const { left, top } = page.getBoundingClientRect(), x = other.width / own.width, y = other.height / own.height;
  return `translate(${other.left - left - x * (own.left - left)}px, ${other.top - top - y * (own.top - top)}px) scale(${x}, ${y})`;
}
const pages: Record<string, HTMLElement> = {};

/** The new screen fades in over the old one, and glides the last bit into its place: from the right if it is further along in
    the menu. Where both show the city, they move together instead, so that there is only one street, which goes on. Who asked for
    less movement only sees it fade. */
function useArrival(name: string, side: number, from?: string) {
  const screen = useRef<ViewInstance>(null), still = useStill(), [way] = useState(() => new Animated.Value(1));
  useLayoutEffect(() => {
    if (Platform.OS === 'web' && screen.current) pages[name] = screen.current as unknown as HTMLElement;
    if (!side) return;
    const far = still ? 0 : side * STEP;
    if (Platform.OS === 'web') { // the browser moves it by itself, also while the street behind is still being drawn
      const page = pages[name], before = from === undefined ? undefined : pages[from], glide = { duration: WALK, easing: 'cubic-bezier(0.2, 0, 0, 1)' };
      [page, before].forEach((each) => each?.getAnimations().forEach((old) => old.cancel()));
      page.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 280, easing: 'cubic-bezier(0.3, 0, 0.3, 1)' });
      const here = drawn(page), there = before && drawn(before);
      if (here && there && !still) {
        page.animate([{ transform: onto(page, here, there) }, { transform: 'none' }], glide);
        const goes = before.animate([{ transform: 'none' }, { transform: onto(before, there, here) }], glide), behind = before.parentElement!.style;
        const sky = getComputedStyle(before.querySelector('[data-testid="picture"]')!).backgroundColor, street = there.top + there.height * (440 / 474) - before.getBoundingClientRect().top;
        behind.background = `linear-gradient(${sky} ${street}px, ${ROAD} 0)`; // where the old screen leaves an edge open
        goes.onfinish = goes.oncancel = () => { behind.background = ''; };
      } else if (far) page.animate([{ transform: `translateX(${far}px)` }, { transform: 'none' }], glide);
    } else {
      way.setValue(0);
      Animated.timing(way, { toValue: 1, duration: WALK, easing: Easing.bezier(0.2, 0, 0, 1), useNativeDriver: true }).start();
    }
  }, [side]); // eslint-disable-line react-hooks/exhaustive-deps -- once for each arrival
  const style = Platform.OS !== 'web' && { opacity: way, transform: [{ translateX: still ? 0 : way.interpolate({ inputRange: [0, 1], outputRange: [side * STEP, 0] }) }] };
  return { screen, style };
}

/** Whoever followed a link with the keyboard goes on from the new screen, not from one that has gone. */
function useFocus({ to, from }: Walk) {
  useEffect(() => {
    if (Platform.OS !== 'web' || from !== undefined) return;
    const now = document.activeElement;
    if (now && now !== document.body && getComputedStyle(now).visibility !== 'hidden') return;
    const main = [...document.querySelectorAll('main')].find((each) => getComputedStyle(each).visibility !== 'hidden');
    if (!main || !document.documentElement.dataset.ready) return;
    if (toPart(window.location.hash.slice(1))) return;
    main.tabIndex = -1;
    main.focus({ preventScroll: true });
  }, [to, from]);
}

/** Soon after the first screen, the others get ready out of sight, so that nobody walks to an empty one. */
function useAll() {
  const [all, setAll] = useState(false);
  useEffect(() => {
    const later = setTimeout(() => {
      setAll(true);
      STREET.filter((path) => Platform.OS !== 'web' || path !== window.location.pathname).forEach((path) => router.prefetch(path as Href)); // the open one would lose the end of its address
    }, 400);
    return () => clearTimeout(later);
  }, []);
  return all;
}

/** One screen's place on the street. */
function Stop({ name, isFocused, loaded, children }: { name: string; isFocused: boolean; loaded: boolean; children: ReactNode }) {
  const { from, to, all } = use(WalkContext), colors = useColors();
  const here = NAMES.indexOf(name), leaving = here >= 0 && here === from && !isFocused, arrives = isFocused && from !== undefined;
  const { screen, style } = useArrival(name, arrives ? Math.sign(to - from) : 0, arrives ? NAMES[from] : undefined);
  if (!loaded && !isFocused && !all) return null;
  const place = <Animated.View ref={screen} style={[styles.screen, { backgroundColor: colors.page }, style]}>{children}</Animated.View>;
  // A browser lays out what is only invisible. So a picture there knows its size before anybody comes.
  return Platform.OS === 'web'
    ? <View style={[StyleSheet.absoluteFill, arrives && styles.over, !isFocused && !leaving && styles.away]}>{place}</View>
    : <Native activityState={isFocused ? 2 : leaving ? 1 : 0} style={[StyleSheet.absoluteFill, arrives && styles.over]}>{place}</Native>;
}
const stop = (descriptor: Parameters<NonNullable<ComponentProps<typeof TabSlot>['renderFn']>>[0], { isFocused, loaded }: TabsSlotRenderOptions) => (
  <Stop key={descriptor.route.key} name={descriptor.route.name} isFocused={isFocused} loaded={loaded}>{descriptor.render()}</Stop>
);

function useInk() {
  const colors = useColors(), ink = useAbove('ink');
  return PICTURES.includes(usePathname()) ? ink : colors.ink;
}

/** While the walk is on, the menu changes together with the screens. */
const useTurn = (what: 'color' | 'background-color' | 'transform') => use(WalkContext).from !== undefined && Platform.OS === 'web' && ({ transition: `${what} ${WALK}ms cubic-bezier(0.2, 0, 0, 1)` } as object);

type Place = { x: number; y: number; width: number };
const PlacesContext = createContext<{ places: Record<string, Place>; put: (path: string, place: Place) => void }>({ places: {}, put: () => {} });

/** The line at the chosen name in the menu. It glides to the next one. Before it knows where the names are, each has its own. */
function Line() {
  const wide = useWide(), ink = useInk(), still = useStill(), turn = useTurn('transform');
  const at = use(PlacesContext).places[usePathname()];
  if (!at) return null;
  return <View aria-hidden style={[styles.line, wide && styles.lineWide, { backgroundColor: wide ? ink : RED, transform: [{ translateX: at.x }, { translateY: wide ? 0 : at.y }, { scaleX: at.width / 100 }] }, !still && turn]}/>;
}

type TabProps = Omit<TabTriggerSlotProps, 'ref'> & Pick<ComponentProps<typeof Pressable>, 'ref'>;

function Tab({ isFocused, children, path, onPress, ...link }: TabProps & { path: string }) {
  const colors = useColors();
  const wide = useWide(), room = useRoom(360);
  const ink = useInk(), color = wide ? ink : colors.ink;
  const still = useStill(), turn = useTurn('color');
  const { places, put } = use(PlacesContext), alone = isFocused && !places[path];
  return (
    <Pressable {...link} onPress={(event) => { toTop(path, isFocused ? (still ? 'fade' : 'glide') : undefined); onPress?.(event); }} onLayout={({ nativeEvent: { layout } }) => put(path, layout)} aria-current={isFocused ? 'page' : undefined}
      style={[styles.tab, wide ? styles.tabWide : [styles.tabNarrow, { borderColor: alone ? RED : 'transparent' }]]}>
      <T kind={wide ? (isFocused ? 'strong' : 'body') : isFocused ? 'smallStrong' : 'small'} color={color} style={wide ? turn : styles.fit}>{children}</T>
      {(wide || room) && <View aria-hidden style={styles.bold}><T kind={wide ? 'strong' : 'smallStrong'}>{children}</T></View>}
      {wide && alone && <View style={[styles.under, { backgroundColor: color }]}/>}
    </Pressable>
  );
}

/** The colour behind the bar. It follows the sky, so it draws often, and alone. */
function Behind() {
  const colors = useColors(), sky = useAbove('back'), turn = useTurn('background-color');
  const back = PICTURES.includes(usePathname()) ? sky : colors.page;
  return <View style={[StyleSheet.absoluteFill, { backgroundColor: back }, turn]}/>;
}

/** At the bottom on a phone, within reach of a thumb, and at the top elsewhere. */
function Bar({ children, ...list }: TabListProps) {
  const colors = useColors();
  const wide = useWide(), large = useTextScale() >= 1.3;
  const gutter = useGutter(), ink = useInk(), turn = useTurn('color');
  const { bottom } = useSafeAreaInsets();
  return (
    <View {...list} role="navigation" style={!wide && { backgroundColor: colors.bar, paddingBottom: Platform.OS === 'web' ? 0 : bottom }}>
      {wide && <Behind/>}
      <View style={wide ? [styles.barWide, { paddingHorizontal: gutter }] : styles.bar}>
        {wide && <View style={styles.name}><Mark size={34} edge={ink}/><T kind="heading" role="none" color={ink} style={turn}>Gridcast</T></View>}
        <View style={wide ? styles.tabsWide : [styles.tabs, large && styles.rows]}>{children}<Line/></View>
      </View>
    </View>
  );
}

function App() {
  const wide = useWide();
  const colors = useColors();
  const walk = useWalk(), all = useAll(), sky = useInk();
  const { top } = useSafeAreaInsets();
  const [places, setPlaces] = useState<Record<string, Place>>({});
  const put = useCallback((path: string, { x, y, width }: Place) => setPlaces((all) => ({ ...all, [path]: { x, y, width } })), []);
  useFocus(walk);
  return (
    <WalkContext value={{ ...walk, all }}>
    <PlacesContext value={{ places, put }}>
      <Tabs options={{ backBehavior: 'history' }} style={[styles.app, { backgroundColor: colors.page, paddingTop: Platform.OS === 'web' ? 0 : top, flexDirection: wide ? 'column' : 'column-reverse' }]}>
        {Platform.OS !== 'web' && <><StatusBar barStyle={sky === PAPER ? 'light-content' : 'dark-content'}/><View style={[styles.status, { height: top }]}><Behind/></View></>}
        <TabList asChild>
          <Bar>
            <TabTrigger name="index" href="/" asChild><Tab path="/">Live</Tab></TabTrigger>
            <TabTrigger name="how-it-works" href="/how-it-works" asChild><Tab path="/how-it-works">How it works</Tab></TabTrigger>
            <TabTrigger name="record" href="/record" asChild><Tab path="/record">Record</Tab></TabTrigger>
            <TabTrigger name="about" href="/about" asChild><Tab path="/about">About</Tab></TabTrigger>
          </Bar>
        </TabList>
        <TabSlot style={styles.slot} renderFn={stop}/>
      </Tabs>
    </PlacesContext>
    </WalkContext>
  );
}

export default function Layout() {
  useAppFonts();
  const known = useScreenKnown();
  useLayoutEffect(() => { if (Platform.OS === 'web' && known) document.documentElement.dataset.ready = 'yes'; }, [known]);
  return <SafeAreaProvider><App/></SafeAreaProvider>;
}

const styles = StyleSheet.create({
  app: { flex: 1 },
  slot: { flex: 1, overflow: 'hidden' },
  screen: { flex: 1, transformOrigin: '0 0' },
  away: { visibility: 'hidden' } as object,
  over: { zIndex: 1 },
  status: { position: 'absolute', top: 0, left: 0, right: 0 },
  bar: { width: '100%' },
  barWide: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', width: '100%', height: 60 },
  name: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  tabs: { flexDirection: 'row' },
  rows: { flexWrap: 'wrap' },
  tabsWide: { flexDirection: 'row', gap: 28 },
  tab: { alignItems: 'center', justifyContent: 'center' },
  tabWide: { minHeight: 44 },
  tabNarrow: { flexGrow: 1, flexBasis: 'auto', minHeight: 60, borderTopWidth: 5, paddingBottom: 3, paddingHorizontal: 2 },
  fit: { textAlign: 'center' },
  under: { position: 'absolute', bottom: 2, height: 4, left: 0, right: 0 },
  line: { position: 'absolute', left: 0, top: 0, width: 100, height: 5, transformOrigin: 'left' },
  lineWide: { top: 'auto', bottom: 2, height: 4 },
  bold: { height: 0, overflow: 'hidden', opacity: 0 }, // keeps the room that the chosen name needs, so that the others stay where they are
});
