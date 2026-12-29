"""Briarjaw: Gnashor and Thornbeast fused (data/fusions.json). A crocodile that a wild garden grows on, 2.4 m to its snout: Gnashor's
body, jaws and moves in a hide of leaves, a hedge of Thornbeast's red thorns down its back to the tail, its flowers on its shoulders,
its lumps of rock on the hips; vines wind round its arms and legs, and the plates of its belly are pale like a cut root.
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_briarjaw.py -- --out assets/titans/briarjaw.glb
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fuse_kit as f
import titan_kit as k

LEAF = [(0.0, (0.02, 0.10, 0.07)), (0.35, (0.05, 0.27, 0.15)), (0.65, (0.16, 0.47, 0.17)), (1.0, (0.45, 0.72, 0.25))]
BARK = [(0.0, (0.09, 0.05, 0.05)), (0.35, (0.27, 0.16, 0.12)), (0.7, (0.48, 0.31, 0.20)), (1.0, (0.70, 0.52, 0.34))]
ROOT = [(0.0, (0.34, 0.16, 0.14)), (0.4, (0.80, 0.58, 0.42)), (0.75, (0.97, 0.86, 0.66)), (1.0, (1.0, 0.96, 0.84))]
THORN = [(0.0, (0.22, 0.01, 0.06)), (0.5, (0.62, 0.05, 0.14)), (1.0, (0.96, 0.36, 0.30))]
VINE, VINE_LIGHT = np.array((0.40, 0.60, 0.13)), np.array((0.76, 0.86, 0.32))
BIG, MIDDLE, SMALL = 23, 32, 1  # Thornbeast's thorns, by their number among its pieces
PETALS = ("M_Blue", "M_Orange", "M_Purple")
# Down the middle of the back, neck to tail: height, size, how far it leans up.
RIDGE = ((1.72, 0.88, 0.55), (1.52, 1.28, 0.50), (1.27, 1.55, 0.45), (1.02, 1.65, 0.40))
CURL = np.array((0.16, 0.86, 1.02))  # the middle of the tail's curl
VINES = (("upperarm.L", "forearm.L", 0.105), ("upperarm.R", "forearm.R", 0.105), ("forearm.L", "hand.L", 0.085), ("forearm.R", "hand.R", 0.085),
         ("tail.2", "tail.3", 0.20), ("tail.3", "tail.4", 0.16), ("tail.4", "tail.5", 0.12))


def flowers_of(t: f.Titan) -> dict:
    """One flower of each colour, by its petals' material: (its faces, the middle of its heart, the foot of its stem). They stand so close
    on Thornbeast's back that their boxes touch, so each loose bit goes to the heart it is nearest to."""
    at, corners = t.points(), f._get(t.ob.data.polygons, "vertices", 3, np.int32)
    hearts = [at[corners[i]].mean(axis=(0, 1)) for i in f.pieces(t.ob, t.faces_of("M_Heart"))]
    held: list = [[] for _ in hearts]
    kinds: list = [set() for _ in hearts]
    for kind in ("M_Heart", "M_Stem", "M_Leaf", *PETALS):
        for bit in f.pieces(t.ob, t.faces_of(kind)):
            mine = int(np.argmin([np.linalg.norm(at[corners[bit]].mean(axis=(0, 1)) - h) for h in hearts]))
            held[mine].append(bit)
            kinds[mine].add(kind)
    out = {}
    for heart, bits, wears in zip(hearts, held, kinds):
        stem = at[corners[bits[1]]].reshape(-1, 3)
        far = np.linalg.norm(stem - heart, axis=1)
        for petals in PETALS:
            if petals in wears:
                out[petals] = (np.concatenate(bits), heart, stem[far > far.max() * 0.93].mean(axis=0))
    return out


def vines(g: f.Titan, body: f.Paint) -> None:
    """A creeper wound round the arms and the tail, with a leaf at every half turn."""
    p, was = body.at, body.colour
    for i, (one, other, _) in enumerate(VINES):
        a, b = (np.array(g.rig.data.bones[n].head_local) for n in (one, other))
        long = np.linalg.norm(b - a)
        axis = (b - a) / long
        t = (p - a) @ axis
        off = p - a - t[..., None] * axis
        far = np.linalg.norm(off, axis=-1)
        reach = VINES[i][2] * 2.0
        side = np.cross(axis, (0.31, 0.17, 0.93))
        side /= np.linalg.norm(side)
        turn = np.arctan2(off @ np.cross(axis, side), off @ side)
        pitch = 0.30 if "tail" in one else 0.17
        # Metres along the limb from the nearest winding.
        run = (t / pitch - turn / (2 * np.pi) + 0.5) % 1.0 - 0.5
        wide = 0.020 if "tail" in one else 0.013
        near = (t > -0.02) & (t < long + 0.02) & (far < reach)
        dark = (f.step(wide * 1.9, wide * 1.5, np.abs(run) * pitch) * near)[..., None]
        green = (f.step(wide * 1.05, wide * 0.85, np.abs(run) * pitch) * near)[..., None]
        shine = (f.step(wide * 0.45, wide * 0.25, np.abs(run * pitch - wide * 0.3)) * near)[..., None]
        was[:] = was * (1 - 0.75 * dark) + np.array((0.03, 0.09, 0.05)) * 0.75 * dark
        was[:] = was * (1 - green) + VINE * green
        was[:] = was * (1 - shine) + VINE_LIGHT * shine


def skin(g: f.Titan, body: f.Paint) -> None:
    p, n, was = body.at, body.out, body.colour.copy()
    t = f.light(was)
    lime = f.step(0.44, 0.60, t) * f.step(0.42, 0.52, was[..., 0])
    front = f.step(-0.42, -0.60, n[..., 1]) * f.step(0.31, 0.29, np.abs(p[..., 0])) * f.step(0.40, 0.62, p[..., 2] - 1.2 * p[..., 0] ** 2) * (p[..., 2] < 1.66) * (p[..., 1] < 0.02)
    belly = np.maximum(lime, front)[..., None]
    # Leaves above, bark below: it grows out of the ground.
    low = f.step(0.95, 0.35, p[..., 2] + 0.16 * f.noise(p, 0.30, 2) + 0.07 * f.noise(p, 0.10, 3))[..., None]
    grain = 0.10 * f.noise(p * np.array((3.0, 3.0, 0.7)), 0.16, 4)
    leaf = f.ramp(np.clip(t * 1.55 + 0.04 + 0.10 * f.noise(p, 0.09, 5), 0, 1), LEAF)
    bark = f.ramp(np.clip(t * 1.25 + 0.22 + grain, 0, 1), BARK)
    out = leaf * (1 - low) + bark * low
    plates = f.ramp(np.clip(0.18 + t * 1.15 + 0.22 * f.step(0.5, 1.4, p[..., 2]), 0, 1), ROOT)
    out = out * (1 - belly) + plates * belly
    # The inside of the jaws, which was deep blue: the red of its thorns.
    mouth = (f.hue(was, "blue", "cyan")[0] + f.hue(was, "cyan")[0]).clip(0, 1) * ((p[..., 2] > 1.68) & (p[..., 1] < -0.02))[..., None]
    out = out * (1 - mouth) + f.ramp(np.clip(t * 1.6 + 0.12, 0, 1), THORN) * mouth
    body.colour[:] = out
    vines(g, body)


def main() -> None:
    a = k.args()
    f.fresh()
    g, t = f.Titan("gnashor"), f.Titan("thornbeast")
    garden = f.Garden(g)
    thorns = f.pieces(t.ob, t.faces_of("M_Thorn"))
    flowers = flowers_of(t)

    def thorn(which, start, way, size, up=None, lean=0.0):
        foot, tip = f.ends(t.ob, thorns[which])
        garden.plant(t, thorns[which], foot, tip, start, way, size, up, lean, 0.03 * size)

    def flower(which, start, way, size, up=None, lean=0.0, turn=0.0):
        faces, head, foot = flowers[which]
        garden.plant(t, faces, foot, head, start, way, size, up, lean, 0.05 * size, turn)
    for z, size, lean in RIDGE:
        thorn(BIG, (0.0, 0.72, z), (0, -1, 0), size, (0, 0.2, 1), lean)
    bones = g.rig.data.bones
    for one, share, size in (("tail.1", 0.45, 1.25), ("tail.1", 0.95, 1.1), ("tail.2", 0.5, 1.0), ("tail.3", 0.0, 0.9), ("tail.3", 0.75, 0.8), ("tail.4", 0.5, 0.65)):
        b = bones[one]
        at = np.array(b.head_local.lerp(b.children[0].head_local, share))
        thorn(MIDDLE, CURL, at - CURL, size)
    for s in (1, -1):
        thorn(MIDDLE, (1.0 * s, 0.05, 1.36), (-s, 0, 0), 0.95, (0.5 * s, 0.25, 1), 0.5)
        thorn(SMALL, (1.1 * s, 0.02, 1.18), (-s, 0, 0), 0.9, (0.6 * s, 0.4, 0.6), 0.4)
        thorn(MIDDLE, (1.0 * s, 0.08, 0.66), (-s, 0, 0), 0.9, (0.6 * s, 0.3, 0.7), 0.4)
        thorn(SMALL, (1.0 * s, -0.10, 0.45), (-s, 0, 0), 0.8, (0.6 * s, 0.3, 0.7), 0.4)
    # A blue flower behind one eye, as if somebody had put it there; more on a shoulder, the hip and the tip of the tail.
    flower("M_Blue", (0.24, 0.10, 2.8), (0, 0, -1), 1.15, (0.45, -0.7, 0.9), 0.7)
    flower("M_Orange", (-0.34, 0.12, 2.4), (0, 0, -1), 1.15, (-0.5, 0.0, 1), 0.7)
    flower("M_Purple", (0.9, 0.35, 0.95), (-1, 0, 0), 1.1, (0.7, 0.4, 0.7), 0.4)

    body = f.Paint(g.ob, "M_Body")
    skin(g, body)
    body.save("briarjaw", a.blend_dir)
    f.paint_points(g.ob, g.faces_of("M_Tooth"), lambda p, n, c: f.ramp(np.clip(f.light(c) * 1.1, 0, 1), ROOT))
    f.slim(g.ob, 15000, g.faces_of("M_Body"))
    f.join(g, *garden.made)
    f.on_the_ground(g, "foot*")
    f.finish("briarjaw", g, a.out)


main()
