import satori from 'satori';
import { Resvg } from '@resvg/resvg-js';
import { readFile } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { SITE } from './site.config';

const require = createRequire(import.meta.url);
const font = (p: string) => readFile(require.resolve(p));

// Builds a 1200x630 preview card used when a link is shared on social media.
export async function ogPng(title: string, kicker: string) {
  const [serif, sans] = await Promise.all([
    font('@fontsource/space-grotesk/files/space-grotesk-latin-700-normal.woff'),
    font('@fontsource/inter/files/inter-latin-500-normal.woff'),
  ]);
  const size = title.length > 70 ? 58 : title.length > 40 ? 68 : 80;
  const el = {
    type: 'div',
    props: {
      style: { width: 1056, height: 486, display: 'flex', flexDirection: 'column', justifyContent: 'space-between', padding: 72, background: '#05060f', backgroundImage: 'radial-gradient(circle at 85% 15%, rgba(255,170,80,0.55) 0px, rgba(255,120,60,0.15) 140px, rgba(0,0,0,0) 260px), radial-gradient(circle at 10% 90%, rgba(139,92,246,0.35) 0px, rgba(0,0,0,0) 420px)', color: '#e9ecff', fontFamily: 'Inter' },
      children: [
        { type: 'div', props: { style: { fontSize: 26, color: '#3fd0ff', letterSpacing: 4, textTransform: 'uppercase' }, children: kicker } },
        { type: 'div', props: { style: { fontFamily: 'Space Grotesk', fontSize: size, lineHeight: 1.1 }, children: title } },
        { type: 'div', props: { style: { display: 'flex', alignItems: 'center', fontSize: 30 }, children: [
          { type: 'div', props: { style: { width: 52, height: 52, marginRight: 18, borderRadius: 26, backgroundImage: 'radial-gradient(circle at 30% 30%, #ffffff 0px, #3fd0ff 14px, #8b7bff 32px, #2a1a6b 52px)', display: 'flex' }, children: '' } },
          { type: 'div', props: { style: { display: 'flex' }, children: SITE.title } },
        ] } },
      ],
    },
  };
  const svg = await satori(el as any, { width: 1200, height: 630, fonts: [
    { name: 'Space Grotesk', data: serif, weight: 700, style: 'normal' },
    { name: 'Inter', data: sans, weight: 500, style: 'normal' },
  ] });
  return new Resvg(svg).render().asPng();
}
