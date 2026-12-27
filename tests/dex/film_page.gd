extends SceneTree
## A film (1366x1024: Movie Maker takes the game's own size) of one titan's page in the Titan-dex with its sound: the hologram is built, Glim tells about it, tab after tab. With a
## made-up collection, never the player's save. On a hidden screen, from the repo root (it is drawn frame by frame, so it may take long):
##   xvfb-run -a -s "-screen 0 1366x1024x24" godot --path . --display-driver x11 --rendering-driver opengl3 --audio-driver Dummy \
##     --resolution 1366x1024 --fixed-fps 30 --write-movie page.avi --script tests/dex/film_page.gd -- [--titan cinderpup] [--tabs about,power,home,grows] [--met]
## --met: Glim has said who it is before.

const CAUGHT: PackedStringArray = ["cinderpup", "blazehound", "driplet", "mossling", "zaplet"]


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	var save: GameSave = GameSave.of(root)
	save.use_file("user://tests/film-dex-never-written.json")
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	var titan: String = _arg("--titan", "cinderpup")
	for id: String in CAUGHT:
		save.add_titan(id, "")
	if not CAUGHT.has(titan):
		save.add_titan(titan, "")
	save.set_field("badges", ["first", "tide"])
	await router.go("dex")
	var dex: TitanDex = current_scene as TitanDex
	await _wait(1.0)
	if "--met" in OS.get_cmdline_user_args():
		dex.open_titan(titan)
		dex.detail.close()
		await _wait(0.4)
	dex.open_titan(titan)
	var first: bool = true
	for tab: String in _arg("--tabs", "about,power,home,grows").split(","):
		if not first or tab != "about":
			dex.detail.open_tab(tab, 0.35)
		first = false
		while dex.detail.guide().is_talking():
			await process_frame
		await _wait(0.6)
	dex.detail.model_view().hello()
	await _wait(2.2)
	quit()


func _wait(seconds: float) -> void:
	var gone: float = 0.0
	while gone < seconds:
		await process_frame
		gone += root.get_process_delta_time()
