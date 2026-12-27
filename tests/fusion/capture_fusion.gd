extends SceneTree
## Stills and films of the Fusion Lab's screen with a made-up save (never the player's).
## Run on a hidden screen (never on the real desktop), from the repo root:
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --audio-driver Dummy --resolution 1920x1080 \
##     --fixed-fps 30 --script tests/fusion/capture_fusion.gd -- --out <folder> [--mix hailjaw] [--have driplet,magmite] [--shots open,show,result]
##     [--coins 400] [--film]
## Writes <folder>/<size>-<mix>-<shot>.png; with --film every frame of a fusion as <folder>/f-0000.jpg and on.

const SAVE: String = "user://tests/capture-fusion.json"

var out: String
var mix: String


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	out = _arg("--out", "")
	mix = _arg("--mix", "sizzlet")
	if out.is_empty():
		push_error("capture_fusion: give -- --out <folder>")
		quit(1)
		return
	DirAccess.make_dir_recursive_absolute(out)
	DirAccess.make_dir_recursive_absolute("user://tests")
	DirAccess.remove_absolute(ProjectSettings.globalize_path(SAVE))
	var save: GameSave = GameSave.of(root)
	save.use_file(SAVE)
	var party: Party = Party.open(save, GameTitans.of(root))
	party.fighters.clear()
	for id: String in _arg("--have", "driplet,magmite,cinderpup,mossling").split(","):
		party.fighters.append(Fighter.make(party.titans, id, 12))
	party.coins = int(_arg("--coins", "410"))
	party.badges.append("first")
	party.persist()
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go(GameRouter.MENU)
	await router.go("fusion")
	var screen: FusionScreen = current_scene as FusionScreen
	screen.choose(party.titans.get_titan(mix))
	var film: bool = "--film" in OS.get_cmdline_user_args()
	if film:
		await _film(screen)
		quit()
		return
	await _wait(45)
	var shots: PackedStringArray = _arg("--shots", "open,show,result").split(",")
	if shots.has("open"):
		await _shot("open")
	if shots.has("show") or shots.has("result"):
		screen.fuse.pressed.emit()
		if screen.show == null:
			push_error("capture_fusion: nothing was fused: " + FusionRules.problem(screen.party, screen.chosen))
			quit(1)
			return
		if shots.has("show"):
			RenderingServer.render_loop_enabled = false
			while screen.show.time < 5.9:
				await process_frame
			await _shot("show")
		RenderingServer.render_loop_enabled = false
		while screen.show != null:
			await process_frame
		RenderingServer.render_loop_enabled = true
		await _wait(30)
		await _shot("result")
	quit()


## Opens, waits a moment, fuses, and closes the result.
func _film(screen: FusionScreen) -> void:
	await _wait(45)
	var tail: int = -1
	for i: int in 420:
		if i == 54:
			screen.fuse.pressed.emit()
		await process_frame
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_jpg("%s/f-%04d.jpg" % [out, i], 0.92)
		if i > 60 and screen.show == null and tail < 0:
			tail = i + 70
		if i == tail:
			return


func _wait(frames: int) -> void:
	for i: int in frames:
		await process_frame


func _shot(name: String) -> void:
	RenderingServer.render_loop_enabled = true
	await _wait(2)
	await RenderingServer.frame_post_draw
	var path: String = "%s/%dx%d-%s-%s.png" % [out, root.size.x, root.size.y, mix, name]
	root.get_texture().get_image().save_png(path)
	print("saved ", path)
