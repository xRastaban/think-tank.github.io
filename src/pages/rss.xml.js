import rss from '@astrojs/rss';
import { getArticles } from '../lib';
import { SITE } from '../site.config';

export async function GET(context) {
  const articles = await getArticles();
  return rss({
    title: SITE.title,
    description: SITE.tagline,
    site: context.site,
    items: articles.map((a) => ({
      title: a.data.title,
      description: a.data.description,
      pubDate: a.data.date,
      categories: a.data.tags,
      link: `/articles/${a.id}/`,
    })),
  });
}
