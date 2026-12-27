import { type Href, Link } from 'expo-router';
import Head from 'expo-router/head';
import type { ReactNode, Ref } from 'react';
import { ActivityIndicator, Linking, Pressable, ScrollView, type ScrollViewInstance, type StyleProp, StyleSheet, Text, type TextProps, View, type ViewStyle } from 'react-native';

import { type Face, face } from '../fonts';
import { COAL, PAPER, RED, size, useColors, useWide } from '../theme';

const KINDS = { // size, line height, typeface
  title: [50, 54, 'sign'], phoneTitle: [29, 32, 'sign'], heading: [27, 31, 'sign'], huge: [54, 56, 'sign'], phoneHuge: [36, 39, 'sign'],
  large: [30, 36, 'sign'], phoneLarge: [25, 30, 'sign'], unit: [22, 26, 'sign'], sign: [25, 28, 'sign'], phoneSign: [20, 20, 'sign'],
  lead: [19, 27, 'text'], body: [17, 25, 'text'], strong: [17, 25, 'bold'], small: [15, 20, 'text'], smallStrong: [15, 20, 'bold'],
} as const satisfies Record<string, [number, number, Face]>;
export type Kind = keyof typeof KINDS;

export function T({ kind = 'body', soft, color, style, ...rest }: TextProps & { kind?: Kind; soft?: boolean; color?: string }) {
  const colors = useColors();
  const [points, line, name] = KINDS[kind];
  const heading = kind === 'title' || kind === 'phoneTitle' ? { role: 'heading', 'aria-level': 1 } as const : kind === 'heading' ? { role: 'heading', 'aria-level': 2 } as const : {};
  return <Text {...heading} {...rest} style={[{ color: color ?? (soft ? colors.soft : colors.ink), ...face(name), fontSize: size(points), lineHeight: size(line) }, style]}/>;
}

/** One screen, which scrolls. The tab is the browser's, on the website. */
export function Screen({ tab, children, ref }: { tab: string; children: ReactNode; ref?: Ref<ScrollViewInstance> }) {
  const colors = useColors();
  return (
    <ScrollView ref={ref} role="main" style={{ backgroundColor: colors.page }} contentContainerStyle={styles.screen}>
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

/** A button that looks like a link: for what shows or hides something smaller. */
export function Quiet({ label, onPress, color, kind, ...rest }: { label: string; onPress: () => void; color?: string; kind?: Kind; 'aria-expanded'?: boolean }) {
  return <Pressable role="button" onPress={onPress} style={styles.quiet} {...rest}><T kind={kind} color={color} style={styles.link}>{label}</T></Pressable>;
}

/** A link to another screen. */
export function Go({ href, color, children }: { href: Href; color?: string; children: string }) {
  return <Link href={href} style={styles.go}><T kind="strong" color={color} style={styles.link}>{children}</T></Link>;
}

/** A link that leaves the app, on a line of its own or within a sentence. */
export function Out({ href, color, inline, children }: { href: string; color?: string; inline?: boolean; children: string }) {
  return <T role="link" kind={inline ? 'smallStrong' : 'strong'} onPress={() => Linking.openURL(href)} color={color} style={[!inline && styles.go, styles.link]} {...{ href }}>{children}</T>;
}

/** What stands in for a screen's content until it is here. */
export function Waiting({ failed, retry }: { failed: boolean; retry: () => void }) {
  const colors = useColors();
  if (!failed) return <ActivityIndicator aria-label="Loading" color={colors.ink} size="large" style={styles.waiting}/>;
  return (
    <View role="alert" style={styles.failed}>
      <T>This didn't load. Check your connection.</T>
      <Button label="Try again" onPress={retry}/>
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { width: '100%', flexGrow: 1 },
  inside: { width: '100%', maxWidth: 1280, alignSelf: 'center', paddingHorizontal: 16 },
  wideInside: { paddingHorizontal: 40 },
  button: { minHeight: 50, paddingHorizontal: 24, paddingVertical: 11, borderBottomWidth: 5, borderColor: RED, alignItems: 'center', justifyContent: 'center' },
  quiet: { minHeight: 44, justifyContent: 'center', alignSelf: 'flex-start' },
  link: { textDecorationLine: 'underline' },
  go: { alignSelf: 'flex-start', paddingVertical: 10 },
  waiting: { marginVertical: 60 },
  failed: { gap: 14, alignItems: 'flex-start' },
});
