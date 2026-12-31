extends SceneTree
## Hats on the hero in the town itself, walking and standing, by day and evening, with the game's own hair and pose. Not a test:
##   (as hat_view.gd) --script tests/clothes/hat_scene.gd -- --out-dir <dir> --hats a,b,... [--from <folder>/] [--time 0.45]
## Writes <dir>/<hat>.png (a portrait) and <dir>/<hat>-run.png (running, from the side).


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	var out: String = _arg("--out-dir", "/tmp/hats/scene")
	root.msaa_3d = Viewport.MSAA_4X
	DirAccess.make_dir_recursive_absolute(out)
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	StoryControls.ensure_actions()
	var screen := current_scene as StoryScreen
	var day := screen.get_node("World/DayCycle") as DayCycle
	day.held = true
	day.time = _arg("--time", "0.45").to_float()
	day.apply()
	var tamer: Tamer = screen.tamer()
	var camera := Camera3D.new()
	camera.fov = 24.0
	screen.get_node("World").add_child(camera)
	camera.current = true
	for hat: String in _arg("--hats", "trail-cap").split(","):
		var top: String = _arg("--top", "")
		if top.is_empty():
			HatFit.wear(tamer.look(), "" if hat == "none" else hat, _arg("--from", HatFit.HATS))
		else:
			TopFit.outfit(tamer.look(), "" if hat == "none" else hat, top, _arg("--from", HatFit.HATS), _arg("--from", TopFit.TOPS))
		tamer.place_at(TownLayout.START)
		await _wait(25)
		await _shot(camera, tamer, Vector3(0.85, 1.62, -2.15), Vector3(0.0, 1.36, 0.0) if top.is_empty() else Vector3(0.0, 1.12, 0.0), out.path_join(hat + ".png"))
		Input.action_press(StoryControls.UP)
		await _wait(38)
		await _shot(camera, tamer, Vector3(3.1, 1.35, -2.3), Vector3(0.0, 0.92, 0.0), out.path_join(hat + "-run.png"))
		Input.action_release(StoryControls.UP)
		await _wait(10)
	quit(0)


## Frames that nobody looks at are not drawn: that is what takes the time here.
func _wait(frames: int) -> void:
	RenderingServer.render_loop_enabled = false
	for n: int in frames:
		await process_frame
	RenderingServer.render_loop_enabled = true


func _shot(camera: Camera3D, tamer: Tamer, eye: Vector3, look: Vector3, path: String) -> void:
	for n: int in 3:
		for layer: Node in root.find_children("*", "CanvasLayer", true, false):
			(layer as CanvasLayer).visible = false
		var feet: Vector3 = tamer.drawn_position()
		camera.look_at_from_position(feet + eye, feet + look)
		await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(path)
	print("saved ", path)
