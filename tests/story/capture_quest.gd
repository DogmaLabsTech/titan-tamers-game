extends QuestKit
## A film of the secret quest "The Gray Egg", scene by scene, played by the stick and the button as a player would, on made-up saves.
## Not part of tests/check.sh. Each scene is its own run (they can go side by side), recorded by Godot itself; the command, the
## override.cfg for 1920x1080 and "FILM FROM" / "FILM TO" are as in capture_star_gate.gd:
##   ... --write-movie <scene>.avi --script tests/story/capture_quest.gd -- --scene secret|nest|trail|tunes|pinch|hatch|page

var _from: int = 0


func run() -> void:
	root.size = Vector2i(1920, 1080)
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var scene: String = args[args.find("--scene") + 1]
	router = GameRouter.of(root)
	router.fade_time = 0.0
	StoryLife.in_scripts = true
	file = "user://tests/film-quest-%s.json" % scene
	match scene:
		"secret":
			await film_secret()
		"nest":
			await film_nest()
		"trail":
			await film_trail()
		"tunes":
			await film_tunes()
		"pinch":
			await film_pinch()
		"hatch":
			await film_hatch()
		"page":
			await film_page()
	print("FILM TO %d" % Engine.get_frames_drawn())
	clear()
	finish()


## Opens the save with the tamer at `at`, looking `yaw`'s way (0: north), what is done of the quest `done` (none: not begun).
func set_up(at: Vector3, yaw: float, done: Array = []) -> void:
	var data: Dictionary = one_badge(at)
	data["place"]["yaw"] = yaw
	await open_again(data if done.is_empty() else with_quest(data, EGG, done))
	story().box.speed_override = 0.0
	var day: DayCycle = screen().get_node("World/DayCycle") as DayCycle
	day.held = true
	day.time = 0.44
	day.apply()
	life().wild.process_mode = Node.PROCESS_MODE_DISABLED
	await press_button(JOY_BUTTON_PADDLE1)  # The words are a controller's.
	screen().camera().snap()
	await steps(40)


func roll() -> void:
	await steps(10)
	print("FILM FROM %d" % Engine.get_frames_drawn())


func seconds(time: float) -> void:
	await steps(roundi(time * Engine.physics_ticks_per_second))


## Lets every line of the talk be read, then goes on, until the talk is over (or `lines` of it).
func read_on(time: float = 1.0, lines: int = 99) -> void:
	await until(func() -> bool: return story().box.is_open(), "a talk", 400)
	while story().box.is_open() and lines > 0:
		await until(func() -> bool: return not story().box.typing(), "the line", 900)
		await seconds(time)
		lines -= 1
		await press_button(JOY_BUTTON_A)
		await steps(6)


## Turns the view to `yaw` (0: north) and `down` degrees over `time` seconds, as a player does with the right stick.
func look_to(yaw: float, down: float, time: float) -> void:
	var rig: ShoulderRig = screen().camera().rig
	var from: float = rig.yaw
	var from_down: float = rig.pitch
	var count: int = roundi(time * Engine.physics_ticks_per_second)
	for i: int in count:
		var u: float = smoothstep(0.0, 1.0, (i + 1.0) / count)
		rig.look(lerp_angle(from, yaw, u), lerpf(from_down, down, u))
		await physics_frame


func film_secret() -> void:
	await set_up(Vector3(-5.6, 0.05, -1.4), 1.3)
	await roll()
	var poppy: StoryFigure = story().figures["poppy"]
	look_to(PI * 0.86, 12.0, 1.7)  # Round to Poppy's face, as the player walks up.
	await walk_to(poppy.global_position + Vector3(-0.3, 0.0, -1.3), "to Poppy")
	await seconds(0.8)
	await press_button(JOY_BUTTON_A)
	await read_on(0.9, 3)
	await read_on(1.0)
	await seconds(3.0)


func film_nest() -> void:
	await set_up(park(-12.9, -42.8), 0.35, ["started"])
	await roll()
	await walk_up_to("gray-nest", Vector3.ZERO)
	await seconds(0.7)
	await press_button(JOY_BUTTON_A)
	await read_on(1.0)
	look_to(-2.5, 24.0, 1.0)
	await seconds(1.4)
	await follow_trail("gray-prints", 0, "eye")
	await seconds(0.3)


func film_trail() -> void:
	await set_up(park(-13.9, -26.6), 0.2, ["started", "nest", "gray-prints-1", "gray-prints-2"])
	look_to(-2.75, 18.0, 0.3)
	await steps(24)
	await roll()
	await follow_trail("gray-prints", 2, "eye")
	await read_on(1.0)
	await seconds(2.4)


func film_tunes() -> void:
	await set_up(park(-11.2, -25.8), PI, ["started", "nest", "gray-prints-1", "gray-prints-2", "den"])
	look_to(PI, 14.0, 0.2)
	await steps(20)
	await roll()
	await walk_to(park(-11.2, -24.0), "to the pipes")
	for pipe: int in [0, 2, 1]:
		await blow("gray-stump", pipe)
	await seconds(1.0)


func film_pinch() -> void:
	await set_up(park(-10.4, -24.4), PI, ["started", "nest", "gray-prints-1", "gray-prints-2", "den", "gray-stump-1", "gray-stump-2"])
	look_to(PI, 14.0, 0.2)
	await steps(20)
	pipes("gray-stump").right = 4
	pipes("gray-stump").now = QuestPipes.Now.TURN
	await roll()
	await blow("gray-stump", 3)
	await read_on(1.2)
	await until(func() -> bool: return fight() != null, "the fight")
	await seconds(4.0)


func film_hatch() -> void:
	await set_up(park(-12.9, -44.6), 0.6, ["started", "nest", "gray-prints-1", "gray-prints-2", "den", "gray-stump-1", "gray-stump-2", "open", "egg"])
	await roll()
	await walk_up_to("gray-nest", Vector3.ZERO)
	await seconds(0.7)
	await press_button(JOY_BUTTON_A)
	await read_on(0.8)
	await read_on(1.1)
	await seconds(3.2)


func film_page() -> void:
	await set_up(park(-12.9, -42.8), 0.35, ["started", "nest"])
	await roll()
	await seconds(0.4)
	await press_button(JOY_BUTTON_START)
	await seconds(1.4)
	for b: JoyButton in [JOY_BUTTON_DPAD_RIGHT, JOY_BUTTON_DPAD_DOWN, JOY_BUTTON_DPAD_DOWN, JOY_BUTTON_DPAD_RIGHT] as Array[JoyButton]:
		await press_button(b)
		await seconds(0.25)
	await seconds(0.4)
	await press_button(JOY_BUTTON_A)
	await seconds(3.0)
