extends "res://tests/titans/test_titan_turn.gd"
## A titan of one soft skin (Magmite, Magmaw, Frostnip, Coalcub, Voltjaw, Stormzilla, Frostfang, Gnashor, Skarn, Boulderback, Rock Ceen, Crownadon, Drageen; Abyssa, whose tentacles are skins of their own) stays whole while it moves: no foot and no drip goes into its body and comes out again
## through its skin as it walks, and worn out in a fight its face stays well over the ground. And every painted eye shuts
## level: the game shuts it along its points' tangents, so one that leans pulls the closed eye into a smear.

## The most points of its skin that may lie inside its body in one frame, over DEEP metres deep (a drip brushing it).
const MOST_INSIDE: int = 22
const DEEP: float = 0.003
## How far (metres) a way out through the skin is looked for.
const REACH: float = 0.12
## A furry one's legs slide up under the fur that hangs over them, Gnashor's, Magmaw's, Boulderback's and Crownadon's thick shins fold into their haunches and feet, and Voltjaw's cuffs and round plates slide over one another as its legs
## bend; Stormzilla's heavy haunches fold over its shins: there only the paws are held to MOST_INSIDE, up to this high (metres, at rest).
const PAWS: Dictionary[String, float] = {"coalcub": 0.05, "voltjaw": 0.05, "stormzilla": 0.05, "frostfang": 0.05, "gnashor": 0.07, "magmaw": 0.08, "skarn": 0.05, "boulderback": 0.12, "rockceen": 0.12, "crownadon": 0.09, "drageen": 0.12}
## Those that walk upright on two legs and swing their fists: a fist goes forward with the foot on the other side.
const SWINGING: Array[String] = ["magmaw", "boulderback", "krakashell", "rockceen", "crownadon", "gnashor", "diamondknite", "drageen", "skarn", "voidgryph"]
## Where on a hand or a foot that is measured: this far along its bone (metres), since a loose wrist can swing the hand the other way.
const PAST: Vector3 = Vector3(0, 0.15, 0)
## The most points of the whole skin that may lie inside it then, where that is known (Voltjaw's joints: 233 with a leg bent furthest; Stormzilla's: 240; Frostfang's: 370, under the fur of its chest and hips; Gnashor's: 255; Magmaw's: 139; Skarn's: 192, most of them where its thin feathers and tufts lie on one another at rest; Boulderback's: 63, with its neck in its shell; Crownadon's: 235, its round guards and haunches over its shins).
const FOLDED: Dictionary[String, int] = {"voltjaw": 260, "stormzilla": 265, "frostfang": 410, "gnashor": 285, "magmaw": 150, "skarn": 215, "boulderback": 70, "rockceen": 260, "crownadon": 260, "drageen": 230}
## One whose tentacles are skins of their own: each comes out of the body as out of a sleeve, and the plates on its head fold over
## each other. There its tentacles are looked at, from this link of theirs out.
const SLEEVED: Dictionary[String, int] = {"abyssa": 2}
const STEP: float = 1.0 / 30.0
## How high its mouth stays worn out, as a share of its height when fresh, and how far (a share of its height) anything
## on it may dip under the ground. Frostnip's whole figure settles more when it is worn out: it is shorter, on softer legs.
## Coalcub has a neck and leans on its forepaws as every titan on four legs does (Cinderpup's sink as far).
## Abyssa's front tentacles take its whole weight. Rockcor has no legs to fold: it settles into its moss, its mouth low on its boulder. Stormzilla's feet reach the furthest ahead of its legs, so their toes sink a little more as it leans.
const MOUTH_UP: Dictionary[String, float] = {"magmite": 0.72, "magmaw": 0.72, "frostnip": 0.68, "coalcub": 0.58, "voltjaw": 0.65, "stormzilla": 0.65, "abyssa": 0.70, "frostfang": 0.65, "gnashor": 0.78, "skarn": 0.70, "boulderback": 0.72, "rockceen": 0.70, "crownadon": 0.72, "drageen": 0.72, "rockcor": 0.58}
## The bone its mouth is looked for at, where it is no "mouth": the lightning in Voltjaw's, Stormzilla's jaw, the hinge of Gnashor's, of Skarn's beak, of Crownadon's and of Drageen's.
const MOUTH_BONE: Dictionary[String, String] = {"voltjaw": "spark", "stormzilla": "jaw", "gnashor": "jaw", "skarn": "jaw", "crownadon": "jaw", "drageen": "jaw"}
## Where that bone starts too far back: the spot on it that is looked at (metres, at rest). The front of Stormzilla's lower lip.
const MOUTH_SPOT: Dictionary[String, Vector3] = {"stormzilla": Vector3(0.0, 1.25, 1.0)}
const DIP: Dictionary[String, float] = {"magmite": 0.03, "magmaw": 0.03, "frostnip": 0.045, "coalcub": 0.045, "voltjaw": 0.045, "stormzilla": 0.05, "abyssa": 0.045, "frostfang": 0.045, "gnashor": 0.03, "skarn": 0.045, "boulderback": 0.03, "rockceen": 0.03, "crownadon": 0.03, "drageen": 0.03, "rockcor": 0.045}
## Titans whose eyes lie on so round a cheek that the shader's blink would leave a patch of its dark on it: they blink in their idle move.
const OWN_BLINK: Array[String] = ["voltjaw", "frostfang", "stormzilla"]
## One whose eyes are drawn on, none of the kit's: they blink in its idle move and squeeze shut to a line when it is hit.
const DRAWN_EYES: Dictionary[String, Array] = {"rockceen": ["eye.L", "eye.R", "eye2.L"]}
const TITANS: String = "res://assets/titans"
## How far (radians) any point's way up may lean from its eye's.
const LEVEL: float = 0.7

var _eyes: int = 0


func run() -> void:
	for id: String in ["magmite", "magmaw", "frostnip", "coalcub", "voltjaw", "stormzilla", "abyssa", "frostfang", "gnashor", "skarn", "boulderback", "rockceen", "crownadon", "drageen"]:
		await _walks_whole(id)
		await _keeps_its_face_up(id)
		if id in OWN_BLINK:
			await _blinks_itself(id)
		elif id in DRAWN_EYES:
			await _blinks_and_winces(id)
		else:
			_no_eye_looks_back(id)
	for id: String in SWINGING:
		await _swings_against_its_steps(id)
	_no_eye_looks_back("rooktan")  # its stones sit inside each other on purpose: only its eyes are looked at
	for file: String in DirAccess.get_files_at(TITANS):
		if file.ends_with(".glb.import"):
			_shuts_its_eyes_level(file.get_slice(".", 0))
	check(_eyes >= 5, "the painted eyes of at least five titans were looked at (%d)" % _eyes)


## No face of its painted eyes looks back into the head: the game moves such a face's points the wrong way in a blink, a thin
## dark line across the skin (field_kit.light_flat takes them off).
func _no_eye_looks_back(id: String) -> void:
	var model: Node = (load(TitanModel.path_for(id)) as PackedScene).instantiate()
	var looked: int = 0
	var back: int = 0
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		var mesh: Mesh = (node as MeshInstance3D).mesh
		for s: int in mesh.get_surface_count():
			if mesh.surface_get_material(s).resource_name != LookToon.EYE:
				continue
			var arrays: Array = mesh.surface_get_arrays(s)
			var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var facing: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
			var order: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
			var out: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]  # which way each side's eye looks, most of its points
			for i: int in at.size():
				out[int(at[i].x > 0.0)] += facing[i]
			for i: int in range(0, order.size(), 3):
				var way: Vector3 = (at[order[i + 2]] - at[order[i]]).cross(at[order[i + 1]] - at[order[i]])
				looked += 1
				back += int(way.normalized().dot(out[int(at[order[i]].x > 0.0)].normalized()) < -0.05)
	model.free()
	check(looked > 100 and back == 0, "%s: no face of its eyes looks back into its head (%d of %d)" % [id, back, looked])


## Its idle move shuts its eyes for a moment and draws a line in their place, and the shader leaves them alone.
func _blinks_itself(id: String) -> void:
	var model: TitanModel = _stand(id)
	var bones: Skeleton3D = _bones(model)
	var painted: Array[String] = []
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		for s: int in (node as MeshInstance3D).mesh.get_surface_count():
			painted.append((node as MeshInstance3D).mesh.surface_get_material(s).resource_name)
	check(LookToon.EYE_STILL in painted and LookToon.EYE not in painted, "%s: the shader does not blink its eyes too" % id)
	var frames: int = roundi(model.animation_player().get_animation(TitanModel.IDLE).length / STEP)
	for side: String in ["L", "R"]:
		var shut: int = 0
		var bare: int = 0
		var eye: int = bones.find_bone("eye." + side)
		var lash: int = bones.find_bone("lash." + side)
		for frame: int in frames:
			model.hold(TitanModel.IDLE, frame * STEP)
			var line: float = bones.get_bone_pose_scale(lash).y
			if bones.get_bone_pose_scale(eye).y < 0.1:
				shut += 1
				bare += int(line < 0.9 or bones.get_bone_pose_position(eye).distance_to(bones.get_bone_rest(eye).origin) < 0.02)
			elif bones.get_bone_pose_scale(eye).y > 0.9:
				bare += int(line > 0.1)
		check(shut >= 2 and shut <= 10 and bare == 0, "%s: its %s eye blinks as it idles (shut in %d of %d frames, %d with the line or the eye out of place)" % [id, side, shut, frames, bare])
	model.queue_free()
	await process_frame


## Drawn eyes: each blinks as it idles, and a hit folds it away for a line that is gone again at the end.
func _blinks_and_winces(id: String) -> void:
	var model: TitanModel = _stand(id)
	var bones: Skeleton3D = _bones(model)
	for eye: String in DRAWN_EYES[id]:
		var ball: int = bones.find_bone(eye)
		var line: int = bones.find_bone(eye.replace("eye", "lash"))
		check(ball >= 0 and line >= 0, "%s has %s and a line for it" % [id, eye])
		if ball < 0 or line < 0:
			continue
		for move: String in [TitanModel.IDLE, "hit"]:
			var frames: int = roundi(model.animation_player().get_animation(move).length / STEP)
			var low: int = 0
			var drawn: int = 0
			for frame: int in frames + 1:
				model.hold(move, frame * STEP)
				var size: Vector3 = bones.get_bone_pose_scale(ball)
				low += int(minf(size.x, minf(size.y, size.z)) < 0.2)
				drawn += int(bones.get_bone_pose_scale(line).x > 0.9)
			check(low >= 1 and low < frames * 0.6, "%s: its %s shuts for a moment in %s (%d of %d frames)" % [id, eye, move, low, frames])
			check(drawn == 0 if move == TitanModel.IDLE else drawn >= 5, "%s: the line for its %s shows in a hit and never as it idles (%d frames of %s)" % [id, eye, drawn, move])
			check(bones.get_bone_pose_scale(line).x < 0.1, "%s: the line for its %s is gone when %s ends" % [id, eye, move])
	model.queue_free()
	await process_frame


## Each side's painted eye: which way is up on it, at every point, is one way.
func _shuts_its_eyes_level(id: String) -> void:
	var model: Node = (load(TitanModel.path_for(id)) as PackedScene).instantiate()
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		var mesh: Mesh = (node as MeshInstance3D).mesh
		for s: int in mesh.get_surface_count():
			if mesh.surface_get_material(s).resource_name != LookToon.EYE:
				continue
			_eyes += 1
			var arrays: Array = mesh.surface_get_arrays(s)
			var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var facing: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
			var along: PackedFloat32Array = arrays[Mesh.ARRAY_TANGENT]
			for side: float in [1.0, -1.0]:
				var ups: PackedVector3Array = []
				var most := Vector3.ZERO
				for i: int in at.size():
					if at[i].x * side > 0.0:
						ups.append(facing[i].cross(Vector3(along[4 * i], along[4 * i + 1], along[4 * i + 2])) * along[4 * i + 3])
						most += ups[-1]
				var askew: int = 0
				for up: Vector3 in ups:
					askew += int(up.angle_to(most) > LEVEL)
				check(askew == 0, "%s: its eye shuts level (%d points of %d pull another way)" % [id, askew, ups.size()])
	model.free()


func _walks_whole(id: String) -> void:
	var model: TitanModel = _stand(id)
	var bones: Skeleton3D = _bones(model)
	_read_skin(model, bones, [])
	var arrays: Array = (model.find_children("*", "MeshInstance3D", true, false).front() as MeshInstance3D).mesh.surface_get_arrays(0)
	var skin: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	var looked: Dictionary[int, bool] = {}
	var all: Dictionary[int, bool] = {}
	for i: int in (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size():
		if arrays[Mesh.ARRAY_VERTEX][i].y < float(PAWS.get(id, INF)):
			looked[i] = true
		all[i] = true
	if id in SLEEVED:
		looked = _on_tentacles(model, bones, arrays, SLEEVED[id])
	var frames: int = roundi(model.animation_player().get_animation(TitanFigure.WALK).length / STEP)
	check(frames > 10 and looked.size() > 500, "%s walks (%d frames, %d points looked at)" % [id, frames, looked.size()])
	for frame: int in frames:
		model.hold(TitanFigure.WALK, frame * STEP)
		var inside: int = _inside(_posed(bones), skin, looked)
		check(inside <= MOST_INSIDE, "%s: no part of it cuts into its body as it walks (%d points inside, frame %d)" % [id, inside, frame])
		if FOLDED.has(id):
			var folded: int = _inside(_posed(bones), skin, all)
			check(folded <= FOLDED[id], "%s: its joints fold no further than they may (%d points inside, frame %d)" % [id, folded, frame])
	model.queue_free()
	await process_frame


## Its left foot in front, its left hand is behind the right one: both on one side together read as a shuffle.
func _swings_against_its_steps(id: String) -> void:
	var model: TitanModel = _stand(id)
	var bones: Skeleton3D = _bones(model)
	var frames: int = roundi(model.animation_player().get_animation(TitanFigure.WALK).length / STEP)
	var steps: PackedFloat32Array = []
	var swings: PackedFloat32Array = []
	for frame: int in frames:
		model.hold(TitanFigure.WALK, frame * STEP)
		var ahead: Callable = func(bone: String) -> float:
			return (bones.get_bone_global_pose(bones.find_bone(bone + ".L")) * PAST).z - (bones.get_bone_global_pose(bones.find_bone(bone + ".R")) * PAST).z
		steps.append(ahead.call("foot"))
		swings.append(ahead.call("hand"))
	var together: float = 0.0
	for frame: int in frames:
		together += (steps[frame] - _mean(steps)) * (swings[frame] - _mean(swings))
	check(together < 0.0, "%s: its fists swing against its steps as it walks (%.3f)" % [id, together])
	model.queue_free()
	await process_frame


func _mean(some: PackedFloat32Array) -> float:
	var sum: float = 0.0
	for one: float in some:
		sum += one
	return sum / some.size()


## The points that a tentacle's links carry, from its link `first` out.
func _on_tentacles(model: TitanModel, bones: Skeleton3D, arrays: Array, first: int) -> Dictionary[int, bool]:
	var binds: Skin = (model.find_children("*", "MeshInstance3D", true, false).front() as MeshInstance3D).skin
	var by: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
	var much: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
	var count: int = (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
	var per: int = by.size() / count
	var found: Dictionary[int, bool] = {}
	for i: int in count:
		var held: float = 0.0
		for k: int in range(i * per, (i + 1) * per):
			var bone: int = binds.get_bind_bone(by[k])
			var named: String = bones.get_bone_name(bone) if bone >= 0 else String(binds.get_bind_name(by[k]))
			if named.begins_with("tentacle") and named.right(1).to_int() >= first:
				held += much[k]
		if held > 0.5:
			found[i] = true
	return found


## How many of the points `looked` at of a skin lie inside it: from those the way straight out leads through the skin from within.
func _inside(at: PackedVector3Array, skin: PackedInt32Array, looked: Dictionary[int, bool]) -> int:
	var faces: PackedVector3Array = []
	var out: Dictionary[int, Vector3] = {}
	for i: int in range(0, skin.size(), 3):
		var a: Vector3 = at[skin[i]]
		var b: Vector3 = at[skin[i + 1]]
		var c: Vector3 = at[skin[i + 2]]
		faces.append_array([a, b, c])
		var way: Vector3 = (c - a).cross(b - a)  # Godot winds its fronts clockwise
		for k: int in 3:
			out[skin[i + k]] = out.get(skin[i + k], Vector3.ZERO) + way
	var tree := TriangleMesh.new()
	tree.create_from_faces(faces)
	var count: int = 0
	for point: int in out:
		if not looked.has(point):
			continue
		var way: Vector3 = out[point].normalized()
		var hit: Dictionary = tree.intersect_ray(at[point] + way * 0.0015, way)
		if hit.is_empty() or at[point].distance_to(hit["position"]) > REACH or at[point].distance_to(hit["position"]) < DEEP:
			continue
		var f: int = int(hit["face_index"]) * 3
		if (faces[f + 2] - faces[f]).cross(faces[f + 1] - faces[f]).dot(way) > 0.0:
			count += 1
	return count


## A fighter with no health left, and what it does then: standing, sniffing, tilting its head.
func _keeps_its_face_up(id: String) -> void:
	var figure: TitanFigure = TitanFigure.make(GameTitans.of(root).get_titan(id), 1.35)
	root.add_child(figure)
	figure._liven()
	await process_frame
	var bones: Skeleton3D = _bones(figure.model)
	_read_skin(figure.model, bones, [])
	var fresh: float = 0.0
	for weary: float in [0.0, 1.0]:
		for fidget: String in ["", "sniff", "tilt"]:
			figure.weary = weary
			figure.fidget = ""
			if not fidget.is_empty():
				figure.start_fidget(fidget)
				figure._fidget_t = float(TitanFigure.FIDGETS[fidget]) * 0.5
			figure.model.hold(TitanModel.IDLE, 0.0)
			figure.model.animation_player().play(TitanModel.IDLE)
			figure._live(0.001)
			figure._ease_left = 0.0
			figure._live(0.001)
			var move: Array[Transform3D] = _own(bones)
			figure.gaze._process_modification_with_delta(10.0)
			var place: Transform3D = figure.global_transform.affine_inverse() * bones.global_transform
			var jaw: int = bones.find_bone(MOUTH_BONE.get(id, "mouth"))
			var spot: Vector3 = bones.get_bone_global_rest(jaw).affine_inverse() * MOUTH_SPOT[id] if MOUTH_SPOT.has(id) else Vector3.ZERO
			var mouth: float = (place * (bones.get_bone_global_pose(jaw) * spot)).y / figure.height
			var low: float = INF
			for point: Vector3 in _posed(bones):
				low = minf(low, (place * point).y / figure.height)
			_unturn(bones, move)
			if fresh == 0.0:
				fresh = mouth
			var what: String = "%s, worn out %d, doing %s" % [id, int(weary), fidget if not fidget.is_empty() else "nothing"]
			check(mouth >= fresh * MOUTH_UP[id], "%s: its face stays off the ground (mouth at %.2f of its height, %.2f fresh)" % [what, mouth, fresh])
			check(low >= -DIP[id], "%s: nothing on it goes into the ground (%.3f of its height)" % [what, low])
	figure.queue_free()
	await process_frame
