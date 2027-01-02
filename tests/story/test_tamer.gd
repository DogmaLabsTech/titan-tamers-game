extends GameTest
## The tamer's look: a model with its 46-bone skeleton (and ten bones for the hair) and all its moves, the backpack and the hair
## (the bone `cap`) swinging a beat behind the body and the fingers curling more at a run; standing plays idle, keys run and a
## half-tilted stick walks, the gait's cycle follows the ground really covered (so planted feet do
## not slide, walking and running), and letting go goes back to idle; pushing into a wall shoves at it;
## it turns smoothly to face the way it walks. The other moves (turn, stop, looking round, the bike)
## are in test_moves.gd.

## The skeleton build_tamer.py makes (BONES): 46 bones, these among them (the small ones are tamer_joints.py's).
const BONE_COUNT: int = 46
## The hair's own bones, besides those (tamer_hair.gd; test_tamer_hair.gd checks them).
const HAIR_BONES: int = 10
const BONES: Array[String] = ["hips", "spine", "chest", "neck", "head", "foot.L", "foot.R", "hand.L", "hand.R",
	"fingers.L", "fingers.R", "thumb.L", "thumb.R", "pack", "cap", "shoulder.L", "shoulder.R", "toes.L", "toes.R", "index.L", "index_tip.R", "middle.L",
	"middle_tip.R", "ring.L", "ring_tip.R", "pinky.L", "pinky_tip.R", "thumb_tip.L", "thumb_tip.R"]
## Seconds the blink is watched for.
const BLINK_WATCH: float = 12.0
## Each eye with its lashes covers at least this much open (m2; they are small on purpose), and shut at most
## this share of it.
const EYES_OPEN: float = 0.0009
const EYES_SHUT: float = 0.35
## The throw (build_tamer.py THROW_RELEASE: the share of the move at which the hand lets go): there the
## right hand is this far in front of the shoulder and no lower than it, after coming back behind it;
## its planted feet slide no more than THROW_SLIDE metres while they stand.
const THROW: StringName = &"throw"
const THROW_RELEASE: float = 0.5
const THROW_REACH: float = 0.2
const THROW_BACK: float = 0.08
const THROW_SLIDE: float = 0.012
## In the throw the right hand's skin stays this far (m) from the hips', spine's, chest's and thighs'.
const THROW_CLEAR: float = 0.025
const THROW_BODY: Array[String] = ["hips", "spine", "chest", "thigh.L", "thigh.R"]
## Over one run cycle the backpack swings at least this many degrees against the chest, and the hair
## nods at least HAIR_NOD (follow-through); at a run the fingers curl at least FIST more than standing.
const PACK_SWING: float = 4.0
const HAIR_NOD: float = 0.5
const FIST: float = 20.0
## Standing at ease (idle), never at attention: the elbows bend at least ELBOW_BEND degrees, the
## hips turn at least HIPS_TILT degrees over the standing leg, and the free knee (either one: the
## captured idle stands on its right leg) bends at least KNEE_EASE degrees more than the standing one.
const ELBOW_BEND: float = 15.0
const HIPS_TILT: float = 2.0
const KNEE_EASE: float = 3.0
## Moves that begin or end standing (start, turn, stop) meet idle's first frame within this many
## degrees on every bone but the springy backpack and hair, so nothing jumps when one hands over to
## the other.
const MEET_IDLE: float = 1.0
## In the look round's keys (30 a second), how fast an arm, hand or finger bone turns changes by no
## more than this many degrees from one frame to the next: it speeds up and slows down smoothly,
## never a kick of a few frames (which shows as a glitch while the hand goes up).
const MAX_KICK: float = 3.0
## The look round runs at idle's pace (one whole idle cycle, 8.3 s of captured idle): its hips, legs, spine and left arm
## (against their parents), which the look and the gesture leave alone, match idle's at the same
## point of the cycle within this many degrees.
const PACE_BONES: Array[String] = ["hips", "thigh.L", "shin.L", "thigh.R", "shin.R", "foot.L", "foot.R", "spine",
	"upper_arm.L", "forearm.L", "hand.L"]
const SAME_PACE: float = 0.5
const KICK_BONES: Array[String] = ["upper_arm.R", "forearm.R", "hand.R", "fingers.R", "thumb.R", "upper_arm.L",
	"forearm.L", "hand.L", "fingers.L", "thumb.L"]
## The body's paint is soft and matte, with its cloth folds, seams and hair strands in a normal map.
const MIN_ROUGHNESS: float = 0.85
## The face's shading normals follow a smooth egg (tamer_body.py, FACE_EGG, about the head's centre;
## here in Godot's axes: x right, y up, the face towards -z), so the toon light's shade crosses the
## face in one clean shape: on the cheeks and jaw no normal is further than this from the egg's.
## Both as the head is in the end: tamer_hero.py makes it bigger last of all (HEAD_GROW, 1.33 wide and deep and 1.30
## high, from HEAD_FOOT 1.335 up, set HEAD_DOWN 0.056 lower), so each measure is grown with it.
const HEAD_CENTRE: Vector3 = Vector3(0.0, 1.4285, -0.0160)
const FACE_EGG: Vector3 = Vector3(0.1489, 0.1690, 0.1570)
const FACE_NORMAL_DOT: float = 0.985
## Planted foot's travel over the ground, as a share of the body's travel in the same time.
const MAX_FOOT_SLIDE: float = 0.12
## Compares the tamer's drawn facing with its look's, every frame after the tamer's own _process
## (process_frame, which tests await, comes before every node's _process).
class YawProbe extends Node:
	var tamer: Tamer
	var worst: float = 0.0

	func _init() -> void:
		process_priority = 1000

	func _process(_delta: float) -> void:
		worst = maxf(worst, absf(angle_difference(tamer.look().rotation.y, tamer.drawn_yaw())))


## Physics steps the foot-slide check walks for (two cycles and more, walking and running).
const SLIDE_STEPS: int = 54
## Setting off from standing, the first footstep (the start's right heel down) lands within this many
## seconds of pressing, walking and running (measured 0.267 s at a walk and
## 0.133 s at a run, whole physics steps: each limit leaves a physics step or two).
const FIRST_STEP_WALK: float = 0.31
const FIRST_STEP_RUN: float = 0.16

var router: GameRouter


func run() -> void:
	router = GameRouter.of(root)
	await router.go("story")
	await wait_frames(5)
	check(screen() != null, "Story Mode opens its own screen (got %s)" % current_scene)
	if screen() == null:
		return
	await posed_from_opening()
	model_has_a_skeleton_and_moves()
	body_is_soft_painted()
	face_shades_cleanly()
	moves_meet_idle()
	look_round_has_no_kicks()
	look_round_keeps_idle_pace()
	await blinks_now_and_then()
	throws_overhand()
	parts_follow_through()
	arm_fades_have_a_body_fade()
	await stands_in_idle()
	await walks_and_stops_again()
	await first_step_is_quick()
	await gait_follows_ground()
	await feet_do_not_slide(false)
	await feet_do_not_slide(true)
	await stands_against_a_wall()
	await stands_in_the_air()
	moves_do_not_flicker()
	await faces_the_way_it_walks()
	await turns_smoothly()
	await turn_is_drawn_between_steps()


func screen() -> StoryScreen:
	return current_scene as StoryScreen


func tamer() -> Tamer:
	return screen().tamer()


func steps(count: int) -> void:
	for i: int in count:
		await physics_frame


func place(feet: Vector3) -> void:
	tamer().place_at(feet)
	screen().camera().snap()
	await steps(3)


func key(code: Key, pressed: bool) -> InputEventKey:
	var k := InputEventKey.new()
	k.physical_keycode = code
	k.keycode = code
	k.pressed = pressed
	return k


func stick_tilt(axis: JoyAxis, value: float) -> InputEventJoypadMotion:
	var m := InputEventJoypadMotion.new()
	m.axis = axis
	m.axis_value = value
	return m


func skeleton() -> Skeleton3D:
	return tamer().look().find_child("Skeleton3D", true, false) as Skeleton3D


## Where a bone is in the world right now.
func bone_at(bone: String) -> Vector3:
	var sk: Skeleton3D = skeleton()
	return (sk.global_transform * sk.get_bone_global_pose(sk.find_bone(bone))).origin


func move_now() -> StringName:
	return tamer().move()


func player() -> AnimationPlayer:
	return tamer().look().get_node("Model/AnimationPlayer") as AnimationPlayer


func model_has_a_skeleton_and_moves() -> void:
	var sk: Skeleton3D = skeleton()
	check(sk != null and sk.get_bone_count() == BONE_COUNT + HAIR_BONES, "the tamer's model has its %d-bone skeleton and %d for the hair (%d)"
		% [BONE_COUNT, HAIR_BONES, sk.get_bone_count() if sk != null else 0])
	if sk == null:
		return
	for bone: String in BONES:
		check(sk.find_bone(bone) >= 0, "the skeleton has the bone %s" % bone)
	var moves: AnimationPlayer = player()
	var loops: Array[StringName] = [Tamer.IDLE, Tamer.WALK, Tamer.RUN, Tamer.RIDE, Tamer.RIDE_IDLE, &"ride_fast", &"ride_brake",
		Tamer.PUSH, Tamer.FALL]
	for move: StringName in loops + [Tamer.IDLE_LOOK, Tamer.START, Tamer.TURN, Tamer.STOP, Tamer.MOUNT, THROW, Tamer.STRETCH, Tamer.TAP,
			Tamer.TOUCHDOWN, Tamer.NO]:
		check(moves.has_animation(move), "the model has the move %s" % move)
		if moves.has_animation(move):
			# Looping and every key kept come from tamer.glb.import (Godot's import optimizer
			# dropped a key and made the right foot slide).
			var loop: Animation.LoopMode = Animation.LOOP_LINEAR if move in loops else Animation.LOOP_NONE
			check(moves.get_animation(move).loop_mode == loop, "%s %s" % [move, "loops" if move in loops else "plays once"])


## The rotation keys of `bone` in `move` (its turn against its parent bone).
func turns_of(move: StringName, bone: String) -> Array[Quaternion]:
	var out: Array[Quaternion] = []
	var clip: Animation = player().get_animation(move)
	for track: int in clip.get_track_count():
		if clip.track_get_type(track) == Animation.TYPE_ROTATION_3D and str(clip.track_get_path(track)).ends_with(":" + bone):
			for key: int in clip.track_get_key_count(track):
				out.append(clip.track_get_key_value(track, key) as Quaternion)
	return out


## The widest angle (degrees) between any two of the turns.
func spread(turns: Array[Quaternion]) -> float:
	var widest: float = 0.0
	for a: Quaternion in turns:
		for b: Quaternion in turns:
			widest = maxf(widest, rad_to_deg(a.angle_to(b)))
	return widest


## The mean angle (degrees) of the turns from the bone's rest.
func mean_turn(turns: Array[Quaternion], rest: Quaternion) -> float:
	var total: float = 0.0
	for q: Quaternion in turns:
		total += rad_to_deg(q.angle_to(rest))
	return total / maxf(turns.size(), 1.0)


## The backpack and the hair are not stuck to the body: they swing and nod against it a beat behind
## (their own bones, keyed by build_tamer.py's follow_through), and the fingers curl into a loose
## fist at a run.
func parts_follow_through() -> void:
	var pack: Array[Quaternion] = turns_of(Tamer.RUN, "pack")
	var hair: Array[Quaternion] = turns_of(Tamer.RUN, "cap")
	check(not pack.is_empty() and spread(pack) > PACK_SWING,
		"at a run the backpack swings against the chest (%.1f degrees)" % spread(pack))
	check(not hair.is_empty() and spread(hair) > HAIR_NOD, "at a run the hair nods a little (%.2f degrees)" % spread(hair))
	var stop: Array[Quaternion] = turns_of(Tamer.STOP, "pack")
	check(not stop.is_empty() and spread(stop) > PACK_SWING,
		"stopping, the backpack swings on after the body (%.1f degrees)" % spread(stop))
	var sk: Skeleton3D = skeleton()
	if sk == null or sk.find_bone("fingers.R") < 0:
		check(false, "the tamer has a skeleton with a fingers.R bone")
		return
	var rest: Quaternion = sk.get_bone_rest(sk.find_bone("fingers.R")).basis.get_rotation_quaternion()
	var run_turns: Array[Quaternion] = turns_of(Tamer.RUN, "fingers.R")
	var idle_turns: Array[Quaternion] = turns_of(Tamer.IDLE, "fingers.R")
	check(not run_turns.is_empty() and not idle_turns.is_empty(), "the fingers are keyed at a run and standing")
	var running: float = mean_turn(run_turns, rest)
	var standing: float = mean_turn(idle_turns, rest)
	check(running - standing > FIST, "at a run the fingers curl more than standing (%.0f against %.0f degrees)"
		% [running, standing])


func stands_in_idle() -> void:
	await place(TownLayout.START)
	await steps(20)
	check(move_now() == Tamer.IDLE, "standing plays idle (got %s)" % move_now())
	check(tamer().moves().state() == &"idle", "the model shows idle (shows %s)" % tamer().moves().state())
	var foot: float = bone_at("foot.L").y
	check(absf(foot - 0.1) < 0.03, "standing, the ankle is just above the ground (at %.3f m)" % foot)
	stands_at_ease()


## The idle's stance (never an A-pose), read from its keys (the clip itself, without
## the touch-ups on top): arms bent at the elbow, the weight on one leg (the hips tilt, the free
## knee bends more than the standing one).
func stands_at_ease() -> void:
	var sk: Skeleton3D = skeleton()
	if sk == null:
		check(false, "the tamer has a skeleton to stand at ease with")
		return
	for side: String in ["L", "R"]:
		var bend: float = mean_turn(turns_of(Tamer.IDLE, "forearm." + side), rest_of("forearm." + side))
		check(bend > ELBOW_BEND, "standing, the %s elbow is bent (%.0f degrees)" % [side, bend])
	var tilt: float = mean_turn(turns_of(Tamer.IDLE, "hips"), rest_of("hips"))
	check(tilt > HIPS_TILT, "standing, the hips tilt over the standing leg (%.1f degrees)" % tilt)
	var right: float = mean_turn(turns_of(Tamer.IDLE, "shin.R"), rest_of("shin.R"))
	var left: float = mean_turn(turns_of(Tamer.IDLE, "shin.L"), rest_of("shin.L"))
	var free: float = maxf(left, right)
	var standing: float = minf(left, right)
	check(free - standing > KNEE_EASE, "standing, the free knee bends more than the standing one (%.0f against %.0f degrees)"
		% [free, standing])


func rest_of(bone: String) -> Quaternion:
	var sk: Skeleton3D = skeleton()
	return sk.get_bone_rest(sk.find_bone(bone)).basis.get_rotation_quaternion()


## start, turn, mount and the look round begin where idle begins, and turn, stop and the look round
## end there: every bone's turn matches.
func moves_meet_idle() -> void:
	var sk: Skeleton3D = skeleton()
	if sk == null:
		return
	var ends: Array = [[Tamer.START, true], [Tamer.TURN, true], [Tamer.TURN, false], [Tamer.STOP, false], [Tamer.MOUNT, true],
		[Tamer.IDLE_LOOK, true], [Tamer.IDLE_LOOK, false], [THROW, true], [THROW, false]]
	for end: Array in ends:
		var worst: float = 0.0
		var worst_bone: String = ""
		for b: int in sk.get_bone_count():
			var bone: String = sk.get_bone_name(b)
			if bone in ["pack", "cap"]:
				continue  # on springs: they swing on after the body (parts_follow_through)
			var idle: Array[Quaternion] = turns_of(Tamer.IDLE, bone)
			var move: Array[Quaternion] = turns_of(end[0], bone)
			if idle.is_empty() or move.is_empty():
				continue
			var at: Quaternion = move[0] if end[1] else move[move.size() - 1]
			var gap: float = rad_to_deg(at.angle_to(idle[0]))
			if gap > worst:
				worst = gap
				worst_bone = bone
		check(worst < MEET_IDLE, "%s %s on idle's pose (worst %s, %.2f degrees)"
			% [end[0], "begins" if end[1] else "ends", worst_bone, worst])


## The kid blinks now and then, in every move: the tamer in the game is seen blinking, the shape
## closes the drawn eyes to a line, and over BLINK_WATCH seconds (TamerPose.blink on its own) the eyes shut
## all the way at least twice and are open most of the time.
func blinks_now_and_then() -> void:
	var face: MeshInstance3D = null
	for node: Node in tamer().look().find_children("*", "MeshInstance3D", true, false):
		if face == null and (node as MeshInstance3D).find_blend_shape_by_name(TamerPose.BLINK_SHAPE) >= 0:
			face = node as MeshInstance3D
	check(face != null, "the tamer's mesh has the shape %s" % TamerPose.BLINK_SHAPE)
	if face == null:
		return
	var shape: int = face.find_blend_shape_by_name(TamerPose.BLINK_SHAPE)
	var seen: float = 0.0
	var until: int = Time.get_ticks_msec() + int(BLINK_WATCH * 1000.0)
	while seen < 0.5 and Time.get_ticks_msec() < until:
		await wait_frames(1)
		seen = maxf(seen, face.get_blend_shape_value(shape))
	check(seen >= 0.5, "the tamer in the game blinks (its eyes went %d%% shut)" % roundi(seen * 100.0))
	eyes_close(face, shape)
	var pose := TamerPose.new(skeleton())
	var blinks: int = 0
	var open: int = 0
	var frames: int = int(BLINK_WATCH * 60.0)
	var was_shut: bool = false
	var shown: bool = true
	for frame: int in frames:
		var shut: float = pose.blink(1.0 / 60.0)
		shown = shown and is_equal_approx(face.get_blend_shape_value(shape), shut)
		blinks += 1 if shut > 0.95 and not was_shut else 0
		was_shut = shut > 0.95
		open += 1 if shut == 0.0 else 0
	check(shown, "the mesh shows the blink")
	check(blinks >= 2 and open > frames * 0.85, "the kid blinks (%d times in %.0f s, eyes open %d of %d frames)"
		% [blinks, BLINK_WATCH, open, frames])
	face.set_blend_shape_value(shape, 0.0)
	the_face_has_its_looks(face)


## The face's shapes (TamerFace): the mesh has each, each moves the drawn face, and the throw's comes up with the arm, is
## full as the ball goes and is gone at both ends.
func the_face_has_its_looks(face: MeshInstance3D) -> void:
	var mesh: ArrayMesh = face.mesh as ArrayMesh
	var open: PackedVector3Array = mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	var own: bool = mesh.blend_shape_mode == Mesh.BLEND_SHAPE_MODE_NORMALIZED
	for shape: StringName in [TamerFace.EFFORT, TamerFace.SMILE, TamerFace.WOW, TamerFace.WORRY, TamerFace.JOY]:
		var at: int = face.find_blend_shape_by_name(shape)
		check(at >= 0, "the tamer's mesh has the shape %s" % shape)
		if at < 0:
			continue
		var steps: PackedVector3Array = mesh.surface_get_blend_shape_arrays(0)[at][Mesh.ARRAY_VERTEX]
		var most: float = 0.0
		for i: int in open.size():
			most = maxf(most, open[i].distance_to(steps[i]) if own else steps[i].length())
		check(most > 0.002 and most < 0.05, "the face's %s moves the drawn face (%.1f mm at most)" % [shape, most * 1000.0])
	var looks := TamerFace.new(tamer().look().find_child("Skeleton3D", true, false) as Skeleton3D)
	var shape: int = face.find_blend_shape_by_name(TamerFace.EFFORT)
	var length: float = player().get_animation(THROW).length
	var seen: Array[float] = []
	for at: float in [0.0, THROW_RELEASE, 1.0]:
		looks.pose(THROW, at * length)
		seen.append(face.get_blend_shape_value(shape))
	looks.pose(Tamer.IDLE, 0.0)
	seen.append(face.get_blend_shape_value(shape))
	check(is_zero_approx(seen[0]) and seen[1] > 0.95 and is_zero_approx(seen[2]) and is_zero_approx(seen[3]),
		"the throw's face is full as the ball goes and gone at both ends (%s)" % str(seen))
	for move: StringName in TamerFace.FACES:
		check(player().has_animation(move), "the face's looks for %s belong to a move" % move)


## The blink closes the drawn eyes to a line: what it moves (the eyes, their lashes and the folds over
## them) covers at least EYES_OPEN square metres open and less than EYES_SHUT of that shut, and both
## eyes do it (as much on the left as on the right).
func eyes_close(face: MeshInstance3D, shape: int) -> void:
	var mesh: ArrayMesh = face.mesh as ArrayMesh
	var arrays: Array = mesh.surface_get_arrays(0)
	var open: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var ids: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	var steps: PackedVector3Array = mesh.surface_get_blend_shape_arrays(0)[shape][Mesh.ARRAY_VERTEX]
	check(open.size() == steps.size() and not open.is_empty(), "the blink shape has the mesh's points")
	var shut: PackedVector3Array = steps.duplicate()
	if mesh.blend_shape_mode != Mesh.BLEND_SHAPE_MODE_NORMALIZED:
		for i: int in shut.size():
			shut[i] += open[i]
	# Square metres on the left (x under 0) and the right, open and shut.
	var before := Vector2.ZERO
	var after := Vector2.ZERO
	for t: int in range(0, ids.size(), 3):
		var tri: Array[int] = [ids[t], ids[t + 1], ids[t + 2]]
		if tri.any(func(i: int) -> bool: return open[i].distance_to(shut[i]) < 0.0005):
			continue
		var side: int = 0 if open[tri[0]].x < 0.0 else 1
		before[side] += (open[tri[1]] - open[tri[0]]).cross(open[tri[2]] - open[tri[0]]).length() / 2.0
		after[side] += (shut[tri[1]] - shut[tri[0]]).cross(shut[tri[2]] - shut[tri[0]]).length() / 2.0
	for side: int in 2:
		check(before[side] > EYES_OPEN and after[side] < before[side] * EYES_SHUT,
			"the blink closes the %s eye to a line (%.0f mm2 open, %.0f shut)" % ["left" if side == 0 else "right", before[side] * 1e6, after[side] * 1e6])


## Where `bone`'s head is in the skeleton at key `key` of `move`, from the clip's own keys.
func keyed_at(move: StringName, bone: String, key: int) -> Vector3:
	var sk: Skeleton3D = skeleton()
	var chain: Array[int] = []
	var b: int = sk.find_bone(bone)
	while b >= 0:
		chain.push_front(b)
		b = sk.get_bone_parent(b)
	var at := Transform3D.IDENTITY
	for link: int in chain:
		var bone_name: String = sk.get_bone_name(link)
		var turns: Array[Quaternion] = turns_of(move, bone_name)
		var here: Transform3D = sk.get_bone_rest(link)
		if not turns.is_empty():
			here.basis = Basis(turns[mini(key, turns.size() - 1)].normalized())
		if bone_name == "hips":
			var clip: Animation = player().get_animation(move)
			for track: int in clip.get_track_count():
				if clip.track_get_type(track) == Animation.TYPE_POSITION_3D and str(clip.track_get_path(track)).ends_with(":hips"):
					here.origin = clip.track_get_key_value(track, mini(key, clip.track_get_key_count(track) - 1)) as Vector3
		at = at * here
	return at.origin


## The throw reads as one: the hand comes back behind the shoulder, then is out in front at shoulder
## height or over it when the ball goes; the standing feet stay put (the left until it steps, the
## right one's toe all through is checked by eye).
func throws_overhand() -> void:
	if not player().has_animation(THROW):
		return
	var keys: int = turns_of(THROW, "hand.R").size()
	var back: float = 0.0
	for k: int in int(keys * THROW_RELEASE):
		# The model faces -z: behind the shoulder is +z.
		back = maxf(back, keyed_at(THROW, "hand.R", k).z - keyed_at(THROW, "upper_arm.R", k).z)
	var release: int = roundi((keys - 1) * THROW_RELEASE)
	var ahead: Vector3 = keyed_at(THROW, "hand.R", release) - keyed_at(THROW, "upper_arm.R", release)
	check(back > THROW_BACK, "before it throws, the hand comes back behind the shoulder (%.2f m)" % back)
	check(ahead.z < -THROW_REACH and ahead.y > 0.0, "the ball goes from in front, over the shoulder (%.2f m ahead, %.2f m up)" % [-ahead.z, ahead.y])
	var slide: float = 0.0
	for k: int in int(keys * 0.18):
		slide = maxf(slide, keyed_at(THROW, "foot.L", k).distance_to(keyed_at(THROW, "foot.L", 0)))
	check(slide < THROW_SLIDE, "the left foot stands still until it steps (%.3f m)" % slide)
	throw_stays_clear(keys)


## The throwing hand's skin never goes into the clothes, key by key.
func throw_stays_clear(keys: int) -> void:
	var sk: Skeleton3D = skeleton()
	var body: MeshInstance3D = SkinKit.skinned_body(sk)
	var hand: Array = SkinKit.skin_points(sk, body, ["hand.R", "fingers.R", "thumb.R"])
	var grids: Dictionary[int, Dictionary] = SkinKit.skin_grids(sk, body, THROW_BODY)
	check(not hand.is_empty() and not grids.is_empty(), "the throw's hand and body have skin points to check")
	var kept: Array = SkinKit.keep_pose(sk)
	var nearest: float = INF
	var nearest_at: int = 0
	for k: int in keys:
		for b: int in sk.get_bone_count():
			var turns: Array[Quaternion] = turns_of(THROW, sk.get_bone_name(b))
			sk.set_bone_pose_rotation(b, turns[mini(k, turns.size() - 1)] if not turns.is_empty() else rest_of(sk.get_bone_name(b)))
		var gap: float = SkinKit.skin_gap(sk, body.skin, hand, grids)
		if gap < nearest:
			nearest = gap
			nearest_at = k
	SkinKit.restore(sk, kept)
	check(nearest > THROW_CLEAR, "the throwing hand stays clear of the body (closest %.3f m, at key %d of %d)" % [nearest, nearest_at, keys])


## Each KICK_BONES bone's turn against the skeleton, key by key through the look round (its keys
## against its parent, chained from the root), and how fast it turns from one key to the next: that
## speed never changes by more than MAX_KICK between neighbouring keys.
func look_round_has_no_kicks() -> void:
	var sk: Skeleton3D = skeleton()
	if sk == null:
		return
	var keys: Dictionary[String, Array] = {}
	var count: int = 0
	for b: int in sk.get_bone_count():
		var bone: String = sk.get_bone_name(b)
		keys[bone] = turns_of(Tamer.IDLE_LOOK, bone)
		count = maxi(count, keys[bone].size())
	check(count > 100, "the look round has its keys (%d)" % count)
	# Keys are chained by their number, so every keyed bone must have one a frame (tamer.glb.import
	# keeps every key: its optimizer is off).
	var uneven: Array[String] = []
	for bone: String in keys:
		if not keys[bone].is_empty() and keys[bone].size() != count:
			uneven.append(bone)
	check(uneven.is_empty(), "every bone of the look round has a key each frame (not: %s)" % ", ".join(uneven))
	if not uneven.is_empty():
		return
	var worst: float = 0.0
	var worst_at: String = ""
	var before: Dictionary[String, Quaternion] = {}
	var speed: Dictionary[String, float] = {}
	for k: int in count:
		var turned: Array[Quaternion] = []
		for b: int in sk.get_bone_count():
			var own: Array = keys[sk.get_bone_name(b)]
			var local: Quaternion = own[mini(k, own.size() - 1)] if not own.is_empty() else rest_of(sk.get_bone_name(b))
			var parent: int = sk.get_bone_parent(b)
			turned.append(turned[parent] * local if parent >= 0 else local)
		for bone: String in KICK_BONES:
			var now: Quaternion = turned[sk.find_bone(bone)]
			if before.has(bone):
				var step: float = rad_to_deg(before[bone].angle_to(now))
				if speed.has(bone) and absf(step - speed[bone]) > worst:
					worst = absf(step - speed[bone])
					worst_at = "%s at key %d" % [bone, k]
				speed[bone] = step
			before[bone] = now
	check(worst < MAX_KICK, "the look round's arms speed up and slow down smoothly (worst kick %s, %.1f degrees)"
		% [worst_at, worst])


func look_round_keeps_idle_pace() -> void:
	var worst: float = 0.0
	var worst_at: String = ""
	for bone: String in PACE_BONES:
		var idle: Array[Quaternion] = turns_of(Tamer.IDLE, bone)
		var look: Array[Quaternion] = turns_of(Tamer.IDLE_LOOK, bone)
		if idle.size() < 2 or look.is_empty():
			check(false, "idle and the look round key %s" % bone)
			continue
		# idle loops: its last key is its first again. The look round is one idle cycle, key for key.
		var cycle: int = idle.size() - 1
		if look.size() != cycle + 1:
			check(false, "the look round is one idle cycle long (%d keys for %s, idle has %d)" % [look.size(), bone, idle.size()])
			continue
		for k: int in look.size():
			var gap: float = rad_to_deg(look[k].angle_to(idle[k % cycle]))
			if gap > worst:
				worst = gap
				worst_at = "%s at key %d" % [bone, k]
	check(worst < SAME_PACE, "looking round, the body keeps idle's pace (worst %s, %.2f degrees off idle)" % [worst_at, worst])


## The body's one material: the baked paint, a normal map for its folds, seams and strands, and a
## matte finish (soft cloth and skin, never shiny).
func body_is_soft_painted() -> void:
	var meshes: Array[Node] = tamer().look().find_children("*", "MeshInstance3D", true, false)
	var found: bool = false
	for node: Node in meshes:
		var mesh: MeshInstance3D = node as MeshInstance3D
		# The model's own material (Story Mode draws it through a toon copy, LookToon, checked below).
		var material: StandardMaterial3D = mesh.mesh.surface_get_material(0) as StandardMaterial3D
		if material == null or material.albedo_texture == null:
			continue
		found = true
		check(material.normal_enabled and material.normal_texture != null,
			"the body has a normal map for its cloth folds and hair strands")
		check(material.roughness >= MIN_ROUGHNESS, "the body is matte (roughness %.2f)" % material.roughness)
		var drawn := mesh.get_active_material(0) as ShaderMaterial
		check(drawn != null and drawn.shader.resource_path == LookToon.HERO_SHADER
				and drawn.get_shader_parameter(&"albedo_texture") == material.albedo_texture
				and drawn.get_shader_parameter(&"use_normal_map") == true,
			"Story Mode draws the body toon-shaded with its own paint and normal map (StoryScreen.dress_tamer)")
	check(found, "the tamer's body has its painted material")


## The cheeks and jaw (below the eyes, beside the mouth) take the smooth egg's normals, at rest.
func face_shades_cleanly() -> void:
	var body: MeshInstance3D = null
	for node: Node in tamer().look().find_children("*", "MeshInstance3D", true, false):
		var material: StandardMaterial3D = (node as MeshInstance3D).mesh.surface_get_material(0) as StandardMaterial3D
		if material != null and material.albedo_texture != null:
			body = node as MeshInstance3D
	check(body != null, "the tamer's painted body is found for the face check")
	if body == null:
		return
	var arrays: Array = body.mesh.surface_get_arrays(0)
	var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	var seen: int = 0
	var worst: float = 1.0
	for i: int in points.size():
		var d: Vector3 = points[i] - HEAD_CENTRE
		if d.z > -0.0931 or abs(d.x) < 0.0293 or abs(d.x) > 0.0998 or d.y > -0.065 or d.y < -0.13:
			continue
		var egg := Vector3(d.x / (FACE_EGG.x * FACE_EGG.x), d.y / (FACE_EGG.y * FACE_EGG.y), d.z / (FACE_EGG.z * FACE_EGG.z)).normalized()
		worst = minf(worst, normals[i].dot(egg))
		seen += 1
	check(seen > 20 and worst > FACE_NORMAL_DOT,
		"the cheeks and jaw shade like a smooth egg (%d points, worst %.3f)" % [seen, worst])


func walks_and_stops_again() -> void:
	await place(TownLayout.START)
	await send(key(KEY_W, true))
	await steps(40)
	check(move_now() == Tamer.RUN, "keys run (got %s)" % move_now())
	check(tamer().moves().state() == &"gait", "the model shows the gait (shows %s)" % tamer().moves().state())
	await send(key(KEY_W, false))
	await steps(60)
	check(move_now() == Tamer.IDLE, "after letting go the tamer is idle again (got %s)" % move_now())
	check(tamer().moves().state() == &"idle", "the model shows idle again (shows %s)" % tamer().moves().state())


## Right from opening, before any change of move, the skeleton shows idle, not its rest pose
## (left alone, the moves' Transition plays nothing until the first change, about 9 s in at the first
## look round). Idle's right upper arm hangs about 48 degrees from its rest turn.
func posed_from_opening() -> void:
	await steps(10)
	var sk: Skeleton3D = tamer().look().find_child("Skeleton3D", true, false) as Skeleton3D
	var arm: int = sk.find_bone("upper_arm.R")
	var off_rest: float = rad_to_deg(sk.get_bone_pose_rotation(arm).angle_to(sk.get_bone_rest(arm).basis.get_rotation_quaternion()))
	check(move_now() == Tamer.IDLE and off_rest > 20.0,
		"from opening the skeleton shows idle, not its rest pose (plays %s, right upper arm %.0f degrees from rest)" % [move_now(), off_rest])


## Each pair in Tamer.ARM_FADES eases its arms on top of the body's fade (FADES): with no body fade
## the pair switches plainly and the arms' ease is lost, and an arm time shorter than the body's would
## end the arms first.
func arm_fades_have_a_body_fade() -> void:
	check(not Tamer.ARM_FADES.is_empty(), "some move changes ease the arms over longer (ARM_FADES)")
	for pair: String in Tamer.ARM_FADES:
		var parts: PackedStringArray = pair.split(">")
		var body: float = Tamer.fade(StringName(parts[0]), StringName(parts[1])) if parts.size() == 2 else 0.0
		check(parts.size() == 2 and Tamer.FADES.has(pair) and body > 0.0,
			"ARM_FADES' %s has its own body fade above 0 in FADES" % pair)
		check(Tamer.ARM_FADES[pair] >= body, "ARM_FADES' %s eases the arms at least as long as the body (%.2f s, body %.2f s)"
			% [pair, Tamer.ARM_FADES[pair], body])


## Pressing from standing, the first footstep lands soon (FIRST_STEP_WALK, FIRST_STEP_RUN): the kid
## feels responsive.
func first_step_is_quick() -> void:
	for walking: bool in [true, false]:
		await place(TownLayout.START)
		await steps(30)
		var heard: Array[float] = []
		var clock: Array[float] = [0.0]
		var on_step: Callable = func(_foot: int, _at: Vector3) -> void:
			if heard.is_empty():
				heard.append(clock[0])
		tamer().footstep.connect(on_step)
		if walking:
			await send(key(KEY_SHIFT, true))
		await send(key(KEY_W, true))
		for i: int in 60:
			await physics_frame
			clock[0] += 1.0 / Engine.physics_ticks_per_second
		tamer().footstep.disconnect(on_step)
		await send(key(KEY_W, false))
		await send(key(KEY_SHIFT, false))
		await steps(60)
		var most: float = FIRST_STEP_WALK if walking else FIRST_STEP_RUN
		var when: float = heard[0] if not heard.is_empty() else INF
		check(when <= most, "%s off from standing, the first footstep lands within %.2f s (%.3f s)"
			% ["walking" if walking else "running", most, when])


## The gait's cycle moves on by the ground covered: one cycle per stride (walk's, run's or between).
## A full tilt runs, a half tilt walks.
func gait_follows_ground() -> void:
	for tilt: float in [1.0, 0.5]:
		await place(TownLayout.START)
		await send(stick_tilt(JOY_AXIS_LEFT_Y, -tilt))
		await steps(45)
		var want: StringName = Tamer.RUN if tilt == 1.0 else Tamer.WALK
		check(move_now() == want, "a %.1f tilt plays %s (got %s at %.2f m/s)" % [tilt, want, move_now(), tamer().ground_speed()])
		var cycles: float = 0.0
		var phase: float = tamer().gait_phase()
		var from: Vector3 = tamer().look().global_position
		var stride: float = tamer().stride()
		for i: int in 30:
			await process_frame
			cycles += fposmod(tamer().gait_phase() - phase, 1.0)
			phase = tamer().gait_phase()
		var went: float = from.distance_to(tamer().look().global_position)
		check(absf(cycles * stride - went) < 0.05,
			"%s: %.3f cycles of %.2f m for %.3f m of ground" % [want, cycles, stride, went])
		await send(stick_tilt(JOY_AXIS_LEFT_Y, 0.0))
		await steps(40)


## Walks (Shift held) or runs north and measures how far each foot's sole moves over the ground
## while it is down (FootKit: the heel lands, the foot rolls flat, the toes push off).
func feet_do_not_slide(running: bool) -> void:
	await place(TownLayout.START)
	if not running:
		await send(key(KEY_SHIFT, true))
	await send(key(KEY_W, true))
	# The start is a whole first step (at a run about 0.25 s), then the run blends in
	# (Tamer.RUN_BLEND_RATE, 0.4 s): about 38 steps, waited with a little to spare.
	await steps(45)
	var gait: StringName = Tamer.RUN if running else Tamer.WALK
	check(move_now() == gait and is_equal_approx(tamer().run_share(), 1.0 if running else 0.0),
		"the foot-slide check %ss (plays %s, run share %.2f)" % [gait, move_now(), tamer().run_share()])
	var soles: Array[Array] = [[], []]
	var ankles: Array[Array] = []
	# A fixed stretch of game time (54 physics steps, about 4.5 m), sampled on every drawn frame.
	for n: int in SLIDE_STEPS:
		await physics_frame
		await process_frame
		for i: int in 2:
			var points: Array[Vector3] = FootKit.sole(skeleton(), ["foot.L", "foot.R"][i])
			soles[i].append([points[0], points[1], tamer().look().global_position])
		ankles.append([bone_at("foot.L"), bone_at("foot.R")])
	await send(key(KEY_W, false))
	await send(key(KEY_SHIFT, false))
	await steps(40)
	for i: int in 2:
		# The ground is flat here: its height is the lowest the sole came.
		var ground: float = INF
		for s: Array in soles[i]:
			ground = minf(ground, minf((s[0] as Vector3).y, (s[1] as Vector3).y))
		for s: Array in soles[i]:
			s.append_array([ground, ground])
		var slid: Vector2 = FootKit.slide(soles[i])
		var side: String = ["left", "right"][i]
		check(slid.y > 0.4, "%s: the body moved while the %s foot was down (%.2f m)" % [gait, side, slid.y])
		check(slid.x < slid.y * MAX_FOOT_SLIDE,
			"%s: the %s foot stays put on the ground (slid %.3f m while the body went %.2f m)" % [gait, side, slid.x, slid.y])
	check(absf(lowest_ankle(ankles) - 0.1) < 0.03, "%s: the planted ankle is just above the ground" % gait)


func lowest_ankle(samples: Array[Array]) -> float:
	var lowest: float = INF
	for s: Array in samples:
		lowest = minf(lowest, minf((s[0] as Vector3).y, (s[1] as Vector3).y))
	return lowest


func stands_against_a_wall() -> void:
	var box: AABB = TownLayout.house_box(0)
	# Its left side, where the drawn wall is right behind what blocks (in front is only the porch's low rail: nothing to lean on).
	await place(Vector3(box.position.x - 1.0, 0.0, box.get_center().z - 0.8))
	await send(key(KEY_D, true))
	await steps(90)
	check(move_now() == Tamer.PUSH, "pushing into a wall the tamer shoves at it, not walks on the spot (got %s, %.2f m/s)"
		% [move_now(), tamer().ground_speed()])
	check(tamer().moves().state() == &"push", "the model shows the shove (shows %s)" % tamer().moves().state())
	await send(key(KEY_D, false))
	await steps(10)
	check(move_now() == Tamer.IDLE, "letting go, it stands again (got %s)" % move_now())
	# In front, the porch's rail stops it but is nothing to lean on: it stands.
	await place(Vector3(box.get_center().x - 1.0, 0.0, box.end.z + 1.0))
	await send(key(KEY_W, true))
	await steps(90)
	check(move_now() == Tamer.IDLE, "stopped by the porch it stands, not walks on the spot (got %s, %.2f m/s)" % [move_now(), tamer().ground_speed()])
	await send(key(KEY_W, false))
	await steps(10)


## Moving sideways while falling is no walk: it drops with its arms out, and lands in its knees.
func stands_in_the_air() -> void:
	await place(TownLayout.START + Vector3(0.0, 6.0, 0.0))
	await send(key(KEY_W, true))
	await steps(15)
	var moving: float = Vector2(tamer().velocity.x, tamer().velocity.z).length()
	check(not tamer().is_on_floor() and moving > 1.0, "the tamer is still falling and moving (%.2f m/s)" % moving)
	check(move_now() == Tamer.FALL, "in the air the tamer drops, it does not walk (got %s)" % move_now())
	await send(key(KEY_W, false))
	var landed_as: StringName = &""
	for i: int in 60:
		await steps(1)
		if tamer().is_on_floor():
			await steps(3)
			landed_as = move_now()
			break
	check(tamer().is_on_floor(), "the tamer lands again")
	check(landed_as == Tamer.TOUCHDOWN, "it lands in its knees (got %s)" % landed_as)
	await steps(60)
	check(move_now() == Tamer.IDLE, "and stands again (got %s)" % move_now())


## The way the tamer's look faces, flat on the ground (the model's front is -z).
func facing() -> Vector3:
	var front: Vector3 = -tamer().look().global_transform.basis.z
	return Vector3(front.x, 0.0, front.z).normalized()


func faces_the_way_it_walks() -> void:
	await place(TownLayout.START)
	await steps(5)
	check(facing().dot(Vector3.FORWARD) > 0.99, "placed, the tamer faces north (faces %s)" % facing())
	await send(key(KEY_D, true))
	await steps(40)
	check(facing().dot(Vector3.RIGHT) > 0.98, "after walking right a while the tamer faces right (faces %s)" % facing())
	await send(key(KEY_D, false))
	await steps(20)
	check(facing().dot(Vector3.RIGHT) > 0.98, "standing again, it keeps facing right (faces %s)" % facing())


func turns_smoothly() -> void:
	await place(TownLayout.START)
	await steps(5)
	await process_frame
	# Measured from before the press: the press itself may already turn it a step or two.
	var before: Vector3 = facing()
	await send(key(KEY_D, true))
	var turns: Array[float] = [rad_to_deg(before.angle_to(facing()))]
	before = facing()
	for i: int in 12:
		await steps(1)
		await process_frame
		var now: Vector3 = facing()
		turns.append(rad_to_deg(before.angle_to(now)))
		before = now
	await send(key(KEY_D, false))
	await steps(20)
	var biggest: float = turns.max()
	check(biggest < 45.0, "the tamer turns a little at a time, never snaps round (biggest step %.1f degrees)" % biggest)
	check(facing().dot(Vector3.RIGHT) > 0.9, "within a fifth of a second it has turned right (faces %s)" % facing())


## Near the switch speed the move holds: idle starts walking only above WALK_FROM, walk stands only
## below STAND_BELOW.
func moves_do_not_flicker() -> void:
	var middle: float = (Tamer.WALK_FROM + Tamer.STAND_BELOW) / 2.0
	check(Tamer.next_move(Tamer.IDLE, middle) == Tamer.IDLE, "a standing tamer keeps standing at %.2f m/s" % middle)
	check(Tamer.next_move(Tamer.WALK, middle) == Tamer.WALK, "a walking tamer keeps walking at %.2f m/s" % middle)
	check(Tamer.next_move(Tamer.IDLE, Tamer.WALK_FROM + 0.05) == Tamer.WALK, "above WALK_FROM a standing tamer walks")
	check(Tamer.next_move(Tamer.WALK, Tamer.STAND_BELOW - 0.05) == Tamer.IDLE, "below STAND_BELOW a walking tamer stands")


## While turning, the facing drawn between two physics steps lies between theirs (smooth on 120 Hz
## screens), and the look shows that drawn facing.
func turn_is_drawn_between_steps() -> void:
	await place(TownLayout.START)
	await send(key(KEY_D, true))
	await steps(2)
	var before: float = tamer().drawn_yaw(0.0)
	var now: float = tamer().drawn_yaw(1.0)
	var middle: float = tamer().drawn_yaw(0.5)
	# Every drawn frame of the turn shows the facing for that moment between steps.
	var probe := YawProbe.new()
	probe.tamer = tamer()
	root.add_child(probe)
	await wait_frames(10)
	probe.queue_free()
	var worst: float = probe.worst
	await send(key(KEY_D, false))
	await steps(30)
	check(absf(angle_difference(before, now)) > deg_to_rad(3.0), "the tamer turned in the last step (%.1f degrees)" % rad_to_deg(angle_difference(before, now)))
	check(absf(angle_difference(before, middle) - angle_difference(middle, now)) < 0.001,
		"half way between two steps it is drawn half way round (%.3f, %.3f, %.3f)" % [before, middle, now])
	check(worst < 0.001, "while turning the look shows the facing drawn between steps (off by %.4f rad)" % worst)
