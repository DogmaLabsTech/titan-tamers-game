extends GameTest
## The tamer's small joints (tamer_joints.py) and its plain face:
## - the toes bend as the heel leaves the ground, and lie flat on it then;
## - the collar bones lift with raised arms and hardly move standing;
## - pointing leaves one finger out, an open hand spreads its fingers, a loose one bends no two of them alike;
## - a hand on the bike's grip stays there whatever the shoulders do;
## - with the head tipped back (jump, push) the neck still meets the jaw all round, so nobody looks into the head from below;
## - the eyes are big, look up and down as well as aside, and the mouth is one line that opens with teeth and tongue facing out.

const MODEL: String = "res://assets/story/tamer/tamer.glb"
const SIDES: Array[String] = ["L", "R"]
const FINGERS: Array[String] = ["index", "middle", "ring", "pinky"]
## At the walk's push-off the toes bend at least so far (degrees) and their tip is this close to the ground (metres).
const TOES_BEND: float = 20.0
const TOES_DOWN: float = 0.015
## The collar bone's turn (degrees) with an arm high up, at least, and standing, at most.
const COLLAR_UP: float = 13.0
const COLLAR_REST: float = 4.0
## The outer joint of a finger that points, at most, and of the others then, at least (degrees).
const FINGER_OUT: float = 25.0
const FINGER_IN: float = 80.0
## Between the first and the last finger of a flat hand, seen on its back, at least (degrees); of a loose one, how much more the
## little finger is bent than the index finger.
const SPREAD: float = 14.0
const UNLIKE: float = 8.0
## The wrists on the bike, over a whole turn of the crank, move no more than this (metres).
const GRIP_SLIP: float = 0.004
## No point of the head's open lower edge is further than this from the neck's nearest one, in every move (metres; the neck's own
## points lie up to 15 mm apart).
const JAW_GAP: float = 0.015
## About where the tip of the nose is at rest.
const NOSE := Vector3(0.0, 1.38, -0.13)
## Each open eye is at least so wide and so high (metres).
const EYE := Vector2(0.060, 0.038)
## How far the middle of the eye goes up with the whole of `peer`, at least (metres).
const PEER_UP: float = 0.004

var model: Node3D
var skeleton: Skeleton3D
var player: AnimationPlayer


func run() -> void:
	model = (load(MODEL) as PackedScene).instantiate() as Node3D
	root.add_child(model)
	skeleton = model.find_children("*", "Skeleton3D", true, false)[0]
	player = model.find_children("*", "AnimationPlayer", true, false)[0]
	toes_bend_as_the_heel_goes()
	collars_lift_with_the_arms()
	fingers_go_their_own_ways()
	hands_stay_on_the_grips()
	neck_meets_the_jaw()
	eyes_are_big_and_look_up()
	mouth_opens_outwards()
	model.queue_free()


func pose(move: StringName, seconds: float) -> void:
	player.play(move)
	player.seek(seconds, true)
	player.pause()


func seconds_of(move: StringName) -> float:
	return player.get_animation(move).length


## How far a bone is turned from its rest, against the bone it hangs on (degrees).
func bent(bone: String) -> float:
	var at: int = skeleton.find_bone(bone)
	return rad_to_deg(skeleton.get_bone_rest(at).basis.get_rotation_quaternion().angle_to(skeleton.get_bone_pose_rotation(at)))


## Which way a bone points, seen from `other` at its rest.
func way(bone: String, other: String) -> Vector3:
	var from: int = skeleton.find_bone(other)
	var turned: Basis = skeleton.get_bone_global_rest(from).basis * skeleton.get_bone_global_pose(from).basis.inverse()
	return (turned * skeleton.get_bone_global_pose(skeleton.find_bone(bone)).basis.y).normalized()


func toes_bend_as_the_heel_goes() -> void:
	for side: String in SIDES:
		var most: float = 0.0
		var low: float = INF
		for i: int in 23:
			pose(Tamer.WALK, seconds_of(Tamer.WALK) * i / 22.0)
			if bent("toes." + side) > most:
				most = bent("toes." + side)
				low = FootKit.sole(skeleton, "foot." + side)[1].y
		check(most > TOES_BEND and absf(low) < TOES_DOWN, "walking, the %s toes bend %.0f degrees as they push off, on the ground (%.0f mm)" % [side, most, low * 1000.0])


func collars_lift_with_the_arms() -> void:
	pose(Tamer.IDLE, 0.0)
	check(maxf(bent("shoulder.L"), bent("shoulder.R")) < COLLAR_REST, "standing, the shoulders are down (%.1f, %.1f)" % [bent("shoulder.L"), bent("shoulder.R")])
	pose(Tamer.STRETCH, 1.5)
	check(minf(bent("shoulder.L"), bent("shoulder.R")) > COLLAR_UP, "stretching, both shoulders go up (%.1f, %.1f)" % [bent("shoulder.L"), bent("shoulder.R")])
	pose(Tamer.WAVE, 0.7)
	check(bent("shoulder.R") > COLLAR_UP and bent("shoulder.L") < COLLAR_REST, "waving, only the arm's own does (%.1f, %.1f)" % [bent("shoulder.R"), bent("shoulder.L")])


func fingers_go_their_own_ways() -> void:
	pose(&"point", 0.5)
	var bends: Array = FINGERS.map(func(finger: String) -> float: return bent(finger + "_tip.R"))
	check(bends[0] < FINGER_OUT and (bends.slice(1) as Array).min() > FINGER_IN, "pointing, one finger is out and the others are in (%s)" % [bends])
	pose(Tamer.WAVE, 0.7)
	var first: Vector3 = way("index.R", "hand.R")
	var last: Vector3 = way("pinky.R", "hand.R")
	var fan: float = rad_to_deg(absf(atan2(first.z, -first.y) - atan2(last.z, -last.y)))
	check(fan > SPREAD, "waving, the fingers spread (%.0f degrees)" % fan)
	pose(Tamer.IDLE, 0.0)
	for side: String in SIDES:
		check(bent("pinky_tip." + side) - bent("index_tip." + side) > UNLIKE, "standing, the little finger is bent more than the index finger (%.0f, %.0f)"
			% [bent("pinky_tip." + side), bent("index_tip." + side)])


func hands_stay_on_the_grips() -> void:
	var at: Array[PackedVector3Array] = [[], []]
	for i: int in 16:
		pose(Tamer.RIDE, seconds_of(Tamer.RIDE) * i / 15.0)
		for side: int in 2:
			at[side].append(skeleton.get_bone_global_pose(skeleton.find_bone("hand." + SIDES[side])).origin)
	for side: int in 2:
		var slip: float = 0.0
		for p: Vector3 in at[side]:
			slip = maxf(slip, p.distance_to(at[side][0]))
		check(slip < GRIP_SLIP, "riding, the %s hand stays on its grip (%.1f mm)" % [SIDES[side], slip * 1000.0])


## The mesh's points at rest and, for a shape, how far each goes.
func points(shape: StringName = &"") -> PackedVector3Array:
	var body: MeshInstance3D = SkinKit.skinned_body(skeleton)
	var mesh: ArrayMesh = body.mesh as ArrayMesh
	var rest: PackedVector3Array = mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	if shape == &"":
		return rest
	var moved: PackedVector3Array = (mesh.surface_get_blend_shape_arrays(0)[body.find_blend_shape_by_name(shape)][Mesh.ARRAY_VERTEX] as PackedVector3Array).duplicate()
	if mesh.blend_shape_mode == Mesh.BLEND_SHAPE_MODE_NORMALIZED:
		for i: int in moved.size():
			moved[i] -= rest[i]
	return moved


## The head's open lower edge, and the skin of the neck: both as point numbers of the body.
func jaw_and_neck(body: MeshInstance3D) -> Array[PackedInt32Array]:
	var arrays: Array = body.mesh.surface_get_arrays(0)
	var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var first: Dictionary[Vector3, int] = {}
	var same := PackedInt32Array()
	var part: Array[int] = []  # an Array: a lambda gets its own copy of a packed one
	for i: int in verts.size():
		same.append(first.get_or_add(verts[i].snappedf(0.00001), i))
		part.append(i)
	var root_of: Callable = func(i: int) -> int:
		while part[i] != i:
			part[i] = part[part[i]]
			i = part[i]
		return i
	var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	var faces: Dictionary[Vector2i, int] = {}
	for t: int in range(0, index.size(), 3):
		for k: int in 3:
			var a: int = same[index[t + k]]
			var b: int = same[index[t + (k + 1) % 3]]
			var edge := Vector2i(mini(a, b), maxi(a, b))
			faces[edge] = faces.get(edge, 0) + 1
			part[root_of.call(a)] = root_of.call(b)
	# The head is the piece that has the skin at the middle of the face; the neck's points are those just under it in other pieces.
	var chin: int = 0
	for i: int in verts.size():
		if verts[i].distance_squared_to(NOSE) < verts[chin].distance_squared_to(NOSE):
			chin = i
	var head: int = root_of.call(same[chin])
	var jaw: Dictionary[int, bool] = {}
	for edge: Vector2i in faces:
		if faces[edge] == 1 and root_of.call(edge.x) == head and verts[edge.x].y < 1.32 and Vector2(verts[edge.x].x, verts[edge.x].z).length() < 0.082:
			jaw[edge.x] = true
			jaw[edge.y] = true
	var neck := PackedInt32Array()
	for i: int in verts.size():
		if same[i] == i and root_of.call(i) != head and verts[i].y > 1.24 and verts[i].y < 1.34 and Vector2(verts[i].x, verts[i].z).length() < 0.09:
			neck.append(i)
	return [PackedInt32Array(jaw.keys()), neck]


func neck_meets_the_jaw() -> void:
	var body: MeshInstance3D = SkinKit.skinned_body(skeleton)
	var both: Array[PackedInt32Array] = jaw_and_neck(body)
	check(both[0].size() >= 12 and both[1].size() >= 24, "the jaw's edge and the neck are found (%d and %d points)" % [both[0].size(), both[1].size()])
	var worst: float = 0.0
	var worst_in: String = ""
	for move: StringName in player.get_animation_list():
		for part: float in [0.0, 0.25, 0.5, 0.75]:
			pose(move, seconds_of(move) * part)
			var skin: PackedVector3Array = SkinKit.posed_skin(skeleton, body)
			for j: int in both[0]:
				var near: float = INF
				for n: int in both[1]:
					near = minf(near, skin[j].distance_squared_to(skin[n]))
				if sqrt(near) > worst:
					worst = sqrt(near)
					worst_in = "%s at %d%%" % [move, part * 100.0]
	check(worst < JAW_GAP, "the neck meets the jaw all round in every move (furthest %.1f mm, %s)" % [worst * 1000.0, worst_in])


func eyes_are_big_and_look_up() -> void:
	var rest: PackedVector3Array = points()
	var up: PackedVector3Array = points(TamerFace.PEER)
	# What `peer` moves is the inside of the eyes, their rims stay: the eyes are what lies close round it.
	for side: float in [-1.0, 1.0]:
		var middle := AABB()
		var most: float = 0.0
		for i: int in rest.size():
			if up[i].length() > 0.0001 and rest[i].x * side > 0.0:
				middle = AABB(rest[i], Vector3.ZERO) if middle.size == Vector3.ZERO and most == 0.0 else middle.expand(rest[i])
				most = maxf(most, up[i].y)
		check(most > PEER_UP, "the eyes look up (%.1f mm)" % (most * 1000.0))
		check(middle.size.x > EYE.x * 0.9 and middle.size.y > EYE.y * 0.5, "the eye is big (its inside is %.0f by %.0f mm)" % [middle.size.x * 1000.0, middle.size.y * 1000.0])


## The sheets of an open mouth (its inside, the tongue, the teeth) face out: one that faced in would not be drawn at all.
func mouth_opens_outwards() -> void:
	var body: MeshInstance3D = SkinKit.skinned_body(skeleton)
	var ids: PackedInt32Array = (body.mesh as ArrayMesh).surface_get_arrays(0)[Mesh.ARRAY_INDEX]
	var rest: PackedVector3Array = points()
	var smile: PackedVector3Array = points(TamerFace.SMILE)
	var out: int = 0
	var turned_in: int = 0
	for t: int in range(0, ids.size(), 3):
		if smile[ids[t]].length() < 0.003 or rest[ids[t]].y > 1.36 or rest[ids[t]].y < 1.25:
			continue
		var a: Vector3 = rest[ids[t]] + smile[ids[t]]
		var b: Vector3 = rest[ids[t + 1]] + smile[ids[t + 1]]
		var c: Vector3 = rest[ids[t + 2]] + smile[ids[t + 2]]
		var side: Vector3 = (c - a).cross(b - a)  # the way it is seen from; the face looks to -z
		if side.length() < 4e-6:
			continue
		if side.z < 0.0:
			out += 1
		else:
			turned_in += 1
	check(out > 100 and turned_in == 0, "laughing, everything in the mouth faces out (%d faces do, %d do not)" % [out, turned_in])
