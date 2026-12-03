"""Turn the source maps into the four web textures the Earth on the home page uses.

Usage: python3 scripts/make-earth-textures.py <source dir> public/textures

<source dir> must hold these four files (see "Credits" in the README for where they come from):
  earth-blue-marble.jpg   NASA Blue Marble, cloud-free day side        (from the three-globe package)
  earth-night.jpg         NASA Earth at Night, city lights             (from the three-globe package)
  fair_clouds_4k.png      Natural Earth III "fair weather" cloud map   (from turban/webgl-earth)
  water_4k.png            Natural Earth III land/water mask            (from turban/webgl-earth)
"""
import os
import sys

import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = 200_000_000
src, out = sys.argv[1], sys.argv[2]
W, H = 2048, 1024

# Day side
day = Image.open(f'{src}/earth-blue-marble.jpg').convert('RGB').resize((W, H), Image.LANCZOS)
day.save(f'{out}/earth-day.jpg', quality=86, optimize=True, progressive=True)

# Night side: city lights only, smoothed and given a soft glow so they read as lit cities rather
# than single bright pixels. The source's dark-blue land is removed by subtracting part of the blue channel.
def blur(a, sigma):
    """Gaussian blur by FFT. It wraps around, which is right in longitude and harmless at the dark poles."""
    fy = np.fft.fftfreq(a.shape[0])[:, None]
    fx = np.fft.rfftfreq(a.shape[1])[None, :]
    g = np.exp(-2 * (np.pi ** 2) * (sigma ** 2) * (fx ** 2 + fy ** 2))
    return np.fft.irfft2(np.fft.rfft2(a) * g, s=a.shape).astype(np.float32)

n = np.asarray(Image.open(f'{src}/earth-night.jpg').convert('RGB')).astype(np.float32)
core = np.clip((n[..., 0] - 0.30 * n[..., 2] - 6.0) / 100.0, 0.0, 1.0) ** 1.5
lights = np.clip(blur(core, 0.7) + blur(core, 2.2) * 0.30 + blur(core, 6.0) * 0.16, 0.0, 1.0)
Image.fromarray((lights * 255 + 0.5).astype(np.uint8), 'L').save(f'{out}/earth-night.jpg', quality=88, optimize=True)

# Clouds: the opacity channel of the cloud layer
c = np.asarray(Image.open(f'{src}/fair_clouds_4k.png').convert('RGBA'))[..., 3].astype(np.float32)
c = np.clip(c / 241.0, 0.0, 1.0)
clouds = Image.fromarray((c * 255).astype(np.uint8), 'L').resize((W, H), Image.LANCZOS)
clouds.save(f'{out}/earth-clouds.jpg', quality=80, optimize=True)

# Water mask (white = water), used for the ocean colour and the sun's glint
w = Image.open(f'{src}/water_4k.png').convert('L').resize((1024, 512), Image.LANCZOS)
w.save(f'{out}/earth-water.jpg', quality=78, optimize=True)

for f in sorted(os.listdir(out)):
    print(f, os.path.getsize(f'{out}/{f}'))
