import { ScrollViewStyleReset, useServerDocumentContext } from 'expo-router/html';
import type { PropsWithChildren } from 'react';

import { keyframes } from '../street/weather';
import { colorNames } from '../theme';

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
          @media(min-width:820px){html:not([data-ready]) #root{visibility:hidden;animation:late 0s 5s forwards}}@keyframes late{to{visibility:visible}}
          ${keyframes}
          noscript{display:block;padding:24px;font:16px/1.5 system-ui,sans-serif}noscript a{color:var(--ink)}`}</style>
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
