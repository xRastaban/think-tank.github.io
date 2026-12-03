#!/usr/bin/env python3
"""Make the three pictures that go with the Hyperstition article, from the two pictures Alison made for it.

    python3 scripts/make-hyperstition-pictures.py card-picture.jpg cover-picture.jpg public/images

The first picture is the finished featured card: a golden bee over a glowing lotus, with the article's
title, summary and date written on it inside a gold frame. The second is the article's own picture: people
walking a glowing path toward a golden city. The script writes, into the folder named last:

    hyperstition-card.webp      the card, cut just outside its gold frame (the home page shows it on
                                wide screens, where it is the link to the article)
    hyperstition-card-art.webp  the bee and the lotus on their own, without the words or the frame (the
                                home page shows it on phones, with the words as real text beside it)
    hyperstition.jpg            the article's picture, made smaller (shown at the top of the article;
                                link previews are cut from it when the site is built)

The numbers below were measured on these two pictures (1792 x 1008 and 1712 x 1152). Another picture
needs its own.
"""
import sys
import numpy as np
from PIL import Image, ImageFilter

CARD, COVER, OUT = sys.argv[1], sys.argv[2], sys.argv[3].rstrip('/')

FRAME = (24, 22, 1767, 982)        # the card's outer gold line: left, top, right, bottom
MARGIN = 9                         # width of the dark border kept outside that line
ART = (886, 125, 1746, 960)        # the bee and the lotus, clear of the frame and of nearly all the words
WORDS = [(880, 600, 962, 735)]     # what is left of the words inside that box: the end of "Shape"
ORNAMENTS = [(1600, 866, 1746, 960), (1690, 125, 1746, 240)]   # the frame's corner flourishes inside it
COVER_WIDTH = 1440                 # width of the article's picture on the site


def fill(a, mask, rounds=500):
    """Replace the masked pixels with a smooth surface stretched between the pixels around them."""
    out = a.copy()
    out[mask] = a[~mask].mean(axis=0)
    for _ in range(rounds):
        p = np.pad(out, ((1, 1), (1, 1), (0, 0)), mode='edge')
        out[mask] = ((p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / 4)[mask]
    return out


card = Image.open(CARD).convert('RGB')
a = np.asarray(card).astype(np.float32)

# 1. The whole card
l, t, r, b = FRAME
whole = card.crop((l - MARGIN, t - MARGIN, r + MARGIN + 1, b + MARGIN + 1))
whole.save(f'{OUT}/hyperstition-card.webp', 'WEBP', quality=88, method=6)
print('hyperstition-card.webp', whole.size)

# 2. The bee and the lotus. Letters are picked out by their brightness and the frame's flourishes by
#    their gold colour; both are then painted over with the dark sky around them.
lum = a.mean(axis=2)
warm = (a[..., 0] > 55) & (a[..., 0] - a[..., 2] > 4)
mask = np.zeros(lum.shape, bool)
for x0, y0, x1, y1 in WORDS:
    mask[y0:y1, x0:x1] = lum[y0:y1, x0:x1] > 62
for x0, y0, x1, y1 in ORNAMENTS:
    mask[y0:y1, x0:x1] |= warm[y0:y1, x0:x1]
mask = np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(9))) > 127
x0, y0, x1, y1 = ART
pad = 40
piece, m = a[y0 - pad:y1 + pad, x0 - pad:x1 + pad], mask[y0 - pad:y1 + pad, x0 - pad:x1 + pad]
done = fill(piece, m)
# A little grain, so that the painted patches are not smoother than the picture around them
grain = np.random.default_rng(5).normal(0, 3.2, piece.shape[:2]).astype(np.float32)
g = np.pad(grain, 1, mode='edge')
grain = (g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:] + 2 * grain) / 6 * 1.9
done[m] += grain[m][:, None] * np.array([1.0, 0.75, 1.3], np.float32)
art = Image.fromarray(np.clip(done[pad:-pad, pad:-pad], 0, 255).astype(np.uint8))
art.save(f'{OUT}/hyperstition-card-art.webp', 'WEBP', quality=84, method=6)
print('hyperstition-card-art.webp', art.size)

# 3. The article's picture
cover = Image.open(COVER).convert('RGB')
cover = cover.resize((COVER_WIDTH, round(cover.height * COVER_WIDTH / cover.width)), Image.LANCZOS)
cover.save(f'{OUT}/hyperstition.jpg', 'JPEG', quality=84, optimize=True, progressive=True)
print('hyperstition.jpg', cover.size)
