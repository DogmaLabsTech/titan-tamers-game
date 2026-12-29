extends "res://tests/titans/test_titan_whole.gd"
## Rockcor is eight stones and feet of their own that move together (scripts/titans/blender/build_rockcor.py): its three friends sit on its moss
## and come back onto it after its slam throws them up; its feet always reach up into its belly, also in its leap; and none of its four faces is
## ever without eyes, not even in the frame where the drawn line of a hurt takes an eye's place. Worn out in a fight, its face stays off the ground.

const ID: String = "rockcor"
const FRIENDS: Array[String] = ["bud.C", "bud.L", "bud.R"]
const FEET: Array[String] = ["foot.FL", "foot.FR", "foot.BL", "foot.BR"]
const EYES: Array[String] = ["eye.L", "eye.R", "beye.C", "beye.L", "beye.R"]
## An eye counts as seen from this share of its height on, its drawn line from this share of its size on.
const SEEN: float = 0.3
const DRAWN: float = 0.9
## Between these frames of its attack its friends may be in the air.
const THROWN: Vector2i = Vector2i(20, 31)


func run() -> void:
	var model: TitanModel = _stand(ID)
	_keeps_its_eyes(model)
	_stays_together(model)
	model.queue_free()
	await process_frame
	await _keeps_its_face_up(ID)


## Halfway between two frames too: the game plays its moves at any speed.
func _keeps_its_eyes(model: TitanModel) -> void:
	var bones: Skeleton3D = _bones(model)
	var painted: Array[String] = []
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		for s: int in (node as MeshInstance3D).mesh.get_surface_count():
			painted.append((node as MeshInstance3D).mesh.surface_get_material(s).resource_name)
	check(LookToon.EYE_STILL in painted and LookToon.EYE not in painted, "%s: the shader does not blink its eyes too" % ID)
	for eye: String in EYES:
		var ball: int = bones.find_bone(eye)
		var line: int = bones.find_bone(eye.replace("eye", "lash"))
		check(ball >= 0 and line >= 0, "%s has %s and a line for it" % [ID, eye])
		if ball < 0 or line < 0:
			continue
		for move: StringName in model.animation_player().get_animation_list():
			var halves: int = _frames(model, move) * 2
			var shut: int = 0
			var bare: int = 0
			for half: int in halves + 1:
				model.hold(move, half * STEP * 0.5)
				var open: float = bones.get_bone_pose_scale(ball).y
				var drawn: float = bones.get_bone_pose_scale(line).y
				if move == TitanModel.IDLE:
					shut += int(open < SEEN)
					bare += int(open < 0.08 or drawn > 0.1)
				else:
					shut += int(drawn > DRAWN)
					bare += int(open < SEEN and drawn < DRAWN)
			check(bare == 0, "%s: its %s is there all through its %s (%d half frames without)" % [ID, eye, move, bare])
			if move == TitanModel.IDLE:
				check(shut >= 2 and shut <= 20, "%s: its %s blinks as it idles (shut in %d half frames of %d)" % [ID, eye, shut, halves])
			elif move == &"hit":
				check(shut >= 10, "%s: its %s is squeezed shut when it is hit (%d half frames)" % [ID, eye, shut])


func _stays_together(model: TitanModel) -> void:
	var bones: Skeleton3D = _bones(model)
	_read_skin(model, bones, [])
	var points: int = ((model.find_children("*", "MeshInstance3D", true, false).front() as MeshInstance3D).mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
	var own: Dictionary[String, PackedInt32Array] = {}  # the skin's points that ride on each of them
	for named: String in FRIENDS + FEET + ["stone"]:
		var bone: int = bones.find_bone(named)
		var mine: PackedInt32Array = []
		for i: int in points:
			if _points[i].size() == 1 and _points[i][0][0] == bone:
				mine.append(i)
		own[named] = mine
		check(mine.size() > 100, "%s: %s has its points (%d)" % [ID, named, mine.size()])
	for move: StringName in model.animation_player().get_animation_list():
		var apart: float = -INF  # how high a friend's lowest spot is over the moss under it
		var sunk: float = INF  # and how deep in it
		var thrown: float = -INF
		var loose: float = INF  # how far a foot reaches up into the belly
		var leapt: float = 0.0
		for frame: int in _frames(model, move) + 1:
			model.hold(move, frame * STEP)
			var at: PackedVector3Array = _posed(bones)
			var low: float = INF
			for one: String in FRIENDS:
				var seat: Vector3 = _lowest(at, own[one])
				var gap: float = INF
				for i: int in own["stone"]:
					if Vector2(at[i].x - seat.x, at[i].z - seat.z).length() < 0.04:
						gap = minf(gap, seat.y - at[i].y)
				if move == &"attack" and frame > THROWN.x and frame < THROWN.y:
					thrown = maxf(thrown, gap)
				else:
					apart = maxf(apart, gap)
					sunk = minf(sunk, gap)
			for one: String in FEET:
				var top: Vector3 = at[own[one][0]]
				for i: int in own[one]:
					top = at[i] if at[i].y > top.y else top
				low = minf(low, _lowest(at, own[one]).y)
				var belly: float = INF
				for i: int in own["stone"]:
					if Vector2(at[i].x - top.x, at[i].z - top.z).length() < 0.06:
						belly = minf(belly, at[i].y)
				loose = minf(loose, top.y - belly)
			leapt = maxf(leapt, low)
		check(apart < 0.035, "%s: its friends sit on its moss in its %s (%.3f m over it)" % [ID, move, apart])
		check(sunk > -0.11, "%s: and none sinks into it in its %s (%.3f m deep)" % [ID, move, -sunk])
		check(loose > 0.01, "%s: its feet reach up into its belly in its %s (%.3f m)" % [ID, move, loose])
		if move == &"attack":
			check(thrown > 0.04, "%s: its slam throws its friends up (%.3f m)" % [ID, thrown])
			check(leapt > 0.12, "%s: it leaps with all four feet (%.3f m)" % [ID, leapt])


func _lowest(at: PackedVector3Array, some: PackedInt32Array) -> Vector3:
	var low: Vector3 = at[some[0]]
	for i: int in some:
		low = at[i] if at[i].y < low.y else low
	return low


func _frames(model: TitanModel, move: StringName) -> int:
	return roundi(model.animation_player().get_animation(move).length / STEP)
