import type { APIRoute } from 'astro';
import { ogPng } from '../og';
import { SITE } from '../site.config';

// The home page's first share picture. Links shared before it got its own picture (public/images/share-home.jpg)
// still point here, so this file stays.
export const GET: APIRoute = async () =>
  new Response(await ogPng(SITE.tagline, 'Articles'), { headers: { 'Content-Type': 'image/png' } });
