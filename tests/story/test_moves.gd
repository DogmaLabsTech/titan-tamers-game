extends GameTest
## The tamer's moves on foot: a half-tilted stick walks at about 2 m/s,
## a full tilt and plain keys run, Shift walks; the walk blends into the run without a pop; turning
## right round turns on the spot first; letting go at a run skids to a stop (a walk just stops);
## standing a while it looks round (smoothly, the hand clear of the head); dust puffs only at a run;
## every move on foot and the blends between them play smoothly, the hands clear of the body.
## The bike is in test_moves_bike.gd.

## Speeds within this of the aim count (metres a second).
const SPEED_SLACK: float = 0.25
## While speeding up from a walk to a run, no bone may move against the body in one physics step
## more than this share of its biggest move in a steady run (plus 2 cm): the walk and the run are
## blended, not swapped.
const MAX_BONE_JUMP_SHARE: float = 1.25
const BONES: Array[String] = ["foot.L", "foot.R", "hand.L", "hand.R", "head"]
## Looking round (idle_look, with its cross-fades from and back to idle), no arm, hand or finger
## bone and not the head turns more than this many degrees in a 30th of a second (a smooth move,
## no pop), and the right hand's skin stays at least HAND_CLEAR metres from the head's and
## the hair's (it never passes through them).
const LOOK_BONES: Array[String] = ["upper_arm.R", "forearm.R", "hand.R", "fingers.R", "thumb.R", "upper_arm.L",
	"forearm.L", "hand.L", "fingers.L", "thumb.L", "head"]
const MAX_TURN_PER_30TH: float = 12.0
const HAND_CLEAR: float = 0.015
const HAND_BONES: Array[String] = ["hand.R", "fingers.R", "thumb.R"]
const HEAD_BONES: Array[String] = ["head", "hair_back.R", "hair_back", "hair_back.L", "hair_nape.R", "hair_nape", "hair_nape.L", "hair_side.R", "hair_side.L",
	"hair_fringe.R", "hair_fringe.L"]
## The hand's skin is checked against the head's only while the hand bone is near enough to the
## head bone for any of their points to touch: the hand's furthest point from its bone, plus the
## head's furthest from its, plus this much.
const NEAR_SPARE: float = 0.05

## Every move on foot and the blends between them, as the game draws them, sampled each
## physics step: no arm, hand, finger or head bone turns faster than SMOOTH_TURN degrees in a 30th
## of a second, no leg bone faster than SMOOTH_LEG_TURN, and none changes how fast it turns by more
## than SMOOTH_KICK degrees (per 30th) from one step to the next (a pop, or a move cut off). Measured
## every frame over 35 runs: the stop's arms and
## the run's arm swing up to 42.9, the stop's first steps (the captured stop played faster to start
## near the run's speed) up to 59.8 on the legs, the stop's and the run's foot strike up to 41.0 as a
## kick. The limits sit just above that: a start or walk whose knee flips for a frame reads far
## higher, and a pose swapped in one step reads as a kick of its whole jump.
const SMOOTH_UPPER: Array[String] = ["upper_arm.L", "forearm.L", "hand.L", "fingers.L", "thumb.L", "upper_arm.R",
	"forearm.R", "hand.R", "fingers.R", "thumb.R", "neck", "head"]
const SMOOTH_LEGS: Array[String] = ["thigh.L", "shin.L", "foot.L", "thigh.R", "shin.R", "foot.R"]
const SMOOTH_TURN: float = 46.0
const SMOOTH_LEG_TURN: float = 64.0
const SMOOTH_KICK: float = 45.0
## The start and the walk move far less than the stop the limits above allow for, so a snap in them
## could hide under those: their own limits ("move group"), just above the same 35 runs (start: arms
## 33.3, legs 28.6, kick 16.7; walk: 24.0, 37.1, 21.6). A start whose knee snaps 20 degrees for one
## frame reads legs 47 and kick 35.
const SMOOTH_BY_MOVE: Dictionary[String, float] = {
	"start upper": 37.0, "start legs": 32.0, "start kick": 20.0,
	"walk upper": 27.0, "walk legs": 41.0, "walk kick": 25.0,
}
## In the same play, each hand's skin (hand, fingers, thumb) stays at least BODY_CLEAR metres from
## the body's (hips, spine, chest, thighs: the joggers and the shirt), checked every drawn frame:
## the arms swing past the body, never through it. The closest over the same 35 runs: 11 mm (the
## left hand setting off).
const BODY_BONES: Array[String] = ["hips", "spine", "chest", "thigh.L", "thigh.R"]
const BODY_CLEAR: float = 0.0095
## Physics steps the play waits at most for a look round (Tamer.LOOK_EVERY plus LOOK_SPREAD and the
## look itself, at 60 a second).
const LOOK_WAIT: int = 1500

var router: GameRouter
## How near the hand.R bone must be to the head bone for their skins to be able to touch (m): the
## hand's furthest point from hand.R plus the head's and hair's furthest from head, plus
## NEAR_SPARE (worked out from the points in look_round_is_smooth_and_clear).
var near: float = INF


func run() -> void:
	# The kid's own moves, whichever camera looks on. The low one's work each frame can make frames uneven on a busy
	# computer, and the limits here are set just over the highest reading of even ones: so it opens with the
	# high camera.
	FollowCamera.opens_with = FollowCamera.HIGH
	router = GameRouter.of(root)
	await router.go("story")
	await wait_frames(5)
	check(screen() != null, "Story Mode opens its own screen (got %s)" % current_scene)
	if screen() == null:
		return
	speed_follows_the_tilt()
	await half_tilt_walks_full_tilt_runs()
	await keys_run_and_shift_walks()
	await walk_blends_into_run()
	await turns_on_the_spot_when_reversing()
	await skids_to_a_stop_from_a_run()
	await dust_only_at_a_run()
	await looks_round_now_and_then()
	await look_round_is_smooth_and_clear()
	await moves_are_smooth_in_play()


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


## Where a bone is against the tamer's drawn feet, right now.
func bone_from_body(bone: String) -> Vector3:
	var sk: Skeleton3D = tamer().look().find_child("Skeleton3D", true, false) as Skeleton3D
	return (sk.global_transform * sk.get_bone_global_pose(sk.find_bone(bone))).origin - tamer().look().global_position


func speed_follows_the_tilt() -> void:
	check(is_zero_approx(Tamer.foot_speed(0.0, false)), "no push stands")
	check(is_equal_approx(Tamer.foot_speed(Tamer.WALK_TILT, false), Tamer.WALK_SPEED), "up to WALK_TILT it walks")
	check(is_equal_approx(Tamer.foot_speed(1.0, false), Tamer.SPEED), "a full push runs")
	check(is_equal_approx(Tamer.foot_speed(1.0, true), Tamer.WALK_SPEED), "with the walk key held a full push walks")
	var before: float = 0.0
	var rising: bool = true
	for i: int in 21:
		var now: float = Tamer.foot_speed(i / 20.0, false)
		rising = rising and now >= before
		before = now
	check(rising, "pushing further is never slower")


## A controller stick pushed half way (past its deadzone) walks at about 2 m/s; all the way runs.
func half_tilt_walks_full_tilt_runs() -> void:
	for case: Array in [[0.5, Tamer.WALK, Tamer.WALK_SPEED], [1.0, Tamer.RUN, Tamer.SPEED]]:
		await place(TownLayout.START)
		await send(stick_tilt(JOY_AXIS_LEFT_Y, -float(case[0])))
		await steps(40)
		var speed: float = tamer().ground_speed()
		check(absf(speed - float(case[2])) < SPEED_SLACK,
			"a %.1f tilt goes %.1f m/s (goes %.2f)" % [case[0], case[2], speed])
		check(tamer().move() == case[1], "a %.1f tilt plays %s (plays %s)" % [case[0], case[1], tamer().move()])
		await send(stick_tilt(JOY_AXIS_LEFT_Y, 0.0))
		await steps(50)


func keys_run_and_shift_walks() -> void:
	await place(TownLayout.START)
	await send(key(KEY_W, true))
	await steps(40)
	check(absf(tamer().ground_speed() - Tamer.SPEED) < SPEED_SLACK, "W alone runs (%.2f m/s)" % tamer().ground_speed())
	check(tamer().move() == Tamer.RUN, "W alone plays the run (plays %s)" % tamer().move())
	await send(key(KEY_SHIFT, true))
	await steps(40)
	check(absf(tamer().ground_speed() - Tamer.WALK_SPEED) < SPEED_SLACK, "Shift and W walk (%.2f m/s)" % tamer().ground_speed())
	check(tamer().move() == Tamer.WALK, "Shift and W play the walk (plays %s)" % tamer().move())
	await send(key(KEY_W, false))
	await send(key(KEY_SHIFT, false))
	await steps(40)
	# On a controller the d-pad runs and the left shoulder held walks.
	await place(TownLayout.START)
	await press_and_hold(JOY_BUTTON_LEFT_SHOULDER, true)
	await press_and_hold(JOY_BUTTON_DPAD_UP, true)
	await steps(40)
	check(absf(tamer().ground_speed() - Tamer.WALK_SPEED) < SPEED_SLACK,
		"the d-pad with the left shoulder held walks (%.2f m/s)" % tamer().ground_speed())
	await press_and_hold(JOY_BUTTON_LEFT_SHOULDER, false)
	await steps(40)
	check(absf(tamer().ground_speed() - Tamer.SPEED) < SPEED_SLACK, "the d-pad alone runs (%.2f m/s)" % tamer().ground_speed())
	await press_and_hold(JOY_BUTTON_DPAD_UP, false)
	await steps(50)


func press_and_hold(button: JoyButton, pressed: bool) -> void:
	var b := InputEventJoypadButton.new()
	b.button_index = button
	b.pressed = pressed
	await send(b)


## From a walk to a run the run share climbs a little at a time, and no bone jumps.
func walk_blends_into_run() -> void:
	await place(TownLayout.START)
	await send(key(KEY_SHIFT, true))
	await send(key(KEY_W, true))
	# The start is a whole first step (Tamer.START_DISTANCE, 0.77 m: about 0.45 s from standing at a
	# walk), waited with a little to spare.
	await steps(36)
	check(tamer().move() == Tamer.WALK, "walking first (plays %s)" % tamer().move())
	await send(key(KEY_SHIFT, false))
	var change: Array[float] = await biggest_moves(40)
	check(is_equal_approx(tamer().run_share(), 1.0), "it ends running (run share %.2f)" % tamer().run_share())
	var steady: Array[float] = await biggest_moves(40)
	check(change[0] < 0.1, "the run share grows a little at a time (biggest step %.2f)" % change[0])
	check(change[1] < steady[1] * MAX_BONE_JUMP_SHARE + 0.02,
		"no bone jumps while the walk turns into a run (biggest move %.3f m, %.3f m in a steady run)" % [change[1], steady[1]])
	await send(key(KEY_W, false))
	await steps(50)


## Over `count` physics steps (sampled on the drawn frame after each): the biggest change of the
## run share, and the biggest move of any bone against the body.
func biggest_moves(count: int) -> Array[float]:
	var worst_share: float = 0.0
	var worst_bone: float = 0.0
	var share: float = tamer().run_share()
	var before: Dictionary[String, Vector3] = {}
	for bone: String in BONES:
		before[bone] = bone_from_body(bone)
	for i: int in count:
		await physics_frame
		await process_frame
		worst_share = maxf(worst_share, absf(tamer().run_share() - share))
		share = tamer().run_share()
		for bone: String in BONES:
			var now: Vector3 = bone_from_body(bone)
			worst_bone = maxf(worst_bone, now.distance_to(before[bone]))
			before[bone] = now
	return [worst_share, worst_bone]


## Facing north, pushing south turns on the spot: the turn move, hardly moving, then off south.
func turns_on_the_spot_when_reversing() -> void:
	await place(TownLayout.START)
	await send(key(KEY_S, true))
	check(tamer().move() == Tamer.TURN, "pushing the other way turns on the spot (plays %s)" % tamer().move())
	var moved: float = 0.0
	var at: Vector3 = tamer().global_position
	while tamer().move() == Tamer.TURN:
		await steps(1)
		moved = maxf(moved, at.distance_to(tamer().global_position))
	check(moved < 0.25, "turning on the spot it stays put (moved %.2f m)" % moved)
	var front: Vector3 = -tamer().look().global_transform.basis.z
	check(front.dot(Vector3.BACK) > 0.95, "after the turn it faces south (faces %s)" % front)
	await steps(20)
	check(tamer().move() == Tamer.RUN or tamer().move() == Tamer.WALK, "then it goes (plays %s)" % tamer().move())
	await send(key(KEY_S, false))
	await steps(50)
	# Swinging the stick on to the west during the turn turns west, with no second turn after.
	await place(TownLayout.START)
	await send(key(KEY_S, true))
	await send(key(KEY_S, false))
	await send(key(KEY_A, true))
	await steps(ceili(Tamer.TURN_TIME * 60.0) + 2)
	var west: Vector3 = -tamer().look().global_transform.basis.z
	check(west.dot(Vector3.LEFT) > 0.95 and tamer().move() != Tamer.TURN,
		"the turn follows the stick to the west (faces %s, plays %s)" % [west, tamer().move()])
	await send(key(KEY_A, false))
	await steps(50)
	# Turning right round on a slant (facing 1 rad, pushing south-east) goes the short way and
	# finishes within the turn.
	await place(TownLayout.START)
	tamer().rotation.y = 1.0
	await steps(2)
	var want: float = Tamer.facing_of(Vector2(1.0, 1.0))
	# Measured before the press: the long way round first moves further from the aim.
	var worst: float = absf(angle_difference(tamer().rotation.y, want))
	# Both keys at once (D alone first would start a different turn).
	Input.parse_input_event(key(KEY_D, true))
	await send(key(KEY_S, true))
	check(tamer().move() == Tamer.TURN, "pushing back on a slant turns on the spot (plays %s)" % tamer().move())
	var off_now: float = absf(angle_difference(tamer().rotation.y, want))
	var grew: bool = off_now > worst + 0.001
	worst = minf(worst, off_now)
	while tamer().move() == Tamer.TURN:
		await steps(1)
		var off: float = absf(angle_difference(tamer().rotation.y, want))
		grew = grew or off > worst + 0.001
		worst = minf(worst, off)
	check(not grew, "turning on a slant it always turns the short way")
	check(absf(angle_difference(tamer().rotation.y, want)) < 0.05,
		"the slanted turn is done when the turn move ends (%.2f rad off)" % angle_difference(tamer().rotation.y, want))
	await send(key(KEY_D, false))
	await send(key(KEY_S, false))
	await steps(50)
	# A quarter turn is no turn on the spot.
	await place(TownLayout.START)
	await send(key(KEY_D, true))
	check(tamer().move() != Tamer.TURN, "a quarter turn just walks round (plays %s)" % tamer().move())
	await send(key(KEY_D, false))
	await steps(50)


func skids_to_a_stop_from_a_run() -> void:
	await place(TownLayout.START)
	await send(key(KEY_W, true))
	await steps(40)
	await send(key(KEY_W, false))
	check(tamer().move() == Tamer.STOP, "letting go at a run skids (plays %s)" % tamer().move())
	await steps(ceili((Tamer.STOP_TIME + 0.3) * 60.0))
	check(tamer().move() == Tamer.IDLE, "after the skid it stands (plays %s)" % tamer().move())
	await place(TownLayout.START)
	await send(key(KEY_SHIFT, true))
	await send(key(KEY_W, true))
	await steps(40)
	await send(key(KEY_W, false))
	await send(key(KEY_SHIFT, false))
	var skidded: bool = false
	for i: int in 30:
		await steps(1)
		skidded = skidded or tamer().move() == Tamer.STOP
	check(not skidded, "letting go at a walk just stops, no skid")
	# A light push straight after letting go of a run ends the skid: it walks off, not skids.
	await place(TownLayout.START)
	await send(key(KEY_W, true))
	await steps(40)
	await send(key(KEY_W, false))
	await send(stick_tilt(JOY_AXIS_LEFT_X, 0.35))
	await steps(3)
	check(tamer().move() != Tamer.STOP, "a light push ends the skid (plays %s)" % tamer().move())
	await send(stick_tilt(JOY_AXIS_LEFT_X, 0.0))
	await steps(50)


func dust_only_at_a_run() -> void:
	await place(TownLayout.START)
	await steps(10)
	check(not tamer().dust().emitting, "no dust standing")
	await send(key(KEY_SHIFT, true))
	await send(key(KEY_W, true))
	await steps(30)
	check(not tamer().dust().emitting, "no dust walking")
	await send(key(KEY_SHIFT, false))
	await steps(40)
	check(tamer().dust().emitting, "dust at the feet running")
	check(not tamer().dust().local_coords, "the dust stays where it was kicked up (world coordinates)")
	await send(key(KEY_W, false))
	await steps(5)
	check(tamer().move() == Tamer.STOP and tamer().dust().emitting, "the feet kick up dust as they brake (%s)" % tamer().move())
	await steps(55)
	check(not tamer().dust().emitting, "the dust stops once it stands")


## Standing still, the look round comes within LOOK_EVERY + LOOK_SPREAD seconds, plays once and
## ends in idle again.
func looks_round_now_and_then() -> void:
	await place(TownLayout.START)
	var limit: int = ceili((Tamer.LOOK_EVERY + Tamer.LOOK_SPREAD + 0.2) * 60.0)
	var waited: int = 0
	while tamer().move() != Tamer.IDLE_LOOK and waited < limit:
		await steps(1)
		waited += 1
	check(tamer().move() == Tamer.IDLE_LOOK, "standing still it looks round (after %.1f s)" % (waited / 60.0))
	check(waited / 60.0 >= Tamer.LOOK_EVERY - Tamer.LOOK_SPREAD - 0.1, "not straight away (after %.1f s)" % (waited / 60.0))
	# The timings come from a fixed seed: the first look round always comes at the same moment.
	var rng := RandomNumberGenerator.new()
	rng.seed = Tamer.LOOK_SEED
	var first: float = rng.randf_range(Tamer.LOOK_EVERY - Tamer.LOOK_SPREAD, Tamer.LOOK_EVERY + Tamer.LOOK_SPREAD)
	check(absf(waited / 60.0 - first) < 0.1, "the first look round comes at its fixed time (%.2f s, want %.2f)" % [waited / 60.0, first])
	check(tamer().moves().state() == &"idle_look", "the model shows the look round (shows %s)" % tamer().moves().state())
	var length: float = tamer().moves().length(Tamer.IDLE_LOOK)
	await steps(ceili((length + 0.1) * 60.0))
	check(tamer().move() == Tamer.IDLE, "then it stands in idle again (plays %s)" % tamer().move())


## The look round seen frame by frame as the game draws it, from idle through the cross-fade in,
## the whole move and the cross-fade back out: no bone of LOOK_BONES turns faster than
## MAX_TURN_PER_30TH, and the right hand's skin keeps HAND_CLEAR from the head's and hair's.
func look_round_is_smooth_and_clear() -> void:
	await place(TownLayout.START)
	var sk: Skeleton3D = tamer().look().find_child("Skeleton3D", true, false) as Skeleton3D
	var body: MeshInstance3D = SkinKit.skinned_body(sk)
	check(body != null, "the tamer has a skinned body to check the hand against")
	if body == null:
		return
	var skin: Skin = body.skin
	# Each point goes with the bone that carries most of it: the hand's points, and per head bone a
	# grid of its points in that bone's own space (they move rigidly with it).
	var hand: Array[Array] = SkinKit.skin_points(sk, body, HAND_BONES)
	var grids: Dictionary[int, Dictionary] = SkinKit.skin_grids(sk, body, HEAD_BONES)
	# How far the hand's points reach from the hand.R bone, and the head's (hair too) from the
	# head bone, at rest (the mesh's points are where they are at rest), for hand_gap's shortcut.
	var hand_root: Vector3 = sk.get_bone_global_rest(sk.find_bone("hand.R")).origin
	var head_root: Vector3 = sk.get_bone_global_rest(sk.find_bone("head")).origin
	var hand_reach: float = 0.0
	var head_reach: float = 0.0
	for point: Array in hand:
		hand_reach = maxf(hand_reach, (point[1] as Vector3).distance_to(hand_root))
	for point: Array in SkinKit.skin_points(sk, body, HEAD_BONES):
		head_reach = maxf(head_reach, (point[1] as Vector3).distance_to(head_root))
	near = hand_reach + head_reach + NEAR_SPARE
	check(hand.size() > 50 and grids.size() == HEAD_BONES.size(),
		"the hand and head have their points (%d hand points, %d head bones)" % [hand.size(), grids.size()])
	var limit: int = ceili((Tamer.LOOK_EVERY + Tamer.LOOK_SPREAD + 0.2) * 60.0)
	var waited: int = 0
	while tamer().move() != Tamer.IDLE_LOOK and waited < limit:
		await steps(1)
		waited += 1
	if tamer().move() != Tamer.IDLE_LOOK:
		check(false, "standing still it looks round, to watch it")
		return
	var turns: Dictionary[String, Quaternion] = bone_turns(sk)
	var worst_turn: float = 0.0
	var worst_bone: String = ""
	var nearest: float = INF
	var seen: float = 0.0
	# The move, then its fade back into idle and a little more.
	var length: float = tamer().moves().length(Tamer.IDLE_LOOK) + 0.6
	# A test wakes on process_frame, before the nodes' _process: the pose it reads was stepped in the
	# frame before, by that frame's time.
	var dt: float = 0.0
	while seen < length:
		await process_frame
		var stepped: float = dt
		dt = tamer().get_process_delta_time()
		seen += dt
		if stepped <= 0.0:
			turns = bone_turns(sk)
			continue
		var now: Dictionary[String, Quaternion] = bone_turns(sk)
		for bone: String in LOOK_BONES:
			var per_30th: float = rad_to_deg(turns[bone].angle_to(now[bone])) / (stepped * 30.0)
			if per_30th > worst_turn:
				worst_turn = per_30th
				worst_bone = bone
		turns = now
		nearest = minf(nearest, hand_gap(sk, skin, hand, grids))
	check(worst_turn < MAX_TURN_PER_30TH, "looking round, no bone pops (worst %s, %.1f degrees in a 30th of a second)"
		% [worst_bone, worst_turn])
	check(nearest < INF, "looking round, the hand comes up near the head (shading the eyes)")
	check(nearest > HAND_CLEAR, "looking round, the hand stays clear of the head and hair (%.3f m at the closest)"
		% nearest)


## Each LOOK_BONES bone's turn against the skeleton now.
func bone_turns(sk: Skeleton3D) -> Dictionary[String, Quaternion]:
	var out: Dictionary[String, Quaternion] = {}
	for bone: String in LOOK_BONES:
		out[bone] = sk.get_bone_global_pose(sk.find_bone(bone)).basis.get_rotation_quaternion()
	return out


## The smallest gap (m) between the hand's skin points and the head's and hair's, posed now
## (INF while the hand bone is too far from the head bone for any points to touch: see `near`).
func hand_gap(sk: Skeleton3D, skin: Skin, hand: Array[Array], grids: Dictionary[int, Dictionary]) -> float:
	var head: Vector3 = sk.get_bone_global_pose(sk.find_bone("head")).origin
	if sk.get_bone_global_pose(sk.find_bone("hand.R")).origin.distance_to(head) > near:
		return INF
	return SkinKit.skin_gap(sk, skin, hand, grids)


## Idle, start, walk, run, stop, idle, a turn on the spot and back to idle, then setting off while
## looking round (as it begins, and with the hand up shading the eyes), played with keys as a player
## would: [keys to press, keys to let go, physics steps to watch, and for a look leg the physics
## steps into the look round to press at (waited for unwatched)].
const PLAY: Array = [
	[[KEY_SHIFT, KEY_W], [], 90],  # start, then walk
	[[], [KEY_SHIFT], 70],  # into a run
	[[], [KEY_W], 70],  # stop, then idle
	[[KEY_SHIFT, KEY_W], [], 50],  # start and walk north
	[[KEY_S], [KEY_W], 60],  # turn round on the spot, walk south
	[[], [KEY_S, KEY_SHIFT], 70],  # let go: idle
	[[KEY_SHIFT, KEY_W], [], 40, 0],  # set off as a look round begins
	[[], [KEY_W, KEY_SHIFT], 50],  # let go: idle
	[[KEY_SHIFT, KEY_W], [], 40, 280],  # set off mid look, the hand shading the eyes
	[[], [KEY_W, KEY_SHIFT], 50],  # let go: idle
]


## Plays PLAY once, watching every drawn frame for SMOOTH_TURN, SMOOTH_LEG_TURN and SMOOTH_KICK
## and keeping its pose; the hands' skin is checked against the body's on every kept pose afterwards
## (BODY_CLEAR). Checked during the play, the skin's slow sums let several physics steps pass each
## frame, and a frame that takes many at once draws poses play never shows (2 runs in 20 then fail
## at 5 to 7 mm, with 8 to 19 steps a frame). Turns are measured over the physics
## steps that really passed, so a busy computer reads no faster.
func moves_are_smooth_in_play() -> void:
	var sk: Skeleton3D = tamer().look().find_child("Skeleton3D", true, false) as Skeleton3D
	var bones: Array[String] = SMOOTH_UPPER + SMOOTH_LEGS
	var turns: Dictionary[String, Quaternion] = {}
	var speed: Dictionary[String, float] = {}
	var worst: Dictionary[String, Array] = {"upper": [0.0, ""], "legs": [0.0, ""], "kick": [0.0, ""]}
	# The worst turn of each group and the worst kick, per move (printed, to see where they come from).
	var per_move: Dictionary[String, float] = {}
	# Each watched frame's local bone turns and places, with the move it was in.
	var kept: Array[Array] = []
	await play_moves(func(_step: int, ticks: int) -> void:
		var turned: Array[Quaternion] = []
		var placed: PackedVector3Array = PackedVector3Array()
		for bone: int in sk.get_bone_count():
			turned.append(sk.get_bone_pose_rotation(bone))
			placed.append(sk.get_bone_pose_position(bone))
		kept.append([turned, placed, tamer().move()])
		var now: Dictionary[String, Quaternion] = smooth_turns(sk, bones)
		if ticks == 0:
			# After an unwatched wait: start measuring afresh.
			turns.clear()
			speed.clear()
		if not turns.is_empty():
			for bone: String in bones:
				var per_30th: float = rad_to_deg(turns[bone].angle_to(now[bone])) / float(ticks) * Engine.physics_ticks_per_second / 30.0
				var group: String = "legs" if bone in SMOOTH_LEGS else "upper"
				if per_30th > float(worst[group][0]):
					worst[group] = [per_30th, "%s in %s" % [bone, tamer().move()]]
				var by_move: String = "%s %s" % [tamer().move(), group]
				per_move[by_move] = maxf(per_move.get(by_move, 0.0), per_30th)
				if speed.has(bone):
					var kick: float = absf(per_30th - speed[bone])
					if kick > float(worst["kick"][0]):
						worst["kick"] = [kick, "%s in %s" % [bone, tamer().move()]]
					var kick_move: String = "%s kick" % tamer().move()
					per_move[kick_move] = maxf(per_move.get(kick_move, 0.0), kick)
				speed[bone] = per_30th
		turns.merge(now, true))
	var body: MeshInstance3D = SkinKit.skinned_body(sk)
	check(body != null, "the tamer has a skinned body to check the hands against")
	if body == null:
		return
	var skin: Skin = body.skin
	var hands: Array = [SkinKit.skin_points(sk, body, ["hand.L", "fingers.L", "thumb.L"]),
		SkinKit.skin_points(sk, body, ["hand.R", "fingers.R", "thumb.R"])]
	var grids: Dictionary[int, Dictionary] = SkinKit.skin_grids(sk, body, BODY_BONES)
	# Nothing to measure would read as "never near": the check must have points on both sides.
	check(not hands[0].is_empty() and not hands[1].is_empty(), "the hands have skin points to check")
	check(not grids.is_empty(), "the hips, spine, chest and thighs have skin points to check")
	var nearest: Array = [INF, ""]
	# A few of each hand's points (thin_points), measured first: every point lies within `spare` of a kept one on
	# its own bone (rigid), so the hand is no nearer than the few's gap less `spare`, and only a frame
	# that could beat the nearest so far is measured in full (the full sums take a minute).
	var few: Array = [SkinKit.thin_points(hands[0]), SkinKit.thin_points(hands[1])]
	var spare: float = maxf(SkinKit.thin_spare(hands[0], few[0]), SkinKit.thin_spare(hands[1], few[1]))
	# Each kept pose put back on the skeleton (no frame is drawn in between, so the tamer does not
	# pose it again), then measured: the few on every frame, then in full from the nearest of those on.
	var rough: Array[Array] = []
	for i: int in kept.size():
		SkinKit.restore(sk, kept[i])
		for side: int in 2:
			# INF: no body point within a cell of any of the few.
			rough.append([minf(SkinKit.skin_gap(sk, skin, few[side], grids), SkinKit.CELL), i, side])
	rough.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	for guess: Array in rough:
		if float(guess[0]) - spare >= float(nearest[0]):
			break
		SkinKit.restore(sk, kept[guess[1]])
		var gap: float = SkinKit.skin_gap(sk, skin, hands[guess[2]], grids)
		if gap < float(nearest[0]):
			nearest[0] = gap
			nearest[1] = "%s hand in %s" % [["left", "right"][guess[2]], kept[guess[1]][2]]
	for what: String in per_move:
		print("smooth %s: %.1f" % [what, per_move[what]])
	print("smooth: upper %.1f (%s), legs %.1f (%s), kick %.1f (%s), hands %.3f m (%s)" % [worst["upper"][0],
		worst["upper"][1], worst["legs"][0], worst["legs"][1], worst["kick"][0], worst["kick"][1], nearest[0], nearest[1]])
	check(float(worst["upper"][0]) < SMOOTH_TURN, "in play no arm, hand, finger or head bone turns too fast (worst %s, %.1f degrees in a 30th of a second)"
		% [worst["upper"][1], worst["upper"][0]])
	check(float(worst["legs"][0]) < SMOOTH_LEG_TURN, "in play no leg bone turns too fast (worst %s, %.1f degrees in a 30th of a second)"
		% [worst["legs"][1], worst["legs"][0]])
	check(float(worst["kick"][0]) < SMOOTH_KICK, "in play no bone changes its turning speed suddenly (worst %s, %.1f degrees per 30th)"
		% [worst["kick"][1], worst["kick"][0]])
	for what: String in SMOOTH_BY_MOVE:
		check(per_move.has(what), "in play the %s were measured" % what)
		check(per_move.get(what, 0.0) < SMOOTH_BY_MOVE[what], "in play the %s reading stays under its limit (%.1f, limit %.1f)"
			% [what, per_move.get(what, 0.0), SMOOTH_BY_MOVE[what]])
	# The arms swing close past the joggers in every move (1 to 3 cm), so a gap is always measured.
	check(float(nearest[0]) < INF, "in play a hand comes near the body at some point (the check measured a gap)")
	check(float(nearest[0]) > BODY_CLEAR, "in play the hands stay clear of the body (closest the %s, %.3f m)"
		% [nearest[1], nearest[0]])


## Plays PLAY from standing at the start, calling `watch` with the step's number on the drawn frame
## after every physics step (the lean, the look and the moves' phases move on with it).
func play_moves(watch: Callable) -> void:
	await place(TownLayout.START)
	await steps(30)
	var step: int = 0
	var fresh: bool = true
	var last: int = Engine.get_physics_frames()
	for leg: Array in PLAY:
		if leg.size() > 3:
			var waited: int = 0
			var hurried: bool = false
			while tamer().move() != Tamer.IDLE_LOOK and waited < LOOK_WAIT:
				# Standing, the look round is brought to a second away rather than waited for (6 to
				# 10 s): it plays as ever, the check only spends less time standing.
				if not hurried and tamer().move() == Tamer.IDLE:
					# Tamer's own look timer: renamed, the hurry would silently do nothing.
					var timer_kept: bool = tamer().get("_idle_for") is float and tamer().get("_next_look") is float
					check(timer_kept, "the tamer still keeps its look timer in _idle_for and _next_look")
					if not timer_kept:
						break
					tamer().set("_idle_for", maxf(float(tamer().get("_idle_for")), float(tamer().get("_next_look")) - 1.0))
					hurried = true
				await steps(1)
				waited += 1
			check(tamer().move() == Tamer.IDLE_LOOK, "the play's look round comes (after %d steps)" % waited)
			await steps(int(leg[3]))
			# Still looking round: else the leg would quietly set off from plain standing.
			check(tamer().move() == Tamer.IDLE_LOOK, "the play's look round lasts %d steps in" % int(leg[3]))
			fresh = true
		for code: Key in leg[0]:
			await send(key(code, true))
		for code: Key in leg[1]:
			await send(key(code, false))
		# The leg lasts its physics steps, however many drawn frames that takes: a slow check (the
		# hands' skin) lets several steps pass a frame, and counting frames would play it further.
		var leg_from: int = Engine.get_physics_frames()
		while Engine.get_physics_frames() - leg_from < int(leg[2]):
			await physics_frame
			await process_frame
			# 0 on the first frame after an unwatched wait, else the physics steps since the last one.
			var now: int = Engine.get_physics_frames()
			watch.call(step, 0 if fresh else maxi(now - last, 1))
			fresh = false
			last = now
			step += 1


## Each of `bones`' turn against the skeleton now.
func smooth_turns(sk: Skeleton3D, bones: Array[String]) -> Dictionary[String, Quaternion]:
	var out: Dictionary[String, Quaternion] = {}
	for bone: String in bones:
		out[bone] = sk.get_bone_global_pose(sk.find_bone(bone)).basis.get_rotation_quaternion()
	return out
