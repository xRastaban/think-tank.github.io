#!/usr/bin/env python3
"""Paint the rust-coloured planet that sits in the corner of the featured card.

Nothing is downloaded: the surface is generated from layered noise, then lit from the upper right
so that it matches the sun, the Earth and the Moon on the home page.

    python3 scripts/make-planet.py public/images/planet.webp 640
"""
import sys

import numpy as np
from PIL import Image

OUT = sys.argv[1]
N = int(sys.argv[2]) if len(sys.argv) > 2 else 640
SS = 2  # render at twice the size, then shrink: smooth edges
RADIUS = 0.90  # the planet's radius within the picture; the rest holds a thin glow
SUN = np.array([0.72, 0.52, 0.46])  # x right, y up, z toward the viewer
SUN = SUN / np.linalg.norm(SUN)
RELIEF = 0.6  # how strongly the terrain catches the light

rng = np.random.default_rng(11)
LATTICE = rng.random((64, 64, 64)).astype(np.float32)


def noise(p):
    """Smooth 3D noise in 0..1."""
    i = np.floor(p).astype(np.int64)
    f = (p - i).astype(np.float32)
    u = f * f * (3.0 - 2.0 * f)
    a, b = i % 64, (i + 1) % 64
    x0, y0, z0 = a[..., 0], a[..., 1], a[..., 2]
    x1, y1, z1 = b[..., 0], b[..., 1], b[..., 2]
    ux, uy, uz = u[..., 0], u[..., 1], u[..., 2]
    c00 = LATTICE[x0, y0, z0] * (1 - ux) + LATTICE[x1, y0, z0] * ux
    c10 = LATTICE[x0, y1, z0] * (1 - ux) + LATTICE[x1, y1, z0] * ux
    c01 = LATTICE[x0, y0, z1] * (1 - ux) + LATTICE[x1, y0, z1] * ux
    c11 = LATTICE[x0, y1, z1] * (1 - ux) + LATTICE[x1, y1, z1] * ux
    return (c00 * (1 - uy) + c10 * uy) * (1 - uz) + (c01 * (1 - uy) + c11 * uy) * uz


def fbm(p, octaves=6, gain=0.5):
    """Noise summed over several scales: big shapes with fine detail on top."""
    total, amp, norm = 0.0, 1.0, 0.0
    for o in range(octaves):
        total = total + amp * noise(p * (2.03 ** o) + 19.7 * o)
        norm += amp
        amp *= gain
    return total / norm


def ramp(t, stops):
    """Colour for each value of t in 0..1, blending between the listed stops."""
    t = np.clip(t, 0.0, 1.0)
    out = np.zeros(t.shape + (3,), np.float32)
    for (t0, c0), (t1, c1) in zip(stops[:-1], stops[1:]):
        k = np.clip((t - t0) / (t1 - t0), 0.0, 1.0)[..., None]
        seg = ((t >= t0) & (t <= t1))[..., None]
        out = np.where(seg, np.array(c0, np.float32) * (1 - k) + np.array(c1, np.float32) * k, out)
    return out


size = N * SS
ys, xs = np.mgrid[0:size, 0:size].astype(np.float32)
x = (xs + 0.5) / size * 2 - 1
y = 1 - (ys + 0.5) / size * 2
r = np.sqrt(x * x + y * y)
inside = r < RADIUS
z = np.sqrt(np.clip(RADIUS * RADIUS - r * r, 0, None))
n = np.stack([x, y, z], -1) / RADIUS

# Turn the planet so that an interesting face points at us.
a, b = np.radians(38.0), np.radians(-24.0)
ry = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
rx = np.array([[1, 0, 0], [0, np.cos(b), -np.sin(b)], [0, np.sin(b), np.cos(b)]])
p = (n @ (ry @ rx).T).astype(np.float32) + 4.0

# Surface: wide dark plains and pale dust, pushed around by a second layer of noise so the edges swirl.
warp = np.stack([fbm(p * 1.4 + 3.1, 4), fbm(p * 1.4 + 9.2, 4), fbm(p * 1.4 + 15.9, 4)], -1) - 0.5
plains = fbm(p * 1.7 + warp * 2.4, 6)
dust = fbm(p * 3.6 + warp * 3.2 + 31.0, 6, 0.55)
fine = fbm(p * 11.0 + 51.0, 5, 0.55)
t = (plains - 0.5) * 2.7 + 0.47 + (dust - 0.5) * 0.80 + (fine - 0.5) * 0.12
albedo = ramp(t, [
    (0.00, (0.100, 0.030, 0.020)),
    (0.28, (0.290, 0.085, 0.034)),
    (0.52, (0.560, 0.190, 0.056)),
    (0.74, (0.770, 0.300, 0.085)),
    (0.90, (0.870, 0.410, 0.145)),
    (1.00, (0.930, 0.540, 0.240)),
])

# Terrain relief: tilt each point's surface by the local slope of a height field.
height = fbm(p * 5.0 + warp * 1.5 + 70.0, 5, 0.5) + 0.35 * plains
gy, gx = np.gradient(height)
gx, gy = gx * size / 2, -gy * size / 2
k = RELIEF * 0.03
nn = n - k * (gx[..., None] * np.array([1.0, 0, 0]) + gy[..., None] * np.array([0, 1.0, 0]))
nn = nn / np.linalg.norm(nn, axis=-1, keepdims=True)

mu0 = n @ SUN  # smooth sphere
lit = np.clip(nn @ SUN, 0.0, None)
soft = np.clip((mu0 + 0.06) / 0.30, 0.0, 1.0)
soft = soft * soft * (3 - 2 * soft)
shade = lit * soft
col = albedo * shade[..., None] * 1.45

# A thin dusty sky: it brightens the sunlit edge and reddens the line between day and night.
rim = (1.0 - n[..., 2]) ** 3.0
col = col * (1.0 - 0.30 * rim[..., None]) + np.array([1.0, 0.50, 0.22], np.float32) * (rim * soft * 0.42)[..., None]
dusk = np.clip((mu0 + 0.20) / 0.20, 0, 1) * np.clip((0.16 - mu0) / 0.20, 0, 1)
col = col + np.array([0.55, 0.14, 0.05], np.float32) * (dusk * 0.05)[..., None]
col = col + albedo * 0.012  # the night side keeps a trace of its features

# Glow just beyond the edge, on the sunlit side only.
h = np.clip((r - RADIUS) / (1.0 - RADIUS), 0.0, 1.0)
side = np.clip(((x * SUN[0] + y * SUN[1]) / np.maximum(r, 1e-5) + 0.35) / 1.1, 0.0, 1.0)
glow = (np.exp(-h * 9.0) * 0.55 + np.exp(-h * 3.0) * 0.12) * side * (1.0 - np.clip((h - 0.7) / 0.3, 0, 1))
gcol = np.array([1.0, 0.52, 0.26], np.float32)

rgb = np.where(inside[..., None], col, gcol * 1.0)
alpha = np.where(inside, 1.0, glow)
rgb = 1.0 - np.exp(-rgb * 1.2)
rgb = np.clip(rgb, 0, 1) ** (1 / 2.2)
grey = rgb @ np.array([0.30, 0.59, 0.11], np.float32)
rgb = np.clip(grey[..., None] + (rgb - grey[..., None]) * 1.35, 0, 1)  # a little more colour

img = np.concatenate([rgb * alpha[..., None], alpha[..., None]], -1)  # premultiplied while shrinking
img = img.reshape(N, SS, N, SS, 4).mean((1, 3))
a_out = img[..., 3:4]
rgb_out = np.where(a_out > 1e-4, img[..., :3] / np.maximum(a_out, 1e-4), 0)
out = np.concatenate([rgb_out, a_out], -1)
Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA').save(OUT, quality=88, method=6)
print('wrote', OUT)
