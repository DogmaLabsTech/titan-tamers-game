extends SceneTree
## Pictures of the four rooms as the player sees them, through the game itself (StoryScreen), with a
## made-up team on the beds and the walls. Not a test (the check does not run it). Run it on a hidden
## screen, never the real desktop, in the game's own renderer:
##   xvfb-run -a -s "-screen 0 1280x800x24" godot --path . --display-driver x11 --rendering-driver vulkan \
##     --rendering-method mobile --audio-driver Dummy --resolution 1280x800 --script tests/story/capture_rooms.gd \
##     -- --out <dir> [--rooms home,shop] [--views game,counter]
## Views: "game" (the game's camera, just inside the door), "counter" (the game's camera at the room's
## counter), "left", "right" (eye height, from the front corners), "back" (eye height, at the back wall).
## Prints each picture's triangles and draw calls. INDOOR light is the same at any hour (DayCycle).

const VIEWS: Array[String] = ["game", "counter", "left", "right", "back"]
const OWNED: Array[String] = ["bubbo", "diamondknite", "blazehound", "drageen"]
const SETTLE: int = 50


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	var out_dir: String = _arg("--out", "user://rooms")
	DirAccess.make_dir_recursive_absolute(out_dir)
	var rooms: PackedStringArray = _arg("--rooms", ",".join(BuildingList.NAMES)).split(",")
	var views: PackedStringArray = _arg("--views", ",".join(VIEWS)).split(",")
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	var save: GameSave = GameSave.of(root)
	save.use_file("user://tests/%s/capture-rooms.json" % checkout)
	save.titans.clear()
	for id: String in OWNED:
		save.add_titan(id, id)
	StoryLife.in_scripts = true  # the gym is dressed and has its people
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	var screen: StoryScreen = current_scene as StoryScreen
	var doors: BuildingDoors = screen.get_node("Doors") as BuildingDoors
	for part: Node in screen.find_children("*", "", true, false):
		if part is CanvasLayer:
			(part as CanvasLayer).visible = false
		elif part is Control and (part.get_parent() == screen or not part.get_parent() is Control):
			(part as Control).visible = false
	var eye := Camera3D.new()
	eye.fov = 62.0
	screen.get_node("World").add_child(eye)
	var tamer: Node3D = screen.get_node("World/Tamer") as Node3D
	for name: String in rooms:
		var origin: Vector3 = BuildingList.room_origin(name)
		var size: Vector2 = BuildingList.room_size(name)
		var counter: Array = BuildingList.building(name)["spots"]["counter"]
		var half: Vector2 = size / 2.0
		for view: String in views:
			var stand: Vector3 = BuildingDoors.room_arrival(name)
			if view == "counter":
				stand = origin + Vector3(float(counter[0]), 0.0, float(counter[1]))
			doors.start_inside(name, stand, 0.0)
			eye.clear_current()
			var own: Camera3D = null
			for cam: Node in screen.find_children("*", "Camera3D", true, false):
				if cam != eye and cam is Camera3D and (cam as Camera3D).name != "Eye":
					own = cam as Camera3D
					break
			if view in ["game", "counter"]:
				own.make_current()
			else:
				var from := Vector3(0.0, 1.6, half.y - 0.1)
				var to := Vector3(0.0, 1.35, -half.y)
				if view == "left":
					from = Vector3(half.x - 0.5, 1.6, half.y - 0.2)
					to = Vector3(-half.x, 1.0, -half.y * 0.45)
				elif view == "right":
					from = Vector3(-half.x + 0.5, 1.6, half.y - 0.2)
					to = Vector3(half.x, 1.0, -half.y * 0.45)
				eye.look_at_from_position(origin + from, origin + to, Vector3.UP)
				eye.make_current()
			for i: int in SETTLE:
				await process_frame
			await RenderingServer.frame_post_draw
			var file: String = out_dir.path_join("%s-%s.png" % [name, view])
			root.get_texture().get_image().save_png(file)
			print("COST %s %s: %d triangles, %d draws; tamer at %s" % [name, view,
				RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME),
				RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
				(tamer.global_position - origin).snapped(Vector3.ONE * 0.1)])
	print("done")
	quit(0)
