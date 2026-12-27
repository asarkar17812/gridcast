import { ScrollViewStyleReset, useServerDocumentContext } from 'expo-router/html';
import type { PropsWithChildren } from 'react';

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
        <link rel="preload" href="/archivo.woff2" as="font" type="font/woff2" crossOrigin="anonymous"/>
        <ScrollViewStyleReset/>
        <style>{`@font-face{font-family:Archivo;src:url(/archivo.woff2) format("woff2");font-weight:100 900;font-display:swap}
          ${colorNames}body{background:var(--page);color:var(--ink);display:flex;flex-direction:column}#root{min-height:0}:focus-visible{outline:3px solid var(--ours);outline-offset:3px;border-radius:4px}
          noscript{display:block;padding:24px;font:16px/1.5 system-ui,sans-serif}noscript a{color:var(--link)}`}</style>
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
