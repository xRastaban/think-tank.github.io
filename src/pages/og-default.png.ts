import type { APIRoute } from 'astro';
import { ogPng } from '../og';
import { asPng, isLocal } from '../pictures';
import { SITE } from '../site.config';

// The address of the home page's first share picture. A link shared in the site's first minutes may still point
// here, so the address stays, and it now gives the picture a link to the home page shows today (ogImage in the settings).
export const GET: APIRoute = async () =>
  new Response(isLocal(SITE.ogImage) ? await asPng(SITE.ogImage) : await ogPng(SITE.title, SITE.kind), {
    headers: { 'Content-Type': 'image/png' },
  });
