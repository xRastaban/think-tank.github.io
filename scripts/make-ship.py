#!/usr/bin/env python3
"""Cut the spaceship out of a picture on a black, starry background and save it as a transparent WebP.

    python3 scripts/make-ship.py ship-picture.jpg public/images/ship.webp 640

The number is the width of the finished picture in pixels. The hull comes out solid, the engine glow
and exhaust come out see-through, and the ship is turned so that it flies exactly to the left.

Two more things can follow the width: a folder to save check pictures into, and a number that sets
how far the hull's shadows are brightened (0.7 unless given; 1 leaves the hull as dark as it is in the
picture).

The numbers below were measured on one particular picture (1728 x 1152, nose at the left, four engines
at the right). A different picture needs its own. At the end the script prints where the nose and the
engines sit in the finished picture; the exhaust in src/pages/index.astro is placed by those.
"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SRC, OUT = sys.argv[1], sys.argv[2]
OUT_W = int(sys.argv[3]) if len(sys.argv) > 3 else 640
DEBUG = (sys.argv[4] if len(sys.argv) > 4 else '') or None   # optional folder for check pictures

NOSE = (65, 506)                 # tip of the nose in the picture
TAIL = (1500, 640)               # middle of the engine cluster; nose -> tail is the ship's long axis
SEED = (700, 450)                # any point on the hull
TILT = 4.8                       # degrees the ship points below level in the picture
HAZE_FROM = 1080                 # x from which engine glow hangs around the hull
ANTENNAS = [(622, 322, 655, 358), (885, 305, 945, 360)]   # boxes holding the two thin aerials
# Where each engine's nozzle ends: centre x, centre y, half-width, half-height of its glowing ring
NOZZLES = [(1468, 505, 32, 50), (1518, 640, 30, 50), (1418, 760, 32, 47)]
# Rear edge of the hull between and around the nozzles, as (y, x) points
REAR = [(0, 1440), (455, 1445), (572, 1455), (700, 1440), (810, 1410), (860, 1380), (1152, 1380)]
PLUME_END = (1540, 1712)         # the exhaust fades out between these x positions (the picture cuts it off)
GLOW_BAND = (250, 400, 880, 1000) # the glow fades in between the first two y positions and out between the last two
GLOW_FLOOR = 5.0                 # brightness of the empty sky, subtracted from the glow
HULL_GAMMA = float(sys.argv[5]) if len(sys.argv) > 5 else 0.7   # below 1 brightens the hull's shadows


def box(x, r):
    """Mean over a (2r+1) square window."""
    p = np.pad(x, r, mode='edge').astype(np.float64)
    c = np.pad(p.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    n = 2 * r + 1
    return ((c[n:, n:] - c[:-n, n:] - c[n:, :-n] + c[:-n, :-n]) / (n * n)).astype(np.float32)

def img(b):
    return Image.fromarray((b * 255).astype(np.uint8)).copy()

def arr(i):
    return np.asarray(i) > 127

def dilate(b, k):
    return arr(img(b).filter(ImageFilter.MaxFilter(k)))

def erode(b, k):
    return arr(img(b).filter(ImageFilter.MinFilter(k)))

def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)

def blur(x, radius):
    """Gaussian blur of a 0..255 float picture."""
    return np.asarray(Image.fromarray(np.clip(x, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius))).astype(np.float32)


rgb = np.asarray(Image.open(SRC).convert('RGB')).astype(np.float32)
H, W = rgb.shape[:2]
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
bright = rgb.max(axis=2)
P = Image.fromarray(bright.astype(np.uint8))
med = np.asarray(P.filter(ImageFilter.MedianFilter(3))).astype(np.float32)
# "opened": bright specks smaller than 5 px (the stars) removed
opened = np.asarray(P.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(5))).astype(np.float32)

# ---- 1. The hull's outline ---------------------------------------------------------------------
# A pixel belongs to the ship if it is brighter than a cut-off. The cut-off rises next to bright
# metal, so a bright edge is cut tightly and its faint halo is left out, and it is higher on the lit
# upper side than on the dark underside.
near = np.asarray(Image.fromarray(opened.astype(np.uint8)).filter(ImageFilter.MaxFilter(13))).astype(np.float32)
above = yy < NOSE[1] + (xx - NOSE[0]) * (TAIL[1] - NOSE[1]) / (TAIL[0] - NOSE[0])
cut = np.maximum(np.where(above, 26.0, 8.0), 0.22 * near)
is_bright = med > cut
# Around the engines a smooth blue haze is as bright as the dark metal, so there the ship is told
# apart by its detail: metal has edges and panels, haze has none.
mean = box(opened, 4)
detail = np.sqrt(np.maximum(box(opened * opened, 4) - mean * mean, 0))
has_detail = erode(dilate((detail > 2.2) | (opened > 30), 7), 7)
mask = is_bright & (has_detail | (xx < HAZE_FROM))
for x0, y0, x1, y1 in ANTENNAS:      # the aerials are too thin for the filters above
    mask[y0:y1, x0:x1] |= bright[y0:y1, x0:x1] > 34
mask = erode(dilate(mask, 5), 5)     # seal hairline notches
# Keep the one piece that contains the hull, then fill every hole inside it
m = img(mask); ImageDraw.floodfill(m, SEED, 128); piece = np.asarray(m) == 128
m = img(np.pad(piece, 1)); ImageDraw.floodfill(m, (0, 0), 128)
hull = ~((np.asarray(m) == 128)[1:-1, 1:-1])
# Smooth the ragged outline the dark underside leaves, then put the thin aerials back
smooth = arr(img(hull).filter(ImageFilter.MedianFilter(7)))
for x0, y0, x1, y1 in ANTENNAS:
    smooth[y0:y1, x0:x1] |= hull[y0:y1, x0:x1]
hull = smooth

# ---- 2. Where the hull ends and the exhaust begins ----------------------------------------------
rear = np.interp(np.arange(H), [p[0] for p in REAR], [p[1] for p in REAR]).astype(np.float32)[:, None].repeat(W, 1)
for cx, cy, rx, ry in NOZZLES:
    t = np.clip(1.0 - ((yy - cy) / ry) ** 2, 0.0, None)
    rear = np.maximum(rear, np.where(np.abs(yy - cy) <= ry, cx + rx * np.sqrt(t), 0))
solid = hull * (1.0 - smoothstep(rear - 6.0, rear + 10.0, xx))

# ---- 3. Engine glow and exhaust: see-through, as bright as it is in the picture ------------------
# Stars showing through the glow are capped to the brightness of the glow around them.
calm = np.minimum(1.0, (blur(opened, 2.0) * 1.3 + 4.0) / np.maximum(bright, 1.0))
zone = smoothstep(HAZE_FROM + 70.0, HAZE_FROM + 220.0, xx) * (1.0 - smoothstep(PLUME_END[0], PLUME_END[1], xx))
zone *= smoothstep(GLOW_BAND[0], GLOW_BAND[1], yy) * (1.0 - smoothstep(GLOW_BAND[2], GLOW_BAND[3], yy))
glow_rgb = np.clip(rgb * calm[..., None] - GLOW_FLOOR, 0.0, None) * zone[..., None]
glow_a = np.clip(glow_rgb.max(axis=2) / 255.0, 0.0, 1.0) ** 0.9

# ---- 4. Put the two together (colours kept multiplied by alpha until the very end) --------------
# The hull is very dark in the picture; lifting its shadows keeps it readable at a small size
lifted = 255.0 * (rgb / 255.0) ** HULL_GAMMA
pm = lifted * solid[..., None] + glow_rgb * (1.0 - solid)[..., None]
alpha = solid + (1.0 - solid) * glow_a

# ---- 5. Level the ship, crop, shrink, save ------------------------------------------------------
def turn(ch):
    return np.asarray(Image.fromarray(ch.astype(np.float32), 'F').rotate(TILT, resample=Image.BICUBIC, expand=True)).astype(np.float32)

chans = [turn(pm[..., i]) for i in range(3)] + [turn(alpha * 255.0)]
solid_t = turn(solid * 255.0)
a_t = chans[3]
ys, xs = np.where(a_t > 2.0)
x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
pad = 6
x0, y0, x1, y1 = max(0, x0 - pad), max(0, y0 - pad), min(a_t.shape[1], x1 + pad), min(a_t.shape[0], y1 + pad)
chans = [c[y0:y1, x0:x1] for c in chans]
solid_t = solid_t[y0:y1, x0:x1]
ch, cw = chans[0].shape
out_h = round(ch * OUT_W / cw)
small = [np.asarray(Image.fromarray(c, 'F').resize((OUT_W, out_h), Image.LANCZOS)).astype(np.float32) for c in chans]
a = np.clip(small[3], 0, 255)
un = [np.clip(c / np.maximum(a / 255.0, 1e-3), 0, 255) for c in small[:3]]
rgba = np.dstack(un + [a]).astype(np.uint8)
rgba[a < 1.0] = 0
Image.fromarray(rgba, 'RGBA').save(OUT, 'WEBP', quality=90, method=6)

# Geometry of the finished picture, for the page's styles
ss = np.asarray(Image.fromarray(solid_t, 'F').resize((OUT_W, out_h), Image.LANCZOS))
hy, hx = np.where(ss > 128)
print(f'saved {OUT}: {OUT_W} x {out_h}')
print(f'hull spans x {hx.min()}..{hx.max()} ({(hx.max() - hx.min()) / OUT_W:.3f} of the width), y {hy.min()}..{hy.max()}')
print(f'nose at y = {hy[hx == hx.min()].mean() / out_h:.3f} of the height')
def place(x, y):
    """Where a point of the original picture lands in the finished one, as fractions of its width and height."""
    t = np.radians(TILT)
    dx, dy = x - W / 2.0, y - H / 2.0
    rx, ry = dx * np.cos(t) + dy * np.sin(t), -dx * np.sin(t) + dy * np.cos(t)
    return ((rx + a_t.shape[1] / 2.0 - x0) / cw, (ry + a_t.shape[0] / 2.0 - y0) / ch)

print('nose at (%.3f, %.3f)' % place(*NOSE))
for cx, cy, rx_, ry_ in NOZZLES + [(1352, 625, 30, 50)]:   # the fourth engine sits in the middle, set back
    print('nozzle at (%.3f, %.3f), ring height %.3f' % (*place(cx, cy), 2 * ry_ / ch))
if DEBUG:
    np.save(DEBUG + '/hull.npy', hull)
    Image.fromarray((np.clip(alpha, 0, 1) * 255).astype(np.uint8)).save(DEBUG + '/alpha.png')
    Image.fromarray(rgba, 'RGBA').save(DEBUG + '/ship.png')
