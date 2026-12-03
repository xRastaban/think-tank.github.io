# Alison's Articles

My article site. Every article is one Markdown file in `src/content/articles/`.
When a new file lands on the `main` branch, the site rebuilds and publishes itself in about a minute.

## Publish a new article

### Option A: in the browser (easiest)
1. Go to <https://app.pagescms.org> and sign in with GitHub.
2. Open this repository, then **Articles → Add an entry**.
3. Fill in the title, a one-sentence summary (this shows on the home page and in social media previews), the date and tags, then write the article.
4. Click **Save**. The site updates in a minute or two.

Tick **Draft** to save without publishing. Tick **Feature** to pin it at the top of the home page.

### Option B: on GitHub
1. Open `src/content/articles/` on github.com and click **Add file → Create new file**.
2. Name it something short like `my-new-article.md`. That name becomes the link: `/articles/my-new-article/`.
3. Paste this at the top, then your article below it:

```markdown
---
title: "Your title"
description: "One-sentence summary for the home page and link previews."
date: 2026-12-03
tags: ["AI"]
---

Your article starts here. Leave a blank line between paragraphs.

> A quote looks like this.
```

4. Click **Commit changes**.

## Sharing
Each article has its own link, like `https://xrastaban.github.io/articles/hyperstition/`.
When posted on X, Facebook, LinkedIn, iMessage, etc., it shows a preview card with the title.
Readers can follow along via RSS at `/rss.xml`.

## Change the site name or bio
Edit `src/site.config.ts`.

## For developers
`npm install`, `npm run dev`, `npm run build`. Built with Astro, deployed by `.github/workflows/deploy.yml` to GitHub Pages.

## Credits
The Earth on the home page is drawn from public-domain imagery:

- Day side: NASA Blue Marble (NASA Earth Observatory).
- City lights: NASA Earth at Night (NASA Earth Observatory).
- Clouds and the land/water mask: Natural Earth III by Tom Patterson, www.shadedrelief.com. Its terms of use place all Natural Earth III data and images in the public domain. The cloud map derives from the one NASA released with Blue Marble in 2002.

The NASA maps were taken from the open-source [three-globe](https://github.com/vasturiano/three-globe) package, and the Natural Earth III maps from the [webgl-earth](https://github.com/turban/webgl-earth) project. `scripts/make-earth-textures.py` resizes them into the four files in `public/textures/`.
