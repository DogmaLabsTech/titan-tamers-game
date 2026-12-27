extends GameTest
## Diamondknite's own promises: the sword and the shield never leave their hands, the blade strikes when the fight's hit
## lands, its feet stand still while it breathes, strikes and is struck, its smile gives way to an "oof" and its eyes to "> <" when it is struck,
## and its moves fill their clips: it never freezes before the end.

const ID: String = "diamondknite"
const STEP: float = 1.0 / 30.0
## The part's material and the one bone it may ride.
const HELD: Dictionary[String, String] = {"M_Blade": "hand.L", "M_Shield": "hand.R"}
## When the blade reaches furthest forward in `attack` (seconds): a fight's hit lands at 0.28 to 0.30 (FightFx.DASH_TIME, MOVE_TIME).
const STRIKE_FROM: float = 0.25
const STRIKE_TO: float = 0.34
## How far a foot may slide from where it stands (metres).
const SLIDE: float = 0.015
## A foot this much higher than at rest is off the ground (metres).
const LIFTED: float = 0.01
## How far a mouth or an eye goes in or comes out (metres).
const MOUTH_IN: float = 0.02
## How far a stone's points may be from the face of its plate (metres): the largest stone is 2.9 cm deep, root and all.
const SET_IN: float = 0.035
## The longest a move may stand still (seconds), and how far the head or a hand goes in one step when it does not.
const STILL: float = 0.1
const MOVES: float = 0.0008

var _player: AnimationPlayer
var _skeleton: Skeleton3D
var _model: Node3D


func run() -> void:
	_model = (load(TitanModel.path_for(ID)) as PackedScene).instantiate()
	root.add_child(_model)
	await process_frame  # the skin is tied to its skeleton once in the tree
	_player = _model.find_children("*", "AnimationPlayer", true, false)[0]
	_skeleton = _model.find_children("*", "Skeleton3D", true, false)[0]
	for part: String in HELD:
		_check_held(part, HELD[part])
	_check_stones()
	_check_strike()
	for move: String in ["idle", "attack", "hit"]:
		_check_feet(move)
	_check_faces()
	for move: String in ["attack", "hit"]:
		_check_no_dead_time(move)
	_check_painted()
	_model.free()


## Every point of the part rides that one hand, wholly.
func _check_held(part: String, bone: String) -> void:
	var points: int = 0
	var loose: int = 0
	for point: Dictionary in _points(part):
		points += 1
		if point["bone"] != bone or point["weight"] < 0.999:
			loose += 1
	check(points > 0, "there is a part of %s" % part)
	check(loose == 0, "%s rides %s alone: %d of %d points do not" % [part, bone, loose, points])


## A red stone rides the bone of the plate it is set in: a face of some plate on that same bone is within reach of each of its points.
func _check_stones() -> void:
	var faces: Dictionary[String, PackedVector3Array] = _plate_faces()
	var stones: int = 0
	var loose: Dictionary[String, int] = {}
	for point: Dictionary in _points("M_Crystal"):
		var bone: String = point["bone"]
		if bone in ["head", "hand.L", "hand.R"]:  # the crest, the band's and the sword's
			continue
		stones += 1
		var near: float = INF
		var corners: PackedVector3Array = faces.get(bone, PackedVector3Array())
		for i: int in range(0, corners.size(), 3):
			near = minf(near, _off_face(point["at"], corners[i], corners[i + 1], corners[i + 2]))
		if near > SET_IN:
			loose[bone] = loose.get(bone, 0) + 1
	check(stones > 0, "there are stones in the plates")
	check(loose.is_empty(), "every stone rides the bone of its plate: %s points do not" % loose)


## The corners of the dark plates' triangles, three by three, by the bone they ride.
func _plate_faces() -> Dictionary[String, PackedVector3Array]:
	var out: Dictionary[String, PackedVector3Array] = {}
	var points: Array[Dictionary] = _points("M_Stone")
	for node: Node in _model.find_children("*", "MeshInstance3D", true, false):
		var mesh: Mesh = (node as MeshInstance3D).mesh
		for surface: int in mesh.get_surface_count():
			var mat: Material = mesh.surface_get_material(surface)
			if mat == null or mat.resource_name != "M_Stone":
				continue
			for v: int in mesh.surface_get_arrays(surface)[Mesh.ARRAY_INDEX]:
				var bone: String = points[v]["bone"]
				if not out.has(bone):
					out[bone] = PackedVector3Array()
				out[bone].append(points[v]["at"])
	return out


## How far a point is from a triangle.
func _off_face(at: Vector3, a: Vector3, b: Vector3, c: Vector3) -> float:
	var out: Vector3 = (b - a).cross(c - a).normalized()
	var height: float = (at - a).dot(out)
	if Geometry3D.ray_intersects_triangle(at + out * (0.01 - height), -out, a, b, c) != null:
		return absf(height)
	var near: float = INF
	for side: Array in [[a, b], [b, c], [c, a]]:
		near = minf(near, at.distance_to(Geometry3D.get_closest_point_to_segment(at, side[0], side[1])))
	return near


## The blade's furthest reach forward (+Z) comes when the hit lands.
func _check_strike() -> void:
	var blade: Array[Dictionary] = _points("M_Blade")
	var length: float = _player.get_animation("attack").length
	var furthest: float = -INF
	var at: float = -1.0
	var t: float = 0.0
	while t <= length + 0.0001:
		_pose_at("attack", t)
		var pose: Transform3D = _skeleton.global_transform * _skeleton.get_bone_global_pose(_skeleton.find_bone(HELD["M_Blade"]))
		var front: float = -INF
		for point: Dictionary in blade:
			front = maxf(front, (pose * (point["bind"] as Transform3D) * (point["at"] as Vector3)).z)
		if front > furthest:
			furthest = front
			at = t
		t += STEP
	check(at >= STRIKE_FROM and at <= STRIKE_TO,
		"the blade reaches furthest forward as the hit lands: at %.2f s (%.2f to %.2f)" % [at, STRIKE_FROM, STRIKE_TO])


## A foot may step, but one that stands on the ground stays where it came down, and after the move it is back where it began.
func _check_feet(move: String) -> void:
	for bone: String in ["foot.L", "foot.R"]:
		var foot: int = _skeleton.find_bone(bone)
		var home: Vector3 = _skeleton.get_bone_global_rest(foot).origin
		var stands: Vector3 = home
		var up: bool = false
		var worst: float = 0.0
		var t: float = 0.0
		while t <= _player.get_animation(move).length + 0.0001:
			_pose_at(move, t)
			var now: Vector3 = _skeleton.get_bone_global_pose(foot).origin
			if now.y > home.y + LIFTED and move != "idle":  # it only breathes there: no foot leaves the ground
				up = true
			else:
				if up:
					stands = now
				up = false
				worst = maxf(worst, Vector2(now.x - stands.x, now.z - stands.z).length() if move != "idle" else now.distance_to(home))
			t += STEP
		check(worst <= SLIDE, "%s stands still in %s: slides %.1f cm (at most %.1f)" % [bone, move, worst * 100.0, SLIDE * 100.0])
		check(not up and Vector2(stands.x - home.x, stands.z - home.z).length() <= SLIDE, "%s is back where it began after %s" % [bone, move])


## Struck, the smile is in its cheeks and the round mouth out, its eyes behind the glass and the shut ones before it; before and
## after, the other way round.
func _check_faces() -> void:
	var length: float = _player.get_animation("hit").length
	for at: float in [0.0, 0.2, length]:
		_pose_at("hit", at)
		var struck: bool = at > 0.0 and at < length
		check((_moved("smile") > MOUTH_IN) == struck, "the smile is %s at %.2f s of hit (moved %.3f m)" % ["away" if struck else "there", at, _moved("smile")])
		check((_moved("oof") > MOUTH_IN) == struck, "the struck mouth is %s at %.2f s of hit (moved %.3f m)" % ["out" if struck else "away", at, _moved("oof")])
		for eye: String in ["glow.L", "glow.R"]:
			check((_moved(eye) > MOUTH_IN) == struck, "%s is %s at %.2f s of hit (moved %.3f m)" % [eye, "away" if struck else "there", at, _moved(eye)])
		check((_moved("squint") > MOUTH_IN) == struck, "the shut eyes are %s at %.2f s of hit (moved %.3f m)" % ["out" if struck else "away", at, _moved("squint")])


## How far a bone is from its place at rest on the bone that carries it.
func _moved(bone: String) -> float:
	var at: int = _skeleton.find_bone(bone)
	if at < 0:
		return NAN
	return _skeleton.get_bone_pose_position(at).distance_to(_skeleton.get_bone_rest(at).origin)


func _check_no_dead_time(move: String) -> void:
	var length: float = _player.get_animation(move).length
	var before: Array[Vector3] = []
	var still: float = 0.0
	var longest: float = 0.0
	var t: float = 0.0
	while t <= length + 0.0001:
		_pose_at(move, t)
		var now: Array[Vector3] = []
		for bone: String in ["head", "hand.L", "hand.R"]:
			now.append(_skeleton.get_bone_global_pose(_skeleton.find_bone(bone)).origin)
		var went: float = 0.0
		for i: int in before.size():
			went = maxf(went, now[i].distance_to(before[i]))
		still = 0.0 if went > MOVES or before.is_empty() else still + STEP
		longest = maxf(longest, still)
		before = now
		t += STEP
	check(longest <= STILL, "%s moves to its last frame: it stands still for %.2f s at most (%.2f)" % [move, longest, STILL])


## Every surface came in with its painted colours, as the kit makes them (test_titan_skin.gd, KIT_BUILT).
func _check_painted() -> void:
	for node: Node in _model.find_children("*", "MeshInstance3D", true, false):
		var mesh := (node as MeshInstance3D).mesh as ArrayMesh
		for surface: int in mesh.get_surface_count():
			var mat := mesh.surface_get_material(surface) as BaseMaterial3D
			check(mesh.surface_get_format(surface) & Mesh.ARRAY_FORMAT_COLOR and mat.vertex_color_use_as_albedo, "%s shows its painted colours" % mat.resource_name)


func _pose_at(move: String, t: float) -> void:
	_player.play(move)
	_player.seek(minf(t, _player.get_animation(move).length), true)
	_skeleton.force_update_all_bone_transforms()


## Every point drawn with the material: where it is at rest, the bone it leans on most, by how much, and that bone's bind pose.
func _points(material: String) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for node: Node in _model.find_children("*", "MeshInstance3D", true, false):
		var drawn := node as MeshInstance3D
		for surface: int in drawn.mesh.get_surface_count():
			var mat: Material = drawn.mesh.surface_get_material(surface)
			if mat == null or mat.resource_name != material:
				continue
			var arrays: Array = drawn.mesh.surface_get_arrays(surface)
			var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var bones: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
			var weights: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
			var each: int = int(bones.size() / float(at.size()))
			for v: int in at.size():
				var most: int = v * each
				for w: int in range(v * each, (v + 1) * each):
					if weights[w] > weights[most]:
						most = w
				var bind: int = bones[most]
				var bone: String = drawn.skin.get_bind_name(bind)
				if bone.is_empty():
					bone = _skeleton.get_bone_name(drawn.skin.get_bind_bone(bind))
				out.append({"at": at[v], "bone": bone, "weight": weights[most], "bind": drawn.skin.get_bind_pose(bind)})
	return out
