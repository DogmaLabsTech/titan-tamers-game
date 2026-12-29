"""What Chugbug and Boilhorn share, beetles that run like steam trains: what they are made of, their chimney and its steam, their
six legs and how those walk. Their builders are build_chugbug.py and build_boilhorn.py; the parts come from part_kit.py."""

import math

import numpy as np

import part_kit as pk
import titan_kit as k

IRON, STEEL, RED, INSIDE, GOLD, YELLOW, BRASS, FIRE, STEAM, CHEEK, DARK, BONE = (
    "iron", "steel", "red", "inside", "gold", "yellow", "brass", "fire", "steam", "cheek", "dark", "bone")
STUFFS = {
    IRON: pk.Stuff("#171a28", "#363f60", "#0a0b12", rough=0.28), STEEL: pk.Stuff("#262b3e", "#4c587e", "#10121c", rough=0.30),
    RED: pk.Stuff("#7c0509", "#960c0c", "#3c030d", rough=0.34, worn=0.10), INSIDE: pk.Stuff("#7a1008", "#a02410", "#4a0808", rough=0.6, glow="#3a0a02"),
    YELLOW: pk.Stuff("#d98a02", "#fcb814", "#8e4a04", rough=0.22, worn=0.08), BRASS: pk.Stuff("#965006", "#d4861c", "#4e2606", rough=0.18, worn=0.14),
    GOLD: pk.Stuff("#b06806", "#eca422", "#643404", rough=0.16, worn=0.12), FIRE: pk.Stuff("#ff7a10", "#ffb52e", "#ff4a08", rough=0.7, glow="#ff6a10"),
    STEAM: pk.Stuff("#cdd3e8", "#f6f8ff", "#8f9ac4", rough=0.9, soft=0.8, worn=0.05), CHEEK: pk.Stuff("#f0452c", "#ff7050", "#c02a20", rough=0.4),
    DARK: pk.Stuff("#1a0d12", "#1a0d12", "#1a0d12", rough=0.8), BONE: pk.Stuff("#d8b880", "#f6e2b4", "#94703f", rough=0.3, worn=0.08),
}


def chimney(shape: pk.Shape, line: list, lip: float) -> np.ndarray:
    """A funnel along (x, y, z, radius) points, open at the top; returns where its mouth is."""
    q = pk.curve(line, 26)
    for a, b in zip(q, q[1:]):
        shape.add(pk.rod(a[:3], b[:3], a[3], b[3]), IRON, 0.02)
    top = q[-1][:3]
    shape.cut(pk.box(top + (0, 0, 0.5), (0.5, 0.5, 0.5)), FIRE, 0.004)
    shape.cut(pk.drum(top + (0, 0, 0.02), (0, 0, 1), lip * 0.74, lip * 0.9), FIRE, 0.004)
    shape.add(pk.ring(top, (0, 0, 1), lip, lip * 0.17), GOLD, 0.004)
    return top


def band(shape: pk.Shape, line: np.ndarray, i: int, thick: float) -> None:
    """A gold ring round a funnel at point `i` of its curve."""
    shape.add(pk.ring(line[i][:3], line[i + 1][:3] - line[i - 1][:3], line[i][3] * 1.0, thick), GOLD, 0.004)


def puff(at, r: float, seed: int) -> pk.Shape:
    """One ball of steam: a heart with round smaller balls all over it."""
    rng = np.random.default_rng(seed)
    out = pk.Shape().add(pk.ball(at, r * 0.92), STEAM, r * 0.15)
    for i in range(14):
        a, z = i * 2.39996 + rng.uniform(-0.2, 0.2), 1 - 2 * (i + 0.5) / 14
        way = np.array([math.cos(a) * math.sqrt(1 - z * z), math.sin(a) * math.sqrt(1 - z * z), z])
        out.add(pk.ball(np.array(at) + way * r * 0.66, r * rng.uniform(0.46, 0.60)), STEAM, r * 0.10)
    return out


def steam_paint(spot: pk.Spot) -> None:
    """Lilac in the folds between its balls."""
    fold = pk.step(0.030, 0.004, spot.gap)
    spot.lay("#7f8cc0", 0.55 * fold)


def steam(t: float, blow: float = 0.0, small: float = 1.0) -> tuple:
    """(loc, scale) of the three balls of steam: they swell and roll in turn; `blow` (0 to 1) puffs them up and out, `small` is how
    far they go."""
    w = 2 * math.pi * t
    loc, scale = {}, {}
    for i in range(3):
        late = w - 1.1 * i
        loc[f"puff.{i + 1}"] = ((math.sin(late) + math.sin(1.1 * i)) * 0.012 * (i + 1) * small, blow * 0.05 * i * small, ((math.cos(late) - math.cos(1.1 * i)) * 0.010 + blow * 0.055) * (i + 1) * small)
        scale[f"puff.{i + 1}"] = 1.0 + 0.06 * (math.sin(late) + math.sin(1.1 * i)) + blow * (0.30 + 0.10 * i)
    return loc, scale


def blown(keys: list, frames: int, blast: list, small: float = 1.0):
    """A move by its key poses, with its steam: `blast` is (frame, how hard) points."""
    def at(t: float) -> tuple:
        frame = t * frames
        rot, loc, scale = k.keyed(keys, frame)
        hard = float(np.interp(frame, [b[0] for b in blast], [b[1] for b in blast]))
        puffs, sizes = steam(t, hard, small)
        return rot, {**loc, **puffs}, {**scale, **sizes}
    return at


def cases(rot: dict, open_: float) -> None:
    """Its wing cases, lifted from their hinge and turned out: 0 as they rest, 1 wide open."""
    for side, s in (("L", 1), ("R", -1)):
        rot[f"shell.{side}"] = (16.0 * open_, 0, 27.0 * s * open_)


def leg(hip, knee, ankle, toe, thick: tuple, claws: float = 0.0, joint: str = RED, cuff: float = 0.0) -> tuple:
    """(upper, lower, foot) shapes of one leg, on the side its points lie on."""
    hip, knee, ankle, toe = (np.array(p, float) for p in (hip, knee, ankle, toe))
    a, b, c = thick
    upper = pk.Shape().add(pk.rod(hip, knee, a, b), IRON, 0.02).add(pk.ball(knee, b * 1.22), joint, 0.006)
    lower = pk.Shape().add(pk.rod(knee, ankle, b * 0.98, c), STEEL, 0.02)
    if cuff:
        lower.add(pk.ring(knee + (ankle - knee) * 0.52, ankle - knee, b * 0.88, cuff), GOLD, 0.004)
        lower.add(pk.ring(knee + (ankle - knee) * 0.88, ankle - knee, c * 1.04, cuff * 0.8), GOLD, 0.004)
    out = toe - ankle
    flat = np.array([out[0], out[1], 0.0]) / np.linalg.norm(out[:2])
    middle = np.array([(ankle[0] + toe[0]) / 2, (ankle[1] + toe[1]) / 2, c * 0.62])
    foot = pk.Shape().add(pk.ball(ankle, c * 1.05), IRON, 0.02).add(pk.ball(middle, (c * 1.35, c * 1.7, c * 0.86), pk.turned(z=math.degrees(math.atan2(-flat[0], -flat[1])) * -1)), IRON, 0.05)
    if claws:
        side = np.array([-flat[1], flat[0], 0.0])
        for s in (-1, 1):
            root = middle + flat * c * 1.15 + side * s * c * 0.62
            tip = root + flat * claws + side * s * claws * 0.18
            foot.rope([(*root, claws * 0.27), (*(root * 0.45 + tip * 0.55 + (0, 0, claws * 0.10)), claws * 0.20), (tip[0], tip[1], 0.012, 0.010)], BONE, 0.004, n=8)
    foot.cut(pk.box((middle[0], middle[1], -0.5), (1.0, 1.0, 0.5), None, 0.0), IRON, 0.004)
    return upper, lower, foot


def tripod() -> dict:
    """When each leg sets off: three stand while three step, as an insect walks."""
    return {("upperarm.L", "forearm.L", "frontpaw.L"): 0.0, ("midthigh.R", "midshin.R", "midpaw.R"): 0.04, ("thigh.L", "shin.L", "hindpaw.L"): 0.08,
            ("upperarm.R", "forearm.R", "frontpaw.R"): 0.5, ("midthigh.L", "midshin.L", "midpaw.L"): 0.54, ("thigh.R", "shin.R", "hindpaw.R"): 0.58}
