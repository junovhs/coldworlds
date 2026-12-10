"""Draw the site's hand-inked marks (underlines, the step arrow) by stamping a real ink-brush
tip along a path, the way a drawing app does. Output is an alpha mask (white + alpha, WebP);
CSS supplies the color.

The brush tip is the owner's licensed Procreate brush (Tiptop "Master Ink"), read from their
Dropbox at build-art time and never copied into the repo: only the marks drawn with it are.

  .ishoo/venv-pipe01/bin/python site/art/ink_strokes.py   (needs numpy + Pillow)
"""
import math
import random
import zipfile
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image

BRUSHSET = Path.home() / "Dropbox/Tiptop Brushes/Vault/01_Inking_and_Comics/Master_Ink/Master_Ink.brushset"
TIP = "9DE61B28-9BE9-4561-A1A7-4EAE0DC01E11/Shape.png"   # dry, ragged ink blob
OUT = Path(__file__).resolve().parent.parent / "src" / "assets" / "ink"


def load_tip():
    with zipfile.ZipFile(BRUSHSET) as z:
        return Image.open(BytesIO(z.read(TIP))).convert("L")


def bezier(p0, p1, p2, p3, n):
    for i in range(n + 1):
        t = i / n
        a, b, c, d = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t ** 2, t ** 3
        yield (a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1])


def stroke(tip, size, W, H, curves, width, seed, spacing=0.09, taper=0.18):
    """Stamp the tip along a chain of cubic curves. Width tapers in and out like a pen stroke."""
    rnd = random.Random(seed)
    canvas = np.zeros((H, W), dtype=np.float32)
    pts = [p for c in curves for p in bezier(*c, 400)]
    lens = [0.0]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        lens.append(lens[-1] + math.hypot(x1 - x0, y1 - y0))
    total, step, s, i = lens[-1], width * spacing, 0.0, 0
    while s <= total:
        while lens[i + 1] < s:
            i += 1
        t = (s - lens[i]) / max(lens[i + 1] - lens[i], 1e-6)
        x = pts[i][0] + t * (pts[i + 1][0] - pts[i][0])
        y = pts[i][1] + t * (pts[i + 1][1] - pts[i][1])
        u = s / total
        w = width * min(1.0, 0.35 + 0.65 * min(u, 1 - u) / taper) * rnd.uniform(0.92, 1.06)
        ang = math.degrees(math.atan2(pts[i + 1][1] - pts[i][1], pts[i + 1][0] - pts[i][0]))
        stamp = tip.resize((max(2, int(w)), max(2, int(w))), Image.LANCZOS).rotate(-ang + rnd.uniform(-8, 8), resample=Image.BICUBIC)
        a = np.asarray(stamp, dtype=np.float32) / 255 * rnd.uniform(0.75, 0.95)
        h, ww = a.shape
        x0, y0 = int(x - ww / 2), int(y - h / 2)
        xs, ys = max(0, x0), max(0, y0)
        xe, ye = min(W, x0 + ww), min(H, y0 + h)
        if xe > xs and ye > ys:
            region = canvas[ys:ye, xs:xe]
            add = a[ys - y0:ye - y0, xs - x0:xe - x0]
            canvas[ys:ye, xs:xe] = 1 - (1 - region) * (1 - add)   # ink builds up, like wet media
        s += step
    alpha = (np.clip(canvas * 1.25, 0, 1) * 255).astype(np.uint8)
    img = np.dstack([np.full_like(alpha, 255)] * 3 + [alpha])
    return Image.fromarray(img, "RGBA")


def save(img, name):
    img.save(OUT / f"{name}.webp", "WEBP", quality=85, alpha_quality=85)
    print(name, img.size, (OUT / f"{name}.webp").stat().st_size // 1024, "KB")


if __name__ == "__main__":
    tip = load_tip()
    # Underline: one confident swoosh that dips and lifts, drawn at 2x for sharp screens.
    W, H = 800, 64
    save(stroke(tip, 0, W, H, [((14, 40), (180, 24), (520, 50), (786, 22))], 36, 3), "underline-a")
    save(stroke(tip, 0, W, H, [((12, 26), (240, 46), (560, 18), (788, 34))], 32, 8), "underline-b")
