extends SceneTree
## Screenshot run: opens the menu (or a section), waits, saves what is on screen as a PNG and quits.
## Run on a hidden screen, from the repo root:
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --resolution 1920x1080 \
##     --fixed-fps 30 --script tools/capture.gd -- --out <file.png> [--section dex] [--frames 60] [--highlight]
## --highlight presses the controller's d-pad once first, so the controller highlight shows.
## It saves the window itself (the movie writer would save at the 1366x1024 base size only).

const DEFAULT_FRAMES: int = 60


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	if i >= 0 and i + 1 < args.size():
		return args[i + 1]
	return fallback


func _run() -> void:
	var out: String = _arg("--out", "")
	if out.is_empty():
		push_error("capture: give -- --out <file.png>")
		quit(1)
		return
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go(GameRouter.MENU)
	var section: String = _arg("--section", "")
	if not section.is_empty():
		await router.go(section)
	if "--highlight" in OS.get_cmdline_user_args():
		await process_frame
		var press := InputEventJoypadButton.new()
		press.button_index = JOY_BUTTON_DPAD_DOWN
		press.pressed = true
		Input.parse_input_event(press)
		var release := InputEventJoypadButton.new()
		release.button_index = JOY_BUTTON_DPAD_DOWN
		Input.parse_input_event(release)
	for i: int in int(_arg("--frames", str(DEFAULT_FRAMES))):
		await process_frame
	await RenderingServer.frame_post_draw
	var image: Image = root.get_texture().get_image()
	var err: Error = image.save_png(out)
	if err != OK:
		push_error("capture: could not save %s (%s)" % [out, error_string(err)])
		quit(1)
		return
	print("saved %s (%dx%d)" % [out, image.get_width(), image.get_height()])
	quit(0)
