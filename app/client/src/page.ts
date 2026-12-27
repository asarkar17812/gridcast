/** What the browser's tab, a search engine and a shared link say about a screen of the website. */
const SITE = 'https://d1khr02wex4gv6.cloudfront.net';

export const page = (path: string, title: string, description: string) => ({
  title,
  description,
  alternates: { canonical: SITE + path },
  openGraph: {
    title, description, url: SITE + path, siteName: 'Gridcast', type: 'website', locale: 'en_US',
    images: { url: `${SITE}/preview.png`, width: 1200, height: 630, alt: 'An example forecast with made-up numbers: a blue line for one winter day, inside a blue band' },
  },
  twitter: { card: 'summary_large_image' as const },
});
