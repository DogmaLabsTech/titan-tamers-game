# The dream's night sky as an equirect picture: stars, a milky band, a soft horizon. numpy only.
from place import WORK
import numpy as np, sys
from scipy.ndimage import gaussian_filter, zoom

rng = np.random.default_rng(7)
W, H = 6144, 3072


def fbm(seed, base, oct=6, gain=0.55):
    r = np.random.default_rng(seed)
    out = np.zeros((H, W))
    a = 1
    tot = 0
    for o in range(oct):
        n = (base * 2**o) // 2
        g = r.random((n + 1, 2 * n))
        g = np.concatenate([g, g[:, :4]], 1)
        z = zoom(g, (H / (n), W / (2 * n)), order=3 if o < 4 else 1)[:H, :W]
        if z.shape != (H, W):
            z = np.pad(z, ((0, H - z.shape[0]), (0, W - z.shape[1])), mode='wrap')
        out += a * z
        tot += a
        a *= gain
    return out / tot


v = np.linspace(1, -1, H)[:, None] * np.ones((1, W))
el = v * 90
lon = np.linspace(-180, 180, W)[None, :] * np.ones((H, 1))
up = np.clip(el / 90, 0, 1)
hor = np.array([0.030, 0.120, 0.270])
mid = np.array([0.010, 0.036, 0.135])
top = np.array([0.006, 0.014, 0.052])
t = np.clip(up / 0.35, 0, 1)[..., None]
t2 = np.clip((up - 0.3) / 0.6, 0, 1)[..., None]
img = hor * (1 - t) ** 1.6 + mid * (1 - (1 - t) ** 1.6)
img = img * (1 - t2) + top * t2
# milky band: a great circle tilted
d = np.radians
x = np.cos(d(el)) * np.sin(d(lon))
y = np.cos(d(el)) * np.cos(d(lon))
z = np.sin(d(el))
nrm = np.array([0.62, -0.25, 0.55])
nrm /= np.linalg.norm(nrm)
dist = x * nrm[0] + y * nrm[1] + z * nrm[2]
n1 = fbm(1, 4)
n2 = fbm(2, 8)
n3 = fbm(3, 6)
band = np.exp(-(((dist + (n1 - 0.5) * 0.25) / 0.17) ** 2))
core = np.exp(-(((dist + (n2 - 0.5) * 0.2) / 0.07) ** 2))
dust = np.clip((n2 - 0.47) * 6, 0, 1) * np.exp(-((dist / 0.09) ** 2))
mw = (band * np.clip((n1 - 0.25) * 2.2, 0, 1.5))[..., None] * np.array([0.040, 0.075, 0.190]) + (core * np.clip((n3 - 0.3) * 2.5, 0, 1.6))[
    ..., None
] * np.array([0.17, 0.11, 0.20])
mw *= (1 - 0.75 * dust)[..., None]
img += mw * np.clip(el / 12, 0, 1)[..., None]
# stars: many small, some big with colour
S = np.zeros((H, W, 3))


def put(n, lo, hi, sig, dens=None):
    layer = np.zeros((H, W, 3))
    k = 0
    while k < n:
        u = rng.random(n) * W
        s = rng.random(n) * 2 - 1
        e = np.degrees(np.arcsin(s))
        r = ((90 - e) / 180 * H).astype(int).clip(0, H - 1)
        c = u.astype(int) % W
        keep = (e > 1) & (rng.random(n) < (dens[r, c] if dens is not None else 1))
        r = r[keep]
        c = c[keep]
        m = min(len(r), n - k)
        r = r[:m]
        c = c[:m]
        b = lo + (hi - lo) * rng.random(m) ** 5
        tint = rng.random(m)[:, None]
        col = np.array([1, 0.82, 0.62]) * tint + np.array([0.68, 0.84, 1]) * (1 - tint)
        np.add.at(layer, (r, c), col * b[:, None])
        k += m
    return np.stack([gaussian_filter(layer[..., i], sig, mode='wrap') for i in range(3)], -1) * (2 * np.pi * sig**2)


S += put(26000, 0.05, 0.5, 0.75, np.clip(0.25 + band * 0.9, 0, 1))
S += put(1500, 0.4, 2.2, 1.05)
big = put(150, 2.5, 8, 1.5)
S += big + np.stack([gaussian_filter(big[..., i], 10, mode='wrap') for i in range(3)], -1) * 0.35
img += S * np.clip(el / 10, 0, 1)[..., None]
img[el < 0] = np.array([0.02, 0.05, 0.10])
import bpy

im = bpy.data.images.new('sky', W, H, float_buffer=True)
a = np.ones((H, W, 4), np.float32)
a[..., :3] = img[::-1]
im.pixels.foreach_set(a.ravel())
im.filepath_raw = WORK + 'sky.exr'
im.file_format = 'OPEN_EXR'
im.save()
from PIL import Image

Image.fromarray((np.clip(img / (img + 0.35) * 1.6, 0, 1) ** (1 / 2.2) * 255).astype('uint8')).resize((1536, 768)).save(WORK + 'out/sky.png')
