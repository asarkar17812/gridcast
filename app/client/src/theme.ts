import { useSyncExternalStore } from 'react';
import { Platform, useColorScheme, useWindowDimensions } from 'react-native';

// The colours of the drawing, the same by day and by night. On a chart yellow is Gridcast's forecast and nothing else, and red
// is what happened. The street's rough estimate and the averages of past days are white.
export const COAL = '#122022', PAPER = '#f7f4e6', ROAD = '#2a3234', YELLOW = '#ffcb2e', GLOW = '#ffeeb3', PALE = '#ffdf7d', RED = '#d3261b', TEAL = '#0b5f6b';

export type Tones = { inner: string; outer: string }; // of a band
export const FORECAST: Tones = { inner: YELLOW, outer: PALE }, PLAIN: Tones = { inner: '#ffffff', outer: '#dde2d8' };

// The colours around it: concrete by day, asphalt by night.
const light = {
  page: '#d5d8d1', panel: PAPER, ink: COAL, soft: '#3d4a49', rule: '#8f9992', press: '#c3c8c0', bar: PAPER, mark: GLOW,
};
const dark: typeof light = {
  page: '#182224', panel: '#263234', ink: PAPER, soft: '#b9c3bd', rule: '#5b6968', press: '#334144', bar: '#101819', mark: '#4d451f',
};

/** In the website's pages the colours have names, so that the right ones show before any script has run: see app/+html.tsx. */
const named = Object.fromEntries(Object.keys(light).map((name) => [name, `var(--${name})`])) as typeof light;
const css = (colors: typeof light) => `:root{${Object.entries(colors).map(([name, color]) => `--${name}:${color}`).join(';')}}`;
export const colorNames = `${css(light)}@media(prefers-color-scheme:dark){${css(dark)}}`;

export function useColors() {
  const scheme = useColorScheme();
  return Platform.OS === 'web' ? named : scheme === 'dark' ? dark : light;
}

/** The website's pages are written in advance, for no screen in particular. Only then is the visitor's screen known. */
export const useScreenKnown = () => useSyncExternalStore(() => () => {}, () => true, () => false);

/** How much larger than usual the reader has set their text. */
export function useTextScale() {
  const { fontScale } = useWindowDimensions();
  const known = useScreenKnown();
  if (Platform.OS !== 'web') return fontScale;
  return known ? parseFloat(getComputedStyle(document.documentElement).fontSize) / 16 : 1;
}

/** Is there room for this much, at the reader's text size? */
export function useRoom(points: number) {
  const { width } = useWindowDimensions();
  const scale = useTextScale();
  return useScreenKnown() && width / scale >= points;
}

/** Room for two columns? */
export const useWide = () => useRoom(820);

/** The distance of text from the window's edge. On a very large display everything stands in the middle. */
export function useGutter() {
  const { width } = useWindowDimensions();
  return useWide() ? Math.max(40, (width - 1280) / 2 + 40) : 16;
}

/** Text grows with the reader's own setting: phones do that by themselves, browsers only for sizes in rem. */
export const size = (points: number) => (Platform.OS === 'web' ? (`${points / 16}rem` as unknown as number) : points);
