extends SceneTree
## Stills of Glimmerland, the page of one of the player's own and the question who trades places, on a made-up save (never the
## player's). On a hidden screen, from the repo root:
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --rendering-driver opengl3 --audio-driver Dummy \
##     --resolution 1920x1080 --fixed-fps 30 --script tests/dex/capture_land.gd -- --out <folder> [--shots land,nature,page,join,...]
## Shots: land (as it opens), a corner's type, "picked" (a controller's highlight), "page", "join", "leave", "one" (a player with one titan),
## "many" (a crowd of 60), "book", "kind" (a kind's page in the book), "catch" (the card at the end of a catch, the team full). Prints what a frame of each corner costs.

const TEAM: Array[Array] = [["blazehound", 14, "Zorb", 0], ["bubbo", 9, "", 12], ["thornbeast", 12, "", 0], ["zaplet", 8, "Quix", 0], ["diamondhead", 11, "", 0], ["frostfang", 10, "", 999]]
const HOME: Array[Array] = [["cinderpup", 5, "", 0], ["cinderpup", 3, "Pip", 0], ["magmaw", 12, "", 0], ["coalcub", 4, "", 0], ["emberclaw", 21, "Rex", 0], ["magmite", 3, "", 0],
	["driplet", 4, "", 0], ["splashfin", 11, "", 0], ["frostnip", 5, "Snow", 0], ["gnashor", 13, "", 0], ["abyssa", 24, "", 0], ["tsunamaw", 26, "", 0],
	["mossling", 3, "", 0], ["pebblump", 4, "", 999], ["vinelet", 5, "Leafy", 0], ["rockcor", 7, "", 0], ["grovecolossus", 31, "", 0], ["boulderback", 12, "", 0], ["rooktan", 22, "", 0],
	["sparkit", 4, "", 0], ["gustling", 5, "", 0], ["voltjaw", 12, "", 0], ["galeforce", 14, "", 0], ["stormzilla", 25, "", 0],
	["drageen", 9, "", 0], ["hackeen", 10, "", 0], ["cristallord", 16, "", 0], ["diamondknite", 22, "", 0], ["obsidraan", 40, "", 0]]

var out: String
var tag: String


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	out = _arg("--out", "user://land")
	DirAccess.make_dir_recursive_absolute(out)
	tag = "%dx%d" % [root.size.x, root.size.y]
	GameRouter.of(root).fade_time = 0.0
	for shot: String in _arg("--shots", "land,page,join").split(","):
		await _take(shot)
	quit()


func _take(shot: String) -> void:
	var list: Array[Array] = TEAM.duplicate()
	if shot == "one":
		list = [["cinderpup", 5, "", 0]]
	else:
		list.append_array(HOME)
	if shot == "many":
		for k: int in 25:
			list.append(["cinderpup" if k % 2 == 0 else "magmaw", 3 + k, "", 0])
	var raw: Array = []
	for i: int in list.size():
		raw.append({"uid": "u%d" % i, "id": list[i][0], "nickname": list[i][2], "level": list[i][1], "xp": 0, "hurt": list[i][3]})
	var save: GameSave = GameSave.of(root)
	save.use_file("user://tests/capture-land.json")
	save.set_field("fighters", raw)
	if shot == "catch":
		await _catch(save)
		return
	var router: GameRouter = GameRouter.of(root)
	await router.go(GameRouter.MENU)
	await router.go("dex")
	await _wait(4)
	var dex: TitanDex = current_scene as TitanDex
	dex.land.fades = false
	if LandLook.CORNERS.has(shot):
		dex.land.go_to(shot)
	match shot:
		"picked":
			for k: int in 2:
				_press(JOY_BUTTON_DPAD_RIGHT)
				await _wait(6)
		"page":
			dex.open_own("u6")
		"join":
			dex.open_own("u6")
			dex.ask_swap("u6")
		"leave":
			dex.open_own("u1")
			dex.ask_swap("u1")
		"book":
			dex.show_book()
		"kind":
			dex.show_book()
			dex.open_titan("cinderpup")
	await _keep(shot)


func _catch(save: GameSave) -> void:
	var party: Party = Party.open(save, GameTitans.of(root))
	var wild: Array[Fighter] = [Fighter.make(party.titans, "mossling", 6)]
	var fight := BattleScreen.new()
	root.add_child(fight)
	fight.begin(Battle.start(party, wild, false, 3), "A wild Mossling!")
	await _wait(3)
	fight.skip_show()
	await _wait(10)
	party.fighters.append(wild[0])
	fight.battle.outcome = "caught"
	fight.battle.phase = Battle.Phase.OVER
	fight._show_end()
	await _keep("catch")
	fight.queue_free()


func _keep(shot: String) -> void:
	await _wait(75 if shot not in ["join", "leave"] else 60)
	print(shot, ": triangles ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME), ", draw calls ",
			RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME))
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(out.path_join("%s-%s.png" % [tag, shot]))
	print("saved ", shot)


func _press(button: JoyButton) -> void:
	for down: bool in [true, false]:
		var event := InputEventJoypadButton.new()
		event.button_index = button
		event.pressed = down
		Input.parse_input_event(event)


## (Drawn only at the end: without a graphics card drawing takes long.)
func _wait(frames: int) -> void:
	for i: int in frames:
		RenderingServer.render_loop_enabled = i >= frames - 12
		await process_frame
