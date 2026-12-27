import { type Href, Link } from 'expo-router';
import Head from 'expo-router/head';
import { type ReactNode, useEffect, useRef } from 'react';
import { ActivityIndicator, Linking, Platform, Pressable, ScrollView, type ScrollViewInstance, type StyleProp, StyleSheet, Text, type TextProps, View, type ViewStyle } from 'react-native';

import { type Face, face } from '../fonts';
import { COAL, PAPER, RED, size, useColors, useWide } from '../theme';

const KINDS = { // size, line height, typeface
  title: [50, 54, 'sign'], phoneTitle: [29, 32, 'sign'], heading: [27, 31, 'sign'], huge: [54, 56, 'sign'], phoneHuge: [36, 39, 'sign'],
  large: [30, 36, 'sign'], phoneLarge: [25, 30, 'sign'], unit: [22, 26, 'sign'], sign: [25, 28, 'sign'], phoneSign: [20, 20, 'sign'],
  lead: [19, 27, 'text'], body: [17, 25, 'text'], strong: [17, 25, 'bold'], small: [15, 20, 'text'], smallStrong: [15, 20, 'bold'],
} as const satisfies Record<string, [number, number, Face]>;
export type Kind = keyof typeof KINDS;
/** On the website, the lines of a heading are about as long as each other, so that none has a single word. */
const EVEN = Platform.OS === 'web' && ({ textWrap: 'balance' } as object);

export function T({ kind = 'body', soft, color, style, ...rest }: TextProps & { kind?: Kind; soft?: boolean; color?: string }) {
  const colors = useColors();
  const [points, line, name] = KINDS[kind];
  const heading = rest.role ? {} : kind === 'title' || kind === 'phoneTitle' ? { role: 'heading', 'aria-level': 1 } as const : kind === 'heading' ? { role: 'heading', 'aria-level': 2 } as const : {};
  return <Text {...heading} {...rest} style={[{ color: color ?? (soft ? colors.soft : colors.ink), ...face(name), fontSize: size(points), lineHeight: size(line) }, name === 'sign' && EVEN, style]}/>;
}

/** The heading of a part of a page, everywhere of the same size. */
export function Section({ children, ...rest }: TextProps) {
  return <T kind={useWide() ? 'large' : 'phoneLarge'} role="heading" aria-level={2} {...rest}>{children}</T>;
}

const screens = new Map<string, ScrollViewInstance | null>();
/** Who follows a link wants to begin at the top, also on a screen that was scrolled before. */
export const toTop = (path: string, animated = false, y = 0) => screens.get(path)?.scrollTo({ y, animated });

/** One screen, which scrolls. The tab is the browser's, on the website. */
export function Screen({ path, tab, children }: { path: string; tab: string; children: ReactNode }) {
  const colors = useColors();
  const own = useRef<ScrollViewInstance>(null);
  useEffect(() => {
    screens.set(path, own.current);
    return () => { screens.delete(path); };
  }, [path]);
  return (
    <ScrollView ref={own} role="main" style={{ backgroundColor: colors.page }} contentContainerStyle={styles.screen}>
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

/** On the dark street it is a light sign, elsewhere a dark one. */
export function Button({ label, onPress, onRoad, ...rest }: { label: string; onPress: () => void; onRoad?: boolean; 'aria-expanded'?: boolean }) {
  const colors = useColors();
  return (
    <Pressable role="button" onPress={onPress} {...rest}
      style={({ pressed }) => [styles.button, { backgroundColor: onRoad ? PAPER : colors.ink, opacity: pressed ? 0.85 : 1 }]}>
      <T kind="strong" color={onRoad ? COAL : colors.page}>{label}</T>
    </Pressable>
  );
}

/** Words for a screen reader alone. */
export const Unseen = ({ children }: { children: string }) => <T style={styles.unseen}>{children}</T>;

/** A button that looks like a link: for what shows or hides something smaller. */
export function Quiet({ label, onPress, color, kind, ...rest }: { label: string; onPress: () => void; color?: string; kind?: Kind; 'aria-expanded'?: boolean; 'aria-label'?: string }) {
  return <Pressable role="button" onPress={onPress} style={styles.quiet} {...rest}><T kind={kind} color={color} style={styles.link}>{label}</T></Pressable>;
}

/** A link to another screen. */
export function Go({ href, color, children }: { href: Href & string; color?: string; children: string }) {
  return <Link href={href} onPress={() => toTop(href)} style={styles.go}><T kind="strong" color={color} style={styles.link}>{children}</T></Link>;
}

/** A link that leaves the app, on a line of its own or within a sentence. */
export function Out({ href, color, inline, children }: { href: string; color?: string; inline?: boolean; children: string }) {
  return <T role="link" kind={inline ? 'smallStrong' : 'strong'} onPress={() => Linking.openURL(href)} color={color} style={[!inline && styles.go, styles.link]} {...{ href }}>{children}</T>;
}

/** What stands in for a screen's content until it is here. */
export function Waiting({ failed, onRoad, retry }: { failed: boolean; onRoad?: boolean; retry: () => void }) {
  const colors = useColors();
  if (!failed) return <ActivityIndicator aria-label="Loading" color={colors.ink} size="large" style={styles.waiting}/>;
  return (
    <View role="alert" style={styles.failed}>
      <T color={onRoad ? PAPER : undefined}>This didn't load. Check your connection.</T>
      <Button label="Try again" onRoad={onRoad} onPress={retry}/>
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { width: '100%', flexGrow: 1 },
  inside: { width: '100%', maxWidth: 1280, alignSelf: 'center', paddingHorizontal: 16 },
  wideInside: { paddingHorizontal: 40 },
  button: { minHeight: 50, paddingHorizontal: 24, paddingVertical: 11, borderBottomWidth: 5, borderColor: RED, alignItems: 'center', justifyContent: 'center' },
  quiet: { minHeight: 44, justifyContent: 'center', alignSelf: 'flex-start', userSelect: 'none' },
  link: { textDecorationLine: 'underline' },
  unseen: { position: 'absolute', width: 1, height: 1, overflow: 'hidden', ...(Platform.OS === 'web' ? { clipPath: 'inset(50%)' } as object : { opacity: 0 }) },
  go: { alignSelf: 'flex-start', paddingVertical: 10 },
  waiting: { marginVertical: 60 },
  failed: { gap: 14, alignItems: 'flex-start' },
});
