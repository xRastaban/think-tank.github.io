# Alison's Articles

My article site, live at <https://xrastaban.github.io/think-tank.github.io/>. Every article is one Markdown file in `src/content/articles/`.
A new file landing on the `main` branch makes the site rebuild and publish itself in about a minute.

## Publish a new article

### Option A: in the browser (easiest)
1. Go to <https://app.pagescms.org> and sign in with GitHub.
2. Open this repository, then **Articles → Add an entry**.
3. Fill in the title, a one-sentence summary (this shows on the home page and in social media previews), the date and tags, then write the article.
4. Click **Save**. The site updates in a minute or two.

Tick **Draft** to save without publishing. Tick **Feature** to pin it at the top of the home page, as the featured card.

While there is only one article, the home page shows it on the featured card and nothing more. The list of all articles, with its search box and topic buttons, appears by itself when a second article is published.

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

### Pictures for an article
All three are optional. In the browser editor they are upload fields. On GitHub they are lines in the block at the top of the article's file, each naming a picture in `public/images/`, for example `image: /images/hyperstition.jpg`.

- **Cover image** (`image`): shown at the top of the article, and cut to shape for the preview when the article's link is shared. A sentence describing it (`imageAlt`) is read aloud to people who cannot see it. About 1500 pixels wide is plenty.
- **Featured card picture** (`card`): a finished card with the title written on it. While the article is featured, wide screens show this picture as the card, and the whole picture is the link to the article. Crop it to just outside its frame. The words are part of the picture, so if the title, summary or date changes, the picture needs remaking.
- **Featured card art** (`cardArt`): the same art without any words. A phone is too narrow for the words in a card picture to be readable, so there the site builds the card itself, from this picture and the article's title, summary and date as real text.

A featured article without a card picture gets the built card on every screen: with its card art, or else its cover image, or else a ringed planet. On the built card, whatever comes before a colon in the title stands on a line of its own in large gold letters. The small heading on the card ("Featured essay") is `featuredLabel` in `src/site.config.ts`.

## Sharing
Each article has its own link, like `https://xrastaban.github.io/think-tank.github.io/articles/hyperstition/`.
When posted on X, Facebook, LinkedIn, iMessage, etc., it shows a preview with the article's cover image, or a drawn card with the title when it has none.
Readers can follow along via RSS at `/rss.xml`.

## Change the site name, headline or bio
Edit `src/site.config.ts`. The site's name is `title`: it stands at the top left of every page, where it is also the link home, and it is what the browser tab, link previews and the RSS feed call the site. Your own name is `name`, the small line above the headline on the home page.

The About page shows `bio`: a few sentences about you. While `bio` is empty (`''`), the site has no About page and no About link; write a bio and both appear.

A link to the home page shows the picture `public/images/share-home.jpg` on social media. It is a picture of the top of the home page, and `scripts/make-share-picture.mjs` remakes it when the home page's look changes.

The home page's big headline is `headline`, and the line under it is `kind`: it says `Essays` now, and becomes `Essays & Stories` by changing that one line. That same line is also what a link preview, a search result and the RSS feed say about the site, next to its name.

The links at the top of every page are Home, About (once there is a `bio`), GitHub and RSS. The GitHub link goes to the address in `github`; make that `''` and the link is left out. On a phone only About and GitHub are shown, so the top bar stays on one row: the site's name is the way home, and the RSS link is at the foot of every page.

An article's own page is black text on a white page, like a regular document, between the site's dark header and footer. That is `articleLook: 'paper'` in the same file. Change it to `'sheet'` and the article becomes a white sheet with rounded corners and the night sky around it; on a phone the sheet fills the screen, so it looks the same as `'paper'` there. Change it to `'space'` and articles go back to light text on the night sky, like the home page.

The line at the foot of every page reads `© 2026 Alison Wattles. All rights reserved.` The name in it is `copyright` in the same file. The year is the one the earliest article was published in, and from the next year on it becomes a span, such as `2026–2027`.

## For developers
`npm install`, `npm run dev`, `npm run build`. Built with Astro, deployed by `.github/workflows/deploy.yml` to GitHub Pages.

## Credits
The Earth and Moon on the site are drawn from public-domain imagery:

- Earth, day side: NASA Blue Marble (NASA Earth Observatory).
- Earth, city lights: NASA Earth at Night (NASA Earth Observatory).
- Earth, clouds and the land/water mask: Natural Earth III by Tom Patterson, www.shadedrelief.com. Its terms of use place all Natural Earth III data and images in the public domain. The cloud map derives from the one NASA released with Blue Marble in 2002.
- Moon: the colour and elevation maps of NASA's CGI Moon Kit (NASA's Scientific Visualization Studio, from Lunar Reconnaissance Orbiter data).

The NASA Earth maps were taken from the open-source [three-globe](https://github.com/vasturiano/three-globe) package, the Natural Earth III maps from the [webgl-earth](https://github.com/turban/webgl-earth) project, and the Moon maps from the [globe.gl](https://github.com/vasturiano/globe.gl) package.

The ship that flies around the home page is cut out of a picture Alison made with Grok Imagine. So are the pictures that go with the Hyperstition article: its cover, and the bee and lotus of its featured card. The original pictures are not kept in this repository.

Six small scripts turn those sources into the pictures the site uses. None of them runs during a normal build; they are here so the pictures can be remade:

- `scripts/make-earth-textures.py` resizes the Earth maps into the four files in `public/textures/`, and softens the city lights into a smooth glow.
- `scripts/make-moon.py` renders `public/images/moon.webp`: the Moon as a globe, lit from the right.
- `scripts/make-ringed-planet.py` renders `public/images/ringed-planet.webp`, the gold and violet ringed planet that the featured card shows for an article with no picture of its own. It uses no outside imagery: the planet's cloud bands, its rings and the shadows they cast on each other are worked out from geometry and noise. Adding `--colours ice` to its command gives cool blues instead.
- `scripts/make-card-nebula.py` draws the two clouds behind that planet, `public/images/card-nebula-gold.webp` and `card-nebula-violet.webp`, also from nothing but noise.
- `scripts/make-ship.py` lifts the ship off its black background and saves `public/images/ship.webp`, with a solid hull and see-through engine glow.
- `scripts/make-hyperstition-pictures.py` makes the Hyperstition article's three pictures from Alison's two: it cuts the featured card out along its gold frame, cuts the bee and lotus out on their own (painting over the few letters and frame ornaments that reach into that part), and makes the cover smaller.

The sun sits to the upper right, and the Earth, the Moon and the ringed planet are all lit from that side. The ship is lit along its upper side, and the page mirrors it on one of its two passes so that side keeps facing the sun. The three numbers at the top of `src/components/SpaceScene.astro` move the sun and the Earth's lighting together. The Moon and ringed-planet pictures have the light painted in, so after a big move they need remaking with a matching sun direction: `SUN` in the Moon's script, `--sun` on the planet's command.
