import { ScrollViewStyleReset, useServerDocumentContext } from 'expo-router/html';
import type { PropsWithChildren } from 'react';

import saved from '../saved.json';
import { lightAt } from '../street/light';
import { keyframes } from '../street/weather';
import { colorNames } from '../theme';

// The pages are written in advance, for a day in July. On a phone they show before any other script has run, so this one gives
// the picture the sky of this hour in New York: one letter for each hour of each month, which stands for a colour.
const DAY = Array.from({ length: 24 }, (_, clock) => ({ clock }));
const skies = saved.year.months.map(({ month, sunrise, sunset }) => DAY.map((_, at) => lightAt({ month, sunrise, sunset, hours: DAY }, at)));
const looks = [...new Set(skies.flat().map(({ sky, ink }) => `${sky} ${ink}`))];
const SKY = `(()=>{const [month,hour]=new Date().toLocaleString('en-US',{timeZone:'America/New_York',month:'numeric',hour:'numeric',hourCycle:'h23'}).split(/\\D+/),
look=${JSON.stringify(looks)}[parseInt(${JSON.stringify(skies.map((day) => day.map(({ sky, ink }) => looks.indexOf(`${sky} ${ink}`).toString(36)).join('')))}[month-1]?.[hour%24],36)]?.split(' '),
page=document.documentElement;if(look){page.dataset.sky='';page.style.setProperty('--sky',look[0]);page.style.setProperty('--on-sky',look[1])}})()`;

// The service is asked for a page's answer while the scripts still load. They then find it in the browser.
const ASK = `(()=>{const name={'/':'live','/how-it-works':'real','/record':'record'}[location.pathname];
if(name)document.head.append(Object.assign(document.createElement('link'),{rel:'preload',as:'fetch',crossOrigin:'anonymous',href:'/api/'+name}))})()`;

// With the system's own colours, as in Windows' high contrast, whatever is chosen or open has the system's highlight, and not
// the field that moves to it (data-field). The days in a month's house have a ring of their own, on a drawing.
const CHOSEN = ':is([role=radio][aria-checked=true],[role=listitem]>[aria-expanded=true],[role=navigation] [aria-current])', DAYS = '[role=radiogroup][aria-label^="Days of"]';
const CONTRAST = `@media(forced-colors:active){:has(>svg:only-child),${CHOSEN},${DAYS}{forced-color-adjust:none}
[role=radio]>*,[role=navigation] a{border-color:Canvas!important}[data-field]{display:none!important}
${CHOSEN}:not(${DAYS} *){background:Highlight!important}${CHOSEN}:not(${DAYS} *) [dir=auto]{color:HighlightText!important}}`;

/** The frame of every page of the website. Phones do not use it. */
export default function Html({ children }: PropsWithChildren) {
  const { headNodes, bodyNodes } = useServerDocumentContext();
  return (
    <html lang="en">
      <head>
        <meta charSet="utf-8"/>
        <meta name="viewport" content="width=device-width, initial-scale=1"/>
        <meta name="color-scheme" content="light dark"/>
        <link rel="preload" href="/sansita.woff2" as="font" type="font/woff2" crossOrigin="anonymous"/>
        <link rel="preload" href="/overpass.woff2" as="font" type="font/woff2" crossOrigin="anonymous"/>
        <link rel="icon" href="/favicon.ico" sizes="32x32"/>
        <link rel="icon" href="/icon.svg" type="image/svg+xml"/>
        <link rel="apple-touch-icon" href="/apple-touch-icon.png"/>
        <link rel="manifest" href="/manifest.json"/>
        <ScrollViewStyleReset/>
        <style>{`@font-face{font-family:Sansita;src:url(/sansita.woff2) format("woff2");font-weight:800;font-display:swap}
          @font-face{font-family:Overpass;src:url(/overpass.woff2) format("woff2");font-weight:100 900;font-display:swap}
          ${colorNames}body{background:var(--page);color:var(--ink);display:flex;flex-direction:column}#root{min-height:0}
          :focus-visible{outline:3px solid #122022;outline-offset:2px;box-shadow:0 0 0 7px #fff}
          main:focus,[data-part]:focus{outline:none;box-shadow:none}
          @media(max-width:819px){[role=navigation] a:focus-visible{outline-offset:-3px;box-shadow:inset 0 0 0 7px #fff}}
          :is([role=button],[role=radio],a):active:not([aria-disabled=true]){opacity:.7!important}
          @keyframes come{from{opacity:0}}[data-ghost],[data-ghost] *{animation:none!important;transition:none!important}
          html[data-sky]:not([data-ready]) [data-testid=picture]{background:var(--sky)!important}html[data-sky]:not([data-ready]) [data-testid=head] *{color:var(--on-sky)!important}
          @media(min-width:820px){html:not([data-ready]) #root{visibility:hidden;animation:late 0s 5s forwards}}@keyframes late{to{visibility:visible}}
          @media(min-width:820px){html:not([data-ready]) body::before{content:"Gridcast";position:fixed;z-index:-1;top:0;left:calc(max(40px,50vw - 600px) + 42px);font:800 1.6875rem/60px Sansita,system-ui,sans-serif;color:var(--ink)}
          html[data-sky]:not([data-ready]) body:has([data-testid=picture]){background:var(--sky)}html[data-sky]:not([data-ready]) body:has([data-testid=picture])::before{color:var(--on-sky)}}
          ${CONTRAST}
          ${keyframes}
          noscript{display:block;padding:24px;font:16px/1.5 system-ui,sans-serif}noscript a{color:var(--ink)}`}</style>
        <script dangerouslySetInnerHTML={{ __html: SKY }}/>
        {!process.env.EXPO_PUBLIC_API && <script dangerouslySetInnerHTML={{ __html: ASK }}/>}
        <noscript><style>{'#root{visibility:visible!important}'}</style></noscript>
        {headNodes}
      </head>
      <body>
        <noscript>The buttons need JavaScript. <a href="https://asarkar17812.github.io/gridcast/">The web page</a> shows more without it.</noscript>
        {children}
        {bodyNodes}
      </body>
    </html>
  );
}
