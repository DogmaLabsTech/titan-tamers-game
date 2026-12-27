extends "res://tests/titans/test_titan_motion.gd"
## Gustling moves as a baby breeze does (scripts/titans/blender/build_gustling.py): it floats well clear of the ground, breathes in
## until its cheeks are full, then puffs with a round mouth. That mouth waits under its skin, but for the puff and an "oof" when hit.

const ID: String = "gustling"
## Its lowest point over the ground (m, at the model's own size) while it waits, and in any move.
const FLOATS: float = 0.1
const CLEAR: float = 0.03
const CHEEKS: Array[String] = ["cheek.L", "cheek.R"]
const PUFF: String = "puff"
## The way its left eye looks (EYE_WAY in the builder; Godot's axes).
const EYE_WAY: Vector3 = Vector3(0.6, 0.31, 1.0)
## The size of an open eye while a shut one is out (DRAWN_IN in the builder).
const DRAWN_IN: float = 0.55
## Smaller than this an eye does not count (the shut ones wait under the skin at 0.4).
const GROWN: float = 0.5
const EYES: Array[String] = ["eye.", "shut.", "shut.joy."]
## An eye is there when this share of its points has no skin in front: a hidden one has 0.02 at most, the least in a move is 0.27.
const SEEN: float = 0.15
## Skin this near beside a point covers it (m; the cloud's own points lie about 1.3 cm apart), and how far round an eye it is looked for.
const BESIDE: float = 0.02
const ROUND_EYE: float = 0.18
## Full cheeks are this much bigger than at rest.
const FULL: float = 1.12


func run() -> void:
	var model: Node3D = (load(TitanModel.path_for(ID)) as PackedScene).instantiate()
	root.add_child(model)
	await process_frame
	var player: AnimationPlayer = model.find_children("*", "AnimationPlayer", true, false)[0]
	var skeleton: Skeleton3D = model.find_children("*", "Skeleton3D", true, false)[0]
	var points: Array = _skinned_vertices(model, skeleton)
	for clip: StringName in player.get_animation_list():
		var lowest := INF
		for frame: int in roundi(player.get_animation(clip).length / STEP) + 1:
			_show(player, skeleton, clip, frame * STEP)
			lowest = minf(lowest, _lowest(skeleton, points))
		var least: float = FLOATS if clip == &"idle" else CLEAR
		print("%s: lowest %.1f cm" % [clip, lowest * 100.0])
		check(lowest >= least, "%s: it floats %.1f cm over the ground at its lowest (at least %.0f)" % [clip, lowest * 100.0, least * 100.0])
	_check_puff(player, skeleton, points)
	model.free()


func _show(player: AnimationPlayer, skeleton: Skeleton3D, clip: StringName, at: float) -> void:
	player.play(clip)
	player.seek(at, true)
	skeleton.force_update_all_bone_transforms()


func _check_puff(player: AnimationPlayer, skeleton: Skeleton3D, points: Array) -> void:
	var puff: int = skeleton.find_bone(PUFF)
	var cheeks: Array = CHEEKS.map(func(bone: String) -> int: return skeleton.find_bone(bone))
	check(puff >= 0 and not cheeks.has(-1), "it has cheeks to fill and a mouth to puff with")
	if puff < 0 or cheeks.has(-1):
		return
	var mouth: Array = points.filter(func(point: Array) -> bool: return point[1].size() == 1 and point[1][0][0] == puff)
	var skin: Array = points.filter(_on_cloud.bind(skeleton))
	check(not mouth.is_empty(), "the round mouth rides its own bone")
	for clip: StringName in [&"idle", &"walk"]:
		var out: float = -INF
		for frame: int in range(0, roundi(player.get_animation(clip).length / STEP) + 1, 3):
			_show(player, skeleton, clip, frame * STEP)
			out = maxf(out, _stands_out(skeleton, mouth, skin))
		check(out < -0.005, "%s: the round mouth stays under the skin (%.1f mm out)" % [clip, out * 1000.0])
	_check_oof(player, skeleton, mouth, skin)
	var full := Vector2(-1.0, 0.0)  # the cheeks at their fullest: when, how big
	var blows: float = -1.0  # when the mouth is first out
	for frame: int in roundi(player.get_animation(&"attack").length / STEP) + 1:
		_show(player, skeleton, &"attack", frame * STEP)
		var size: float = INF
		for cheek: int in cheeks:
			size = minf(size, skeleton.get_bone_pose_scale(cheek).x)
		if size > full.y:
			full = Vector2(frame * STEP, size)
		if blows < 0.0 and _stands_out(skeleton, mouth, skin) > 0.0:
			blows = frame * STEP
	check(full.y >= FULL, "its cheeks fill up in the attack (%.2f times)" % full.y)
	check(blows > 0.0 and full.x < blows, "it breathes in (fullest at %.2f s) before it puffs (%.2f s)" % [full.x, blows])
	check(blows <= FightFx.MOVE_TIME, "it puffs (%.2f s) before the fight's strike lands (%.2f s)" % [blows, FightFx.MOVE_TIME])


## Hit, it says "oof" and squeezes its eyes shut.
func _check_oof(player: AnimationPlayer, skeleton: Skeleton3D, mouth: Array, skin: Array) -> void:
	var last: int = roundi(player.get_animation(&"hit").length / STEP)
	for frame: int in [0, last]:
		_show(player, skeleton, &"hit", frame * STEP)
		var out: float = _stands_out(skeleton, mouth, skin)
		check(out < -0.005, "hit, frame %d: the round mouth is under the skin (%.1f mm out)" % [frame, out * 1000.0])
	_show(player, skeleton, &"hit", 8 * STEP)
	check(_stands_out(skeleton, mouth, skin) > 0.0, "hit: it says oof")
	_check_eyes_always()


## At no moment (between two frames neither) is it without eyes, open or shut: as the game plays its moves (TitanModel.play_once), out of
## the idle, when a hit cuts its puff short, and when its own turn (a foe's wind-up, its Mend) cuts its hit about 0.6 s in; seen 60 times
## a second. The wild ones that walk do not fight.
func _check_eyes_always() -> void:
	const TIMES: String = "build_gustling.py keys its face for these times (BLEND_IN, CUT_IN)"
	for move: String in ["attack", "hit"]:
		check(is_equal_approx(TitanModel.blend_of(move, ID), 0.12), "%s fades in over 0.12 s: %s" % [move, TIMES])
	check(is_equal_approx(TitanModel.CUT, 0.21), "a cut move comes in over 0.21 s: " + TIMES)
	check(BattleScreen.ENEMY_WAIT >= 1.0, "a foe strikes back 1 s after our move or later: sooner, its attack cuts its hit while the eyes are shut")
	# the move, the one it cuts short, and how far into that
	for row: Array in [["hit", "", 0.0], ["attack", "", 0.0], ["hit", "attack", 0.3], ["hit", "attack", 0.6], ["attack", "hit", 0.6]]:
		var move: String = row[0]
		var cuts: String = row[1]
		var into: float = row[2]
		var titan := TitanModel.new()  # a fresh one each time: nothing of the move before it is left in it
		root.add_child(titan)
		titan.load_titan(ID)
		var player: AnimationPlayer = titan.animation_player()
		var skeleton: Skeleton3D = titan.find_children("*", "Skeleton3D", true, false)[0]
		var points: Array = _skinned_vertices(titan.get_node(TitanModel.MODEL_NODE), skeleton)
		var eyes: Dictionary[String, Array] = {}
		var skin: Dictionary[String, Array] = {}  # the cloud round each eye
		for side: String in ["L", "R"]:
			for kind: String in EYES:
				var id: int = skeleton.find_bone(kind + side)
				eyes[kind + side] = points.filter(func(point: Array) -> bool: return point[1].size() == 1 and point[1][0][0] == id)
			var on_eye: Vector3 = _posed(skeleton, eyes["eye." + side][0])
			skin[side] = points.filter(_on_cloud.bind(skeleton)).filter(
				func(point: Array) -> bool: return _posed(skeleton, point).distance_to(on_eye) < ROUND_EYE)
		player.play(TitanModel.IDLE)
		player.seek(0.9, true)
		if not cuts.is_empty():
			titan.play_once(cuts)
			for half: int in roundi(into / STEP) * 2:
				player.advance(STEP / 2.0)
		titan.play_once(move)
		var blind: PackedStringArray = []
		for half: int in roundi(player.get_animation(move).length / STEP) * 2:
			player.advance(STEP / 2.0)
			for side: String in _blind_sides(skeleton, eyes, skin):
				blind.append("%s at %.3f s" % [side, (half + 1) * STEP / 2.0])
		var when: String = "out of the idle" if cuts.is_empty() else "%.1f s into its %s" % [into, cuts]
		check(blind.is_empty(), "%s, %s: it always has eyes, open or shut (none: %s)" % [move, when, ", ".join(blind)])
		# and it would have seen it: one eye drawn in as the moves do it, with no shut eye out
		for side: String in ["L", "R"]:
			_show(player, skeleton, &"idle", 0.0)
			skeleton.set_bone_pose_scale(skeleton.find_bone("eye." + side), Vector3.ONE * DRAWN_IN)
			check(_blind_sides(skeleton, eyes, skin) == PackedStringArray([side]), "an eye drawn into the cloud counts as gone (%s)" % side)
		titan.free()
	_check_left_in_a_puff()


## The Team page leaves a titan in the middle of its attack, and later starts its idle on the player itself (TeamStage): its face is back at once.
func _check_left_in_a_puff() -> void:
	var titan := TitanModel.new()
	root.add_child(titan)
	titan.load_titan(ID)
	var player: AnimationPlayer = titan.animation_player()
	var skeleton: Skeleton3D = titan.find_children("*", "Skeleton3D", true, false)[0]
	titan.play_once("attack")
	for half: int in roundi(0.4 / STEP) * 2:
		player.advance(STEP / 2.0)
	var eye: int = skeleton.find_bone("eye.L")
	check(skeleton.get_bone_pose_scale(eye).x < 0.6, "its eyes are drawn in while it puffs")
	player.play(TitanModel.IDLE)
	player.advance(STEP)
	for bone: String in ["eye.L", "eye.R", "mouth"]:
		check(skeleton.get_bone_pose_scale(skeleton.find_bone(bone)).x > 0.99, "left in the middle of its puff, it comes back with its face (%s)" % bone)
	for bone: String in ["shut.joy.L", "shut.joy.R", PUFF]:
		check(skeleton.get_bone_pose_scale(skeleton.find_bone(bone)).x < GROWN, "left in the middle of its puff, it comes back without the puff's face (%s)" % bone)
	titan.free()


func _on_cloud(point: Array, skeleton: Skeleton3D) -> bool:
	return point[1].any(func(one: Array) -> bool: return skeleton.get_bone_name(one[0]) == "cloud")


## The sides ("L", "R") on which no eye, open or shut, is to be seen now.
func _blind_sides(skeleton: Skeleton3D, eyes: Dictionary[String, Array], skin: Dictionary[String, Array]) -> PackedStringArray:
	skeleton.force_update_all_bone_transforms()
	var cloud: int = skeleton.find_bone("cloud")
	var turned: Basis = (skeleton.get_bone_global_pose(cloud) * skeleton.get_bone_global_rest(cloud).affine_inverse()).basis
	var out: PackedStringArray = []
	for side: String in ["L", "R"]:
		var way: Vector3 = (turned * (EYE_WAY * Vector3(1.0 if side == "L" else -1.0, 1.0, 1.0))).normalized()
		var over: PackedVector3Array = []
		for item: Array in skin[side]:
			over.append(_posed(skeleton, item))
		var there := func(kind: String) -> bool:
			return skeleton.get_bone_pose_scale(skeleton.find_bone(kind + side)).x >= GROWN and _seen(skeleton, eyes[kind + side], over, way) >= SEEN
		if not EYES.any(there):
			out.append(side)
	return out


## The share of an eye's points that have no skin in front of them, looking at it along `way`.
func _seen(skeleton: Skeleton3D, eye: Array, skin: PackedVector3Array, way: Vector3) -> float:
	var free: int = 0
	for item: Array in eye:
		var at: Vector3 = _posed(skeleton, item)
		var covered: bool = false
		for p: Vector3 in skin:
			var off: Vector3 = p - at
			if off.dot(way) > 0.0 and off.slide(way).length() < BESIDE:
				covered = true
				break
		if not covered:
			free += 1
	return float(free) / eye.size()


## How far a part of the face stands out of the skin round it (m), the way the titan faces (+z), negative under it.
func _stands_out(skeleton: Skeleton3D, part: Array, skin: Array) -> float:
	var front: Vector3 = _posed(skeleton, part[0])
	for item: Array in part:
		var at: Vector3 = _posed(skeleton, item)
		if at.z > front.z:
			front = at
	var near: float = -INF
	for item: Array in skin:
		var at: Vector3 = _posed(skeleton, item)
		if Vector2(at.x - front.x, at.y - front.y).length() < 0.03:
			near = maxf(near, at.z)
	return front.z - near


func _posed(skeleton: Skeleton3D, item: Array) -> Vector3:
	var at := Vector3.ZERO
	for influence: Array in item[1]:
		at += influence[2] * (skeleton.get_bone_global_pose(influence[0]) * influence[1] * item[0])
	return at
