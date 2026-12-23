class_name SkinKit
extends RefCounted
## Measures how near the tamer's skin comes to itself (tests/story/test_moves.gd: the hands past the
## body and the head; test_wall_stop.gd). Each skin point goes with the bone that carries most of
## it and moves rigidly with that bone. Not a test itself (check.sh runs only test_*.gd).

## Cell size (m) of the grids the body's points are kept in.
const CELL: float = 0.03
## A few of a hand's points (thin_points) are kept no two nearer than this (m).
const THIN_STEP: float = 0.006


## The tamer's skinned body under `sk`.
static func skinned_body(sk: Skeleton3D) -> MeshInstance3D:
	for node: Node in sk.find_children("*", "MeshInstance3D", true, false):
		var mi: MeshInstance3D = node as MeshInstance3D
		if mi.skin != null and mi.mesh != null:
			return mi
	return null


## Which of point i's bone slots carries most of it.
static func heaviest(weights: PackedFloat32Array, per: int, i: int) -> int:
	var best: int = 0
	for k: int in per:
		if weights[i * per + k] > weights[i * per + best]:
			best = k
	return best


## The name of the bone that carries most of point i.
static func bone_name_of(sk: Skeleton3D, skin: Skin, joints: PackedInt32Array, weights: PackedFloat32Array, per: int,
		i: int) -> String:
	var bind: int = joints[i * per + heaviest(weights, per, i)]
	return skin.get_bind_name(bind) if skin.get_bind_name(bind) != &"" else sk.get_bone_name(skin.get_bind_bone(bind))


static func bone_of(sk: Skeleton3D, skin: Skin, bind: int) -> Transform3D:
	var bone: int = sk.find_bone(skin.get_bind_name(bind)) if skin.get_bind_name(bind) != &"" else skin.get_bind_bone(bind)
	return sk.get_bone_global_pose(bone)


## The skin points carried mostly by `bones`, as [bind, point at rest]. A model keeps a copy of a point
## for each face corner with its own normal or colour; each place is given once per bind (the copies
## lie at no other distance from anything, and measuring them all takes most of a check's 2 minutes).
static func skin_points(sk: Skeleton3D, body: MeshInstance3D, bones: Array[String]) -> Array[Array]:
	var arrays: Array = body.mesh.surface_get_arrays(0)
	var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var joints: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
	var weights: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
	var per: int = joints.size() / verts.size()
	var out: Array[Array] = []
	var given: Dictionary[int, Dictionary] = {}
	for i: int in verts.size():
		if bone_name_of(sk, body.skin, joints, weights, per, i) in bones:
			var bind: int = joints[i * per + heaviest(weights, per, i)]
			if not given.has(bind):
				given[bind] = {}
			if not given[bind].has(verts[i]):
				given[bind][verts[i]] = true
				out.append([bind, verts[i]])
	return out


## Every skin point as posed now, blended by all its bones as the game draws it (in the skeleton's space).
static func posed_skin(sk: Skeleton3D, body: MeshInstance3D) -> PackedVector3Array:
	var arrays: Array = body.mesh.surface_get_arrays(0)
	var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var joints: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
	var weights: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
	var per: int = joints.size() / verts.size()
	var moved: Array[Transform3D] = []
	for bind: int in body.skin.get_bind_count():
		moved.append(bone_of(sk, body.skin, bind) * body.skin.get_bind_pose(bind))
	var out := PackedVector3Array()
	out.resize(verts.size())
	for i: int in verts.size():
		var at := Vector3.ZERO
		for k: int in per:
			if weights[i * per + k] > 0.0:
				at += moved[joints[i * per + k]] * verts[i] * weights[i * per + k]
		out[i] = at
	return out


## A few of `points` ([bind, point at rest]): each kept only when no point already kept on its bind
## lies within THIN_STEP of it, so every point lies within THIN_STEP of a kept one.
static func thin_points(points: Array) -> Array:
	var out: Array = []
	for point: Array in points:
		var near: bool = false
		for kept: Array in out:
			if kept[0] == point[0] and (kept[1] as Vector3).distance_to(point[1] as Vector3) < THIN_STEP:
				near = true
				break
		if not near:
			out.append(point)
	return out


## How far (m) the furthest of `points` lies from the nearest of `few` on the same bind.
static func thin_spare(points: Array, few: Array) -> float:
	var spare: float = 0.0
	for point: Array in points:
		var near: float = INF
		for kept: Array in few:
			if kept[0] == point[0]:
				near = minf(near, (kept[1] as Vector3).distance_to(point[1] as Vector3))
		spare = maxf(spare, near)
	return spare


## Per bind of `bones`, a grid (CELL) of the skin points it carries most, in that bone's own space
## (they move rigidly with it).
static func skin_grids(sk: Skeleton3D, body: MeshInstance3D, bones: Array[String]) -> Dictionary[int, Dictionary]:
	var grids: Dictionary[int, Dictionary] = {}
	for point: Array in skin_points(sk, body, bones):
		var bind: int = point[0]
		var at: Vector3 = body.skin.get_bind_pose(bind) * (point[1] as Vector3)
		if not grids.has(bind):
			grids[bind] = {}
		var cell: Vector3i = Vector3i((at / CELL).floor())
		# A packed array is a value: add to a copy and put it back.
		var points: PackedVector3Array = grids[bind].get(cell, PackedVector3Array())
		points.append(at)
		grids[bind][cell] = points
	return grids


## The smallest gap (m) between the `hand` skin points and the `grids`' as posed now (INF when
## none is within a cell or so).
static func skin_gap(sk: Skeleton3D, skin: Skin, hand: Array, grids: Dictionary[int, Dictionary]) -> float:
	var into: Dictionary[int, Transform3D] = {}
	# The room each grid can answer for (its cells and one more each way, and a hair for rounding): a
	# point outside it has no filled cell beside it, so that grid is not searched.
	var rooms: Dictionary[int, AABB] = {}
	for bind: int in grids:
		into[bind] = bone_of(sk, skin, bind).affine_inverse()
		var room := AABB()
		for cell: Vector3i in grids[bind]:
			var box := AABB(Vector3(cell) * CELL, Vector3.ONE * CELL)
			room = room.merge(box) if room.has_volume() else box
		rooms[bind] = room.grow(CELL * 1.01)
	var skinned: Dictionary[int, Transform3D] = {}
	var nearest: float = INF
	for point: Array in hand:
		if not skinned.has(point[0]):
			skinned[point[0]] = bone_of(sk, skin, point[0]) * skin.get_bind_pose(point[0])
		var at: Vector3 = skinned[point[0]] * (point[1] as Vector3)
		for bind: int in grids:
			var local: Vector3 = into[bind] * at
			if not rooms[bind].has_point(local):
				continue
			var cell: Vector3i = Vector3i((local / CELL).floor())
			for x: int in range(-1, 2):
				for y: int in range(-1, 2):
					for z: int in range(-1, 2):
						var cell_points: Variant = grids[bind].get(cell + Vector3i(x, y, z))
						if cell_points == null:
							continue
						for p: Vector3 in cell_points as PackedVector3Array:
							nearest = minf(nearest, p.distance_to(local))
	return nearest


## Each bone's local turn and place now, to put back later with restore().
static func keep_pose(sk: Skeleton3D) -> Array:
	var turned: Array[Quaternion] = []
	var placed: PackedVector3Array = PackedVector3Array()
	for bone: int in sk.get_bone_count():
		turned.append(sk.get_bone_pose_rotation(bone))
		placed.append(sk.get_bone_pose_position(bone))
	return [turned, placed]


static func restore(sk: Skeleton3D, kept: Array) -> void:
	var turned: Array[Quaternion] = kept[0]
	var placed: PackedVector3Array = kept[1]
	for bone: int in turned.size():
		sk.set_bone_pose_rotation(bone, turned[bone])
		sk.set_bone_pose_position(bone, placed[bone])
