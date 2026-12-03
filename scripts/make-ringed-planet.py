#!/usr/bin/env python3
"""Render the ringed planet that sits in the corner of the featured card.

Nothing is downloaded. The picture is worked out from geometry: a banded giant planet, a little
flattened at the poles, with rings laid out like Saturn's (a faint inner ring, a broad bright one,
a dark gap, a greyer outer ring with a hairline gap, and a thin outermost thread). It is lit from the
upper right so that it matches the sun, the Earth and the Moon on the home page, and the planet and
its rings shade each other the way the real ones do.

    python3 scripts/make-ringed-planet.py public/images/ringed-planet.webp 1100

A third word picks the colours: `ice` (the default, in the page's cool blues) or `saturn` (the real
planet's pale gold).
"""
import sys

import numpy as np
from PIL import Image

OUT = sys.argv[1]
W = int(sys.argv[2]) if len(sys.argv) > 2 else 1100
COLOURS = sys.argv[3] if len(sys.argv) > 3 else 'ice'
SS = 3  # render at three times the size, then shrink: smooth edges
SUN = np.array([0.72, 0.52, 0.46])  # x right, y up, z toward the viewer
SUN = (SUN / np.linalg.norm(SUN)).astype(np.float32)
OPEN = np.radians(24.0)  # how far the rings are tipped toward the viewer
TURN = np.radians(-20.0)  # the whole planet turned by this much; negative is clockwise
FLAT = 0.91  # polar radius over equatorial radius: giant planets bulge at the equator
XSPAN, YSPAN = 2.5, 1.45  # half-width and half-height of the picture, in planet radii
RING_LIGHT = 1.36  # brightness of the rings
GLOBE_LIGHT = 1.55  # brightness of the planet

PALETTES = {
    # pale zone, belt, dark belt, polar cap, equator, then the rings: bright, outer, inner
    'ice': [(0.84, 0.87, 1.00), (0.63, 0.68, 0.95), (0.47, 0.51, 0.84), (0.33, 0.39, 0.70), (0.93, 0.93, 1.00),
            (0.96, 0.95, 1.00), (0.80, 0.82, 0.97), (0.56, 0.58, 0.78)],
    'saturn': [(0.90, 0.85, 0.73), (0.80, 0.73, 0.60), (0.67, 0.59, 0.48), (0.50, 0.55, 0.63), (0.95, 0.91, 0.81),
               (0.95, 0.92, 0.87), (0.82, 0.79, 0.75), (0.56, 0.52, 0.49)],
}
ZONE, BELT, DARK, CAP, EQUATOR, RING_HI, RING_OUT, RING_IN = [np.array(c, np.float32) for c in PALETTES[COLOURS]]

rng = np.random.default_rng(5)
LINE = rng.random(4096).astype(np.float32)
GRID = rng.random((256, 256)).astype(np.float32)


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def noise1(x):
    """Smooth noise along a line, 0..1."""
    i = np.floor(x).astype(np.int64)
    f = (x - i).astype(np.float32)
    u = f * f * (3 - 2 * f)
    return LINE[i & 4095] * (1 - u) + LINE[(i + 1) & 4095] * u


def noise2(x, y):
    """Smooth noise over a plane, 0..1."""
    xi, yi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    fx, fy = (x - xi).astype(np.float32), (y - yi).astype(np.float32)
    ux, uy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = GRID[yi & 255, xi & 255], GRID[yi & 255, (xi + 1) & 255]
    c, d = GRID[(yi + 1) & 255, xi & 255], GRID[(yi + 1) & 255, (xi + 1) & 255]
    return a + (b - a) * ux + (c - a) * uy + (a - b - c + d) * ux * uy


def between(lo, hi, x, soft=0.006):
    return ss(lo - soft, lo + soft, x) * (1.0 - ss(hi - soft, hi + soft, x))


def ringlets(r):
    """The fine grooves in the rings, 0..1."""
    return 0.5 * noise1(r * 14.0) + 0.3 * noise1(r * 37.0 + 50.0) + 0.2 * noise1(r * 83.0 + 90.0)


def thickness(r):
    """How much the rings block light at a distance r from the planet's centre (in planet radii)."""
    fine = ringlets(r)
    inner = between(1.235, 1.525, r) * (0.05 + 0.11 * ss(1.24, 1.52, r) + 0.10 * (noise1(r * 24.0 + 7.0) > 0.62))
    broad = between(1.525, 1.950, r) * (0.9 + 1.5 * ss(1.53, 1.93, r)) * (0.55 + 0.9 * fine)
    gap = between(1.950, 2.025, r) * (0.05 + 0.07 * noise1(r * 60.0))
    outer = between(2.025, 2.270, r) * (0.72 - 0.25 * ss(2.03, 2.27, r)) * (0.85 + 0.3 * fine)
    outer *= 1.0 - between(2.2115, 2.2165, r, 0.0015)  # a hairline gap near the outer edge
    thread = 0.10 * np.exp(-((r - 2.326) / 0.006) ** 2)
    return (inner + broad + gap + outer + thread).astype(np.float32)


def ring_colour(r):
    """Bright in the broad middle ring, greyer in the outer one, dim in the thin inner one."""
    mid = between(1.525, 1.950, r, 0.01)[..., None]
    out = ss(2.02, 2.04, r)[..., None]
    col = RING_IN * (1 - mid) + RING_HI * mid
    return col * (1 - out) + RING_OUT * out


def to_sphere(v):
    """Stretch the flattened planet along its axis so that it becomes a perfect sphere."""
    return v + (1.0 / FLAT - 1.0) * (v @ AXIS)[..., None] * AXIS


AXIS = np.array([-np.sin(TURN) * np.cos(OPEN), np.cos(TURN) * np.cos(OPEN), np.sin(OPEN)], np.float32)  # the planet's pole
E1 = np.cross(AXIS, [0, 0, 1])
E1 = (E1 / np.linalg.norm(E1)).astype(np.float32)
E2 = np.cross(AXIS, E1).astype(np.float32)
SUN_HEIGHT = float(SUN @ AXIS)  # sine of the sun's height above the rings
EYE_HEIGHT = float(AXIS[2])  # and of ours
assert SUN_HEIGHT > 0 and EYE_HEIGHT > 0, 'the sun and the viewer must be on the same side of the rings'

H = round(W * YSPAN / XSPAN)
ws, hs = W * SS, H * SS
X, Y = np.meshgrid((((np.arange(ws) + 0.5) / ws * 2 - 1) * XSPAN).astype(np.float32),
                   ((1 - (np.arange(hs) + 0.5) / hs * 2) * YSPAN).astype(np.float32))
START = np.dstack([X, Y, np.zeros_like(X)])  # each pixel looks straight into the picture from here
INTO = np.array([0, 0, -1], np.float32)

# ---- The planet ------------------------------------------------------------------------------------
s0, d0 = to_sphere(START), to_sphere(INTO[None, None, :])[0, 0]
a = float(d0 @ d0)
b = s0 @ d0
c = (s0 * s0).sum(-1) - 1.0
found = b * b - a * c
on_globe = found > 0
t = (-b - np.sqrt(np.maximum(found, 0))) / a
spot = START + t[..., None] * INTO  # the point of the planet seen in each pixel
ball = s0 + t[..., None] * d0  # the same point on the perfect sphere
normal = to_sphere(ball)
normal /= np.maximum(np.linalg.norm(normal, axis=-1, keepdims=True), 1e-6)
lat = np.degrees(np.arcsin(np.clip(ball @ AXIS, -1, 1)))
lon = np.arctan2(ball @ E2, ball @ E1)
# Bands: broad pale zones and darker belts with slightly wavy edges, a bright equator, a darker polar cap
wavy = lat + 0.9 * (noise2(lon * 3.0 + 9.0, lat * 0.22) - 0.5) + 0.35 * (noise2(lon * 9.0, lat * 0.6 + 4.0) - 0.5)
belts = 0.55 * noise1(wavy * 0.085 + 11.0) + 0.30 * noise1(wavy * 0.21 + 3.0) + 0.15 * noise1(wavy * 0.52 + 40.0)
belts = ss(0.30, 0.72, belts)
surface = ZONE * (1 - belts[..., None]) + BELT * belts[..., None]
deep = ss(0.62, 0.95, belts)[..., None] * 0.6
surface = surface * (1 - deep) + DARK * deep
equator = np.exp(-(wavy / 8.5) ** 2)[..., None] * 0.75
surface = surface * (1 - equator) + EQUATOR * equator
cap = ss(58.0, 82.0, np.abs(wavy))[..., None]
surface = surface * (1 - cap) + CAP * cap
surface *= (1.0 + 0.05 * (noise2(lon * 2.0 + 3.0, lat * 1.6) - 0.5))[..., None]  # faint streaks along the bands
facing_sun, facing_us = normal @ SUN, normal[..., 2]
light = np.clip(facing_sun + 0.05, 0, 1) ** 0.9 * (0.30 + 0.70 * np.clip(facing_us, 0, 1) ** 0.55)  # darker toward the edge
# The rings' shadow on the planet: follow the sunlight back from each point to where it crossed the rings
below = spot @ AXIS
back = np.where(below < 0, -below / SUN_HEIGHT, 0.0)
crossing = spot + back[..., None] * SUN
shade = np.where(below < 0, np.exp(-thickness(np.linalg.norm(crossing, axis=-1)) / SUN_HEIGHT), 1.0)
globe = surface * (light * shade)[..., None] * GLOBE_LIGHT + np.array([0.010, 0.012, 0.030], np.float32)

# ---- The rings -------------------------------------------------------------------------------------
depth = -(AXIS[0] * X + AXIS[1] * Y) / AXIS[2]  # how far into the picture the ring plane lies in each pixel
place = np.dstack([X, Y, depth])
radius = np.linalg.norm(place, axis=-1)
thick = thickness(radius)
cover = 1.0 - np.exp(-thick / EYE_HEIGHT)  # how much of what lies behind the rings they hide
glow = 0.5 * (1.0 - np.exp(-thick * (1.0 / SUN_HEIGHT + 1.0 / EYE_HEIGHT))) + 0.28 * (1.0 - np.exp(-thick))
glow *= 0.86 + 0.28 * ringlets(radius)
# The planet's shadow across the rings
p0, l0 = to_sphere(place), to_sphere(SUN[None, None, :])[0, 0]
a2 = float(l0 @ l0)
b2 = p0 @ l0
c2 = (p0 * p0).sum(-1) - 1.0
in_shadow = ss(0.0, 0.03, b2 * b2 - a2 * c2) * (b2 < 0)
rings = ring_colour(radius) * (glow * (1.0 - 0.985 * in_shadow))[..., None] * RING_LIGHT

# ---- Together --------------------------------------------------------------------------------------
in_front = np.where(on_globe, depth > -t, True)  # the rings pass in front of the planet, or there is no planet here
k = (cover * in_front)[..., None]
rgb = rings * k + np.where(on_globe[..., None], globe, 0.0) * (1 - k)
alpha = np.where(on_globe, 1.0, cover)
rgb = 1.0 - np.exp(-rgb * 1.25)  # a film-like roll-off, so bright parts do not clip
solid = rgb * alpha[..., None]


def shrink(v):
    return v.reshape(H, SS, W, SS, -1).mean(axis=(1, 3))


solid, alpha = shrink(solid), shrink(alpha[..., None])
out = np.dstack([np.clip(solid / np.maximum(alpha, 1e-4), 0, 1), np.clip(alpha, 0, 1)])
Image.fromarray((out * 255 + 0.5).astype(np.uint8), 'RGBA').save(OUT, 'WEBP', quality=84, method=6)
print(f'saved {OUT}: {W} x {H}, the planet is {W / XSPAN:.0f} px across')
