"""Builds Splashfin (the muscled surfing shark, Driplet's next stage) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_splashfin.py -- \
      --out assets/titans/splashfin.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py; the recipe is docs/titan-bar.md.

From the card: a big muscled shark standing on two legs, dark navy blue with a lighter blue chest,
abs and belly and pale zigzag markings; a shark's head with a long snout, a wide toothy grin and
black sunglasses with slanted reflections. Teal fins form a spiky crest and a dorsal fan, with fins on the
forearms and calves; a curled shark tail with a crescent fin; webbed feet; its left arm
raised in a flex. About 1.76 m tall (Driplet, its first stage, is 0.77 m; Tsunamaw, its next, is
taller by more than 1.3 times); front faces -Y. Its surfboard and wave stay on the card: a board
under its feet would ride along in every move.

Moves with weight, sampled on every frame, feet held where they stand: `idle` (2.5 s: breathing,
the raised arm pumping its flex, the head bobbing to a beat, the tail swaying), `attack` (1.5 s: a
wind-up, a big right hook with the whole body turning into it, follow-through and settle), `hit`
(0.8 s: knocked back, the head snapping away) and `walk` (1 s: a swaggering stride).
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)

TITAN_ID = "splashfin"
PALETTE = {  # linear colour, roughness, metallic, emission
    "M_Shades": ((0.002, 0.002, 0.009), 0.86, 0.0, 0.0),
    "M_Lens": ((1, 1, 1), 0.82, 0.0, 0.0),
    "M_Glint": ((0.141, 0.19, 0.46), 0.65, 0.0, 0.18),
    "M_Mouth": ((0.005, 0.002, 0.009), 0.86, 0.0, 0.0),
    "M_Tooth": ((0.85, 0.83, 0.63), 0.78, 0.0, 0.13),
    "M_Fin": ((1, 1, 1), 0.8, 0.0, 0.0),
}
DEEP = Vector((0.005, 0.009, 0.046))
NAVY = Vector((0.009, 0.025, 0.092))
BLUE = Vector((0.018, 0.067, 0.168))
AQUA = (0.021, 0.233, 0.343)
MARK = (0.027, 0.171, 0.291)

HEAD = Vector((0, -0.15, 1.423))
ARM = [(0.37, 0.0, 1.22), (0.52, 0.03, 0.98), (0.56, -0.04, 0.76), (0.57, -0.07, 0.64)]
LEG = [(0.15, 0.03, 0.62), (0.2, -0.06, 0.35), (0.2, 0.03, 0.09), (0.2, -0.17, 0.03)]
TAIL = [((0.0, 0.18, 0.7), 0.12), ((0.0, 0.34, 0.57), 0.1), ((0.0, 0.5, 0.44), 0.078),
        ((0.0, 0.64, 0.35), 0.058), ((0.0, 0.77, 0.3), 0.044)]
TRI_BUDGET_BODY = 14800
VOXEL = 0.0075
RELAX = 14


def sx(p, s: int) -> Vector:
    return k.mirror(p, s)


# ---- 1. the soft body ------------------------------------------------------------------------
def body_blobs() -> list:
    blobs = k.labelled("Chest", [((0, 0, 1.13), (0.345, 0.225, 0.214))])
    blobs += k.labelled("Back", [((0, 0.1, 1.1), (0.34, 0.175, 0.23))])
    blobs += k.labelled("Neck", [((0, 0, 1.3), (0.215, 0.18, 0.128))])
    blobs += k.labelled("Belly", [((0, -0.046, 0.88), (0.219, 0.162, 0.205))])
    blobs += k.labelled("Hips", [((0, 0.02, 0.68), (0.214, 0.16, 0.13))])
    # Wide, low wedge over a rounded lower jaw. Leave room up on the brow for the frames.
    blobs += k.labelled("Head", [(tuple(HEAD), (0.212, 0.235, 0.168)),
                                 ((0, -0.315, 1.42), (0.179, 0.147, 0.108)),
                                 ((0, -0.418, 1.417), (0.117, 0.084, 0.058))])
    blobs += k.labelled("Jaw", [((0, -0.306, 1.34), (0.174, 0.158, 0.092))])
    blobs += k.labelled("Tail", k.path_chain(TAIL, steps=4))
    for s in (1, -1):
        side = k.side(s)
        blobs += k.labelled("Chest", [((0.139*s, -0.162, 1.15), (0.157, 0.105, 0.119), (0, -10*s, 0))])
        blobs += k.labelled("Belly", [((0.069*s, -0.161, z), (0.076, 0.063, 0.065)) for z in (0.904, 1.002)])
        a, b, c, _ = [sx(p, s) for p in ARM]
        blobs += k.labelled(f"{side} shoulder", [(tuple(a), (0.156, 0.151, 0.14))], "Shoulders")
        arm = k.chain(a, b, 0.111, 0.088, 3) + k.chain(b, c, 0.098, 0.074, 3)
        arm += [((0.465*s, -0.052, 1.085), (0.112, 0.117, 0.116)),
                ((0.555*s, -0.015, 0.896), (0.109, 0.1, 0.11))]
        blobs += k.labelled(f"{side} arm", arm, "Arms")
        # Curled fingers across the palm and a thumb folded over them.
        fist = [((0.572*s, -0.069, 0.684), (0.115, 0.096, 0.098)),
                ((0.49*s, -0.135, 0.69), (0.049, 0.051, 0.063))]
        for i in range(3):
            fist.append((((0.536 + 0.058*i)*s, -0.126, 0.637 + 0.01*abs(i-1)), (0.038, 0.053, 0.049)))
        blobs += k.labelled(f"{side} fist", fist, "Fists")
        hip, knee, ankle, _ = [sx(p, s) for p in LEG]
        leg = [(tuple(hip), (0.137, 0.14, 0.132)), ((0.2*s, 0.04, 0.26), (0.086, 0.086, 0.105))]
        leg += k.chain(hip, knee, 0.131, 0.091, 3) + k.chain(knee, ankle, 0.094, 0.072, 3)
        blobs += k.labelled(f"{side} leg", leg, "Legs")
        foot = [((0.205*s, -0.055, 0.048), (0.104, 0.139, 0.055))]
        for i in (-1, 0, 1):
            foot.append((((0.215 + 0.071*i)*s, -0.166 + 0.022*abs(i), 0.035), (0.049, 0.068, 0.035)))
        blobs += k.labelled(f"{side} foot", foot, "Feet")
    return blobs


# ---- 2. paint --------------------------------------------------------------------------------
def shape_muscles(body) -> None:
    """Raise each pectoral above the ribs and shape the knuckles after the voxel relax."""
    for v in body.data.vertices:
        x, y, z = v.co
        x = abs(x)
        if x < 0.33 and y < -0.1 and 0.78 < z < 1.34:
            pec = math.hypot((x - 0.138)/0.155, (z - 1.15 - 0.14*x)/0.113)
            flex = 0.049*k.smoothstep(1.09, 0.29, pec)
            for h in (0.903, 1.006):
                flex += 0.019*k.smoothstep(1.1, 0.26, math.hypot((x-0.07)/0.08, (z-h)/0.059))
            v.co.y -= flex*k.smoothstep(-0.1, -0.19, y)
        if x > 0.42 and z < 0.76:
            curl = k.smoothstep(0.766, 0.642, z) * k.smoothstep(0.43, 0.512, x)
            v.co += v.normal*(0.008*curl*math.cos(2*math.pi*(x-0.576)/0.073))
    body.data.update()


def base_colour(co: Vector, n: Vector) -> tuple:
    # Indigo below each muscle, sea blue over its crown.
    c = DEEP.lerp(NAVY, k.smoothstep(-0.72, 0.1, n.z))
    return tuple(c.lerp(BLUE, k.smoothstep(-0.04, 0.88, n.z) * 0.86))


def masks(co: Vector, n: Vector) -> tuple:
    x, y, z = abs(co.x), co.y, co.z
    step = k.smoothstep
    pec = math.hypot((x - 0.112) / 0.171, (z - 1.155 - 0.19*x) / 0.131)
    belly = math.hypot(x / (0.157 + 0.21*(z - 0.88)) if z > 0.55 else 2, (z - 0.98) / 0.317)
    torso = step(1.17, 0.83, min(pec, belly)) * step(-0.083, -0.176, y)
    jaw = step(1.407, 1.351, z - 0.38*x) * step(-0.098, -0.206, y) * step(1.19, 1.28, z) * step(0.282, 0.211, x)
    tail = step(0.19, 0.32, y) * step(0.9, 0.75, z) * step(-0.14, -0.66, n.z)
    # Isolate the limbs so the angular bands can be drawn per texel.
    arm = step(0.285, 0.37, x) * step(0.72, 0.79, z)
    thigh = step(0.1, 0.15, x) * step(0.397, 0.315, x) * step(0.34, 0.41, z) * step(0.7, 0.63, z) * step(0.19, 0.1, y)
    return max(torso, jaw, tail), max(arm, thigh), step(0.28, 0.41, y) * step(0.85, 0.69, z)


def shade(sh: k.Shader) -> None:
    sh.region(0, AQUA, line_dark=0.42, line_width=0.099, width=0.17)
    sh.tint(sh.math("MULTIPLY", sh.masks[0], sh.ramp(sh.comp(2), 1.04, 0.64)), (0.016, 0.135, 0.245), 0.77)
    # A sawtooth running across the front and back of each limb, edged in deep blue.
    x, z = sh.math("ABSOLUTE", sh.comp(0)), sh.comp(2)
    for centre, offset, tilt in [(1.227, 0.39, 0.36), (0.88, 0.53, -0.42), (0.526, 0.214, 0.21)]:
        u = sh.math("SUBTRACT", x, offset)
        saw = sh.math("PINGPONG", sh.math("ADD", u, 0.048), 0.092)
        level = sh.math("ADD", sh.math("MULTIPLY", saw, 0.72), sh.math("MULTIPLY", u, tilt))
        d = sh.math("ABSOLUTE", sh.math("SUBTRACT", sh.math("SUBTRACT", z, centre), level))
        sh.tint(sh.math("MULTIPLY", sh.masks[1], sh.ramp(d, 0.037, 0.03)), (0.002, 0.007, 0.026))
        stripe = sh.math("MULTIPLY", sh.masks[1], sh.ramp(d, 0.026, 0.021))
        sh.tint(stripe, MARK)
        sh.add_glow(stripe, (0.008, 0.18, 0.24))
    # Three tapered grooves sweep up from the breastbone. Add shallow relief in the normal map.
    for s in (-1, 1):
        for cx, cz, width, angle in [(0.14, 1.165, 0.115, 26), (0.117, 1.052, 0.105, 12),
                                     (0.076, 0.94, 0.073, 10)]:
            line = sh.oval((cx*s, 0, cz), (0, -1, 0), (0.009, width), turn=(angle-90)*s, bend=-1.1*s)
            sh.tint(line, (0.002, 0.032, 0.083), 0.94)
            sh.add_height(line, -0.002)
        # Gills tucked under the arms of the sunglasses.
        for i in range(3):
            slash = sh.oval((0, -0.188 + i*0.036, 1.397 - i*0.003), (s, 0, 0),
                            (0.009, 0.052 - i*0.006), turn=24*s, bend=-0.9*s)
            sh.tint(slash, (0.002, 0.011, 0.046))
            sh.add_height(slash, -0.001)
        # Keep the folded fingers legible where the game lights the whole fist evenly.
        for i in (-1, 1):
            line = sh.oval(((0.576 + i*0.036)*s, 0, 0.634), (0, s, 0),
                           (0.009, 0.052), turn=-6, bend=0.47)
            sh.tint(line, (0.002, 0.005, 0.027))
            sh.add_height(line, -0.001)
    # A broken chevron along the tail.
    y = sh.comp(1)
    wave = sh.math("PINGPONG", y, 0.114)
    distance = sh.math("ABSOLUTE", sh.math("SUBTRACT", sh.math("ADD", z, sh.math("MULTIPLY", y, 0.79)),
                                          sh.math("ADD", 0.811, sh.math("MULTIPLY", wave, 0.55))))
    sh.tint(sh.math("MULTIPLY", sh.masks[2], sh.ramp(distance, 0.026, 0.019)), MARK)
    sh.noise(1.0, size=0.145, amount=0.095)
    sh.noise(1.0, size=0.028, amount=0.045, depth=0.00042)


# ---- 3. hard parts ---------------------------------------------------------------------------
def loft(bm, rows, recessed=False):
    """Close a stack of matching rings, including the two ends."""
    for a, b in zip(rows, rows[1:]):
        for i in range(len(a)):
            bm.faces.new((a[i-1], a[i], b[i], b[i-1]))
    if recessed:
        # The front samples of a smile tile can be collinear. Close
        # each end from the back corner so every triangle has depth.
        for end in (rows[0], rows[-1]):
            for a, b in zip(end[:-2], end[1:-1]):
                bm.faces.new((end[-1], a, b))
    else:
        bm.faces.new(rows[0])
        bm.faces.new(rows[-1][::-1])


def grin(bvh, mats):
    """Wrap the smile round the muzzle. Each pair of opposing triangles shares a diagonal
    with a sliver of dark lip showing through it. The corners sweep up past the teeth."""
    def at(t, v, lift):
        x = 0.103*t + 0.049*t**7
        bottom = 1.303 + 0.037*t*t + 0.066*t**6
        top = 1.375 + 0.024*t*t + 0.019*t**6
        z = bottom + (top - bottom)*v
        p, _ = k.surface(bvh, (x, -0.235, z), (0, -1, 0))
        return p + Vector((0, -lift, 0))

    def tile(name, material, sections, lift):
        bm = bmesh.new()
        rows = []
        for t, lo, hi in sections:
            # Sample the curve through the height of the muzzle as well as across it.
            # A single chord leaves the white sides of the teeth visible at oblique angles.
            front = [bm.verts.new(at(t, lo + i*(hi-lo)/4, lift)) for i in range(5)]
            rows.append(front + [bm.verts.new(at(t, hi, -0.004)), bm.verts.new(at(t, lo, -0.004))])
        loft(bm, rows, recessed=True)
        return k.part(name, bm, mats[material], label="Grin", smooth=True, facing=Vector((0, -1, 0)))

    pieces = [tile("Smile", "M_Mouth", [(i / 36, 0, 1) for i in range(-36, 37)], 0.006)]
    for i in range(10):
        sections = []
        for j in range(9):
            f = (j - 4) / 4
            t = (i - 4.5 + 0.775*f) / 5.79
            depth = 0.699 - 0.683*abs(f)
            lo, hi = (0.135, 0.135 + depth) if i % 2 else (0.865 - depth, 0.865)
            sections.append((t, lo, hi))
        pieces.append(tile(f"Tooth{i}", "M_Tooth", sections, 0.0075))
    return pieces


def sunglasses(mats):
    """Upswept rectangular frames, indigo lenses with a pair of slanted sky reflections."""
    parts = []
    ink = mats["M_Shades"]

    def bar(name, points, radii, mat):
        parts.append(k.part(name, k.tube(points, radii, 8), mat, smooth=True, label="Sunglasses"))

    bar("Bridge", [(-0.046, -0.449, 1.536), (0, -0.46, 1.545), (0.046, -0.449, 1.536)], 0.014, ink)
    for s in (-1, 1):
        def pos(u, v, d):
            return Vector((s*(0.023 + 0.183*u), -0.471 + 0.172*u*u + 0.033*v - d, 1.465 + 0.114*v + 0.02*u))

        outline = [(0, 0.86), (0.035, 0.98), (0.19, 1), (0.41, 1), (0.65, 1), (0.9, 0.99),
                   (1.02, 0.92), (1, 0.72), (0.93, 0.4), (0.83, 0.15), (0.72, 0.035), (0.56, 0),
                   (0.36, 0), (0.21, 0.06), (0.1, 0.225), (0.03, 0.53)]
        bm = bmesh.new()
        colours, rows = {}, []
        for r, d in [(0.91, -0.023), (1, -0.012), (1, 0.001), (0.94, 0.007),
                     (0.81, 0.007), (0.78, 0.004), (0.56, 0.009), (0.29, 0.012), (0.045, 0.013)]:
            row = []
            for a, b in outline:
                u, v = 0.5 + (a-0.5)*r, 0.5 + (b-0.5)*r
                vert = bm.verts.new(pos(u, v, d))
                colours[vert] = (0.001, 0.001, 0.006) if r > 0.8 else (0.012 + 0.03*v, 0.014 + 0.039*v, 0.054 + 0.114*v)
                row.append(vert)
            rows.append(row)
        loft(bm, rows)
        parts.append(k.part(f"Lens{s}", bm, mats["M_Lens"], smooth=True, colours=colours,
                            label="Sunglasses", facing=Vector((0, -1, 0))))
        for j, (u, radius) in enumerate([(0.43, 0.047), (0.573, 0.017)]):
            shine = bmesh.new()
            bands = []
            for v in (0.225, 0.33, 0.48, 0.66, 0.82):
                mid = u + s*0.39*(v-0.5)
                d = 0.017 - 0.066*(v-0.5)**2
                bands.append([shine.verts.new(pos(mid + du, v, depth))
                              for du, depth in [(-radius, d), (radius, d), (radius, 0), (-radius, 0)]])
            loft(shine, bands)
            parts.append(k.part(f"Reflection{s}_{j}", shine, mats["M_Glint"], label="Sunglasses",
                                facing=Vector((0, -1, 0))))
        bar(f"Temple{s}", [pos(0.973, 0.81, 0), (s*0.22, -0.226, 1.535),
                           (s*0.222, -0.137, 1.511), (s*0.176, -0.049, 1.477)], [0.017, 0.016, 0.014, 0.01], ink)
    return parts


def build_face(body, mats: dict) -> list:
    bvh = k.body_bvh(body)
    parts = grin(bvh, mats) + sunglasses(mats)
    for s in (-1, 1):
        p, n = k.surface(bvh, (0.051*s, -0.424, 1.421), (0, -1, 0))
        hole = k.ellipsoid(p, Vector((0.007, 0.012, 0.005)), (12, 6), k.frame_to(n, Vector()).to_3x3())
        parts.append(k.part(f"Nostril{s}", hole, mats["M_Mouth"], smooth=True, label="Nostrils"))
    return parts


def sail(name, root, end, tip, bow, normal, thickness, mat):
    """One swept ray and its scalloped web. A dark leading spine, a sliver of reflected
    light and a deep fold where the web grows out of the skin, all in one closed mesh."""
    bm = bmesh.new()
    colours, rows = {}, []
    a, b, c, bend = map(Vector, (root, end, tip, bow))
    n = Vector(normal).normalized()
    profile = [(0, 0), (0.045, 0.64), (0.13, 1), (0.19, 0.93), (0.28, 0.72), (0.62, 0.47),
               (0.94, 0.27), (1, 0), (0.94, -0.27), (0.62, -0.47), (0.28, -0.72),
               (0.19, -0.93), (0.13, -1), (0.045, -0.64)]
    for t in (0, 0.24, 0.44, 0.62, 0.77, 0.89, 0.96, 0.993):
        row = []
        for u, h in profile:
            p = a.lerp(b, u).lerp(c, t) + bend * (4*t*(1-t))
            p += (b-a) * (0.32*u*math.sin(t*math.pi))
            v = bm.verts.new(p + n*(h*thickness*(1-t)**0.63))
            if u < 0.05 and "crest" in name.lower():
                colour = (0.018, 0.406, 0.367)
            elif u < 0.05 or u == 1:
                colour = (0.003, 0.018, 0.054)
            elif u <= 0.19:
                colour = (0.004, 0.092, 0.158)
            else:
                colour = Vector((0.002, 0.194, 0.242)).lerp(Vector((0.005, 0.57, 0.446)), k.smoothstep(0.11, 0.68, t))
                if u == 0.28:
                    colour = colour.lerp(Vector((0.24, 0.82, 0.72)), 0.65*t)
            colours[v] = colour
            row.append(v)
        rows.append(row)
    loft(bm, rows)
    return k.part(name, bm, mat, label=name, smooth=True, colours=colours)


def fluke(name, delta, mat):
    """Two plump lobes of one crescent. Curl the tips back towards the notch and
    catch a narrow stripe of blue light along the outside of each lobe."""
    bm = bmesh.new()
    colours, rows = {}, []
    base = Vector(TAIL[-1][0])
    along = Vector(delta)
    side = 1 if along.z > 0 else -1
    across = Vector((0, -abs(along.z), side*along.y)).normalized()
    for i in range(15):
        t = 0.992*i/14
        centre = base + along*t + across*(0.046*math.sin(math.pi*t)**2)
        # The roots overlap inside the tail. Taper the outer half to a soft point.
        radius = (0.049 + 0.047*math.sin(math.pi*t))*(1-t)**0.55
        row = []
        for j in range(16):
            a = j*math.pi/8
            u = math.cos(a)
            depth = math.sin(a)
            v = bm.verts.new(centre + across*(u*radius) + Vector((0.69*radius*depth, 0, 0)))
            colour = Vector((0.016, 0.05, 0.14)).lerp(Vector((0.055, 0.164, 0.33)), abs(depth))
            if j in (2, 14):
                colour = colour.lerp(Vector((0.079, 0.39, 0.52)), k.smoothstep(0.08, 0.53, t))
            colours[v] = colour
            row.append(v)
        rows.append(row)
    loft(bm, rows)
    return k.part(name, bm, mat, label="Tail fin", smooth=True, colours=colours)


def build_fins(mats: dict) -> dict:
    fins = {}

    def add(bone, name, a, b, tip, bow, n=(1, 0, 0), width=0.029):
        fins.setdefault(bone, []).append(sail(name, a, b, tip, bow, n, width, mats["M_Fin"]))

    add("head", "Crest", (0, -0.30, 1.515), (0, 0.04, 1.46), (0, -0.027, 1.764), (0, -0.035, 0.018), width=0.061)
    add("head", "Crest web", (0, -0.13, 1.49), (0, 0.125, 1.37), (0, 0.155, 1.69), (0, -0.034, 0.022))
    add("chest", "Dorsal", (0, 0.106, 1.275), (0, 0.20, 0.978), (0, 0.568, 1.59), (0, -0.03, 0.072), width=0.046)
    add("chest", "Dorsal web", (0, 0.153, 1.185), (0, 0.172, 0.90), (0, 0.653, 1.32), (0, -0.026, 0.042), width=0.034)
    add("chest", "Dorsal tip", (0, 0.206, 1.082), (0, 0.127, 0.963), (0, 0.574, 1.047), (0, -0.012, 0.032))
    for s, side in ((1, "L"), (-1, "R")):
        def pair(bone, name, a, b, tip, bow, normal, w):
            add(bone, name + " " + side, *(sx(p, s) for p in (a, b, tip, bow, normal)), width=w)

        pair("head", "Side crest", (0.138, -0.209, 1.46), (0.177, 0.038, 1.359), (0.313, 0.003, 1.696),
             (-0.025, -0.026, 0.013), (1, -0.03, -0.75), 0.034)
        pair("upperarm."+side, "Shoulder", (0.34, 0.042, 1.24), (0.458, 0.019, 1.139), (0.53, 0.201, 1.424),
             (-0.016, 0, 0.028), (0.3, -1, 0.28), 0.026)
        pair("forearm."+side, "Elbow", (0.56, -0.04, 0.784), (0.52, 0.054, 0.985), (0.754, 0.202, 1.155),
             (0.034, 0.015, -0.042), (-0.62, 1, 0.14), 0.031)
        pair("forearm."+side, "Wrist", (0.561, -0.055, 0.751), (0.556, 0.005, 0.902), (0.762, 0.094, 0.95),
             (0.019, 0.015, -0.031), (-0.56, 1, 0.22), 0.022)
        pair("shin."+side, "Calf", (0.219, 0.028, 0.144), (0.206, 0.005, 0.297), (0.345, 0.238, 0.353),
             (0.011, 0.022, -0.014), (1, -0.59, 0), 0.021)
    fins["tail.4"] = [fluke("Upper fluke", (0, 0.298, 0.272), mats["M_Fin"]),
                      fluke("Lower fluke", (0, 0.271, -0.198), mats["M_Fin"])]
    return fins


def weight_face(body) -> None:
    """Make the muzzle and its attachments turn together through the hook and recoil."""
    for v in body.data.vertices:
        x, y, z = v.co
        front = k.smoothstep(-0.07, -0.24, y)
        weight = k.smoothstep(1.27, 1.425, z + 0.16*front) * k.smoothstep(0.32, 0.219, abs(x))
        if weight:
            for g in v.groups:
                g.weight *= 1-weight
            body.vertex_groups["head"].add([v.index], weight, "ADD")


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0.02, 0.64), (0, 0.0, 0.85), (0, 0.0, 1.1), (0, -0.02, 1.3), (0, -0.08, 1.38), (0, -0.48, 1.46)]
SPECS, LEGS = k.biped_bones(SPINE, ARM, LEG, [p for p, _ in TAIL])
TAIL_BONES = k.tail_bones(SPECS)
GROUND = 0.05
FLOOR = 0.02
STANCE = {"upperarm.L": (-20, -70, 0), "forearm.L": (-113, 39, 23), "hand.L": (0, -10, 0), "forearm.R": (-28, -71, 0), "chest": (0, 0, -3),
          "tail.1": (9, 0, -19), "tail.2": (15, 0, -22), "tail.3": (16, 0, -19), "tail.4": (24, 0, -12)}


def stanced(rot: dict, weight: float = 1.0) -> dict:
    """Add the flex, tucked fist and tail curl to each clip, axis by axis."""
    out = dict(rot)
    for bone, angles in STANCE.items():
        base = out.get(bone, (0, 0, 0))
        out[bone] = tuple(b + a * weight for a, b in zip(angles, base))
    return out


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 75


def idle_pose(t: float) -> tuple:
    """Breathing, the flex pumping twice, the head bobbing to a beat, the tail swaying."""
    wv = 2 * math.pi * t
    b = math.sin(wv)
    pump = math.sin(2 * wv)
    rot = {
        "spine": (1.5 * b, 0, 1.5 * math.sin(wv - 0.4)),
        "chest": (-2.0 * b, 0, 0),
        "neck": (3.0 * math.sin(2 * wv + 0.7), 0, 0),
        "head": (-3.0 * math.sin(2 * wv + 1.2), 3.0 * math.sin(wv + 0.4), 3.0 * math.sin(wv)),
        "upperarm.L": (0, -5 * pump, 0), "forearm.L": (0, -10 * math.sin(2 * wv - 0.5), 0),
        "upperarm.R": (3 * math.sin(wv - 0.8), 3 * math.sin(wv - 0.6), 0),
    }
    for i, bone in enumerate(TAIL_BONES, start=1):
        rot[bone] = (2.0 * math.sin(wv - 0.5 * i), 0, 8 * math.sin(wv - 0.6 * i))
    loc = {"hips": (0, 0, -0.008 * (1 - math.cos(2 * wv)) / 2)}
    return stanced(rot), loc, {"chest": 1.0 + 0.015 * b}


ATTACK_FRAMES = 45
ATTACK_KEYS = [  # wind up, a big right hook turning the whole body into it, follow through, settle
    (0, {}, {}, {}),
    (12, {"hips": (0, 0, 10), "spine": (-4, 0, 12), "chest": (-6, 0, 14), "head": (4, 0, -10),
          "upperarm.R": (20, -30, 0), "forearm.R": (0, -40, 0)},
     {"hips": (0, 0.02, -0.03)}, {}),
    (18, {"hips": (4, 0, -10), "spine": (6, 0, -16), "chest": (8, 0, -22), "head": (-4, 0, 10),
          "upperarm.R": (-70, 0, 20), "forearm.R": (0, -20, 0)},
     {"hips": (0, -0.03, -0.05)}, {}),
    (21, {"hips": (5, 0, -12), "spine": (7, 0, -18), "chest": (9, 0, -25), "head": (-3, 0, 12),
          "upperarm.R": (-75, 0, 25), "forearm.R": (0, -15, 0)},
     {"hips": (0, -0.035, -0.055)}, {"chest": 1.03}),
    (29, {"hips": (2, 0, -4), "spine": (2, 0, -5), "chest": (3, 0, -6), "upperarm.R": (-25, -10, 8), "forearm.R": (0, -20, 0)},
     {"hips": (0, -0.012, -0.02)}, {}),
    (37, {"chest": (-1, 0, 1), "upperarm.R": (3, 0, 0)}, {"hips": (0, 0, 0.003)}, {}),
    (45, {}, {}, {}),
]
TAIL_FOLLOW = {"tail.1": (2.0, -0.8, -1.0), "tail.2": (3.5, -0.8, -1.0), "tail.3": (5.0, -0.6, -1.0), "tail.4": (6.5, -0.5, -0.8)}


def attack_pose(t: float) -> tuple:
    frame = t * ATTACK_FRAMES
    rot, loc, scale = k.keyed(ATTACK_KEYS, frame)
    # Unfold the guard as the hook winds up, then tuck the fist in again.
    guard = k.smoothstep(0, 12, frame) * k.smoothstep(42, 24, frame)
    rot = stanced(k.follow(rot, ATTACK_KEYS, frame, "hips", TAIL_FOLLOW))
    rot["forearm.R"] = tuple(a - guard*b for a, b in zip(rot["forearm.R"], STANCE["forearm.R"]))
    return rot, loc, scale


HIT_FRAMES = 24
HIT_KEYS = [
    (0, {}, {}, {}),
    (3, {"hips": (-4, 0, 0), "spine": (-6, 0, 4), "chest": (-8, 0, 6), "neck": (-8, 0, 6), "head": (-12, 0, -8),
         "upperarm.R": (6, 10, 0)},
     {"hips": (0, 0.035, -0.03)}, {}),
    (9, {"hips": (-2, 0, 0), "spine": (-3, 0, 2), "chest": (-4, 0, 3), "neck": (-3, 0, 2), "head": (-3, 0, -3)},
     {"hips": (0, 0.025, -0.02)}, {}),
    (16, {"chest": (2, 0, 0), "head": (2, 0, 0)}, {"hips": (0, 0.004, 0)}, {}),
    (24, {}, {}, {}),
]


def hit_pose(t: float) -> tuple:
    frame = t * HIT_FRAMES
    rot, loc, scale = k.keyed(HIT_KEYS, frame)
    return stanced(k.follow(rot, HIT_KEYS, frame, "hips", TAIL_FOLLOW)), loc, scale


WALK_FRAMES = 30


def walk_pose(t: float) -> tuple:
    """A swaggering stride: the shoulders rolling, the free arm swinging wide, the tail swaying."""
    rot, loc, scale = k.biped_walk(t, swing=0, fold=0, bob=0.014, sink=0.025, arm_swing=14, sway=0.035,
                                   tail=TAIL_BONES, tail_swing=10)
    wv = 2 * math.pi * t
    rot["chest"] = (rot["chest"][0], 5 * math.sin(wv), rot["chest"][2] - 3 * math.sin(wv))
    rot.pop("upperarm.L", None)  # the flexing arm only pumps a little
    rot["forearm.L"] = (0, -6 * math.sin(2 * wv), 0)
    # Point both knees forward before solving for the feet.
    rot["thigh.L"] = rot["thigh.R"] = (-18, 0, 0)
    return stanced(rot), loc, scale


def step_out(rig) -> None:
    """The shoulders and hips still follow the original walk. A planted foot travels straight back
    at constant speed, then lifts clear for the whole forward swing."""
    active = rig.animation_data.action
    rig.animation_data.action = bpy.data.actions["walk"]
    bones = rig.pose.bones
    for frame in range(WALK_FRAMES + 1):
        bpy.context.scene.frame_set(frame)
        for upper, lower, name in LEGS:
            first = name == "foot.L"
            phase = (2 * frame / WALK_FRAMES + (0.5 if first else 1.5)) % 2
            swing = phase < 1
            forward = 2 * k.smoothstep(0, 1, phase) - 1 if swing else 3 - 2 * phase
            lift = 0.079 * math.sin(math.pi * phase) ** 2 if swing else 0.0
            foot = bones[name]
            target = foot.bone.head_local + Vector((0, -0.132 * forward, lift))
            miss = k._reach(bones[upper], bones[lower], foot, target, foot.bone.matrix_local.to_quaternion())
            if miss > k.REACH_TOLERANCE:
                raise RuntimeError(f"walk: {name} out of reach by {miss:.3f} m at frame {frame}")
        k.key_all(rig, frame)
    # The kit shades hard parts against the body in its starting pose.
    rig.animation_data.action = active
    bpy.context.scene.frame_set(0)


def clips(rig, body) -> None:
    k.build_clips(rig, idle_pose, k.sampled(attack_pose, ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": k.sampled(hit_pose, HIT_FRAMES), "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    step_out(rig)
    print("planted feet, out of reach (m):", k.plant_feet(rig, ["attack", "hit", "idle"], LEGS, GROUND, FLOOR, release=5))
    print("feet raised to the ground (m):", k.lift_feet(rig, ["walk", "attack", "hit", "idle"], LEGS, FLOOR))
    print("soles raised to the ground (m):", k.ground_soles(rig, body, ["walk", "attack", "hit", "idle"], LEGS))


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body = k.soft_body("Splashfin", body_blobs(), VOXEL, TRI_BUDGET_BODY, relax=RELAX)
    shape_muscles(body)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.83, ao=0.51, top=0.07, rich=0.42, keep_paint=True)
    k.bake_glow(body, TITAN_ID, shade, a.blend_dir, a.texture_size, strength=0.14)
    face = build_face(body, mats)
    fins = build_fins(mats)
    rig = k.build_rig("Splashfin", SPECS)
    k.skin_body(body, rig)
    weight_face(body)
    fins["head"].extend(face)
    parts = [p for ps in fins.values() for p in ps]
    k.attach_parts(body, fins)
    clips(rig, body)
    k.finish(TITAN_ID, a, body, rig, parts)


main()
