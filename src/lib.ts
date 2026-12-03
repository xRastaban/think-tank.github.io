import { getCollection } from 'astro:content';
import { SITE } from './site.config';

export async function getArticles() {
  const all = await getCollection('articles', ({ data }) => !data.draft);
  return all.sort((a, b) => b.data.date.valueOf() - a.data.date.valueOf());
}

// The home page lists every article under its featured card, with a search box and topic buttons. While
// there is only one article that list would just repeat the card above it, so it is left out, and nothing
// on the site links to it. It comes back by itself when a second article is published.
export const showsList = (articles: unknown[]) => articles.length > 1;

// The copyright line at the foot of every page and in the RSS feed, as its two sentences: "© 2026 Alison
// Wattles." and "All rights reserved." The year is the one the earliest article was published in. When the
// site is built in a later year it becomes a span of years, as in "2026–2027".
export async function copyrightLine() {
  const now = new Date().getFullYear();
  const first = Math.min(now, ...(await getArticles()).map((a) => a.data.date.getUTCFullYear()));
  return [`© ${first < now ? `${first}–${now}` : now} ${SITE.copyright}.`, 'All rights reserved.'];
}

export const slugify = (s: string) =>
  s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/(^-|-$)/g, '');

export const fmtDate = (d: Date) =>
  d.toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric', timeZone: 'UTC' });

export const readingTime = (body = '') =>
  Math.max(1, Math.round(body.split(/\s+/).filter(Boolean).length / 230));

// Prefix a site path like /og/x.png with the base path the site is served under.
export const withBase = (path: string) =>
  /^https?:/.test(path) ? path : import.meta.env.BASE_URL.replace(/\/$/, '') + (path.startsWith('/') ? path : '/' + path);
