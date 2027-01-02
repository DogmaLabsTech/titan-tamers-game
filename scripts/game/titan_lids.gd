class_name TitanLids
extends RefCounted
## Closes a titan's eyes for its picture (PortraitTaker): asleep when it is worn out, or happily when it has just
## been given something. The models have no lids, but their eyes are parts of their own (M_Iris, M_Eye ...): those
## are drawn in the skin's colour, with one soft line across (assets/game/menu/lash.gdshader). Some titans
## have each eye in one part, painted by its corners' colours (LookToon.EYE).

const LASH: String = "res://assets/game/menu/lash.gdshader"
const SKIN: String = "M_Body"
## The parts that become the lid, and those that go.
const EYES: Array[String] = ["M_Iris", "M_IrisRing", "M_Eye", "M_EyeDark", "M_EyeWhite", "M_White", LookToon.EYE, LookToon.EYE_STILL]
const INSIDE: Array[String] = ["M_Pupil", "M_Glint"]
## Their eyes are lamps, many, or not like this.
const NEVER: Array[String] = ["rockcor", "rockceen", "hackerlord", "hackeen", "diamondknite", "darklord", "splashfin", "galeshark"]


static func can_close(id: String) -> bool:
	return not NEVER.has(id)


## Closes the eyes under `model` (already in its toon look). False when it finds none.
static func close(model: Node3D, happy: bool) -> bool:
	var done: bool = false
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		done = _close_on(node as MeshInstance3D, happy) or done
	return done


static func _close_on(whole: MeshInstance3D, happy: bool) -> bool:
	var eyes: Array[int] = []
	var skin: int = -1
	for s: int in whole.mesh.get_surface_count():
		var own: String = whole.mesh.surface_get_material(s).resource_name
		if own == SKIN:
			skin = s
		elif EYES.has(own):
			eyes.append(s)
		elif INSIDE.has(own):
			MenuIcon.wear(whole, s, _gone())
	if eyes.is_empty() or skin < 0:
		return false
	var parts: Array[Array] = []
	for s: int in eyes:
		var arrays: Array = whole.mesh.surface_get_arrays(s)
		if whole.mesh.surface_get_material(s).resource_name in [LookToon.EYE, LookToon.EYE_STILL]:
			arrays[Mesh.ARRAY_COLOR] = null  # the eye's paint: a lid has the skin's
		parts.append(arrays)
		MenuIcon.wear(whole, s, _gone())
	var boxes: Array[AABB] = [_box(parts, -1.0), _box(parts, 1.0)]
	var body: Array = whole.mesh.surface_get_arrays(skin)
	var paint: Vector2 = _skin_by(body, boxes[1])
	var lids := ArrayMesh.new()
	for arrays: Array in parts:
		var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var on_lid := PackedVector2Array()
		var one_colour := PackedVector2Array()
		one_colour.resize(points.size())
		one_colour.fill(paint)
		for p: Vector3 in points:
			var box: AABB = boxes[1 if p.x > 0.0 else 0]
			var off: Vector3 = (p - box.get_center()) / (box.size / 2.0).max(Vector3.ONE * 0.001)
			on_lid.append(Vector2(off.x, off.y))
		arrays[Mesh.ARRAY_TEX_UV] = one_colour
		arrays[Mesh.ARRAY_TEX_UV2] = on_lid
		arrays[Mesh.ARRAY_TANGENT] = null
		lids.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var shown := MeshInstance3D.new()
	shown.name = "Lids"
	shown.mesh = lids
	shown.skin = whole.skin
	shown.transform = whole.transform
	whole.add_sibling(shown)
	shown.skeleton = whole.skeleton
	var look := whole.get_active_material(skin).duplicate() as Material
	if look is ShaderMaterial:
		(look as ShaderMaterial).set_shader_parameter(&"use_normal_map", false)
	var line := ShaderMaterial.new()
	line.shader = load(LASH) as Shader
	line.set_shader_parameter(&"happy", happy)
	look.next_pass = line
	for s: int in lids.get_surface_count():
		MenuIcon.wear(shown, s, look)
	return true


## The space the eye on one side of the face takes (side: -1 or 1).
static func _box(parts: Array[Array], side: float) -> AABB:
	var box := AABB()
	var first: bool = true
	for arrays: Array in parts:
		for p: Vector3 in arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array:
			if p.x * side > 0.0:
				box = AABB(p, Vector3.ZERO) if first else box.expand(p)
				first = false
	return box


## Where on its texture the skin just above an eye is painted.
static func _skin_by(body: Array, eye: AABB) -> Vector2:
	var points: PackedVector3Array = body[Mesh.ARRAY_VERTEX]
	var brow: Vector3 = eye.get_center() + Vector3(0.0, eye.size.y * 0.95, eye.size.z * 0.3)
	var best: int = 0
	for i: int in points.size():
		if points[i].distance_squared_to(brow) < points[best].distance_squared_to(brow):
			best = i
	return (body[Mesh.ARRAY_TEX_UV] as PackedVector2Array)[best]


## A look that draws nothing.
static func _gone() -> ShaderMaterial:
	var nothing := ShaderMaterial.new()
	nothing.shader = load(LASH) as Shader
	nothing.set_shader_parameter(&"wide", 0.0)
	return nothing
