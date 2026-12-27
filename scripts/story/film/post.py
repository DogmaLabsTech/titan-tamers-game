# The film's finish: glow, grade, vignette, grain, to full HD. post.grade(linear HxWx3) -> uint8 1080p.
import numpy as np, OpenEXR
from scipy.ndimage import gaussian_filter, zoom
from PIL import Image


def load(p):
    with OpenEXR.File(p) as f:
        ch = f.channels()
        a = ch['RGBA'].pixels if 'RGBA' in ch else ch['RGB'].pixels if 'RGB' in ch else np.stack([ch[c].pixels for c in 'RGB'], -1)
    return np.asarray(a, np.float32)[..., :3].copy()


def resize(a, w, h, m=Image.LANCZOS):
    return np.stack([np.asarray(Image.fromarray(a[..., i]).resize((w, h), m)) for i in range(3)], -1)


def glow(a, thr=0.9, amt=0.5):
    h, w = a.shape[:2]
    lum = a.max(-1, keepdims=True)
    b = a * np.clip((lum - thr) / (lum + 1e-6), 0, 1)
    b = np.minimum(b, 40)
    out = np.zeros_like(a)
    for s, k in ((2, 1.0), (6, 0.7), (16, 0.55), (42, 0.4), (110, 0.28)):
        q = max(1, int(s / 3))
        sm = resize(b, max(1, w // q), max(1, h // q), Image.BOX) if q > 1 else b
        sm = gaussian_filter(sm, (s / q, s / q, 0))
        out += k * (resize(sm, w, h, Image.BILINEAR) if q > 1 else sm)
    return a + amt * out / 2.9


def aces(x):
    M = np.array([[0.59719, 0.35458, 0.04823], [0.07600, 0.90834, 0.01566], [0.02840, 0.13383, 0.83777]])
    N = np.array([[1.60475, -0.53108, -0.07367], [-0.10208, 1.10813, -0.00605], [-0.00327, -0.07276, 1.07602]])
    v = x @ M.T
    v = (v * (v + 0.0245786) - 0.000090537) / (v * (0.983729 * v + 0.4329510) + 0.238081)
    return np.clip(v @ N.T, 0, 1)


def grade(
    a,
    exposure=1.0,
    bloom=0.5,
    thr=0.9,
    vig=0.35,
    lift=(0.0012, 0.0018, 0.005),
    sat=1.18,
    grain=0.006,
    seed=0,
    fade=0.0,
    white=0.0,
    size=(1920, 1080),
):
    a = np.clip(np.nan_to_num(a), 0, 200)
    a = resize(a, *size)
    a = np.maximum(a, 0)
    a = glow(a, thr, bloom) * exposure + np.array(lift)
    H, W = a.shape[:2]
    y, x = np.mgrid[-1 : 1 : H * 1j, -1 : 1 : W * 1j]
    a = a * (1 - vig * np.clip(x * x * 0.75 + y * y * 0.6 - 0.15, 0, 1))[..., None]
    c = aces(a)
    l = (c @ [0.2126, 0.7152, 0.0722])[..., None]
    c = np.clip(l + (c - l) * sat, 0, 1)
    c = np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)
    g = np.random.default_rng(seed).normal(0, 1, (H, W))
    c = c + (gaussian_filter(g, 0.7) * 1.8 * grain)[..., None] * (1 - 0.6 * l)
    c = c * (1 - fade)
    c = c + (1 - c) * white
    return (np.clip(c, 0, 1) * 255 + 0.5).astype(np.uint8)


if __name__ == '__main__':
    import sys

    Image.fromarray(grade(load(sys.argv[1]))).save(sys.argv[2])
