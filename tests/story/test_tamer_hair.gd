extends GameTest
## The tamer's hair swings (TamerHair): on the model by itself, carried along a path as fast as the game or a test ever moves it,
## step by step, so no clock or busy computer plays a part:
## - its bones are there, and the skeleton's own bones keep their names and order;
## - at rest it hangs still; setting off it lags, the nape more than the crown; stopping it is still again soon; a drop lifts it;
## - with the head thrown back or bowed, its tips stay off the neck, the collar and the pack;
## - however wild the path, no tip goes further than TamerHair.SWINGS says, and no lock goes into the head, the neck or the shirt;
## - 30 frames a second look like 120;
## - put somewhere else, or after a frame that took far too long, it hangs still at once.
## And in the game: it swings at a run, in a fight, and hangs still on arriving somewhere.

const MODEL: String = "res://assets/story/tamer/tamer.glb"
const PAINT: String = "res://assets/story/tamer/tamer_tamer-colour.jpg"
## The skeleton's own bones, in order (the hair's come in after `cap`).
const OWN: Array[String] = [
	"root", "hips", "spine", "chest", "neck", "head", "cap", "pack", "shoulder.L", "upper_arm.L", "forearm.L", "hand.L", "fingers.L", "index.L",
	"index_tip.L", "middle.L", "middle_tip.L", "pinky.L", "pinky_tip.L", "ring.L", "ring_tip.L", "thumb.L", "thumb_tip.L", "shoulder.R", "upper_arm.R",
	"forearm.R", "hand.R", "fingers.R", "index.R", "index_tip.R", "middle.R", "middle_tip.R", "pinky.R", "pinky_tip.R", "ring.R", "ring_tip.R",
	"thumb.R", "thumb_tip.R", "thigh.L", "shin.L", "foot.L", "toes.L", "thigh.R", "shin.R", "foot.R", "toes.R"]
const HAIR: int = 10
const RUN: float = 5.0
## Standing it stays this still, and SETTLES seconds after a stop it is no further than STILL from its rest (metres).
const STILL: float = 0.004
const SETTLES: float = 0.55
## A lag to be seen (metres).
const LAGS: float = 0.012
## At a run the nape swings out at least this far (metres).
const FAR_OUT: float = 0.03
## Half a second into a drop, the nape's tips stand out from the head by at least this much (metres).
const LIFTS: float = 0.03
## A tip may press this far into what holds it off (metres).
const INTO_BODY: float = 0.006
## 30 and 120 frames a second may differ by this much (metres).
const SAME: float = 0.004
## A lock's point may be this much deeper in the head, neck or shirt than it is at rest (metres), judged by so many points round it.
const DEEPER: float = 0.004
const AROUND: int = 8
## Further than this from all of them (metres) it hangs in the air, or lies on other hair.
const TOUCHING: float = 0.02
## The head's own hair is painted darker than this (0 to 1), its skin lighter.
const SKIN: float = 0.35

var model: Node3D
var sk: Skeleton3D
var hair: TamerHair


func run() -> void:
	model = (load(MODEL) as PackedScene).instantiate() as Node3D
	root.add_child(model)
	sk = model.find_child("Skeleton3D", true, false) as Skeleton3D
	await wait_frames(2)
	has_its_bones()
	hangs_still_at_rest()
	lags_and_settles()
	the_crown_hardly_moves()
	lifts_in_a_drop()
	stays_off_the_pack_leaning_back()
	stays_inside_its_reach()
	looks_the_same_at_any_frame_rate()
	starts_from_rest_elsewhere()
	stays_out_of_the_head()
	holds_still_with_the_picture()
	model.queue_free()
	await wait_frames(1)
	await swings_in_a_fight()
	await swings_in_the_game()


## A new head of hair on the model standing at the start.
func fresh() -> void:
	model.transform = Transform3D.IDENTITY
	for bone: int in sk.get_bone_count():
		sk.reset_bone_pose(bone)
	hair = TamerHair.new(sk)
	hair.step(1.0 / 60.0)


## Moves the model along `path` (seconds: Transform3D) for `seconds` at `fps`; `seen` is called after each frame with the time.
func carry(path: Callable, seconds: float, fps: float, seen: Callable, from: float = 0.0) -> void:
	for i: int in range(1, roundi(seconds * fps) + 1):
		var t: float = from + i / fps
		model.transform = path.call(t)
		hair.step(1.0 / fps)
		seen.call(t)


func furthest() -> float:
	var most: float = 0.0
	for bone: StringName in TamerHair.SWINGS:
		most = maxf(most, hair.swung(bone).length())
	return most


func has_its_bones() -> void:
	var own: Array[String] = []
	for i: int in sk.get_bone_count():
		if not TamerHair.SWINGS.has(StringName(sk.get_bone_name(i))):
			own.append(sk.get_bone_name(i))
	check(own == OWN, "the skeleton's own %d bones keep their names and order (%s)" % [OWN.size(), own])
	check(sk.get_bone_count() == OWN.size() + HAIR and TamerHair.SWINGS.size() == HAIR, "and %d for the hair (%d in all)" % [HAIR, sk.get_bone_count()])
	for bone: StringName in TamerHair.SWINGS:
		check(sk.find_bone(bone) >= 0, "the skeleton has %s" % bone)


func hangs_still_at_rest() -> void:
	fresh()
	var most: Array[float] = [0.0]
	carry(func(_t: float) -> Transform3D: return Transform3D.IDENTITY, 2.0, 60.0, func(_t: float) -> void: most[0] = maxf(most[0], furthest()))
	check(most[0] < 0.0005, "at rest the hair hangs still (%.4f m at the most)" % most[0])


## Sets off at a run in a tenth of a second, runs, and stops as fast.
static func dash(t: float) -> Transform3D:
	var gone: float = 0.0
	if t < 0.1:
		gone = RUN * t * t / 0.2
	elif t < 1.0:
		gone = RUN * (t - 0.05)
	else:
		var s: float = minf(t - 1.0, 0.1)
		gone = RUN * (0.95 + s - s * s / 0.2)
	return Transform3D(Basis.IDENTITY, Vector3(0.0, 0.0, -gone))


func lags_and_settles() -> void:
	fresh()
	var first: Dictionary[StringName, float] = {}
	carry(dash, 1.0, 60.0, func(_t: float) -> void:
		for bone: StringName in TamerHair.SWINGS:
			first[bone] = maxf(first.get(bone, 0.0), hair.swung(bone).x))
	check(first[&"hair_nape"] > LAGS, "setting off, the nape swings out behind (%.3f m)" % first[&"hair_nape"])
	var after: Array[float] = [0.0]
	carry(dash, 0.1 + SETTLES, 60.0, func(_t: float) -> void: pass, 1.0)
	carry(dash, 1.0, 60.0, func(_t: float) -> void: after[0] = maxf(after[0], furthest()), 1.1 + SETTLES)
	check(after[0] < STILL, "%.2f s after a stop it is still again (%.4f m)" % [SETTLES, after[0]])


## Bobbing along as at a walk, the crown moves far less than the nape.
func the_crown_hardly_moves() -> void:
	fresh()
	var most: Dictionary[StringName, float] = {}
	carry(func(t: float) -> Transform3D: return Transform3D(Basis.IDENTITY, Vector3(0.012 * sin(t * 8.0), 0.02 * sin(t * 16.0), -1.8 * t)), 3.0, 60.0, func(_t: float) -> void:
		for bone: StringName in TamerHair.SWINGS:
			most[bone] = maxf(most.get(bone, 0.0), hair.swung(bone).length()))
	check(most[&"hair_back"] > 0.001 and most[&"hair_back"] < 0.3 * most[&"hair_nape"], "at a walk the crown moves a little, the nape much more (%.3f, %.3f m)" % [most[&"hair_back"], most[&"hair_nape"]])


## Half a second down at 5 metres a second: the nape's tips lift off the head, and the crown stays down.
func lifts_in_a_drop() -> void:
	fresh()
	carry(func(t: float) -> Transform3D: return Transform3D(Basis.IDENTITY, Vector3(0.0, -5.0 * t, 0.0)), 0.5, 60.0, func(_t: float) -> void: pass)
	var nape: float = hair.swung(&"hair_nape").x
	var crown: float = hair.swung(&"hair_back").x
	check(nape > LIFTS and crown < 0.5 * nape, "in a drop the nape lifts, the crown hardly (%.3f, %.3f m)" % [nape, crown])


## The wild path with the head thrown back or bowed: no move turns it more than 22 degrees against the chest.
func stays_off_the_pack_leaning_back() -> void:
	var closest: Array[float] = [INF]
	var head: int = sk.find_bone(&"head")
	for degrees: int in [-30, -15, 15, 30]:
		fresh()
		var lean: Basis = Basis(Vector3.RIGHT, deg_to_rad(degrees)) * sk.get_bone_global_rest(head).basis
		sk.set_bone_pose_rotation(head, (sk.get_bone_global_rest(sk.get_bone_parent(head)).basis.inverse() * lean).get_rotation_quaternion())
		hair.reset()
		carry(wild, 3.0, 60.0, func(_t: float) -> void:
			for bone: StringName in TamerHair.SWINGS:
				var tip: Vector3 = sk.get_bone_global_pose(sk.find_bone(bone)) * Vector3(0.0, float(TamerHair.SWINGS[bone][0]), 0.0)
				for body: Array in TamerHair.BODY:
					var at: Transform3D = sk.get_bone_global_pose(sk.find_bone(body[0]))
					closest[0] = minf(closest[0], tip.distance_to(Geometry3D.get_closest_point_to_segment(tip, at * (body[1] as Vector3), at * (body[2] as Vector3))) - float(body[3])))
	check(closest[0] > -INTO_BODY, "its head thrown back or bowed, no tip goes into the neck, the collar or the pack (%.4f m off at the closest)" % closest[0])


## Up and down, to and fro and round about, harder than any move of the game.
static func wild(t: float) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, 2.6 * sin(t * 7.0)) * Basis(Vector3.RIGHT, 0.5 * sin(t * 9.0)),
		Vector3(0.5 * sin(t * 11.0), 0.35 * sin(t * 13.0), 0.6 * sin(t * 8.0)))


func stays_inside_its_reach() -> void:
	fresh()
	var past: Array[String] = []
	var most: Array[float] = [0.0]
	carry(wild, 6.0, 60.0, func(_t: float) -> void:
		most[0] = maxf(most[0], furthest())
		for bone: StringName in TamerHair.SWINGS:
			var spring: Array = TamerHair.SWINGS[bone]
			var at: Vector2 = hair.swung(bone)
			if at.x > float(spring[3]) + 0.0005 or at.y < -float(spring[5]) - 0.0005 or at.y > float(spring[6]) + 0.0005 or not at.is_finite():
				past.append("%s %s" % [bone, at]))
	check(past.is_empty(), "however wild, no tip goes past its reach (%s)" % [past.slice(0, 3)])
	check(most[0] > 0.03, "and it does swing far (%.3f m)" % most[0])


func looks_the_same_at_any_frame_rate() -> void:
	var tracks: Array[Dictionary] = []
	for fps: float in [120.0, 60.0, 30.0]:
		fresh()
		var track: Dictionary[int, Array] = {}
		carry(func(t: float) -> Transform3D: return dash(t) * Transform3D(Basis(Vector3.UP, 0.6 * sin(t * 4.0)), Vector3(0.0, 0.03 * sin(t * 18.0), 0.0)), 2.0, fps, func(t: float) -> void:
			var now: Array[Vector2] = []
			for bone: StringName in TamerHair.SWINGS:
				now.append(hair.swung(bone))
			track[roundi(t * 120.0)] = now)
		tracks.append(track)
	for k: int in [1, 2]:
		var worst: float = 0.0
		for t: int in tracks[k]:
			for i: int in TamerHair.SWINGS.size():
				worst = maxf(worst, (tracks[k][t][i] as Vector2).distance_to(tracks[0][t][i]))
		check(worst < SAME, "%d frames a second look like 120 (%.4f m apart at the most)" % [60 if k == 1 else 30, worst])


func starts_from_rest_elsewhere() -> void:
	fresh()
	carry(dash, 0.2, 60.0, func(_t: float) -> void: pass)
	check(furthest() > 0.005, "it is swinging (%.3f m)" % furthest())
	model.position += Vector3(30.0, 0.0, 4.0)
	hair.step(1.0 / 60.0)
	check(furthest() < 0.0005, "carried off to another place it hangs still at once (%.4f m)" % furthest())
	fresh()
	carry(dash, 0.2, 60.0, func(_t: float) -> void: pass)
	model.position.z -= 0.5
	hair.step(1.2)
	check(furthest() < 0.0005, "and after a frame that took 1.2 s (%.4f m)" % furthest())
	# Round a long bend on the bike at full speed, one frame of a tenth of a second (something loads): it swings on, much as without.
	var bend := func(t: float) -> Transform3D:
		var round_by := Basis(Vector3.UP, Tamer.RIDE_SPEED * t / 4.0)
		return Transform3D(round_by, round_by * Vector3(4.0, 0.0, 0.0))
	fresh()
	carry(bend, 2.1, 120.0, func(_t: float) -> void: pass)
	var smooth: Vector2 = hair.swung(&"hair_nape")
	fresh()
	carry(bend, 2.0, 120.0, func(_t: float) -> void: pass)
	model.transform = bend.call(2.1)
	hair.step(0.1)
	var slow: Vector2 = hair.swung(&"hair_nape")
	check(smooth.length() > LAGS and slow.distance_to(smooth) < 0.5 * smooth.length(), "one slow frame on the bike does not drop it to rest (%s, without it %s)" % [slow, smooth])
	fresh()
	carry(dash, 0.2, 60.0, func(_t: float) -> void: pass)
	hair.reset()
	hair.step(1.0 / 60.0)
	check(furthest() < 0.0005, "and when it is told to (%.4f m)" % furthest())


## A fight holds the picture for a moment as a hit lands: the clip poses the bones afresh, the hair stays as it had swung.
func holds_still_with_the_picture() -> void:
	fresh()
	carry(dash, 0.2, 60.0, func(_t: float) -> void: pass)
	var nape: int = sk.find_bone(&"hair_nape")
	var was: Quaternion = sk.get_bone_pose_rotation(nape)
	sk.reset_bone_pose(nape)
	hair.step(0.0)
	check(rad_to_deg(was.angle_to(sk.get_bone_rest(nape).basis.get_rotation_quaternion())) > 2.0 and rad_to_deg(was.angle_to(sk.get_bone_pose_rotation(nape))) < 0.1,
		"with the picture held the hair stays where it was (%.1f degrees off)" % rad_to_deg(was.angle_to(sk.get_bone_pose_rotation(nape))))


## In a fight it swings as the tamer runs in, and is still once it has stood for a while.
func swings_in_a_fight() -> void:
	var one: FightTamer = FightTamer.make(Vector3.ZERO, Vector3(5.4, 0.0, -0.95))
	root.add_child(one)
	await wait_frames(1)
	var locks: TamerHair = one.get("_hair")
	one.run_in()
	var most: float = 0.0
	for i: int in 60:
		one.advance(1.0 / 60.0)
		most = maxf(most, locks.swung(&"hair_nape").length())
	check(most > LAGS, "running in to a fight its hair swings (%.3f m)" % most)
	one.settle()
	one.play(FightTamer.CHEER)
	most = 0.0
	for i: int in 90:
		one.advance(1.0 / 60.0)
		if locks.swung(&"hair_nape").length() > 1.5 * LAGS:
			break
	one.stand_aside(false)
	one.advance(1.0 / 60.0)
	check(locks.swung(&"hair_nape").length() > LAGS, "a cut that leaves it where it stands lets the hair swing on (%.3f m)" % locks.swung(&"hair_nape").length())
	one.stand_aside(true)
	one.advance(1.0 / 60.0)
	check(locks.swung(&"hair_nape").length() < 0.002, "put aside for a close shot it hangs still (%.4f m)" % locks.swung(&"hair_nape").length())
	one.stand_aside(false)
	one.run_in()
	for i: int in 200:
		one.advance(1.0 / 60.0)
		if one.move == FightTamer.STOP and one.position.length() < 0.5:  # near enough to pass for a step
			break
	one.settle()
	one.advance(1.0 / 60.0)
	check(locks.swung(&"hair_nape").length() < 0.002, "its run in skipped as it brakes, it stands there with its hair still (%.4f m)" % locks.swung(&"hair_nape").length())
	one.queue_free()
	await wait_frames(1)


## In the world: it swings at a run and on the bike, and hangs still at once where a door or a trip puts the tamer
## (Tamer.place_at() is the way to all of them); a paused game holds it, and it goes on from there with no jump.
func swings_in_the_game() -> void:
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	await wait_frames(5)
	var tamer: Tamer = (current_scene as StoryScreen).tamer()
	tamer.place_at(TownLayout.START)
	Input.action_press(StoryControls.UP)
	check(await swing_for(tamer, 60) > LAGS, "at a run the nape swings")
	# Held at the far end of a swing, where it is slow: starting from rest again would show.
	var before := Vector2.ZERO
	for i: int in 180:
		await process_frame
		var now: Vector2 = tamer.hair().swung(&"hair_nape")
		var slow: bool = now.distance_to(before) < 0.1 * FAR_OUT
		before = now
		if slow and now.length() > FAR_OUT:
			break
	check(before.length() > FAR_OUT, "and swings far out (%.3f m)" % before.length())
	paused = true
	await wait_frames(20)
	check(tamer.hair().swung(&"hair_nape") == before, "a paused game holds the hair")
	paused = false
	await process_frame
	await process_frame
	check(tamer.hair().swung(&"hair_nape").distance_to(before) < 0.5 * FAR_OUT, "and it goes on from there (%.3f m on)" % tamer.hair().swung(&"hair_nape").distance_to(before))
	Input.action_release(StoryControls.UP)
	tamer.place_at(tamer.global_position + Vector3(0.0, 0.0, 0.4))  # near enough that only place_at() can tell
	await process_frame
	check(tamer.hair().swung(&"hair_nape").length() < 0.003, "put somewhere else it hangs still (%.4f m)" % tamer.hair().swung(&"hair_nape").length())
	await swing_for(tamer, 30)
	for way: String in ["on to", "off"]:
		var ride := InputEventAction.new()
		ride.action = StoryControls.RIDE
		ride.pressed = true
		Input.parse_input_event(ride)
		await swing_for(tamer, ceili(Tamer.MOUNT_TIME * 60.0) + 10)
		check(tamer.is_riding() == (way == "on to"), "it got %s the bike" % way)
		var at: Vector2 = tamer.hair().swung(&"hair_nape")
		check(at.is_finite() and at.length() < float(TamerHair.SWINGS[&"hair_nape"][3]), "and the hair came with it (%.3f m)" % at.length())
		var lift := InputEventAction.new()
		lift.action = StoryControls.RIDE
		Input.parse_input_event(lift)
		await wait_frames(2)


## The furthest the nape swings in the next `count` steps of the world.
func swing_for(tamer: Tamer, count: int) -> float:
	var most: float = 0.0
	for i: int in count:
		await physics_frame
		await process_frame
		most = maxf(most, tamer.hair().swung(&"hair_nape").length())
	return most


## Every lock's points, as drawn at the worst moments of the wild path, against the head, neck, shirt and pack under them: how much
## deeper than at rest (depth()).
func stays_out_of_the_head() -> void:
	fresh()
	var body: MeshInstance3D = SkinKit.skinned_body(sk)
	var locks: PackedInt32Array = PackedInt32Array()
	var solid: PackedInt32Array = PackedInt32Array()
	_sort_points(body, locks, solid)
	check(locks.size() > 200 and solid.size() > 500, "found the locks and what they lie on (%d, %d points)" % [locks.size(), solid.size()])
	var normals: PackedVector3Array = body.mesh.surface_get_arrays(0)[Mesh.ARRAY_NORMAL]
	var rest: PackedVector3Array = SkinKit.posed_skin(sk, body)
	# Each lock point with the solid points that are near it at rest.
	var near: Array[PackedInt32Array] = []
	for i: int in locks:
		var close: PackedInt32Array = PackedInt32Array()
		for j: int in solid:
			if rest[i].distance_squared_to(rest[j]) < 0.0025:
				close.append(j)
		near.append(close)
	var worst: Array[float] = [0.0]
	var where: Array[String] = [""]
	var frame: Array[int] = [0]
	carry(wild, 4.0, 60.0, func(_t: float) -> void:
		frame[0] += 1
		if frame[0] % 12 != 0:
			return
		var now: PackedVector3Array = SkinKit.posed_skin(sk, body)
		for n: int in locks.size():
			var deep: float = depth(locks[n], near[n], now, normals)
			if deep <= worst[0]:
				continue
			# Never by more than it moved: a point resting on an edge is behind every plane at once.
			deep = minf(deep - maxf(depth(locks[n], near[n], rest, normals), 0.0), now[locks[n]].distance_to(rest[locks[n]]))
			if deep > worst[0]:
				worst[0] = deep
				where[0] = "%s, resting at %s" % [_bones_of(body, locks[n]), rest[locks[n]]])
	check(worst[0] < DEEPER, "no lock goes into the head, neck, shirt or pack (%.4f m deeper than at rest: %s)" % [worst[0], where[0]])


## How deep point `i` lies in the skin round it: behind every one of the AROUND nearest of the points `near`, by at least this
## much (a point that has only gone past an edge, such as the ear's, is still in front of the other side). Metres; below 0: outside.
static func depth(i: int, near: PackedInt32Array, skin: PackedVector3Array, normals: PackedVector3Array) -> float:
	var found: Array[Vector2] = []
	for j: int in near:
		var way: Vector3 = skin[i] - skin[j]
		var gap: float = way.length_squared()
		if found.size() < AROUND or gap < found[-1].x:
			found.insert(found.bsearch_custom(Vector2(gap, 0.0), func(a: Vector2, b: Vector2) -> bool: return a.x < b.x), Vector2(gap, -way.dot(normals[j])))
			if found.size() > AROUND:
				found.pop_back()
	var least: float = INF
	for one: Vector2 in found:
		least = minf(least, one.y)
	return least if not found.is_empty() and found[0].x < TOUCHING * TOUCHING else -INF


## The bones that hold point `i`, for a message.
func _bones_of(body: MeshInstance3D, i: int) -> String:
	var arrays: Array = body.mesh.surface_get_arrays(0)
	var per: int = (arrays[Mesh.ARRAY_BONES] as PackedInt32Array).size() / (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
	var names: PackedStringArray = PackedStringArray()
	for k: int in per:
		if (arrays[Mesh.ARRAY_WEIGHTS] as PackedFloat32Array)[i * per + k] > 0.05:
			names.append(body.skin.get_bind_name((arrays[Mesh.ARRAY_BONES] as PackedInt32Array)[i * per + k]))
	return "+".join(names)


## `locks`: the points that move with the hair's bones by more than a tenth; `solid`: those of the head's skin (not of the hair that
## stays on it), the neck, the chest and the pack.
func _sort_points(body: MeshInstance3D, locks: PackedInt32Array, solid: PackedInt32Array) -> void:
	var arrays: Array = body.mesh.surface_get_arrays(0)
	var joints: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
	var weights: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
	var count: int = (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
	var per: int = joints.size() / count
	var rest: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var uvs: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
	var paint: Image = Image.load_from_file(ProjectSettings.globalize_path(PAINT))
	for i: int in count:
		var swings: float = 0.0
		for k: int in per:
			if String(body.skin.get_bind_name(joints[i * per + k])).begins_with("hair_"):
				swings += weights[i * per + k]
		if swings > 0.1:
			locks.append(i)
		elif swings == 0.0 and rest[i].y > 1.15:
			var bone: String = SkinKit.bone_name_of(sk, body.skin, joints, weights, per, i)
			var at := Vector2i(Vector2(paint.get_size()) * uvs[i].clamp(Vector2.ZERO, Vector2.ONE * 0.9999))
			if bone in ["neck", "chest", "pack"] or bone == "head" and paint.get_pixelv(at).get_luminance() > SKIN:
				solid.append(i)
