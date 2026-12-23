extends SceneTree
## Close pictures of titans standing in Story Mode, on the open ground where the player starts, by day and by
## night, to see what every titan shares (the skin, eyes, edges and light: scripts/titans/blender/titan_kit.py
## and the toon shader).
## With a made-up save (never the player's), on a hidden screen, from the repo root:
##   env -u WAYLAND_DISPLAY xvfb-run -a -s "-screen 0 1366x1024x24" godot --path . --display-driver x11 --rendering-driver opengl3 --audio-driver Dummy --resolution 1366x1024 \
##     --fixed-fps 30 --script tests/titans/capture_titan_kit.gd -- --out <folder> [--titans <id>,<id>] [--times 0.5,0.0] [--views pair,face,side,back]
## For the renderer the iPad uses: --rendering-method mobile --rendering-driver vulkan in place of opengl3.
## Saves <view>-<time name>.jpg: "pair" both titans three-quarter, "face" the first one's face close up,
## "face2" the second one's, "side" and "back" the pair from there.

const NAMES: Dictionary[float, String] = {0.0: "night", 0.5: "noon", 0.72: "evening", 0.8: "dusk"}
## Each view: degrees round from the front, the camera's height over the ground (share of the titans'
## height), what it looks at (-1 the first titan, 1 the second, 0 between them), how far away (m).
const VIEWS: Dictionary[String, Array] = {
	"pair": [-28.0, 0.75, 0, 3.6], "face": [-22.0, 0.72, -1, 1.75], "face2": [22.0, 0.62, 1, 1.75],
	"side": [-88.0, 0.7, 0, 3.8], "back": [150.0, 0.8, 0, 3.6]}

var out: String = "user://titan-kit-shots"


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	out = _arg("--out", out)
	DirAccess.make_dir_recursive_absolute(out)
	var ids: PackedStringArray = _arg("--titans", "cinderpup,driplet").split(",")
	var times: PackedStringArray = _arg("--times", "0.5,0.0").split(",")
	var views: PackedStringArray = _arg("--views", "pair,face,face2,side,back").split(",")
	var save: GameSave = GameSave.of(root)
	for suffix: String in ["", ".bak"]:
		DirAccess.remove_absolute("user://tests/capture/titan-kit-save.json" + suffix)
	save.use_file("user://tests/capture/titan-kit-save.json")
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	await _wait(30)
	var screen: StoryScreen = current_scene as StoryScreen
	var life: BattleLife = screen.get_node("BattleLife") as BattleLife
	var day: DayCycle = screen.get_node("World/DayCycle") as DayCycle
	var titans: GameTitans = GameTitans.of(root)
	var middle: Vector3 = screen.tamer().global_position
	var figures: Array[Node3D] = []
	for i: int in ids.size():
		var figure: TitanFigure = TitanFigure.make(titans.get_titan(ids[i]), WildLife.TALL)
		figure.position = middle + Vector3(1.5 * i - 0.75 * (ids.size() - 1), 0.0, 0.0)
		life.wild.add_child(figure)
		figures.append(figure)
	screen.tamer().place_at(middle + Vector3(0.0, 0.3, 6.0))
	screen.camera().snap()
	await physics_frame
	await physics_frame
	for figure: Node3D in figures:  # on the ground, with their shadow under them
		var down := PhysicsRayQueryParameters3D.create(figure.position + Vector3.UP * 2.0, figure.position + Vector3.DOWN * 5.0)
		var hit: Dictionary = figure.get_world_3d().direct_space_state.intersect_ray(down)
		if not hit.is_empty():
			figure.position.y = (hit["position"] as Vector3).y
		if figure.has_method(&"stand_on_ground"):  # the soft patch under the feet
			figure.call(&"stand_on_ground", false)
		print("stands at ", figure.position)
	for layer: Node in screen.find_children("*", "CanvasLayer", true, false):
		(layer as CanvasLayer).visible = false
	await _wait(10)
	var camera := Camera3D.new()
	camera.fov = 32.0
	screen.get_node("World").add_child(camera)
	camera.make_current()
	day.find_shaded()
	day.held = true
	for at: String in times:
		day.time = float(at)
		for view: String in views:
			var set_up: Array = VIEWS[view]
			var spot: Vector3 = (figures[0].position + figures[-1].position) / 2.0
			if int(set_up[2]) != 0:
				spot = figures[0].position if int(set_up[2]) < 0 else figures[-1].position
			var tall: float = WildLife.TALL
			var look: Vector3 = spot + Vector3.UP * tall * (0.45 if int(set_up[2]) == 0 else 0.55)
			var turn: float = deg_to_rad(float(set_up[0]))
			camera.global_position = spot + Vector3(sin(turn), 0.0, cos(turn)) * float(set_up[3]) + Vector3.UP * tall * float(set_up[1])
			camera.look_at(look, Vector3.UP)
			await _wait(6)
			await RenderingServer.frame_post_draw
			var path: String = out.path_join("%s-%s.jpg" % [view, NAMES.get(float(at), at)])
			root.get_texture().get_image().save_jpg(path, 0.88)
			print("saved ", path)
	quit(0)


func _arg(flag: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(flag)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _wait(frames: int) -> void:
	for i: int in frames:
		await process_frame
