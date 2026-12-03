// Edit these to change the site's name, headline, tagline and bio.
export const SITE = {
  // The site's name: at the top left of every page, in the browser tab, in link previews and in the RSS feed.
  title: 'Static Interference',
  // Your name, in the small line above the headline on the home page.
  name: 'Alison Wattles',
  // The big headline on the home page, and the line under it.
  // When stories are added, change the second one to 'Essays & Stories'.
  headline: 'Static Interference',
  kind: 'Essays',
  // The small heading on the home page's featured card.
  featuredLabel: 'Featured essay',
  // The one-sentence description used in link previews, search results and the RSS feed.
  tagline: 'Essays and ideas on where we are headed.',
  author: 'Alison Wattles',
  // How an article's own page looks. 'paper' is black text on a white page, like a regular document.
  // 'sheet' is the same black text on a white sheet, with the night sky around it on wide screens.
  // 'space' is light text on the night sky, like the home page.
  articleLook: 'paper',
  // The name in the copyright line at the foot of every page: "© 2026 Alison Wattles. All rights reserved."
  // The year looks after itself (see copyrightLine in src/lib.ts).
  copyright: 'Alison Wattles',
  // Where the GitHub link at the top of every page goes. Make it '' and the link is left out.
  github: 'https://github.com/xRastaban',
  // A few sentences about you. While this is '', the site has no About page and no About link at the top;
  // write something here and both appear.
  bio: '',
  // The picture a link to the home page shows on social media: the top of the home page itself, 1200 x 630.
  // scripts/make-share-picture.mjs remakes it after the home page's look changes.
  ogImage: '/images/share-home.jpg',
};
