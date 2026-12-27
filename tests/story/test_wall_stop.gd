extends GameTest
## Running at full speed into the river's edge 39 m north of the start stops the tamer dead on the
## bank, where the ground falls away under its feet: it stands lower there, the hips dropped and the
## knees bent to reach the ground. Running in, standing there a whole idle cycle (breathing and
## swaying, and looking round), then turning round on the spot and walking off, each hand's skin
## stays BODY_CLEAR from the body's (the hips, spine, chest and thighs), checked every drawn frame
## (every second one standing still, in idle or the look round: a gap there changes by well under a
## millimetre a frame, and the check stays inside check.sh's two minutes) and on its own for the
## frames standing low on the bank, and HAND_CLEAR from the head's and hair's (the right hand comes up to
## shade the eyes in the look round: the arms swing out as the hips drop, and must not swing a raised hand into
## the head). The bank is where it matters: the bent thighs come up towards the hanging hands there.

## The same clearance as test_moves.gd's BODY_CLEAR (metres).
const BODY_CLEAR: float = 0.0095
const BODY_BONES: Array[String] = ["hips", "spine", "chest", "thigh.L", "thigh.R"]
const HEAD_BONES: Array[String] = ["neck", "head", "hair_back.R", "hair_back", "hair_back.L", "hair_nape.R", "hair_nape", "hair_nape.L", "hair_side.R", "hair_side.L",
	"hair_fringe.R", "hair_fringe.L"]
## The same clearance as test_moves.gd's HAND_CLEAR, for the raised hand and the head (metres).
const HAND_CLEAR: float = 0.015
## Where the edge stops it running north from the start (the z of its middle) and how far before
## that the run sets off (far enough to reach full speed).
const EDGE_Z: float = -34.4
const RUN_UP: float = 9.0
## The bank: at the edge the tamer stands at least this far (m) below the start's ground.
const BANK_DROP: float = 0.1
## Physics steps it may take to run up to the edge.
const RUN_LIMIT: int = 400
## Below this ground speed (m/s), after running, it counts as stopped by the edge.
const STOPPED: float = 0.5
## Physics steps: holding on against the edge after the stop, then standing (long enough for a
## whole look round, shading the eyes too, LOOK_FRAMES of it).
const HOLD_ON: int = 60
const STAND: int = 1100
const LOOK_FRAMES: int = 400
## Physics steps turning round and walking back off the bank.
const WALK_OFF: int = 90

var router: GameRouter


func run() -> void:
	router = GameRouter.of(root)
	await router.go("story")
	await wait_frames(5)
	check(screen() != null, "Story Mode opens its own screen (got %s)" % current_scene)
	if screen() == null:
		return
	await hands_clear_on_the_bank()


func screen() -> StoryScreen:
	return current_scene as StoryScreen


func tamer() -> Tamer:
	return screen().tamer()


func key(code: Key, pressed: bool) -> InputEventKey:
	var k := InputEventKey.new()
	k.physical_keycode = code
	k.keycode = code
	k.pressed = pressed
	return k


## Keeps the pose of every drawn frame over `count` physics steps (with the move), into `kept`.
func keep_frames(sk: Skeleton3D, kept: Array[Array], count: int) -> void:
	var from: int = Engine.get_physics_frames()
	while Engine.get_physics_frames() - from < count:
		await physics_frame
		await process_frame
		kept.append([SkinKit.keep_pose(sk), tamer().move(), tamer().global_position.y])


func hands_clear_on_the_bank() -> void:
	tamer().place_at(Vector3(TownLayout.START.x, 0.0, EDGE_Z + RUN_UP))
	screen().camera().snap()
	for i: int in 30:
		await physics_frame
	var sk: Skeleton3D = tamer().look().find_child("Skeleton3D", true, false) as Skeleton3D
	var kept: Array[Array] = []
	var fastest: float = 0.0
	var stopped: bool = false
	var from: int = Engine.get_physics_frames()
	await send(key(KEY_W, true))
	while Engine.get_physics_frames() - from < RUN_LIMIT and not stopped:
		await physics_frame
		await process_frame
		kept.append([SkinKit.keep_pose(sk), tamer().move(), tamer().global_position.y])
		fastest = maxf(fastest, tamer().ground_speed())
		stopped = fastest > Tamer.SPEED - 0.5 and tamer().ground_speed() < STOPPED
	check(stopped, "running north it is stopped by the river's edge (fastest %.1f m/s, at %s)"
		% [fastest, tamer().global_position])
	check(absf(tamer().global_position.z - EDGE_Z) < 0.5 and tamer().global_position.y < -BANK_DROP,
		"it stops on the bank at the river's edge, standing low (at %s)" % tamer().global_position)
	await keep_frames(sk, kept, HOLD_ON)
	await send(key(KEY_W, false))
	await keep_frames(sk, kept, STAND)
	var looked: int = 0
	for frame: Array in kept:
		looked += 1 if frame[1] == Tamer.IDLE_LOOK else 0
	check(looked >= LOOK_FRAMES, "standing on the bank it looks round, shading its eyes (%d frames)" % looked)
	await send(key(KEY_S, true))
	await keep_frames(sk, kept, WALK_OFF)
	await send(key(KEY_S, false))
	var turned: bool = false
	for frame: Array in kept:
		turned = turned or frame[1] == Tamer.TURN
	check(turned, "it turns round on the spot on the bank")
	# Each kept pose measured: a few of each hand's points first, in full only when they could come
	# nearer than the nearest yet (as test_moves.gd's moves_are_smooth_in_play).
	var body: MeshInstance3D = SkinKit.skinned_body(sk)
	var skin: Skin = body.skin
	var hands: Array = [SkinKit.skin_points(sk, body, ["hand.L", "fingers.L", "thumb.L"]),
		SkinKit.skin_points(sk, body, ["hand.R", "fingers.R", "thumb.R"])]
	var grids: Dictionary[int, Dictionary] = SkinKit.skin_grids(sk, body, BODY_BONES)
	var few: Array = [SkinKit.thin_points(hands[0]), SkinKit.thin_points(hands[1])]
	var spare: float = maxf(SkinKit.thin_spare(hands[0], few[0]), SkinKit.thin_spare(hands[1], few[1]))
	var nearest: Array = [INF, ""]
	var on_bank: Array = [INF, ""]
	for i: int in kept.size():
		if standing_and_odd(kept, i):
			continue
		SkinKit.restore(sk, kept[i][0])
		for side: int in 2:
			var low: bool = float(kept[i][2]) < -BANK_DROP
			var rough: float = minf(SkinKit.skin_gap(sk, skin, few[side], grids), SkinKit.CELL)
			if rough - spare >= float(nearest[0]) and (not low or rough - spare >= float(on_bank[0])):
				continue
			var gap: float = SkinKit.skin_gap(sk, skin, hands[side], grids)
			var at: String = "%s hand in %s, frame %d of %d" % [["left", "right"][side], kept[i][1], i, kept.size()]
			if gap < float(nearest[0]):
				nearest = [gap, at]
			if low and gap < float(on_bank[0]):
				on_bank = [gap, at]
	# The head, every frame of the look round (a hand far from it reads INF: no skin point near).
	var head: Dictionary[int, Dictionary] = SkinKit.skin_grids(sk, body, HEAD_BONES)
	var near_head: Array = [INF, ""]
	for i: int in kept.size():
		if kept[i][1] != Tamer.IDLE_LOOK or standing_and_odd(kept, i):
			continue
		SkinKit.restore(sk, kept[i][0])
		for side: int in 2:
			var gap: float = SkinKit.skin_gap(sk, skin, hands[side], head)
			if gap < float(near_head[0]):
				near_head = [gap, "%s hand, frame %d" % [["left", "right"][side], i]]
	check(float(near_head[0]) < INF, "a hand comes near the head in the look round (the check measured a gap)")
	print("wall stop: closest to the head %.4f m (%s)" % [near_head[0], near_head[1]])
	check(float(near_head[0]) > HAND_CLEAR, "on the bank a raised hand stays clear of the head and hair (closest the %s, %.4f m)"
		% [near_head[1], near_head[0]])
	print("wall stop: closest %.4f m (%s); standing low on the bank %.4f m (%s)" % [nearest[0], nearest[1], on_bank[0], on_bank[1]])
	check(float(nearest[0]) < INF, "a hand comes near the body at some point (the check measured a gap)")
	check(float(nearest[0]) > BODY_CLEAR, "running in, standing and walking off, the hands stay clear of the body (closest the %s, %.4f m)"
		% [nearest[1], nearest[0]])
	check(float(on_bank[0]) < INF and float(on_bank[0]) > BODY_CLEAR,
		"standing low on the bank the hands stay clear of the body (closest the %s, %.4f m)" % [on_bank[1], on_bank[0]])


## True for every second frame standing still (idle or the look round), which the measuring skips.
func standing_and_odd(kept: Array[Array], i: int) -> bool:
	return i % 2 == 1 and (kept[i][1] == Tamer.IDLE or kept[i][1] == Tamer.IDLE_LOOK)
