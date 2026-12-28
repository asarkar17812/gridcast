/** What the browser's tab, a search engine and a shared link say about a screen of the website. */
const SITE = 'https://gridcastnyc.org';

export const page = (path: string, title: string, description: string) => ({
  title,
  description,
  alternates: { canonical: SITE + path },
  openGraph: {
    title, description, url: SITE + path, siteName: 'Gridcast', type: 'website', locale: 'en_US',
    images: { url: `${SITE}/preview.png`, width: 1200, height: 630, alt: 'The skyline of Manhattan at sunset, drawn, under a yellow band: a test forecast of the city\'s electricity use on June 15, 2026' },
  },
  twitter: { card: 'summary_large_image' as const },
});
