/** What the browser's tab, a search engine and a shared link say about a screen of the website. */
const SITE = 'https://gridcastnyc.org';

/** `picture` is a file in public/, 1200 by 630. Chat services keep a picture for as long as its name stays, so a new one needs a new name. */
export const page = (path: string, title: string, description: string, picture: string, alt: string) => ({
  title,
  description,
  alternates: { canonical: SITE + path },
  openGraph: {
    title, description, url: SITE + path, siteName: 'Gridcast', type: 'website', locale: 'en_US',
    images: { url: `${SITE}/${picture}`, width: 1200, height: 630, alt },
  },
  twitter: { card: 'summary_large_image' as const },
});
