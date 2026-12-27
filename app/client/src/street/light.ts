// The light over the street: one flat sky for each part of the day and each weather, and the colour it throws on the walls.
import { useSyncExternalStore } from 'react';

import { COAL, PAPER } from '../theme';

export type Weather = 'clear' | 'clouds' | 'rain' | 'snow';
export type Light = {
  sky: string; low: string; far: string; // above, near the roofs, and the buildings far away
  on: string; // what the walls' own colours are multiplied by
  ink: string; // words on the sky
  clouds?: [low: string, high: string]; // the higher ones reach the top of the picture
  moon?: boolean; falls?: 'rain' | 'snow';
};
/** What the light depends on. The weather is known only on the live page, a storm only on one example day. */
export type Skies = { sunrise: number; sunset: number; storm?: { clock: number } | null; hours: { clock: number; sky?: Weather }[] };

const SKIES = {
  night: { sky: '#12312f', low: '#1d4541', far: '#0c2423', on: '#5a7f7c', ink: PAPER, moon: true },
  dawn: { sky: '#2c5658', low: '#d98b6a', far: '#1f4445', on: '#76908e', ink: PAPER, moon: true },
  sunrise: { sky: '#f2b08c', low: '#fadca6', far: '#d48f76', on: '#f4cdb8', ink: COAL },
  morning: { sky: '#c2dfd3', low: '#f8ebbd', far: '#9fc3b6', on: '#fff3dc', ink: COAL },
  noon: { sky: '#9dd0dc', low: '#c6e6e4', far: '#79b3c0', on: '#ffffff', ink: COAL },
  late: { sky: '#f1cf88', low: '#fae9ba', far: '#d5aa62', on: '#ffe9bf', ink: COAL },
  sunset: { sky: '#ea8a5c', low: '#f8bf80', far: '#b96149', on: '#eeb299', ink: COAL },
  dusk: { sky: '#2b525a', low: '#c96b4c', far: '#1c3f45', on: '#6f8785', ink: PAPER, moon: true },
  heavy: { sky: '#93a594', low: '#dcd7a4', far: '#73877a', on: '#cfd2bd', ink: COAL },
  storm: { sky: '#46554f', low: '#66766e', far: '#33413c', on: '#7f8d86', ink: PAPER, falls: 'rain', clouds: ['#5a6a63', '#3b4944'] },
} satisfies Record<string, Light>;

const parts = (color: string) => [1, 3, 5].map((i) => parseInt(color.slice(i, i + 2), 16));
const hex = (rgb: number[]) => `#${rgb.map((part) => Math.round(part).toString(16).padStart(2, '0')).join('')}`;
export const mix = (from: string, to: string, share: number) => (share <= 0 ? from : share >= 1 ? to : hex(parts(from).map((part, i) => part + (parts(to)[i] - part) * share)));
/** A wall's colour in this light. */
export const lit = (color: string, { on }: Light) => hex(parts(color).map((part, i) => (part * parts(on)[i]) / 255));

const GREY = { clouds: '#b7c4c1', rain: '#8b9c98', snow: '#cdd6d5' };
const known = new Map<string, Light>(); // each light is made once, so that an unchanged one is the same object

function weathered(name: keyof typeof SKIES, weather: Weather): Light {
  const light: Light = SKIES[name];
  if (weather === 'clear') return light;
  const made = known.get(name + weather);
  if (made) return made;
  const grey = light.moon ? '#3a4a4a' : GREY[weather], share = light.moon ? 0.45 : 0.7, sky = mix(light.sky, grey, share);
  const next: Light = {
    ...light, sky, low: mix(light.low, grey, share * 0.8), far: mix(light.far, grey, share * 0.7), on: mix(light.on, light.moon ? '#5f7573' : '#d3d9d4', share),
    clouds: light.moon ? [mix(sky, '#ffffff', 0.07), mix(sky, '#000000', 0.14)] : [mix(sky, '#ffffff', 0.3), mix(sky, '#ffffff', 0.12)],
    falls: weather === 'clouds' ? undefined : weather,
  };
  known.set(name + weather, next);
  return next;
}

/** The light in one hour of a day. A storm shows only once the reader has asked what happened. */
export function lightAt({ sunrise, sunset, storm, hours }: Skies, at: number, happened = false): Light {
  const { clock, sky = 'clear' } = hours[at];
  const since = storm && happened ? clock - storm.clock : -9;
  if (since === -1) return SKIES.heavy;
  if (since >= 0 && since < 3) return SKIES.storm;
  const name = clock < sunrise - 1 || clock > sunset + 1 ? 'night'
    : clock < sunrise ? 'dawn'
      : clock === sunrise ? 'sunrise'
        : clock < sunrise + 3 ? 'morning'
          : clock < sunset - (sunset > 18 ? 2 : 1) ? 'noon'
            : clock < sunset ? 'late'
              : clock === sunset ? 'sunset' : 'dusk';
  return weathered(name, sky);
}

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
