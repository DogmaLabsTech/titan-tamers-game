extends SceneTree
## Close-up stills of Story Mode's ground (the cobbles, a path's edge, the dirt path, the shore) from a
## low camera, on a hidden screen. Not a test. From the repo root:
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --resolution 1366x1024 \
##     --fixed-fps 30 --script tests/story/capture_ground.gd -- --shot <name> --out <file.png>
## Shots (SHOTS): cobbles, edge, crossing, dirt, shore, parting (grass round the feet). The tamer stands where the shot says.

## [the tamer's feet (x, z), camera eye, looked-at point].
const SHOTS: Dictionary[String, Array] = {
	"cobbles": [Vector2(-1.0, 2.0), Vector3(1.2, 2.4, 6.4), Vector3(0.0, 0.0, 3.4)],
	"edge": [Vector2(0.4, 8.0), Vector3(4.6, 2.6, 10.6), Vector3(1.6, 0.0, 8.2)],
	"crossing": [Vector2(0.0, 2.0), Vector3(3.0, 4.2, 4.2), Vector3(1.0, 0.0, -0.4)],
	"dirt": [Vector2(0.0, -24.0), Vector3(2.4, 2.8, -20.6), Vector3(0.0, 0.0, -23.6)],
	"shore": [Vector2(7.0, -32.6), Vector3(8.8, 3.0, -28.4), Vector3(7.0, -0.3, -32.4)],
	"parting": [Vector2(12.0, 14.0), Vector3(13.3, 1.5, 15.9), Vector3(12.0, 0.1, 14.0)],
}
const FRAMES: int = 45


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	var out: String = _arg("--out", "")
	var shot: String = _arg("--shot", "")
	if out.is_empty() or not SHOTS.has(shot):
		push_error("capture_ground: give -- --shot <%s> --out <file.png>" % "|".join(SHOTS.keys()))
		quit(1)
		return
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	var screen: StoryScreen = current_scene as StoryScreen
	var spot: Array = SHOTS[shot]
	var feet: Vector2 = spot[0]
	screen.tamer().place_at(WildLayout.ground_at(feet.x, feet.y))
	screen.camera().snap()
	# A camera of its own, so the follow camera's easing cannot move the shot.
	var eye := Camera3D.new()
	eye.fov = 50.0
	screen.get_node("World").add_child(eye)
	eye.look_at_from_position(spot[1], spot[2])
	eye.current = true
	for i: int in FRAMES:
		await process_frame
	await RenderingServer.frame_post_draw
	var image: Image = root.get_texture().get_image()
	var err: Error = image.save_png(out)
	if err != OK:
		push_error("capture_ground: could not save %s (%s)" % [out, error_string(err)])
		quit(1)
		return
	print("saved %s (%dx%d)" % [out, image.get_width(), image.get_height()])
	quit(0)
