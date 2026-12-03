import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';

export default defineConfig({
  site: 'https://xrastaban.github.io',
  integrations: [sitemap()],
});
