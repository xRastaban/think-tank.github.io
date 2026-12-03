// Remakes public/images/share-home.jpg: the picture that a link to the home page shows on social media.
// It is the top of the real home page, tidied for a preview (no top bar, no button, larger lettering), 1200 x 630.
//
// Needs Playwright on the machine, and the built site being served:
//   npx astro build && npx astro preview         (in one terminal)
//   node scripts/make-share-picture.mjs          (in another)
// Give another address as the first argument if the site is served somewhere else.
import { createRequire } from 'node:module';
import sharp from 'sharp';

const require = createRequire(import.meta.url);
const { chromium } = require('playwright');

const url = process.argv[2] ?? 'http://localhost:4321/think-tank.github.io/';
const out = new URL('../public/images/share-home.jpg', import.meta.url).pathname;

// What a preview does not need, and lettering that still reads when the picture is shown small.
const tidy = `
  .site-header, .feat, .site-footer { visibility: hidden !important; }
  .cta { display: none !important; }
  .hero-copy { margin-top: 78px !important; max-width: none !important; }
  .hero h1 { font-size: 80px !important; margin-bottom: 18px !important; }
  .eyebrow { font-size: 21px !important; margin-bottom: 16px !important; }
  .lede { font-size: 30px !important; }
`;

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1200, height: 630 }, deviceScaleFactor: 2 });
await page.goto(url, { waitUntil: 'networkidle' });
await page.evaluate(() => document.fonts.ready);
await page.addStyleTag({ content: tidy });
// Long enough for the Earth to be drawn and for the ship to reach the Earth's upper right.
await page.waitForTimeout(2300);
const shot = await page.screenshot();
await browser.close();

await sharp(shot).resize(1200, 630).jpeg({ quality: 90, progressive: true, mozjpeg: true }).toFile(out);
console.log('wrote', out);
