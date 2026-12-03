import type { APIRoute } from 'astro';
import { getArticles } from '../../lib';
import { isLocal, previewJpegWhole } from '../../pictures';

// The link-preview picture of an article that has a card picture (the picture of it on the home page):
// the whole card, words and all, fitted to preview shape.
export async function getStaticPaths() {
  const articles = await getArticles();
  return articles.filter((a) => isLocal(a.data.card)).map((a) => ({ params: { slug: a.id }, props: { card: a.data.card! } }));
}
export const GET: APIRoute = async ({ props }) =>
  new Response(await previewJpegWhole(props.card), { headers: { 'Content-Type': 'image/jpeg' } });
