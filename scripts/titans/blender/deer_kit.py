"""What Fizzfawn and Thundeer share, the flying deer of the storm: what they are made of, antlers of lightning, wings of feathers, clouds that
grow on them, their marks and their gait. Their builders are build_fizzfawn.py and build_thundeer.py; the parts come from part_kit.py."""

import math

import numpy as np

import part_kit as pk
import titan_kit as k

FUR, DARK, PALE, HOOF, BOLT, CLOUD, FEATHER, COVERT, PINK, NOSE = "fur", "dark", "pale", "hoof", "bolt", "cloud", "feather", "covert", "pink", "nose"
STUFFS = {
    FUR: pk.Stuff("#27388c", "#4a62c4", "#141c54", rough=0.55, soft=0.35, worn=0.10), DARK: pk.Stuff("#121a4c", "#2a387e", "#0a0e2c", rough=0.5, soft=0.3, worn=0.08),
    PALE: pk.Stuff("#b8c0ec", "#f0f2ff", "#7c86c4", rough=0.6, soft=0.4, worn=0.05), HOOF: pk.Stuff("#b06c02", "#e09a0c", "#6a3a02", rough=0.25, worn=0.08),
    BOLT: pk.Stuff("#f59e04", "#ffbe1c", "#e07a02", rough=0.4, glow="#e08a06", worn=0.04), CLOUD: pk.Stuff("#8d97dc", "#dfe4ff", "#4c549e", rough=0.9, soft=0.8, worn=0.06),
    FEATHER: pk.Stuff("#3550b4", "#5a78dc", "#243888", rough=0.45, soft=0.2, worn=0.08), COVERT: pk.Stuff("#1c2a74", "#3850ae", "#121c50", rough=0.45, soft=0.2, worn=0.08),
    PINK: pk.Stuff("#e0607e", "#f890a6", "#a83c5c", rough=0.6, soft=0.3, worn=0.05), NOSE: pk.Stuff("#0a0a1c", "#23233f", "#050510", rough=0.12, worn=0.0),
}
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.72, 0.26, 0.008), 0.5, 0.0, 0.0),
    "M_Pupil": ((0.010, 0.008, 0.016), 0.5, 0.0, 0.0),
    "M_Glint": ((1.0, 0.97, 0.88), 0.3, 0.0, 0.0),
    "M_Dark": ((0.010, 0.012, 0.045), 0.8, 0.0, 0.0),
}


def fork(shape: pk.Shape, start, way, long: float, thick: float, turns: int = 6, first: int = 1) -> list:
    """A bolt of lightning along `way`: straight pieces with sharp kinks. Returns where it kinks."""
    way = np.array(way, float) / np.linalg.norm(way)
    side = np.cross(way, (0, 1, 0))
    side /= np.linalg.norm(side)
    at = [np.array(start, float)]
    for i in range(turns):
        at.append(at[-1] + (way + side * (0.62 if (i + first) % 2 else -0.62)) * long / turns)
    for i in range(turns):
        shape.add(pk.rod(at[i], at[i + 1], thick * (1 - 0.8 * i / turns), thick * (1 - 0.8 * (i + 1) / turns)), BOLT, 0.004)
    return at


def bolt_paint(spot: pk.Spot, low: float, high: float) -> None:
    """Deep gold where it grows, pale at its points, all of it alight."""
    t = np.clip((spot.p[:, 2] - low) / (high - low), 0.0, 1.0)
    spot.lay("#f59a08", 0.8 * pk.step(0.45, 0.0, t), 0.4, "#d06a02")
    spot.lay("#ffe058", 0.75 * pk.step(0.40, 1.0, t), 0.4, "#f0a818")


def wing(s: int, arm: list, count: int, longs: tuple, half: float, thin: float) -> tuple:
    """(shape, [(base, tip) of each feather, None for what is no feather]) of one wing along `arm`: the long feathers fan from hanging back at its root to
    reaching out at its end, a row of short ones lies over their roots, front and back."""
    shape, ends, line = pk.Shape(), [], pk.curve([(x * s, y, z) for x, y, z in arm], 24)
    for n, share, stuff, fat in ((count, 1.0, FEATHER, 1.0), (count - 3, 0.52, COVERT, 2.1)):
        for i in range(n):
            t = i / (n - 1)
            at = line[int(round(t * (len(line) - 1)))]
            a = math.radians(-78 + 112 * t)
            way = np.array((s * (0.35 + 0.75 * t) * math.cos(0.6 * a), 0.62 * (1 - 0.5 * t), math.sin(a)))
            way /= np.linalg.norm(way)
            long = (longs[0] + (longs[1] - longs[0]) * t ** 0.8) * share
            tip = at + way * long + np.array((0, 0, -0.10 * long))
            shape.add(pk.blade(at, tip, np.cross(way, (0, 1, 0.25)), half * (1 - 0.2 * t) * (1.0 if share == 1.0 else 0.92), thin * fat, belly=0.62), stuff, 0.002)
            ends.append((at, tip))
    return shape, ends


def wing_paint(ends: list):
    """Feathers pale towards their points and gold at the very end, a quill down each, a dark line between two."""
    base, tip = np.array([e[0] for e in ends]), np.array([e[1] for e in ends])

    def paint(spot: pk.Spot) -> None:
        long_ = spot.of == FEATHER
        known = np.minimum(spot.solid, len(ends) - 1)
        way = tip[known] - base[known]
        far = np.linalg.norm(way, axis=1)
        q = spot.p - base[known]
        t = (q * way).sum(1) / far ** 2
        off = np.linalg.norm(q - t[:, None] * way, axis=1) / far
        feather = spot.solid < len(ends)
        spot.lay("#93a8f4", 0.75 * pk.step(0.35, 0.75, t) * long_ * feather)
        spot.lay("#6d86e6", 0.55 * pk.step(0.45, 1.0, t) * ~long_ * feather)
        spot.lay("#d88402", pk.step(0.735, 0.765, t) * long_ * feather, 0.3)
        spot.lay("#f6ae18", pk.step(0.80, 1.0, t) * long_ * feather, 0.3, "#3a2000")
        spot.lay("#16205e", 0.55 * pk.step(0.012, 0.004, off) * pk.step(0.95, 0.80, t) * feather)
        spot.lay("#0e1546", 0.8 * pk.step(0.0060, 0.0012, spot.near_other) * feather)
    return paint


def cloud(balls: list, seed: int, soft: float) -> pk.Shape:
    shape = pk.Shape()
    for x, y, z, r in balls:
        shape.add(pk.ball((x, y, z), r), CLOUD, soft)
    return shape


def cloud_paint(low: float, high: float, light: float = 0.0):
    """Storm grey-violet below, nearly white on top, folds dark; `light`: how much lightning flickers inside."""
    def paint(spot: pk.Spot) -> None:
        t = pk.step(low, high, spot.p[:, 2])
        spot.lay("#4a53a6", 0.65 * (1 - t))
        spot.lay("#eef1ff", 0.60 * t * pk.step(-0.2, 0.9, spot.n[:, 2]))
        if light:
            n = pk.NOISE(spot.p, 0.30, 2)
            spot.lay("#8fd0ff", light * pk.step(0.62, 0.74, n), None, "#2a78c8")
    return paint


def coat(spot: pk.Spot, knee: float, belly: tuple, half: float) -> None:
    """Dark lower legs, a pale belly and chest: `belly` (its top, its bottom), `half` how wide."""
    p, fur = spot.p, spot.of == FUR
    spot.lay("#141c52", 0.92 * pk.step(knee, knee * 0.60, p[:, 2]) * fur)
    under = pk.step(belly[0], belly[0] - 0.14, p[:, 2]) * pk.step(belly[1], belly[1] + 0.12, p[:, 2]) * pk.step(half, half * 0.45, np.abs(p[:, 0]))
    spot.lay("#d6dcfa", 0.95 * under * fur)


def pink_ear(at: tuple, half: tuple, turn):
    """Paints the hollow of an ear (the ball `at`, `half`, `turn` that was cut out of it) pink all the way."""
    def paint(spot: pk.Spot) -> None:
        q = (np.abs(spot.p) * (1, 0, 0) + spot.p * (0, 1, 1) - np.array(at)) @ turn / np.array(half)
        inside = pk.step(1.16, 1.02, np.linalg.norm(q, axis=1))
        spot.lay("#d8587a", inside)
        spot.lay("#f48aa4", inside * pk.step(1.0, 0.3, np.hypot(q[:, 0], q[:, 2])) * 0.8)
    return paint


# ---- moves ---------------------------------------------------------------------------------------
def trot() -> dict:
    """When each leg sets off: the front left with the hind right."""
    return {("upperarm.L", "forearm.L", "frontpaw.L"): 0.0, ("thigh.R", "shin.R", "hindpaw.R"): 0.04, ("upperarm.R", "forearm.R", "frontpaw.R"): 0.5, ("thigh.L", "shin.L", "hindpaw.L"): 0.54}


def wings(rot: dict, up: float, out: float = 0.0, back: float = 0.0) -> None:
    """Both wings beaten `up` (degrees, below 0 down) with their ends following `out` more, swept `back`."""
    for side, s in (("L", 1), ("R", -1)):
        rot[f"wing.{side}"] = (0, -up * s, -back * s)
        rot[f"wingtip.{side}"] = (0, -(up * 0.45 + out) * s, -back * 0.5 * s)
