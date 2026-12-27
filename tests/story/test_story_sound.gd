extends WildTestKit
## Story Mode's sounds (scripts/story/story_sound.gd, scripts/story/ground_kind.gd): the ground kind
## at known spots; footsteps at each foot's landing (fewer a second at a walk than at a run, softer
## too), by the ground underfoot, and none once the tamer stands; on the bike the tyres follow the
## speed and stop when it stands, the freewheel ticks while coasting and the bell rings on getting
## on; door and gate sounds; birds, wind that follows the gusts, water louder near the pond; the
## busiest mix stays under full scale; the volume setting and mute; quiet under a fight. check.sh runs headless with
## Godot's dummy audio driver, so these read the players' state, never speakers.

## How far the steps played a second may stray from the expected share (2 x speed / stride: a foot
## lands twice a gait cycle, and the tamer sends footstep for each).
const SHARE_TOLERANCE: float = 0.1
## The most sounds that may play at once (a handful).
const MOST_AT_ONCE: int = 6


func run() -> void:
	# Steers by the compass, which holds while the camera never turns.
	FollowCamera.opens_with = FollowCamera.HIGH
	if not await open_story():
		return
	ground_kinds_at_known_spots()
	await birds_and_wind_play()
	await walking_steps_slower_and_softer_than_running()
	await steps_follow_the_ground_underfoot()
	await door_sounds_open_and_shut()
	await gate_sound_when_it_opens()
	await water_louder_near_the_pond()
	await busiest_mix_stays_under_full_scale()
	await bike_sounds_follow_the_ride()
	await volume_and_mute()
	await quiet_under_a_fight()


func sound() -> StorySound:
	return world().get_node("Sound") as StorySound


func stream_name(tag: StringName) -> String:
	var stream: AudioStream = sound().player(tag).get(&"stream")
	return "" if stream == null else stream.resource_path.get_file().get_basename()


func ground_kinds_at_known_spots() -> void:
	var spots: Array[Array] = [
		[Vector3(0.0, 0.0, 5.0), GroundKind.COBBLE, "the main path at the start"],
		[Vector3(10.0, 0.0, -1.0), GroundKind.COBBLE, "the cross path"],
		[Vector3(1.65, 0.0, 9.0), GroundKind.COBBLE, "the main path's border stones"],
		[Vector3(12.0, 0.0, 14.0), GroundKind.GRASS, "the town's grass"],
		[step_at(1), GroundKind.WOOD, "house 1's porch step"],
		[step_at(2), GroundKind.WOOD, "house 2's porch step"],
		[Vector3(0.0, 0.0, -22.0), GroundKind.DIRT, "the wild path by the gate"],
		[Vector3(8.0, 0.0, -46.5), GroundKind.DIRT, "the wild path north of the pond"],
		[Vector3(7.0, 0.0, -33.4), GroundKind.DIRT, "the pond's muddy shore"],
		[Vector3(-10.0, 0.0, -29.0), GroundKind.GRASS, "the wild area's tall grass"],
		[Vector3(-12.0, 0.0, -48.5), GroundKind.GRASS, "the wild area's grass"],
	]
	for spot: Array in spots:
		var got: StringName = GroundKind.at(spot[0])
		check(got == spot[1], "%s is %s (got %s)" % [spot[2], spot[1], got])


func birds_and_wind_play() -> void:
	await place(0.0, 5.0)
	await wait_frames(3)
	var heard: Dictionary[StringName, float] = sound().heard()
	check(heard.has(&"birds"), "birds sing in town (heard %s)" % heard)
	check(heard.has(&"wind"), "the wind blows in town (heard %s)" % heard)
	check(not heard.has(&"water"), "the far-off pond is paused in town (heard %s)" % heard)
	var gust: float = sound().gust_now()
	var now_gust: float = TownWind.gust(Time.get_ticks_msec() / 1000.0)
	check(absf(gust - now_gust) < 0.05, "the wind's gust is TownWind's (%.3f, TownWind %.3f)" % [gust, now_gust])
	var wanted: float = lerpf(StorySound.WIND_CALM, StorySound.WIND_GUST, gust)
	check(is_equal_approx(float(heard.get(&"wind", 0.0)), wanted), "the wind's loudness follows the gust (%.3f, wanted %.3f at gust %.2f)" % [heard.get(&"wind", 0.0), wanted, gust])
	check(StorySound.WIND_GUST > 3.0 * StorySound.WIND_CALM, "a gust is clearly louder than the calm")


## Walks (walk key held) or runs north along the main path, and gives [steps a second, loudness].
func step_rate(from_z: float, walking: bool) -> Array:
	await place(0.0, from_z)
	if walking:
		Input.action_press(StoryControls.WALK_SLOW)
	push(Vector2(0.0, -1.0))
	await steps(STEPS_PER_SECOND / 2)
	var times: Array[float] = []
	var gain: float = 0.0
	var last: int = sound().steps_played
	for i: int in STEPS_PER_SECOND * 3:
		await physics_frame
		if sound().steps_played != last:
			last = sound().steps_played
			times.append(i / float(STEPS_PER_SECOND))
			gain = maxf(gain, float(sound().heard().get(&"steps", 0.0)))
	let_go()
	Input.action_release(StoryControls.WALK_SLOW)
	await steps(20)
	if times.size() < 3:
		check(false, "footsteps play while %s (only %d)" % ["walking" if walking else "running", times.size()])
		return [0.0, 0.0]
	return [(times.size() - 1) / (times[-1] - times[0]), gain]


func walking_steps_slower_and_softer_than_running() -> void:
	var walk: Array = await step_rate(8.0, true)
	var walk_wanted: float = 2.0 * Tamer.WALK_SPEED / Tamer.WALK_STRIDE
	check(absf(walk[0] - walk_wanted) < walk_wanted * SHARE_TOLERANCE, "a walk lands %.2f steps a second (feet land at %.2f)" % [walk[0], walk_wanted])
	var run_steps: Array = await step_rate(14.0, false)
	var run_wanted: float = 2.0 * Tamer.SPEED / Tamer.RUN_STRIDE
	check(absf(run_steps[0] - run_wanted) < run_wanted * SHARE_TOLERANCE, "a run lands %.2f steps a second (feet land at %.2f)" % [run_steps[0], run_wanted])
	check(walk[0] < run_steps[0], "a walk takes fewer steps a second than a run (%.2f, %.2f)" % [walk[0], run_steps[0]])
	check(walk[1] > 0.0 and walk[1] < run_steps[1], "a walk sounds softer than a run (%.3f, %.3f)" % [walk[1], run_steps[1]])
	var before: int = sound().steps_played
	await steps(STEPS_PER_SECOND)
	check(sound().steps_played == before, "no footsteps once the tamer stands (%d more)" % [sound().steps_played - before])
	await each_footstep_plays_one_step()
	await no_step_as_a_walk_starts()


## A walk starts mid-stride (Tamer.START_PHASE), wherever the last one stopped: the first frames
## play no footstep, the first foot has not landed yet. Tried after walks of different lengths, so
## the last one stops at different points of the cycle.
func no_step_as_a_walk_starts() -> void:
	await place(0.0, 12.0)
	for seconds: float in [0.35, 0.6, 0.85]:
		push(Vector2(0.0, -1.0))
		await steps(int(STEPS_PER_SECOND * seconds))
		let_go()
		await steps(40)
		var before: int = sound().steps_played
		push(Vector2(0.0, -1.0))
		await steps(3)
		check(sound().steps_played == before, "no footstep in a walk's first frames, after a %.2f s walk (%d played)" % [seconds, sound().steps_played - before])
		let_go()
		await steps(40)


## Each footstep the tamer sends plays a step; two in one frame (after a hitch) play one, so they
## do not cut each other off.
func each_footstep_plays_one_step() -> void:
	var before: int = sound().steps_played
	tamer().footstep.emit(Tamer.LEFT, tamer().global_position)
	await steps(2)
	check(sound().steps_played == before + 1, "a footstep plays one step (%d played)" % [sound().steps_played - before])
	before = sound().steps_played
	tamer().footstep.emit(Tamer.LEFT, tamer().global_position)
	tamer().footstep.emit(Tamer.RIGHT, tamer().global_position)
	await steps(2)
	check(sound().steps_played == before + 1, "two footsteps in one frame play one step (%d played)" % [sound().steps_played - before])
	# The ground is where the foot landed, not under the body: a foot sent onto another ground than
	# the body's (the town path, the grass beside it or the wild path) sounds of the foot's ground.
	var body: StringName = GroundKind.at(tamer().global_position)
	var spot: Vector3 = Vector3.INF
	for p: Vector3 in [Vector3(0.0, 0.0, 15.0), Vector3(6.0, 0.0, 15.0), Vector3(0.0, 0.0, -23.0)]:
		if GroundKind.at(p) != body:
			spot = p
			break
	check(spot != Vector3.INF, "a foot spot off the body's ground (%s) is found" % body)
	tamer().footstep.emit(Tamer.LEFT, spot)
	await steps(2)
	check(sound().last_step_kind == GroundKind.at(spot), "a foot landing at %s sounds of %s, not the body's %s (played %s)" % [spot, GroundKind.at(spot), body, sound().last_step_kind])


## Walks along `direction` from (x, z) and gives the grounds whose footsteps played, each checked
## against the ground where the last foot landed (the tamer's footstep signal).
func step_kinds(x: float, z: float, direction: Vector2, seconds: float) -> Array[StringName]:
	await place(x, z)
	Input.action_press(StoryControls.WALK_SLOW)
	var kinds: Array[StringName] = []
	# [steps played, where the last foot landed, null until a foot lands] (a lambda changes an
	# array, not a local). A step sent before the walk began has no landing here: not checked.
	var seen: Array = [sound().steps_played, null]
	var landed: Callable = func(_foot: int, at: Vector3) -> void: seen[1] = at
	tamer().footstep.connect(landed)
	await walk(direction, int(STEPS_PER_SECOND * seconds), func(_at: Vector3) -> void:
		if sound().steps_played == int(seen[0]):
			return
		seen[0] = sound().steps_played
		if seen[1] == null:
			return
		var under: StringName = StorySound.sounding(GroundKind.at(seen[1]))
		check(sound().last_step_kind == under, "a footstep landing at %s is %s, the ground underfoot (played %s)" % [seen[1], under, sound().last_step_kind])
		if not kinds.has(sound().last_step_kind):
			kinds.append(sound().last_step_kind))
	tamer().footstep.disconnect(landed)
	Input.action_release(StoryControls.WALK_SLOW)
	return kinds


func steps_follow_the_ground_underfoot() -> void:
	var town: Array[StringName] = await step_kinds(0.0, 15.0, Vector2(1.0, 0.0), 3.5)
	check(town.has(GroundKind.COBBLE) and town.has(GroundKind.GRASS), "walking off the path sounds cobbles, then grass (%s)" % [town])
	var porch: Array[StringName] = await step_kinds(-7.3, -2.5, Vector2(0.0, -1.0), 2.2)
	check(porch.has(GroundKind.WOOD), "the porch step sounds wooden (%s)" % [porch])
	var wild: Array[StringName] = await step_kinds(0.0, -21.0, Vector2(0.0, -1.0), 1.0)
	check(wild == [GroundKind.DIRT], "the wild path sounds of dirt (%s)" % [wild])


## The middle of house `index`'s porch step, in the town.
func step_at(index: int) -> Vector3:
	var house: Array = TownLayout.HOUSES[index]
	var step: AABB = TownLayout.step_box(index)
	return (house[1] as Vector3) + Vector3(step.get_center().x, 0.0, step.get_center().z).rotated(Vector3.UP, deg_to_rad(float(house[2])))


func door_sounds_open_and_shut() -> void:
	var door: AudioStreamPlayer3D = sound().player(&"door") as AudioStreamPlayer3D
	await place(-7.3, -5.6)
	await steps(ceili(HouseLife.WAIT * STEPS_PER_SECOND) + 6)
	check(door.playing and stream_name(&"door") == "door-open", "the door creaks as it opens (playing %s, %s)" % [door.playing, stream_name(&"door")])
	# (-7.3, -5.6) is on house 1's step (the shop's).
	var door_at: Vector3 = (TownLayout.HOUSES[1][1] as Vector3) + TownLayout.door_offset(1)
	check(Vector2(door.global_position.x, door.global_position.z).distance_to(Vector2(door_at.x, door_at.z)) < 0.1, "the creak comes from the door (%s)" % door.global_position)
	await steps(STEPS_PER_SECOND)
	await place(0.0, 5.0)
	var shut: bool = false
	for i: int in STEPS_PER_SECOND * 3:
		await physics_frame
		if door.playing and stream_name(&"door") == "door-shut":
			shut = true
			break
	check(shut, "the door thuds shut after the tamer walks away")
	# The loudness is set in StorySound's next frame (process_frame comes before nodes' _process).
	await wait_frames(2)
	var thud: float = float(sound().heard().get(&"door", 0.0))
	check(thud > 0.0 and thud < StorySound.DOOR * 0.5, "a door shutting 13 m away sounds softer than at the step (%.3f of %.3f)" % [thud, StorySound.DOOR])
	await two_doors_at_once()


## One door shutting while another opens: both are heard, each from its own door.
func two_doors_at_once() -> void:
	var houses: HouseLife = world().get_node("Houses") as HouseLife
	# Both players quiet first, so neither still holds the last door it played.
	for name: StringName in [&"door", &"door2"]:
		(sound().player(name) as AudioStreamPlayer3D).stop()
	houses.door_moved.emit(houses.get_child(0), false)
	houses.door_moved.emit(houses.get_child(1), true)
	var first: AudioStreamPlayer3D = sound().player(&"door") as AudioStreamPlayer3D
	var second: AudioStreamPlayer3D = sound().player(&"door2") as AudioStreamPlayer3D
	check(first.playing and second.playing, "two doors at once are both heard (%s, %s)" % [first.playing, second.playing])
	check(first.global_position.distance_to(second.global_position) > 5.0, "each from its own door (%s, %s)" % [first.global_position, second.global_position])
	await steps(STEPS_PER_SECOND)


func gate_sound_when_it_opens() -> void:
	await place(0.0, -10.0)
	var gate_player: AudioStreamPlayer3D = sound().player(&"gate") as AudioStreamPlayer3D
	check(not gate_player.playing, "the gate is quiet while shut")
	var heard_it: bool = false
	push(Vector2(0.0, -1.0))
	for i: int in STEPS_PER_SECOND * 2:
		await physics_frame
		if gate_player.playing:
			heard_it = true
			check(gate().open_amount() < 0.3, "the gate sounds as it starts to open (%.2f open)" % gate().open_amount())
			break
	let_go()
	await steps(10)
	check(heard_it, "the gate creaks open")


func water_louder_near_the_pond() -> void:
	await place(7.0, -32.5)
	await wait_frames(3)
	var near_pond: float = float(sound().heard().get(&"water", 0.0))
	# Beyond the gate's reach (Gate.OPEN_DISTANCE), so the gate stays shut.
	await place(0.0, -24.0)
	await wait_frames(3)
	var by_gate: float = float(sound().heard().get(&"water", 0.0))
	check(near_pond > 2.0 * by_gate and near_pond > 0.2, "the pond is louder at its shore (%.3f) than up the path (%.3f)" % [near_pond, by_gate])
	var water: Node3D = sound().player(&"water") as Node3D
	check(Vector2(water.global_position.x, water.global_position.z).distance_to(Vector2(WildLayout.POND_MIDDLE.x, WildLayout.POND_MIDDLE.z)) < 0.1, "the water sound sits on the pond")


## Runs past the pond's east shore, under a tree: steps, birds, wind, water and leaves at once; then
## over the bridge (wood steps, the loudest, right over the river) and past where the river meets
## the pond (river and pond water together). The gust of the moment is whatever the clock says, so
## wind and leaves are counted as in a full gust.
func busiest_mix_stays_under_full_scale() -> void:
	await mix_while_running("past the pond", Vector2(13.3, -35.5), Vector2(0.0, -1.0), 0.8, [&"steps", &"birds", &"wind", &"water", &"leaves"])
	var axis: Vector2 = WildLayout.bridge_axis()
	var deck_start: Vector2 = WildLayout.BRIDGE_MIDDLE - axis * (WildLayout.BRIDGE_LENGTH / 2.0 - 0.5)
	await mix_while_running("over the bridge", deck_start, axis, 1.2, [&"steps", &"birds", &"wind", &"river", &"water"])
	# This run heads back the way the last one came: a turn on the spot first (Tamer.TURN_TIME,
	# 0.5 s), then the start's first footstep about 0.13 s later, about
	# 0.63 s in all, so it runs 0.7 s (counted in physics steps, as the moves are; 0.6 is too short).
	await mix_while_running("where the river meets the pond", Vector2(1.5, -33.2), Vector2(0.0, 1.0), 0.7, [&"steps", &"water", &"river"])


func mix_while_running(where: String, start: Vector2, direction: Vector2, seconds: float, expected: Array[StringName]) -> void:
	await place(start.x, start.y)
	# Lets the gate's creak from the checks before end: it is not part of this moment.
	await steps(STEPS_PER_SECOND * 2)
	var loudest: float = 0.0
	var most: int = 0
	var all_at_once: Dictionary[StringName, bool] = {}
	push(direction)
	for i: int in int(STEPS_PER_SECOND * seconds):
		await physics_frame
		var heard: Dictionary[StringName, float] = sound().heard()
		var gust_share: float = lerpf(0.5, 1.0, sound().gust_now())
		var total: float = 0.0
		for tag: StringName in heard:
			var level: float = heard[tag]
			if tag == &"wind":
				level = StorySound.WIND_GUST
			elif tag == &"leaves":
				level /= gust_share
			total += level
			all_at_once[tag] = true
		loudest = maxf(loudest, total * StorySound.PEAK)
		most = maxi(most, heard.size())
	let_go()
	await steps(20)
	for tag: StringName in expected:
		check(all_at_once.has(tag), "running %s plays %s (heard %s)" % [where, tag, all_at_once.keys()])
	check(loudest > 0.3 and loudest <= 1.0, "running %s the mix peaks under full scale (%.2f)" % [where, loudest])
	check(most <= MOST_AT_ONCE, "running %s: at most %d sounds at once (%d)" % [where, MOST_AT_ONCE, most])


func bike_sounds_follow_the_ride() -> void:
	var tyres: AudioStreamPlayer = sound().player(&"tyres") as AudioStreamPlayer
	var freewheel: AudioStreamPlayer = sound().player(&"freewheel") as AudioStreamPlayer
	await place(0.0, 12.0)
	await send(key(KEY_B, true))
	await send(key(KEY_B, false))
	check((sound().player(&"bell") as AudioStreamPlayer).playing, "the bell rings on getting on")
	await steps(ceili(Tamer.MOUNT_TIME * STEPS_PER_SECOND) + 4)
	check(not tyres.playing, "the tyres are quiet while the bike stands")
	push(Vector2(0.0, -1.0))
	await steps(STEPS_PER_SECOND / 3)
	var slow: Array = [tamer().ground_speed(), tyres.pitch_scale, float(sound().heard().get(&"tyres", 0.0))]
	await steps(STEPS_PER_SECOND)
	var fast: Array = [tamer().ground_speed(), tyres.pitch_scale, float(sound().heard().get(&"tyres", 0.0))]
	check(tyres.playing and stream_name(&"tyres") == "tyre-cobble", "the tyres sound of cobbles on the path (%s)" % stream_name(&"tyres"))
	check(fast[0] > slow[0] and fast[1] > slow[1] and fast[2] > slow[2], "faster sounds higher and louder (speed %.1f to %.1f, pitch %.2f to %.2f, loudness %.3f to %.3f)" % [slow[0], fast[0], slow[1], fast[1], slow[2], fast[2]])
	check(not freewheel.playing, "no freewheel ticks while pedalling")
	let_go()
	await steps(6)
	check(freewheel.playing, "the freewheel ticks while coasting (%.1f m/s)" % tamer().ground_speed())
	var waited: int = 0
	while tamer().ground_speed() >= StorySound.ROLLING_FROM and waited < STEPS_PER_SECOND * 4:
		await physics_frame
		waited += 1
	await wait_frames(2)
	check(not tyres.playing and not freewheel.playing, "the bike falls quiet once it stands (tyres %s, freewheel %s)" % [tyres.playing, freewheel.playing])
	await send(key(KEY_B, true))
	await send(key(KEY_B, false))
	await steps(STEPS_PER_SECOND)


func volume_and_mute() -> void:
	await place(0.0, 5.0)
	await wait_frames(2)
	var full: float = float(sound().heard().get(&"birds", 0.0))
	sound().volume = 0.5
	await wait_frames(2)
	check(is_equal_approx(float(sound().heard().get(&"birds", 0.0)), full * 0.5), "half volume halves the birds (%.3f of %.3f)" % [sound().heard().get(&"birds", 0.0), full])
	sound().volume = 1.0
	# Muting during a footstep silences that footstep too.
	push(Vector2(0.0, -1.0))
	var playing_step: int = sound().steps_played
	while sound().steps_played == playing_step:
		await physics_frame
	sound().muted = true
	# Applied in StorySound's next frame (process_frame comes before nodes' _process).
	await wait_frames(2)
	var steps_player: AudioStreamPlayer = sound().player(&"steps") as AudioStreamPlayer
	check(steps_player.volume_db < -80.0, "muting silences a footstep still sounding (%.0f dB)" % steps_player.volume_db)
	await steps(STEPS_PER_SECOND)
	check(sound().heard().is_empty(), "muted, nothing is heard (heard %s)" % sound().heard())
	let_go()
	sound().muted = false
	await wait_frames(2)
	check(sound().heard().has(&"birds"), "unmuted, the birds are back")


## A fight covers the world and has its own music: the town's birds and wind stop under it, and come back after it.
func quiet_under_a_fight() -> void:
	var life: BattleLife = screen().get_node("BattleLife") as BattleLife
	var their: Array[Fighter] = [Fighter.make(GameTitans.of(root), "bubbo", 2)]
	life.start_fight(their, false, "A wild Bubbo!")
	await wait_frames(3)
	check(life.fight != null and sound().heard().is_empty(), "nothing of the town is heard under a fight (heard %s)" % sound().heard())
	life._on_finished("fled")
	await wait_frames(3)
	check(sound().heard().has(&"birds") and sound().heard().has(&"wind"), "after it the birds and the wind are back (heard %s)" % sound().heard())


func key(code: Key, pressed: bool) -> InputEventKey:
	var k := InputEventKey.new()
	k.physical_keycode = code
	k.keycode = code
	k.pressed = pressed
	return k
