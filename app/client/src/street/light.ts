// The light over the street: one flat sky for each part of the day and each weather, and the colour it throws on the walls.
import { useSyncExternalStore } from 'react';

import { COAL, PAPER } from '../theme';

export type Weather = 'clear' | 'clouds' | 'rain' | 'storm' | 'snow';
export type Light = {
  sky: string; low: string; far: string; // above, near the roofs, and the buildings far away
  on: string; // what the walls' own colours are multiplied by
  ink: string; // words on the sky
  clouds?: [low: string, high: string]; // the higher ones reach the top of the picture
  moon?: boolean; falls?: 'rain' | 'snow'; bolts?: boolean;
};
/** What the picture around the numbers depends on: the month, the sun by the clock, and the weather. */
export type Skies = {
  month: number; sunrise: number; sunset: number; hours: { clock: number; sky?: Weather }[];
  hot?: boolean; // 90 degrees or more
  snow?: boolean; // it lies on the roofs from the first hour on. Otherwise it gathers while it falls
  storm?: { clock: number } | null; // on one example day, once the reader has asked what happened
};

const SKIES = {
  night: { sky: '#12312f', low: '#1d4541', far: '#0c2423', on: '#5a7f7c', ink: PAPER, moon: true },
  dawn: { sky: '#2c5658', low: '#d98b6a', far: '#1f4445', on: '#76908e', ink: PAPER, moon: true },
  sunrise: { sky: '#f2b08c', low: '#fadca6', far: '#d48f76', on: '#f4cdb8', ink: COAL },
  morning: { sky: '#c2dfd3', low: '#f8ebbd', far: '#9fc3b6', on: '#fff3dc', ink: COAL },
  noon: { sky: '#9dd0dc', low: '#c6e6e4', far: '#79b3c0', on: '#ffffff', ink: COAL },
  late: { sky: '#f1cf88', low: '#fae9ba', far: '#d5aa62', on: '#ffe9bf', ink: COAL },
  sunset: { sky: '#ea8a5c', low: '#f8bf80', far: '#b96149', on: '#eeb299', ink: COAL },
  dusk: { sky: '#2b525a', low: '#c96b4c', far: '#1c3f45', on: '#6f8785', ink: PAPER, moon: true },
  // From November to February the low sun gives no warmth: only a strip above the roofs is still orange.
  coldSunrise: { sky: '#b3b1c2', low: '#f0c3a4', far: '#8d8ca2', on: '#dccbcd', ink: COAL },
  coldLate: { sky: '#c2ced4', low: '#f3dfba', far: '#9babb3', on: '#ece6e0', ink: COAL },
  coldSunset: { sky: '#9a9ab6', low: '#f0ad8a', far: '#727390', on: '#cbb9c1', ink: COAL },
  heavy: { sky: '#93a594', low: '#dcd7a4', far: '#73877a', on: '#cfd2bd', ink: COAL },
  storm: { sky: '#46554f', low: '#66766e', far: '#33413c', on: '#7f8d86', ink: PAPER, falls: 'rain', bolts: true, clouds: ['#5a6a63', '#3b4944'] },
} satisfies Record<string, Light>;

const parts = (color: string) => [1, 3, 5].map((i) => parseInt(color.slice(i, i + 2), 16));
const hex = (rgb: number[]) => `#${rgb.map((part) => Math.round(part).toString(16).padStart(2, '0')).join('')}`;
export const mix = (from: string, to: string, share: number) => (share <= 0 ? from : share >= 1 ? to : hex(parts(from).map((part, i) => part + (parts(to)[i] - part) * share)));
/** A wall's colour in this light. */
export const lit = (color: string, { on }: Light) => hex(parts(color).map((part, i) => (part * parts(on)[i]) / 255));

const GREY = { clouds: '#b7c4c1', rain: '#8b9c98', storm: '#52635d', snow: '#cdd6d5' };
const known = new Map<string, Light>(); // each light is made once, so that an unchanged one is the same object

function weathered(name: keyof typeof SKIES, weather: Weather): Light {
  const light: Light = SKIES[name];
  if (weather === 'clear') return light;
  const made = known.get(name + weather);
  if (made) return made;
  const dark = light.moon || weather === 'storm', grey = light.moon ? '#3a4a4a' : GREY[weather], share = light.moon ? 0.45 : weather === 'storm' ? 0.9 : 0.7, sky = mix(light.sky, grey, share);
  const next: Light = {
    ...light, sky, ink: dark ? PAPER : light.ink, low: mix(light.low, grey, share * 0.8), far: mix(light.far, grey, share * 0.7), on: mix(light.on, light.moon ? '#5f7573' : weather === 'storm' ? '#8b9992' : '#d3d9d4', share),
    clouds: dark ? [mix(sky, '#ffffff', 0.07), mix(sky, '#000000', 0.14)] : [mix(sky, '#ffffff', 0.3), mix(sky, '#ffffff', 0.12)],
    falls: weather === 'clouds' ? undefined : weather === 'snow' ? 'snow' : 'rain', bolts: weather === 'storm',
  };
  known.set(name + weather, next);
  return next;
}

/** On a hot day the sky glows. */
function hazy(light: Light): Light {
  if (light.moon || light.clouds) return light;
  const share = light.sky === SKIES.sunset.sky ? 0.2 : 0.85;
  const made = known.get(light.sky) ?? { ...light, sky: mix(light.sky, '#f9bd80', share), low: mix(light.low, '#ffe6b0', share), far: mix(light.far, '#dc9a5c', share) };
  known.set(light.sky, made);
  return made;
}

/** The light in one hour of a day. A storm shows only once the reader has asked what happened. */
export function lightAt({ month, sunrise, sunset, storm, hot, hours }: Skies, at: number, happened = false): Light {
  const { clock, sky = 'clear' } = hours[at];
  const since = storm && happened ? clock - storm.clock : -9;
  if (since === -1) return SKIES.heavy;
  if (since >= 0 && since < 3) return SKIES.storm;
  const winter = month > 10 || month < 3;
  const name = clock < sunrise - 1 || clock > sunset + 1 ? 'night'
    : clock < sunrise ? 'dawn'
      : clock === sunrise ? (winter ? 'coldSunrise' : 'sunrise')
        : clock < sunrise + 3 ? 'morning'
          : clock < sunset - (sunset > 18 ? 2 : 1) ? 'noon'
            : clock < sunset ? (winter ? 'coldLate' : 'late')
              : clock === sunset ? (winter ? 'coldSunset' : 'sunset') : 'dusk';
  return hot ? hazy(weathered(name, sky)) : weathered(name, sky);
}

/** How far the light of one hour has turned into the next one's: it holds for a while, and turns in the middle. */
export const turned = (part: number) => { const share = Math.max(0, Math.min(1, (part - 0.3) / 0.4)); return share * share * (3 - 2 * share); };
/** The colour for words on a sky between two others: the one that is easier to read. */
export const inkOn = (sky: string) => {
  const [r, g, b] = parts(sky).map((part) => (part / 255 <= 0.04045 ? part / 255 / 12.92 : ((part / 255 + 0.055) / 1.055) ** 2.4));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.195 ? COAL : PAPER;
};

/** The colour at the very top of the picture. */
export const topOf = ({ sky, clouds }: Light) => clouds?.[1] ?? sky;

// The bar above the picture is part of its sky, but belongs to the frame around all screens. So the sky is told here:
// its colour, which glides, and the colour of words on it.
export type Above = { back: string; ink: string };
let above: Above = { back: SKIES.night.sky, ink: SKIES.night.ink };
const first = above;
const watchers = new Set<() => void>();
export function setAbove(back: string, ink: string) {
  if (back === above.back && ink === above.ink) return;
  above = { back, ink };
  watchers.forEach((tell) => tell());
}
const watch = (tell: () => void) => { watchers.add(tell); return () => { watchers.delete(tell); }; };
export const useAbove = <Key extends keyof Above>(key: Key) => useSyncExternalStore(watch, () => above[key], () => first[key]);
