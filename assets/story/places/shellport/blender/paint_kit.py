"""The brushes Shellport's painters share (build_paint.py, build_textures.py): soft noise that
tiles, wood grain, boards and painted rock, all in numpy. Imported in headless Blender (its Python has numpy)."""

import numpy as np


def soft_noise(rng: np.random.Generator, h: int, w: int, along: float, across: float) -> np.ndarray:
    """Soft noise (about -1 to 1) that tiles both ways, its blots `along` px long (x) and `across` px high."""
    wave = np.fft.rfft2(rng.standard_normal((h, w)))
    fy = np.fft.fftfreq(h)[:, None] * across
    fx = np.fft.rfftfreq(w)[None, :] * along
    out = np.fft.irfft2(wave * np.exp(-2.0 * (fy * fy + fx * fx)), s=(h, w))
    return np.clip(out / (out.std() * 2.2), -1.0, 1.0)


def eased(low: float, high: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - low) / (high - low), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def tinted(value: np.ndarray, warm: np.ndarray) -> np.ndarray:
    """Grey `value` as RGB, its dark parts a little warmer and its light ones a little cooler by `warm`."""
    return np.stack([value * (1.0 + 0.05 * warm), value, value * (1.0 - 0.07 * warm)], axis=-1)


def brushed(rng, h: int, w: int) -> np.ndarray:
    v = 0.9 + 0.045 * soft_noise(rng, h, w, 90, 30) + 0.03 * soft_noise(rng, h, w, 26, 7) + 0.015 * soft_noise(rng, h, w, 5, 3)
    return tinted(v, soft_noise(rng, h, w, 120, 60))


def grain(rng, h: int, w: int, deep: float = 1.0) -> np.ndarray:
    """Wood grain along x: long strokes that wander, a few dark lines, now and then a knot."""
    y = np.arange(h)[:, None].astype(float)
    x = np.arange(w)[None, :].astype(float)
    bend = 5.0 * soft_noise(rng, h, w, 170, 40)
    for _ in range(max(w * h // 42000, 2)):
        kx, ky, size = rng.uniform(0, w), rng.uniform(0.2, 0.8) * h, rng.uniform(4, 7)
        dx = (x - kx + w / 2) % w - w / 2
        bend += np.sign(y - ky) * size * 1.6 * np.exp(-(dx / (size * 3.2)) ** 2) * np.exp(-np.abs(y - ky) / (size * 2.0))
    rows = soft_noise(rng, h, w, 900, 2.6)
    yy = np.clip(np.round(y - bend), 0, h - 1).astype(int)
    lines = np.take_along_axis(rows, yy, axis=0)
    dark = eased(0.45, 0.95, -lines)
    v = 0.88 + 0.06 * lines * deep - 0.17 * dark * deep + 0.05 * soft_noise(rng, h, w, 120, 18) + 0.02 * soft_noise(rng, h, w, 40, 2)
    return tinted(v, 0.6 * soft_noise(rng, h, w, 200, 30) + 0.7 * dark)


def boards(rng, h: int, w: int) -> np.ndarray:
    """Two boards, one over the other: grain, a light worn upper edge, a dark lower one."""
    each = h // 2
    out = []
    for _ in range(2):
        b = grain(rng, each, w)
        y = np.arange(each)[:, None].astype(float)
        chip = 1.6 * soft_noise(rng, each, w, 22, 200) + 1.0 * soft_noise(rng, each, w, 7, 200)
        light = np.exp(-(((y - 6.0 - chip) / 2.6) ** 2))
        low = eased(each - 9.0, each - 2.0, y + chip * 0.8)
        top = 1.0 - eased(1.0, 4.0, y + chip * 0.5)
        b = b + 0.13 * light[..., None]
        out.append(b * (1.0 - 0.42 * low - 0.34 * top)[..., None])
    return np.concatenate(out)


def stone(rng, h: int, w: int) -> np.ndarray:
    """Painted rock: broad planes of light and dark brushwork meeting in soft edges, a few cracks, grain."""
    count = w * h // 2600
    px, py = rng.uniform(0, w, count), rng.uniform(0, h, count)
    tone = rng.uniform(-1, 1, count)
    lean = rng.uniform(-1, 1, (count, 2))
    y, x = np.mgrid[0:h, 0:w].astype(float)
    x += 9.0 * soft_noise(rng, h, w, 34, 34)
    y += 9.0 * soft_noise(rng, h, w, 34, 34)
    near = np.full((h, w), 1e9)
    second = np.full((h, w), 1e9)
    v = np.zeros((h, w))
    for k in range(count):
        dx = (x - px[k] + w / 2) % w - w / 2
        dy = ((y - py[k] + h / 2) % h - h / 2) * 1.35
        d = np.hypot(dx, dy)
        first = d < near
        second = np.where(first, near, np.minimum(second, d))
        v = np.where(first, tone[k] + 0.022 * (dx * lean[k, 0] + dy * lean[k, 1]), v)
        near = np.where(first, d, near)
    edge = second - near
    crack = np.exp(-((edge / 3.4) ** 2)) * eased(-0.1, 0.5, soft_noise(rng, h, w, 60, 60))
    lip = np.exp(-(((edge - 6.0) / 3.0) ** 2))
    out = 0.86 + 0.075 * np.clip(v, -1.5, 1.5) - 0.13 * crack + 0.05 * lip + 0.05 * soft_noise(rng, h, w, 18, 9) + 0.025 * soft_noise(rng, h, w, 4, 4)
    return tinted(out, 0.9 * soft_noise(rng, h, w, 70, 50) + 0.5 * crack)
