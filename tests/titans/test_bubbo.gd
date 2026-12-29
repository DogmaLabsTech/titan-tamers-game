extends "res://tests/titans/test_titan_whole.gd"
## Bubbo is one round soft skin with a face laid on it (scripts/titans/blender/build_bubbo.py): no fin cuts into its body as it swims; its face
## is never without eyes, not even in the frame where the drawn line of a hurt takes the eye's place; it blinks by itself, shortly; it
## puffs up in its attack, its knobs further out than its skin; and worn out in a fight it still floats over the ground.

const ID: String = "bubbo"
## An eye counts as seen from this share of its height on, its drawn line from this share of its size on.
const SEEN: float = 0.3
const DRAWN: float = 0.9
## How much bigger its body gets in the attack, and how much further the tips of its knobs come out on top of that; they are the
## points of its skin this far from its middle (m).
const PUFFED: float = 1.3
const SPIKED: float = 1.08
const TIP: float = 0.435


func run() -> void:
	await _walks_whole(ID)
	var model: TitanModel = _stand(ID)
	_keeps_its_eyes(model)
	_puffs_up(model)
	model.queue_free()
	await process_frame
	await _floats_worn_out()


## Halfway between two frames too: the game plays its moves at any speed.
func _keeps_its_eyes(model: TitanModel) -> void:
	var bones: Skeleton3D = _bones(model)
	var painted: Array[String] = []
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		for s: int in (node as MeshInstance3D).mesh.get_surface_count():
			painted.append((node as MeshInstance3D).mesh.surface_get_material(s).resource_name)
	check(LookToon.EYE_STILL in painted and LookToon.EYE not in painted, "%s: the shader does not blink its eyes too" % ID)
	for move: StringName in model.animation_player().get_animation_list():
		var halves: int = roundi(model.animation_player().get_animation(move).length / STEP) * 2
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


## At its biggest: how far its skin is from its middle, and how far its knobs' tips are, each beside the same points at rest.
func _puffs_up(model: TitanModel) -> void:
	var bones: Skeleton3D = _bones(model)
	_read_skin(model, bones, [])
	model.hold("attack", 0.0)
	var rest: PackedVector3Array = _posed(bones)
	var middle: Vector3 = bones.get_bone_global_pose(bones.find_bone("spikes")).origin
	var tips: Array[int] = []
	var sides: Array[int] = []
	for i: int in rest.size():
		var way: Vector3 = rest[i] - middle
		if way.z < 0.35 and absf(way.x) < 0.42 and absf(way.z) < 0.42:  # neither its fins nor its face
			(tips if way.length() > TIP else sides).append(i)
	var most := Vector2.ZERO
	for frame: int in roundi(model.animation_player().get_animation("attack").length / STEP) + 1:
		model.hold("attack", frame * STEP)
		var now: PackedVector3Array = _posed(bones)
		var from: Vector3 = bones.get_bone_global_pose(bones.find_bone("spikes")).origin
		most = most.max(Vector2(_further(sides, rest, middle, now, from), _further(tips, rest, middle, now, from)))
	check(tips.size() > 30 and sides.size() > 500, "%s: its knobs were found (%d points on their tips, %d on its skin)" % [ID, tips.size(), sides.size()])
	check(most.x >= PUFFED and most.y >= most.x * SPIKED, "%s: it puffs up in its attack, its knobs come out as spikes (%.2f and %.2f times as far out)" % [ID, most.x, most.y])


## How many times as far out those points are, on average.
func _further(which: Array[int], rest: PackedVector3Array, middle: Vector3, now: PackedVector3Array, from: Vector3) -> float:
	var sum: float = 0.0
	for i: int in which:
		sum += now[i].distance_to(from) / rest[i].distance_to(middle)
	return sum / maxi(1, which.size())


func _floats_worn_out() -> void:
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
	check(low > 0.0, "%s: worn out it still floats (%.3f m over the ground at its lowest)" % [ID, low])
	figure.queue_free()
	await process_frame
