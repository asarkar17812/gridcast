import { useSyncExternalStore } from 'react';
import { Platform, useColorScheme, useWindowDimensions } from 'react-native';

// Blue is Gridcast's, dark is what happened, grey is somebody else's. Stripes mean made up. The same as on the web page.
const light = {
  page: '#f4f6f9', panel: '#ffffff', ink: '#14213a', soft: '#55627a', line: '#d8dee8', grid: '#e8ecf2', press: '#eaf1fb', tag: '#fdf4d7', control: '#7f8ba0',
  ours: '#257de0', link: '#1a5cb8', range90: '#dbe9fb', edge: '#4a86d4', range50: '#b4d2f6', other: '#8c959f', out: '#d03b2f', stripe: '#f2b90c', gap: '#14213a',
};
const dark: typeof light = {
  page: '#0f1622', panel: '#172133', ink: '#e9eef7', soft: '#a3afc3', line: '#2e3b52', grid: '#25314a', press: '#22314c', tag: '#2b2a1d', control: '#7c8aa3',
  ours: '#4c9cf2', link: '#83b8f7', range90: '#1d3659', edge: '#5b93d6', range50: '#27507f', other: '#8792a3', out: '#ff7c6b', stripe: '#d9a50a', gap: '#0f1622',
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
const useScreenKnown = () => useSyncExternalStore(() => () => {}, () => true, () => false);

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

/** Text grows with the reader's own setting: phones do that by themselves, browsers only for sizes in rem. */
export const size = (points: number) => (Platform.OS === 'web' ? (`${points / 16}rem` as unknown as number) : points);
