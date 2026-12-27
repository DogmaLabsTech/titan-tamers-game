"""What Abyssa needs on top of titan_kit.py:

- `outward(...)`: turns every closed piece of a part outward.
- `lowest_skin(...)`: a floater's ground check.
Front faces -Y, +X is the titan's own left, as in titan_kit.
"""

import bmesh


def outward(ob) -> None:
    """Turns every closed piece of a part's mesh outward by its signed volume: Blender's normal guess
    can turn a tube that folds on itself (a sharp lightning zigzag) inside out."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    seen: set = set()
    for f0 in bm.faces:
        if f0.index in seen:
            continue
        stack, island = [f0], []
        seen.add(f0.index)
        while stack:
            f = stack.pop()
            island.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in seen:
                        seen.add(g.index)
                        stack.append(g)
        volume = 0.0
        for f in island:
            vs = [v.co for v in f.verts]
            volume += sum(vs[0].dot(vs[i].cross(vs[i + 1])) for i in range(1, len(vs) - 1)) / 6
        if volume < 0:
            bmesh.ops.reverse_faces(bm, faces=island)
    bm.to_mesh(ob.data)
    bm.free()


def lowest_skin(rig, body, clips: list, floor: float = 0.008) -> float:
    """For a titan with no feet (a floater): poses every frame of every clip and returns the lowest
    point of the skinned body (not the hard parts, which join it in k.finish; the game test checks them); raises when it goes below `floor` metres (8 mm: the game's 4 weights a vertex can sit skin up to
    6 mm lower than Blender), so a
    bad pose fails the build."""
    import bpy
    scene = bpy.context.scene
    meshes = [body]  # the hard parts join the body only in k.finish: test_titan_motion's ground check covers them in the game
    active = rig.animation_data.action
    frame = scene.frame_current
    low = 1e9
    try:
        for name in clips:
            act = bpy.data.actions[name]
            rig.animation_data.action = act
            f0, f1 = (int(x) for x in act.frame_range)
            for f in range(f0, f1 + 1):
                scene.frame_set(f)
                graph = bpy.context.evaluated_depsgraph_get()
                for ob in meshes:
                    ev = ob.evaluated_get(graph)
                    me = ev.to_mesh()
                    co = min((ob.matrix_world @ v.co for v in me.vertices), key=lambda c: c.z, default=None)
                    ev.to_mesh_clear()
                    if co is None:
                        continue
                    if co.z < floor:
                        raise RuntimeError(f"lowest_skin: in '{name}' frame {f} {ob.name} at {tuple(round(c, 2) for c in co)} "
                                           f"is under {floor} m")
                    low = min(low, co.z)
    finally:
        rig.animation_data.action = active
        scene.frame_set(frame)
    return low
