"""Soft limbs for titan_kit. Use the same +X points as the bones. All distances are in metres.
`thick` is the limb's nominal half width: the sculpt draws the shin in to about 0.8 of it, and shoulder and thigh out past it."""

import math

import bpy
import titan_kit as k
from mathutils import Vector


def _span(a: Vector, b: Vector, radius: float) -> tuple:
    """One long muscle along a to b, with rounded ends beyond the two points."""
    axis = b - a
    rotation = Vector((0, 0, 1)).rotation_difference(axis).to_euler()
    half = (radius, radius, axis.length * 0.5 + 0.65 * radius)
    return (tuple(a.lerp(b, 0.5)), half, tuple(math.degrees(angle) for angle in rotation))


def _paw(ankle: Vector, toe: Vector, s: int, r: float, paw: tuple | None = None) -> list:
    """A pad and three overlapping toes. Keep the sole cut shallow, even on a low ankle."""
    length = ankle.y - toe.y
    x, y, z = paw or (1.08 * r, max(1.1 * r, 0.55 * length + 0.58 * r), 0.61 * r)
    pad = Vector((ankle.x, toe.y + 0.75 * y, 0.84 * z))
    blobs = [(tuple(pad), (x, y, z))]
    if (ankle - pad).length > 1.4 * r:
        blobs.append(_span(ankle, pad, min(0.61 * r, z)))
    for i in (-1, 0, 1):
        centre = (toe.x + i * s * 0.6 * x, toe.y + (0.01 + 0.10 * abs(i)) * y, 0.65 * z)
        blobs.append((centre, (0.40 * x, 0.47 * y, 0.8 * z)))
    return blobs


def fore_leg(points: list, s: int, *, thick: float = 0.08, build: float = 1.0, paw: tuple | None = None,
             group: str = "Legs") -> list:
    """Mirror [shoulder, elbow, wrist, toe tip] by s (+1 left, -1 right). thick is forearm half
    width, build adds muscle (0.7 slim to 1.5 heavy), paw overrides pad half sizes, group labels the leg."""
    shoulder, elbow, wrist, toe = [k.mirror(p, s) for p in points]
    r = thick
    muscle = r * (0.5 + 0.5 * build)
    cap = shoulder + Vector((s * 1.03, -0.56, 0.61)) * r
    elbow += Vector((s * 0.42, 0.55, 0.04)) * r
    wrist.y -= 0.31 * r
    wrist.z = max(wrist.z, r)
    blobs = [(tuple(cap), (1.07 * muscle, 1.21 * muscle, 1.76 * muscle), (-12, 0, 0)),
             _span(shoulder + Vector((s * 0.8, -0.79, 0)) * r, elbow, 0.83 * muscle),
             (tuple(elbow), (0.73 * r, 0.81 * r, 0.74 * r)),
             _span(elbow, wrist, 0.8 * r),
             _span(elbow.lerp(wrist, 0.10), elbow.lerp(wrist, 0.45), 0.84 * muscle),
             (tuple(wrist), (0.78 * r, 0.8 * r, 0.74 * r))]
    return (k.labelled(f"{k.side(s)} front leg", blobs, group)
            + k.labelled(f"{k.side(s)} front paw", _paw(wrist, toe, s, r, paw), "Paws"))


def hind_leg(points: list, s: int, *, thick: float = 0.085, build: float = 1.0, paw: tuple | None = None,
             group: str = "Legs") -> list:
    """Mirror [hip, knee, hock, toe tip] by s (+1 left, -1 right). thick is shin half width,
    build adds muscle (0.7 slim to 1.5 heavy), paw overrides pad half sizes, group labels the leg."""
    hip, knee, hock, toe = [k.mirror(p, s) for p in points]
    r = thick
    muscle = r * (0.5 + 0.5 * build)
    # Even when the rig folds the hock into the paw, leave room for the short bone above the heel.
    heel = Vector((hock.x, hock.y, 0.62 * r))
    hock.z = max(hock.z, 1.8 * r)
    hock.y += 0.55 * r
    knee.y -= 1.0 * r
    knee.z = max(knee.z, hock.z + 0.62 * r)
    knee.x += s * 0.24 * r
    rump = hip + Vector((s * 0.68, 0.42, 0.83)) * r
    blobs = [(tuple(rump), (1.26 * muscle, 1.46 * muscle, 1.68 * muscle), (-24, 0, 0)),
             _span(rump, knee, 0.91 * muscle),
             (tuple(knee), (0.78 * r, 0.86 * r, 0.79 * r)),
             _span(knee, hock, 0.8 * r),
             (tuple(hock), (0.72 * r, 0.76 * r, 0.7 * r)),
             _span(hock, heel, 0.72 * r)]
    return (k.labelled(f"{k.side(s)} back leg", blobs, group)
            + k.labelled(f"{k.side(s)} back paw", _paw(heel, toe, s, r, paw), "Paws"))


def arm(points: list, s: int, *, thick: float = 0.05, build: float = 1.0, group: str = "Arms") -> list:
    """Mirror [shoulder, elbow, wrist, fingertips] by s (+1 left, -1 right). thick is forearm
    half width, build adds muscle (0.7 slim to 1.5 heavy), group labels the arm."""
    shoulder, elbow, wrist, tip = [k.mirror(p, s) for p in points]
    r = thick
    muscle = r * (0.5 + 0.5 * build)
    elbow += Vector((s * 0.34, 0.58, 0.12)) * r
    blobs = [(tuple(shoulder), (1.36 * muscle, 1.27 * muscle, 1.31 * muscle)),
             _span(shoulder, elbow, 0.84 * muscle),
             (tuple(elbow), (0.79 * r, 0.84 * r, 0.81 * r)),
             _span(elbow, wrist, 0.8 * r),
             _span(elbow.lerp(wrist, 0.08), elbow.lerp(wrist, 0.46), 0.88 * muscle),
             (tuple(wrist), (0.74 * r,) * 3)]
    palm = wrist.lerp(tip, 0.55)
    thumb = palm + Vector((-s * 0.38, -1.09, 0.65)) * r
    hand = [_span(wrist.lerp(tip, 0.22), tip, 1.02 * r),
            (tuple(thumb), (0.48 * r, 0.50 * r, 0.60 * r))]
    return k.labelled(f"{k.side(s)} arm", blobs, group) + k.labelled(f"{k.side(s)} hand", hand, "Hands")


def leg(points: list, s: int, *, thick: float = 0.06, build: float = 1.0, paw: tuple | None = None,
        group: str = "Legs") -> list:
    """Mirror [hip, knee, ankle, toe tip] by s (+1 left, -1 right). thick is calf half width,
    build adds muscle (0.7 slim to 1.5 heavy), paw overrides the foot's half sizes, group labels the leg."""
    hip, knee, ankle, toe = [k.mirror(p, s) for p in points]
    r = thick
    muscle = r * (0.5 + 0.5 * build)
    hip.x += s * 0.16 * r
    knee += Vector((s * 0.17, -1.03, 0.24)) * r
    calf = knee.lerp(ankle, 0.50) + Vector((0, 1.14 * r, 0))
    blobs = [(tuple(hip), (1.32 * muscle, 1.27 * muscle, 1.27 * muscle)),
             _span(hip, knee, 0.91 * muscle),
             (tuple(knee), (0.79 * r, 0.84 * r, 0.75 * r)),
             _span(knee, ankle, 0.76 * r),
             _span(calf, ankle.lerp(calf, 0.45), 0.76 * muscle),
             (tuple(ankle), (0.76 * r,) * 3)]
    heel = (ankle.x, ankle.y + 0.16 * r, 0.58 * r)
    foot = [(heel, (0.81 * r, 0.78 * r, 0.68 * r))] + _paw(ankle, toe, s, r, paw)
    return k.labelled(f"{k.side(s)} leg", blobs, group) + k.labelled(f"{k.side(s)} foot", foot, "Feet")


def pinch(body: bpy.types.Object, centre: tuple, normal: tuple, radius: float, depth: float, width: float) -> None:
    """Draw body towards the axis through centre along normal by a fraction depth (0 to 0.5).
    Fade to zero at radius from the axis and width either side of the centre plane."""
    origin, axis = Vector(centre), Vector(normal).normalized()
    if not axis.length or radius <= 0 or width <= 0:
        raise ValueError("pinch needs a direction and positive radius and width")
    depth = min(0.5, max(0.0, depth))
    for v in body.data.vertices:
        offset = v.co - origin
        level = offset.dot(axis)
        radial = offset - level * axis
        if abs(level) < width and radial.length < radius:
            ring = k.smoothstep(width, 0, abs(level)) * k.smoothstep(radius, 0.72 * radius, radial.length)
            v.co -= radial * (depth * ring)
    body.data.update()


def toe_clefts(body: bpy.types.Object, toe: tuple, facing: tuple = (0, -1, 0), toes: int = 3,
               width: float = 0.04, depth: float = 0.01) -> None:
    """Press grooves in body at one toe tip point. facing gives the horizontal direction,
    toes the count, width the spacing between toes and depth the deepest press. Keep the sole flat."""
    forward = Vector((facing[0], facing[1], 0)).normalized()
    if not forward.length or width <= 0 or toes < 1:
        raise ValueError("toe clefts need a horizontal direction, positive spacing and at least one toe")
    across = Vector((-forward.y, forward.x, 0))
    origin = Vector(toe)
    moved = []
    for v in body.data.vertices:
        offset = v.co - origin
        along = offset.dot(forward) / width
        height = v.co.z / width
        x = offset.dot(across) / width
        # Decimation can nudge cut vertices a fraction of a millimetre off the floor.
        if abs(height) < 0.01 and abs(x) < toes and -5 < along < 2:
            moved.append((v, (v.co.x, v.co.y, 0.0)))
            continue
        if not (0 < height < 2.5 and -1.35 < along < 1.7):
            continue
        for i in range(1, toes):
            gap = abs(x - (i - toes / 2))
            if gap < 0.5:
                press = k.smoothstep(0.5, 0, gap) * k.smoothstep(1.6, 0.65, abs(along - 0.25))
                press *= k.smoothstep(0, 0.35, height) * k.smoothstep(2.5, 1.5, height)
                direction = forward * max(0.0, v.normal.dot(forward))
                direction.z = max(0.0, v.normal.z)
                co = v.co - direction * (depth * press)
                co.z = max(0.0, co.z)
                moved.append((v, co))
    for v, co in moved:
        v.co = co
    body.data.update()
