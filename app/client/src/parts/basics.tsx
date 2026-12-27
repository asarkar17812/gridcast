import { type Href, Link } from 'expo-router';
import Head from 'expo-router/head';
import type { ReactNode, Ref } from 'react';
import { ActivityIndicator, Linking, Pressable, ScrollView, type ScrollViewInstance, type StyleProp, StyleSheet, Text, type TextProps, View, type ViewStyle } from 'react-native';

import { face } from '../fonts';
import { size, useColors, useWide } from '../theme';

const KINDS = { // size, line height, weight
  title: [36, 40, 700], phoneTitle: [26, 31, 700], heading: [24, 29, 700], huge: [38, 44, 700], strong: [16, 24, 600], body: [16, 24, 400], small: [14, 20, 400], smallStrong: [14, 20, 600],
} as const;

export function T({ kind = 'body', soft, color, style, ...rest }: TextProps & { kind?: keyof typeof KINDS; soft?: boolean; color?: string }) {
  const colors = useColors();
  const [points, line, weight] = KINDS[kind];
  const heading = kind === 'title' || kind === 'phoneTitle' ? { role: 'heading', 'aria-level': 1 } as const : kind === 'heading' ? { role: 'heading', 'aria-level': 2 } as const : {};
  return <Text {...heading} {...rest} style={[{ color: color ?? (soft ? colors.soft : colors.ink), ...face(weight), fontSize: size(points), lineHeight: size(line) }, style]}/>;
}

/** One screen: scrolls, and keeps lines short on a large display. The tab is the browser's, on the website. */
export function Screen({ tab, title, lead, children, ref }: { tab: string; title: string; lead?: string; children: ReactNode; ref?: Ref<ScrollViewInstance> }) {
  const wide = useWide();
  return (
    <ScrollView ref={ref} role="main" contentContainerStyle={[styles.screen, wide && styles.wideScreen]}>
      <Head><title>{tab}</title></Head>
      <View style={styles.opening}>
        <T kind={wide ? 'title' : 'phoneTitle'}>{title}</T>
        {lead && <T style={styles.lead}>{lead}</T>}
      </View>
      {children}
    </ScrollView>
  );
}

export function Button({ label, onPress, main, quiet, small, ...rest }: { label: string; onPress: () => void; main?: boolean; quiet?: boolean; small?: boolean; 'aria-expanded'?: boolean }) {
  const colors = useColors();
  return (
    <Pressable role="button" onPress={onPress} {...rest}
      hitSlop={small ? 8 : 0}
      style={({ pressed }) => [styles.button, quiet && styles.quiet, small && styles.small, { borderColor: colors.ink, backgroundColor: main ? colors.ink : pressed ? colors.press : 'transparent', opacity: main && pressed ? 0.85 : 1 }]}>
      <T kind={small ? 'small' : 'strong'} color={main ? colors.panel : quiet ? colors.link : colors.ink} style={quiet && styles.link}>{label}</T>
    </Pressable>
  );
}

/** A link to another screen. */
export function Go({ href, children }: { href: Href; children: string }) {
  const colors = useColors();
  return <Link href={href}><T color={colors.link} style={styles.link}>{children}</T></Link>;
}

/** A link that leaves the app. */
export function Out({ href, children }: { href: string; children: string }) {
  const colors = useColors();
  return <T role="link" onPress={() => Linking.openURL(href)} color={colors.link} style={styles.link} {...{ href }}>{children}</T>;
}

/** A heading with a few short paragraphs. */
export function Note({ title, style, children }: { title: string; style?: StyleProp<ViewStyle>; children: ReactNode }) {
  return <View style={[styles.note, style]}><T kind="heading">{title}</T>{children}</View>;
}

/** What stands in for a screen's content until it is here. */
export function Waiting({ failed, retry }: { failed: boolean; retry: () => void }) {
  const colors = useColors();
  if (!failed) return <ActivityIndicator aria-label="Loading" color={colors.ours} size="large" style={styles.waiting}/>;
  return (
    <View role="alert" style={styles.failed}>
      <T>This did not load. Check your connection.</T>
      <Button label="Try again" onPress={retry}/>
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { width: '100%', maxWidth: 1120, alignSelf: 'center', paddingHorizontal: 16, paddingTop: 18, paddingBottom: 40 },
  wideScreen: { paddingHorizontal: 24, paddingTop: 28 },
  opening: { gap: 8, marginBottom: 18 },
  lead: { maxWidth: 680 },
  button: { minHeight: 48, paddingHorizontal: 18, paddingVertical: 11, borderWidth: 1, borderRadius: 6, alignItems: 'center', justifyContent: 'center' },
  quiet: { borderWidth: 0, paddingHorizontal: 0, alignSelf: 'flex-start' },
  small: { minHeight: 28, paddingVertical: 4, paddingHorizontal: 4 },
  link: { textDecorationLine: 'underline' },
  note: { gap: 10, maxWidth: 680 },
  waiting: { marginVertical: 60 },
  failed: { gap: 14, alignItems: 'flex-start' },
});
