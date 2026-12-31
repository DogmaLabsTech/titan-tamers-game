extends SceneTree
## Pictures of the clothes shop's wagon (assets/clothes/shop-wagon.glb, scripts/clothes/blender/build_shop_wagon.py) where it stands
## in the town, by day and at night. Not a test (the check does not run it). A made-up save, never the player's. From the repo root:
##   xvfb-run -a -s "-screen 0 1366x768x24" godot --path . --display-driver x11 --rendering-driver opengl3 \
##     --rendering-method gl_compatibility --audio-driver Dummy --resolution 1366x768 --fixed-fps 30 \
##     --script tests/clothes/wagon_view.gd -- --out <file.png> [--views path,close] [--time day|evening|night|0.5] [--kid]
## Several views: <file>-<view>.png each. --kid: the tamer stands at its steps, for size.

const WAGON: String = "res://assets/clothes/shop-wagon.glb"
const SPOT: Vector3 = Vector3(15.3, 0.0, -2.0)
const TURN: float = -PI / 2.0
const BUSH: Vector3 = Vector3(14.5, 0.0, -2.2)
## Where the tamer stands to go in.
const STEP: Vector3 = Vector3(13.45, 0.0, -2.35)
const SAVE: String = "user://tests/wagon-view.json"
const TIMES: Dictionary[String, float] = {"morning": 0.34, "day": 0.56, "evening": 0.7, "night": 0.92}
## [eye, looked at, field of view], in the town; "own" views are in the wagon's own axes.
const VIEWS: Dictionary[String, Array] = {
	"path": [Vector3(9.0, 2.2, -0.5), Vector3(15.0, 1.6, -1.9), 50.0],
	"far": [Vector3(0.5, 2.4, -1.0), Vector3(15.0, 1.7, -1.8), 50.0],
	"close": [Vector3(12.0, 1.6, 0.5), Vector3(15.1, 1.55, -1.9), 55.0],
	"town": [Vector3(3.0, 9.0, 8.0), Vector3(14.0, 0.8, -2.0), 50.0],
}
const OWN: Dictionary[String, Array] = {
	"front": [Vector3(0.0, 1.7, 6.0), Vector3(0.0, 1.75, 0.0), 42.0],
	"window": [Vector3(0.75, 1.65, 2.6), Vector3(0.42, 1.45, 0.6), 42.0],
	"door": [Vector3(-1.2, 1.7, 3.0), Vector3(-0.6, 1.2, 0.7), 45.0],
	"hat": [Vector3(0.9, 3.4, 3.2), Vector3(0.0, 2.9, 0.2), 40.0],
	"right": [Vector3(4.2, 1.9, 1.6), Vector3(0.5, 1.5, -0.1), 48.0],
	"left": [Vector3(-3.0, 1.9, -1.9), Vector3(-0.7, 1.45, -0.1), 48.0],
	"back": [Vector3(1.9, 2.3, -3.9), Vector3(0.0, 1.6, -0.2), 48.0],
	"above": [Vector3(-2.6, 5.0, -3.4), Vector3(0.0, 1.6, 0.0), 45.0],
}


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	var out: String = _arg("--out", "")
	if out.is_empty():
		push_error("wagon_view: give -- --out <file.png>")
		quit(1)
		return
	DirAccess.make_dir_recursive_absolute(out.get_base_dir())
	DirAccess.make_dir_recursive_absolute("user://tests")
	var file: FileAccess = FileAccess.open(SAVE, FileAccess.WRITE)
	file.store_string('{"version": 1, "titans": [{"id": "bubbo", "nickname": "Blub"}], "badges": ["first", "tide"]}')
	file.close()
	GameSave.of(root).use_file(SAVE)
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	var screen: StoryScreen = current_scene as StoryScreen
	var world: Node3D = screen.get_node("World") as Node3D
	root.msaa_3d = Viewport.MSAA_4X
	for item: Node in screen.find_children("*", "CanvasLayer", true, false):
		item.set(&"visible", false)
	for item: Node in screen.get_children():
		if item is Control:
			(item as Control).visible = false
	_hide_bush(world)
	var wagon: Node3D = (load(WAGON) as PackedScene).instantiate() as Node3D
	wagon.position = SPOT
	wagon.rotation.y = TURN
	world.add_child(wagon)
	if "--kid" in OS.get_cmdline_user_args():
		screen.tamer().place_at(STEP, PI / 2.0 + 0.35 + PI)
	else:
		screen.tamer().place_at(Vector3(0.0, 0.0, 8.0))
	screen.camera().snap()
	var day: DayCycle = screen.get_node("World/DayCycle") as DayCycle
	day.held = true
	var time: String = _arg("--time", "day")
	day.time = TIMES[time] if TIMES.has(time) else time.to_float()
	day.apply()
	for lamp: BaseMaterial3D in DayCycle.glow_materials(wagon):
		lamp.emission_energy_multiplier = lerpf(DayCycle.glow_by_day(lamp), DayCycle.glow_by_night(lamp), day.night())
	var eye := Camera3D.new()
	eye.far = 400.0
	world.add_child(eye)
	eye.make_current()
	var views: PackedStringArray = _arg("--views", "path").split(",")
	RenderingServer.render_loop_enabled = false  # the wait draws nothing
	for i: int in 40:
		await process_frame
	for view: String in views:
		var own: bool = OWN.has(view)
		var how: Array = OWN[view] if own else VIEWS[view]
		eye.fov = how[2]
		eye.look_at_from_position(wagon.transform * (how[0] as Vector3) if own else how[0], wagon.transform * (how[1] as Vector3) if own else how[1])
		for i: int in 6:
			await process_frame
		RenderingServer.render_loop_enabled = true
		await process_frame
		await process_frame
		await RenderingServer.frame_post_draw
		RenderingServer.render_loop_enabled = false
		var path: String = out if views.size() == 1 else "%s-%s.png" % [out.get_basename(), view]
		root.get_texture().get_image().save_png(path)
		print("saved ", path)
	DirAccess.remove_absolute(SAVE)
	quit(0)


## Hides the small bush near the wagon's spot: the node there, or its copy in a row of bushes.
func _hide_bush(world: Node3D) -> void:
	for node: Node in world.find_children("*", "Node3D", true, false):
		if node is MultiMeshInstance3D:
			var many: MultiMesh = (node as MultiMeshInstance3D).multimesh
			if many == null or many.transform_format != MultiMesh.TRANSFORM_3D:
				continue
			for i: int in many.instance_count:
				var at: Vector3 = (node as Node3D).global_transform * many.get_instance_transform(i).origin
				if Vector2(at.x - BUSH.x, at.z - BUSH.z).length() < 0.12 and at.y < 1.0:
					print("bush: %s, copy %d" % [node.get_path(), i])
					many.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ONE * 0.001), Vector3(0.0, -50.0, 0.0)))
		else:
			var at: Vector3 = (node as Node3D).global_position
			if Vector2(at.x - BUSH.x, at.z - BUSH.z).length() < 0.12:
				print("bush: ", node.get_path())
				(node as Node3D).visible = false
