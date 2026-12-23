extends SceneTree
## Stills of Hearthfield and Whisper Meadow from the game's own camera, for checking
## their details: the overview, the start, each scene of props, the wild area, and the
## street at morning, dusk and night. Not a test (the check does not run it). On a hidden screen only:
##   env -u WAYLAND_DISPLAY xvfb-run -a godot --display-driver x11 --rendering-driver opengl3 --audio-driver Dummy \
##     --path . --resolution 1366x1024 --script tests/story/hearth_stills_b.gd -- --out-dir <folder> [--only a,b] [--tag 1366]

## [name, where the tamer stands (the follow camera frames it) or, for a still camera, [from, at], time of day].
const VIEWS: Array[Array] = [
	["overview", [Vector3(0.0, 34.0, 30.0), Vector3(0.0, 0.0, -2.0)], 0.45],
	["overview-night", [Vector3(0.0, 34.0, 30.0), Vector3(0.0, 0.0, -2.0)], 0.9],
	["start", Vector3(0.0, 0.0, 5.0), 0.4],
	["street", Vector3(0.0, 0.0, -1.0), 0.45],
	["market", Vector3(7.0, 0.0, 2.2), 0.45],
	["depot", Vector3(-5.0, 0.0, 11.5), 0.45],
	["crossing", Vector3(3.0, 0.0, 12.5), 0.45],
	["porch", Vector3(-9.0, 0.0, 10.0), 0.45],
	["park", Vector3(-8.0, 0.0, -10.5), 0.45],
	["gardens", Vector3(8.7, 0.0, -3.5), 0.45],
	["college", Vector3(12.5, 0.0, -4.5), 0.45],
	["gate", Vector3(0.0, 0.0, -14.0), 0.45],
	["wild-path", Vector3(0.0, 0.0, -23.0), 0.45],
	["wild-lake", Vector3(10.5, 0.0, -31.0), 0.45],
	["wild-deer", Vector3(-10.0, 0.0, -27.0), 0.45],
	["wild-dig", Vector3(9.0, 0.0, -45.0), 0.45],
	["morning", Vector3(0.0, 0.0, -1.0), 0.3],
	["dusk", Vector3(0.0, 0.0, -1.0), 0.735],
	["night", Vector3(0.0, 0.0, -1.0), 0.9],
	["night-market", Vector3(7.0, 0.0, 2.2), 0.9],
]
const FRAMES: int = 40


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	var out_dir: String = _arg("--out-dir", "")
	if out_dir.is_empty():
		push_error("hearth_stills_b: give -- --out-dir <folder>")
		quit(1)
		return
	DirAccess.make_dir_recursive_absolute(out_dir)
	var only: PackedStringArray = _arg("--only", "").split(",", false)
	var tag: String = _arg("--tag", "")
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	var screen: StoryScreen = current_scene as StoryScreen
	var day: DayCycle = screen.get_node("World/DayCycle") as DayCycle
	var still := Camera3D.new()
	still.fov = 50.0
	screen.get_node("World").add_child(still)
	for view: Array in VIEWS:
		var name: String = view[0]
		if not only.is_empty() and not name in only:
			continue
		day.held = true
		day.time = float(view[2])
		day.apply()
		if view[1] is Array:
			screen.tamer().place_at(Vector3(0.0, 0.0, 5.0))
			still.look_at_from_position(view[1][0], view[1][1])
			still.make_current()
		else:
			screen.tamer().place_at(view[1])
			screen.camera().make_current()
			screen.camera().snap()
		for i: int in FRAMES:
			await process_frame
		await RenderingServer.frame_post_draw
		var file: String = out_dir.path_join("%s%s.png" % [name, ("-" + tag) if not tag.is_empty() else ""])
		var image: Image = root.get_texture().get_image()
		image.save_png(file)
		print("saved %s" % file)
	quit(0)
