import rss from '@astrojs/rss';
import { getArticles, withBase, copyrightLine } from '../lib';
import { SITE } from '../site.config';

export async function GET(context) {
  const articles = await getArticles();
  return rss({
    title: SITE.title,
    description: SITE.tagline,
    site: new URL(withBase('/'), context.site).toString(),
    customData: `<copyright>${(await copyrightLine()).join(' ').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')}</copyright>`,
    items: articles.map((a) => ({
      title: a.data.title,
      description: a.data.description,
      pubDate: a.data.date,
      categories: a.data.tags,
      link: withBase(`/articles/${a.id}/`),
    })),
  });
}
