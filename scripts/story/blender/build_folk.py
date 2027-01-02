"""Builds the townsfolk's models in headless Blender: kids, grown-ups and older people (folk_people.py, folk_leaders.py), each one skinned mesh with one material, a colour
and a normal texture, the mesh shapes blink, talk and smile, and the clips idle, fidget, talk, wave and walk
(assets/story/folk/<name>.glb). Needs Blender 5.0 or newer (made with 5.3), numpy, scipy and scikit-image. Never run it in a
live Blender window. From the repo root:

  python3 scripts/story/blender/build_folk.py [--only girl,cap_boy] [--size 2048] [--out <dir>]

The shapes are sculpted in numbers: folk_head.py (faces), folk_body.py (bodies, hands, shoes), folk_clothes.py with
folk_cloth.py and folk_wardrobe.py (clothes that fall on the body), folk_hair.py and folk_styles.py, folk_paint.py and folk_motion.py
(with folk_stances.py, where hands rest, and folk_arms.py, how arms turn, wave and tell). Their colours lie in the mesh, as
in build_people.py's models, so PeoplePaint dresses one model as many people. The shopkeeper has builders of his own (folk_keeper.py).
"""

import argparse
import math
import os
import pickle
import sys
import time

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import folk_body as body
import folk_hair as hairs
import folk_hats as hats
import folk_head as heads
import folk_layers as layers
import folk_manes as manes
import folk_mesh
import folk_motion as motion
import folk_paint as paint
import keeper_kit
from folk_mesh import CHOICES, REGIONS, Piece, by_default
from folk_paint import lin
from folk_leaders import LEADERS
from folk_people import FOLK, Person
from folk_sdf import unit

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
OUT = os.path.join(ROOT, "assets", "story", "folk")


# ---------------------------------------------------------------- putting a person together

def placed_head(person: Person) -> list:
    """Head, ears, neck and hair where they stand, at the person's own size; the scalp under the hair is left out."""
    face = person.face
    pieces = heads.build_head(face) + (heads.ears(triangles=280) if person.hands else face.ears())
    head = pieces[0]
    hair = person.hair(face)
    if person.hands:
        manes.to_the_nape(hair)
    person.hair = hair
    person.hairline = getattr(hair, "line", {})
    covered = hair.cap(head.points) < -0.0040
    if person.hair_b:
        hair.other = manes.to_the_nape(person.hair_b(face))
        covered &= hair.other.cap(head.points) < -0.0040
    head.faces = head.faces[~covered[head.faces].all(1)]
    neck_loop = person.placed(np.array([p for p, t in zip(head.points, head.tags) if t[0] == "neck"]))
    locks = hair.build(person.hair_triangles)
    if person.hair_b:
        pieces.append(manes.second_hair(face, hair, locks))
    if hair.beard:  # it goes with the jaw
        locks.shapes["talk"] = heads.jaw(locks.points, face, (locks.points[:, 2] < face.mouth_at - 0.004).astype(float))
    pieces.append(locks)
    pieces += person.worn_on_head(face, hair)
    if person.hands:
        hats.tucked(pieces)
    for p in pieces:
        p.points = person.placed(p.points)
        p.shapes = {n: person.placed(s) for n, s in p.shapes.items()}
        if hasattr(p, "high"):
            p.high = (person.placed(p.high[0]), *p.high[1:])
        p.bones = {"head": np.ones(len(p.points))}
    tail_weights(locks, person)
    for p in pieces:  # a braid's band goes with the braid
        if p.name == "braid_tie":
            tail_weights(p, person)
    neck = (person.neck or body.neck_from)(neck_loop)
    # Its first loop takes the light as the head's last does, so that no line shows between them.
    n = heads.NECK_N + 1
    loop_normals = np.array([m for m, t in zip(pieces[0].normals, pieces[0].tags) if t[0] == "neck"])
    neck.normals[:n] = np.concatenate([loop_normals, loop_normals[:1]])
    neck.normals[n:2 * n] = unit(neck.normals[n:2 * n] + neck.normals[:n] * 0.8)
    return pieces + [neck]


def tail_bones(person: Person) -> list:
    """What swings on this person's head: three bones for each of its hair's tails."""
    out = []
    for name, spots in person.hair.tails.items():
        spots = [tuple(float(v) for v in person.placed(s)) for s in spots]
        for i in range(3):
            out.append(("%s%d" % (name, i + 1), spots[i], spots[i + 1], "head" if i == 0 else "%s%d" % (name, i), i > 0))
    return out


def tail_weights(piece: Piece, person: Person) -> None:
    """A tail's own locks follow its bones, handing over down its length; the rest of the hair stays with the head."""
    if not person.hair.tails:
        return
    from folk_sdf import ease
    q = person.in_head(piece.points)
    which, _a, _t, _w, far = person.hair.where(q)
    names = [l.bones for l in person.hair.locks] + [None]
    piece.bones = {"head": np.ones(len(q))}
    for name, spots in person.hair.tails.items():
        mine = np.array([n == name for n in names])[which]
        if person.hair.nape is not None:  # the layer on the back of the neck is no tail's, however near one hangs
            mine = mine * (1.0 - ease((far - 0.007) / 0.006))
        if piece.name == "braid_tie":
            mine = np.full(len(q), q[:, 0].mean() * spots[0][0] > 0.0)
        z = q[:, 2]
        if name == "tail" and person.hair.tied:  # a ponytail springs from its tie
            start = ease((hairs.TIE[1] - 0.010 - q[:, 1]) / 0.018) * ease((0.10 - np.abs(q[:, 0])) / 0.02)
        else:
            start = ease((spots[0][2] + 0.010 - z) / 0.050)
        soft = 0.5 * min(spots[0][2] - spots[1][2], spots[1][2] - spots[2][2]) if not (name == "tail" and person.hair.tied) else 0.0425
        soft = max(soft, 0.025)
        one, two = (ease(0.5 + (s[2] - z) / (2.0 * soft)) for s in (spots[1], spots[2]))
        share = start * mine
        for bone, w in ((name + "1", share * (1 - one)), (name + "2", share * one * (1 - two)), (name + "3", share * one * two)):
            piece.bones[bone] = w
        piece.bones["head"] = piece.bones["head"] - share


def shaded(pieces: list, person: Person) -> None:
    """The face takes its light like one smooth egg, so that the toon light's shade falls over it in one clean shape."""
    for p in pieces:
        base = p.name.split(".")[0]
        if base not in ("head", "rim"):
            continue
        q = person.in_head(p.points)
        egg = heads.egg(q)
        front = np.clip((q[:, 1] + 0.05) / 0.06, 0, 1) * np.clip((q[:, 2] + 0.150) / 0.022, 0, 1)
        nose = np.exp(-((q[:, 0] / 0.016) ** 2 + ((q[:, 2] + 0.040) / 0.016) ** 2)) * front
        share = (0.93 * front * (1.0 - 0.50 * nose))[:, None] * person.face.egg
        p.normals = person.face.lit(q, unit(p.normals * (1.0 - share) + egg * share))


# ---------------------------------------------------------------- the texture's plan

def laid_flat(pieces: list, single: bool = False) -> list:
    """Every piece's triangles' corners on the one texture, 0 to 1. single: no two places share a spot of it (folk_mesh.charts)."""
    from folk_mesh import charts
    uvs, parts, points, base = [], [], [], 0
    for p in pieces:
        if p.uv is None:
            uv, part = charts(p, single=single)
        else:
            uv, part = p.uv[p.faces], None
        uvs.append(uv * p.detail)
        # Each patch is a mesh of its own here, so that packing moves it whole.
        if part is None:
            index = p.faces
            top = len(p.points)
        else:
            _, index = np.unique(part[:, None] * len(p.points) + p.faces, return_inverse=True)
            index = index.reshape(-1, 3)
            top = index.max() + 1
        points.append(np.zeros((top, 3)))
        for k in range(3):
            points[-1][index[:, k], :2] = uvs[-1][:, k]
        parts.append(index + base)
        base += top
    me = bpy.data.meshes.new("flat")
    me.from_pydata(np.concatenate(points).tolist(), [], np.concatenate(parts).tolist())
    assert len(me.polygons) == sum(len(p.faces) for p in pieces)
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.concatenate(uvs).ravel())
    ob = bpy.data.objects.new("flat", me)
    bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(margin=0.0022, rotate=True, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")
    uv = np.empty(len(me.loops) * 2)
    me.uv_layers.active.data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 3, 2)
    bpy.data.objects.remove(ob)
    out, at = [], 0
    for p in pieces:
        out.append(uv[at:at + len(p.faces)])
        at += len(p.faces)
    return out


# ---------------------------------------------------------------- into Blender and out as a GLB

def picture(name: str, pixels: np.ndarray, folder: str) -> bpy.types.Image:
    size = pixels.shape[0]
    img = bpy.data.images.new(name, size, size, alpha=False)
    img.colorspace_settings.name = "Non-Color"  # the JPEGs carry no colour profile, as Godot wants them
    img.pixels.foreach_set(np.concatenate([pixels, np.ones((size, size, 1))], -1).astype(np.float32).ravel())
    img.filepath_raw = os.path.join(folder, name + ".png")
    img.file_format = "PNG"
    img.save()
    return img


def joined(person: Person, pieces: list, uvs: list, colour: np.ndarray, normal: np.ndarray, folder: str) -> bpy.types.Object:
    name = person.name
    counts = np.cumsum([0] + [len(p.points) for p in pieces])
    points = np.concatenate([p.points for p in pieces])
    faces = np.concatenate([p.faces + c for p, c in zip(pieces, counts)])
    normals = np.concatenate([p.normals for p in pieces])
    me = bpy.data.meshes.new(name.capitalize())
    me.from_pydata(points.tolist(), [], faces.tolist())
    me.polygons.foreach_set("use_smooth", [True] * len(faces))
    layer = me.uv_layers.new(name="UVMap")
    layer.data.foreach_set("uv", np.concatenate(uvs).ravel())
    tint = np.ones((len(points), 4))
    for p, a, b in zip(pieces, counts, counts[1:]):
        tint[a:b, 3] = (REGIONS.index(p.region) + 16 * CHOICES.index(getattr(p, "choice", ""))) / 255.0
        if p.region != "fixed":
            tint[a:b, :3] = np.minimum(lin(person.colours[p.region]) / paint.level_of(p.region), 1.0)
    colours = me.color_attributes.new("Colour", "FLOAT_COLOR", "POINT")
    colours.data.foreach_set("color", tint.ravel())
    me.color_attributes.active_color = colours
    ob = bpy.data.objects.new(name.capitalize(), me)
    bpy.context.collection.objects.link(ob)
    me.normals_split_custom_set_from_vertices(normals.tolist())
    # At most four bones a point.
    bones = sorted({b for p in pieces for b in p.bones})
    table = np.zeros((len(points), len(bones)))
    for p, a, b in zip(pieces, counts, counts[1:]):
        for bone, w in p.bones.items():
            table[a:b, bones.index(bone)] = w
    order = np.argsort(-table, axis=1)
    np.put_along_axis(table, order[:, 4:], 0.0, axis=1)
    table /= np.maximum(table.sum(1), 1e-9)[:, None]
    for i, bone in enumerate(bones):
        group = ob.vertex_groups.new(name=bone)
        for v in np.nonzero(table[:, i] > 0.002)[0]:
            group.add([int(v)], float(table[v, i]), "REPLACE")
    ob.shape_key_add(name="Basis")
    for shape in heads.SHAPES:
        moved = points.copy()
        for p, a, b in zip(pieces, counts, counts[1:]):
            if shape in p.shapes:
                moved[a:b] = p.shapes[shape]
        ob.shape_key_add(name=shape).data.foreach_set("co", moved.ravel())
    mat = bpy.data.materials.new("M_Folk_" + name)
    mat.use_backface_culling = True  # the toon light (LookToon) leaves two-sided materials alone
    mat.use_nodes = True
    tree = mat.node_tree
    bsdf = tree.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.9
    tex = tree.nodes.new("ShaderNodeTexImage")
    tex.image = picture(name.capitalize() + "-colour", colour, folder)
    tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bump = tree.nodes.new("ShaderNodeTexImage")
    bump.image = picture(name.capitalize() + "-normal", normal, folder)
    to = tree.nodes.new("ShaderNodeNormalMap")
    tree.links.new(bump.outputs["Color"], to.inputs["Color"])
    tree.links.new(to.outputs["Normal"], bsdf.inputs["Normal"])
    me.materials.append(mat)
    return ob


FOLK.update(LEADERS)


def shadow_of(person: Person, body_mesh: bpy.types.Object, pieces: list) -> bpy.types.Object:
    """What throws the person's shadow (people_import.gd draws it for the shadow only): the same shape, a little slimmer and in few
    triangles. The person's own skin throws none, so its toon light keeps clean edges instead of the shadow map's steps."""
    from scipy.spatial import cKDTree
    from folk_mesh import smooth_normals, thinned
    small = ("eye", "lash", "teeth", "tongue", "hollow", "rim", "brow", "bow", "lace", "tie", "cord", "cordtip", "button", "stripe", "skirt_line", "emblem", "pocket", "flap", "neckline", "tee", "glasses", "cap_patch", "cap_knob", "cap_edge", "brim_under", "brim_edge", "brim", "hand", "ear", "shoe_strap", "hem", "cuff",
             "bib", "bibpocket", "strap", "zip", "zip_pull", "bow_back", "sash", "waist", "collar_round", "sock_edge", "goggle", "goggle_glass", "strap_goggles", "placket", "beads", "beard",
             "frill", "ribbon", "ribbon_end", "satchel_strap", "bun_tie", "braid_tie", "pack_tie", "bow_tie", "hat_band",
             "ankle", "leg_lid")
    points, faces, counts, at = [], [], [], 0
    whole = np.array([v.co[:] for v in body_mesh.data.vertices])
    n = 0
    for p in pieces:
        k = len(p.points)
        if p.name.split(".")[0].rstrip("0123456789") not in small and by_default(p):
            shape = (p.points[p.thrower[0]], p.thrower[1]) if hasattr(p, "thrower") else (p.points, p.faces)  # hair of single locks: only what lies under them
            low, lf = thinned(*shape, max(24, int(len(p.faces) * getattr(p, "throws", 0.17))))
            # A top stands well back, so that its hem and its sleeves throw no stains on what is worn under them.
            deep = 0.013 if p.name.startswith("head") else 0.034 if p.name in ("top", "vest", "hood") else 0.020 if p.name in ("sleeves", "jeans", "shorts") or p.name.startswith("arm") else 0.006
            if hasattr(p, "slimmer"):  # its own, point by point
                deep = p.slimmer[cKDTree(whole[n:n + k]).query(low)[1]][:, None]
            low = low - smooth_normals(low, lf) * deep
            points.append(low)
            faces.append(lf + at)
            counts.append((n, k, low))
            at += len(low)
        n += k
    me = bpy.data.meshes.new(person.name.capitalize() + "_shadow")
    me.from_pydata(np.concatenate(points).tolist(), [], np.concatenate(faces).tolist())
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new(me.name, me)
    bpy.context.collection.objects.link(ob)
    names = [g.name for g in body_mesh.vertex_groups]
    groups = [ob.vertex_groups.new(name=g) for g in names]
    base = 0
    for start, k, low in counts:
        _, near = cKDTree(whole[start:start + k]).query(low)
        for i, j in enumerate(near):
            for g in body_mesh.data.vertices[start + int(j)].groups:
                groups[g.group].add([base + i], g.weight, "REPLACE")
        base += len(low)
    mat = bpy.data.materials.new("M_FolkShadow")
    me.materials.append(mat)
    return ob


def export(armature, meshes: list, glb: str) -> None:
    import room_paint
    bpy.ops.object.select_all(action="DESELECT")
    armature.select_set(True)
    for mesh in meshes:
        mesh.select_set(True)
    bpy.context.view_layer.objects.active = armature
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True, export_yup=True, export_materials="EXPORT", export_image_format="JPEG", export_jpeg_quality=90,
                              export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True, export_frame_step=1, export_anim_slide_to_zero=True, export_def_bones=False, export_skins=True,
                              export_all_influences=False, export_morph=True, export_morph_normal=False, export_morph_animation=False, export_vertex_color="ACTIVE", export_all_vertex_colors=False)
    room_paint.take_out_textures(glb, os.path.dirname(glb))


def sculpt(person: Person) -> list:
    """All of a person's pieces, in place."""
    pieces = person.clothes()
    if person.stout:
        body.filled_out(pieces, person.stout)
    spare = dict(triangles=640, edge=30, instep=True) if person.hands else {}  # clothes with more in them: fewer triangles where nobody looks
    hand = person.hand() if person.hand else body.hand(760) if person.hands else body.hand()
    for p in [hand] + body.shoes(person.shoe_high, style=person.shoes, **{**spare, **person.shoe_cut}):
        pieces += [p, p.mirrored(p.name[:-1] + "L" if p.name.endswith(".R") else p.name)]
    pieces += placed_head(person)
    layers.fitted(pieces, person)
    shaded(pieces, person)
    if person.hands:
        for p in pieces:
            if p.name.startswith("hair") or p.region not in ("skin", "fixed") and hasattr(p, "high"):
                p.faces = folk_mesh.mended(p.points, p.faces)
                if not p.name.startswith("hair"):
                    folk_mesh.parted(p)
    return pieces


def build(name: str, size: int, out: str, work: str, reuse: bool = False) -> None:
    person = FOLK[name]
    clock = time.time()

    def told(what: str) -> None:
        nonlocal clock
        print("FOLK %s: %s, %.0f s" % (name, what, time.time() - clock))
        clock = time.time()
    keep = os.path.join(work, name + ".pickle")
    if reuse and os.path.exists(keep):
        with open(keep, "rb") as f:
            pieces, person.hair, person.hairline = pickle.load(f)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        pieces = sculpt(person)
        cap = person.hair.cap
        person.hair.cap = None
        with open(keep, "wb") as f:
            pickle.dump((pieces, person.hair, person.hairline), f)
        person.hair.cap = cap
    told("sculpted")
    # Prints are painted in what makes their own colour on the part they lie on.
    on = lambda code, region: lin(code) / np.minimum(lin(person.colours[region]) / paint.level_of(region), 1.0) / paint.level_of(region)
    if person.print_codes:
        person.print_paint = tuple(on(c, person.print_on) for c in person.print_codes)
    person.sole_line = on(person.colours["shoes"], "trim")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    uvs = laid_flat(pieces, bool(person.hands))
    told("laid flat")
    colour, normal = paint.paint(pieces, uvs, size, person)
    normal = normal.reshape(size // 2, 2, size // 2, 2, 3).mean((1, 3))  # the folds are soft: half the size is enough, at a quarter of the memory
    told("painted")
    takes, ways = motion.read_takes(("idle", "idle_look", "walk"))
    tails = tail_bones(person)
    if not person.grown.plain:
        person.grown.grow(pieces)
    # Each choice's faces lie together: the game cuts out what somebody does not wear in one go (PeoplePaint).
    together = sorted(range(len(pieces)), key=lambda i: CHOICES.index(getattr(pieces[i], "choice", "")))
    pieces, uvs = [pieces[i] for i in together], [uvs[i] for i in together]
    mesh = joined(person, pieces, uvs, colour, normal, work)
    rig = keeper_kit.rig(name + "_rig", person.grown.bones(body.bones() + tails))
    shadow = shadow_of(person, mesh, pieces)
    for one in (mesh, shadow):
        one.parent = rig
        one.modifiers.new("Armature", "ARMATURE").object = rig
    motion.clips(rig, takes, ways, person.manner, person.grown, motion.stances.Touch(pieces), person.placed)
    told("moving")
    os.makedirs(out, exist_ok=True)
    glb = os.path.join(out, name + ".glb")
    export(rig, [mesh, shadow], glb)
    count = {}
    for p in pieces:
        k = p.name.split(".")[0].rstrip("0123456789")
        count[k] = count.get(k, 0) + len(p.faces)
    print("FOLK %s: %d triangles, %d points, %d bones, %.2f MB: %s" % (name, sum(count.values()), sum(len(p.points) for p in pieces), len(rig.data.bones), os.path.getsize(glb) / 1e6,
                                                               ", ".join("%s %d" % kv for kv in sorted(count.items(), key=lambda kv: -kv[1]))))


def main() -> None:
    parser = argparse.ArgumentParser(description="Builds the townsfolk's models.")
    parser.add_argument("--only", default=",".join(FOLK))
    parser.add_argument("--size", type=int, default=2048)
    parser.add_argument("--out", default=OUT)
    parser.add_argument("--work", default=os.path.join(ROOT, ".blend"))
    parser.add_argument("--reuse", action="store_true", help="paint and move the shapes of the last run again")
    a = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
    os.makedirs(a.work, exist_ok=True)
    for name in a.only.split(","):
        build(name, a.size, a.out, a.work, a.reuse)


if __name__ == "__main__":
    main()
