"""Sculpting for the townsfolk (build_folk.py): solid shapes as distance fields, blended softly into each other like
clay, all in numpy. A field is a function of points (N, 3) that gives each point's distance to the surface (negative
inside). Metres; x the person's right, y forward, z up.
"""

import numpy as np


def vec(*xs) -> np.ndarray:
    return np.array(xs, dtype=float)


def length(v: np.ndarray) -> np.ndarray:
    return np.sqrt(np.maximum((v * v).sum(-1), 1e-18))


def unit(v: np.ndarray) -> np.ndarray:
    return v / length(v)[..., None]


def ease(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def ellipsoid(p, centre, radii, turn=None) -> np.ndarray:
    q = p - np.asarray(centre)
    if turn is not None:
        q = q @ np.asarray(turn)
    r = np.asarray(radii, dtype=float)
    a, b = length(q / r), length(q / (r * r))
    return a * (a - 1.0) / np.maximum(b, 1e-9)


def capsule(p, a, b, ra: float, rb: float) -> np.ndarray:
    """A round stick from a to b, its radius going from ra to rb."""
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    ab = b - a
    t = np.clip(((p - a) @ ab) / (ab @ ab), 0.0, 1.0)
    return length(p - a - t[:, None] * ab) - (ra + (rb - ra) * t)


def chain(p, points, radii, k: float = 0.004) -> np.ndarray:
    out = None
    for (a, b), (ra, rb) in zip(zip(points, points[1:]), zip(radii, radii[1:])):
        d = capsule(p, a, b, ra, rb)
        out = d if out is None else join(out, d, k)
    return out


def join(a, b, k: float) -> np.ndarray:
    """The two shapes together, melted into each other over about k metres."""
    h = np.maximum(k - np.abs(a - b), 0.0) / k
    return np.minimum(a, b) - h * h * h * k / 6.0


def cut(a, b, k: float) -> np.ndarray:
    """a without b, the edge rounded over k."""
    return -join(-a, b, k)


def bump(p, centre, widths) -> np.ndarray:
    """A soft hill, 1 in its middle."""
    q = (p - np.asarray(centre)) / np.asarray(widths, dtype=float)
    return np.exp(-(q * q).sum(-1))


def turned(axis: str, degrees: float) -> np.ndarray:
    a = np.radians(degrees)
    c, s = np.cos(a), np.sin(a)
    return {"x": np.array([[1, 0, 0], [0, c, -s], [0, s, c]]), "y": np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]),
            "z": np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])}[axis]


def gradient(field, p, h: float = 0.0006) -> np.ndarray:
    out = np.empty_like(p)
    for i in range(3):
        step = np.zeros(3)
        step[i] = h
        out[:, i] = field(p + step) - field(p - step)
    return unit(out)


def march(field, start, way, most: float, steps: int = 90) -> np.ndarray:
    """Walks from `start` (outside) along `way` until the surface; points that miss it end `most` metres on."""
    t = np.zeros(len(start))
    for _ in range(steps):
        d = field(start + way * t[:, None])
        t = np.minimum(t + np.clip(d * 0.85, -0.01, 0.05), most)
        if np.abs(d[t < most]).max(initial=0.0) < 2e-5:
            break
    return start + way * t[:, None]


def solid(field, low, high, cell: float) -> tuple:
    """The surface of `field` in the box low..high as (points, triangles, normals), by marching cubes."""
    from skimage.measure import marching_cubes
    low, high = np.asarray(low, dtype=float), np.asarray(high, dtype=float)
    n = np.ceil((high - low) / cell).astype(int) + 1
    axes = [low[i] + cell * np.arange(n[i]) for i in range(3)]
    grid = np.stack(np.meshgrid(*axes, indexing="ij"), -1).reshape(-1, 3)
    values = np.concatenate([field(part) for part in np.array_split(grid, max(1, len(grid) // 400000))]).reshape(n)
    points, faces, _, _ = marching_cubes(values, 0.0, spacing=(cell,) * 3)
    points = points + low
    normals = gradient(field, points)
    a, b, c = (points[faces[:, i]] for i in range(3))
    if (np.cross(b - a, c - a) * normals[faces[:, 0]]).sum() < 0.0:
        faces = faces[:, ::-1]
    return points, faces.copy(), normals
