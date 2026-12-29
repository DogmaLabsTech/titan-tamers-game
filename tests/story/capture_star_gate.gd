extends StarGateKit
## A film of the star gates, Lantern Hollow, Moonwater Cove, Thunder Shelf, Ember Deep and the Star Garden, scene by scene, played by the stick as a player would, on made-up saves.
## Not part of tests/check.sh. Each scene is its own run (they can go side by side), recorded by Godot itself:
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --rendering-driver opengl3 \
##     --rendering-method gl_compatibility --audio-driver Dummy --fixed-fps 60 \
##     --write-movie <scene>.avi --script tests/story/capture_star_gate.gd -- --scene shut|open|light|wake|fight (the Hollow) or
##     gorge|shells|rise|giant (the Cove) or ridge|winds|storm|dragon (the Shelf) or crest|push|home|claw (the Deep) or
##     summit|star|sky|gold (the Garden)
## The recording has the project's own size: for 1920x1080 put an override.cfg with
## [display] window/size/viewport_width=1920 and viewport_height=1080 beside project.godot (a copy's, never committed).
## It prints "FILM FROM <frame>" and "FILM TO <frame>": the part of the recording to keep.

var _from: int = 0


func run() -> void:
	root.size = Vector2i(1920, 1080)
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var scene: String = args[args.find("--scene") + 1]
	router = GameRouter.of(root)
	router.fade_time = 0.0
	StoryLife.in_scripts = true
	file = "user://tests/film-star-gate-%s.json" % scene
	match scene:
		"shut":
			await film_shut()
		"open":
			await film_open()
		"light":
			await film_light()
		"wake":
			await film_wake()
		"fight":
			await film_fight()
		"gorge":
			await film_gorge()
		"shells":
			await film_shells()
		"rise":
			await film_rise()
		"giant":
			await film_giant()
		"ridge":
			await film_ridge()
		"winds":
			await film_winds()
		"storm":
			await film_storm()
		"dragon":
			await film_dragon()
		"crest":
			await film_crest()
		"push":
			await film_push()
		"home":
			await film_home()
		"claw":
			await film_claw()
		"summit":
			await film_summit()
		"star":
			await film_star()
		"sky":
			await film_sky()
		"gold":
			await film_gold()
	print("FILM TO %d" % Engine.get_frames_drawn())
	clear()
	finish()


## Opens the save with the tamer at `at` in `area`, no first-time tip or trainer in the way.
func set_up(data: Dictionary, area: String, at: Vector3, time: float) -> void:
	for tip: String in ["move", "bike", "grass", "catch", "heal", "shop", "bag", "after_game"]:
		data["flags"].append("tip_" + tip)
	data["flags"].append_array(["beat_clover", "beat_puddle", "beat_gravel", "beat_tansy", "beat_flo", "beat_dash", "beat_smudge", "beat_orin", "beat_comet", "beat_nova", "beat_vega", "beat_flint", "beat_pip", "beat_cole", "beat_kite", "beat_tuck", "beat_breeze", "beat_gusty", "beat_reed", "beat_coral"])
	data["place"] = {"area": area, "room": "", "x": at.x, "y": at.y, "z": at.z, "yaw": 0.0}
	await open_again(data)
	story().box.speed_override = 0.0
	var day: DayCycle = screen().get_node("World/DayCycle") as DayCycle
	day.held = true
	day.time = time
	day.apply()
	life().wild.process_mode = Node.PROCESS_MODE_DISABLED
	await steps(30)


func roll() -> void:
	await steps(20)
	print("FILM FROM %d" % Engine.get_frames_drawn())


func seconds(time: float) -> void:
	await steps(roundi(time * Engine.physics_ticks_per_second))


## Lets every line of the talk be read, then goes on.
func read_on(time: float = 1.1) -> void:
	await until(func() -> bool: return story().box.is_open(), "a talk", 300)
	while story().box.is_open():
		await until(func() -> bool: return not story().box.typing(), "the line", 900)
		await seconds(time)
		await press_key(KEY_ENTER)
		await steps(6)


func film_shut() -> void:
	var flags: Array = DONE_FLAGS[1] + DONE_FLAGS[2]
	await set_up({"version": 1, "titans": [], "coins": 500, "balls": 10, "badges": BADGES.slice(0, 2), "flags": flags, "fighters": team(3, 20)},
			GamePlaces.HEARTHFIELD, StarGate.way_out(GamePlaces.HEARTHFIELD) + Vector3(1.4, 0.0, 6.0), 0.42)
	await roll()
	await walk_to(StarGate.way_out(GamePlaces.HEARTHFIELD) + Vector3(0.0, 0.0, 0.6), "to the shut gate")
	await seconds(0.8)
	await press_key(KEY_ENTER)
	await read_on()
	await seconds(0.4)


func film_open() -> void:
	await set_up(finished_save(["gate_told"]), GamePlaces.HEARTHFIELD, StarGate.way_out(GamePlaces.HEARTHFIELD) + Vector3(1.4, 0.0, 7.0), 0.69)
	await roll()
	await seconds(0.5)
	await walk_to(StarGate.way_out(GamePlaces.HEARTHFIELD) + Vector3(0.0, 0.0, 0.8), "to the gate")
	await seconds(1.8)
	await walk_to(home_gate().global_position + Vector3(0.0, 0.0, -0.2), "through", func() -> bool: return travel().travelling())
	await until(func() -> bool: return travel().area == HOLLOW and not travel().travelling(), "the trip")
	await read_on()
	await seconds(0.8)


func film_light() -> void:
	await set_up(finished_save(["gate_told", "hollow_found", "wick_met"]), HOLLOW, PlaceMaps.world(HOLLOW, Vector2(0.4, -4.4)), 0.5)
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	await roll()
	await walk_to(PlaceMaps.world(HOLLOW, Vector2(3.6, -6.6)), "to the first lantern")
	await seconds(1.6)
	for spot: Vector2 in [Vector2(1.2, -8.0), Vector2(-1.8, -12.0), Vector2(-7.4, -10.2), Vector2(-9.6, -9.2)]:
		await walk_to(PlaceMaps.world(HOLLOW, spot), "to the second")
	await seconds(2.0)


func film_wake() -> void:
	await set_up(finished_save(["gate_told", "hollow_found", "wick_met", "lantern-hollow_lantern_0", "lantern-hollow_lantern_1", "lantern-hollow_lantern_2",
			"lantern-hollow_lantern_3"]), HOLLOW, PlaceMaps.world(HOLLOW, Vector2(3.4, -20.4)), 0.5)
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	await roll()
	await walk_to(PlaceMaps.world(HOLLOW, Vector2(7.6, -23.6)), "to the last lantern")
	travel().place.wild.process_mode = Node.PROCESS_MODE_INHERIT  # The guardian grows out of the ground.
	await read_on()
	await seconds(0.5)


func film_fight() -> void:
	await set_up(finished_save(["gate_told", "hollow_found", "wick_met", "hollow_lit", "hollow_prize", "lantern-hollow_lantern_0", "lantern-hollow_lantern_1",
			"lantern-hollow_lantern_2", "lantern-hollow_lantern_3", "lantern-hollow_lantern_4"]), HOLLOW, PlaceMaps.world(HOLLOW, Vector2(0.0, -17.0)), 0.5)
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	WildLife.meet_in_scripts = true
	await roll()
	travel().place.wild._calm = 0.0
	travel().place.wild.process_mode = Node.PROCESS_MODE_INHERIT
	await walk_to(PlaceMaps.world(HOLLOW, Vector2(0.2, -24.6)), "to the guardian", func() -> bool: return life().meeting() or fight() != null)
	await until(func() -> bool: return fight() != null, "the fight")
	await seconds(3.5)


## Turns the view to `yaw` (0: north) over `time` seconds, as a player does with the right stick.
func look_to(yaw: float, time: float) -> void:
	var rig: ShoulderRig = screen().camera().rig
	var from: float = rig.yaw
	var down: float = rig.pitch
	var count: int = roundi(time * Engine.physics_ticks_per_second)
	for i: int in count:
		rig.look(lerp_angle(from, yaw, smoothstep(0.0, 1.0, (i + 1.0) / count)), down)
		await physics_frame


## The save of a player with Lantern Hollow done and `count` of the Cove's shells pressed.
func cove_save(count: int) -> Dictionary:
	var flags: Array = ["gate_told", "hollow_found", "wick_met", "hollow_lit", "hollow_prize", "cove_told"]
	if count >= 0:
		flags.append_array(["cove_found", "ebb_met"])
	for i: int in count:
		flags.append(BeyondTask.flag_name(COVE, "shell", i))
	if count == 5:
		flags.append_array(["cove_dry", "cove_prize"])
	return finished_save(flags)


func film_gorge() -> void:
	await set_up(cove_save(-1), "shellport", StarGate.way_out("shellport") + Vector3(-3.4, 0.0, 6.6), 0.69)
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	await roll()
	await walk_to(StarGate.way_out("shellport") + Vector3(-0.4, 0.0, 2.2), "to the gate")
	look_to(0.0, 1.2)
	await walk_to(StarGate.way_out("shellport") + Vector3(0.0, 0.0, 0.4), "onto its floor")
	await seconds(1.2)
	await walk_to(gate().global_position + Vector3(0.0, 0.0, -0.2), "through", func() -> bool: return travel().travelling())
	await until(func() -> bool: return travel().area == COVE and not travel().travelling(), "the trip")
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	await read_on()
	await seconds(1.0)


func film_shells() -> void:
	await set_up(cove_save(0), COVE, PlaceMaps.world(COVE, Vector2(0.6, -5.4)), 0.5)
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	await roll()
	await seconds(0.8)
	await walk_to(PlaceMaps.world(COVE, Vector2(5.2, -7.8)), "onto the first shell")
	await seconds(3.0)
	await walk_to(PlaceMaps.world(COVE, Vector2(0.4, -11.4)), "over the sand")
	await walk_to(PlaceMaps.world(COVE, Vector2(-7.0, -13.0)), "onto the second")
	await seconds(3.2)


func film_rise() -> void:
	await set_up(cove_save(4), COVE, PlaceMaps.world(COVE, Vector2(2.4, -23.4)), 0.5)
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	await roll()
	await walk_to(PlaceMaps.world(COVE, Vector2(7.2, -25.8)), "onto the last shell")
	travel().place.wild.process_mode = Node.PROCESS_MODE_INHERIT
	await read_on()
	await seconds(0.6)


func film_giant() -> void:
	await set_up(cove_save(5), COVE, PlaceMaps.world(COVE, Vector2(0.6, -17.6)), 0.5)
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	WildLife.meet_in_scripts = true
	await roll()
	await seconds(1.2)
	travel().place.wild._calm = 0.0
	travel().place.wild.process_mode = Node.PROCESS_MODE_INHERIT
	await walk_to(PlaceMaps.world(COVE, Vector2(0.0, -25.0)), "to the guardian", func() -> bool: return life().meeting() or fight() != null)
	await until(func() -> bool: return fight() != null, "the fight")
	await seconds(4.0)


## The save of a player with the first two places done and `count` of the Shelf's wind stones awake.
func shelf_save(count: int) -> Dictionary:
	var flags: Array = ["gate_told", "hollow_found", "wick_met", "hollow_lit", "hollow_prize", "cove_told", "cove_found", "ebb_met", "cove_dry", "cove_prize", "shelf_told"]
	if count >= 0:
		flags.append_array(["shelf_found", "nim_met"])
	for i: int in count:
		flags.append(BeyondTask.flag_name(SHELF, "wind", i))
	if count == 5:
		flags.append_array(["shelf_awake", "shelf_prize"])
	return finished_save(flags)


func film_ridge() -> void:
	await set_up(shelf_save(-1), "galecrest", StarGate.way_out("galecrest") + Vector3(-1.4, 0.0, 6.4), 0.42)
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	await roll()
	await walk_to(StarGate.way_out("galecrest") + Vector3(0.0, 0.0, 1.6), "to the gate")
	await walk_to(StarGate.way_out("galecrest") + Vector3(0.0, 0.0, 0.4), "onto its floor")
	await seconds(1.2)
	await walk_to(gate().global_position + Vector3(0.0, 0.0, -0.2), "through", func() -> bool: return travel().travelling())
	await until(func() -> bool: return travel().area == SHELF and not travel().travelling(), "the trip")
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	await read_on()
	await seconds(1.0)


## Into the ring of wind stone `index`, and over with its wind.
func fly(index: int) -> void:
	var winds: WindStones = travel().place.winds
	var flown: int = winds.flights
	await walk_to(PlaceMaps.world(SHELF, PlaceMaps.of(SHELF)["winds"][index][0]), "into ring %d" % index, func() -> bool: return winds.flights > flown)
	await until(func() -> bool: return winds.flights > flown and winds.flight.is_empty(), "the wind", 400)


func film_winds() -> void:
	await set_up(shelf_save(0), SHELF, PlaceMaps.world(SHELF, Vector2(-0.6, -3.4)), 0.71)
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	await roll()
	await seconds(0.8)
	await fly(0)
	await seconds(0.3)
	await walk_to(PlaceMaps.world(SHELF, Vector2(9.2, -14.4)), "over the rock")
	await fly(1)
	await seconds(0.8)


func film_storm() -> void:
	await set_up(shelf_save(4), SHELF, PlaceMaps.world(SHELF, Vector2(6.8, -26.6)), 0.71)
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	await roll()
	await walk_to(PlaceMaps.world(SHELF, Vector2(7.4, -29.8)), "into the last ring", func() -> bool: return travel().place.winds.all_lit())
	travel().place.wild.process_mode = Node.PROCESS_MODE_INHERIT
	await read_on()
	await until(func() -> bool: return travel().place.winds.flights > 0 and travel().place.winds.flight.is_empty(), "the wind", 400)
	await seconds(0.8)


func film_dragon() -> void:
	await set_up(shelf_save(5), SHELF, PlaceMaps.world(SHELF, Vector2(1.6, -35.4)), 0.71)
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	WildLife.meet_in_scripts = true
	await roll()
	await seconds(1.2)
	travel().place.wild._calm = 0.0
	travel().place.wild.process_mode = Node.PROCESS_MODE_INHERIT
	await walk_to(PlaceMaps.world(SHELF, Vector2(-0.6, -39.4)), "to the guardian", func() -> bool: return life().meeting() or fight() != null)
	await until(func() -> bool: return fight() != null, "the fight")
	await seconds(4.0)


## The save of a player with the first three places done and `count` of the Deep's crystals home.
func deep_save(count: int) -> Dictionary:
	var flags: Array = ["gate_told", "hollow_found", "wick_met", "hollow_lit", "hollow_prize", "cove_told", "cove_found", "ebb_met", "cove_dry", "cove_prize",
			"shelf_told", "shelf_found", "nim_met", "shelf_awake", "shelf_prize", "deep_told"]
	if count >= 0:
		flags.append_array(["deep_found", "garnet_met"])
	for i: int in count:
		flags.append(BeyondTask.flag_name(DEEP, "crystal", i))
	if count == 3:
		flags.append_array(["deep_calm", "deep_prize"])
	return finished_save(flags)


func film_crest() -> void:
	await set_up(deep_save(-1), "cinder-hollow", StarGate.way_out("cinder-hollow") + Vector3(-1.6, 0.0, 6.0), 0.5)
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	await roll()
	await walk_to(StarGate.way_out("cinder-hollow") + Vector3(0.0, 0.0, 1.6), "to the gate")
	await walk_to(StarGate.way_out("cinder-hollow") + Vector3(0.0, 0.0, 0.4), "onto its floor")
	await seconds(1.2)
	await walk_to(gate().global_position + Vector3(0.0, 0.0, -0.2), "through", func() -> bool: return travel().travelling())
	await until(func() -> bool: return travel().area == DEEP and not travel().travelling(), "the trip")
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	await read_on()
	await seconds(1.0)


## Leans on crystal `index`, `push`'s way, until it is home or takes a corner.
func lean_on(index: int, push: Vector2) -> void:
	var crystals: PushCrystals = travel().place.crystals
	var corners: Array = PlaceMaps.of(DEEP)["crystals"][index]
	for step: int in 900:
		if bool(crystals.things[index]["on"]) or PushCrystals.along(corners, crystals.things[index]["gone"])[1].dot(push) < 0.99:
			break
		_stick(push)
		await physics_frame
	await _let_go()


func film_push() -> void:
	await set_up(deep_save(0), DEEP, PlaceMaps.world(DEEP, Vector2(-2.6, -4.2)), 0.9)
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	await roll()
	await seconds(0.5)
	await walk_to(PlaceMaps.world(DEEP, Vector2(-5.0, -4.5)), "behind the first")
	await lean_on(0, Vector2.UP)
	await seconds(2.4)
	await walk_to(PlaceMaps.world(DEEP, Vector2(-2.4, -10.0)), "past it")
	await walk_to(PlaceMaps.world(DEEP, Vector2(-1.4, -15.4)), "over the cold river")


func film_home() -> void:
	await set_up(deep_save(2), DEEP, PlaceMaps.world(DEEP, Vector2(-11.4, -26.4)), 0.9)
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	var crystals: PushCrystals = travel().place.crystals
	crystals._stand(2, 8.4)
	await stand(PlaceMaps.world(DEEP, Vector2(-5.2, -27.0)))
	await steps(30)
	await roll()
	await lean_on(2, Vector2.RIGHT)
	await walk_to(PlaceMaps.world(DEEP, Vector2(-1.6, -25.5)), "round it")
	await walk_to(PlaceMaps.world(DEEP, Vector2(-0.4, -25.4)), "behind it")
	await lean_on(2, Vector2.UP)
	travel().place.wild.process_mode = Node.PROCESS_MODE_INHERIT
	await read_on()
	await seconds(0.6)


func film_claw() -> void:
	await set_up(deep_save(3), DEEP, PlaceMaps.world(DEEP, Vector2(1.6, -29.6)), 0.9)
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	WildLife.meet_in_scripts = true
	await roll()
	await seconds(1.0)
	travel().place.wild._calm = 0.0
	travel().place.wild.process_mode = Node.PROCESS_MODE_INHERIT
	await walk_to(PlaceMaps.world(DEEP, Vector2(0.0, -36.0)), "to the guardian", func() -> bool: return life().meeting() or fight() != null)
	await until(func() -> bool: return fight() != null, "the fight")
	await seconds(4.0)


## The save of a player with the other four guardians awake and `count` of the Garden's stars met.
func garden_save(count: int) -> Dictionary:
	var flags: Array = ["gate_told", "hollow_found", "wick_met", "hollow_lit", "hollow_prize", "cove_told", "cove_found", "ebb_met", "cove_dry", "cove_prize",
			"shelf_told", "shelf_found", "nim_met", "shelf_awake", "shelf_prize", "deep_told", "deep_found", "garnet_met", "deep_calm", "deep_prize", "garden_told"]
	if count >= 0:
		flags.append_array(["garden_found", "twyla_met"])
	for i: int in count:
		flags.append(BeyondTask.flag_name(GARDEN, "star", i))
	if count == 6:
		flags.append_array(["garden_lit", "garden_prize"])
	return finished_save(flags)


func film_summit() -> void:
	await set_up(garden_save(-1), "starfall-summit", StarGate.way_out("starfall-summit") + Vector3(0.6, 0.0, 6.0), 0.5)
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	await roll()
	await walk_to(StarGate.way_out("starfall-summit") + Vector3(0.0, 0.0, 1.6), "to the gate")
	await walk_to(StarGate.way_out("starfall-summit") + Vector3(0.0, 0.0, 0.4), "onto its floor")
	await seconds(1.2)
	await walk_to(gate().global_position + Vector3(0.0, 0.0, -0.2), "through", func() -> bool: return travel().travelling())
	await until(func() -> bool: return travel().area == GARDEN and not travel().travelling(), "the trip")
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	await read_on()
	await seconds(0.8)


func film_star() -> void:
	await set_up(garden_save(0), GARDEN, PlaceMaps.world(GARDEN, Vector2(0.2, -3.6)), 0.9)
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	var isles: Array = PlaceMaps.of(GARDEN)["isles"]
	await roll()
	await seconds(0.6)
	for i: int in 2:
		await walk_to(PlaceMaps.world(GARDEN, PlaceMaps.of(GARDEN)["stars"][i]), "to the star", func() -> bool: return travel().place.stars.count_lit() == i + 1)
		await until(func() -> bool: return not travel().place.stars.is_flying(), "its flight", 300)
		var ends: Array[Vector2] = PlaceIsles.road(isles, i)
		var on: Vector2 = (ends[1] - ends[0]).normalized()
		await walk_to(PlaceMaps.world(GARDEN, ends[0] - on * 0.8), "to the road")
		await walk_to(PlaceMaps.world(GARDEN, ends[1] + on * 1.0), "over it")


func film_sky() -> void:
	await set_up(garden_save(5), GARDEN, PlaceMaps.world(GARDEN, Vector2(0.4, -35.9)), 0.9)
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	await roll()
	await seconds(0.4)
	await walk_to(PlaceMaps.world(GARDEN, PlaceMaps.of(GARDEN)["stars"][5]), "to the last star", func() -> bool: return travel().place.stars.all_lit())
	travel().place.wild.process_mode = Node.PROCESS_MODE_INHERIT
	await read_on()
	await seconds(1.6)


func film_gold() -> void:
	await set_up(garden_save(6), GARDEN, PlaceMaps.world(GARDEN, Vector2(3.4, -35.8)), 0.9)
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	WildLife.meet_in_scripts = true
	await roll()
	await seconds(1.4)
	travel().place.wild._calm = 0.0
	travel().place.wild.process_mode = Node.PROCESS_MODE_INHERIT
	await walk_to(PlaceMaps.world(GARDEN, Vector2(3.6, -42.0)), "to the guardian", func() -> bool: return life().meeting() or fight() != null)
	await until(func() -> bool: return fight() != null, "the fight")
	await seconds(4.0)
