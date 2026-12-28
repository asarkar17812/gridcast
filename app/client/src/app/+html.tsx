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
        <link rel="icon" href="/icon.svg" type="image/svg+xml"/>
        <link rel="apple-touch-icon" href="/apple-touch-icon.png"/>
        <ScrollViewStyleReset/>
        <style>{`@font-face{font-family:Sansita;src:url(/sansita.woff2) format("woff2");font-weight:800;font-display:swap}
          @font-face{font-family:Overpass;src:url(/overpass.woff2) format("woff2");font-weight:100 900;font-display:swap}
          ${colorNames}body{background:var(--page);color:var(--ink);display:flex;flex-direction:column}#root{min-height:0}
          :focus-visible{outline:3px solid #122022;outline-offset:2px;box-shadow:0 0 0 7px #fff}
          main:focus,[data-part]:focus{outline:none;box-shadow:none}
          @media(max-width:819px){[role=navigation] a:focus-visible{outline-offset:-3px;box-shadow:inset 0 0 0 7px #fff}}
          :is([role=button],[role=radio],a):active:not([aria-disabled=true]){opacity:.7!important}
          @keyframes come{from{opacity:0}}
          html[data-sky]:not([data-ready]) [data-testid=picture]{background:var(--sky)!important}html[data-sky]:not([data-ready]) [data-testid=head] *{color:var(--on-sky)!important}
          @media(min-width:820px){html:not([data-ready]) #root{visibility:hidden;animation:late 0s 5s forwards}}@keyframes late{to{visibility:visible}}
          ${keyframes}
          noscript{display:block;padding:24px;font:16px/1.5 system-ui,sans-serif}noscript a{color:var(--ink)}`}</style>
        <script dangerouslySetInnerHTML={{ __html: SKY }}/>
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
