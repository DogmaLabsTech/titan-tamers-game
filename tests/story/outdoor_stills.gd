extends SceneTree
## Stills of Story Mode's outdoors in one run, for checking its look: the game camera with the tamer
## at chosen spots, and close-ups of the outdoor pieces (paths, hedges, props, the four buildings'
## fronts, the gate, the wild area's water, bridge, grass, rocks and cliff). Not a test (the check
## does not run it); run it on a hidden screen, from the repo root:
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --resolution 1920x1080 \
##     --audio-driver Dummy --fixed-fps 30 --script tests/story/outdoor_stills.gd -- --out <folder> \
##     [--only <view,view>] [--time <0 to 1>]
## Saves <folder>/<view>.png for each view (VIEWS below). --time holds the time of day (0.5 noon, the
## default).

const FRAMES: int = 40
## Game-camera views: [name, tamer's feet (x, z)].
const GAME: Array[Array] = [
	["game-start", Vector2(0.0, 5.0)],
	["game-cross", Vector2(0.0, -1.0)],
	["game-shop", Vector2(-7.6, -4.2)],
	["game-gym", Vector2(8.7, -9.0)],
	["game-home", Vector2(-6.0, 9.5)],
	["game-medical", Vector2(7.0, 9.0)],
	["game-gate", Vector2(0.0, -14.0)],
	["game-eastedge", Vector2(15.0, 8.0)],
	["game-westedge", Vector2(-15.0, -6.0)],
	["game-wild", Vector2(0.0, -26.0)],
	["game-bridge", Vector2(-2.5, -33.0)],
	["game-pond", Vector2(3.0, -34.0)],
	["game-north", Vector2(-6.0, -48.0)],
]
## Close-ups: [name, camera, looking at].
const CLOSE: Array[Array] = [
	["close-path", Vector3(2.5, 2.2, 5.5), Vector3(0.0, 0.0, 1.5)],
	["close-hedge", Vector3(-11.0, 2.4, 13.0), Vector3(-17.5, 0.8, 8.0)],
	["close-lamp-bench", Vector3(-1.0, 2.0, 5.0), Vector3(-3.4, 1.0, 1.4)],
	["close-well", Vector3(6.5, 2.2, 6.5), Vector3(4.3, 0.8, 2.8)],
	["close-fence-bed", Vector3(-4.0, 2.0, 1.5), Vector3(-6.0, 0.5, -3.0)],
	["close-bed", Vector3(-5.6, 1.4, 4.2), Vector3(-6.7, 0.3, 2.3)],
	["close-sign", Vector3(-1.2, 1.6, 10.0), Vector3(-2.9, 0.9, 7.8)],
	["close-home", Vector3(-5.0, 3.5, 14.5), Vector3(-8.0, 1.8, 5.6)],
	["close-shop", Vector3(-5.5, 3.5, 2.0), Vector3(-8.8, 1.8, -8.0)],
	["close-medical", Vector3(11.5, 3.5, 14.0), Vector3(8.6, 1.8, 5.0)],
	["close-gym", Vector3(12.0, 4.0, -3.0), Vector3(8.7, 2.2, -13.3)],
	["close-gate", Vector3(2.0, 3.0, -11.0), Vector3(0.0, 1.5, -18.0)],
	["close-river", Vector3(-6.0, 2.5, -30.0), Vector3(-2.5, 0.0, -37.0)],
	["close-pond", Vector3(10.0, 2.5, -31.0), Vector3(7.0, -0.2, -38.0)],
	["close-cliff", Vector3(-4.0, 3.5, -45.0), Vector3(-6.0, 2.0, -55.0)],
	["close-forest", Vector3(-12.0, 2.5, -30.0), Vector3(-20.0, 1.5, -34.0)],
	["close-log", Vector3(-6.0, 1.6, -18.5), Vector3(-8.0, 0.3, -21.5)],
	["close-cliff-end", Vector3(-16.0, 3.5, -46.0), Vector3(-25.0, 2.0, -56.0)],
	["close-sky", Vector3(0.0, 2.0, 12.0), Vector3(0.0, 4.0, -30.0)],
]


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	var out: String = _arg("--out", "")
	if out.is_empty():
		push_error("outdoor_stills: give -- --out <folder>")
		quit(1)
		return
	DirAccess.make_dir_recursive_absolute(out)
	var only: PackedStringArray = _arg("--only", "").split(",", false)
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	var screen: StoryScreen = current_scene as StoryScreen
	var day: DayCycle = screen.get_node("World/DayCycle") as DayCycle
	day.held = true
	day.time = fposmod(float(_arg("--time", "0.5")), 1.0)
	day.apply()
	var still := Camera3D.new()
	still.fov = 50.0
	screen.get_node("World").add_child(still)
	var failed: int = 0
	for view: Array in GAME:
		if not only.is_empty() and not view[0] in only:
			continue
		var at: Vector2 = view[1]
		screen.tamer().place_at(Vector3(at.x, WildLayout.floor_height(at.x, at.y), at.y))
		screen.camera().make_current()
		screen.camera().snap()
		failed += await _save(out, view[0])
	# The close-ups show the world alone: the tamer hidden (placing it anywhere outdoors could put it
	# in a shot).
	screen.tamer().visible = false
	for view: Array in CLOSE:
		if not only.is_empty() and not view[0] in only:
			continue
		still.look_at_from_position(view[1], view[2])
		still.make_current()
		failed += await _save(out, view[0])
	quit(1 if failed > 0 else 0)


## Lets the frames run, then saves the window as <out>/<name>.png; 1 if it could not.
func _save(out: String, name: String) -> int:
	for i: int in FRAMES:
		await process_frame
	await RenderingServer.frame_post_draw
	var image: Image = root.get_texture().get_image()
	var path: String = out.path_join(name + ".png")
	var err: Error = image.save_png(path)
	if err != OK:
		push_error("outdoor_stills: could not save %s (%s)" % [path, error_string(err)])
		return 1
	print("saved %s (%dx%d)" % [path, image.get_width(), image.get_height()])
	return 0
