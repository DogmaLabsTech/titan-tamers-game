"""Checks what titan_kit.py, relief_kit.py, limb_kit.py and fire_kit.py promise the titan builders (docs/titan-bar.md), on a small
throwaway body. Run by tests/titans/test_titan_kit.gd, or by hand (about half a minute):

  blender -b --factory-startup --python-exit-code 1 -P tests/titans/titan_kit_checks.py -- <scratch folder>

Prints `ok` and `FAIL` lines, then PASS or FAILED; exits 1 on any failure.
"""

import json
import math
import os
import struct
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts", "titans", "blender"))
import fire_kit as fk  # noqa: E402
import limb_kit as lk  # noqa: E402
import relief_kit as rk  # noqa: E402
import titan_kit as k  # noqa: E402

OUT = sys.argv[sys.argv.index("--") + 1]
SIZE = 512
FRONT = [(0.14, -0.13, 0.28), (0.15, -0.14, 0.155), (0.145, -0.15, 0.06), (0.145, -0.23, 0.02)]
HIND = [(0.15, 0.21, 0.28), (0.16, 0.24, 0.155), (0.15, 0.245, 0.06), (0.15, 0.17, 0.02)]
failed = 0


def check(ok: bool, what: str) -> None:
    global failed
    failed += not ok
    print(("ok   " if ok else "FAIL ") + what)


def points(ob) -> np.ndarray:
    return np.array([v.co[:] for v in ob.data.vertices])


def egg(name: str):
    """A round body on a flat sole."""
    body = k.soft_body(name, k.labelled("Body", [((0, 0, 0.24), (0.2, 0.2, 0.26))]), 0.012, 3000, relax=6)
    k.paint_fields(body, lambda co, n: (0.3, 0.3, 0.3), lambda co, n: (float(co.x > 0.08), float(co.x < -0.08), 0.0))
    return body


def picture(name: str) -> np.ndarray:
    img = bpy.data.images.load(os.path.join(OUT, name))
    img.colorspace_settings.name = "Non-Color"
    px = np.empty(len(img.pixels), dtype=np.float32)
    img.pixels.foreach_get(px)
    return px.reshape(img.size[1], img.size[0], 4)


def at_skin(body, px: np.ndarray, side: int) -> np.ndarray:
    """The picture's colour on the body's far left (1), middle (0) or right (-1)."""
    uv = body.data.uv_layers.active.data
    spots = [uv[i].uv for p in body.data.polygons for i in p.loop_indices
             if (p.center.x * side > 0.13 if side else abs(p.center.x) < 0.04) and 0.1 < p.center.z < 0.4]
    h, w = px.shape[:2]
    return np.median([px[min(h - 1, int(u.y * h)), min(w - 1, int(u.x * w))][:3] for u in spots], axis=0)


def gltf(path: str) -> dict:
    with open(path, "rb") as f:
        data = f.read()
    return json.loads(data[20:20 + struct.unpack_from("<I", data, 12)[0]])


def surface_picture() -> None:
    def shade(sh) -> None:
        sh.fuzz(1.0)
        sh.plain(1.0)  # and off again
        sh.rough(1.0, 0.7)
        sh.fuzz(sh.edge(0))
        sh.clear(sh.edge(1))
        sh.rough(sh.edge(1), 0.15)

    body = egg("Made")
    k.bake_body(body, "made", shade, OUT, SIZE, roughness=0.7)
    rig = k.build_rig("Made", [("root", (0, 0, 0), (0, 0.25, 0), None), ("hips", (0, 0, 0.1), (0, 0, 0.4), "root")])
    k.skin_body(body, rig)
    k.export(body, rig, os.path.join(OUT, "made.glb"))
    kinds = {img["name"].split("-")[-1]: img["mimeType"] for img in gltf(os.path.join(OUT, "made.glb"))["images"]}
    check(kinds == {"colour": "image/jpeg", "normal": "image/png", "surface": "image/png"}, f"numbers travel as PNG, colours as JPEG ({kinds})")
    before = set(bpy.data.images)
    bpy.ops.import_scene.gltf(filepath=os.path.join(OUT, "made.glb"))
    new = [i for i in bpy.data.images if i not in before and "surface" in i.name]
    check(len(new) == 1, "a body with sh.fuzz, clear or rough carries one surface picture in its GLB")
    if not new:
        return
    img = new[0]
    check(img.size[0] == SIZE // 4, f"it is a quarter of the colour picture's size ({img.size[0]})")
    px = np.empty(len(img.pixels), dtype=np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(img.size[1], img.size[0], 4)
    for side, name, red, green in ((1, "fuzz", 1.0, 0.9), (0, "plain skin", 0.5, 0.7), (-1, "clear and wet", 0.0, 0.15)):
        got = at_skin(body, px, side)
        check(abs(got[0] - red) < 0.08 and abs(got[1] - green) < 0.08, f"{name}: red {got[0]:.2f} (want {red}), green {got[1]:.2f} (want {green}) after the export")


def nothing_asked() -> None:
    body = egg("Plain")
    was = points(body)
    k.bake_body(body, "plain", lambda sh: None, OUT, SIZE)
    check(not os.path.exists(os.path.join(OUT, "plain-surface.png")), "a body that asks for no surface gets no surface picture")
    check(not any(k.LOSSLESS in img for img in k._pictures(body)), "and its pictures travel as JPEG")
    check(np.array_equal(was, points(body)), "a body without a relief keeps every point where it was")


def relief() -> None:
    body = egg("Furry")
    was = points(body)
    tris = len(body.data.polygons)
    k.bake_body(body, "furry", lambda sh: None, OUT, SIZE, relief=rk.fur_clumps(body, length=0.1, width=0.05, depth=0.01, where=rk.by_point(lambda co, n: float(co.x > 0))))
    now = points(body)
    check(len(body.data.polygons) == tris, "a relief adds no triangles")
    check("FurryDense" not in bpy.data.objects, "the dense copy is gone after the bake")
    moved = np.linalg.norm(now - was, axis=1)
    check(moved[was[:, 0] > 0.05].max() > 0.002, f"the game's mesh follows the relief ({moved.max() * 1000:.1f} mm)")
    check(moved[was[:, 0] < -0.03].max() < 1e-6, "it stays where `where` is 0")
    sole = was[:, 2] < 0.002
    check(sole.any() and moved[sole].max() < 1e-4, f"the sole stays flat ({moved[sole].max() * 1000:.2f} mm)")
    px, plain = picture("furry-normal.png"), picture("plain-normal.png")
    rough = [float(np.abs(p[..., :2] - np.median(p[..., :2], axis=(0, 1))).mean()) for p in (px, plain)]
    check(rough[0] > 0.02 and rough[1] < 0.005, f"the normal picture holds the relief ({rough[0]:.4f}, without one {rough[1]:.4f})")
    co, n = was, np.tile([0.0, 0.0, 1.0], (len(was), 1))
    for name, made in (("plates", rk.plates(0.1, depth=0.01)), ("folds", rk.folds([[(0.19, 0, 0.1), (0.2, 0, 0.4)]], width=0.05, depth=0.01)),
                       ("muscle", rk.muscle([((0.15, 0, 0.24), (0.15, 0.15, 0.15))], depth=0.01)), ("fur", rk.fur_clumps(body, depth=0.01))):
        high = made(co, n)
        check(np.isfinite(high).all() and np.abs(high).max() < 0.02 and 0.004 < np.ptp(high), f"rk.{name} makes hills and hollows near the depth asked ({high.min() * 1000:.1f} to {high.max() * 1000:.1f} mm)")
    line = np.linspace(-0.3, 0.9, 1201)
    line = np.stack([line, np.zeros(1201), np.zeros(1201)], axis=1)
    both = rk.muscle([((0, 0, 0), (0.15, 0.15, 0.15)), ((0.6, 0, 0), (0.15, 0.15, 0.15))], depth=0.01)(line, line)
    left, right = float(both[line[:, 0] < 0.3].min()), float(both[line[:, 0] > 0.3].min())
    check(left < -0.003 and abs(left - right) < 1e-4, f"rk.muscle: every swell keeps its crease ({left * 1000:.1f} and {right * 1000:.1f} mm)")


def lava_in_the_grooves() -> None:
    """Paint and glow that read sh.groove() lie in the relief's own grooves, in every picture."""
    def shade(sh) -> None:
        lava = sh.groove()
        sh.colour = sh.mix(sh.colour, (1.0, 0.0, 0.0), lava)
        sh.add_glow(lava, (1.0, 0.0, 0.0))

    body = egg("Lava")
    k.bake_body(body, "lava", shade, OUT, SIZE, keep_paint=True, rich=0.0, relief=rk.plates(0.14, gap=0.14, depth=0.012))
    check("Lava" in k._DENSE, "the dense copy waits for the glow")
    k.bake_glow(body, "lava", shade, OUT, SIZE)
    check("LavaDense" not in bpy.data.objects and not k._DENSE, "and is gone after it")
    colour, glow = picture("lava-colour.png")[::2, ::2], picture("lava-glow.png")
    red, lit = colour[..., 0] - colour[..., 1] > 0.35, glow[..., 0] > 0.5
    share = float((red & lit).sum()) / max(1, int((red | lit).sum()))
    check(red.any() and share > 0.75, f"lava glows where it is painted ({share * 100:.0f}% of both)")
    uv, (h, w) = body.data.uv_layers.active.data, colour.shape[:2]
    middles = [sum((uv[i].uv for i in p.loop_indices), Vector((0, 0))) / p.loop_total for p in body.data.polygons]
    on_skin = np.array([colour[min(h - 1, int(m.y * h)), min(w - 1, int(m.x * w))] for m in middles])
    share = float((on_skin[:, 0] - on_skin[:, 1] > 0.35).mean())
    check(0.03 < share < 0.45, f"and stays off the plates ({share * 100:.0f}% of the skin)")
    line = np.random.default_rng(3).normal(size=(4000, 3))
    line = line / np.linalg.norm(line, axis=1)[:, None] * 0.2
    plates = rk.plates(0.1, depth=0.01)
    both = rk.together(plates, rk.muscle([((0.2, 0, 0), (0.15, 0.15, 0.15))], depth=0.02))
    check(np.allclose(both.fine(line, line), plates(line, line)) and not np.allclose(both(line, line), plates(line, line)), "a muscle under the plates lifts them, not the paint in their grooves")
    first = rk.together(rk.together(rk.muscle([((0.2, 0, 0), (0.15, 0.15, 0.15))]), rk.muscle([((0, 0.2, 0), (0.15, 0.15, 0.15))])), plates)
    check(np.allclose(first.fine(line, line), plates(line, line)), "nor do muscles put together first")
    tones = []
    swell = rk.muscle([((0.2, 0, 0.24), (0.16, 0.16, 0.16))], depth=0.02)
    for relief in (plates, rk.together(plates, swell)):
        bare = egg("Toned")
        dense = k.with_relief(bare, relief)
        tone = np.empty(len(dense.data.vertices), dtype=np.float32)
        dense.data.attributes[k.BODY_RELIEF].data.foreach_get("value", tone)
        tones.append(tone)
        k._drop_dense(bare)
    check(np.allclose(tones[0], tones[1], atol=0.01), f"the dense copy's paint does not see the muscle (off by {np.abs(tones[0] - tones[1]).max():.3f})")
    plain = egg("NoLava")
    k.bake_body(plain, "nolava", shade, OUT, SIZE, keep_paint=True, rich=0.0)
    k.bake_glow(plain, "nolava", shade, OUT, SIZE)
    colour = picture("nolava-colour.png")
    check(not (colour[..., 0] - colour[..., 1] > 0.1).any(), "without a relief there is no groove")


def missed() -> None:
    """Rays that start too near miss the relief: the build stops instead of baking bald spots."""
    body = egg("Missed")
    dense = k.with_relief(body, rk.plates(0.1, depth=0.02))
    dense["reach"] = 0.0002
    try:
        k._check_hits(body, dense)
        check(False, "a bake that misses the dense copy stops the build")
    except RuntimeError as error:
        check("misses" in str(error), f"a bake that misses the dense copy stops the build ({error})")
    k._drop_dense(body)


def curvature() -> None:
    """The painter's ridges come from the big shapes: a flat relief leaves the paint alone."""
    seen = []
    for name, relief in (("curved", None), ("curveddense", lambda co, n: np.zeros(len(co)))):
        body = egg(name.capitalize())
        k.bake_body(body, name, lambda sh: None, OUT, SIZE, relief=relief)
        seen.append(picture(f"{name}-colour.png")[..., :3])
    painted = (seen[0].sum(2) > 0.05) & (seen[1].sum(2) > 0.05)
    off = float(np.abs(seen[0] - seen[1])[painted].mean())
    check(off < 0.012, f"a dense copy without a relief paints as the body does (off by {off:.4f})")


def shape_step() -> None:
    seen: list = []
    body = k.soft_body("Shaped", k.labelled("Body", [((0, 0, 0.24), (0.2, 0.2, 0.26))]), 0.008, 1500, relax=6, shape=lambda ob: seen.append(len(ob.data.polygons)))
    check(len(seen) == 1 and seen[0] > 3 * len(body.data.polygons), f"soft_body's shape works on the sculpt before it is thinned out ({seen[0]} faces, {len(body.data.polygons)} after)")


def eyes() -> None:
    size, mats = (0.045, 0.05), k.materials({name: ((0.02, 0.02, 0.02), 0.6, 0.0, 0.0) for name in ("M_Iris", "M_Pupil", "M_Glint", "M_Dark")})
    here, out = Vector((0, 0, 0.3)), Vector((0.3, -1, 0.1))
    stands = {}
    for name, bulge, socket in (("goggle", 0.42, False), ("set in", 0.2, True)):
        body = egg("Eyed")
        smooth = k.body_bvh(body)
        loc, nrm = k.surface(smooth, here, out)
        if socket:
            k.eye_socket(body, here, out, size)
        eye = k.cartoon_eye(k.body_bvh(body), here, out, mats, 1, size=size, bulge=bulge)
        stands[name] = max((v.co - loc).dot(nrm) for ob in eye for v in ob.data.vertices)
    check(stands["set in"] < stands["goggle"] * 0.5, f"an eye in its socket stands out {stands['set in'] * 1000:.1f} mm, the plain one {stands['goggle'] * 1000:.1f} mm")


def bvh_of_box(size: tuple):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    return BVHTree.FromBMesh(bm)


def plates_sit() -> None:
    """A plate on a thin round limb, the case a flat underside cannot follow."""
    limb = lambda name: k.soft_body(name, k.chain((0, 0, 0.1), (0, 0, 0.7), 0.1, 0.1, 9), 0.008, 3000)
    inside, out, half = Vector((0, 0, 0.4)), Vector((1, 0, 0)), (0.11, 0.12, 0.05)
    bare = k.body_bvh(limb("Limb"))

    def free(bm) -> tuple:  # how far its underside (points that look at the limb) hangs off the skin, and its triangles
        bm.normal_update()
        gaps = [0.0]
        for v in bm.verts:
            hit, nrm, _, away = bare.find_nearest(v.co)
            if v.normal.dot(nrm) < -0.2 and (v.co - hit).dot(nrm) > 0.0:
                gaps.append(away)
        return max(gaps), sum(len(f.verts) - 2 for f in bm.faces)
    old, new = free(k.rock_on(bare, inside, out, half)), free(k.plate_on(bare, inside, out, half, seed=2))
    check(new[0] < 0.002 < 0.01 < old[0], f"k.plate_on's rim is in the skin of a round limb ({new[0] * 1000:.1f} mm off; k.rock_on {old[0] * 1000:.1f} mm)")
    check(new[1] < 160, f"it is cheap ({new[1]} triangles)")
    body = limb("Seated")
    was = points(body)
    k.plate_seat(body, inside, out, half)
    moved = np.linalg.norm(points(body) - was, axis=1)
    check(0.006 < moved.max() < 0.014 and moved[was[:, 0] < 0].max() < 1e-6, f"k.plate_seat raises a lip round it ({moved.max() * 1000:.1f} mm) and leaves the other side alone")
    # On a back, which faces up: the lip is pressed into the thick sculpt, the plate lies on the thinned body, and both must be turned
    # the same way, for whichever triangle the ray meets.
    long = (0.05, 0.1, 0.05)
    spine = k.chain((0.02, -0.4, 0.4), (-0.02, 0.4, 0.44), 0.2, 0.2, 9)
    lips = {}

    def seat(body) -> None:
        was = points(body)
        k.plate_seat(body, (0, 0, 0.4), (0, 0, 1), long)
        lips["ring"] = was[np.linalg.norm(points(body) - was, axis=1) > 0.006]
    back = k.body_bvh(k.soft_body("Back", spine, 0.01, 1500, shape=seat))
    plate = k.plate_on(back, (0, 0, 0.4), (0, 0, 1), long, seed=2, lumps=0.0)
    size = np.ptp(np.array([v.co for v in plate.verts]), axis=0)
    ring = np.ptp(lips["ring"], axis=0)
    check(size[1] > size[0] * 1.6 and ring[1] > ring[0] * 1.4, f"a plate on a back lies along it ({size[0] * 100:.0f} by {size[1] * 100:.0f} cm), and so does its lip ({ring[0] * 100:.0f} by {ring[1] * 100:.0f} cm)")
    turns = [k._plate_frame(back, (x, y, 0.4), (0, 0, 1), long, None)[3] for x in (-0.03, 0.0, 0.03) for y in (-0.1, 0.0, 0.1)]
    yaws = [math.degrees(math.atan2(up.x, up.y)) for up in turns]  # seen from above: the skin's own slope is no turn
    most = max(yaws) - min(yaws)
    check(most < 15.0, f"plates on a back are turned alike, whichever triangle they meet ({most:.1f} degrees apart at most)")
    fin = bvh_of_box((0.5, 0.012, 0.5))
    thin = k.plate_on(fin, (0, 0, 0), (0, -1, 0), half, seed=2)
    check(max(v.co.y for v in thin.verts) < 0.006, f"on a thin fin its underside stays inside ({max(v.co.y for v in thin.verts) * 1000:.1f} mm of 6)")
    for name, call in (("two sides", lambda: k.plate_on(bare, inside, out, half, sides=2)), ("no width", lambda: k.plate_on(bare, inside, out, (0.0, 0.1, 0.05))),
                       ("a height into the skin", lambda: k.plate_on(bare, inside, out, half, up=(1, 0, 0)))):
        try:
            call()
            check(False, f"k.plate_on refuses {name}")
        except ValueError:
            check(True, f"k.plate_on refuses {name}")


def fire() -> None:
    """One fire on a tail: one skin, room for every face in its UVs, painted, hot at its material, and the body drawn in under it."""
    for way in ((0, 1, 0), (0, -1, 0), (0, 0, 1), (1, 0, 0)):
        bm = bmesh.new()
        fk.Lick((0, 0, 0), way, 0.2, 0.09, bend=0.0).mesh(bm)
        size = np.ptp(np.array([v.co[:] for v in bm.verts]), axis=0)
        check(sorted(size)[0] > 0.02, f"fk.Lick along {way} has a body ({', '.join(f'{x * 1000:.0f}' for x in size)} mm)")
        bm.free()
    body = egg("Burning")
    end = Vector((0, 0.18, 0.3))
    licks = [fk.Lick(end, (x, 0.6, 1), 0.2, 0.08, wave=0.1) for x in (-0.6, 0.0, 0.6)]
    parts = fk.flame_mass("Fire", licks, "Tail flame", 1500, heart=(end, (0.06, 0.06, 0.06), 0.0), coat=(0.3, 0.05, 0.01))
    check(isinstance(parts, list) and len(parts) == 1, "fk.flame_mass returns a list, as the other flames do")
    me = parts[0].data
    check(me.materials[0].name.startswith(fk.FIRE), f"its material is a fire's ({me.materials[0].name})")
    check(800 < len(me.polygons) <= 1600, f"it keeps to its triangles ({len(me.polygons)})")
    uv = np.array([d.uv[:] for d in me.uv_layers.active.data])
    corners = [uv[list(p.loop_indices)] for p in me.polygons]
    areas = [abs(sum(c[i][0] * c[(i + 1) % len(c)][1] - c[(i + 1) % len(c)][0] * c[i][1] for i in range(len(c)))) for c in corners]
    check(min(areas) > 1e-12, f"every face has room in its UVs ({sum(a <= 1e-12 for a in areas)} have none)")  # less counts as no area
    check(len(set(np.floor(uv[:, 0]))) == 1 and 0.02 < np.floor(uv[0, 0]) * 0.005 < 0.2, f"they say how wide a lick is ({np.floor(uv[0, 0]) * 0.005:.3f} m)")
    check(uv[:, 1].min() >= 0.0 and uv[:, 1].max() <= 1.0 and np.ptp(uv[:, 1]) > 0.7, "and how far up it a spot is")
    paint = np.array([c.color[:3] for c in me.color_attributes[0].data])
    check(np.ptp(paint[:, 0]) > 0.3, "it is painted from the coat's colour to the fire's")
    was = points(body)
    fk.sink_under(body, parts)
    moved = np.linalg.norm(points(body) - was, axis=1)
    near = np.linalg.norm(was - np.array(end), axis=1) < 0.05
    check(moved[near].max() > 0.005 and moved[was[:, 1] < 0].max() < 1e-6, f"fk.sink_under draws the skin in under it ({moved.max() * 1000:.0f} mm) and nowhere else")


def limbs() -> None:
    for name, made, pts, labels in (("fore_leg", lk.fore_leg, FRONT, ("front leg", "front paw")), ("hind_leg", lk.hind_leg, HIND, ("back leg", "back paw")),
                                    ("arm", lk.arm, FRONT, ("arm", "hand")), ("leg", lk.leg, HIND, ("leg", "foot"))):
        left, right = k.metaball_mesh(name + "L", made(pts, 1), 0.01), k.metaball_mesh(name + "R", made(pts, -1), 0.01)
        a, b = points(left), points(right)
        check(np.allclose([a[:, 0].min(), a[:, 0].max()], [-b[:, 0].max(), -b[:, 0].min()], atol=0.012), f"lk.{name}: the right one mirrors the left")
        check(a[:, 2].min() > -0.03, f"lk.{name}: nothing hangs under the ground ({a[:, 2].min() * 1000:.0f} mm)")
        for s, side in ((1, "left"), (-1, "right")):
            named = {blob.part for blob in made(pts, s)}
            check(named == {f"{side.capitalize()} {label}" for label in labels}, f"lk.{name}: parts named {sorted(named)}")


def run() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(OUT, exist_ok=True)
    surface_picture()
    nothing_asked()
    relief()
    lava_in_the_grooves()
    missed()
    curvature()
    shape_step()
    eyes()
    plates_sit()
    limbs()
    fire()
    print("FAILED" if failed else "PASS", f"({failed} failed)")
    sys.stdout.flush()
    os._exit(1 if failed else 0)  # at once: Blender sometimes hangs while it closes


run()
