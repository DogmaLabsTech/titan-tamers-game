extends SceneTree
## Stills of the Controls page with each kind of controller, a changed layout, the list for touch and keyboard, the pause
## in a fight and the view with the triggers held, on a made-up save (never the player's):
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --audio-driver Dummy --display-driver x11 --rendering-driver opengl3 \
##     --rendering-method gl_compatibility --resolution 1920x1080 --fixed-fps 30 --script tests/game/capture_controls.gd -- --out <folder>
## --pages: only the pages.

const SAVE: String = '{"version": 1, "titans": [], "coins": 120, "balls": 3, "badges": ["first"], "bag": {"potion": 2}, "fighters": [{"uid": "u0", "id": "blazehound", "nickname": "Zorb", "level": 6, "xp": 40, "hurt": 9}, {"uid": "u1", "id": "cinderpup", "nickname": "Quix", "level": 5, "xp": 10, "hurt": 0}]}'

var out: String
var tag: String
var file: String


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	out = args[args.find("--out") + 1]
	DirAccess.make_dir_recursive_absolute(out)
	tag = "%dx%d" % [root.size.x, root.size.y]
	file = "user://tests/%s/capture-controls.json" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var f: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	f.store_string(SAVE)
	f.close()
	GameSave.of(root).use_file(file)
	GameAudio.of(root).use_settings_file(file.get_base_dir().path_join("capture-controls-settings.json"))
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	await _wait(30)
	var story: StoryScreen = current_scene as StoryScreen
	var menu: PauseMenu = story.get_node("PauseMenu") as PauseMenu
	var controls: GameInput = GameInput.of(root)
	controls.last_kind = GameInput.CONTROLLER
	controls.kind_changed.emit(GameInput.CONTROLLER)
	menu.open()
	await _wait(20)
	await _shot("home")
	menu.push(PauseControls.make(menu), "Controls")
	var page: PauseControls = menu.stack[-1] as PauseControls
	for family: String in PadLayout.FAMILIES:
		PadLayout.seen = family
		controls.use_buttons()
		for place: Array in PadLayout.PLACES:
			page.show_place(place[0])
			await _wait(14)
			await _shot("%s-%s" % [family, place[0]])
	page.show_place(PadLayout.TOWN)
	page.board.tags["x"].grab_focus()
	await _wait(4)
	page._on_picked("x")
	await _wait(4)
	await _shot("waiting")
	page._trade("up")
	await _wait(10)
	await _shot("changed")
	page.put_back()
	page.show_way("keyboard")
	await _wait(8)
	await _shot("keyboard")
	page.show_way("touch")
	await _wait(8)
	await _shot("touch")
	PadLayout.seen = PadLayout.XBOX
	controls.use_buttons()
	menu.close()
	if not args.has("--pages"):
		await _wait(20)
		await _shot("view-usual")
		var rig: ShoulderRig = story.camera().rig
		var town: TownButtons = story.get_node("TownButtons") as TownButtons
		town.set_process(false)
		for way: Array in [["closer", 1.0], ["wider", -1.0]]:
			rig.zoom = way[1]
			await _wait(45)
			await _shot("view-" + str(way[0]))
		rig.zoom = 0.0
		var life: BattleLife = story.get_node("BattleLife") as BattleLife
		var foe: Array[Fighter] = [Fighter.make(GameTitans.of(root), "bubbo", 4)]
		life.start_fight(foe, false, "A wild Bubbo!")
		await _wait(20)
		if life.fight.show_playing() != null:
			life.fight.skip_show()
		await _wait(110)
		await _shot("fight")
		var quick: FightButtons = life.fight.get_node("FightButtons") as FightButtons
		quick._do(FightButtons.TYPES)
		await _wait(20)
		await _shot("fight-types")
		life.fight._close_popup()
		await _wait(6)
		var pause: FightPause = FightPause.open(life.fight)
		await _wait(6)
		await _shot("fight-pause")
		pause.close()
		await _wait(3)
	for suffix: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)
	quit(0)


func _wait(frames: int) -> void:
	# Only what is kept is drawn: the frames in between cost nothing.
	RenderingServer.render_loop_enabled = false
	for i: int in frames:
		await process_frame


func _shot(shot: String) -> void:
	RenderingServer.render_loop_enabled = true
	for i: int in 3:
		await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(out.path_join("%s-%s.png" % [tag, shot]))
