extends SceneTree
## A scripted visit to the main menu, for a frame-time profile, a video or a still of it. Not a
## test (tests/check.sh does not run it); run it from the repo root on a hidden screen (xvfb-run).
##
## Profile (prints frame-time numbers as JSON at the end: the opening, the intro and the menu idling
## apart; the first frames are left out, so the opening's numbers start part way in):
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 \
##     --resolution 1366x1024 --script scripts/menu/menu_tour.gd -- --profile
## Video frames (the opening and intro, the menu idling, all five modes by the arrow keys, then by
## swiping, a tap that brings Rip a Pack to the front, a second that opens it, Back):
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 \
##     --resolution 1366x1024 --fixed-fps 30 --write-movie <dir>/frame.png --script scripts/menu/menu_tour.gd
## then: ffmpeg -framerate 30 -i <dir>/frame%08d.png -i <dir>/frame.wav -c:v libx264 -pix_fmt yuv420p -shortest out.mp4
## A still (the window as it is `--at` seconds after the game starts, opening and intro included):
##   xvfb-run ... --resolution 1920x1080 --fixed-fps 30 --script scripts/menu/menu_tour.gd -- --still <file.png> --at 8
## Any run: --collection <id,id,...> swaps the player's save for a made-up collection (read from a
## file that does not exist, kept in memory only, never written); `--collection ,` is a fresh save
## with no titans. The menu itself does not show the player's titans, so it changes nothing you
## see there; give it for any capture anyway, so the run never holds the player's own save.

const IDLE_SECONDS: float = 6.0
## The first frames compile shaders: they are left out of the numbers.
const SKIP_FRAMES: int = 30
## The video runs with --fixed-fps 30, so every frame is 1/30 s of game time.
const VIDEO_FPS: int = 30

var _frame_ms: PackedFloat64Array = []
var _cpu_ms: PackedFloat64Array = []
var _gpu_ms: PackedFloat64Array = []
var _draw_calls: int = 0
var _primitives: int = 0


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var router: GameRouter = GameRouter.of(root)
	_use_collection()
	if "--profile" in OS.get_cmdline_user_args():
		await _profile(router)
	elif not _arg("--still").is_empty():
		await _still(router)
	else:
		await _video(router)
	quit(0)


func _arg(name: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else ""


func _use_collection() -> void:
	var ids: String = _arg("--collection")
	if ids.is_empty():
		return
	var save: GameSave = GameSave.of(root)
	save.use_file("user://menu-tour-made-up-save.json")
	for id: String in ids.split(",", false):
		save.add_titan(id)


func _still(router: GameRouter) -> void:
	await router.go(GameRouter.MENU)
	var at: float = maxf(_arg("--at").to_float(), 0.1)
	await _seconds(at)
	var image: Image = root.get_texture().get_image()
	var error: Error = image.save_png(_arg("--still"))
	if error != OK:
		push_error("menu_tour: could not save the still (%s)" % error_string(error))


func _profile(router: GameRouter) -> void:
	router.fade_time = 0.0
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	RenderingServer.viewport_set_measure_render_time(root.get_viewport_rid(), true)
	await router.go(GameRouter.MENU)
	var menu: MainMenu = current_scene as MainMenu
	for i: int in SKIP_FRAMES:
		await process_frame
	# The opening (camera in the sky, first time only) apart from the tile intro after it.
	while menu.is_opening_playing():
		await _measured_frame()
	var opening: Dictionary = _summary()
	_reset()
	while menu.is_intro_playing():
		await _measured_frame()
	var intro: Dictionary = _summary()
	_reset()
	var until: int = Time.get_ticks_msec() + int(IDLE_SECONDS * 1000.0)
	while Time.get_ticks_msec() < until:
		await _measured_frame()
	print(JSON.stringify({"opening": opening, "intro": intro, "idle": _summary()}))


func _measured_frame() -> void:
	var started: int = Time.get_ticks_usec()
	await process_frame
	_measure(started)


func _reset() -> void:
	_frame_ms.clear()
	_cpu_ms.clear()
	_gpu_ms.clear()
	_draw_calls = 0
	_primitives = 0


func _video(router: GameRouter) -> void:
	await router.go(GameRouter.MENU)
	var menu: MainMenu = current_scene as MainMenu
	await _seconds(MainMenu.OPENING_TIME + MainMenu.INTRO_TIME + 1.0)
	# Through all five modes with the arrow keys (the first press only shows the highlight), round
	# to Story Mode again.
	_key(KEY_UP)
	await _seconds(0.6)
	for i: int in 5:
		_key(KEY_RIGHT)
		await _seconds(0.9)
	await _seconds(0.6)
	# Then by swiping: left twice, right three times (round the end to Upload a Titan).
	for dx: float in [-1.0, -1.0, 1.0, 1.0, 1.0]:
		await _swipe(menu, dx * MainMenu.slot_offset(1.0))
		await _seconds(0.8)
	# A tap on a grey card brings it to the front; a second tap opens it. Then Back.
	var pack: Button = menu.tiles()[2]
	await _tap(pack)
	await _seconds(1.0)
	await _tap(pack)
	await _seconds(2.0)
	await router.back()
	await _seconds(2.5)


func _key(key: Key) -> void:
	for pressed: bool in [true, false]:
		var event := InputEventKey.new()
		event.physical_keycode = key
		event.keycode = key
		event.pressed = pressed
		Input.parse_input_event(event)


## A finger swipe along the row, `dx` layout pixels, over about a third of a second.
func _swipe(menu: MainMenu, dx: float) -> void:
	var from: Vector2 = _centre(menu.front_card())
	var to: Vector2 = from + root.get_final_transform().basis_xform(Vector2(dx, 0.0))
	var down := InputEventScreenTouch.new()
	down.position = from
	down.pressed = true
	Input.parse_input_event(down)
	var steps: int = 10
	for i: int in steps:
		await process_frame
		var move := InputEventScreenDrag.new()
		move.position = from.lerp(to, float(i + 1) / steps)
		move.relative = (to - from) / steps
		Input.parse_input_event(move)
	await process_frame
	var up := InputEventScreenTouch.new()
	up.position = to
	Input.parse_input_event(up)


func _tap(control: Control) -> void:
	var at: Vector2 = _centre(control)
	for pressed: bool in [true, false]:
		var touch := InputEventScreenTouch.new()
		touch.position = at
		touch.pressed = pressed
		Input.parse_input_event(touch)
		await _seconds(0.1)


func _seconds(seconds: float) -> void:
	for i: int in maxi(int(seconds * VIDEO_FPS), 1):
		await process_frame


func _centre(control: Control) -> Vector2:
	return root.get_final_transform() * control.get_global_transform_with_canvas() * (control.size / 2.0)


func _measure(started: int) -> void:
	_frame_ms.append((Time.get_ticks_usec() - started) / 1000.0)
	var rid: RID = root.get_viewport_rid()
	_cpu_ms.append(RenderingServer.viewport_get_measured_render_time_cpu(rid))
	_gpu_ms.append(RenderingServer.viewport_get_measured_render_time_gpu(rid))
	_draw_calls = maxi(_draw_calls, int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)))
	_primitives = maxi(_primitives, int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)))


## Mean, 95th percentile and worst.
func _stats(values: PackedFloat64Array) -> Dictionary:
	var sorted: PackedFloat64Array = values.duplicate()
	sorted.sort()
	var total: float = 0.0
	for v: float in sorted:
		total += v
	var n: int = sorted.size()
	return {
		"mean": snappedf(total / maxf(n, 1), 0.01),
		"p95": snappedf(sorted[int(n * 0.95)], 0.01) if n > 0 else 0.0,
		"max": snappedf(sorted[n - 1], 0.01) if n > 0 else 0.0,
	}


func _summary() -> Dictionary:
	return {
		"size": "%dx%d" % [root.size.x, root.size.y],
		"renderer": RenderingServer.get_current_rendering_method(),
		"gpu": RenderingServer.get_video_adapter_name(),
		"frames": _frame_ms.size(),
		"frame_ms": _stats(_frame_ms),
		"render_cpu_ms": _stats(_cpu_ms),
		"render_gpu_ms": _stats(_gpu_ms),
		"max_draw_calls": _draw_calls,
		"max_primitives": _primitives,
	}
