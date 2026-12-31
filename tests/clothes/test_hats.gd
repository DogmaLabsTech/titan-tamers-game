extends GameTest
## The shop's hats on the hero (HatFit, HatArms), on the model by itself:
## - each hat goes on and comes off again and leaves the hero as he was, his face included;
## - its front comes down to his brows and leaves his eyes free, and it lies close to his head all round;
## - its other colours are the same hat with another picture, each hat's own;
## - no point of his head or hair is outside the hat that covers it;
## - nor while he runs, stops, turns and drops with his hair swinging (TamerHair);
## - in every move his arms stay out of the hat, and never jump from one moment to the next;
## - a move that keeps the arms away from the hat is left exactly as it is.

const MODEL: String = "res://assets/story/tamer/tamer.glb"
## How many moments of each move are looked at.
const MOMENTS: int = 14
## An arm may be this deep in a hat (metres): a sleeve that presses the brim.
const PRESSES: float = 0.022
## Played, a fist that flies past a brim may touch it this deep for a moment (metres).
const PASSES: float = 0.045
## So few points may peek out (a lock's tip between two of the hat's own measures).
const PEEKS: int = 3
## Where the brows end and the eyes begin, and the most room there may be in a hat's rim, from the head's middle (metres).
const BROW: float = 1.478
const LASHES: float = 1.431
const CLOSE: float = 0.186
## Moves that keep the arms far below any hat.
const QUIET: Array[StringName] = [&"idle", &"walk", &"ride"]
const NOT_MOVES: Array[StringName] = [&"RESET"]

var kid: Node3D
var body: MeshInstance3D
var sk: Skeleton3D
var player: AnimationPlayer


func run() -> void:
	kid = (load(MODEL) as PackedScene).instantiate() as Node3D
	root.add_child(kid)
	LookToon.apply(kid)
	sk = kid.find_child("Skeleton3D", true, false) as Skeleton3D
	body = HatFit._body(kid)
	player = kid.find_children("*", "AnimationPlayer", true, false)[0] as AnimationPlayer
	player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	await wait_frames(2)
	var hats: PackedStringArray = ids()
	check(hats.size() >= 8, "there are at least 8 hats, not %d" % hats.size())
	var own: Mesh = body.mesh
	for hat: String in hats:
		var worn: Node3D = HatFit.wear(kid, hat)
		check(worn != null and body.mesh != own, "%s goes on" % hat)
		if worn == null:
			continue
		check(body.get_blend_shape_count() == own.get_blend_shape_count(), "%s keeps the face's shapes" % hat)
		check(body.get_surface_override_material(0) is ShaderMaterial, "%s keeps the hero's own shading" % hat)
		sits(hat, worn)
		covers(hat, worn)
		covers_moving(hat, worn)
		clears_the_arms(hat)
		other_colours(hat, worn)
	HatFit.take_off(kid)
	check(body.mesh == own and sk.get_node_or_null(NodePath(HatFit.NODE)) == null and sk.get_node_or_null("HatArms") == null, "taken off, nothing is left of it")


static func ids() -> PackedStringArray:
	var out := PackedStringArray()
	for file: String in ResourceLoader.list_directory(HatFit.HATS):
		if file.ends_with(".glb"):
			out.append(file.get_basename())
	return out


## The hero's eyebrows go up to 1.472 m, his upper lashes to 1.431 (tamer.glb).
func sits(hat: String, worn: Node3D) -> void:
	var low: float = 9.0
	for node: MeshInstance3D in worn.find_children("*", "MeshInstance3D", true, false):
		for p: Vector3 in node.mesh.get_faces():
			if absf(atan2(p.x, -p.z)) < deg_to_rad(14.0) and p.z < 0.0:
				low = minf(low, p.y)
	check(low < BROW and low > LASHES + 0.012, "%s: the front ends at %.3f m, not at the brows" % [hat, low])
	var hold: Dictionary = HatFit._hold(hat, HatFit.HATS)
	var turns: int = int(hold["turns"])
	var rows: int = int(hold["rows"])
	for i: int in turns:
		var row: int = ceili((float(hold["rim"][i]) + PI / 2.0) / PI * rows + 0.01)
		var room: float = 9.0
		for up: int in range(row, mini(row + 4, rows)):  # (a visor's corner may hang before the lowest)
			room = minf(room, float(hold["hold"][up * turns + i]) * cos((up + 0.5) / rows * PI - PI / 2.0))
		check(room < CLOSE, "%s: %.0f mm from the head's middle at its rim, too wide (%d of %d round)" % [hat, room * 1000.0, i, turns])


func other_colours(hat: String, plain: Node3D) -> void:
	var ids_of: PackedStringArray = HatFit.colours(hat)
	check(ids_of.size() >= 3, "%s comes in at least 3 more colours, not %d" % [hat, ids_of.size()])
	var seen: Array[Texture2D] = [_picture(plain)]
	for id: String in ids_of:
		var worn: Node3D = HatFit.wear(kid, id)
		check(worn != null and _picture(worn) != null and not seen.has(_picture(worn)), "%s has a picture of its own" % id)
		if worn != null:
			seen.append(_picture(worn))
	check(_picture(HatFit.wear(kid, hat)) == seen[0], "%s is itself again after its other colours" % hat)


func _picture(worn: Node3D) -> Texture2D:
	var mesh_node := worn.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D
	return (mesh_node.get_surface_override_material(0) as ShaderMaterial).get_shader_parameter(&"albedo_texture") as Texture2D


## A line from the head's middle to any point of the head or the hair never goes through the hat.
func covers(hat: String, worn: Node3D) -> void:
	var faces := PackedVector3Array()
	for node: MeshInstance3D in worn.find_children("*", "MeshInstance3D", true, false):
		faces.append_array(node.mesh.get_faces())
	var solid := TriangleMesh.new()
	solid.create_from_faces(faces)
	var m: Array = HatFit._hold(hat, HatFit.HATS)["middle"]
	var middle := Vector3(m[0], m[2], -float(m[1]))
	var out: int = 0
	var worst := Vector3.ZERO
	for p: Vector3 in body.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]:
		if p.y > HatFit.NECK and p.distance_to(middle) > 0.05 and not solid.intersect_segment(middle, p).is_empty():
			out += 1
			worst = p
	check(out <= PEEKS, "%s: %d points of the head stick out of it, one at %s" % [hat, out, worst])


## The same while he moves: each point of the head's upper part where its bones have it, the hair swung by TamerHair along a wild path.
func covers_moving(hat: String, worn: Node3D) -> void:
	var faces := PackedVector3Array()
	for node: MeshInstance3D in worn.find_children("*", "MeshInstance3D", true, false):
		faces.append_array(node.mesh.get_faces())
	var solid := TriangleMesh.new()
	solid.create_from_faces(faces)
	var m: Array = HatFit._hold(hat, HatFit.HATS)["middle"]
	var middle := Vector3(m[0], m[2], -float(m[1]))
	var arrays: Array = body.mesh.surface_get_arrays(0)
	var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var bones: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
	var weights: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
	var per: int = bones.size() / points.size()
	var binds: Array[Transform3D] = []
	var of_bone := PackedInt32Array()
	var swings := PackedByteArray()
	for b: int in body.skin.get_bind_count():
		var bone: int = sk.find_bone(body.skin.get_bind_name(b)) if body.skin.get_bind_name(b) != &"" else body.skin.get_bind_bone(b)
		of_bone.append(bone)
		binds.append(body.skin.get_bind_pose(b))
		var called: String = sk.get_bone_name(bone)
		swings.append(1 if called == "cap" or called.begins_with("hair") else 0)
	var loose := PackedInt32Array()
	for i: int in points.size():
		var share: float = 0.0
		for k: int in per:
			share += weights[i * per + k] if swings[bones[i * per + k]] == 1 else 0.0
		if share > 0.02 and points[i].y > HatFit.NECK:
			loose.append(i)
	var head: int = sk.find_bone("head")
	var hair := TamerHair.new(sk)
	var most: int = 0
	var where: String = ""
	for move: String in ["run", "stop", "turn", "fall", "cheer"]:
		player.play(move)
		hair.reset()
		var long: float = player.get_animation(move).length
		for i: int in 40:
			player.seek(fposmod(i / 30.0, long), true)
			var t: float = i / 30.0
			kid.position = Vector3(sin(t * 5.0) * 1.0, absf(sin(t * 9.0)) * 0.5, -5.0 * t)
			kid.rotation.y = sin(t * 4.0) * 1.2
			hair.step(1.0 / 30.0)
			if i % 8 != 7:
				continue
			var to_hat: Transform3D = sk.get_bone_global_rest(head) * sk.get_bone_global_pose(head).affine_inverse()
			var now: Array[Transform3D] = []
			for b: int in binds.size():
				now.append(to_hat * sk.get_bone_global_pose(of_bone[b]) * binds[b])
			var out: int = 0
			for v: int in loose:
				var p := Vector3.ZERO
				for k: int in per:
					var w: float = weights[v * per + k]
					if w > 0.0:
						p += now[bones[v * per + k]] * points[v] * w
				if not solid.intersect_segment(middle, p).is_empty():
					out += 1
			if out > most:
				most = out
				where = "%s, step %d" % [move, i]
	kid.transform = Transform3D.IDENTITY
	print("%s: %d of %d loose points out while moving (%s)" % [hat, most, loose.size(), where])
	check(most <= PEEKS, "%s: %d points of the hair come through while he moves (%s)" % [hat, most, where])


func clears_the_arms(hat: String) -> void:
	var arms := sk.get_node_or_null("HatArms") as HatArms
	check(arms != null, "%s: the arms look out for it" % hat)
	if arms == null:
		return
	arms.active = false  # by hand here
	var before: float = 0.0
	var deepest: float = 0.0
	var deep_at: String = ""
	var played: float = 0.0
	var played_at: String = ""
	for move: StringName in player.get_animation_list():
		if NOT_MOVES.has(move):
			continue
		var long: float = player.get_animation(move).length
		player.play(move)
		var reaches: bool = false
		for i: int in MOMENTS:
			player.seek(long * i / (MOMENTS - 1), true)
			var was: Array[Quaternion] = [_arm(0), _arm(1)]
			var deep: Array[float] = [arms.depth(sk, HatArms.SIDES[0]), arms.depth(sk, HatArms.SIDES[1])]
			arms.clear(sk)
			for s: int in 2:
				if QUIET.has(move):
					check(was[s].angle_to(_arm(s)) < 0.001, "%s: %s is left exactly as it is" % [hat, move])
				before = maxf(before, deep[s])
				reaches = reaches or deep[s] > 0.0
				if arms.depth(sk, HatArms.SIDES[s]) > deepest:
					deepest = arms.depth(sk, HatArms.SIDES[s])
					deep_at = "%s, moment %d" % [move, i]
		if reaches:
			var worst: float = _play(arms, hat, move, long)
			if worst > played:
				played = worst
				played_at = move
	print("%s: arms %.0f mm in it if nothing held them off; %.0f mm with HatArms (%s), played %.0f mm (%s)" % [hat, before * 1000.0, deepest * 1000.0, deep_at, played * 1000.0, played_at])
	check(deepest <= PRESSES, "%s: an arm is %.0f mm in it (%s)" % [hat, deepest * 1000.0, deep_at])
	check(played <= PASSES, "%s: an arm passes %.0f mm into it (%s)" % [hat, played * 1000.0, played_at])


## Plays `move` at 60 frames a second; returns how deep an arm is in the hat at the worst moment.
func _play(arms: HatArms, hat: String, move: StringName, long: float) -> float:
	var worst: float = 0.0
	var turned: Array[Quaternion] = []
	for i: int in ceili(long * 60.0) + 1:
		player.seek(minf(i / 60.0, long), true)
		var was: Array[Quaternion] = [_arm(0), _arm(1)]
		arms.step_on(sk, 1.0 if i == 0 else 1.0 / 60.0)
		for s: int in 2:
			var turn: Quaternion = (_arm(s) * was[s].inverse()).normalized()
			if i > 0:
				check(turned[s].angle_to(turn) <= HatArms.FASTEST / 60.0 + 0.005, "%s: an arm jumps in %s" % [hat, move])
				turned[s] = turn
			else:
				turned.append(turn)
			worst = maxf(worst, arms.depth(sk, HatArms.SIDES[s]))
	return worst


func _arm(side: int) -> Quaternion:
	return sk.get_bone_pose_rotation(sk.find_bone("upper_arm" + HatArms.SIDES[side]))
