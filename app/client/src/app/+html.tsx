import { ScrollViewStyleReset, useServerDocumentContext } from 'expo-router/html';
import type { PropsWithChildren } from 'react';

/** The frame of every page of the website. Phones do not use it. */
export default function Html({ children }: PropsWithChildren) {
  const { headNodes, bodyNodes } = useServerDocumentContext();
  return (
    <html lang="en">
      <head>
        <meta charSet="utf-8"/>
        <meta name="viewport" content="width=device-width, initial-scale=1"/>
        <meta name="color-scheme" content="light dark"/>
        <ScrollViewStyleReset/>
        <style>{`body{background:#f4f6f9}:focus-visible{outline:3px solid #257de0;outline-offset:3px;border-radius:4px}
          noscript{display:block;padding:24px;font:16px/1.5 system-ui,sans-serif}@media(prefers-color-scheme:dark){body{background:#0f1622;color:#e9eef7}}`}</style>
        {headNodes}
      </head>
      <body>
        <noscript>This app needs JavaScript. <a href="https://asarkar17812.github.io/gridcast/">The web page</a> shows the same without it.</noscript>
        {children}
        {bodyNodes}
      </body>
    </html>
  );
}
