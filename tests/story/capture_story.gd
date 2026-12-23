extends SceneTree
## Screenshots of Story Mode with the tamer standing where you say, on a hidden screen.
## From the repo root:
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --resolution 1366x1024 \
##     --fixed-fps 30 --script tests/story/capture_story.gd -- --out <file.png> [--at <x>,<z>] [--frames 60]
##     [--time <0 to 1>]
## --at puts the tamer's feet at that spot (metres, TownLayout's and WildLayout's numbers; in the
## wild area on the rolling ground or the bridge's deck); without it the tamer stands at the start. --time sets the time
## of day and holds it (DayCycle: 0 midnight, 0.5 noon, 0.72 evening, 0.8 dusk); without it the day
## runs from its start. It saves the window itself.

const DEFAULT_FRAMES: int = 60


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	var out: String = _arg("--out", "")
	if out.is_empty():
		push_error("capture_story: give -- --out <file.png>")
		quit(1)
		return
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	var screen: StoryScreen = current_scene as StoryScreen
	var at: PackedStringArray = _arg("--at", "").split(",", false)
	if at.size() == 2:
		var x: float = float(at[0])
		var z: float = float(at[1])
		screen.tamer().place_at(Vector3(x, WildLayout.floor_height(x, z), z))
		screen.camera().snap()
	var time: String = _arg("--time", "")
	if not time.is_empty():
		if not time.is_valid_float():
			push_error("capture_story: --time needs a number from 0 to 1 (got '%s')" % time)
			quit(1)
			return
		var day: DayCycle = screen.get_node("World/DayCycle") as DayCycle
		day.held = true
		day.time = fposmod(float(time), 1.0)
		day.apply()
	for i: int in int(_arg("--frames", str(DEFAULT_FRAMES))):
		await process_frame
	await RenderingServer.frame_post_draw
	var image: Image = root.get_texture().get_image()
	var err: Error = image.save_png(out)
	if err != OK:
		push_error("capture_story: could not save %s (%s)" % [out, error_string(err)])
		quit(1)
		return
	print("saved %s (%dx%d)" % [out, image.get_width(), image.get_height()])
	quit(0)
