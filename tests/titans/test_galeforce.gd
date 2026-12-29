extends "res://tests/titans/test_titan_whole.gd"
## Galeforce is a tornado with a face laid on it (scripts/titans/blender/build_galeforce.py): its face is never without eyes, not even in the
## frame where the drawn line of a hurt takes the eye's place; it blinks by itself, shortly; the loops of wind round its waist and tail always run
## the same way round, and go back only inside it, where nobody sees them; it spins round twice in its attack and ends looking ahead; and worn out in a
## fight it still hovers over the ground.

const ID: String = "galeforce"
## An eye counts as seen from this share of its height on, its drawn line from this share of its size on.
const SEEN: float = 0.3
const DRAWN: float = 0.9
const RUNNING: Array[String] = ["wind.1", "wind.2", "wind.3", "wind.4"]
## So many points of a loop may show on its way back (a leaf's edge between two of the skin's triangles).
const MOST_SEEN: int = 2


func run() -> void:
	var model: TitanModel = _stand(ID)
	_keeps_its_eyes(model)
	_winds_one_way(model)
	_spins_twice(model)
	model.queue_free()
	await process_frame
	await _hovers_worn_out()


## Halfway between two frames too: the game plays its moves at any speed.
func _keeps_its_eyes(model: TitanModel) -> void:
	var bones: Skeleton3D = _bones(model)
	var painted: Array[String] = []
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		for s: int in (node as MeshInstance3D).mesh.get_surface_count():
			painted.append((node as MeshInstance3D).mesh.surface_get_material(s).resource_name)
	check(LookToon.EYE_STILL in painted and LookToon.EYE not in painted, "%s: the shader does not blink its eyes too" % ID)
	for move: StringName in model.animation_player().get_animation_list():
		var halves: int = _frames(model, move) * 2
		for side: String in ["L", "R"]:
			var shut: int = 0
			var bare: int = 0
			for half: int in halves + 1:
				model.hold(move, half * STEP * 0.5)
				var eye: float = bones.get_bone_pose_scale(bones.find_bone("eye." + side)).y
				var line: float = bones.get_bone_pose_scale(bones.find_bone("lash." + side)).y
				if move == TitanModel.IDLE:
					shut += int(eye < SEEN)
					bare += int(eye < 0.08 or line > 0.1)
				else:
					shut += int(line > DRAWN)
					bare += int(eye < SEEN and line < DRAWN)
			check(bare == 0, "%s: its face has its %s eye all through its %s (%d half frames without)" % [ID, side, move, bare])
			if move == TitanModel.IDLE:
				check(shut >= 4 and shut <= 20, "%s: its %s eye blinks as it idles (shut in %d half frames of %d)" % [ID, side, shut, halves])
			elif move == &"hit":
				check(shut >= 10, "%s: its %s eye is squeezed shut when it is hit (%d half frames)" % [ID, side, shut])


func _winds_one_way(model: TitanModel) -> void:
	var bones: Skeleton3D = _bones(model)
	_read_skin(model, bones, [])
	var skin: PackedInt32Array = (model.find_children("*", "MeshInstance3D", true, false).front() as MeshInstance3D).mesh.surface_get_arrays(0)[Mesh.ARRAY_INDEX]
	for move: StringName in [TitanModel.IDLE, TitanFigure.WALK]:
		for loop: String in RUNNING:
			var bone: int = bones.find_bone(loop)
			check(bone >= 0, "%s has the loop %s" % [ID, loop])
			if bone < 0:
				continue
			var own: Array[int] = []
			for i: int in _points.size():
				if _points[i].size() == 1 and _points[i][0][0] == bone:
					own.append(i)
			check(own.size() > 100, "%s: %s has its points (%d)" % [ID, loop, own.size()])
			var ran: float = 0.0
			var back: int = 0
			var seen: int = 0
			for frame: int in _frames(model, move):
				model.hold(move, frame * STEP)
				var before: float = _round(bones, bone)
				model.hold(move, (frame + 1) * STEP)
				var step: float = wrapf(_round(bones, bone) - before, -PI, PI)
				if step > 0.0:
					ran += step
				elif move == TitanModel.IDLE or frame % 3 == 0:
					back += 1
					seen = maxi(seen, _outside(_posed(bones), skin, own))
			check(rad_to_deg(ran) > 100.0 and back > 3, "%s: %s runs round it in its %s and goes back (%.0f degrees, %d frames)" % [ID, loop, move, rad_to_deg(ran), back])
			check(seen <= MOST_SEEN, "%s: %s goes back unseen, inside it, in its %s (%d points of %d outside)" % [ID, loop, move, seen, own.size()])


## How many of those points lie outside the skin: a line from one of them away from the funnel's middle meets the skin from within, or not at all.
func _outside(at: PackedVector3Array, skin: PackedInt32Array, looked: Array[int]) -> int:
	var faces: PackedVector3Array = []
	for i: int in skin:
		faces.append(at[i])
	var tree := TriangleMesh.new()
	tree.create_from_faces(faces)
	var middle := Vector3.ZERO
	for point: int in looked:
		middle += at[point] / looked.size()
	var count: int = 0
	for point: int in looked:
		var way: Vector3 = ((at[point] - middle) * Vector3(1.0, 0.0, 1.0)).normalized()
		var hit: Dictionary = tree.intersect_ray(at[point], way)
		if hit.is_empty():
			count += 1
			continue
		var f: int = int(hit["face_index"]) * 3
		count += int((faces[f + 2] - faces[f]).cross(faces[f + 1] - faces[f]).dot(way) < 0.0)  # Godot winds its fronts clockwise
	return count


func _spins_twice(model: TitanModel) -> void:
	var bones: Skeleton3D = _bones(model)
	var core: int = bones.find_bone("core")
	var spun: float = 0.0
	model.hold("attack", 0.0)
	var before: float = _round(bones, core)
	for frame: int in _frames(model, "attack"):
		model.hold("attack", (frame + 1) * STEP)
		var now: float = _round(bones, core)
		spun += wrapf(now - before, -PI, PI)
		before = now
	check(absf(rad_to_deg(spun) - 720.0) < 2.0, "%s: it spins round twice in its attack and ends looking ahead (%.0f degrees)" % [ID, rad_to_deg(spun)])


## How far round a bone is turned from its rest, about the way up (radians).
func _round(bones: Skeleton3D, bone: int) -> float:
	var turned: Basis = bones.get_bone_global_pose(bone).basis.orthonormalized() * bones.get_bone_global_rest(bone).basis.orthonormalized().inverse()
	if bones.get_bone_name(bone) != "core":  # only its own turn, not what carries it
		var parent: int = bones.get_bone_parent(bone)
		var carried: Basis = bones.get_bone_global_pose(parent).basis.orthonormalized() * bones.get_bone_global_rest(parent).basis.orthonormalized().inverse()
		turned = carried.inverse() * turned
	return atan2(turned.z.x, turned.z.z)


func _frames(model: TitanModel, move: StringName) -> int:
	return roundi(model.animation_player().get_animation(move).length / STEP)


func _hovers_worn_out() -> void:
	var figure: TitanFigure = TitanFigure.make(GameTitans.of(root).get_titan(ID), 1.35)
	root.add_child(figure)
	figure._liven()
	await process_frame
	var bones: Skeleton3D = _bones(figure.model)
	_read_skin(figure.model, bones, [])
	figure.weary = 1.0
	var low: float = INF
	for frame: int in 40:
		figure.model.hold(TitanModel.IDLE, frame * 0.1)
		figure._live(0.1)
		var place: Transform3D = figure.global_transform.affine_inverse() * bones.global_transform
		for point: Vector3 in _posed(bones):
			low = minf(low, (place * point).y)
	check(low > 0.0, "%s: worn out it still hovers (%.3f m over the ground at its lowest)" % [ID, low])
	figure.queue_free()
	await process_frame
