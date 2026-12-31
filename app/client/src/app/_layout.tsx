import { type Href, Link, router, usePathname } from 'expo-router';
import { TabList, type TabListProps, Tabs, TabSlot, type TabsSlotRenderOptions, TabTrigger, type TabTriggerSlotProps } from 'expo-router/ui';
import { Component, type ComponentProps, createContext, type ReactNode, use, useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react';
import { Animated, Easing, Platform, Pressable, StatusBar, StyleSheet, View, type ViewInstance } from 'react-native';
import { SafeAreaProvider, useSafeAreaInsets } from 'react-native-safe-area-context';
import { Screen as Native } from 'react-native-screens';

import { useAppFonts } from '../fonts';
import { useRenewed } from '../api';
import { Broken, T, toPart, toTop } from '../parts/basics';
import { Mark } from '../parts/mark';
import { useAbove } from '../street/light';
import { useStill, WALK } from '../street/moment';
import { PAPER, RED, ROAD, useBar, useColors, useGutter, useRoom, useScreenKnown, useTextScale, useWide } from '../theme';

const STREET = ['/', '/map', '/how-it-works', '/record', '/about']; // the screens, side by side in this order
const NAMES = STREET.map((path) => path.slice(1) || 'index');
const PICTURES = STREET.slice(0, 3); // here the frame is part of the sky, which changes with the hour

const CURVE = 'cubic-bezier(0.65, 0, 0.35, 1)'; // of everything that changes during a walk, so that the menu's sky and the screen's stay one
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

/** The new screen fades in over the old one and covers all of it, so nothing of the old one stays behind at an edge. Where both
    show the city, the street stands in the same place on both, and seems to go on. */
function useArrival(arrives: boolean) {
  const screen = useRef<ViewInstance>(null), [way] = useState(() => new Animated.Value(1));
  useLayoutEffect(() => {
    if (!arrives) return undefined;
    if (Platform.OS === 'web') { // the browser does it by itself, also while the street behind is still being drawn
      const fade = (screen.current as unknown as HTMLElement).animate([{ opacity: 0 }, { opacity: 1 }], { duration: WALK, easing: CURVE });
      return () => fade.cancel();
    }
    way.setValue(0);
    const fade = Animated.timing(way, { toValue: 1, duration: WALK, easing: Easing.bezier(0.65, 0, 0.35, 1), useNativeDriver: true });
    fade.start();
    return () => { fade.stop(); way.setValue(1); };
  }, [arrives, way]);
  return { screen, style: Platform.OS !== 'web' && { opacity: way } };
}

const inSight = () => [...document.querySelectorAll('main')].find((each) => getComputedStyle(each).visibility !== 'hidden');
/** Gives the keyboard to the screen in sight. It gets no ring, because nobody chose it with the keyboard. */
function focusScreen() {
  const main = inSight();
  if (!main) return;
  main.tabIndex = -1;
  main.focus({ preventScroll: true });
}

const SCROLLS = [' ', 'PageDown', 'PageUp', 'ArrowDown', 'ArrowUp', 'Home', 'End'];
/** The screen scrolls and not the window, so the browser's keys for it need a screen that has the keyboard. */
function useKeys() {
  useEffect(() => {
    if (Platform.OS !== 'web') return undefined;
    const press = ({ key, ctrlKey, altKey, metaKey }: KeyboardEvent) => {
      if (ctrlKey || altKey || metaKey || !SCROLLS.includes(key)) return;
      const now = document.activeElement;
      if (!now || now === document.body || (now.closest('[role="navigation"]') && key !== ' ')) focusScreen();
    };
    window.addEventListener('keydown', press, true);
    return () => window.removeEventListener('keydown', press, true);
  }, []);
}

const held = new WeakMap<Element, HTMLElement>(); // what had the keyboard last on each screen
/** Whoever followed a link with the keyboard goes on from the new screen, not from one that has gone. Back leads to the link again. */
function useFocus({ to, from }: Walk) {
  const returns = useRef(false);
  useEffect(() => {
    if (Platform.OS !== 'web') return undefined;
    const hold = ({ target }: FocusEvent) => { const main = (target as Element).closest('main'); if (main && main !== target) held.set(main, target as HTMLElement); };
    const back = () => { returns.current = true; }, on = () => { returns.current = false; };
    window.addEventListener('focusin', hold);
    window.addEventListener('popstate', back);
    window.addEventListener('click', on, true);
    return () => { window.removeEventListener('focusin', hold); window.removeEventListener('popstate', back); window.removeEventListener('click', on, true); };
  }, []);
  useEffect(() => {
    if (Platform.OS !== 'web' || from !== undefined) return;
    const now = document.activeElement;
    if (now && now !== document.body && getComputedStyle(now).visibility !== 'hidden') return;
    const main = inSight(), was = returns.current && main ? held.get(main) : undefined;
    returns.current = false;
    if (was?.isConnected) was.focus({ preventScroll: true });
    else if (document.documentElement.dataset.ready && !toPart(window.location.hash.slice(1))) focusScreen();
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

/** Where something breaks, for example because a script of the website got lost on its way, only this screen says so. The menu and
    the other screens go on. */
class Guard extends Component<{ children: ReactNode }, { broken: boolean }> {
  state = { broken: false };
  static getDerivedStateFromError = () => ({ broken: true });
  render() { return this.state.broken ? <Broken again={() => (Platform.OS === 'web' ? window.location.reload() : this.setState({ broken: false }))}/> : this.props.children; }
}

/** One screen's place on the street. */
function Stop({ name, isFocused, loaded, children }: { name: string; isFocused: boolean; loaded: boolean; children: ReactNode }) {
  const { from, all } = use(WalkContext), colors = useColors();
  const here = NAMES.indexOf(name), leaving = here >= 0 && here === from && !isFocused, arrives = isFocused && from !== undefined;
  const { screen, style } = useArrival(arrives);
  if (!loaded && !isFocused && !all) return null;
  const place = <Animated.View ref={screen} style={[styles.screen, { backgroundColor: colors.page }, style]}>{children}</Animated.View>;
  // A browser lays out what is only invisible. So a picture there knows its size before anybody comes.
  return Platform.OS === 'web'
    ? <View {...{ dataSet: isFocused ? {} : { away: 'yes' } }} style={[StyleSheet.absoluteFill, arrives && styles.over, !isFocused && !leaving && styles.away]}>{place}</View>
    : <Native activityState={isFocused ? 2 : leaving ? 1 : 0} style={[StyleSheet.absoluteFill, arrives && styles.over]}>{place}</Native>;
}
const stop = (descriptor: Parameters<NonNullable<ComponentProps<typeof TabSlot>['renderFn']>>[0], { isFocused, loaded }: TabsSlotRenderOptions) => (
  <Stop key={descriptor.route.key} name={descriptor.route.name} isFocused={isFocused} loaded={loaded}><Guard>{descriptor.render()}</Guard></Stop>
);

function useInk() {
  const colors = useColors(), ink = useAbove('ink');
  return PICTURES.includes(usePathname()) ? ink : colors.ink;
}

/** While the walk is on, the menu changes together with the screens. */
const useTurn = (what: 'color, stroke' | 'color' | 'background-color' | 'transform') => (use(WalkContext).from !== undefined && Platform.OS === 'web' ? { transition: what.split(', ').map((each) => `${each} ${WALK}ms ${CURVE}`).join(', ') } as object : undefined);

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
  const gutter = useGutter(), scrolls = useBar(), ink = useInk(), turn = useTurn('color, stroke'), here = usePathname() === '/', still = useStill();
  const { bottom } = useSafeAreaInsets();
  return (
    <View {...list} role="navigation" style={!wide && { backgroundColor: colors.bar, paddingBottom: Platform.OS === 'web' ? 0 : bottom }}>
      {wide && <Behind/>}
      <View style={wide ? [styles.barWide, { paddingLeft: gutter, paddingRight: gutter + scrolls }] : styles.bar}>
        {wide && (
          <Link href="/" asChild onPress={() => toTop('/', here ? (still ? 'fade' : 'glide') : undefined)}>
            <Pressable aria-label="Gridcast, to the Live page" style={styles.name}><Mark size={34} edge={ink} turn={turn}/><T kind="heading" role="none" color={ink} style={turn}>Gridcast</T></Pressable>
          </Link>
        )}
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
  useKeys();
  useRenewed();
  return (
    <WalkContext value={{ ...walk, all }}>
    <PlacesContext value={{ places, put }}>
      <Tabs options={{ backBehavior: 'history' }} style={[styles.app, { backgroundColor: colors.page, paddingTop: Platform.OS === 'web' ? 0 : top, flexDirection: wide ? 'column' : 'column-reverse' }]}>
        {Platform.OS !== 'web' && <><StatusBar barStyle={sky === PAPER ? 'light-content' : 'dark-content'}/><View style={[styles.status, { height: top }]}><Behind/></View></>}
        <TabList asChild>
          <Bar>
            <TabTrigger name="index" href="/" asChild><Tab path="/">Live</Tab></TabTrigger>
            <TabTrigger name="map" href="/map" asChild><Tab path="/map">Map</Tab></TabTrigger>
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
  return <SafeAreaProvider><Guard><App/></Guard></SafeAreaProvider>;
}

const styles = StyleSheet.create({
  app: { flex: 1 },
  slot: { flex: 1, overflow: 'hidden' },
  screen: { flex: 1 },
  away: { visibility: 'hidden' } as object,
  over: { zIndex: 1 },
  status: { position: 'absolute', top: 0, left: 0, right: 0 },
  bar: { width: '100%' },
  barWide: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', width: '100%', height: 60 },
  name: { flexDirection: 'row', alignItems: 'center', gap: 8, minHeight: 44 },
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
