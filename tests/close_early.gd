extends SceneTree
## A copy of the game that is closed while the main menu gets the first fight ready (test_close_early.gd starts it).
## Not a test by itself. A made-up save of its own, never the player's.

const FILE: String = "user://tests/close-early.json"
## So many of the fight's shaders are asked for when it is closed: FightWarm.begin then waits inside a second function.
const SHADERS: int = 5
const SECONDS: float = 60.0


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	ReadAhead.in_scripts = true
	DrawAhead.in_scripts = true
	FightWarm.in_scripts = true
	GameSave.of(root).use_file(FILE)
	await GameRouter.of(root).go("menu")
	# (Not as MainMenu: a script that names the menu's keeps it from going first, and then nothing is wrong.)
	var menu: Node = current_scene
	var end: int = Time.get_ticks_msec() + int(SECONDS * 1000.0)
	while FightWarm._looks.size() < SHADERS and Time.get_ticks_msec() < end:
		# Nobody is asked who plays, and the files are read when they are needed: this is about the closing alone.
		menu.set(&"_ask_who", false)
		GameRouter.of(root).ahead._to_get.clear()
		await process_frame
	print("CLOSED with %d shaders, running %s" % [FightWarm._looks.size(), FightWarm._running])
	quit(0)
