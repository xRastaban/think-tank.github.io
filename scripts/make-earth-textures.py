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

# Night side: keep only the city lights (the red channel is close to zero everywhere else)
n = np.asarray(Image.open(f'{src}/earth-night.jpg').convert('RGB')).astype(np.float32)
lights = np.clip((n[..., 0] - 22.0) / (112.0 - 22.0), 0.0, 1.0) ** 0.85
lights = Image.fromarray((lights * 255).astype(np.uint8), 'L').resize((W, H), Image.LANCZOS)
lights.save(f'{out}/earth-night.jpg', quality=82, optimize=True)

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
