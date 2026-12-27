extends SceneTree
## A film (1366x1024) of Glimmerland played with a controller: the titans strolling, from one to the next, the next place, then one put
## on the team. With a made-up save, never the player's. On a hidden screen, from the repo root (drawn frame by frame, so it takes long):
##   xvfb-run -a -s "-screen 0 1366x1024x24" godot --path . --display-driver x11 --rendering-driver opengl3 --audio-driver Dummy \
##     --resolution 1366x1024 --fixed-fps 20 --write-movie land.avi --script tests/dex/film_land.gd -- [--part walk|swap]

const TEAM: Array[Array] = [["blazehound", 14, "Zorb"], ["bubbo", 9, ""], ["thornbeast", 12, ""], ["zaplet", 8, "Quix"], ["drageen", 11, ""], ["frostfang", 10, ""],
	["cinderpup", 5, ""], ["cinderpup", 3, "Pip"], ["magmaw", 12, ""], ["coalcub", 4, ""], ["emberclaw", 21, "Rex"],
	["mossling", 3, ""], ["pebblump", 4, ""], ["vinelet", 5, "Leafy"], ["sparkit", 4, ""], ["gustling", 5, ""], ["galeforce", 14, ""]]


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var part: String = args[args.find("--part") + 1] if args.has("--part") else ""
	var raw: Array = []
	for i: int in TEAM.size():
		raw.append({"uid": "u%d" % i, "id": TEAM[i][0], "nickname": TEAM[i][2], "level": TEAM[i][1], "xp": 0, "hurt": 0})
	var save: GameSave = GameSave.of(root)
	save.use_file("user://tests/film-land.json")
	save.set_field("fighters", raw)
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("dex")
	var dex: TitanDex = current_scene as TitanDex
	dex.land.fades = true
	if part != "swap":
		await _wait(3.5)
		for i: int in 2:
			await _press(JOY_BUTTON_DPAD_RIGHT, 1.0)
		await _press(JOY_BUTTON_RIGHT_SHOULDER, 3.0)
	if part != "walk":
		await _press(JOY_BUTTON_DPAD_UP, 0.1)
		dex.land.go_to_titan("u6")
		await _wait(1.0)
		await _press(JOY_BUTTON_A, 2.0)
		await _press(JOY_BUTTON_A, 1.2)
		await _press(JOY_BUTTON_DPAD_RIGHT, 0.8)
		await _press(JOY_BUTTON_A, 2.0)
		await _press(JOY_BUTTON_B, 2.0)
	quit()


func _press(button: JoyButton, then: float) -> void:
	for down: bool in [true, false]:
		var event := InputEventJoypadButton.new()
		event.button_index = button
		event.pressed = down
		Input.parse_input_event(event)
		await process_frame
	await _wait(then)


func _wait(seconds: float) -> void:
	await create_timer(seconds).timeout
