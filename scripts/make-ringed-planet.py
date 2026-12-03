#!/usr/bin/env python3
"""Draw the ringed planet of the home page's featured card and save it as a transparent WebP.

    python3 scripts/make-ringed-planet.py public/images/ringed-planet.webp

The card shows this planet for an article that has no picture of its own. Nothing is read from outside: the
planet is worked out from geometry and noise. Each pixel is a line of sight that either meets a slightly
flattened globe, passes through the rings, or misses both. The globe carries bands of cloud drawn out into
streaks along its lines of latitude, a few storms, and a six-sided jet round its north pole; the rings are
thousands of strands of differing thickness with gaps between them. The rings throw their shadow on the
globe and the globe throws its shadow across the rings.

The sun is up and to the right, as it is everywhere on the page (--sun gives its direction: right, up,
toward the viewer). --open is how far the rings are tipped toward the viewer and --turn how far the planet
is rolled, both in degrees. --colours picks gold (in use) or ice. Run with no options to remake the picture
in the repository exactly; it takes about half a minute. A name ending in .png saves a PNG instead.
"""
import argparse
import time

import numpy as np
from PIL import Image, ImageFilter

ap = argparse.ArgumentParser()
ap.add_argument('out')
ap.add_argument('--width', type=int, default=1200)
ap.add_argument('--colours', default='gold')
ap.add_argument('--open', type=float, default=20.0)
ap.add_argument('--turn', type=float, default=18.0)
ap.add_argument('--sun', default='0.55,0.72,0.30')
ap.add_argument('--xspan', type=float, default=2.45)
ap.add_argument('--yspan', type=float, default=1.22)
ap.add_argument('--ss', type=int, default=3)
ap.add_argument('--seed', type=int, default=11)
ap.add_argument('--quality', type=int, default=76)
ap.add_argument('--alpha-quality', type=int, default=70)
A = ap.parse_args()

T0 = time.time()
W, SS = A.width, A.ss
SUN = np.array([float(v) for v in A.sun.split(',')])
SUN = (SUN / np.linalg.norm(SUN)).astype(np.float32)
OPEN, TURN = np.radians(A.open), np.radians(A.turn)
FLAT = 0.91
XSPAN, YSPAN = A.xspan, A.yspan
RING_LIGHT = 1.05
GLOBE_LIGHT = 1.42

PALETTES = {
    'gold': dict(
        zones=[(0.86, 0.55, 0.19), (0.93, 0.63, 0.24), (0.78, 0.47, 0.15), (0.97, 0.71, 0.31), (0.84, 0.53, 0.20)],
        belts=[(0.36, 0.24, 0.46), (0.48, 0.30, 0.24), (0.30, 0.20, 0.44), (0.55, 0.36, 0.20), (0.42, 0.26, 0.38)],
        deep=[(0.20, 0.12, 0.30), (0.24, 0.13, 0.26), (0.17, 0.11, 0.32)],
        equator=(0.95, 0.70, 0.34),
        polar=dict(collar=(0.66, 0.46, 0.26), jet=(0.86, 0.64, 0.36), dark=(0.30, 0.19, 0.34), mid=(0.46, 0.30, 0.30),
                   wall=(0.78, 0.58, 0.36), eye=(0.14, 0.08, 0.16)),
        storm=(1.00, 0.80, 0.46), lane=(0.14, 0.08, 0.20), haze=(1.00, 0.74, 0.38), night=(0.46, 0.27, 0.58),
        rings=dict(b=(0.97, 0.74, 0.40), a=(0.88, 0.63, 0.32), c=(0.62, 0.43, 0.25), cd=(0.47, 0.31, 0.21), f=(0.92, 0.70, 0.40)),
        ring_tint=(1.0, 0.35, -0.9),
    ),
    'ice': dict(
        zones=[(0.86, 0.90, 1.00), (0.78, 0.84, 1.00), (0.90, 0.92, 1.00), (0.74, 0.86, 0.98), (0.82, 0.80, 1.00)],
        belts=[(0.50, 0.56, 0.92), (0.40, 0.47, 0.85), (0.56, 0.54, 0.90), (0.36, 0.52, 0.82), (0.45, 0.42, 0.80)],
        deep=[(0.24, 0.29, 0.62), (0.28, 0.26, 0.60), (0.20, 0.33, 0.60)],
        equator=(0.95, 0.96, 1.00),
        polar=dict(collar=(0.70, 0.80, 0.99), jet=(0.93, 0.96, 1.00), dark=(0.20, 0.28, 0.58), mid=(0.33, 0.42, 0.74),
                   wall=(0.88, 0.93, 1.00), eye=(0.07, 0.09, 0.24)),
        storm=(0.97, 0.98, 1.00), lane=(0.12, 0.14, 0.36), haze=(0.55, 0.72, 1.00), night=(0.30, 0.34, 0.62),
        rings=dict(b=(0.97, 0.96, 1.00), a=(0.80, 0.83, 0.97), c=(0.50, 0.53, 0.74), cd=(0.46, 0.48, 0.66), f=(0.85, 0.88, 1.0)),
        ring_tint=(1.0, 0.2, -0.9),
    ),
}
PAL = PALETTES[A.colours]
rng = np.random.default_rng(A.seed)


def col(c):
    return np.array(c, np.float32)


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


# ---- Noise ---------------------------------------------------------------------------------------------
NG = 4096
GRAD = rng.normal(size=(NG, 3)).astype(np.float32)
GRAD /= np.linalg.norm(GRAD, axis=-1, keepdims=True)
LINE = rng.random(8192).astype(np.float32)


def perlin(x, y, z):
    """Smooth gradient noise in space, about -1..1. It never repeats within the picture."""
    xi, yi, zi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64), np.floor(z).astype(np.int64)
    fx, fy, fz = (x - xi).astype(np.float32), (y - yi).astype(np.float32), (z - zi).astype(np.float32)
    ux, uy, uz = [f * f * f * (f * (f * 6 - 15) + 10) for f in (fx, fy, fz)]
    hx0, hy0, hz0 = xi * 73856093, yi * 19349663, zi * 83492791
    hx1, hy1, hz1 = hx0 + 73856093, hy0 + 19349663, hz0 + 83492791

    def corner(hx, hy, hz, dx, dy, dz):
        g = GRAD[((hx ^ hy ^ hz) >> 3) & (NG - 1)]
        return g[..., 0] * dx + g[..., 1] * dy + g[..., 2] * dz

    a = corner(hx0, hy0, hz0, fx, fy, fz)
    b = corner(hx1, hy0, hz0, fx - 1, fy, fz)
    c = corner(hx0, hy1, hz0, fx, fy - 1, fz)
    d = corner(hx1, hy1, hz0, fx - 1, fy - 1, fz)
    e = corner(hx0, hy0, hz1, fx, fy, fz - 1)
    f = corner(hx1, hy0, hz1, fx - 1, fy, fz - 1)
    g = corner(hx0, hy1, hz1, fx, fy - 1, fz - 1)
    h = corner(hx1, hy1, hz1, fx - 1, fy - 1, fz - 1)
    ab, cd, ef, gh = a + (b - a) * ux, c + (d - c) * ux, e + (f - e) * ux, g + (h - g) * ux
    lo, hi = ab + (cd - ab) * uy, ef + (gh - ef) * uy
    return (lo + (hi - lo) * uz) * 1.6


def fbm(p, octaves, gain=0.5, lac=2.03):
    x, y, z = p
    total, amp, norm = 0.0, 1.0, 0.0
    for o in range(octaves):
        total = total + amp * perlin(x + 17.3 * o, y + 5.1 * o, z + 9.7 * o)
        norm += amp
        amp *= gain
        x, y, z = x * lac, y * lac, z * lac
    return total / norm


def noise1(x):
    i = np.floor(x).astype(np.int64)
    f = (x - i).astype(np.float32)
    u = f * f * (3 - 2 * f)
    return LINE[i & 8191] * (1 - u) + LINE[(i + 1) & 8191] * u


def fbm1(x, octaves, gain=0.5):
    total, amp, norm = 0.0, 1.0, 0.0
    for o in range(octaves):
        total = total + amp * (noise1(x + 131.7 * o) - 0.5) * 2
        norm += amp
        amp *= gain
        x = x * 2.07
    return total / norm


def band_space(lon, lat, c, k, off=0.0):
    """Where to read the noise for a point of the planet: stretched along the lines of latitude, so that the
    clouds come out as streaks. c is the detail across the planet, k the detail from pole to pole."""
    w = np.cos(np.radians(lat)) * c
    return w * np.cos(lon) + off, w * np.sin(lon) + off * 0.7, lat * k + off * 1.3


# ---- The cloud bands, as strips from pole to pole ----------------------------------------------------------
NL = 9001
LATS = np.linspace(-90, 90, NL)


def blur1(v, sigma_deg):
    n = max(1, int(sigma_deg * 3 / 0.02))
    k = np.exp(-0.5 * (np.arange(-n, n + 1) * 0.02 / sigma_deg) ** 2)
    k /= k.sum()
    if v.ndim == 1:
        return np.convolve(np.pad(v, n, mode='edge'), k, mode='valid')
    return np.stack([np.convolve(np.pad(v[:, i], n, mode='edge'), k, mode='valid') for i in range(v.shape[1])], axis=1)


def make_bands():
    first, second = np.zeros((NL, 3), np.float32), np.zeros((NL, 3), np.float32)
    rough = np.zeros(NL, np.float32)
    zones, belts, deep = [col(c) for c in PAL['zones']], [col(c) for c in PAL['belts']], [col(c) for c in PAL['deep']]

    def pick(kind):
        if kind == 0:
            c = belts[rng.integers(len(belts))] * rng.uniform(0.92, 1.05)
            if rng.random() < 0.4:
                c = 0.5 * c + 0.5 * deep[rng.integers(len(deep))]
            return c
        return zones[rng.integers(len(zones))] * rng.uniform(0.94, 1.03)

    for sign in (1, -1):
        edge, kind = 7.0, 0
        while edge < 66:
            width = (rng.uniform(1.2, 3.6) if kind == 0 else rng.uniform(2.2, 6.5)) * (1.0 - 0.3 * edge / 66)
            lo, hi = edge, min(edge + width, 66)
            sel = (LATS * sign >= lo) & (LATS * sign < hi)
            first[sel] = pick(kind)
            second[sel] = pick(kind if rng.random() < 0.7 else 1 - kind)
            rough[sel] = rng.uniform(0.9, 1.7) if kind == 0 else rng.uniform(0.5, 1.2)
            edge, kind = hi, 1 - kind
    eq = np.abs(LATS) < 7.0
    first[eq] = col(PAL['equator'])
    second[eq] = col(PAL['zones'][0])
    rough[eq] = 0.8
    p = {k: col(v) for k, v in PAL['polar'].items()}
    north = [(66.0, 69.5, p['collar'], 0.8), (69.5, 73.5, p['mid'], 1.1), (73.5, 76.4, p['collar'] * 0.95, 0.7),
             (76.4, 77.6, p['jet'] * 0.92, 0.3), (77.6, 79.4, p['dark'], 0.5), (79.4, 83.0, p['mid'] * 0.9, 0.9),
             (83.0, 84.0, p['dark'] * 0.95, 0.5), (84.0, 87.6, p['mid'] * 0.8, 0.7), (87.6, 88.8, p['wall'] * 0.8, 0.3),
             (88.8, 90.1, p['eye'], 0.1)]
    south = [(66.0, 70.0, p['collar'] * 0.9, 0.8), (70.0, 75.0, p['mid'], 1.0), (75.0, 78.0, p['collar'] * 0.8, 0.6),
             (78.0, 85.0, p['mid'] * 0.85, 0.9), (85.0, 88.5, p['dark'], 0.6), (88.5, 90.1, p['eye'] * 1.5, 0.1)]
    for table, sign in ((north, 1), (south, -1)):
        for lo, hi, c, r in table:
            sel = (LATS * sign >= lo) & (LATS * sign < hi)
            first[sel] = c
            second[sel] = c * 0.9
            rough[sel] = r
    return blur1(first, 0.30).astype(np.float32), blur1(second, 0.40).astype(np.float32), blur1(rough, 1.2).astype(np.float32)


STRIP, STRIP_B, ROUGH = make_bands()


def read_strip(table, lat):
    x = np.clip((lat + 90.0) / 0.02, 0, NL - 1.001)
    i = x.astype(np.int32)
    f = (x - i).astype(np.float32)
    if table.ndim == 2:
        f = f[..., None]
    return table[i] * (1 - f) + table[i + 1] * f


_s = np.linspace(-np.pi / 6, np.pi / 6, 600, endpoint=False)
_g = np.cos(_s)
HEX_MEAN = _g.mean()
HEX_1 = 2 * (_g * np.cos(6 * (_s + np.pi / 6))).mean()
HEX_2 = 2 * (_g * np.cos(12 * (_s + np.pi / 6))).mean()

AXIS = np.array([-np.sin(TURN) * np.cos(OPEN), np.cos(TURN) * np.cos(OPEN), np.sin(OPEN)], np.float32)
E1 = np.cross(AXIS, [0, 0, 1])
E1 = (E1 / np.linalg.norm(E1)).astype(np.float32)
E2 = np.cross(AXIS, E1).astype(np.float32)
SUN_HEIGHT = float(SUN @ AXIS)
EYE_HEIGHT = float(AXIS[2])
assert SUN_HEIGHT > 0 and EYE_HEIGHT > 0
LON_US = float(np.arctan2(E2[2], E1[2]))
print(f'sun {np.degrees(np.arcsin(SUN_HEIGHT)):.1f} deg above the rings, we are {np.degrees(np.arcsin(EYE_HEIGHT)):.1f} deg above')

# storms: longitude from the one facing us (degrees), latitude, half-width, half-height, twist, kind
STORMS = [(38.0, 37.0, 5.6, 2.6, 2.4, 'white'), (-22.0, 52.0, 3.6, 2.0, -2.2, 'dark'), (70.0, 12.0, 4.4, 2.2, 2.0, 'white'),
          (-48.0, 22.0, 3.0, 1.6, 2.2, 'dark'), (12.0, -18.0, 5.0, 2.4, -2.4, 'white'), (-30.0, -40.0, 3.4, 1.9, 2.0, 'dark'),
          (100.0, 44.0, 3.0, 1.8, 2.2, 'dark')]


def to_sphere(v):
    return v + (1.0 / FLAT - 1.0) * (v @ AXIS)[..., None] * AXIS


def clouds(lon, lat):
    """Colour of the cloud tops at each point (lon in radians, lat in degrees)."""
    lon, lat = lon.astype(np.float32), lat.astype(np.float32)
    bright = np.zeros(lon.shape, np.float32)
    shade = np.ones(lon.shape, np.float32)
    for off, la0, ax, ay, twist, kind in STORMS:  # storms twist the bands around themselves
        lo0 = LON_US + np.radians(off)
        dx = np.degrees((lon - lo0 + np.pi) % (2 * np.pi) - np.pi) * np.cos(np.radians(la0))
        dy = lat - la0
        d2 = (dx / ax) ** 2 + (dy / ay) ** 2
        near = d2 < 9.0
        if not near.any():
            continue
        ang = twist * np.exp(-d2[near] * 0.9)
        ca, sa = np.cos(ang), np.sin(ang)
        ndx, ndy = dx[near] * ca - dy[near] * sa * (ax / ay), dx[near] * sa * (ay / ax) + dy[near] * ca
        lon[near] = lo0 + np.radians(ndx / np.cos(np.radians(la0)))
        lat[near] = la0 + ndy
        core = np.exp(-d2[near] * 2.0)
        rim = np.exp(-((np.sqrt(d2[near]) - 1.05) / 0.25) ** 2)
        if kind == 'white':
            bright[near] = np.maximum(bright[near], 0.55 * core)
            shade[near] *= 1.0 - 0.10 * rim
        else:
            shade[near] *= 1.0 - 0.30 * core + 0.10 * rim
    colat = 90.0 - lat  # the six-sided jet stream round the north pole
    wave = (HEX_1 * np.cos(6 * (lon - LON_US)) + HEX_2 * np.cos(12 * (lon - LON_US))) / HEX_MEAN
    hexness = ss(3.5, 9.5, colat) * (1.0 - ss(15.5, 24.0, colat))
    lat = 90.0 - colat * (1.0 + hexness * wave * 1.25)
    # turbulence: each pass reads the noise where the pass before pushed the clouds
    rough = read_strip(ROUGH, lat)
    wide = fbm(band_space(lon, lat, 1.6, 0.07, 3.0), 3)
    lon1 = lon + 0.09 * wide
    push = fbm(band_space(lon1, lat, 3.6, 0.19, 11.0), 5)
    lat1 = lat + 0.95 * rough * push + 0.45 * wide
    curl = fbm(band_space(lon1 + 0.05 * push, lat1, 7.0, 0.50, 23.0), 5)
    lat2 = lat1 + 0.80 * rough * curl
    fine = fbm(band_space(lon1 + 0.02 * curl, lat2, 24.0, 1.7, 31.0), 4)
    lat3 = lat2 + 0.24 * rough * fine
    # long thin filaments along the bands, in three sizes
    s1 = fbm(band_space(lon1, lat2, 1.2, 4.0, 41.0), 5, gain=0.62)
    s2 = fbm(band_space(lon1 + 0.02 * curl, lat3, 3.0, 11.0, 53.0), 4, gain=0.62)
    s3 = fbm(band_space(lon1, lat3, 8.0, 24.0, 59.0), 3, gain=0.62)
    # two sets of colours for the same bands, woven together along those filaments
    weave = 0.55 * fbm(band_space(lon1, lat2, 1.9, 0.17, 71.0), 4) + 0.55 * s1 + 0.38 * s2
    patch = ss(-0.20, 0.26, weave)[..., None]
    surface = read_strip(STRIP, lat3) * (1 - patch) + read_strip(STRIP_B, lat3) * patch
    surface = surface * (1.0 + 0.26 * s1 + 0.22 * s2 + 0.13 * s3 + 0.05 * fine)[..., None]
    streak = 0.6 * s1 + 0.55 * s2 + 0.35 * s3
    hi = np.maximum(ss(0.10, 0.62, streak) * 0.36, bright)[..., None]
    surface = surface + (col(PAL['storm']) - surface) * hi
    lo = ss(0.12, 0.62, -streak)[..., None]
    surface = surface * (1 - 0.42 * lo) + col(PAL['lane']) * (0.20 * lo)
    return surface * shade[..., None]


# ---- The rings, as a strip from the planet outwards ---------------------------------------------------------
R0, R1, NR = 1.05, 2.40, 4096
DR = (R1 - R0) / (NR - 1)
RADII = np.linspace(R0, R1, NR).astype(np.float32)


def window(lo, hi, r, soft=0.0012):
    return ss(lo - soft, lo + soft, r) * (1.0 - ss(hi - soft, hi + soft, r))


def make_rings():
    r = RADII
    grain = fbm1(r * 420.0, 5, 0.62)
    swell = fbm1(r * 60.0 + 9.0, 4, 0.55)
    # ringlets: the rings are cut into hundreds of strands of their own brightness
    strand = np.ones(NR, np.float32)
    edge = R0
    while edge < R1:
        width = rng.uniform(0.0016, 0.013) if rng.random() < 0.8 else rng.uniform(0.013, 0.03)
        strand[(r >= edge) & (r < edge + width)] = rng.uniform(0.22, 1.0) ** 1.9
        if rng.random() < 0.30:  # a hairline gap after this strand
            gap = rng.uniform(0.0008, 0.0022)
            strand[(r >= edge + width) & (r < edge + width + gap)] = rng.uniform(0.02, 0.2)
            width += gap
        edge += width
    k = np.exp(-0.5 * (np.arange(-3, 4) / 1.0) ** 2)
    strand = np.convolve(np.pad(strand, 3, mode='edge'), k / k.sum(), mode='valid').astype(np.float32)
    tau = np.zeros(NR, np.float32)
    tau += window(1.110, 1.236, r, 0.004) * 0.010 * (1 + 0.8 * swell)
    c = 0.075 + 0.06 * ss(1.24, 1.50, r) + 0.03 * swell
    for mid, half, t in [(1.3967, 0.0022, 0.34), (1.4105, 0.0026, 0.38), (1.4262, 0.0031, 0.36), (1.4412, 0.0018, 0.30),
                         (1.4628, 0.0034, 0.40), (1.4760, 0.0028, 0.42), (1.4878, 0.0024, 0.38), (1.4985, 0.0030, 0.44),
                         (1.3285, 0.0016, 0.24), (1.3560, 0.0020, 0.26), (1.2770, 0.0012, 0.22), (1.3080, 0.0014, 0.2)]:
        c += t * window(mid - half, mid + half, r, 0.0006)
    c += 0.22 * ss(1.505, 1.527, r)
    for lo, hi, ring_mid, ring_half, t in [(1.2880, 1.2942, 1.2918, 0.0006, 0.9), (1.4500, 1.4548, 1.4527, 0.0008, 0.7)]:
        c *= 1.0 - window(lo, hi, r, 0.0004)
        c += t * window(ring_mid - ring_half, ring_mid + ring_half, r, 0.0003)
    tau += window(1.239, 1.527, r) * np.maximum(c * (0.55 + 0.6 * strand), 0.0)
    b = (0.95 + 0.25 * swell) * window(1.527, 1.650, r, 0.003)
    b += (1.5 + 0.5 * swell) * window(1.650, 1.722, r, 0.003)
    b += (2.4 + 0.8 * swell) * window(1.722, 1.842, r, 0.003)
    b += (1.9 + 0.6 * swell) * window(1.842, 1.930, r, 0.003)
    b += (1.5 + 0.5 * swell) * window(1.930, 1.9515, r, 0.002)
    b *= (1.0 + 0.30 * grain) * (0.30 + 0.85 * strand)
    tau += window(1.527, 1.9512, r, 0.0005) * np.maximum(b, 0.03)
    d = 0.085 + 0.05 * swell + 0.18 * ss(2.008, 2.027, r)
    d += 0.10 * window(2.0020, 2.0085, r, 0.0006)
    for lo, hi in [(1.9512, 1.9580), (1.9655, 1.9672), (1.9712, 1.9722), (1.9768, 1.9777), (1.9806, 1.9812),
                   (1.9880, 1.9900), (1.9960, 1.9966), (2.0002, 2.0006)]:
        d *= 1.0 - window(lo, hi, r, 0.0003)
    d += 0.55 * window(1.9547, 1.9553, r, 0.0002)
    tau += window(1.9512, 2.027, r, 0.0004) * np.maximum(d, 0.0)
    a = 0.52 + 0.42 * (1.0 - ss(2.027, 2.060, r)) + 0.10 * ss(2.20, 2.27, r) + 0.07 * swell
    a *= (1.0 + 0.10 * grain + 0.10 * ss(2.14, 2.269, r) * np.sin((r - 2.14) ** 2 * 9000.0)) * (0.40 + 0.72 * strand)
    a *= 1.0 - window(2.2139, 2.2193, r, 0.0004)
    a *= 1.0 - window(2.2647, 2.2655, r, 0.0002)
    tau += window(2.027, 2.2695, r, 0.0005) * np.maximum(a, 0.0)
    tau += 0.42 * np.exp(-((r - 2.3260) / 0.0011) ** 2) + 0.05 * np.exp(-((r - 2.3260) / 0.0055) ** 2)
    tau += 0.10 * np.exp(-((r - 2.3222) / 0.0008) ** 2) + 0.08 * np.exp(-((r - 2.3301) / 0.0008) ** 2)
    pr = {k: col(v) for k, v in PAL['rings'].items()}
    in_b, in_cd = window(1.527, 1.9512, r, 0.004), window(1.9512, 2.027, r, 0.003)
    in_a, in_f = ss(2.024, 2.030, r) * (1 - ss(2.28, 2.30, r)), ss(2.29, 2.31, r)
    colour = pr['c'][None, :] * np.ones((NR, 1), np.float32)
    for mask, c2 in ((in_b, pr['b']), (in_cd, pr['cd']), (in_a, pr['a']), (in_f, pr['f'])):
        colour = colour * (1 - mask[:, None]) + c2[None, :] * mask[:, None]
    bright = (0.34 + 0.80 * strand) * (1.0 + 0.10 * grain + 0.08 * swell)
    drift = fbm1(r * 25.0 + 77.0, 3)
    colour = colour * (1.0 + 0.05 * drift[:, None] * col(PAL['ring_tint'])[None, :])
    return tau.astype(np.float32), (colour * bright[:, None]).astype(np.float32)


TAU, RING_COLOUR = make_rings()
TAU = TAU * 0.55
COVER = 1.0 - np.exp(-TAU / EYE_HEIGHT)
GLOW = 0.5 * (1.0 - np.exp(-TAU * (1.0 / SUN_HEIGHT + 1.0 / EYE_HEIGHT))) + 0.28 * (1.0 - np.exp(-TAU))
LIT = RING_COLOUR * (GLOW * COVER)[:, None]
SHADOW = np.exp(-TAU / SUN_HEIGHT)


def pyramid(v, levels=8):
    out = [v]
    for level in range(1, levels):
        n = 2 ** level
        k = np.ones(n + 1, np.float32)
        k[0] = k[-1] = 0.5
        k /= k.sum()
        if v.ndim == 1:
            out.append(np.convolve(np.pad(v, n // 2, mode='edge'), k, mode='valid').astype(np.float32))
        else:
            out.append(np.stack([np.convolve(np.pad(v[:, i], n // 2, mode='edge'), k, mode='valid') for i in range(v.shape[1])], 1).astype(np.float32))
    return np.stack(out)


PYR_LIT, PYR_COVER, PYR_SHADOW = pyramid(LIT), pyramid(COVER), pyramid(SHADOW)


def read_rings(pyr, r, spread):
    x = np.clip((r - R0) / DR, 0, NR - 1.001)
    i = x.astype(np.int32)
    f = (x - i).astype(np.float32)
    level = np.clip(np.log2(np.maximum(spread, 1.0)), 0, pyr.shape[0] - 1.001)
    l0 = level.astype(np.int32)
    lf = (level - l0).astype(np.float32)
    inside = ((r > R0) & (r < R1)).astype(np.float32)
    if pyr.ndim == 3:
        f, lf, inside = f[..., None], lf[..., None], inside[..., None]
    lo = pyr[l0, i] * (1 - f) + pyr[l0, i + 1] * f
    hi = pyr[l0 + 1, i] * (1 - f) + pyr[l0 + 1, i + 1] * f
    return (lo * (1 - lf) + hi * lf) * inside


# ---- The picture ---------------------------------------------------------------------------------------
H = round(W * YSPAN / XSPAN)
ws, hs = W * SS, H * SS
X, Y = np.meshgrid((((np.arange(ws) + 0.5) / ws * 2 - 1) * XSPAN).astype(np.float32),
                   ((1 - (np.arange(hs) + 0.5) / hs * 2) * YSPAN).astype(np.float32))
START = np.dstack([X, Y, np.zeros_like(X)])
INTO = np.array([0, 0, -1], np.float32)

s0, d0 = to_sphere(START), to_sphere(INTO[None, None, :])[0, 0]
a = float(d0 @ d0)
b = s0 @ d0
c = (s0 * s0).sum(-1) - 1.0
found = b * b - a * c
on_globe = found > 0
t = (-b - np.sqrt(np.maximum(found, 0))) / a
g = on_globe
spot = START[g] + t[g][:, None] * INTO
ball = s0[g] + t[g][:, None] * d0
normal = to_sphere(ball)
normal /= np.maximum(np.linalg.norm(normal, axis=-1, keepdims=True), 1e-6)
lat = np.degrees(np.arcsin(np.clip(ball @ AXIS, -1, 1)))
lon = np.arctan2(ball @ E2, ball @ E1)
print(f'geometry {time.time() - T0:.1f}s, {g.sum()} points on the planet')
surface = clouds(lon, lat)
print(f'clouds {time.time() - T0:.1f}s')
facing_sun, facing_us = normal @ SUN, np.clip(normal[..., 2], 0, 1)
day = np.clip(facing_sun + 0.03, 0, 1) ** 0.85
light = day * (0.24 + 0.76 * facing_us ** 0.6)
below = spot @ AXIS
back = np.where(below < 0, -below / SUN_HEIGHT, 0.0)
crossing = spot + back[:, None] * SUN
cross_r = np.linalg.norm(crossing, axis=-1)
shade = np.where((below < 0) & (cross_r > R0), read_rings(PYR_SHADOW, cross_r, np.full(below.shape, 6.0, np.float32)), 1.0)
haze, night = col(PAL['haze']), col(PAL['night'])
rim = (1.0 - facing_us) ** 3.0 * np.clip(facing_sun * 1.5 + 0.2, 0, 1)
dusk = np.exp(-((facing_sun - 0.02) / 0.10) ** 2) * 0.05
globe_px = surface * (light * shade)[:, None] * GLOBE_LIGHT
globe_px = globe_px + surface * night[None, :] * (0.14 * (0.35 + 0.65 * facing_us))[:, None]  # the night side is never quite black
globe_px = globe_px + haze[None, :] * (0.62 * rim * shade)[:, None] + (haze * col((0.9, 0.6, 0.9)))[None, :] * dusk[:, None]
globe = np.zeros((hs, ws, 3), np.float32)
globe[g] = globe_px

depth = -(AXIS[0] * X + AXIS[1] * Y) / AXIS[2]
place = np.dstack([X, Y, depth])
radius = np.linalg.norm(place, axis=-1)
gy, gx = np.gradient(radius)
spread = np.hypot(gx, gy) / DR
lit = read_rings(PYR_LIT, radius, spread)
cover = read_rings(PYR_COVER, radius, spread)
p0, l0 = to_sphere(place), to_sphere(SUN[None, None, :])[0, 0]
a2 = float(l0 @ l0)
b2 = p0 @ l0
c2 = (p0 * p0).sum(-1) - 1.0
in_shadow = ss(-0.004, 0.035, b2 * b2 - a2 * c2) * (b2 < 0)
rings = lit * (1.0 - 0.97 * in_shadow)[..., None] * RING_LIGHT

closest = s0 - (b / a)[..., None] * d0
miss = np.sqrt(np.maximum((closest * closest).sum(-1), 1e-9))
edge_normal = to_sphere(closest / miss[..., None])
edge_normal /= np.maximum(np.linalg.norm(edge_normal, axis=-1, keepdims=True), 1e-6)
edge_day = np.clip((edge_normal @ SUN) * 1.5 + 0.2, 0, 1)
air = np.where(on_globe, 0.0, np.exp(-np.maximum(miss - 1.0, 0) / 0.0095) * 0.60 + np.exp(-np.maximum(miss - 1.0, 0) / 0.07) * 0.22) * edge_day
air_depth = b / a
air_rgb = haze[None, None, :] * air[..., None]

in_front = np.where(on_globe, depth > -t, depth > air_depth)
k = np.where(in_front, cover, 0.0)[..., None]
front_rings = rings * np.where(in_front, 1.0, 0.0)[..., None]
back_rings = rings * np.where(in_front, 0.0, 1.0)[..., None]
back_cover = np.where(in_front, 0.0, cover)
behind_rgb = np.where(on_globe[..., None], globe, air_rgb + back_rings * (1 - air[..., None]))
behind_a = np.where(on_globe, 1.0, air + back_cover * (1 - air))
rgb = front_rings + behind_rgb * (1 - k)
alpha = k[..., 0] + behind_a * (1 - k[..., 0])
rgb = 1.0 - np.exp(-rgb * 1.15)


def shrink(v):
    return v.reshape(H, SS, W, SS, -1).mean(axis=(1, 3))


solid, alpha = shrink(rgb), shrink(alpha[..., None])[..., 0]
im = Image.fromarray((np.clip(solid, 0, 1) * 255).astype(np.uint8))
bloom = np.asarray(im.filter(ImageFilter.GaussianBlur(W / 130.0)), np.float32) / 255.0
bloom = np.maximum(bloom - 0.26, 0) * 0.22
solid = solid + bloom
alpha = np.clip(np.maximum(alpha, bloom.max(-1) * 2.4), 0, 1)
grain = rng.normal(0, 0.008, (H, W, 1)).astype(np.float32)
solid = solid * (1.0 + grain * 1.6)
out = np.dstack([np.clip(solid / np.maximum(alpha[..., None], 1e-4), 0, 1), np.clip(alpha, 0, 1)])
img = Image.fromarray((out * 255 + 0.5).astype(np.uint8), 'RGBA')
if A.out.endswith('.webp'):
    img.save(A.out, 'WEBP', quality=A.quality, alpha_quality=A.alpha_quality, method=6)
else:
    img.save(A.out)
print(f'saved {A.out}: {W} x {H}, planet {W / XSPAN:.0f} px across, {time.time() - T0:.1f}s')
