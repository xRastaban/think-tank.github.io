"""Render the Moon on the home page from NASA's CGI Moon Kit maps (a still picture, lit from the right).

Usage: python3 scripts/make-moon.py <source dir> public/images/moon.webp [size]

<source dir> must hold (see "Credits" in the README):
  lroc_color_poles_16k.jpg   colour map from the Lunar Reconnaissance Orbiter camera
  ldem_3_8bit.jpg            height map from the orbiter's laser altimeter
"""
import sys

import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = 200_000_000
src, out = sys.argv[1], sys.argv[2]
SIZE = int(sys.argv[3]) if len(sys.argv) > 3 else 720
SS = 2                      # render at twice the size, then shrink, for clean edges
RADIUS = 0.965              # the Moon's radius as a fraction of half the picture
LON0, LAT0, ROLL = -4.0, 4.0, -12.0          # which point faces us, and how far the disc is turned
SUN = np.array([0.80, 0.30, 0.52])           # light from the right, a little above, part way toward us
RELIEF = 0.085              # how strongly the height map shapes the shading (about seven times the true slopes)


def sample(tex, u, v):
    """Bilinear lookup; u wraps around (longitude), v is clamped (latitude)."""
    h, w = tex.shape[:2]
    x = (u % 1.0) * w - 0.5
    y = np.clip(v * h - 0.5, 0, h - 1)
    x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int)
    fx = (x - x0)[..., None] if tex.ndim == 3 else x - x0
    fy = (y - y0)[..., None] if tex.ndim == 3 else y - y0
    x1 = (x0 + 1) % w; x0 = x0 % w; y1 = np.minimum(y0 + 1, h - 1)
    return (tex[y0, x0] * (1 - fx) + tex[y0, x1] * fx) * (1 - fy) + (tex[y1, x0] * (1 - fx) + tex[y1, x1] * fx) * fy


colour = np.asarray(Image.open(f'{src}/lroc_color_poles_16k.jpg').convert('RGB').resize((4096, 2048), Image.LANCZOS)).astype(np.float32) / 255.0
height = np.asarray(Image.open(f'{src}/ldem_3_8bit.jpg').convert('L').resize((2048, 1024), Image.BICUBIC)).astype(np.float32) / 255.0
# The height map has only 256 levels; a light blur hides the steps between them
fy, fx = np.fft.fftfreq(height.shape[0])[:, None], np.fft.rfftfreq(height.shape[1])[None, :]
height = np.fft.irfft2(np.fft.rfft2(height) * np.exp(-2 * np.pi ** 2 * 1.3 ** 2 * (fx ** 2 + fy ** 2)), s=height.shape).astype(np.float32)

# Slopes of the terrain toward the east and the north, from the height map
lat_rows = (0.5 - (np.arange(height.shape[0]) + 0.5) / height.shape[0]) * np.pi
d_east = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * height.shape[1] / (4 * np.pi)
d_east /= np.maximum(np.cos(lat_rows), 0.15)[:, None]
d_north = -np.gradient(height, axis=0) * height.shape[0] / np.pi

n = SIZE * SS
ys, xs = np.mgrid[0:n, 0:n]
x = ((xs + 0.5) / n * 2 - 1) / RADIUS
y = (1 - (ys + 0.5) / n * 2) / RADIUS
r2 = x * x + y * y
inside = r2 < 1.0
z = np.sqrt(np.clip(1.0 - r2, 0.0, 1.0))

# Turn screen directions into directions fixed to the Moon (x through the middle of the near side, z north)
lon0, lat0, roll = np.radians([LON0, LAT0, ROLL])
zv = np.array([np.cos(lat0) * np.cos(lon0), np.cos(lat0) * np.sin(lon0), np.sin(lat0)])
xv = np.array([-np.sin(lon0), np.cos(lon0), 0.0])
yv = np.cross(zv, xv)
cr, sr = np.cos(roll), np.sin(roll)


def to_moon(vx, vy, vz):
    rx, ry = vx * cr - vy * sr, vx * sr + vy * cr
    return [rx * xv[i] + ry * yv[i] + vz * zv[i] for i in range(3)]


qx, qy, qz = to_moon(x, y, z)
lon = np.arctan2(qy, qx)
lat = np.arcsin(np.clip(qz, -1, 1))
u, v = lon / (2 * np.pi) + 0.5, 0.5 - lat / np.pi

albedo = sample(colour, u, v) ** 2.2
se, sn = sample(d_east, u, v), sample(d_north, u, v)

# Tilt the surface normal by the local slope
east = np.stack([-np.sin(lon), np.cos(lon), np.zeros_like(lon)], -1)
north = np.stack([-np.sin(lat) * np.cos(lon), -np.sin(lat) * np.sin(lon), np.cos(lat)], -1)
q = np.stack([qx, qy, qz], -1)
m = q - RELIEF * (se[..., None] * east + sn[..., None] * north)
m /= np.linalg.norm(m, axis=-1, keepdims=True)

sun = SUN / np.linalg.norm(SUN)
light = np.array(to_moon(sun[0], sun[1], sun[2]))
mu0 = np.clip(m @ light, 0.0, None)                 # sunlight on the tilted surface
flat0 = q @ light                                   # sunlight on a smooth ball, for the day/night edge
mu = np.maximum(z, 1e-3)

# The Moon's dusty surface reflects almost evenly across the disc rather than darkening at the edge
shade = 0.6 * (2.0 * mu0 / (mu0 + mu)) + 0.4 * 1.25 * mu0
t = np.clip((flat0 + 0.03) / 0.22, 0.0, 1.0)
shade *= t * t * (3 - 2 * t)                        # soften the day/night edge

grey = albedo @ np.array([0.30, 0.59, 0.11])
albedo = albedo * 0.45 + grey[..., None] * 0.55 * np.array([0.97, 1.0, 1.05])   # nearer neutral grey, a touch cool
rgb = albedo * shade[..., None] * 2.9 + albedo * np.array([0.010, 0.014, 0.022])   # plus faint earthshine
rgb = 1.0 - np.exp(-rgb * 1.05)
rgb = np.clip(rgb, 0.0, 1.0) ** (1 / 2.2)

img = np.dstack([rgb, inside.astype(np.float32)])
im = Image.fromarray((img * 255 + 0.5).astype(np.uint8), 'RGBA').resize((SIZE, SIZE), Image.LANCZOS)
im.save(out, quality=86, method=6)
print(out, im.size)
