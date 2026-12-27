extends StarGateKit
## A film of the star gate and Lantern Hollow, scene by scene, played by the stick as a player would, on made-up saves.
## Not part of tests/check.sh. Each scene is its own run (they can go side by side), recorded by Godot itself:
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --rendering-driver opengl3 \
##     --rendering-method gl_compatibility --audio-driver Dummy --fixed-fps 60 \
##     --write-movie <scene>.avi --script tests/story/capture_star_gate.gd -- --scene shut|open|light|wake|fight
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
	print("FILM TO %d" % Engine.get_frames_drawn())
	clear()
	finish()


## Opens the save with the tamer at `at` in `area`, no first-time tip or trainer in the way.
func set_up(data: Dictionary, area: String, at: Vector3, time: float) -> void:
	for tip: String in ["move", "bike", "grass", "catch", "heal", "shop", "bag", "after_game"]:
		data["flags"].append("tip_" + tip)
	data["flags"].append_array(["beat_clover", "beat_puddle", "beat_gravel", "beat_tansy"])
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
