import type { APIRoute } from 'astro';
import { getArticles } from '../../lib';
import { ogPng } from '../../og';

export async function getStaticPaths() {
  const articles = await getArticles();
  return articles.map((a) => ({ params: { slug: a.id }, props: { title: a.data.title, tag: a.data.tags[0] ?? 'Essay' } }));
}
export const GET: APIRoute = async ({ props }) =>
  new Response(await ogPng(props.title, props.tag), { headers: { 'Content-Type': 'image/png' } });
