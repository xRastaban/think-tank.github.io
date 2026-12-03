# Alison's Articles

My article site. Every article is one Markdown file in `src/content/articles/`.
Once the site is launched, a new file landing on the `main` branch makes it rebuild and publish itself in about a minute.
Until then publishing is switched off: see the note at the top of `.github/workflows/deploy.yml`.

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
Each article has its own link, like `https://xrastaban.github.io/think-tank.github.io/articles/hyperstition/`.
When posted on X, Facebook, LinkedIn, iMessage, etc., it shows a preview card with the title.
Readers can follow along via RSS at `/rss.xml`.

## Change the site name, headline or bio
Edit `src/site.config.ts`. The home page's big headline is `headline`, and the line under it is `kind`: it says `Essays` now, and becomes `Essays & Stories` by changing that one line.

## For developers
`npm install`, `npm run dev`, `npm run build`. Built with Astro, deployed by `.github/workflows/deploy.yml` to GitHub Pages.

## Credits
The Earth and Moon on the site are drawn from public-domain imagery:

- Earth, day side: NASA Blue Marble (NASA Earth Observatory).
- Earth, city lights: NASA Earth at Night (NASA Earth Observatory).
- Earth, clouds and the land/water mask: Natural Earth III by Tom Patterson, www.shadedrelief.com. Its terms of use place all Natural Earth III data and images in the public domain. The cloud map derives from the one NASA released with Blue Marble in 2002.
- Moon: the colour and elevation maps of NASA's CGI Moon Kit (NASA's Scientific Visualization Studio, from Lunar Reconnaissance Orbiter data).

The NASA Earth maps were taken from the open-source [three-globe](https://github.com/vasturiano/three-globe) package, the Natural Earth III maps from the [webgl-earth](https://github.com/turban/webgl-earth) project, and the Moon maps from the [globe.gl](https://github.com/vasturiano/globe.gl) package.

The ship that flies around the home page is cut out of a picture Alison made with Grok Imagine. That picture is not kept in this repository.

Four small scripts turn those sources into the pictures the site uses. None of them runs during a normal build; they are here so the pictures can be remade:

- `scripts/make-earth-textures.py` resizes the Earth maps into the four files in `public/textures/`, and softens the city lights into a smooth glow.
- `scripts/make-moon.py` renders `public/images/moon.webp`: the Moon as a globe, lit from the right.
- `scripts/make-ringed-planet.py` renders `public/images/ringed-planet.webp`, the ringed planet in the corner of the featured card. It uses no outside imagery: the planet, its rings and the shadows they cast on each other are worked out from geometry. Adding `saturn` to the end of its command gives the real planet's pale gold instead of the page's cool blues.
- `scripts/make-ship.py` lifts the ship off its black background and saves `public/images/ship.webp`, with a solid hull and see-through engine glow.

The sun sits to the upper right, and the Earth, the Moon and the ringed planet are all lit from that side. The ship is lit along its upper side, and the page mirrors it on one of its two passes so that side keeps facing the sun. The three numbers at the top of `src/components/SpaceScene.astro` move the sun and the Earth's lighting together. The Moon and ringed-planet pictures have the light painted in, so after a big move they need remaking with a matching `SUN` direction in their scripts.
