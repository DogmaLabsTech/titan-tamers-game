"""The bones the game's people stand on, in headless Blender: the tamer's names and places, for build_people.py.
Blender axes (the body faces +y, Godot's -z)."""

import bpy
import tamer_body as body
from mathutils import Vector


def bones() -> list:
    """The tamer's bones (build_tamer.BONES) a person's parts are weighted to: name, head, tail, parent,
    connected (at the tamer's size)."""
    bones = [("root", (0, 0, 0), (0, 0.25, 0), None, False),
             ("hips", (0, 0, body.HIP_Z), (0, 0, 0.92), "root", False),
             ("spine", (0, 0, 0.92), (0, 0, 1.08), "hips", True),
             ("chest", (0, 0, 1.08), (0, 0, 1.27), "spine", True),
             ("neck", (0, 0, 1.27), (0, 0, 1.34), "chest", True),
             ("head", (0, 0, 1.34), (0, 0, 1.6), "neck", True)]
    wx, _wy, wz = body.WRIST
    for s, t in ((-1.0, "L"), (1.0, "R")):
        bones += [
            ("thigh." + t, (s * body.HIP_X, 0, body.HIP_Z), (s * body.HIP_X, 0, body.KNEE_Z), "hips", False),
            ("shin." + t, (s * body.HIP_X, 0, body.KNEE_Z), (s * body.HIP_X, 0, body.ANKLE_Z), "thigh." + t, True),
            ("foot." + t, (s * body.HIP_X, 0, body.ANKLE_Z), (s * body.HIP_X, 0.15, body.ANKLE_Z), "shin." + t, True),
            ("upper_arm." + t, tuple(body.mirror(body.SHOULDER, s)), tuple(body.mirror(body.ELBOW, s)), "chest", False),
            ("forearm." + t, tuple(body.mirror(body.ELBOW, s)), tuple(body.mirror(body.WRIST, s)), "upper_arm." + t, True),
            ("hand." + t, tuple(body.mirror(body.WRIST, s)), (s * wx, 0, wz - 0.075), "forearm." + t, True),
            ("fingers." + t, (s * (wx + 0.003), 0, wz - 0.076), (s * (wx + 0.003), 0, wz - 0.15), "hand." + t, False),
            ("thumb." + t, (s * (wx - 0.008), 0.03, wz - 0.03), (s * (wx - 0.02), 0.056, wz - 0.075), "hand." + t, False),
        ]
    return bones


def rig(name: str, joints: list) -> bpy.types.Object:
    """An armature of `joints` (as bones() lists them), turned by quaternions."""
    data = bpy.data.armatures.new(name)
    ob = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    for bone, head, tail, parent, connected in joints:
        eb = data.edit_bones.new(bone)
        eb.head, eb.tail = head, tail
        eb.use_deform = bone != "root"
        if parent:
            eb.parent = data.edit_bones[parent]
            eb.use_connect = connected
    for eb in data.edit_bones:
        eb.align_roll(Vector((0.0, 1.0, 0.0)) if abs(eb.vector.normalized().z) > 0.7 else Vector((0.0, 0.0, 1.0)))
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in ob.pose.bones:
        pb.rotation_mode = "QUATERNION"
    return ob
