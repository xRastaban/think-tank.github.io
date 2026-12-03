import type { APIRoute } from 'astro';
import { getArticles } from '../../lib';
import { isLocal, previewJpeg } from '../../pictures';

// The link-preview picture of an article that has a cover image: the cover, cut to preview shape.
// (Articles without a cover get a drawn card instead: see [slug].png.ts.)
export async function getStaticPaths() {
  const articles = await getArticles();
  return articles.filter((a) => isLocal(a.data.image)).map((a) => ({ params: { slug: a.id }, props: { image: a.data.image! } }));
}
export const GET: APIRoute = async ({ props }) =>
  new Response(await previewJpeg(props.image), { headers: { 'Content-Type': 'image/jpeg' } });
