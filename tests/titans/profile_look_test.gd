extends SceneTree
## Speed profile of the look test (scenes/titans/look_test.tscn) with the camera turning slowly, the
## way tests/dex/profile_dex_model.gd measures the Titan-dex. Not a test (the check does not run
## it); run it on a hidden screen, from the repo root:
##   env -u WAYLAND_DISPLAY xvfb-run -a -s "-screen 0 1366x1024x24" godot --path . --display-driver x11 --rendering-driver opengl3 \
##     --resolution 1366x1024 --script tests/titans/profile_look_test.gd
## Prints one JSON line: GPU and CPU frame time (mean, 95th percentile, worst), the mean GPU time
## in each eighth of the camera's turn (to find a slow view), and the most draw calls, triangles and
## video memory seen in a frame. Budget (docs/art-style.md): 3 ms GPU
## at 1366x1024.

## Frames to wait after opening (the first frames build shaders and plant the grass).
const WARMUP: int = 90
const FRAMES: int = 540


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var look: LookTest = (load("res://scenes/titans/look_test.tscn") as PackedScene).instantiate() as LookTest
	root.add_child(look)
	RenderingServer.viewport_set_measure_render_time(root.get_viewport_rid(), true)
	for i: int in WARMUP:
		await process_frame
	var frame_ms: PackedFloat64Array = []
	var gpu_ms: PackedFloat64Array = []
	var by_view: Array[PackedFloat64Array] = []
	by_view.resize(8)
	var draw_calls: int = 0
	var primitives: int = 0
	var video_mb: float = 0.0
	for i: int in FRAMES:
		# One full turn of the camera over the measured frames, whatever the frame rate, so every
		# eighth of the turn is sampled the same number of times.
		var angle: float = 360.0 * i / FRAMES
		look.set_orbit(angle)
		var started: int = Time.get_ticks_usec()
		await process_frame
		frame_ms.append((Time.get_ticks_usec() - started) / 1000.0)
		var gpu: float = RenderingServer.viewport_get_measured_render_time_gpu(root.get_viewport_rid())
		gpu_ms.append(gpu)
		by_view[int(angle / 45.0) % 8].append(gpu)
		draw_calls = maxi(draw_calls, int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)))
		primitives = maxi(primitives, int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)))
		video_mb = maxf(video_mb, Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0)
	print(JSON.stringify({
		"scene": "look_test", "size": "%dx%d" % [root.size.x, root.size.y], "gpu": RenderingServer.get_video_adapter_name(),
		"gpu_ms": _stats(gpu_ms), "gpu_ms_by_view": by_view.map(_mean), "frame_ms": _stats(frame_ms), "max_draw_calls": draw_calls,
		"max_triangles": primitives, "video_mb": snappedf(video_mb, 0.1),
	}))
	quit(0)


## Mean of the values to two places (null when there are none, so an unsampled view never reads as 0).
func _mean(values: PackedFloat64Array) -> Variant:
	if values.is_empty():
		return null
	var total: float = 0.0
	for v: float in values:
		total += v
	return snappedf(total / values.size(), 0.01)


func _stats(values: PackedFloat64Array) -> Dictionary:
	var sorted: PackedFloat64Array = values.duplicate()
	sorted.sort()
	var total: float = 0.0
	for v: float in sorted:
		total += v
	return {"mean": snappedf(total / sorted.size(), 0.01), "p95": snappedf(sorted[int(sorted.size() * 0.95)], 0.01),
		"max": snappedf(sorted[-1], 0.01)}
