#!/usr/bin/env python3
"""Draw the two clouds that lie behind the ringed planet on the home page's featured card.

    python3 scripts/make-card-nebula.py gold public/images/card-nebula-gold.webp
    python3 scripts/make-card-nebula.py violet public/images/card-nebula-violet.webp

The gold cloud sits round the planet: its picture is 6.4 times the planet's radius wide and 4.8 high, with the planet at the middle. The violet cloud spreads
across the whole card. Both are worked out from noise, with nothing read from outside: soft banks of cloud
with crinkled edges, a grain like dust catching the light, and points of light scattered most thickly where
the cloud is densest. Each is saved as light on a transparent ground, fading to nothing at its edges, so
that the page's own stars show through.

Two more things can follow the file name: the picture's width in pixels (1000 for gold, 1100 for violet
unless given) and the WebP quality (72). A name ending in .png saves a PNG instead.
"""
import sys

import numpy as np
from PIL import Image, ImageFilter

KIND, OUT = sys.argv[1], sys.argv[2]
W = int(sys.argv[3]) if len(sys.argv) > 3 else (1000 if KIND == 'gold' else 1100)
rng = np.random.default_rng(23 if KIND == 'gold' else 41)
NG = 4096
GRAD = rng.normal(size=(NG, 2)).astype(np.float32)
GRAD /= np.linalg.norm(GRAD, axis=-1, keepdims=True)


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def perlin(x, y):
    xi, yi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    fx, fy = (x - xi).astype(np.float32), (y - yi).astype(np.float32)
    ux, uy = [f * f * f * (f * (f * 6 - 15) + 10) for f in (fx, fy)]
    hx0, hy0 = xi * 73856093, yi * 19349663
    hx1, hy1 = hx0 + 73856093, hy0 + 19349663

    def corner(hx, hy, dx, dy):
        g = GRAD[((hx ^ hy) >> 3) & (NG - 1)]
        return g[..., 0] * dx + g[..., 1] * dy

    a, b = corner(hx0, hy0, fx, fy), corner(hx1, hy0, fx - 1, fy)
    c, d = corner(hx0, hy1, fx, fy - 1), corner(hx1, hy1, fx - 1, fy - 1)
    return ((a + (b - a) * ux) * (1 - uy) + (c + (d - c) * ux) * uy) * 1.9


def fbm(x, y, octaves, gain=0.5, fold=False):
    total, amp, norm = 0.0, 1.0, 0.0
    for o in range(octaves):
        n = perlin(x + 31.7 * o, y + 11.3 * o)
        total = total + amp * (np.abs(n) if fold else n)
        norm += amp
        amp *= gain
        x, y = x * 2.03, y * 2.03
    return total / norm


def blobs(x, y, spec):
    e = np.zeros_like(x)
    for cx, cy, sx, sy, wgt in spec:
        e += wgt * np.exp(-0.5 * (((x - cx) / sx) ** 2 + ((y - cy) / sy) ** 2))
    return e


def ramp(v, stops):
    """Colour for a density 0..1 from a list of (position, colour)."""
    out = np.zeros(v.shape + (3,), np.float32)
    for (p0, c0), (p1, c1) in zip(stops[:-1], stops[1:]):
        t = np.clip((v - p0) / (p1 - p0), 0, 1)[..., None]
        seg = ((v >= p0) & (v <= p1))[..., None]
        out = np.where(seg, np.array(c0, np.float32) * (1 - t) + np.array(c1, np.float32) * t, out)
    out = np.where((v > stops[-1][0])[..., None], np.array(stops[-1][1], np.float32), out)
    return out


def stars(shape, density, count, tint, big=0):
    """Points of light scattered where `density` is high: the clouds dissolve into them at their edges."""
    h, w = shape
    layer = np.zeros((h, w, 3), np.float32)
    p = (density / density.sum()).ravel()
    idx = rng.choice(h * w, size=count, p=p)
    ys, xs = np.divmod(idx, w)
    power = rng.pareto(2.4, count).astype(np.float32) * 0.22 + 0.10
    for yy, xx, pw in zip(ys, xs, np.minimum(power, 1.6)):
        r = 2 if pw > 0.7 else 1
        y0, y1, x0, x1 = max(yy - r, 0), min(yy + r + 1, h), max(xx - r, 0), min(xx + r + 1, w)
        gy, gx = np.mgrid[y0:y1, x0:x1]
        spot = np.exp(-((gy - yy) ** 2 + (gx - xx) ** 2) / (0.5 if pw < 0.7 else 1.0))
        hue = np.array(tint, np.float32) * rng.uniform(0.85, 1.0, 3).astype(np.float32)
        layer[y0:y1, x0:x1] += spot[..., None] * hue * pw
    for _ in range(big):  # a few four-pointed glints
        i = rng.choice(h * w, p=p)
        yy, xx = divmod(i, w)
        n = rng.integers(5, 9)
        for d in range(-n, n + 1):
            f = (1 - abs(d) / (n + 1)) ** 2.2
            if 0 <= yy + d < h:
                layer[yy + d, xx] += np.array(tint, np.float32) * f * 0.9
            if 0 <= xx + d < w:
                layer[yy, xx + d] += np.array(tint, np.float32) * f * 0.9
    return layer


if KIND == 'gold':
    # the frame is 6.4 planet radii wide and 4.8 high, with the planet at its middle
    H = round(W * 4.8 / 6.4)
    X, Y = np.meshgrid(((np.arange(W) + 0.5) / W * 2 - 1) * 3.2, (1 - (np.arange(H) + 0.5) / H * 2) * 2.4)
    X, Y = X.astype(np.float32), Y.astype(np.float32)
    env = blobs(X, Y, [(1.55, -1.45, 1.25, 0.70, 1.00), (2.45, -0.30, 0.75, 1.10, 0.80), (0.25, -1.95, 1.20, 0.42, 0.62),
                       (2.30, 1.35, 0.85, 0.60, 0.34), (-1.30, -1.75, 0.95, 0.36, 0.26), (1.10, 0.20, 1.60, 1.20, 0.16)])
    wx, wy = fbm(X * 0.7 + 5.0, Y * 0.7, 4), fbm(X * 0.7, Y * 0.7 + 9.0, 4)
    base = fbm(X * 1.15 + 0.40 * wx, Y * 1.15 + 0.40 * wy, 6, 0.55)  # soft banks of cloud
    crinkle = fbm(X * 3.6 + 20.0, Y * 3.6, 5, 0.6, fold=True)  # their cauliflower edges
    cloud = ss(-0.20, 0.50, base + 0.9 * (crinkle - 0.28))
    knots = ss(0.05, 0.60, fbm(X * 2.3 + 50.0, Y * 2.3 + 7.0, 4, 0.55))  # brighter clumps here and there
    dens = env * cloud ** 1.25 * (0.40 + 1.0 * knots)
    speck = rng.random((H, W)).astype(np.float32)
    speck = np.asarray(Image.fromarray((speck * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8)), np.float32) / 255.0
    speck = np.clip((speck - 0.5) * 3.2 + 0.5, 0, 1)  # the cloud is granular, like dust catching the light
    dens = dens * (0.45 + 1.0 * speck)
    dens = dens / np.percentile(dens, 99.6)
    rgb = ramp(np.clip(dens, 0, 1.3), [(0.0, (0.20, 0.07, 0.02)), (0.16, (0.50, 0.21, 0.06)), (0.40, (0.86, 0.46, 0.12)),
                                         (0.70, (1.00, 0.72, 0.30)), (1.0, (1.00, 0.88, 0.58)), (1.3, (1.0, 0.95, 0.78))])
    rgb *= (np.clip(dens, 0, 1.3)[..., None] ** 0.8) * 0.80
    sprinkle = stars((H, W), env ** 1.15 * (0.18 + np.clip(dens, 0, 1) ** 0.7) + 0.003, 9000, (1.0, 0.86, 0.56), big=6)
    rgb = rgb + sprinkle * 1.1
    glow = np.asarray(Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(W / 70)), np.float32) / 255
    rgb = rgb + 0.45 * glow
else:
    # the frame is the card itself, 2.5 times as wide as it is high
    H = round(W / 2.5)
    X, Y = np.meshgrid((np.arange(W) + 0.5) / W * 2.5, (np.arange(H) + 0.5) / H)
    X, Y = X.astype(np.float32), Y.astype(np.float32)
    along = (X - 0.55) * 0.52 + (Y - 0.10) * 0.85  # a band that runs down and to the right across the left half
    across = (X - 0.55) * 0.85 - (Y - 0.10) * 0.52
    env = np.exp(-0.5 * ((across - 0.10 * np.sin(along * 3.0)) / 0.20) ** 2) * ss(-0.25, 0.1, along) * (1 - ss(0.75, 1.15, along))
    env += blobs(X, Y, [(0.85, 0.16, 0.30, 0.10, 0.55), (1.42, 0.60, 0.30, 0.16, 0.60), (0.25, 0.80, 0.25, 0.14, 0.35), (1.05, 0.92, 0.35, 0.10, 0.4)])
    wx, wy = fbm(X * 2.2 + 5.0, Y * 2.2, 4), fbm(X * 2.2, Y * 2.2 + 9.0, 4)
    thread = 1.0 - fbm(X * 4.0 + 1.3 * wx, Y * 4.0 + 1.3 * wy, 6, 0.55, fold=True) * 2.6  # thin bright filaments
    puff = fbm(X * 3.0 + 0.9 * wy + 7.0, Y * 3.0 + 0.9 * wx, 5)
    dens = env * np.clip(0.75 * np.clip(thread, 0, 1) ** 2.2 + 0.55 * puff + 0.18, 0, None)
    dens = np.clip(dens * (1.0 + 0.5 * fbm(X * 60.0, Y * 60.0, 3, 0.6)), 0, None)
    dens = dens / np.percentile(dens, 99.8)
    rgb = ramp(np.clip(dens, 0, 1.2), [(0.0, (0.10, 0.04, 0.22)), (0.3, (0.30, 0.14, 0.60)), (0.65, (0.52, 0.32, 0.92)),
                                         (1.0, (0.80, 0.62, 1.00)), (1.2, (0.94, 0.86, 1.0))])
    rgb *= np.clip(dens, 0, 1.2)[..., None] ** 0.9 * 0.40
    sprinkle = stars((H, W), env ** 1.3 * (0.2 + np.clip(dens, 0, 1)) + 0.002, 1500, (0.86, 0.74, 1.0), big=2)
    rgb = rgb + sprinkle * 0.8
    glow = np.asarray(Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(W / 80)), np.float32) / 255
    rgb = rgb + 0.4 * glow

# fade to nothing at the frame's edge, then store the light with a matching transparency
fx, fy = (np.arange(W) + 0.5) / W, (np.arange(H) + 0.5) / H
edge = (ss(0.0, 0.10, fx) * ss(0.0, 0.10, 1 - fx))[None, :] * (ss(0.0, 0.12, fy) * ss(0.0, 0.12, 1 - fy))[:, None]
rgb = np.clip(rgb, 0, None) * edge[..., None]
rgb = 1.0 - np.exp(-rgb * 1.2)
alpha = np.clip(rgb.max(-1) * 1.08, 0, 1)
out = np.dstack([np.clip(rgb / np.maximum(alpha[..., None], 1e-4), 0, 1), alpha])
img = Image.fromarray((out * 255 + 0.5).astype(np.uint8), 'RGBA')
if OUT.endswith('.webp'):
    img.save(OUT, 'WEBP', quality=int(sys.argv[4]) if len(sys.argv) > 4 else 72, alpha_quality=60, method=6)
else:
    img.save(OUT)
print(f'saved {OUT}: {W} x {H}')
