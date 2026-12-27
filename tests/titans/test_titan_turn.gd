extends GameTest
## What happens to a titan when a fight turns its head (TitanGaze, up to MOST_SIDE and MOST_UP): the loose parts that
## rest on it (the "drop." bones: Driplet's splash, Magmite's drips) stay where they rest, and Magmite, who is all
## head, turns as one soft thing: its mouth stays under its eyes and its skin is not dragged into a smear.

## How far (metres) a loose drop may drift from the skin it rests on.
const DRIFT: float = 0.012
## How far (metres) its mouth may shift against its eyes.
const FACE_APART: float = 0.01
## How much longer than in the plain move an edge of the skin may get (edges over SHORT metres, all but a few of them).
const STRETCH: float = 2.25
const SHORT: float = 0.006
## [side, up]: a share of the furthest turn.
const TURNS: Array[Vector2] = [Vector2(1, 0), Vector2(-1, 0), Vector2(1, 1), Vector2(-1, -1), Vector2(0, 1), Vector2(0, -1)]

var _points: Array = []
## How much of each of those points goes with the head (0 to 1).
var _with_head: PackedFloat32Array = []


func run() -> void:
	var loose: int = 0
	for file: String in DirAccess.get_files_at(LookToon.TITANS):
		if file.get_extension() == "glb":
			loose += int(await _drops_stay(file.get_basename()))
	check(loose >= 2, "titans with loose drops were turned (%d)" % loose)
	await _one_face("magmite")


func _stand(id: String) -> TitanModel:
	var model := TitanModel.new()
	root.add_child(model)
	check(model.load_titan(id) == OK, "%s loads" % id)
	return model


func _bones(model: TitanModel) -> Skeleton3D:
	return model.find_children("*", "Skeleton3D", true, false).front() as Skeleton3D


## The skeleton as TitanGaze leaves it, the head turned all the way (`turn` a share of it).
func _turn(model: TitanModel, gaze: TitanGaze, turn: Vector2) -> void:
	var bones: Skeleton3D = _bones(model)
	var head: Vector3 = (bones.global_transform * bones.get_bone_global_pose(gaze._head)).origin
	var way: Vector3 = Basis(Vector3.UP, turn.x * deg_to_rad(TitanGaze.MOST_SIDE)) * Basis(Vector3.RIGHT, -turn.y * deg_to_rad(TitanGaze.MOST_UP)) * Vector3.BACK
	gaze.target = head + model.global_basis.orthonormalized() * way * 50.0
	gaze._side = 0.0
	gaze._up = 0.0
	gaze._share = 1.0
	gaze._process_modification_with_delta(10.0)


## Every bone back where the move has it (in a game the skeleton does that itself after each frame).
func _unturn(bones: Skeleton3D, was: Array[Transform3D]) -> void:
	for bone: int in was.size():
		bones.set_bone_pose(bone, was[bone])


func _own(bones: Skeleton3D) -> Array[Transform3D]:
	var out: Array[Transform3D] = []
	for bone: int in bones.get_bone_count():
		out.append(bones.get_bone_pose(bone))
	return out


## Each loose drop against the skin nearest to it: where it rests in it before the turn, it rests after it. It goes with the head, so
## that is the skin that goes all the way with the head: Driplet's splash, which its drops hide in, and not the brow under it, which
## stays half behind with the body.
func _drops_stay(id: String) -> bool:
	var model: TitanModel = _stand(id)
	var bones: Skeleton3D = _bones(model)
	var drops: PackedInt32Array = []
	if bones != null and bones.find_bone(TitanGaze.HEAD) >= 0:
		for bone: int in bones.get_bone_count():
			if bones.get_bone_name(bone).begins_with(TitanModel.LOOSE):
				drops.append(bone)
	if drops.is_empty():
		model.queue_free()
		return false
	var gaze := TitanGaze.new()
	bones.add_child(gaze)
	gaze.find_bones()
	_read_skin(model, bones, drops)
	for at: float in [0.0, 0.7, 1.6]:
		for turn: Vector2 in TURNS:
			model.hold(TitanModel.IDLE, at)
			var move: Array[Transform3D] = _own(bones)
			var before: PackedVector3Array = _posed(bones)
			var rest: Array = drops.duplicate()
			var near: Array[PackedInt32Array] = []
			for i: int in drops.size():
				rest[i] = bones.get_bone_global_pose(drops[i]).origin
				near.append(_nearest(before, rest[i], 12, 0.95))
			_turn(model, gaze, turn)
			var after: PackedVector3Array = _posed(bones)
			var worst: float = 0.0
			for i: int in drops.size():
				var drop: Vector3 = bones.get_bone_global_pose(drops[i]).origin
				for p: int in near[i]:
					worst = maxf(worst, absf(drop.distance_to(after[p]) - (rest[i] as Vector3).distance_to(before[p])))
			check(worst <= DRIFT, "%s: its loose drops stay where they rest when it turns its head %s (%.1f cm off, %.1f s into idle)" % [id, turn, worst * 100.0, at])
			_unturn(bones, move)
	model.queue_free()
	await process_frame
	return true


func _one_face(id: String) -> void:
	var model: TitanModel = _stand(id)
	var bones: Skeleton3D = _bones(model)
	var gaze := TitanGaze.new()
	bones.add_child(gaze)
	check(gaze.find_bones(), "%s has a head to turn" % id)
	_read_skin(model, bones, [])
	var edges: PackedInt32Array = _edges(model)
	for turn: Vector2 in TURNS:
		model.hold(TitanModel.IDLE, 0.7)
		var move: Array[Transform3D] = _own(bones)
		var before: PackedVector3Array = _posed(bones)
		var was: Vector3 = _under(bones)
		_turn(model, gaze, turn)
		check(absf(gaze.turned().x) > 0.6 or turn.x == 0.0, "%s turned (%.2f)" % [id, gaze.turned().x])
		check(_under(bones).distance_to(was) <= FACE_APART, "%s: its mouth stays under its eyes, head turned %s (%.1f cm off)" % [id, turn, _under(bones).distance_to(was) * 100.0])
		var after: PackedVector3Array = _posed(bones)
		var longer: PackedFloat32Array = []
		for e: int in range(0, edges.size(), 2):
			var old: float = before[edges[e]].distance_to(before[edges[e + 1]])
			if old > SHORT:
				longer.append(after[edges[e]].distance_to(after[edges[e + 1]]) / old)
		longer.sort()
		var most: float = longer[int(longer.size() * 0.998)]
		check(most <= STRETCH, "%s: its skin is not dragged out, head turned %s (%.2f times as long)" % [id, turn, most])
		_unturn(bones, move)
	model.queue_free()
	await process_frame


## Where its mouth is as its left eye sees it.
func _under(bones: Skeleton3D) -> Vector3:
	return bones.get_bone_global_pose(bones.find_bone("eye.L")).affine_inverse() * bones.get_bone_global_pose(bones.find_bone("mouth")).origin


## The skin's points with the bones that move them; a point that rides one of the bones in `without` is left out (INF).
func _read_skin(model: TitanModel, bones: Skeleton3D, without: PackedInt32Array) -> void:
	_points = []
	_with_head = []
	var headed: Dictionary[int, bool] = {}
	var head: int = bones.find_bone(TitanGaze.HEAD)
	for bone: int in bones.get_bone_count():
		var at: int = bone
		while at >= 0 and at != head:
			at = bones.get_bone_parent(at)
		headed[bone] = at == head
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		var mesh := node as MeshInstance3D
		var names: PackedInt32Array = []
		for b: int in mesh.skin.get_bind_count():
			var bone: int = mesh.skin.get_bind_bone(b)
			names.append(bone if bone >= 0 else bones.find_bone(mesh.skin.get_bind_name(b)))
		for s: int in mesh.mesh.get_surface_count():
			var arrays: Array = mesh.mesh.surface_get_arrays(s)
			var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var by: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
			var much: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
			var per: int = by.size() / at.size()
			for v: int in at.size():
				var moved: Array = []
				var share: float = 0.0
				for w: int in per:
					if much[v * per + w] > 0.0:
						var bind: int = by[v * per + w]
						if names[bind] in without:
							moved = []
							break
						moved.append([names[bind], mesh.skin.get_bind_pose(bind) * at[v], much[v * per + w]])
						share += much[v * per + w] if headed[names[bind]] else 0.0
				_points.append(moved)
				_with_head.append(share)


func _posed(bones: Skeleton3D) -> PackedVector3Array:
	var poses: Array[Transform3D] = []
	for bone: int in bones.get_bone_count():
		poses.append(bones.get_bone_global_pose(bone))
	var out: PackedVector3Array = []
	for moved: Array in _points:
		var at := Vector3.ZERO if not moved.is_empty() else Vector3.INF
		for one: Array in moved:
			at += poses[one[0]] * (one[1] as Vector3) * one[2]
		out.append(at)
	return out


## The skin points nearest to a place, of those that go at least `with_head` with the head.
func _nearest(points: PackedVector3Array, place: Vector3, count: int, with_head: float = 0.0) -> PackedInt32Array:
	var far: Array = []
	for i: int in points.size():
		if points[i].is_finite() and _with_head[i] >= with_head:
			far.append([points[i].distance_squared_to(place), i])
	far.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	var out: PackedInt32Array = []
	for i: int in count:
		out.append(far[i][1])
	return out


## Every edge of the first surface (the skin itself), as pairs of points.
func _edges(model: TitanModel) -> PackedInt32Array:
	var mesh: Mesh = (model.find_children("*", "MeshInstance3D", true, false).front() as MeshInstance3D).mesh
	var index: PackedInt32Array = mesh.surface_get_arrays(0)[Mesh.ARRAY_INDEX]
	var out: PackedInt32Array = []
	for i: int in range(0, index.size(), 3):
		out.append_array([index[i], index[i + 1], index[i + 1], index[i + 2]])
	return out
