extends SceneTree
## Stills of the Titan-dex with a made-up collection (never the player's save), several in one run.
## Run on a hidden screen, from the repo root:
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --audio-driver Dummy --resolution 1920x1080 \
##     --fixed-fps 30 --script tests/dex/capture_dex.gd -- --out <folder> [--shots grid,picked,low,blazehound,magmaw] [--film] [--all]
## Writes <folder>/<size>-<shot>.png. A shot is "grid", "picked" (a controller's highlight on the second card), "low"
## (scrolled down), "empty" (nothing caught) or a titan's id (its page), with a tab after it if you like (blazehound-home). --all: every titan is caught.
## --film: how it moves, small pictures 1/15 s apart: opening the dex, opening a titan. --film-page: turning the page, "Say hi!".

## The made-up collection: a few of each kind, with one of the drawn titans and a half-caught line.
const CAUGHT: PackedStringArray = ["cinderpup", "blazehound", "driplet", "bubbo", "mossling", "pebblump", "zaplet", "sparkit", "rockcor", "diamondhead", "drageen"]
## Frames for a page's cards to spring into place.
const DEAL: int = 60

var out: String
var tag: String
var failed: bool = false


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	out = _arg("--out", "")
	if out.is_empty():
		push_error("capture_dex: give -- --out <folder>")
		quit(1)
		return
	DirAccess.make_dir_recursive_absolute(out)
	tag = "%dx%d" % [root.size.x, root.size.y]
	var shots: PackedStringArray = _arg("--shots", "grid,picked,blazehound,magmaw").split(",")
	var save: GameSave = GameSave.of(root)
	# A file that does not exist: a fresh, empty collection that is never written.
	save.use_file("user://tests/capture-dex-never-written.json")
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go(GameRouter.MENU)
	if shots.has("empty"):
		await router.go("dex")
		await _wait(60)
		await _shot("empty")
		await router.go(GameRouter.MENU)
	var ids: PackedStringArray = CAUGHT
	if "--all" in OS.get_cmdline_user_args():
		ids = []
		for t: GameTitans.Titan in GameTitans.of(root).all():
			ids.append(t.id)
	for id: String in ids:
		save.add_titan(id, "")
	# Two badges: three places are open, the others are not.
	save.set_field("badges", ["first", "tide"])
	await router.go("dex")
	if "--film" in OS.get_cmdline_user_args():
		await _film("open", 14)
	var dex: TitanDex = current_scene as TitanDex
	await _wait(DEAL)
	if "--film" in OS.get_cmdline_user_args():
		dex.open_titan("blazehound")
		await _film("titan", 14)
		quit(1 if failed else 0)
		return
	if "--film-page" in OS.get_cmdline_user_args():
		dex.open_titan("blazehound")
		await _wait(30)
		dex.detail.turn_page(-1)
		await _film("turn", 14)
		dex.detail.turn_page(1)
		await _wait(30)
		dex.detail.turn_page(1)
		await _wait(30)
		dex.detail.turn_page(-1)
		await _wait(30)
		dex.detail.model_view().hello()
		await _film("hello", 27)
		quit(1 if failed else 0)
		return
	for shot: String in shots:
		match shot:
			"empty":
				continue
			"grid":
				pass
			"picked":
				for press: int in 2:
					_press(JOY_BUTTON_DPAD_RIGHT)
					await _wait(4)
				await _wait(16)
			"low":
				dex.scroll.scroll_vertical = 620
				await _wait(DEAL)
			_:
				# A titan's page, or one tab of it ("cinderpup-home").
				var tab: String = shot.get_slice("-", 1) if shot.contains("-") else "about"
				dex.open_titan(shot.get_slice("-", 0))
				if tab != "about":
					dex.detail.open_tab(tab, 0.0)
				await _wait(75)
		await _shot(shot)
		dex.detail.close()
		await _wait(2)
	quit(1 if failed else 0)


func _press(button: JoyButton) -> void:
	for down: bool in [true, false]:
		var event := InputEventJoypadButton.new()
		event.button_index = button
		event.pressed = down
		Input.parse_input_event(event)


## (Nothing is drawn meanwhile but the last few frames: drawing without a graphics card takes long.)
func _wait(frames: int) -> void:
	for i: int in frames:
		RenderingServer.render_loop_enabled = i >= frames - 4
		await process_frame


func _film(name: String, pictures: int) -> void:
	for i: int in pictures:
		await _shot("film-%s-%02d" % [name, i], 0.5)
		await process_frame


func _shot(name: String, scale: float = 1.0) -> void:
	await RenderingServer.frame_post_draw
	var image: Image = root.get_texture().get_image()
	if scale != 1.0:
		image.resize(roundi(image.get_width() * scale), roundi(image.get_height() * scale), Image.INTERPOLATE_LANCZOS)
	var path: String = out.path_join("%s-%s.png" % [tag, name])
	var err: Error = image.save_png(path)
	if err != OK:
		push_error("capture_dex: could not save %s (%s)" % [path, error_string(err)])
		failed = true
		return
	print("saved ", path)
