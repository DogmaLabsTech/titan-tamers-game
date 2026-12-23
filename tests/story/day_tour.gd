extends SceneTree
## One whole day in Story Mode, sped up, for the day video and the day's speed profile: the tamer
## stands at the crossing in the middle of town (lamps, houses and the well in view) from noon
## through the evening, dusk (the lamps and windows light up), the night and dawn, back to noon.
## Not a test (the check does not run it); run it on a hidden screen,
## from the repo root.
##
## Video frames (then ffmpeg, see docs/how-it-works.md):
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 \
##     --resolution 1366x1024 --fixed-fps 30 --write-movie <dir>/frame.png --script tests/story/day_tour.gd
## Profile (prints frame-time numbers as JSON at the end, the day and the night apart):
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 \
##     --resolution 1366x1024 --script tests/story/day_tour.gd -- --profile
## `-- --seconds <n>` sets how long the whole day lasts (default 48).

const SECONDS: float = 48.0
const START: float = 0.46
## Where the tamer stands: just south of the crossing, so the camera sees both paths.
const STAND: Vector3 = Vector3(0.0, 0.0, 1.5)

## Frame times, by day (the night light off) and by night.
var _gpu: Dictionary[String, PackedFloat64Array] = {"day": PackedFloat64Array(), "night": PackedFloat64Array()}
var _draw_calls: Dictionary[String, int] = {"day": 0, "night": 0}
var _primitives: Dictionary[String, int] = {"day": 0, "night": 0}
var _clock: float = 0.0


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var profiling: bool = "--profile" in args
	var seconds: float = SECONDS
	var asked: int = args.find("--seconds")
	if asked >= 0:
		var given: String = args[asked + 1] if asked + 1 < args.size() else ""
		if not given.is_valid_float() or float(given) <= 0.0:
			push_error("day_tour: --seconds needs a number above 0 (got '%s')" % given)
			quit(1)
			return
		seconds = float(given)
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	var screen: StoryScreen = current_scene as StoryScreen
	screen.tamer().place_at(STAND)
	screen.camera().snap()
	var day: DayCycle = screen.get_node("World/DayCycle") as DayCycle
	day.day_length = seconds
	day.time = START
	day.apply()
	if profiling:
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
		RenderingServer.viewport_set_measure_render_time(root.get_viewport_rid(), true)
	var until: float = _clock + seconds
	while _clock < until:
		await process_frame
		if profiling:
			_measure("night" if day.night() > 0.01 else "day")
	if profiling:
		print(JSON.stringify(_summary()))
	quit(0)


func _process(delta: float) -> bool:
	_clock += delta
	return false


func _measure(part: String) -> void:
	_gpu[part].append(RenderingServer.viewport_get_measured_render_time_gpu(root.get_viewport_rid()))
	_draw_calls[part] = maxi(_draw_calls[part], int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)))
	_primitives[part] = maxi(_primitives[part], int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)))


func _summary() -> Dictionary:
	var out: Dictionary = {"size": "%dx%d" % [root.size.x, root.size.y], "gpu": RenderingServer.get_video_adapter_name()}
	for part: String in _gpu:
		var sorted: PackedFloat64Array = _gpu[part].duplicate()
		sorted.sort()
		var total: float = 0.0
		for v: float in sorted:
			total += v
		var n: int = sorted.size()
		out[part] = {
			"frames": n,
			"render_gpu_ms": {
				"mean": snappedf(total / maxf(n, 1), 0.01),
				"p95": snappedf(sorted[int(n * 0.95)], 0.01) if n > 0 else 0.0,
				"max": snappedf(sorted[n - 1], 0.01) if n > 0 else 0.0,
			},
			"max_draw_calls": _draw_calls[part],
			"max_primitives": _primitives[part],
		}
	return out
