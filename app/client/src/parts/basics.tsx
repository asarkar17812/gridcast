import { type Href, Link } from 'expo-router';
import Head from 'expo-router/head';
import { type ComponentProps, type ReactNode, type Ref, useEffect, useRef } from 'react';
import { ActivityIndicator, Linking, Platform, Pressable, ScrollView, type ScrollViewInstance, type StyleProp, StyleSheet, Text, type TextProps, View, type ViewInstance, type ViewStyle } from 'react-native';

import { type Face, face } from '../fonts';
import { PAINTS } from '../street/plan';
import { COAL, PAPER, RED, ROAD, size, useColors, useWide } from '../theme';
import { Words } from './change';
import { moveTo } from './glide';

const KINDS = { // size, line height, typeface
  title: [50, 54, 'sign'], phoneTitle: [29, 32, 'sign'], heading: [27, 31, 'sign'], huge: [54, 56, 'sign'], phoneHuge: [36, 39, 'sign'],
  large: [30, 36, 'sign'], phoneLarge: [25, 30, 'sign'], unit: [22, 26, 'sign'], sign: [25, 28, 'sign'], phoneSign: [20, 20, 'sign'], sill: [16, 18, 'sign'],
  lead: [19, 27, 'text'], body: [17, 25, 'text'], strong: [17, 25, 'bold'], small: [15, 20, 'text'], smallStrong: [15, 20, 'bold'],
  tiny: [13, 18, 'bold'], tinyText: [13, 18, 'text'], // on the windows of a house, where a phone has no room for more
} as const satisfies Record<string, [number, number, Face]>;
export type Kind = keyof typeof KINDS;
/** On the website, the lines of a heading are about as long as each other, so that none has a single word. */
const EVEN = Platform.OS === 'web' && ({ textWrap: 'balance' } as object);
const FULL = Platform.OS === 'web' && ({ textWrap: 'pretty' } as object); // and of a text, the last line has no single word either

export function T({ kind = 'body', soft, color, style, ...rest }: TextProps & { kind?: Kind; soft?: boolean; color?: string }) {
  const colors = useColors();
  const [points, line, name] = KINDS[kind];
  const heading = rest.role ? {} : kind === 'title' || kind === 'phoneTitle' ? { role: 'heading', 'aria-level': 1 } as const : kind === 'heading' ? { role: 'heading', 'aria-level': 2 } as const : {};
  return <Text {...heading} {...rest} style={[{ color: color ?? (soft ? colors.soft : colors.ink), ...face(name), fontSize: size(points), lineHeight: size(line) }, name === 'sign' ? EVEN : FULL, style]}/>;
}

/** The heading of a part of a page, everywhere of the same size. */
export function Section({ children, ...rest }: TextProps) {
  return <T kind={useWide() ? 'large' : 'phoneLarge'} role="heading" aria-level={2} {...rest}>{children}</T>;
}

/** The heading of something within a part. */
export function Sub({ children, ...rest }: TextProps) {
  return <T kind={useWide() ? 'sign' : 'phoneSign'} role="heading" aria-level={3} {...rest}>{children}</T>;
}

const screens = new Map<string, ScrollViewInstance | null>(), parts = new Map<string, () => number>(); // how far down a part begins, such as /#accuracy
/** Who follows a link wants to begin at the top of a screen or of its part, also on a screen that was scrolled before. Within
    a screen it glides there, or fades for who asked for less movement. */
export function toTop(path: string, how?: 'glide' | 'fade', done?: () => void): void {
  const screen = screens.get(path.split('#')[0]), to = () => parts.get(path)?.() ?? 0;
  if (!screen) return;
  if (Platform.OS !== 'web' || !how) {
    screen.scrollTo({ y: to(), animated: how === 'glide' });
    done?.();
    return;
  }
  moveTo(screen as unknown as HTMLElement, to, how, done);
  toPart(path.split('#')[1]);
}

/** The same, unless the top is still in view: no more than so many points above it. */
export function backToTop(path: string, how: 'glide' | 'fade', points: number) {
  const screen = screens.get(path) as unknown as HTMLElement | undefined;
  if (Platform.OS !== 'web' || (screen && screen.scrollTop > points)) toTop(path, how);
}

/** The keyboard and a screen reader go on from a part of the page, on the website. */
export function toPart(name = '') {
  const part = document.getElementById(name);
  if (!part) return false;
  part.tabIndex = -1;
  part.dataset.part = '';
  part.focus({ preventScroll: true });
  return true;
}

/** A thing on the website, and the page that it scrolls in. */
function inPage(view: ViewInstance | null) {
  const node = view as unknown as HTMLElement | null, main = Platform.OS === 'web' ? node?.closest('main') : undefined;
  return node && main ? { node, main } : undefined;
}

/** The same for anything on the website that has no address of its own. The page stays if it is already `inSight` and that is enough. */
export function toView(view: ViewInstance | null, still: boolean, inSight = false) {
  const at = inPage(view);
  if (!at) return;
  const down = () => at.node.getBoundingClientRect().top - at.main.getBoundingClientRect().top;
  if (!inSight || down() < 0) moveTo(at.main, () => down() + at.main.scrollTop, still ? 'fade' : 'glide');
  at.node.focus({ preventScroll: true });
}

/** Keeps something in its place in the window while what stands above it grows. What this returns is for when it has grown. */
export function hold(view: ViewInstance | null) {
  const at = inPage(view);
  if (!at) return () => {};
  const { node, main } = at, { top } = node.getBoundingClientRect(), { overflowAnchor: own } = main.style;
  main.style.overflowAnchor = 'none'; // some browsers do it by themselves, and then it would happen twice
  return () => {
    main.scrollTop += node.getBoundingClientRect().top - top;
    requestAnimationFrame(() => requestAnimationFrame(() => { main.style.overflowAnchor = own; }));
  };
}

/** On a phone, the page moves until this stands at its top, with what is below it. The keyboard stays where it is. */
export function upTo(view: ViewInstance | null, still: boolean) {
  const at = inPage(view);
  if (at) moveTo(at.main, () => at.node.getBoundingClientRect().top - at.main.getBoundingClientRect().top + at.main.scrollTop - 8, still ? 'fade' : 'glide');
}

/** Moves the page just so far that something lies in it whole, if it doesn't yet. */
export function intoView(view: ViewInstance | null, still: boolean, begun = false) {
  const at = inPage(view);
  if (!at) return;
  const place = () => {
    const page = at.main.getBoundingClientRect(), own = at.node.getBoundingClientRect(), below = own.bottom + 12 - page.bottom, above = own.top - 12 - page.top;
    return at.main.scrollTop + (above < 0 ? above : Math.max(0, Math.min(below, above)));
  };
  const down = at.node.getBoundingClientRect().top - at.main.getBoundingClientRect().top;
  if (begun && down >= 0 && down < at.main.clientHeight * 0.75) return;
  const goal = place(); // where it stands now: on the way, the page moves with it
  if (Math.abs(goal - at.main.scrollTop) > 1) moveTo(at.main, () => goal, still ? 'fade' : 'glide');
}

/** Before something at the end of a page goes, the page glides to where it can stay. */
export function closing(view: ViewInstance | null, still: boolean, close: () => void) {
  const at = inPage(view);
  if (!at) return close();
  const rest = at.main.scrollHeight - at.node.getBoundingClientRect().height - at.main.clientHeight;
  return at.main.scrollTop <= rest ? close() : moveTo(at.main, () => rest, still ? 'fade' : 'glide', close);
}

/** A part of a long screen, with an address of its own, is a block in the city: a street runs above it, whose sign has its name. */
export function Part({ path, name, title, children }: { path: string; name: string; title: string; children: ReactNode }) {
  const wide = useWide();
  const address = `${path}#${name}`, own = useRef<ViewInstance>(null), y = useRef(0);
  useEffect(() => {
    const web = Platform.OS === 'web', node = own.current as unknown as HTMLElement, main = web ? node.closest('main')! : undefined;
    parts.set(address, () => (main ? node.getBoundingClientRect().top - main.getBoundingClientRect().top + main.scrollTop : y.current));
    const forget = () => { parts.delete(address); };
    if (!main || window.location.hash !== `#${name}`) return forget;
    // Who opens the website here keeps it in view while what is above it still grows, until they move the page.
    const grows = new ResizeObserver(() => toTop(address)), hands = ['wheel', 'touchstart', 'pointerdown', 'keydown'];
    const end = () => { grows.disconnect(); hands.forEach((hand) => window.removeEventListener(hand, end)); };
    grows.observe(main.firstElementChild!);
    hands.forEach((hand) => window.addEventListener(hand, end, { passive: true }));
    const later = setTimeout(end, 8000);
    return () => { clearTimeout(later); end(); forget(); };
  }, [address, name]);
  return (
    <View ref={own} id={name} style={[styles.block, wide && styles.wideBlock]} onLayout={({ nativeEvent }) => { y.current = nativeEvent.layout.y; }}>
      <View aria-hidden style={[styles.street, wide && styles.wideStreet]}/>
      <Inside style={styles.corner}><View style={[styles.sign, wide && styles.wideSign]}><T kind={wide ? 'large' : 'unit'} role="heading" aria-level={2} color={PAPER}>{title}</T></View></Inside>
      {children}
    </View>
  );
}

/** One screen, which scrolls. The tab is the browser's, on the website. */
export function Screen({ path, tab, children }: { path: string; tab: string; children: ReactNode }) {
  const colors = useColors();
  const own = useRef<ScrollViewInstance>(null);
  useEffect(() => {
    screens.set(path, own.current);
    return () => { screens.delete(path); };
  }, [path]);
  return (
    <ScrollView ref={own} role="main" style={[styles.scrolls, { backgroundColor: colors.page }]} contentContainerStyle={styles.screen}>
      <Head><title>{tab}</title></Head>
      {children}
    </ScrollView>
  );
}

/** Keeps its content away from the edges, and lines short on a large display. */
export function Inside({ style, children }: { style?: StyleProp<ViewStyle>; children: ReactNode }) {
  const wide = useWide();
  return <View style={[styles.inside, wide && styles.wideInside, style]}>{children}</View>;
}

/** On the dark street it is a light sign, elsewhere a dark one. A quieter one is only outlined. It is as wide as the longest of `all` that it may say. */
export function Button({ label, all, onPress, onRoad, outlined, ...rest }: { label: string; all?: string[]; onPress: () => void; onRoad?: boolean; outlined?: boolean; 'aria-expanded'?: boolean; ref?: Ref<ViewInstance> }) {
  const colors = useColors();
  return (
    <Pressable role="button" onPress={onPress} {...rest}
      style={({ pressed }) => [styles.button, { backgroundColor: onRoad ? PAPER : colors.ink, opacity: pressed ? 0.85 : 1 }, outlined && [styles.outlined, { borderColor: colors.ink }]]}>
      <Steady all={all} kind="strong" color={onRoad ? COAL : outlined ? colors.ink : colors.page} style={styles.middle}>{label}</Steady>
    </Pressable>
  );
}

/** Things laid over each other on the website, so that the place is as high as the highest of them and nothing below moves. */
/** Two short texts, beside each other where there is room. */
export function Pair({ children }: { children: [ReactNode, ReactNode] }) {
  const wide = useWide();
  return <View style={wide ? styles.pair : styles.couple}>{children.map((text, i) => <View key={i} style={[styles.couple, wide && styles.half]}>{text}</View>)}</View>;
}

export const GRID = { display: 'grid' } as object, CELL = { gridArea: '1 / 1' } as object;

/** Words with room for the longest of those that may take their place, so that nothing below moves. */
export function Steady({ all, start, ...rest }: { all?: string[]; start?: string } & ComponentProps<typeof T>) {
  if (!all || Platform.OS !== 'web') return <T {...rest}/>;
  return <View style={GRID}>{all.map((text) => <T key={text} {...rest} aria-hidden aria-live={undefined} role="none" style={[rest.style, CELL, styles.hidden]}>{text}</T>)}<View style={CELL}>{start ? <T {...rest}>{start}<Words inline mark={String(rest.children)}>{String(rest.children).slice(start.length)}</Words></T> : <Words mark={String(rest.children)}><T {...rest}/></Words>}</View></View>;
}

/** What a button opens fades in, on the website. */
export const COMES = Platform.OS === 'web' && ({ animation: 'come 220ms ease-out' } as object);

/** Words for a screen reader alone. */
export const Unseen = ({ children, ...rest }: TextProps & { children: string }) => <T {...rest} style={styles.unseen}>{children}</T>;

/** A button that looks like a link: for what shows or hides something smaller. */
export function Quiet({ label, onPress, color, kind, style, ...rest }: { label: string; onPress: () => void; color?: string; kind?: Kind; 'aria-expanded'?: boolean; 'aria-label'?: string; style?: StyleProp<ViewStyle> }) {
  return <Pressable role="button" onPress={onPress} {...rest} style={[styles.quiet, style]}><T kind={kind} color={color} style={styles.link}>{label}</T></Pressable>;
}

/** A link to another screen. */
export function Go({ href, color, children }: { href: Href & string; color?: string; children: string }) {
  return <Link href={href} onPress={() => toTop(href)} style={styles.go}><T kind="strong" color={color} style={styles.link}>{children}</T></Link>;
}

/** Where a link that leaves the app leads. A browser follows it by itself, to a tab of its own if it's a website. A phone has to be told. */
export const leads = (href: string) => (Platform.OS === 'web' ? { href, ...(href.startsWith('http') && { hrefAttrs: { target: '_blank', rel: 'noopener' } }) } : { onPress: () => Linking.openURL(href) });

/** A link that leaves the app, on a line of its own or within a sentence. A `whole` one, such as a phone number, is never broken into two lines. */
export function Out({ href, color, inline, whole, children }: { href: string; color?: string; inline?: boolean; whole?: boolean; children: string }) {
  return <T role="link" kind={inline ? 'smallStrong' : 'strong'} color={color} style={[!inline && styles.go, styles.link, whole && styles.oneLine]} {...leads(href)}>{children}</T>;
}

/** What stands in for a screen's content until it is here. */
export function Waiting({ failed, onRoad, retry }: { failed: boolean; onRoad?: boolean; retry: () => void }) {
  const colors = useColors();
  if (!failed) return <ActivityIndicator aria-label="Loading" color={colors.ink} size="large" style={styles.waiting}/>;
  return (
    <View role="alert" style={styles.failed}>
      <T color={onRoad ? PAPER : undefined}>This didn't load. Check your connection, or try again later.</T>
      <Button label="Try again" onRoad={onRoad} onPress={retry}/>
    </View>
  );
}

/** What stands in for a screen that broke. Only a fresh page brings back what is missing. */
export const Broken = ({ again }: { again: () => void }) => (
  <View role="main" style={styles.broken}><View role="alert" style={styles.failed}><T>This page didn't load.</T><Button label="Load it again" onPress={again}/></View></View>
);

const styles = StyleSheet.create({
  broken: { flex: 1, alignItems: 'center', justifyContent: 'center', padding: 24 },
  scrolls: Platform.OS === 'web' ? ({ overflowY: 'scroll' } as object) : {}, // also on a short page, so that all are equally wide
  screen: { width: '100%', flexGrow: 1 },
  hidden: { visibility: 'hidden' } as object,
  pair: { flexDirection: 'row', gap: 72 },
  couple: { gap: 10 },
  half: { flex: 1 },
  inside: { width: '100%', maxWidth: 1280, alignSelf: 'center', paddingHorizontal: 16 },
  wideInside: { paddingHorizontal: 40 },
  block: { marginTop: 28, paddingTop: 8 },
  wideBlock: { marginTop: 36, paddingTop: 10 },
  street: { position: 'absolute', top: 16, left: 0, right: 0, height: 30, backgroundColor: ROAD, borderTopWidth: 6, borderColor: PAINTS.stone },
  wideStreet: { top: 20, height: 40 },
  corner: { paddingBottom: 18 },
  sign: { alignSelf: 'flex-start', margin: 2, backgroundColor: PAINTS.steel, borderWidth: 2, borderColor: PAPER, outlineWidth: 2, outlineStyle: 'solid', outlineColor: COAL, paddingHorizontal: 14, paddingVertical: 7 },
  wideSign: { paddingHorizontal: 18, paddingVertical: 9 },
  button: { minHeight: 50, paddingHorizontal: 24, paddingVertical: 11, borderBottomWidth: 5, borderColor: RED, alignItems: 'center', justifyContent: 'center' },
  middle: { textAlign: 'center' },
  outlined: { backgroundColor: 'transparent', borderWidth: 2, borderBottomWidth: 2 },
  quiet: { minHeight: 44, justifyContent: 'center', alignSelf: 'flex-start', userSelect: 'none' },
  link: { textDecorationLine: 'underline', ...(Platform.OS === 'web' && { whiteSpace: 'normal' } as object) }, // or a space at the end of a line would be underlined too
  oneLine: Platform.OS === 'web' ? { textWrap: 'nowrap' } as object : {},
  unseen: { position: 'absolute', width: 1, height: 1, overflow: 'hidden', ...(Platform.OS === 'web' ? { clipPath: 'inset(50%)' } as object : { opacity: 0 }) },
  go: { alignSelf: 'flex-start', paddingVertical: 10 },
  waiting: { marginVertical: 60 },
  failed: { gap: 14, alignItems: 'flex-start' },
});
