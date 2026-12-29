"""How a townsperson grows up (build_folk.py): everyone is sculpted, dressed and painted on the kid's body the clothes are cut on
(folk_body.Frame), then moved, clothes and bones and all, to a build of their own: longer legs, a man's shoulders, a
woman's waist, an old man's belly, the whole of it taller. No layer passes another, for all move alike.
"""

import numpy as np

import folk_body as body
from folk_sdf import ease, vec

ARM = ("upper_arm", "forearm", "hand", "fingers", "thumb")


def bell(x: np.ndarray, at: float, wide: float) -> np.ndarray:
    return np.exp(-(((x - at) / wide) ** 2))


class Grown:
    """One build. size: the whole of it; legs: how much longer they are; shoulders: how much farther out (m); waist, hips:
    how much wider (a share); bust, belly: how far forward (m); neck: how much thicker; stoop: how far an old back bends (degrees)."""

    def __init__(self, size: float = 1.0, legs: float = 1.0, shoulders: float = 0.0, waist: float = 0.0, hips: float = 0.0, bust: float = 0.0, belly: float = 0.0, stoop: float = 0.0, neck: float = 0.0) -> None:
        self.size, self.legs, self.shoulders, self.waist, self.hips = size, legs, shoulders, waist, hips
        self.bust, self.belly, self.stoop, self.neck = bust, belly, stoop, neck
        self.plain = (size, legs, shoulders, waist, hips, bust, belly, neck) == (1.0, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)

    def height(self, z):
        """Where height z of the kid's body goes, before `size`."""
        hip = body.F.hip[2]
        return np.where(np.asarray(z) < hip, np.asarray(z) * self.legs, np.asarray(z) + hip * (self.legs - 1.0))

    def round_(self, z):
        """How much wider (a share) the trunk is at height z."""
        return self.waist * bell(z, 0.945, 0.075) + self.hips * bell(z, 0.790, 0.110) + self.neck * bell(z, 1.235, 0.040)

    def moved(self, p: np.ndarray, arm=0.0, head=0.0) -> np.ndarray:
        """The points at this build; arm, head: how much each belongs to an arm (it goes out with the shoulder) or to the head
        (which keeps its shape)."""
        p = np.asarray(p, dtype=float)
        x, y, z = p[..., 0], p[..., 1], p[..., 2]
        ax, side = np.abs(x), np.sign(x)
        trunk = (1.0 - arm) * (1.0 - head)
        out = p.copy()
        k = 1.0 + trunk * self.round_(z)
        out[..., 0] = x * k + side * self.shoulders * (trunk * ease((z - 0.90) / 0.20) * np.clip((ax - 0.045) / 0.085, 0.0, 1.0) + arm)
        front = ease((y + 0.01) / 0.05)
        out[..., 1] = y * k + trunk * front * (self.bust * bell(z, 1.080, 0.055) * np.maximum(bell(ax, 0.046, 0.040), 0.75 * bell(ax, 0.0, 0.05))
                                               + self.belly * bell(z, 0.925, 0.115) * bell(ax, 0.0, 0.110))
        out[..., 2] = self.height(z)
        return out * self.size

    def grow(self, pieces: list) -> None:
        for piece in pieces:
            n = len(piece.points)
            share = lambda names: sum((w for k, w in piece.bones.items() if k.split(".")[0].rstrip("123") in names), np.zeros(n))
            arm, head = share(ARM), share(("head", "tail", "tailL", "tailR"))
            piece.points = self.moved(piece.points, arm, head)
            piece.shapes = {k: self.moved(s, arm, head) for k, s in piece.shapes.items()}

    def bones(self, plain: list) -> list:
        out = []
        for name, a, b, parent, joined in plain:
            kind = name.split(".")[0].rstrip("123")
            arm, head = float(kind in ARM), float(kind in ("head", "tail", "tailL", "tailR"))
            ends = [vec(*a), vec(*b)] if name == "root" else [self.moved(vec(*q), arm, head) for q in (a, b)]
            out.append((name, tuple(float(v) for v in ends[0]), tuple(float(v) for v in ends[1]), parent, joined))
        return out

    def measures(self, pairs: list):
        """people_motion's Build for this body: where the hero's points (and the places hands go to) lie on it."""
        import people_motion as pm
        heights = [(a, float(self.height(b))) for a, b in pairs]
        spots = [(z, 1.0 + float(self.round_(z))) for z in (0.60, 0.70, 0.80, 0.87, 0.95, 1.03, 1.12)]
        out = 1.0 + self.shoulders / 0.150
        widths = [(z, k + (out - 1.0) * float(ease((z - 0.90) / 0.20))) for z, k in spots] + [(1.25, out)]
        depths = [(z, k + (self.belly * float(bell(z, 0.925, 0.115)) + self.bust * float(bell(z, 1.080, 0.055))) / 0.13) for z, k in spots] + [(1.25, 1.0)]
        return pm.Build(heights, widths=widths, depths=depths, size=self.size)
