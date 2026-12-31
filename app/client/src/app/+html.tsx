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

// An extension that darkens every website would repaint the drawings too, and with them the forecast's yellow. Where one is at work
// the page turns to its own night colours, and asks to be left as it is. Dark Reader has a lock for that, and its two older ways
// are a style that can be switched off. Midnight Lizard has a name for it (LEFT, below). The others look for the mark that dark
// pages usually have, data-theme; "Dark Mode" still colours the links, so it is given the page's own colour for them.
const MARKS = ['data-darkreader-mode', 'data-darkreader-scheme', 'ml-mode', ...['start', 'simple', 'display', 'brightness'].map((name) => `temporarily-dark-${name}`)];
// The plainest ones ask nobody and give every box on a page a black ground, which hides a picture made of layers. A box that
// should have no ground shows whether one is at work. Then the layers of the street and of Record's houses, all drawings and all
// empty boxes let go of theirs, and the words keep it.
const DARK = `(()=>{const page=document.documentElement,system=matchMedia('(prefers-color-scheme:dark)'),marks=${JSON.stringify(MARKS)};let asked=false;
const marked=()=>marks.some((name)=>page.hasAttribute(name)),
reader=()=>{if(!page.hasAttribute(marks[0]))return;const old=document.getElementById('dark-reader-style');if(old)old.disabled=true;
if(!document.querySelector('meta[name=darkreader-lock]'))document.head.append(Object.assign(document.createElement('meta'),{name:'darkreader-lock'}))},
painted=()=>{if(marked()||!document.body)return;const box=document.body.appendChild(document.createElement('div')),[red,green,blue,cover=1]=getComputedStyle(box).backgroundColor.match(/[\\d.]+/g).map(Number);box.remove();
if(page.toggleAttribute('data-painted',cover>0)&&red+green+blue<384)asked=true},
look=()=>{if(marked()&&page.getAttribute(marks[1])!=='dimmed')asked=true;reader();painted();
if(asked||system.matches)page.dataset.theme='dark';else delete page.dataset.theme};
look();system.addEventListener('change',look);new MutationObserver(look).observe(page,{attributeFilter:marks});addEventListener('load',look,true)})()`;
const LEFT = `html[ml-mode] body,html[ml-mode] body *{--ml-ignore:true}
html[native-dark-active] a{--native-dark-link-color:currentcolor;--native-dark-visited-link-color:currentcolor}
html[data-painted] :is([data-testid=picture] :not([dir]),[data-stay],[data-stay] :not([dir]),svg,:empty){background-color:transparent!important;-webkit-background-clip:text!important;background-clip:text!important}`;

// The service is asked for a page's answer while the scripts still load. They then find it in the browser.
const ASK = `(()=>{const name={'/':'live','/map':'local','/how-it-works':'real','/record':'record'}[location.pathname];
if(name)document.head.append(Object.assign(document.createElement('link'),{rel:'preload',as:'fetch',crossOrigin:'anonymous',href:'/api/'+name}))})()`;

// The pages know their addresses without a slash at the end.
const PLAIN = `(()=>{const {pathname,search,hash}=location,plain=pathname.replace(/\\/+$/,'');if(plain&&plain!==pathname)history.replaceState(null,'',plain+search+hash)})()`;

// On paper there is no window to scroll in: the page in sight takes as many sheets as it needs, without the menu and the street.
// The map (data-whole) keeps its picture, in the size that fits the paper.
const PRINT = `@media print{html,body,#root,#root div:has(main),main{display:block!important;position:static!important;height:auto!important;max-height:none!important;overflow:visible!important}
#root [data-away],[role=navigation],[data-testid=picture]:not([data-whole])>:not([data-testid=head]){display:none!important}[data-testid=picture]{min-height:0!important}[data-curb]{padding-left:24px!important;padding-right:24px!important}
[data-whole]{width:var(--wide);height:var(--high);zoom:var(--paper);print-color-adjust:exact;-webkit-print-color-adjust:exact}}`;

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
          ${LEFT}
          ${keyframes}
          noscript{display:block;padding:24px;font:16px/1.5 system-ui,sans-serif}noscript a{color:var(--ink)}
          ${PRINT}`}</style>
        <script dangerouslySetInnerHTML={{ __html: PLAIN }}/>
        <script dangerouslySetInnerHTML={{ __html: DARK }}/>
        <script dangerouslySetInnerHTML={{ __html: SKY }}/>
        {!process.env.EXPO_PUBLIC_API && <script dangerouslySetInnerHTML={{ __html: ASK }}/>}
        <noscript><style>{'#root{visibility:visible!important}body::before{content:none!important}'}</style></noscript>
        {headNodes}
      </head>
      <body>
        <noscript>This site needs JavaScript. <a href="https://asarkar17812.github.io/gridcast/">An older page about Gridcast and its earlier model</a> works without it.</noscript>
        {children}
        {bodyNodes}
      </body>
    </html>
  );
}
