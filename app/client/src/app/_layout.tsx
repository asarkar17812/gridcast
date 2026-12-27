import { type Href, router, usePathname } from 'expo-router';
import { TabList, type TabListProps, Tabs, TabSlot, type TabsSlotRenderOptions, TabTrigger, type TabTriggerSlotProps } from 'expo-router/ui';
import { type ComponentProps, createContext, type ReactNode, use, useEffect, useLayoutEffect, useState } from 'react';
import { Animated, Easing, Platform, Pressable, StatusBar, StyleSheet, useWindowDimensions, View } from 'react-native';
import { SafeAreaProvider, useSafeAreaInsets } from 'react-native-safe-area-context';
import { Screen as Native } from 'react-native-screens';

import { useAppFonts } from '../fonts';
import { T, toTop } from '../parts/basics';
import { Mark } from '../parts/mark';
import { useAbove } from '../street/light';
import { useStill } from '../street/moment';
import { PAPER, RED, useColors, useGutter, useRoom, useScreenKnown, useTextScale, useWide } from '../theme';

const STREET = ['/', '/how-it-works', '/scores', '/record', '/about']; // the screens, side by side in this order
const PICTURES = STREET.slice(0, 2); // here the frame is part of the sky, which changes with the hour

const WALK = 460; // milliseconds from one screen to the next
type Walk = { from?: number; to: number; way: Animated.Value };
const WalkContext = createContext<Walk & { all: boolean }>({ to: 0, way: new Animated.Value(1), all: false });

/** Going to another screen walks along the street: the old one leaves on one side while the new one comes from the other. */
function useWalk(): Walk {
  const to = STREET.indexOf(usePathname()), still = useStill();
  const [walk, setWalk] = useState<Walk>(() => ({ to, way: new Animated.Value(1) }));
  if (to !== walk.to) setWalk({ from: still || to < 0 || walk.to < 0 ? undefined : walk.to, to, way: new Animated.Value(0) });
  useEffect(() => {
    if (walk.from === undefined) return undefined;
    const going = Animated.timing(walk.way, { toValue: 1, duration: WALK, easing: Easing.bezier(0.6, 0, 0.2, 1), useNativeDriver: Platform.OS !== 'web' });
    going.start(({ finished }) => { if (finished) setWalk((now) => (now === walk ? { ...walk, from: undefined } : now)); });
    return () => going.stop();
  }, [walk]);
  return walk;
}

/** Whoever followed a link with the keyboard goes on from the new screen, not from one that has gone. */
function useFocus({ to, from }: Walk) {
  useEffect(() => {
    if (Platform.OS !== 'web' || from !== undefined) return;
    const now = document.activeElement;
    if (now && now !== document.body && getComputedStyle(now).visibility !== 'hidden') return;
    const main = [...document.querySelectorAll('main')].find((each) => getComputedStyle(each).visibility !== 'hidden');
    if (!main || !document.documentElement.dataset.ready) return;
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
      STREET.forEach((path) => router.prefetch(path as Href));
    }, 400);
    return () => clearTimeout(later);
  }, []);
  return all;
}

/** One screen's place on the street. */
function Stop({ name, isFocused, loaded, children }: { name: string; isFocused: boolean; loaded: boolean; children: ReactNode }) {
  const { from, to, way, all } = use(WalkContext);
  const { width } = useWindowDimensions();
  const here = STREET.indexOf(name === 'index' ? '/' : `/${name}`), leaving = here >= 0 && here === from && !isFocused;
  if (!loaded && !isFocused && !all) return null;
  const side = from === undefined ? 0 : Math.sign(to - from) * width;
  const translateX = leaving ? Animated.multiply(way, -side) : isFocused && side ? Animated.multiply(Animated.subtract(1, way), side) : 0;
  const place = <Animated.View style={[styles.screen, { transform: [{ translateX }] }]}>{children}</Animated.View>;
  // A browser lays out what is only invisible. So a picture there knows its size before anybody comes.
  return Platform.OS === 'web'
    ? <View style={[StyleSheet.absoluteFill, !isFocused && !leaving && styles.away]}>{place}</View>
    : <Native activityState={isFocused ? 2 : leaving ? 1 : 0} style={StyleSheet.absoluteFill}>{place}</Native>;
}
const stop = (descriptor: Parameters<NonNullable<ComponentProps<typeof TabSlot>['renderFn']>>[0], { isFocused, loaded }: TabsSlotRenderOptions) => (
  <Stop key={descriptor.route.key} name={descriptor.route.name} isFocused={isFocused} loaded={loaded}>{descriptor.render()}</Stop>
);

function useInk() {
  const colors = useColors(), ink = useAbove('ink');
  return PICTURES.includes(usePathname()) ? ink : colors.ink;
}

/** While the walk is on, words change their colour together with what is behind them. */
const useTurn = () => use(WalkContext).from !== undefined && Platform.OS === 'web' && ({ transition: `color ${WALK}ms` } as object);

type TabProps = Omit<TabTriggerSlotProps, 'ref'> & Pick<ComponentProps<typeof Pressable>, 'ref'>;

function Tab({ isFocused, children, path, onPress, ...link }: TabProps & { path: string }) {
  const colors = useColors();
  const wide = useWide();
  const ink = useInk(), color = wide ? ink : colors.ink;
  const still = useStill(), turn = useTurn();
  return (
    <Pressable {...link} onPress={(event) => { toTop(path, isFocused && !still); onPress?.(event); }} aria-current={isFocused ? 'page' : undefined} style={[styles.tab, wide ? styles.tabWide : [styles.tabNarrow, { borderColor: isFocused ? RED : 'transparent' }]]}>
      <T kind={wide ? (isFocused ? 'strong' : 'body') : isFocused ? 'smallStrong' : 'small'} color={color} style={wide ? turn : styles.fit}>{children}</T>
      {wide && <View style={[styles.under, { backgroundColor: isFocused ? color : 'transparent' }]}/>}
    </Pressable>
  );
}

/** The colour behind the bar. It follows the sky, so it draws often, and alone. */
function Behind() {
  const colors = useColors(), sky = useAbove('back'), walking = use(WalkContext).from !== undefined;
  const back = PICTURES.includes(usePathname()) ? sky : colors.page;
  return <View style={[StyleSheet.absoluteFill, { backgroundColor: back }, Platform.OS === 'web' && walking && ({ transition: `background-color ${WALK}ms` } as object)]}/>;
}

/** At the bottom on a phone, within reach of a thumb, and at the top elsewhere. */
function Bar({ children, ...list }: TabListProps) {
  const colors = useColors();
  const wide = useWide(), large = useTextScale() >= 1.3, roomy = useRoom(1080);
  const gutter = useGutter(), ink = useInk(), turn = useTurn();
  const { bottom } = useSafeAreaInsets();
  return (
    <View {...list} role="navigation" style={!wide && { backgroundColor: colors.bar, paddingBottom: Platform.OS === 'web' ? 0 : bottom }}>
      {wide && <Behind/>}
      <View style={wide ? [styles.barWide, { paddingHorizontal: gutter }] : styles.bar}>
        {wide && <View style={styles.name}><Mark size={34} edge={ink}/><T kind="heading" role="none" color={ink} style={turn}>Gridcast</T>{roomy && <T color={ink} style={[styles.does, turn]}>forecasts New York City's electricity use</T>}</View>}
        <View style={wide ? styles.tabsWide : [styles.tabs, large && styles.rows]}>{children}</View>
      </View>
    </View>
  );
}

function App() {
  const wide = useWide();
  const colors = useColors();
  const walk = useWalk(), all = useAll(), sky = useInk();
  const { top } = useSafeAreaInsets();
  useFocus(walk);
  return (
    <WalkContext value={{ ...walk, all }}>
      <Tabs options={{ backBehavior: 'history' }} style={[styles.app, { backgroundColor: colors.page, paddingTop: Platform.OS === 'web' ? 0 : top, flexDirection: wide ? 'column' : 'column-reverse' }]}>
        {Platform.OS !== 'web' && <><StatusBar barStyle={sky === PAPER ? 'light-content' : 'dark-content'}/><View style={[styles.status, { height: top }]}><Behind/></View></>}
        <TabList asChild>
          <Bar>
            <TabTrigger name="index" href="/" asChild><Tab path="/">Live</Tab></TabTrigger>
            <TabTrigger name="how-it-works" href="/how-it-works" asChild><Tab path="/how-it-works">How it works</Tab></TabTrigger>
            <TabTrigger name="scores" href="/scores" asChild><Tab path="/scores">Accuracy</Tab></TabTrigger>
            <TabTrigger name="record" href="/record" asChild><Tab path="/record">Record</Tab></TabTrigger>
            <TabTrigger name="about" href="/about" asChild><Tab path="/about">About</Tab></TabTrigger>
          </Bar>
        </TabList>
        <TabSlot style={styles.slot} renderFn={stop}/>
      </Tabs>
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
  screen: { flex: 1 },
  away: { visibility: 'hidden' } as object,
  status: { position: 'absolute', top: 0, left: 0, right: 0 },
  bar: { width: '100%' },
  barWide: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', width: '100%', height: 60 },
  name: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  does: { marginTop: 5 }, // on the line of the name
  tabs: { flexDirection: 'row' },
  rows: { flexWrap: 'wrap' },
  tabsWide: { flexDirection: 'row', gap: 28 },
  tab: { alignItems: 'center', justifyContent: 'center' },
  tabWide: { minHeight: 44 },
  tabNarrow: { flexGrow: 1, flexBasis: 'auto', minHeight: 60, borderTopWidth: 5, paddingBottom: 3, paddingHorizontal: 2 },
  fit: { textAlign: 'center' },
  under: { position: 'absolute', bottom: 2, height: 4, left: 0, right: 0 },
});
