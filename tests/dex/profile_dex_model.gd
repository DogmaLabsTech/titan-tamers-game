extends SceneTree
## Speed profile of the Titan-dex detail view with a 3D titan turning, one titan after another
## (each one with a model), with a made-up collection. Not a test (the check does not run it); run it on
## a hidden screen, from the repo root:
##   xvfb-run -a -s "-screen 0 1366x1024x24" godot --path . --display-driver x11 \
##     --resolution 1366x1024 --script tests/dex/profile_dex_model.gd
## (-- --titans sparkit,drageen measures only those.) Prints one JSON line per titan:
## GPU time of the whole screen and of the 3D view alone, CPU frame time, and the most draw calls,
## triangles and video memory seen in a frame. Compare with the iPad
## budget in docs/art-style.md (150 draw calls, 100k triangles, 3 ms
## of GPU time).

## Frames to wait after opening (the first frames load the model and build shaders).
const WARMUP: int = 60
const FRAMES: int = 240


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var ids: PackedStringArray = []
	for file: String in DirAccess.get_files_at("res://assets/titans/"):
		if file.get_extension() == "glb":
			ids.append(file.get_basename())
	var save: GameSave = GameSave.of(root)
	save.use_file("user://tests/profile-dex-never-written.json")  # never written: a made-up collection
	var args: PackedStringArray = OS.get_cmdline_user_args()
	if args.has("--titans"):
		ids = args[args.find("--titans") + 1].split(",")
	for id: String in ids:
		save.add_titan(id, "")
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go(GameRouter.MENU)
	await router.go("dex")
	await process_frame
	var dex: TitanDex = current_scene as TitanDex
	var view_port: SubViewport = dex.detail.model_view().get_node("View/Viewport") as SubViewport
	RenderingServer.viewport_set_measure_render_time(root.get_viewport_rid(), true)
	RenderingServer.viewport_set_measure_render_time(view_port.get_viewport_rid(), true)
	for id: String in ids:
		dex.open_titan(id)
		for i: int in WARMUP:
			await process_frame
		print(JSON.stringify(await _measure(id, view_port)))
		dex.detail.close()
		await process_frame
	quit(0)


func _measure(id: String, view_port: SubViewport) -> Dictionary:
	var frame_ms: PackedFloat64Array = []
	var gpu_ms: PackedFloat64Array = []
	var view_gpu_ms: PackedFloat64Array = []
	var draw_calls: int = 0
	var primitives: int = 0
	var video_mb: float = 0.0
	for i: int in FRAMES:
		var started: int = Time.get_ticks_usec()
		await process_frame
		frame_ms.append((Time.get_ticks_usec() - started) / 1000.0)
		var view_gpu: float = RenderingServer.viewport_get_measured_render_time_gpu(view_port.get_viewport_rid())
		view_gpu_ms.append(view_gpu)
		gpu_ms.append(RenderingServer.viewport_get_measured_render_time_gpu(root.get_viewport_rid()) + view_gpu)
		draw_calls = maxi(draw_calls, int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)))
		primitives = maxi(primitives, int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)))
		video_mb = maxf(video_mb, Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0)
	return {
		"titan": id, "size": "%dx%d" % [root.size.x, root.size.y], "gpu": RenderingServer.get_video_adapter_name(),
		"gpu_ms": _stats(gpu_ms), "view_gpu_ms": _stats(view_gpu_ms), "frame_ms": _stats(frame_ms),
		"max_draw_calls": draw_calls, "max_triangles": primitives, "video_mb": snappedf(video_mb, 0.1),
	}


func _stats(values: PackedFloat64Array) -> Dictionary:
	var sorted: PackedFloat64Array = values.duplicate()
	sorted.sort()
	var total: float = 0.0
	for v: float in sorted:
		total += v
	var n: int = sorted.size()
	return {"mean": snappedf(total / maxf(n, 1), 0.01), "p95": snappedf(sorted[int(n * 0.95)], 0.01) if n > 0 else 0.0}
