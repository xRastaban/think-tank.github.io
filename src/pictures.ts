// Helpers that read pictures from public/ while the site is being built.
import sharp from 'sharp';
import path from 'node:path';

// A picture kept in this site's public folder is named by its path there, such as /images/x.jpg
export const isLocal = (p?: string): p is string => !!p && p.startsWith('/');
const file = (p: string) => path.join(process.cwd(), 'public', p);

// Width and height of a picture in public/, or nothing when it cannot be read (a web address, say)
export async function pictureSize(p?: string): Promise<{ width?: number; height?: number }> {
  if (!isLocal(p)) return {};
  try {
    const { width, height } = await sharp(file(p)).metadata();
    return { width, height };
  } catch {
    return {};
  }
}

// A picture from public/ as a PNG file, for an address that has to go on ending in .png
export const asPng = (p: string) => sharp(file(p)).png({ compressionLevel: 9 }).toBuffer();

// A picture cut to the 1200 x 630 shape that link previews use. Whatever does not fit is trimmed evenly
// from the sides, or from the top and bottom with a little more taken off the bottom, since the subject
// of a picture usually sits above its middle.
export async function previewJpeg(p: string) {
  const W = 1200, H = 630, FOCUS = 0.35;
  const meta = await sharp(file(p)).metadata();
  const scale = Math.max(W / meta.width!, H / meta.height!);
  const w = Math.max(W, Math.round(meta.width! * scale)), h = Math.max(H, Math.round(meta.height! * scale));
  return sharp(file(p))
    .resize(w, h)
    .extract({ left: Math.round((w - W) / 2), top: Math.round((h - H) * FOCUS), width: W, height: H })
    .jpeg({ quality: 84, mozjpeg: true })
    .toBuffer();
}
