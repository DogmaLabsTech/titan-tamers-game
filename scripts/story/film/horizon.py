# Takes the hard line out of the island shot: where sea meets sky the two melt into one another in a soft haze.
from place import WORK
import math, numpy as np
import os

if not os.path.exists(WORK + 'snd/view3.npy') or __name__ == '__main__':
    import bpy
    from mathutils import Vector, Quaternion


def smooth(a, b, x):
    t = min(max((x - a) / (b - a), 0), 1)
    return t * t * (3 - 2 * t)


def ease(a, b, x):
    t = min(max((x - a) / (b - a), 0), 1)
    return t * t * t * (t * (6 * t - 15) + 10)


lerp = lambda a, b, t: a + (b - a) * t


def view(f):  # the camera of shot 3, as in shot3.py
    t = f / 24
    u = ease(-0.35, 4.6, t)
    ang = lerp(-0.34, 0.05, u)
    D = lerp(150, 425, u)
    sh = math.exp(-t / 0.4) * 1.4
    loc = Vector((D * math.sin(ang) + sh * math.sin(f * 2.9), -D * math.cos(ang), lerp(118, 232, u) + sh * math.cos(f * 3.7)))
    tgt = Vector((0, lerp(10, 26, u), lerp(98, 60, u) + 36 * math.sin(math.pi * min(max((t - 0.2) / 1.95, 0), 1)) ** 2))
    return (tgt - loc).to_track_quat('-Z', 'Y') @ Quaternion((0, 0, 1), lerp(-0.05, 0, u))


def soften(a, f):
    h, w = a.shape[:2]
    R = np.load(WORK + 'snd/view3.npy')[f]
    k = 18 / 26
    x = np.linspace(-1, 1, w) * (1 - 1 / w) * k
    y = np.linspace(1, -1, h) * (1 - 1 / h) * k * h / w
    dz = R[2, 0] * x[None, :] + R[2, 1] * y[:, None] - R[2, 2]
    n = np.sqrt(x[None, :] ** 2 + y[:, None] ** 2 + 1)
    el = np.degrees(np.arcsin(dz / n))
    if el.max() < -1.2:
        return a
    out = a.copy()
    px = (el[0] - el[-1]) / (h - 1)  # degrees a row, by column
    top = np.clip((np.abs(el - 0.75)).argmin(0), 0, h - 1)
    bot = np.clip((np.abs(el + 0.75)).argmin(0), 0, h - 1)
    c = np.arange(w)
    from scipy.ndimage import gaussian_filter1d

    A = np.stack([gaussian_filter1d(a[top, c, i], 14) for i in range(3)], 1)
    B = np.stack([gaussian_filter1d(a[bot, c, i], 14) for i in range(3)], 1)
    vis = el[0] > 0.2
    A = np.where((el[0] > 0.6)[:, None], A, B * 1.0)
    A = np.where(np.isfinite(A), A, B)
    q = np.clip((el + 0.75) / 1.5, 0, 1)[..., None]
    band = np.where(np.abs(el) < 0.75, 1, 0)[..., None]
    edge = np.clip((0.75 - np.abs(el)) / 0.25, 0, 1)[..., None]
    line = B[None] * (1 - q) + A[None] * q
    bright = np.clip((a.max(-1, keepdims=True) - 0.5) / 0.5, 0, 1)
    m = edge * (1 - bright)
    out = out * (1 - m) + line * m
    hz = np.array([0.052, 0.150, 0.270])
    g = (0.62 * np.exp(-((np.minimum(el, 0) / 3.2) ** 2)) * (el <= 0) + 0.62 * np.exp(-((np.maximum(el, 0) / 5.0) ** 2)) * (el > 0))[
        ..., None
    ] * (1 - bright)
    return out * (1 - g) + hz * g


if __name__ == '__main__':
    np.save(WORK + 'snd/view3.npy', np.array([np.array(view(f).to_matrix()) for f in range(121)]))
    from post import load, grade
    from PIL import Image

    for f in (45, 75, 95, 113):
        Image.fromarray(grade(soften(load(WORK + 'frames/shot3/%04d.exr' % f), f), exposure=1.02, bloom=0.5)).resize((960, 540)).save(
            WORK + 'out/hz%d.png' % f
        )
