extends "res://tests/titans/test_nature_family.gd"
## Mossling as its card draws it: a strap round each shoulder, a mitten at each strap while it stands and
## walks, steps that lift and plant its feet, no smile while a hit hurts, the acorn in the middle of its back, painted eyes that blink and stay in the head when a fight turns it, and a
## picture of how each stuff takes the light (dull moss, waxy leaf, polished nut).

const ID: String = "mossling"
const GEAR: String = "M_Gear"
## How far (metres) a mitten may be from its strap in the moves where it holds it.
const HOLD: float = 0.006
## How far (metres) the eyes may come off the skin or sink into it, against how they sit at rest.
const EYE_SLIP: float = 0.003
const EYE_POINTS: int = 40  # a side, enough to see it slip
## How far (metres) the skin under a strap may move when the head turns: more, and it comes through the strap.
const STRAP_SLIP: float = 0.006
## How far (metres) a strap's outer face stands out of the belly everywhere: less, and the moss swallows a piece of it.
const STRAP_PROUD: float = 0.003
## The walk: how high (metres) a foot is lifted at least, how far off the ground one that stands may be, and how far it may slip in a frame.
const FOOT_UP: float = 0.025
const FOOT_DOWN: float = 0.004
const FOOT_SLIP: float = 0.002
## How far (metres) its mouth may come off the face when it opens wide.
const MOUTH_OFF: float = 0.003
## The furthest a fight turns the head: aside and up, in degrees.
const TURNS: Array[Vector2] = [Vector2(TitanGaze.MOST_SIDE, 0.0), Vector2(-TitanGaze.MOST_SIDE, 0.0), Vector2(0.0, TitanGaze.MOST_UP),
	Vector2(0.0, -TitanGaze.MOST_UP)]

var _model: Node3D
var _player: AnimationPlayer
var _skeleton: Skeleton3D


func run() -> void:
	_model = (load(TitanModel.path_for(ID)) as PackedScene).instantiate()
	root.add_child(_model)
	await process_frame
	_player = _model.find_children("*", "AnimationPlayer", true, false)[0]
	_skeleton = _model.find_children("*", "Skeleton3D", true, false)[0]
	_check_pictures()
	_check_pack()
	_check_straps()
	_check_eyes_stay()
	_check_straps_stay()
	_check_straps_whole()
	_check_steps()
	_check_hurt_face()
	_check_shout()
	_check_mouth_shuts()
	_model.free()


func _check_pictures() -> void:
	for stuff: String in ["M_Body", GEAR]:
		var own: BaseMaterial3D = _material(stuff)
		check(own != null and own.albedo_texture != null and own.normal_texture != null and own.roughness_texture != null,
			"%s has pictures of its colour, its relief and its surface" % stuff)
	var eyes: BaseMaterial3D = _material(LookToon.EYE)
	check(eyes != null and LookToon.toon_of(eyes).get_shader_parameter(&"blink") == 1.0, "its eyes are painted and blink")


## The acorn hangs in the middle of its back, not up beside its head.
func _check_pack() -> void:
	var box: AABB = _box(_points(GEAR, "pack"))
	var middle: Vector3 = box.get_center()
	check(box.size.y > 0.2 and absf(middle.x) < 0.02, "the acorn is in the middle of its back (%.1f cm beside it)" % (middle.x * 100.0))
	check(middle.y < 0.3 and middle.z < -0.15, "the acorn hangs low behind it (%.0f cm up, %.0f cm back)" % [middle.y * 100.0, -middle.z * 100.0])


## One strap a side, from its back round to its front, and a mitten at each while it stands and walks.
func _check_straps() -> void:
	for side: String in ["L", "R"]:
		var way: float = 1.0 if side == "L" else -1.0  # its own left is +x
		var strap: Array = _points("M_Strap").filter(func(item: Array) -> bool: return (item[0] as Vector3).x * way > 0.0)
		var box: AABB = _box(strap)
		check(not strap.is_empty() and box.end.z > 0.1 and box.position.z < -0.1,
			"strap %s runs from its back to its front (%.0f to %.0f cm)" % [side, box.position.z * 100.0, box.end.z * 100.0])
		var hand: Array = _points("M_Body", "hand." + side)
		check(not hand.is_empty(), "hand %s has skin" % side)
		if strap.is_empty() or hand.is_empty():
			continue
		for move: String in [TitanModel.IDLE, "walk"]:
			var worst: float = 0.0
			var at: float = 0.0
			_player.play(move)
			var t: float = 0.0
			while t <= _player.current_animation_length:
				_player.seek(t, true)
				_skeleton.force_update_all_bone_transforms()
				var gap: float = _apart(_now(hand), _now(strap))
				if gap > worst:
					worst = gap
					at = t
				t += STEP * 3.0
			check(worst < HOLD, "%s: hand %s stays at its strap (%.1f cm off at %.2f s)" % [move, side, worst * 100.0, at])


## A fight turns the head as far as TitanGaze lets it, half on the neck and half on the head: the face goes along whole.
func _check_eyes_stay() -> void:
	_rest()
	var eyes: Array = _points(LookToon.EYE)
	var step: int = maxi(1, eyes.size() / EYE_POINTS)
	var few: Array = []
	for i: int in range(0, eyes.size(), step):
		few.append(eyes[i])
	var skin: Array = _points("M_Body").filter(func(item: Array) -> bool: return (item[0] as Vector3).z > 0.05 and (item[0] as Vector3).y > 0.3)
	var pairs: Array[int] = []
	var rest: PackedFloat32Array = []
	for item: Array in few:
		var best: int = 0
		for i: int in skin.size():
			if (skin[i][0] as Vector3).distance_squared_to(item[0]) < (skin[best][0] as Vector3).distance_squared_to(item[0]):
				best = i
		pairs.append(best)
		rest.append((skin[best][0] as Vector3).distance_to(item[0]))
	for turn: Vector2 in TURNS:
		_turn_head(turn)
		var worst: float = 0.0
		for i: int in few.size():
			worst = maxf(worst, absf(_posed(_skeleton, few[i]).distance_to(_posed(_skeleton, skin[pairs[i]])) - rest[i]))
		check(worst < EYE_SLIP, "its eyes stay in its head turned %s degrees (%.1f mm off)" % [turn, worst * 1000.0])
	_rest()


## The straps ride the chest: the shoulder under them has to stay under them when the head turns.
func _check_straps_stay() -> void:
	_rest()
	var strap: PackedVector3Array = _now(_points("M_Strap").filter(func(item: Array) -> bool: return (item[0] as Vector3).y > 0.27))
	var under: Array = _points("M_Body").filter(func(item: Array) -> bool:
		return (item[0] as Vector3).y > 0.27 and _apart([item[0]], strap) < 0.008)
	check(not under.is_empty(), "its straps lie on its shoulders")
	for turn: Vector2 in TURNS:
		_turn_head(turn)
		var worst: float = 0.0
		for item: Array in under:
			worst = maxf(worst, _posed(_skeleton, item).distance_to(item[0]))
		check(worst < STRAP_SLIP, "the skin stays under its straps with the head turned %s degrees (%.1f mm off)" % [turn, worst * 1000.0])
	_rest()


## The hands hide a piece of each strap while they rest on it: it has to be there, on top of the moss, when a move lifts them.
func _check_straps_whole() -> void:
	_rest()
	var arms: Array[int] = []
	for bone: int in _skeleton.get_bone_count():
		if _skeleton.get_bone_name(bone).begins_with("upperarm") or _skeleton.get_bone_name(bone).begins_with("forearm") \
				or _skeleton.get_bone_name(bone).begins_with("hand"):
			arms.append(bone)
	var trunk: Array = _points("M_Body").filter(func(item: Array) -> bool:
		return not (item[1] as Array).any(func(influence: Array) -> bool: return influence[0] in arms))
	var outer: Array = _points("M_Strap").filter(func(item: Array) -> bool: return (item[0] as Vector3).z > -0.12)  # behind that it goes to the acorn
	var pairs: Array = []  # [a point of a strap's outer face, the skin under it, a point one metre out of that skin]
	for i: int in range(0, outer.size(), 2):
		var under: Array = trunk[0]
		for item: Array in trunk:
			if (item[0] as Vector3).distance_squared_to(outer[i][0]) < (under[0] as Vector3).distance_squared_to(outer[i][0]):
				under = item
		if (outer[i][2] as Vector3).dot(under[2]) > 0.8:
			pairs.append([outer[i], under, [under[0] + under[2], under[1]]])
	check(pairs.size() > 40, "its straps have an outer face (%d points)" % pairs.size())
	for move: String in ["idle", "walk", "attack", "hit"]:
		var least: float = INF
		var at: Vector3
		_player.play(move)
		var t: float = 0.0
		while t <= _player.current_animation_length:
			_player.seek(t, true)
			_skeleton.force_update_all_bone_transforms()
			for pair: Array in pairs:
				var skin: Vector3 = _posed(_skeleton, pair[1])
				var proud: float = (_posed(_skeleton, pair[0]) - skin).dot((_posed(_skeleton, pair[2]) - skin).normalized())
				if proud < least:
					least = proud
					at = pair[0][0]
			t += STEP
		check(least > STRAP_PROUD, "%s: its straps lie whole on the moss (%.1f mm out at %s)" % [move, least * 1000.0, at])
	_rest()


## A step is a step: each foot is lifted clear of the ground, and stands still on it for half of the walk while the game moves the titan
## on by the reach of its feet (TitanFigure.walk_pace).
func _check_steps() -> void:
	_player.play("walk")
	var frames: int = roundi(_player.current_animation_length / STEP)
	for side: String in ["L", "R"]:
		var foot: int = _skeleton.find_bone("foot." + side)
		var rest: Vector3 = _skeleton.get_bone_global_rest(foot).origin
		var path: PackedVector3Array = []
		for frame: int in frames + 1:
			_player.seek(frame * STEP, true)
			_skeleton.force_update_all_bone_transforms()
			path.append(_skeleton.get_bone_global_pose(foot).origin - rest)
		var up: float = 0.0
		var ahead: float = -INF
		var behind: float = INF
		for at: Vector3 in path:
			up = maxf(up, at.y)
			ahead = maxf(ahead, at.z)
			behind = minf(behind, at.z)
		var on: float = 2.0 * (ahead - behind) / frames  # how far the game moves it in a frame
		var stands: int = 0
		var slip: float = 0.0
		for frame: int in frames:
			if maxf(path[frame].y, path[frame + 1].y) < FOOT_DOWN:
				stands += 1
				slip = maxf(slip, (path[frame + 1] - path[frame] + Vector3(0.0, 0.0, on)).length())
		check(up > FOOT_UP, "walk: foot %s is lifted (%.1f cm)" % [side, up * 100.0])
		check(stands >= frames / 2 - 2 and slip < FOOT_SLIP, "walk: foot %s stands without sliding (%d of %d frames, %.1f mm a frame)" % [side, stands, frames, slip * 1000.0])
	_rest()


## A hit hurts: its open eyes and its smile sink out of sight while it is bowled back, and are there again at the end.
func _check_hurt_face() -> void:
	for stuff: String in [LookToon.EYE, "M_Tongue"]:
		var face: Array = _points(stuff)
		var head: int = _skeleton.find_bone("head")
		for moment: Vector2 in [Vector2(0.0, 0.0), Vector2(0.2, 1.0), Vector2(0.8, 0.0)]:  # seconds into the hit, hidden or not
			_player.play("hit")
			_player.seek(moment.x, true)
			_skeleton.force_update_all_bone_transforms()
			var with_head: Transform3D = _skeleton.get_bone_global_pose(head) * _skeleton.get_bone_global_rest(head).affine_inverse()
			var sunk: float = 0.0
			for item: Array in face:
				sunk += (with_head.affine_inverse() * _posed(_skeleton, item)).distance_to(item[0]) / face.size()
			check((sunk > 0.01) == (moment.y > 0.5), "hit at %.1f s: %s is %.1f cm from its place" % [moment.x, stuff, sunk * 100.0])
	_rest()


## The attack opens its mouth wide: it has to stay on the face, not come off it.
func _check_shout() -> void:
	var head: int = _skeleton.find_bone("head")
	for stuff: String in ["M_Mouth", "M_Tongue"]:
		var mouth: Array = _points(stuff)
		var off: float = 0.0
		_player.play("attack")
		var t: float = 0.0
		while t <= _player.current_animation_length:
			_player.seek(t, true)
			_skeleton.force_update_all_bone_transforms()
			var with_head: Transform3D = _skeleton.get_bone_global_pose(head) * _skeleton.get_bone_global_rest(head).affine_inverse()
			for item: Array in mouth:
				off = maxf(off, (with_head.affine_inverse() * _posed(_skeleton, item)).z - (item[0] as Vector3).z)
			t += STEP
		check(not mouth.is_empty() and off < MOUTH_OFF, "attack: %s stays on its face (%.1f mm off)" % [stuff, off * 1000.0])
	_rest()


## Asleep on the Team page its mouth is closed by the names of its materials (TeamSleep.MOUTHS): a line under it in another one would hang open.
func _check_mouth_shuts() -> void:
	var middle: float = _box(_points("M_Mouth", "mouth")).get_center().y
	var line: Array = _points("M_Dark", "mouth")
	check(not line.is_empty() and _box(line).position.y > middle, "no line hangs under its mouth when it sleeps")


func _rest() -> void:
	_player.stop()
	_skeleton.reset_bone_poses()
	_skeleton.force_update_all_bone_transforms()


## Turns the head aside and up (degrees) as TitanGaze does: half on the neck, half on the head.
func _turn_head(turn: Vector2) -> void:
	_skeleton.reset_bone_poses()  # or the turn before is still in the head
	for bone: String in ["neck", "head"]:
		var b: int = _skeleton.find_bone(bone)
		var pose: Transform3D = _skeleton.get_bone_global_rest(b) if bone == "neck" else _skeleton.get_bone_global_pose(b)
		pose.basis = Basis(Vector3.UP, deg_to_rad(turn.x) * 0.5) * Basis(Vector3.RIGHT, -deg_to_rad(turn.y) * 0.5) * pose.basis
		_skeleton.set_bone_global_pose(b, pose)
		_skeleton.force_update_all_bone_transforms()


func _material(named: String) -> BaseMaterial3D:
	for node: Node in _model.find_children("*", "MeshInstance3D", true, false):
		var mesh: Mesh = (node as MeshInstance3D).mesh
		for s: int in mesh.get_surface_count():
			if mesh.surface_get_material(s).resource_name == named:
				return mesh.surface_get_material(s) as BaseMaterial3D
	return null


## The points drawn in `material` as [rest position, influences, normal] (_posed reads the first two); with `bone`, those it mostly moves.
func _points(material: String, bone: String = "") -> Array:
	var out: Array = []
	for node: Node in _model.find_children("*", "MeshInstance3D", true, false):
		var mi := node as MeshInstance3D
		for surface: int in mi.mesh.get_surface_count():
			if not _drawn_in(mi, surface, material):
				continue
			var arrays: Array = mi.mesh.surface_get_arrays(surface)
			var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
			var bones: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
			var weights: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
			var per: int = bones.size() / verts.size()
			for v: int in verts.size():
				var influences: Array = []
				var share: float = 0.0
				for w: int in range(v * per, v * per + per):
					if weights[w] > 0.0:
						var named: String = _bind_name(mi.skin, _skeleton, bones[w])
						influences.append([_skeleton.find_bone(named), mi.skin.get_bind_pose(bones[w]), weights[w]])
						share += weights[w] * float(named == bone)
				if bone.is_empty() or share > 0.6:
					out.append([verts[v], influences, normals[v]])
	return out


func _now(items: Array) -> PackedVector3Array:
	var out: PackedVector3Array = []
	for item: Array in items:
		out.append(_posed(_skeleton, item))
	return out


func _box(items: Array) -> AABB:
	if items.is_empty():
		return AABB()
	var box := AABB(items[0][0], Vector3.ZERO)
	for item: Array in items:
		box = box.expand(item[0])
	return box


## The shortest way between two clouds of points.
func _apart(a: PackedVector3Array, b: PackedVector3Array) -> float:
	var least: float = INF
	for p: Vector3 in a:
		for q: Vector3 in b:
			least = minf(least, p.distance_squared_to(q))
	return sqrt(least)
