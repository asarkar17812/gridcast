import { useSyncExternalStore } from 'react';
import { Platform, useColorScheme, useWindowDimensions } from 'react-native';

// The colours of the drawing, the same by day and by night. On a chart yellow is Gridcast's forecast and nothing else, and red
// is what happened. The street's rough estimate and the averages of past days are white, or PLAIN as a band.
export const COAL = '#122022', PAPER = '#f7f4e6', ROAD = '#2a3234', YELLOW = '#ffcb2e', GLOW = '#ffeeb3', PALE = '#ffdf7d', STRIPE = '#ffe694', RED = '#d3261b', TEAL = '#0b5f6b', PLAIN = '#f1f3ec';

/** A drawing keeps its colours where a browser gives the page its own, as with Windows' high contrast. */
export const DRAWN = Platform.OS === 'web' && ({ forcedColorAdjust: 'none' } as object);

// The colours around it: concrete by day, asphalt by night.
const light = {
  page: '#d5d8d1', panel: PAPER, ink: COAL, soft: '#3d4a49', rule: '#8f9992', press: '#c3c8c0', bar: PAPER, mark: GLOW,
};
const dark: typeof light = {
  page: '#182224', panel: '#263234', ink: PAPER, soft: '#b9c3bd', rule: '#5b6968', press: '#334144', bar: '#101819', mark: '#4d451f',
};

// The houses on the record page, by day and by night. Their windows are the same in both.
const day = {
  cold: '#c2ced4', cool: '#c2dfd3', mild: '#9dd0dc', warm: '#f6cf9f', far: '#a3bcc2', onsky: COAL,
  ox: '#8c3b30', brown: '#80503a', brick: '#a9432c', steel: '#2d6b55', wood: '#93613d', tar: '#454a46', stone: '#dedccb', leaf: '#5d8a4a', fence: '#8f9992',
};
const night: typeof day = {
  cold: '#1c3a3d', cool: '#17383a', mild: '#12312f', warm: '#33403a', far: '#0c2423', onsky: PAPER,
  ox: '#5e3029', brown: '#553c30', brick: '#70352a', steel: '#27564a', wood: '#5f4632', tar: '#2c3230', stone: '#a9b0a2', leaf: '#39583a', fence: '#5b6968',
};

/** In the website's pages the colours have names, so that the right ones show before any script has run: see app/+html.tsx. */
const names = <Colors extends object>(colors: Colors) => Object.fromEntries(Object.keys(colors).map((name) => [name, `var(--${name})`])) as Colors;
const named = names(light), namedWalls = names(day);
const css = (colors: object) => Object.entries(colors).map(([name, color]) => `--${name}:${color}`).join(';');
const atNight = css({ ...dark, ...night });
/** By night: where the system is dark, or where an extension of the browser asks for a dark page (data-theme, in app/+html.tsx). */
export const colorNames = `:root{${css({ ...light, ...day })}}@media(prefers-color-scheme:dark){:root{${atNight}}}:root[data-theme=dark]{color-scheme:dark;${atNight}}`;

export function useColors() {
  const scheme = useColorScheme();
  return Platform.OS === 'web' ? named : scheme === 'dark' ? dark : light;
}

export type Walls = typeof day;
export function useWalls() {
  const scheme = useColorScheme();
  return Platform.OS === 'web' ? namedWalls : scheme === 'dark' ? night : day;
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

/** The width of a browser's scroll bar, which takes its room from the page. On phones and most Macs it lies on top: 0. */
const measured = new Map<number, number>(); // by the browser's zoom, which changes it
function barOf() {
  const zoom = window.devicePixelRatio;
  if (!measured.has(zoom)) {
    const box = document.createElement('div');
    box.style.cssText = 'position:absolute;top:-99px;width:60px;height:60px;overflow:scroll';
    document.body.append(box);
    measured.set(zoom, box.offsetWidth - box.clientWidth);
    box.remove();
  }
  return measured.get(zoom)!;
}
export const useBar = () => (useScreenKnown() && Platform.OS === 'web' ? barOf() : 0);

/** The width of a page: of the window, without the scroll bar. */
export function usePage() {
  const { width } = useWindowDimensions();
  return width - useBar();
}

/** The distance of text from the page's edge. On a very large display everything stands in the middle, and `useMargin` is beside it. */
export const gutterOf = (width: number, wide: boolean) => (wide ? Math.max(40, (width - 1280) / 2 + 40) : 16);
export const useGutter = () => gutterOf(usePage(), useWide());
export function useMargin() {
  const page = usePage();
  return useScreenKnown() ? Math.max(0, (page - 1280) / 2) : 0;
}

/** Text grows with the reader's own setting: phones do that by themselves, browsers only for sizes in rem. */
export const size = (points: number) => (Platform.OS === 'web' ? (`${points / 16}rem` as unknown as number) : points);
