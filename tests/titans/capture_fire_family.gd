extends SceneTree
## Pictures of the fire family in the game, with a made-up save (never the player's): two of them
## wandering the wild area (in place of the first wild wanderers) and a fight of the save's starter
## (Cinderpup) against a wild Magmaw. Run on a hidden screen, from the repo root:
##   env -u WAYLAND_DISPLAY xvfb-run -a -s "-screen 0 1366x1024x24" godot --path . --display-driver x11 --rendering-driver opengl3 --audio-driver Dummy --resolution 1366x1024 \
##     --fixed-fps 30 --script tests/titans/capture_fire_family.gd -- --out <folder> \
##     [--wild <id>,<id>] [--theirs <id>]
## Saves wild.png, fight.png and fight-attack.png in the folder.

var out: String = "user://fire-family-shots"


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var wild: PackedStringArray = _arg(args, "--wild", "coalcub,magmite").split(",")
	var theirs: String = _arg(args, "--theirs", "magmaw")
	out = _arg(args, "--out", out)
	DirAccess.make_dir_recursive_absolute(out)
	var save: GameSave = GameSave.of(root)
	for suffix: String in ["", ".bak"]:
		DirAccess.remove_absolute("user://tests/capture/fire-family-save.json" + suffix)
	save.use_file("user://tests/capture/fire-family-save.json")
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	await _wait(30)
	var screen: StoryScreen = current_scene as StoryScreen
	var life: BattleLife = screen.get_node("BattleLife") as BattleLife
	var tamer: Tamer = screen.tamer()
	var titans: GameTitans = GameTitans.of(root)
	var first: Node3D = life.wild.wanderers[0]["node"]
	for i: int in mini(wild.size(), life.wild.wanderers.size()):
		var was: Node3D = life.wild.wanderers[i]["node"]
		was.visible = false
		var figure: TitanFigure = TitanFigure.make(titans.get_titan(wild[i]), WildLife.TALL)
		figure.position = first.position + Vector3(1.6 * i - 0.8, 0.0, -0.6 * i)
		figure.position.y = WildLayout.height(figure.position.x, figure.position.z)
		life.wild.add_child(figure)
	tamer.place_at(first.position + Vector3(0.0, 0.3, 3.2))
	screen.camera().snap()
	await _wait(40)
	_shot("wild")
	life.start_fight([Fighter.make(titans, theirs, 9)] as Array[Fighter], false, "A wild %s!" % titans.get_titan(theirs).name)
	await _wait(40)
	_shot("fight")
	var fight: BattleScreen = life.fight
	fight.battle.play(0)
	await _wait(14)
	_shot("fight-attack")
	quit(0)


func _arg(args: PackedStringArray, flag: String, fallback: String) -> String:
	var i: int = args.find(flag)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _wait(frames: int) -> void:
	for i: int in frames:
		await process_frame


func _shot(name: String) -> void:
	root.get_texture().get_image().save_png(out.path_join(name + ".png"))
