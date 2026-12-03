import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';

export default defineConfig({
  site: 'https://xrastaban.github.io',
  // The repository name. Remove this line if the repo is renamed to xRastaban.github.io.
  base: process.env.PREVIEW ? '/' : '/think-tank.github.io',
  integrations: [sitemap()],
});
