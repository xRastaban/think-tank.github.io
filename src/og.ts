import satori from 'satori';
import { Resvg } from '@resvg/resvg-js';
import { readFile } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { SITE } from './site.config.ts';

const require = createRequire(import.meta.url);
const font = (p: string) => readFile(require.resolve(p));

// Builds a 1200x630 preview card used when a link is shared on social media.
export async function ogPng(title: string, kicker: string) {
  const [serif, sans] = await Promise.all([
    font('@fontsource/fraunces/files/fraunces-latin-700-normal.woff'),
    font('@fontsource/inter/files/inter-latin-500-normal.woff'),
  ]);
  const size = title.length > 70 ? 58 : title.length > 40 ? 68 : 80;
  const el = {
    type: 'div',
    props: {
      style: { width: 1056, height: 486, display: 'flex', flexDirection: 'column', justifyContent: 'space-between', padding: 72, background: '#1d1b18', color: '#faf7f2', fontFamily: 'Inter' },
      children: [
        { type: 'div', props: { style: { fontSize: 26, color: '#e58a5c', letterSpacing: 3, textTransform: 'uppercase' }, children: kicker } },
        { type: 'div', props: { style: { fontFamily: 'Fraunces', fontSize: size, lineHeight: 1.1 }, children: title } },
        { type: 'div', props: { style: { display: 'flex', alignItems: 'center', fontSize: 30 }, children: [
          { type: 'div', props: { style: { width: 52, height: 52, marginRight: 18, borderRadius: 12, background: '#b4532a', display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: 'Fraunces', fontSize: 32 }, children: SITE.title[0] } },
          { type: 'div', props: { style: { display: 'flex' }, children: SITE.title } },
        ] } },
      ],
    },
  };
  const svg = await satori(el as any, { width: 1200, height: 630, fonts: [
    { name: 'Fraunces', data: serif, weight: 700, style: 'normal' },
    { name: 'Inter', data: sans, weight: 500, style: 'normal' },
  ] });
  return new Resvg(svg).render().asPng();
}
