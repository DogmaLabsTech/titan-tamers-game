"""Builds the plain block-outs the look test sets beside a finished titan (assets/titans/compare/<id>-old.glb): a grey
body, head, arms and legs with a slow `idle`, about as tall as the titan it stands beside.

Run from the repo root: blender -b --factory-startup -P scripts/titans/blender/build_block_outs.py
"""

import os

import bpy

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "assets", "titans", "compare")
TALL = {"diamondknite": 1.6, "drageen": 1.5}
## (centre x, height, front; half sizes), as shares of the height; the front is -y in Blender.
PARTS = [((0, 0.42, 0), (0.2, 0.24, 0.17)), ((0, 0.8, 0.02), (0.17, 0.18, 0.17)), ((0.25, 0.46, 0), (0.07, 0.17, 0.07)),
         ((-0.25, 0.46, 0), (0.07, 0.17, 0.07)), ((0.11, 0.11, 0), (0.08, 0.11, 0.1)), ((-0.11, 0.11, 0), (0.08, 0.11, 0.1))]


def build(name: str, tall: float) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    grey = bpy.data.materials.new("BlockOut")
    grey.use_nodes = True
    grey.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.42, 0.44, 0.5, 1.0)
    grey.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
    made = []
    for (x, up, front), (rx, rup, rfront) in PARTS:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, location=(x * tall, -front * tall, up * tall))
        ob = bpy.context.object
        ob.scale = (rx * tall, rfront * tall, rup * tall)
        ob.data.materials.append(grey)
        made.append(ob)
    bpy.ops.object.select_all(action="SELECT")
    bpy.context.view_layer.objects.active = made[0]
    bpy.ops.object.join()
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.shade_smooth()
    body = bpy.context.object
    body.name = "BlockOut"
    bpy.context.scene.cursor.location = (0, 0, 0)
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
    for frame, size in ((1, 1.0), (30, 1.02), (60, 1.0)):
        body.scale = (1.0, 1.0, size)
        body.keyframe_insert("scale", frame=frame)
    body.animation_data.action.name = "idle"
    bpy.context.scene.frame_end = 60
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, name + "-old.glb"), export_format="GLB", use_selection=True, export_yup=True)


for titan, height in TALL.items():
    build(titan, height)
