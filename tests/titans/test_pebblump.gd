extends "res://tests/titans/test_titan_motion.gd"
## Pebblump is one stone with a face (scripts/titans/blender/build_pebblump.py): its eyes sit in the rock, well apart; feet and
## pebbles are baked into the same picture as the rock; its rock never bends, so nothing slides on it (only the moss's rim is loose); its stone lids are
## out of the way when it stands; now and then it squats for a moment and winks, and blinks by itself, shortly (long, it would look asleep); its
## smash lands when a strike does; and however a fight turns its head or folds its legs, it stays on the ground.

const ID: String = "pebblump"
## The lids' part of the skin (_parts): what rides the bones whose names start so.
const LID: String = "lid"
## The farthest any point of an eye stands off the skin, and the least room between the two eyes (m).
const PROUD: float = 0.018
const APART: float = 0.10
## Bones with parts of their own in the skin's picture: the rest of the skin is the boulder.
const OWN: Array[String] = ["frontpaw", "hindpaw", "sprout", "moss", LID]
## How far a point's bone weights may differ from the boulder's (the file rounds them).
const SAME: float = 0.02
## The share of an eye the lid may cover while it is open, must cover while it is shut, and at most covers of the other while it winks.
const OPEN: float = 0.3
const SHUT: float = 0.97
const PEEK: float = 0.3
## How long its squat lasts (s, least and most), and how far down that is (m).
const SQUAT_TIME: Vector2 = Vector2(0.5, 1.2)
const SQUAT: float = 0.04
## The longest an eye may stay half shut (between OPEN and SHUT): longer, and the kind face looks cross or sleepy (s).
const HALF_SHUT: float = 0.1
## The longest both eyes may be shut in idle, and the least time between such a blink and its wink (s).
const BLINK: float = 0.2
const BLINK_APART: float = 0.8
## How far the round mouth of the hit comes out of the rock (m).
const MOUTH_OUT: float = 0.02
## When the smash's front feet come down (s): a plain strike lands at FightFx.DASH_TIME.
const LANDS: Vector2 = Vector2(0.28, 0.31)
## In the air a foot rides under the belly: the most it may hang below its place there, while the stone is so far up (m).
const HANGS: float = 0.03
const UP: float = 0.05
## In its squat, and as the smash sinks into the ground, its feet slide out at least so far (m).
const SLIDES: float = 0.02
const LIFTED: float = 0.03
## The most a foot may slide in one STEP while it stands (m), and from when on it is looked at: the smash pushes its feet apart first (s).
const SKIDS: float = 0.01
const SKIDS_FROM: Dictionary[String, float] = {"attack": 0.47, "hit": 0.0}
## How high every foot comes in the walk at least (m).
const STEPS: float = 0.04
## How far (m) the belly may press into the ground when a fight folds its legs on top of the move.
const PRESSED: float = 0.02


func run() -> void:
	var titan := TitanModel.new()
	root.add_child(titan)
	check(titan.load_titan(ID) == OK, "%s loads" % ID)
	var skeleton: Skeleton3D = titan.find_children("*", "Skeleton3D", true, false)[0]
	var parts: Dictionary[String, Dictionary] = _parts(titan, skeleton)
	var eyes: Array[Dictionary] = _eyes(parts)
	_check_seated(parts, eyes)
	_check_one_stone(parts, eyes)
	if check_has(parts, LID):
		_check_lids(titan, skeleton, parts, eyes)
	_check_smash(titan, skeleton)
	_check_feet_ride(titan, skeleton)
	_check_no_skid(titan, skeleton)
	_check_steps(titan, skeleton)
	_check_mouth(titan, skeleton, parts["M_Dark"])
	titan.free()
	_check_paint()
	await _check_fight()


## The kit's own checks of a titan built on it (test_titan_skin.gd, KIT_BUILT): every surface is painted and drawn as titan skin,
## and both eyes are one material that the game does not blink (it has lids of its own for that).
func _check_paint() -> void:
	var model: Node = (load(TitanModel.path_for(ID)) as PackedScene).instantiate()
	LookToon.apply(model)
	var eyes: int = 0
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		var mesh_node := node as MeshInstance3D
		for s: int in mesh_node.mesh.get_surface_count():
			var own := mesh_node.mesh.surface_get_material(s) as BaseMaterial3D
			var drawn := mesh_node.get_surface_override_material(s) as ShaderMaterial
			check(drawn != null and drawn.shader.resource_path == LookToon.TITAN_SHADER, "%s is drawn as titan skin" % own.resource_name)
			check((mesh_node.mesh as ArrayMesh).surface_get_format(s) & Mesh.ARRAY_FORMAT_COLOR != 0 and own.vertex_color_use_as_albedo,
				"%s came in with its painted colours" % own.resource_name)
			if own.resource_name == LookToon.EYE_STILL:
				eyes += 1
				check(drawn.get_shader_parameter(&"eye") == 1.0 and drawn.get_shader_parameter(&"blink") != 1.0, "the eyes shine, and only its own lids shut them")
	check(eyes == 1, "the painted eyes are one material (%d)" % eyes)
	model.free()


func check_has(parts: Dictionary[String, Dictionary], material: String) -> bool:
	check(parts.has(material), "%s has a %s for each eye" % [ID, material])
	return parts.has(material)


## {material: {"at": points at rest, "tris": indices, "ride": [[bone, bind pose, weight], ...] a point, "names": {bone: weight}
## a point}}; the skin's lids are taken out of it, as a part of their own (LID).
func _parts(model: Node, skeleton: Skeleton3D) -> Dictionary[String, Dictionary]:
	var out: Dictionary[String, Dictionary] = {}
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		var mesh_node := node as MeshInstance3D
		var skin: Skin = mesh_node.skin
		for s: int in mesh_node.mesh.get_surface_count():
			var name: String = mesh_node.mesh.surface_get_material(s).resource_name
			var arrays: Array = mesh_node.mesh.surface_get_arrays(s)
			var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var bones: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
			var weights: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
			var per: int = bones.size() / at.size()
			var ride: Array = []
			for v: int in at.size():
				var own: Array = []
				for w: int in per:
					if weights[v * per + w] > 0.0:
						var bind: int = bones[v * per + w]
						var bone: int = skin.get_bind_bone(bind)
						own.append([bone if bone >= 0 else skeleton.find_bone(skin.get_bind_name(bind)), skin.get_bind_pose(bind), weights[v * per + w]])
				ride.append(own)
			out[name] = {"at": at, "tris": arrays[Mesh.ARRAY_INDEX], "ride": ride, "names": _names(ride, skeleton)}
	var skin_tris: PackedInt32Array = out["M_Body"]["tris"]
	var rock := PackedInt32Array()
	var lids := PackedInt32Array()
	for i: int in skin_tris.size():
		var named: Dictionary = out["M_Body"]["names"][skin_tris[i]]
		if named.keys().any(func(bone: String) -> bool: return bone.begins_with(LID)):
			lids.append(skin_tris[i])
		else:
			rock.append(skin_tris[i])
	if not lids.is_empty():
		out[LID] = out["M_Body"].duplicate()
		out[LID]["tris"] = lids
		out["M_Body"]["tris"] = rock
	return out


## Each point's {bone name: weight}.
func _names(ride: Array, skeleton: Skeleton3D) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for own: Array in ride:
		var named: Dictionary = {}
		for one: Array in own:
			var bone: String = skeleton.get_bone_name(one[0])
			named[bone] = float(named.get(bone, 0.0)) + float(one[2])
		out.append(named)
	return out


## The two eyes: {"at", "ride", "names", "way"} each, `way` the way it looks out of the rock (level).
func _eyes(parts: Dictionary[String, Dictionary]) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for side: float in [1.0, -1.0]:
		var eye: Dictionary = {"at": PackedVector3Array(), "ride": [], "names": []}
		for material: String in parts:
			if material != LookToon.EYE and material != LookToon.EYE_STILL and not LookToon.EYE_PARTS.has(material):
				continue
			for v: int in (parts[material]["at"] as PackedVector3Array).size():
				if parts[material]["at"][v].x * side > 0.0:
					eye["at"].append(parts[material]["at"][v])
					eye["ride"].append(parts[material]["ride"][v])
					eye["names"].append(parts[material]["names"][v])
		var middle := Vector3.ZERO
		for p: Vector3 in eye["at"]:
			middle += p / (eye["at"] as PackedVector3Array).size()
		eye["way"] = Vector3(middle.x, 0.0, middle.z).normalized()
		out.append(eye)
	return out


func _mesh_of(at: PackedVector3Array, tris: PackedInt32Array) -> TriangleMesh:
	var faces := PackedVector3Array()
	for i: int in tris:
		faces.append(at[i])
	var mesh := TriangleMesh.new()
	mesh.create_from_faces(faces)
	return mesh


## How far `p` stands off the mesh towards `way` (m; under 0: inside it). INF when it lies beside it.
func _off(mesh: TriangleMesh, p: Vector3, way: Vector3) -> float:
	var nearest: float = INF
	for i: int in 9:  # a ray can slip between two faces: some more close round it
		var aside := Vector3.ZERO if i == 0 else Vector3(cos(i * 0.8), sin(i * 0.8), 0.0) * 0.0015
		var hit: Dictionary = mesh.intersect_ray(p + aside + way * 0.4, -way)
		if not hit.is_empty():
			nearest = minf(nearest, (p - (hit["position"] as Vector3)).dot(way))
	return nearest


func _check_seated(parts: Dictionary[String, Dictionary], eyes: Array[Dictionary]) -> void:
	var skin: TriangleMesh = _mesh_of(parts["M_Body"]["at"], parts["M_Body"]["tris"])
	var proud: float = -INF
	var apart: float = INF
	for eye: Dictionary in eyes:
		check((eye["at"] as PackedVector3Array).size() > 100, "%s has two eyes" % ID)
		for p: Vector3 in eye["at"]:
			proud = maxf(proud, _off(skin, p, eye["way"]))
			apart = minf(apart, absf(p.x) * 2.0)
	check(proud < PROUD, "the eyes sit in the rock: they stand %.1f mm off it at most" % (proud * 1000.0))
	check(apart > APART, "the eyes are well apart (%.3f m)" % apart)
	if parts.has(LID):
		var lids: float = -INF
		for i: int in parts[LID]["tris"]:
			var p: Vector3 = parts[LID]["at"][i]
			lids = maxf(lids, _off(skin, p, Vector3(signf(p.x) * eyes[0]["way"].x, 0.0, eyes[0]["way"].z)))
		check(lids < PROUD + 0.012, "the open lids are only a brow over the eyes (%.1f mm off the rock)" % (lids * 1000.0))


## Feet in the rock's own picture, each on its paw's bone alone; all other skin, the eyes too, moves as one stone.
func _check_one_stone(parts: Dictionary[String, Dictionary], eyes: Array[Dictionary]) -> void:
	check(not parts.has("M_Stone"), "the feet are painted with the rock, not in a flat colour of their own")
	var feet: Dictionary = {}
	var stone: Dictionary = {}
	var worst: float = 0.0
	for named: Dictionary in parts["M_Body"]["names"] + eyes[0]["names"] + eyes[1]["names"]:
		var own: String = ""
		for bone: String in named:
			for start: String in OWN:
				if bone.begins_with(start):
					own = bone
		if own.is_empty():
			if stone.is_empty():
				stone = named
			for bone: String in named.keys() + stone.keys():
				worst = maxf(worst, absf(float(named.get(bone, 0.0)) - float(stone.get(bone, 0.0))))
		elif own.contains("paw"):
			feet[own] = maxf(float(feet.get(own, 0.0)), 1.0 - float(named[own]))
	check(worst < SAME, "the boulder and its eyes move as one stone (weights %.2f apart at most)" % worst)
	check(feet.size() == 4, "each foot has skin of its own (%s)" % ", ".join(feet.keys()))
	for foot: String in feet:
		check(feet[foot] < SAME, "%s: the foot rides its own bone alone" % foot)


func _posed(skeleton: Skeleton3D, part: Dictionary, step: int = 1) -> PackedVector3Array:
	var out := PackedVector3Array()
	for v: int in range(0, (part["at"] as PackedVector3Array).size(), step):
		var at := Vector3.ZERO
		for own: Array in part["ride"][v]:
			at += own[2] * (skeleton.get_bone_global_pose(own[0]) * own[1] * part["at"][v])
		out.append(at)
	return out


## The share of each eye behind its lid, as the skeleton stands now.
func _covered(skeleton: Skeleton3D, lids: Dictionary, eyes: Array[Dictionary]) -> Vector2:
	var mesh: TriangleMesh = _mesh_of(_posed(skeleton, lids), lids["tris"])
	var out := Vector2.ZERO
	var head: Basis = (skeleton.get_bone_global_pose(skeleton.find_bone("chest")) * skeleton.get_bone_global_rest(skeleton.find_bone("chest")).affine_inverse()).basis.orthonormalized()
	for i: int in 2:
		var points: PackedVector3Array = _posed(skeleton, eyes[i], 9)
		var way: Vector3 = head * (eyes[i]["way"] as Vector3)
		var behind: int = 0
		for p: Vector3 in points:
			behind += int(not mesh.intersect_ray(p, way).is_empty())
		out[i] = float(behind) / points.size()
	return out


func _check_lids(titan: TitanModel, skeleton: Skeleton3D, parts: Dictionary[String, Dictionary], eyes: Array[Dictionary]) -> void:
	var player: AnimationPlayer = titan.animation_player()
	for move: String in ["idle", "attack", "hit", "walk"]:
		titan.hold(move, 0.0)
		var at_rest: Vector2 = _covered(skeleton, parts[LID], eyes)
		check(maxf(at_rest.x, at_rest.y) < OPEN, "%s starts with its eyes open (%.2f and %.2f covered)" % [move, at_rest.x, at_rest.y])
	var hips: int = skeleton.find_bone("hips")
	var stands: float = skeleton.get_bone_global_rest(hips).origin.y
	var squat: float = 0.0
	var winked: PackedFloat32Array = []
	var blinked: PackedFloat32Array = []
	var shut: bool = false
	var dark: float = 0.0
	var longest_dark: float = 0.0
	var t: float = 0.0
	while t < player.get_animation("idle").length:
		titan.hold("idle", t)
		var now: Vector2 = _covered(skeleton, parts[LID], eyes)
		if stands - skeleton.get_bone_global_pose(hips).origin.y > SQUAT:
			squat += STEP
		if maxf(now.x, now.y) >= SHUT and minf(now.x, now.y) < PEEK:
			winked.append(t)
		if minf(now.x, now.y) >= PEEK:
			blinked.append(t)
			shut = shut or minf(now.x, now.y) >= SHUT
			dark += STEP
			longest_dark = maxf(longest_dark, dark)
		else:
			dark = 0.0
		t += STEP
	check(squat >= SQUAT_TIME.x and squat <= SQUAT_TIME.y, "it squats for a moment (%.2f s)" % squat)
	check(winked.size() * STEP > 0.3, "and winks with one eye (%.2f s)" % (winked.size() * STEP))
	check(shut and longest_dark <= BLINK, "it blinks, both eyes shut, and shortly (%.2f s at most)" % longest_dark)
	var apart: float = INF
	for blink: float in blinked:
		for wink: float in winked:
			apart = minf(apart, absf(blink - wink))
	check(apart >= BLINK_APART, "a blink never comes near its wink (%.2f s)" % apart)
	for move: String in ["idle", "attack", "hit"]:
		var half := Vector2.ZERO
		var longest: float = 0.0
		var tight: bool = false
		t = 0.0
		while t < player.get_animation(move).length:
			titan.hold(move, t)
			var now: Vector2 = _covered(skeleton, parts[LID], eyes)
			for i: int in 2:
				half[i] = half[i] + STEP if now[i] > OPEN and now[i] < SHUT else 0.0
			longest = maxf(longest, maxf(half.x, half.y))
			tight = tight or (minf(now.x, now.y) >= SHUT and move != "idle")
			t += STEP
		check(longest <= HALF_SHUT, "%s: no eye stays half shut (%.2f s at most)" % [move, longest])
		check(tight or move == "idle", "%s: it shuts both eyes" % move)
	for way: Array in [["hit", "lid.L.chest", "lid.HL.chest", "screws up its eyes (> <), it does not smile them shut"], ["attack", "lid.HL.chest", "lid.L.chest", "shuts its eyes in a happy arc"]]:
		titan.hold(way[0], 0.36)
		check(_moved(skeleton, way[1]) > MOUTH_OUT and _moved(skeleton, way[2]) < 0.001, "%s: it %s" % [way[0], way[3]])


## How far a bone stands from where it rests on its parent (m).
func _moved(skeleton: Skeleton3D, bone_name: String) -> float:
	var bone: int = skeleton.find_bone(bone_name)
	check(bone >= 0, "it has the bone %s" % bone_name)
	return (skeleton.get_bone_pose_position(bone) - skeleton.get_bone_rest(bone).origin).length()


## Struck, its smile gives way to a small round mouth, and comes back.
func _check_mouth(titan: TitanModel, skeleton: Skeleton3D, dark: Dictionary) -> void:
	for mouth: String in ["oh", "grin"]:
		var room: float = 0.0  # what its faces enclose: more than 0 when they are drawn from outside (a face is drawn on the side its points run clockwise)
		for i: int in range(0, (dark["tris"] as PackedInt32Array).size(), 3):
			var a: int = dark["tris"][i]
			if (dark["names"][a] as Dictionary).has(mouth + ".head"):
				var at: Vector3 = dark["at"][a]
				room += at.dot((dark["at"][dark["tris"][i + 2]] - at).cross(dark["at"][dark["tris"][i + 1]] - at)) / 6.0
		check(room > 0.000001, "the mouth '%s' is drawn from outside (%.2f cm3)" % [mouth, room * 1000000.0])
	var out: PackedFloat32Array = []
	for t: float in [0.0, 0.2, titan.animation_player().get_animation("hit").length]:
		titan.hold("hit", t)
		for mouth: String in ["oh.head", "smile.head"]:
			var bone: int = skeleton.find_bone(mouth)
			check(bone >= 0, "it has a mouth on %s" % mouth)
			out.append((skeleton.get_bone_pose_position(bone) - skeleton.get_bone_rest(bone).origin).length())
	check(out[2] > MOUTH_OUT and out[3] > MOUTH_OUT, "a hit swaps its smile for a round mouth (%.3f and %.3f m)" % [out[2], out[3]])
	check(maxf(out[0] + out[1], out[4] + out[5]) < 0.001, "and it smiles before and after")
	var laugh: int = skeleton.find_bone("grin.head")
	titan.hold("attack", 0.25)
	check(laugh >= 0 and (skeleton.get_bone_pose_position(laugh) - skeleton.get_bone_rest(laugh).origin).length() > MOUTH_OUT, "it leaps into its smash with an open grin")


## The smash lands with the strike: the front feet leave the ground and are back on it at LANDS.
func _check_smash(titan: TitanModel, skeleton: Skeleton3D) -> void:
	var paw: int = skeleton.find_bone("frontpaw.L")
	titan.hold("attack", 0.0)
	var ground: float = skeleton.get_bone_global_pose(paw).origin.y
	var up_at: float = -1.0
	var down_at: float = -1.0
	var t: float = 0.0
	while t < titan.animation_player().get_animation("attack").length and down_at < 0.0:
		titan.hold("attack", t)
		var up: float = skeleton.get_bone_global_pose(paw).origin.y - ground
		if up > LIFTED:
			up_at = t
		elif up_at >= 0.0 and up < 0.006:
			down_at = t
		t += STEP
	check(up_at >= 0.0, "the smash lifts its front feet")
	check(down_at >= LANDS.x and down_at <= LANDS.y, "and brings them down when a strike lands (%.2f s)" % down_at)
	for move: String in ["attack", "hit"]:  # and once it is back it stands on its feet, it does not hover
		titan.hold(move, titan.animation_player().get_animation(move).length - 0.2)
		for foot: String in ["frontpaw.L", "frontpaw.R", "hindpaw.L", "hindpaw.R"]:
			var bone: int = skeleton.find_bone(foot)
			var gap: float = skeleton.get_bone_global_pose(bone).origin.y - skeleton.get_bone_global_rest(bone).origin.y
			check(absf(gap) < 0.006, "%s: %s stands on the ground at the end (%.1f mm)" % [move, foot, gap * 1000.0])


## Off the ground its feet stay close under the belly (no gap opens), and under its whole weight they slide out into sight.
func _check_feet_ride(titan: TitanModel, skeleton: Skeleton3D) -> void:
	var stone: int = skeleton.find_bone("stone.chest")
	for move: String in ["attack", "hit"]:
		var hangs: float = 0.0
		var flew: bool = false
		var t: float = 0.0
		while t < titan.animation_player().get_animation(move).length:
			titan.hold(move, t)
			var ride: Transform3D = skeleton.get_bone_global_pose(stone) * skeleton.get_bone_global_rest(stone).affine_inverse()
			for foot: String in ["frontpaw.L", "frontpaw.R", "hindpaw.L", "hindpaw.R"]:
				var bone: int = skeleton.find_bone(foot)
				var rest: Vector3 = skeleton.get_bone_global_rest(bone).origin
				var home: Vector3 = ride * rest
				if home.y - rest.y > UP:
					flew = true
					hangs = maxf(hangs, home.y - skeleton.get_bone_global_pose(bone).origin.y)
			t += STEP
		check(flew and hangs < HANGS, "%s: in the air no foot hangs loose under the belly (%.1f cm at most)" % [move, hangs * 100.0])
	for moment: Array in [["idle", 4.9], ["attack", 0.36]]:
		titan.hold(moment[0], moment[1])
		var foot: int = skeleton.find_bone("frontpaw.L")
		var out: float = absf(skeleton.get_bone_global_pose(foot).origin.x) - absf(skeleton.get_bone_global_rest(foot).origin.x)
		check(out > SLIDES, "%s: its feet slide out as it sinks (%.1f cm)" % [moment[0], out * 100.0])


## A foot that stands stays where it is: it goes home through the air, never flat along the ground.
func _check_no_skid(titan: TitanModel, skeleton: Skeleton3D) -> void:
	for move: String in SKIDS_FROM:
		var length: float = titan.animation_player().get_animation(move).length
		for foot: String in ["frontpaw.L", "frontpaw.R", "hindpaw.L", "hindpaw.R"]:
			var bone: int = skeleton.find_bone(foot)
			var ground: float = skeleton.get_bone_global_rest(bone).origin.y
			var most: float = 0.0
			var when: float = 0.0
			var last := Vector3.INF
			for i: int in roundi(length / STEP) + 1:
				titan.hold(move, minf(i * STEP, length))
				var at: Vector3 = skeleton.get_bone_global_pose(bone).origin
				if absf(at.y - ground) > 0.006 or i * STEP < SKIDS_FROM[move]:
					last = Vector3.INF
					continue
				if last != Vector3.INF and Vector2(at.x - last.x, at.z - last.z).length() > most:
					most = Vector2(at.x - last.x, at.z - last.z).length()
					when = i * STEP
				last = at
			check(most < SKIDS, "%s: %s does not slide along the ground (%.1f cm in one step, at %.2f s)" % [move, foot, most * 100.0, when])


## It walks: every foot comes well off the ground, and stands on it for a good part of the step.
func _check_steps(titan: TitanModel, skeleton: Skeleton3D) -> void:
	var length: float = titan.animation_player().get_animation("walk").length
	for paw: String in ["frontpaw.L", "frontpaw.R", "hindpaw.L", "hindpaw.R"]:
		var bone: int = skeleton.find_bone(paw)
		var ground: float = skeleton.get_bone_global_rest(bone).origin.y
		var high: float = 0.0
		var stood: float = 0.0
		var t: float = 0.0
		while t < length:
			titan.hold("walk", t)
			var up: float = skeleton.get_bone_global_pose(bone).origin.y - ground
			high = maxf(high, up)
			stood += STEP if absf(up) < 0.006 else 0.0
			t += STEP
		check(high > STEPS and stood > length * 0.35, "%s steps clear of the ground (%.1f cm) and stands (%.2f of the walk)" % [paw, high * 100.0, stood / length])


## In a fight the game turns its head (TitanGaze) and folds its legs (TitanLegs) over whatever moment of idle it is in.
func _check_fight() -> void:
	var mine: TitanFigure = TitanFigure.make(GameTitans.of(root).get_titan(ID), 1.5)
	root.add_child(mine)
	mine.stand_on_ground(true)
	await process_frame
	mine.set_process(false)
	var skeleton: Skeleton3D = mine._skeleton
	mine.legs.active = false
	mine.gaze.active = false
	var points: Array = _skinned_vertices(mine.model, skeleton)
	var small: float = mine.model.scale.y
	var length: float = mine.model.animation_player().get_animation("idle").length
	for how: Array in [["looks aside", 0.0, 0.73, 0.0], ["droops, worn out", 0.5, 0.0, 0.55], ["ducks", 0.8, 0.0, 0.0], ["shakes itself", 0.0, -0.5, 0.2]]:
		var lowest: float = INF
		var when: float = 0.0
		for i: int in 18:
			skeleton.reset_bone_poses()  # the fold sinks the root bone, which no move brings back
			mine.model.hold("idle", length * i / 18.0)
			mine.legs.fold = how[1]
			mine.legs._process_modification_with_delta(STEP)
			mine.gaze.shake = how[2]
			mine.gaze.nod = how[3]
			mine.gaze._process_modification_with_delta(100.0)
			var y: float = (_lowest(skeleton, points) - mine.model.global_position.y) / small
			if y < lowest:
				lowest = y
				when = length * i / 18.0
		check(lowest > -PRESSED, "when it %s it stays on the ground (%.1f cm at %.1f s of idle)" % [how[0], lowest * 100.0, when])
	mine.free()
