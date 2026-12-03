import type { APIRoute } from 'astro';
import { ogPng } from '../og';
import { SITE } from '../site.config';
export const GET: APIRoute = async () =>
  new Response(await ogPng(SITE.tagline, 'Articles'), { headers: { 'Content-Type': 'image/png' } });
