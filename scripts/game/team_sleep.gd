class_name TeamSleep
extends SkeletonModifier3D
## Puts a titan to sleep: its eyes are shut (their parts pressed into one soft dark line each, the ends curving up), its
## mouth is closed, and its head hangs. The models have no lids of their own; one that blinks in its idle move (Voltjaw, say) is
## kept from it.

## The head hangs this much (radians), the neck and the head half each.
const BOW: float = 0.5
const EYES: Array[String] = [LookToon.EYE, LookToon.EYE_STILL]
const MOUTHS: Array[String] = ["M_Mouth", "M_Tongue"]
## Their eyes are lamps, behind glass or many: they only hang their heads.
const NEVER: Array[String] = ["rockcor", "rockceen", "hackerlord", "hackeen", "diamondknite", "darklord", "splashfin", "galeshark"]

## A sleeping copy of each mesh, kept: it is the same for every copy of a titan.
static var _shut: Dictionary[Mesh, ArrayMesh] = {}
static var _lash: StandardMaterial3D

## How far this one's head hangs (radians).
var bow: float = BOW


## Call it before the model gets its toon look (TeamStudio.dress).
static func put(model: Node3D, id: String) -> void:
	if not NEVER.has(id):
		for found: Node in model.find_children("*", "MeshInstance3D", true, false):
			var mesh := found as MeshInstance3D
			if mesh.mesh is ArrayMesh:
				if not _shut.has(mesh.mesh):
					_shut[mesh.mesh] = _close(mesh.mesh as ArrayMesh)
				mesh.mesh = _shut[mesh.mesh]
	for bones: Node in model.find_children("*", "Skeleton3D", true, false):
		var nod := TeamSleep.new()
		nod.name = "Sleep"
		nod.bow = minf(BOW, TitanGaze.ALL_HEAD.get(id, BOW))
		bones.add_child(nod)


func _process_modification_with_delta(_delta: float) -> void:
	var bones: Skeleton3D = get_skeleton()
	var head: int = bones.find_bone("head")
	var before: Transform3D = bones.get_bone_global_pose(head) if head >= 0 else Transform3D.IDENTITY
	for part: String in ["neck", "head"]:
		var at: int = bones.find_bone(part)
		if at >= 0:
			var pose: Transform3D = bones.get_bone_global_pose(at)
			bones.set_bone_global_pose(at, Transform3D(Basis(Vector3.RIGHT, bow / 2.0) * pose.basis, pose.origin))
	if head >= 0:
		TitanModel.carry_loose(bones, head, before)
	for side: String in ["L", "R"]:
		var lash: int = bones.find_bone("lash." + side)
		if lash >= 0:  # the line it blinks with stays folded away, and the shut eye stays where it is
			var eye: int = bones.find_bone("eye." + side)
			bones.set_bone_pose(eye, bones.get_bone_rest(eye))
			bones.set_bone_pose_scale(lash, Vector3.ONE * 0.01)


static func _is_eye(name: String) -> bool:
	return EYES.has(name) or LookToon.EYE_PARTS.has(name)


static func _close(whole: ArrayMesh) -> ArrayMesh:
	if _lash == null:
		_lash = StandardMaterial3D.new()
		_lash.resource_name = "TeamLash"
		_lash.albedo_color = Color(0.10, 0.06, 0.08)
		_lash.roughness = 1.0
	var parts: Array[Array] = []
	var names: Array[String] = []
	for s: int in whole.get_surface_count():
		parts.append(whole.surface_get_arrays(s))
		names.append(whole.surface_get_material(s).resource_name if whole.surface_get_material(s) != null else "")
	var eyes: Array[AABB] = [_box(parts, names, -1.0), _box(parts, names, 1.0)]
	var made := ArrayMesh.new()
	for s: int in parts.size():
		var points: PackedVector3Array = parts[s][Mesh.ARRAY_VERTEX]
		var eye: bool = _is_eye(names[s])
		if eye:
			for i: int in points.size():
				points[i] = _pressed(points[i], eyes[1 if points[i].x > 0.0 else 0], 0.09, 0.5)
		elif MOUTHS.has(names[s]):
			var mouth: AABB = _around(points)
			for i: int in points.size():
				points[i] = _pressed(points[i], mouth, 0.12, 0.35)
		parts[s][Mesh.ARRAY_VERTEX] = points
		made.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, parts[s], [], {}, whole.surface_get_format(s) & Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS)
		made.surface_set_material(s, _lash if eye else whole.surface_get_material(s))
	return made


## A point of an eye (or a mouth) pressed onto a line across its middle, `thick` of it high, curving up at both ends.
static func _pressed(p: Vector3, box: AABB, thick: float, curve: float) -> Vector3:
	var middle: Vector3 = box.get_center()
	var across: float = (p.x - middle.x) / maxf(box.size.x / 2.0, 0.0001)
	return Vector3(p.x, middle.y + box.size.y * (curve * (across * across * 0.5 - 0.4)) + (p.y - middle.y) * thick, p.z)


## The space the eye on one side (the sign of x) takes.
static func _box(parts: Array[Array], names: Array[String], side: float) -> AABB:
	var all := PackedVector3Array()
	for s: int in parts.size():
		if _is_eye(names[s]):
			for p: Vector3 in parts[s][Mesh.ARRAY_VERTEX] as PackedVector3Array:
				if p.x * side >= 0.0:
					all.append(p)
	return _around(all)


static func _around(points: PackedVector3Array) -> AABB:
	if points.is_empty():
		return AABB()
	var box := AABB(points[0], Vector3.ZERO)
	for p: Vector3 in points:
		box = box.expand(p)
	return box
