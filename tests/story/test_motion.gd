extends WildTestKit
## The tamer moves like a kid, not a toy:
## - its body is one skinned mesh that bends at the knees, elbows, hips, shoulders and spine;
## - every looping move ends where it starts;
## - the hips rise, fall and sway through a walk, the head hardly bobs, the body leans further
##   forward at a run than at a walk and into a turn;
## - no bone jumps when the input changes fast (taps, letting go, reversing, walk-run-walk, getting
##   on and off the bike, compared with a steady run);
## - the start move keeps the planted foot still, the feet stay put on a slope in the wild area;
## - a reverse at a run plants and brakes before it turns;
## - a foot tilts to the ground at most Tamer.FOOT_MAX_TILT degrees, and a foot stepping onto
##   something higher eases all the way up (no last snap);
## - footstep is sent as each foot lands, landed after getting off the bike;
## - at full speed the bike gets round the town's main corner without touching a lamp.

## The model's triangle budget: the hero character's in docs/art-style.md (smooth, subdivided body).
const MAX_TRIANGLES: int = 20000
## Pairs of bones that must share skin somewhere (a vertex with at least MIN_SHARE of each).
const BENDS: Array[Array] = [
	["thigh.L", "shin.L"], ["thigh.R", "shin.R"], ["upper_arm.L", "forearm.L"], ["upper_arm.R", "forearm.R"],
	["hips", "thigh.L"], ["hips", "thigh.R"], ["chest", "upper_arm.L"], ["chest", "upper_arm.R"],
	["hips", "spine"], ["spine", "chest"],
]
const MIN_SHARE: float = 0.2
## A snap is a bone suddenly changing how it moves: its speed between two drawn frames differing
## from its speed between the two frames before (see worst_bone_move). No bone may do that more
## than SNAP_LIMIT (metres in one frame, at about 60 frames a second). Measured:
## a pose swapped without a blend 0.23-0.89 (the run share jumping when the start hands over:
## 0.18-0.29), getting on and off the bike 0.03-0.05. The moves are motion capture: the steady
## run's own foot strike reads 0.10-0.12, the start handing over to the run and the stop's first
## steps up to 0.15 on a slow (20 ms) frame, where a smooth change reads high. The limit sits
## between those and the smallest swap. (A fast but smooth move, like the walk's legs while the
## run blends in, is no snap.) The limit is fixed: the steady run is measured and printed beside
## it, but varies too much from run to run to scale the limit by.
const SNAP_LIMIT: float = 0.17
## Physics steps sampled for getting on or off the bike: all of Tamer.MOUNT_TIME and the fade after.
const MOUNT_STEPS: int = 60
## Physics steps the steady run is sampled over: several strides.
const STEADY_STEPS: int = 150
## A walking hip rises and falls at least HIP_RISE and sways at least HIP_SWAY (metres).
const HIP_RISE: float = 0.01
const HIP_SWAY: float = 0.015
## Drawn frames of straight running the lean-into-a-turn check compares with: more than one run
## cycle (about 31 frames at 60 a second), so every point of the stride is seen.
const STRAIGHT_STEPS: int = 40
## The head bobs less than this (metres, top to bottom) at a walk and at a run: no hop like a toy.
## The moves are motion capture: at the kid's size the captured walk bobs the head about
## 5.7 cm and the run about 8 cm, and the walk gets a light push (build_tamer.py WALK_BOUNCE), so
## these sit just above that.
const WALK_HEAD_BOB: float = 0.07
const RUN_HEAD_BOB: float = 0.09
## Planted sole travel as a share of the body's travel (test_tamer.gd's limit).
const MAX_FOOT_SLIDE: float = 0.12
## The block a_step_eases_in_to_the_end puts under a foot (metres; in one frame, faster than Tamer.FOOT_JUMP_SPEED).
const STEP_UP: float = 0.1

var steps_heard: Array[Array] = []
var landings: int = 0
var clock: FrameClock
## The worst snap since worst_seen was last set to 0, and which bone and when (for messages).
var worst_seen: float = 0.0
var worst_where: String = ""
## Which leg of a worst_in script is being sampled ("" outside one), for worst_where.
var leg_name: String = ""


## Adds up the frame time every drawn frame gives its nodes (what the moves advance by).
class FrameClock extends Node:
	var total: float = 0.0

	func _process(delta: float) -> void:
		total += delta


func run() -> void:
	# Checks the distances and shadows as the places are built: the low camera changes them while it is on.
	FollowCamera.opens_with = FollowCamera.HIGH
	if not await open_story():
		return
	StoryControls.ensure_actions()
	clock = FrameClock.new()
	root.add_child(clock)
	tamer().footstep.connect(func(foot: int, at: Vector3) -> void: steps_heard.append([foot, at]))
	tamer().landed.connect(func() -> void: landings += 1)
	model_is_one_bending_skin()
	looping_moves_close()
	await hips_rise_and_sway_head_steady()
	await leans_more_at_a_run_and_into_turns()
	await no_bone_snaps()
	await start_keeps_the_planted_foot()
	await footsteps_and_landing()
	await reverse_at_a_run_plants_first()
	await feet_stay_put_on_a_slope()
	foot_tilt_is_limited()
	await a_step_eases_in_to_the_end()
	await ground_is_followed_by_speed_not_frames()
	await bike_gets_round_the_corner()
	await bones_keep_their_size()


func skeleton() -> Skeleton3D:
	return tamer().look().find_child("Skeleton3D", true, false) as Skeleton3D


func player() -> AnimationPlayer:
	return tamer().look().get_node("Model/AnimationPlayer") as AnimationPlayer


## Where a bone is in the skeleton's own space (the body's frame: it faces -z, right is +x).
func bone_local(bone: String) -> Vector3:
	return skeleton().get_bone_global_pose(skeleton().find_bone(bone)).origin


func in_town(at: Vector3 = TownLayout.START) -> void:
	tamer().place_at(at)
	screen().camera().snap()
	await steps(4)


func hold(actions: Array[StringName]) -> void:
	for action: StringName in actions:
		Input.action_press(action)


func release_all() -> void:
	for action: StringName in [StoryControls.UP, StoryControls.DOWN, StoryControls.LEFT, StoryControls.RIGHT,
			StoryControls.WALK_SLOW]:
		Input.action_release(action)


func tap_ride() -> void:
	var press := InputEventAction.new()
	press.action = StoryControls.RIDE
	press.pressed = true
	await send(press)
	var lift := InputEventAction.new()
	lift.action = StoryControls.RIDE
	await send(lift)


## Taps the bike button without waiting a frame: the tamer reacts on its next physics step.
func press_ride_now() -> void:
	var press := InputEventAction.new()
	press.action = StoryControls.RIDE
	press.pressed = true
	Input.parse_input_event(press)
	Input.flush_buffered_events()
	var lift := InputEventAction.new()
	lift.action = StoryControls.RIDE
	Input.parse_input_event(lift)
	Input.flush_buffered_events()


## The tamer model's import settings (they make its levels of detail).
const TAMER_IMPORT: String = "res://assets/story/tamer/tamer.glb.import"


func model_is_one_bending_skin() -> void:
	# Besides the body, one shadow-only copy of it draws the shadow at a lighter level of detail
	# (Tamer.SHADOW_LOD_BIAS); the body itself casts none.
	var meshes: Array[Node] = []
	var shadows: Array[Node] = []
	for node: Node in skeleton().find_children("*", "MeshInstance3D", true, false):
		var only_shadow: bool = (node as MeshInstance3D).cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		(shadows if only_shadow else meshes).append(node)
	check(meshes.size() == 1, "the tamer is one mesh (%d)" % meshes.size())
	if meshes.is_empty():
		return
	var body: MeshInstance3D = meshes[0]
	check(shadows.size() == 1 and (shadows[0] as MeshInstance3D).mesh == body.mesh
		and (shadows[0] as MeshInstance3D).lod_bias < 1.0 and body.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF,
		"its shadow comes from one shadow-only copy of the body, at a lighter level of detail (%d copies)" % shadows.size())
	# The lighter level of detail exists only when the import makes them (else the shadow copy
	# draws all the triangles again and Story Mode's busiest frame goes over budget).
	var import: ConfigFile = ConfigFile.new()
	check(import.load(TAMER_IMPORT) == OK and import.get_value("params", "meshes/generate_lods", false) == true,
		"the tamer's import makes levels of detail for the shadow copy (%s)" % TAMER_IMPORT)
	check(body.skin != null, "the mesh has one skin")
	var triangles: int = 0
	var shared: Dictionary[String, bool] = {}
	for surface: int in body.mesh.get_surface_count():
		var arrays: Array = body.mesh.surface_get_arrays(surface)
		triangles += (arrays[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
		var bones: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
		var weights: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
		var per: int = bones.size() / (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
		for v: int in range(0, bones.size(), per):
			var names: Dictionary[String, float] = {}
			for k: int in per:
				if weights[v + k] >= MIN_SHARE:
					names[bind_name(body.skin, bones[v + k])] = weights[v + k]
			for pair: Array in BENDS:
				if names.has(pair[0]) and names.has(pair[1]):
					shared["%s+%s" % pair] = true
	check(triangles < MAX_TRIANGLES, "the tamer has %d triangles (budget %d)" % [triangles, MAX_TRIANGLES])
	for pair: Array in BENDS:
		check(shared.has("%s+%s" % pair), "the skin bends between %s and %s" % pair)


func bind_name(skin: Skin, bind: int) -> String:
	var name: String = skin.get_bind_name(bind)
	return name if name != "" else skeleton().get_bone_name(skin.get_bind_bone(bind))


## Every looping move's first key equals its last (so the loop has no jump), and the model has
## the moves the tamer uses on foot and on the bike.
func looping_moves_close() -> void:
	for move: StringName in [Tamer.IDLE, Tamer.IDLE_LOOK, Tamer.WALK, Tamer.RUN, Tamer.START, Tamer.STOP, Tamer.TURN, &"turn_right",
			Tamer.RIDE, Tamer.RIDE_IDLE, Tamer.MOUNT]:
		check(player().has_animation(move), "the model has the move %s" % move)
	for move: StringName in [Tamer.IDLE, Tamer.WALK, Tamer.RUN, Tamer.RIDE, Tamer.RIDE_IDLE]:
		var clip: Animation = player().get_animation(move)
		var worst: float = 0.0
		for track: int in clip.get_track_count():
			var last: int = clip.track_get_key_count(track) - 1
			var first_key: Variant = clip.track_get_key_value(track, 0)
			var last_key: Variant = clip.track_get_key_value(track, last)
			if first_key is Quaternion:
				worst = maxf(worst, 1.0 - absf((first_key as Quaternion).dot(last_key as Quaternion)))
			elif first_key is Vector3:
				worst = maxf(worst, (first_key as Vector3).distance_to(last_key as Vector3))
		check(worst < 1e-4, "%s ends where it starts (off by %.6f)" % [move, worst])


## Samples `bones` (skeleton space) on `count` drawn frames.
func sample(bones: Array[String], count: int) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for i: int in count:
		await physics_frame
		await process_frame
		var frame: Dictionary = {}
		for bone: String in bones:
			frame[bone] = bone_local(bone)
		frame["phase"] = tamer().gait_phase()
		out.append(frame)
	return out


func spread(frames: Array[Dictionary], bone: String, axis: int) -> float:
	var low: float = INF
	var high: float = -INF
	for f: Dictionary in frames:
		var v: float = (f[bone] as Vector3)[axis]
		low = minf(low, v)
		high = maxf(high, v)
	return high - low


func hips_rise_and_sway_head_steady() -> void:
	await in_town()
	hold([StoryControls.WALK_SLOW, StoryControls.UP])
	await steps(40)
	check(tamer().move() == Tamer.WALK, "walking for the hip check (plays %s)" % tamer().move())
	var walk: Array[Dictionary] = await sample(["hips", "head"], 40)
	Input.action_release(StoryControls.WALK_SLOW)
	await steps(40)
	var run: Array[Dictionary] = await sample(["hips", "head"], 30)
	release_all()
	await steps(50)
	var rise: float = spread(walk, "hips", Vector3.AXIS_Y)
	var sway: float = spread(walk, "hips", Vector3.AXIS_X)
	check(rise > HIP_RISE, "walking, the hips rise and fall (%.3f m)" % rise)
	check(sway > HIP_SWAY and sway < 0.08, "walking, the hips sway side to side (%.3f m)" % sway)
	var walk_bob: float = spread(walk, "head", Vector3.AXIS_Y)
	var run_bob: float = spread(run, "head", Vector3.AXIS_Y)
	check(walk_bob < WALK_HEAD_BOB, "walking, the head hardly bobs (%.3f m)" % walk_bob)
	check(run_bob < RUN_HEAD_BOB, "running, the head hardly bobs (%.3f m)" % run_bob)


## How far the head is ahead of (forward) and to the right of the hips, averaged over `count` frames.
func head_from_hips(count: int) -> Vector2:
	var sum: Vector2 = Vector2.ZERO
	for f: Dictionary in await sample(["hips", "head"], count):
		var d: Vector3 = (f["head"] as Vector3) - (f["hips"] as Vector3)
		sum += Vector2(-d.z, d.x)
	return sum / count


## Over `count` drawn frames, the gait's phase (x) and how far the head is to the right of the hips (y).
func head_side_by_phase(count: int) -> Array[Vector2]:
	var out: Array[Vector2] = []
	for f: Dictionary in await sample(["hips", "head"], count):
		out.append(Vector2(f["phase"], ((f["head"] as Vector3) - (f["hips"] as Vector3)).x))
	return out


## The head's side offset in `samples` (head_side_by_phase) at the phase nearest `phase`.
func side_at_phase(samples: Array[Vector2], phase: float) -> float:
	var best: Vector2 = samples[0]
	for s: Vector2 in samples:
		if absf(angle_difference(TAU * s.x, TAU * phase)) < absf(angle_difference(TAU * best.x, TAU * phase)):
			best = s
	return best.y


func leans_more_at_a_run_and_into_turns() -> void:
	await in_town()
	hold([StoryControls.WALK_SLOW, StoryControls.UP])
	await steps(40)
	var walk: Vector2 = await head_from_hips(33)
	Input.action_release(StoryControls.WALK_SLOW)
	await steps(40)
	var run: Vector2 = await head_from_hips(30)
	release_all()
	await steps(50)
	check(run.x > walk.x + 0.03, "the body leans further forward at a run (head %.3f m ahead) than at a walk (%.3f m)" % [run.x, walk.x])
	# Running west in the open ground south of the start, then bearing right (north) and left (south).
	for case: Array in [[StoryControls.UP, 1.0, "right"], [StoryControls.DOWN, -1.0, "left"]]:
		await in_town(TownLayout.START + Vector3(4.0, 0.0, 9.0))
		hold([StoryControls.LEFT])
		await steps(30)
		# The run sways the head from side to side with each step (captured moves): each frame of the
		# turn is compared with the straight run at the same point of its stride.
		var straight: Array[Vector2] = await head_side_by_phase(STRAIGHT_STEPS)
		hold([case[0]])
		var most: float = 0.0
		var lean: float = 0.0
		for i: int in 12:
			var now: Vector2 = (await head_side_by_phase(1))[0]
			most = maxf(most, (now.y - side_at_phase(straight, now.x)) * float(case[1]))
			lean = maxf(lean, tamer().body_lean().y * float(case[1]))
		release_all()
		await steps(40)
		check(lean > 2.0, "bearing %s the body leans into the turn (%.1f degrees)" % [case[2], lean])
		check(most > 0.02, "bearing %s the head goes to the inside of the turn (%.3f m)" % [case[2], most])


## The biggest snap of any bone against the body over `count` physics steps (sampled on the drawn
## frame after each): how much its speed changed from one sample to the next, times that frame's
## own time. Only a pose swapped in one frame reads the same (the metres it jumped) at 30, 60 or
## 120 frames a second; a smooth change of speed reads as acceleration x frame time squared, so it
## grows on slow frames: SNAP_LIMIT is set for frames near 60 a second (the snap lines print the
## frame time of the worst sample). The moves advance by each drawn frame's time, so speeds (move
## divided by the frame time that passed between samples, added up by FrameClock) keep an uneven
## frame on a busy computer from looking like a snap; a pose swapped in one frame is still a spike.
## The worst bone and when are kept in worst_where for the failure message.
func worst_bone_move(count: int) -> float:
	var sk: Skeleton3D = skeleton()
	var before: PackedVector3Array = PackedVector3Array()
	var speeds: PackedVector3Array = PackedVector3Array()
	for b: int in sk.get_bone_count():
		before.append(sk.get_bone_global_pose(b).origin)
		speeds.append(Vector3.ZERO)
	var worst: float = 0.0
	var sampled: float = clock.total
	for i: int in count:
		await physics_frame
		await process_frame
		# process_frame comes before the frame's _process calls: the pose and clock.total both
		# stand at the end of the last frame.
		var took: float = clock.total - sampled
		sampled = clock.total
		if took <= 0.0:
			continue
		for b: int in sk.get_bone_count():
			var now: Vector3 = sk.get_bone_global_pose(b).origin
			var speed: Vector3 = (now - before[b]) / took
			if i > 0:
				var change: float = speed.distance_to(speeds[b]) * took
				worst = maxf(worst, change)
				if change > worst_seen:
					worst_seen = change
					worst_where = "%s at %ssample %d in %s, %.1f ms" % [sk.get_bone_name(b), leg_name, i, tamer().move(), took * 1000.0]
			speeds[b] = speed
			before[b] = now
	return worst


## Runs `script` ([actions held, physics steps] legs; "ride" taps the bike button) from standing in
## town, measuring the worst bone move.
func worst_in(script: Array) -> float:
	await in_town()
	await steps(20)
	var worst: float = 0.0
	worst_seen = 0.0
	var riding: bool = false
	for n: int in script.size():
		var leg: Array = script[n]
		leg_name = "leg %d " % (n + 1)
		release_all()
		var ride: bool = leg[0] is String and leg[0] == "ride"
		if ride:
			# Pressed with no frame in between, so the sampling below sees the very first frame
			# of getting on or off (tap_ride waits two frames).
			press_ride_now()
			riding = not riding
		else:
			hold(leg[0] as Array[StringName])
		worst = maxf(worst, await worst_bone_move(int(leg[1])))
		if ride:
			# A refused press would measure a tamer standing still: the leg must really get on or off.
			check(tamer().is_riding() == riding, "%sgot %s the bike" % [leg_name, "on" if riding else "off"])
	leg_name = ""
	release_all()
	await steps(60)
	return worst


func no_bone_snaps() -> void:
	await in_town()
	hold([StoryControls.UP])
	await steps(40)
	var from: Vector3 = tamer().global_position
	var steady: float = await worst_bone_move(STEADY_STEPS)
	var ran: float = (tamer().global_position - from).length()
	var expected: float = Tamer.SPEED * STEADY_STEPS / float(Engine.physics_ticks_per_second)
	check(ran > expected * 0.9, "the steady run is a clear full-speed run (%.1f m of %.1f m)" % [ran, expected])
	release_all()
	await steps(60)
	var limit: float = SNAP_LIMIT
	var mount_steps: float = Tamer.MOUNT_TIME * Engine.physics_ticks_per_second
	check(MOUNT_STEPS > mount_steps, "a bike leg (%d steps) covers all of getting on or off (%.0f)" % [MOUNT_STEPS, mount_steps])
	check(steady < limit, "a steady run is no snap (%.3f m)" % steady)
	var up: Array[StringName] = [StoryControls.UP]
	var down: Array[StringName] = [StoryControls.DOWN]
	var slow_up: Array[StringName] = [StoryControls.WALK_SLOW, StoryControls.UP]
	var none: Array[StringName] = []
	var cases: Dictionary[String, Array] = {
		"a tap": [[up, 4], [none, 50]],
		"quick taps": [[up, 6], [none, 6], [up, 6], [none, 6], [up, 6], [none, 50]],
		"letting go at a run": [[up, 40], [none, 60]],
		"reversing at a run": [[up, 40], [down, 70], [none, 50]],
		"reversing at a walk": [[slow_up, 30], [[StoryControls.WALK_SLOW, StoryControls.DOWN] as Array[StringName], 50], [none, 40]],
		"walk, run, walk": [[slow_up, 30], [up, 40], [slow_up, 40], [none, 50]],
		# Each covers the whole of getting on and of getting off (MOUNT_TIME), the second after
		# riding off and braking to a stop (getting off waits for that).
		"getting on and straight off": [["ride", MOUNT_STEPS], ["ride", MOUNT_STEPS]],
		"riding, braking, getting off": [["ride", MOUNT_STEPS], [up, 60], [none, 150], ["ride", MOUNT_STEPS]],
	}
	for what: String in cases:
		var worst: float = await worst_in(cases[what])
		print("snap %s: %.3f (limit %.3f; %s)" % [what, worst, limit, worst_where])
		check(worst < limit, "%s: no bone snaps (biggest change %.3f m, %s; limit %.3f, a steady run's %.3f)" % [what, worst, worst_where, limit, steady])


## From standing, the start move's planted (left) foot stays where it is while the body steps off.
func start_keeps_the_planted_foot() -> void:
	await in_town()
	hold([StoryControls.WALK_SLOW, StoryControls.UP])
	var soles: Array = []
	var saw_start: bool = false
	for i: int in 30:
		await physics_frame
		await process_frame
		if tamer().move() != Tamer.START:
			if saw_start:
				break
			continue
		saw_start = true
		var points: Array[Vector3] = FootKit.sole(skeleton(), "foot.L")
		soles.append([points[0], points[1], tamer().look().global_position, 0.0, 0.0])
	release_all()
	await steps(50)
	check(saw_start, "starting from standing plays the start move")
	var slid: Vector2 = FootKit.slide(soles)
	check(slid.y > 0.15, "the body stepped off over the planted foot (%.2f m)" % slid.y)
	check(slid.x < slid.y * MAX_FOOT_SLIDE, "the planted foot stays put (slid %.3f m while the body went %.2f m)" % [slid.x, slid.y])


func footsteps_and_landing() -> void:
	await in_town()
	hold([StoryControls.WALK_SLOW, StoryControls.UP])
	await steps(30)
	steps_heard.clear()
	await steps(60)
	release_all()
	await steps(40)
	# About 2 m/s for a second: a cycle (two steps) per 1.1 m.
	check(steps_heard.size() >= 3 and steps_heard.size() <= 5, "walking a second sends a footstep per step (%d)" % steps_heard.size())
	var alternate: bool = true
	var on_ground: bool = true
	for i: int in steps_heard.size():
		var at: Vector3 = steps_heard[i][1]
		on_ground = on_ground and absf(at.y) < 0.03
		if i > 0:
			alternate = alternate and int(steps_heard[i][0]) != int(steps_heard[i - 1][0])
	check(alternate, "the footsteps go left, right, left")
	check(on_ground, "each footstep is on the ground")
	steps_heard.clear()
	await steps(60)
	check(steps_heard.is_empty(), "standing sends no footsteps (%d)" % steps_heard.size())
	# Half round on the spot is three steps: the inside foot, the outside one, the inside one.
	for way: float in [1.0, -1.0]:
		steps_heard.clear()
		var yaw: float = tamer().rotation.y + way * (PI - 0.2)
		tamer().turn_to(tamer().global_position + Vector3(-sin(yaw), 0.0, -cos(yaw)))
		await steps(60)
		var inside: int = Tamer.LEFT if way > 0.0 else Tamer.RIGHT
		var feet: Array = steps_heard.map(func(heard: Array) -> int: return heard[0])
		check(feet == [inside, Tamer.LEFT + Tamer.RIGHT - inside, inside], "turning on the spot sends a footstep as each foot lands (%s)" % [feet])
	await in_town(TownLayout.START + Vector3(0.0, 0.0, 6.0))
	var before: int = landings
	await tap_ride()
	await steps(ceili(Tamer.MOUNT_TIME * 60.0) + 5)
	await tap_ride()
	await steps(ceili(Tamer.MOUNT_TIME * 60.0) + 25)
	check(not tamer().is_riding() and landings == before + 1, "getting off the bike sends landed once (%d)" % (landings - before))


## Running north and pushing south: first the stop move (planting, still facing north, slowing),
## then the turn, then off south.
func reverse_at_a_run_plants_first() -> void:
	await in_town()
	hold([StoryControls.UP])
	await steps(40)
	release_all()
	hold([StoryControls.DOWN])
	await steps(1)
	check(tamer().move() == Tamer.STOP, "reversing at a run plants first (plays %s)" % tamer().move())
	var facing_kept: bool = true
	var waited: int = 0
	while tamer().move() == Tamer.STOP and waited < 60:
		facing_kept = facing_kept and absf(angle_difference(tamer().rotation.y, 0.0)) < 0.05
		await steps(1)
		waited += 1
	check(facing_kept, "while planting it keeps facing the way it ran")
	check(waited >= 6, "the plant takes a moment (%d steps)" % waited)
	check(tamer().move() == Tamer.TURN, "then it turns round (plays %s)" % tamer().move())
	await steps(50)
	var front: Vector3 = -tamer().look().global_transform.basis.z
	check(front.dot(Vector3.BACK) > 0.95 and tamer().velocity.z > 1.0, "then it goes south (faces %s)" % front)
	release_all()
	await steps(60)


## The steepest straight stretch in the wild area the tamer can walk up (start, direction).
func steep_stretch() -> Array:
	var best: Array = []
	var steepest: float = 0.0
	for xi: int in range(-14, 15):
		for zi: int in range(-60, 0):
			var at := Vector2(xi, zi)
			var up := Vector2(WildLayout.height(at.x + 0.5, at.y) - WildLayout.height(at.x - 0.5, at.y),
				WildLayout.height(at.x, at.y + 0.5) - WildLayout.height(at.x, at.y - 0.5))
			if up.length() <= steepest:
				continue
			var clear: bool = true
			for k: int in 7:
				clear = clear and wild_walkable(at + up.normalized() * k)
			if clear:
				steepest = up.length()
				best = [at, up.normalized()]
	return best


func ground_under(at: Vector3) -> float:
	var query := PhysicsRayQueryParameters3D.create(at + Vector3.UP, at + Vector3.DOWN)
	query.exclude = [tamer().get_rid()]
	var hit: Dictionary = tamer().get_world_3d().direct_space_state.intersect_ray(query)
	return (hit.position as Vector3).y if not hit.is_empty() else -INF


## Walks and runs up the steepest stretch of the wild area: each sole stays put while it is on the
## ground under it, the legs reach for the slope, and no sole sinks into it.
func feet_stay_put_on_a_slope() -> void:
	var stretch: Array = steep_stretch()
	check(not stretch.is_empty(), "the wild area has a slope to walk up")
	if stretch.is_empty():
		return
	var from: Vector2 = stretch[0]
	var up: Vector2 = stretch[1]
	for running: bool in [false, true]:
		await place(from.x, from.y)
		if not running:
			Input.action_press(StoryControls.WALK_SLOW)
		push(up)
		await steps(25)
		var soles: Array[Array] = [[], []]
		var sunk: float = 0.0
		var reached: float = 0.0
		for n: int in 30:
			await physics_frame
			await process_frame
			for i: int in 2:
				var points: Array[Vector3] = FootKit.sole(skeleton(), ["foot.L", "foot.R"][i])
				var heel_ground: float = ground_under(points[0])
				var toe_ground: float = ground_under(points[1])
				soles[i].append([points[0], points[1], tamer().look().global_position, heel_ground, toe_ground])
				sunk = maxf(sunk, maxf(heel_ground - points[0].y, toe_ground - points[1].y))
			reached = maxf(reached, maxf(absf(tamer().foot_reach()[0]), absf(tamer().foot_reach()[1])))
		let_go()
		release_all()
		await steps(40)
		var gait: String = "running" if running else "walking"
		check(reached > 0.02, "%s up the slope the legs reach for the ground (%.3f m)" % [gait, reached])
		check(sunk < 0.03, "%s up the slope no sole sinks into the ground (%.3f m)" % [gait, sunk])
		for i: int in 2:
			var slid: Vector2 = FootKit.slide(soles[i])
			var side: String = ["left", "right"][i]
			check(slid.y > 0.2, "%s up the slope the body moved while the %s foot was down (%.2f m)" % [gait, side, slid.y])
			check(slid.x < slid.y * MAX_FOOT_SLIDE,
				"%s up the slope the %s foot stays put (slid %.3f m while the body went %.2f m)" % [gait, side, slid.x, slid.y])


func foot_tilt_is_limited() -> void:
	check(Tamer.foot_tilt(Vector3.UP).is_equal_approx(Vector3.UP), "flat ground keeps the foot flat")
	var gentle := Vector3(sin(deg_to_rad(20.0)), cos(deg_to_rad(20.0)), 0.0)
	check(Tamer.foot_tilt(gentle).is_equal_approx(gentle), "a 20 degree slope tilts the foot 20 degrees")
	for normal: Vector3 in [Vector3(0.0, 0.2, -1.0).normalized(), Vector3(1.0, 0.5, 1.0).normalized()]:
		var angle: float = rad_to_deg(Tamer.foot_tilt(normal).angle_to(Vector3.UP))
		check(absf(angle - Tamer.FOOT_MAX_TILT) < 0.1, "a steep face %s tilts the foot only %.0f degrees (%.1f)" % [normal, Tamer.FOOT_MAX_TILT, angle])
	for normal: Vector3 in [Vector3.RIGHT, Vector3.DOWN, Vector3(0.3, -0.9, 0.0).normalized()]:
		check(Tamer.foot_tilt(normal).is_equal_approx(Vector3.UP), "a side or underside %s leaves the foot flat" % normal)


## Standing, a block STEP_UP high appears under the left foot (on a layer only the feet's ground ray
## finds, so the body does not climb it). The drawn ground under that foot eases up and covers the
## last couple of centimetres over several frames too, not in one snap.
func a_step_eases_in_to_the_end() -> void:
	await in_town()
	await steps(30)
	var foot: Vector3 = tamer().foot_position(Tamer.LEFT)
	var block := StaticBody3D.new()
	block.collision_layer = 1 << 19
	block.collision_mask = 0
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(0.15, STEP_UP, 0.4)
	shape.shape = box
	block.add_child(shape)
	root.add_child(block)
	var floor_y: float = tamer().global_position.y
	block.global_position = Vector3(foot.x, floor_y + STEP_UP / 2.0, foot.z)
	var gaps: Array[float] = []
	for i: int in 40:
		await physics_frame
		await process_frame
		gaps.append(floor_y + STEP_UP - tamer()._foot_ground_drawn[Tamer.LEFT])
	block.queue_free()
	await steps(10)
	var last_bit: int = gaps.filter(func(gap: float) -> bool: return gap > 0.001 and gap < 0.03).size()
	check(gaps.min() < 0.002, "the left foot's ground rises onto the block (left %.3f m)" % gaps.min())
	check(last_bit >= 3, "the last 3 cm onto the block take several frames (%d), not one snap" % last_bit)


## Whether the ground under a foot is rolling (followed at once) or a step (eased) goes by how fast
## it rises, not by how far in one frame: the same 6.7 cm is rolling ground in a 30th of a second
## (2 m/s) and a step in a 120th (8 m/s). On the bike the feet follow the move exactly (no reach),
## even if the drawn ground was off.
func ground_is_followed_by_speed_not_frames() -> void:
	await in_town()
	await steps(10)
	var t: Tamer = tamer()
	var rise: float = 0.067
	for case: Array in [[1.0 / 30.0, true], [1.0 / 120.0, false]]:
		var y: float = t._foot_ground_drawn[Tamer.LEFT]
		t._foot_ground_before[Tamer.LEFT] = y
		t._foot_ground[Tamer.LEFT] = y + rise
		t._touch_up(case[0])
		var got: float = t._foot_ground_drawn[Tamer.LEFT] - y
		if case[1]:
			check(absf(got - rise) < 0.001, "%.1f cm in a 30th is rolling ground, followed at once (%.3f m)" % [rise * 100.0, got])
		else:
			check(got < rise - 0.02, "%.1f cm in a 120th is a step, eased (%.3f m of it at once)" % [rise * 100.0, got])
		await in_town()
		await steps(10)
	await in_town(TownLayout.START + Vector3(0.0, 0.0, 6.0))
	await tap_ride()
	await steps(ceili(Tamer.MOUNT_TIME * 60.0) + 10)
	check(t.is_riding(), "on the bike to check its feet")
	t._foot_ground_drawn[Tamer.LEFT] -= 0.2
	await process_frame
	await process_frame
	check(absf(t._foot_reach[Tamer.LEFT]) < 0.001, "on the bike the feet stay as the move has them (reach %.3f m)" % t._foot_reach[Tamer.LEFT])
	await tap_ride()
	await steps(ceili(Tamer.MOUNT_TIME * 60.0) + 30)


## A ride up the main path at full speed and right along the cross path, steering
## right as it reaches the cross path. The bike must not touch a lamp (or anything), and at 8 m/s
## it turns within the near half of the cross path (with softer steering it swings out past the
## path's middle, towards the far side's fences and lamps).
func bike_gets_round_the_corner() -> void:
	await in_town(TownLayout.START + Vector3(0.0, 0.0, 6.0))
	await tap_ride()
	await steps(ceili(Tamer.MOUNT_TIME * 60.0) + 2)
	hold([StoryControls.UP])
	var cross: Vector3 = TownLayout.PATHS[1][0]
	var near_edge: float = cross.z + TownLayout.PATH_WIDTH / 2.0
	var fastest: float = 0.0
	var waited: int = 0
	while tamer().global_position.z > near_edge and waited < 300:
		await steps(1)
		waited += 1
		fastest = maxf(fastest, tamer().ground_speed())
	release_all()
	hold([StoryControls.RIGHT])
	var touched: int = 0
	var furthest_north: float = INF
	waited = 0
	while tamer().global_position.x < 10.0 and waited < 240:
		await steps(1)
		waited += 1
		furthest_north = minf(furthest_north, tamer().global_position.z)
		for c: int in tamer().get_slide_collision_count():
			var collision: KinematicCollision3D = tamer().get_slide_collision(c)
			if collision.get_normal().y < 0.7:
				touched += 1
	release_all()
	check(fastest > Tamer.RIDE_SPEED - 0.6, "the bike reached full speed before the corner (%.2f m/s)" % fastest)
	check(touched == 0, "it gets round the corner without touching a lamp or anything else (%d touches)" % touched)
	check(tamer().global_position.x >= 10.0, "it rides on east along the cross path (at %s)" % tamer().global_position)
	check(furthest_north > cross.z, "it turns within the near half of the cross path (got to z %.2f, the middle is %.2f)" % [furthest_north, cross.z])
	await steps(150)
	await tap_ride()
	await steps(120)


## A size error on a bone (rounding from the touch-ups) is gone by the next frame: left alone it
## grows every frame, until a foot on a slope breaks (the river bank, test_river).
func bones_keep_their_size() -> void:
	await in_town()
	var sk: Skeleton3D = skeleton()
	for name: String in ["foot.R", "shin.L", "chest"]:
		sk.set_bone_pose_scale(sk.find_bone(name), Vector3(1.0, 1.5, 0.7))
	await wait_frames(2)
	for name: String in ["foot.R", "shin.L", "chest"]:
		var size: Vector3 = sk.get_bone_pose_scale(sk.find_bone(name))
		check(size.is_equal_approx(sk.get_bone_rest(sk.find_bone(name)).basis.get_scale()), "%s is back to its own size (%s)" % [name, size])
