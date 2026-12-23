extends SceneTree
## Stills of the Medical Center from inside Story Mode itself (the real room, light, toon look and
## follow camera), for checking its look: the tamer standing at each place the player goes, from the game
## camera at rest, then close-ups of each piece of furniture and of the healer. Not a test (the check does not
## run it); run it on a hidden screen, from the repo root:
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --audio-driver Dummy \
##     --resolution 1920x1080 --script tests/story/medical_stills.gd -- --out <dir> [--prefix <name>]
## Saves <dir>/<prefix>medical-outside-<path|step>.png and <dir>/<prefix>medical-<spot>.png (the game
## camera) and <dir>/<prefix>medical-close-<piece>.png.
## The room shows a made-up save's titans and cards, in a scratch save file of this checkout's
## (user://tests/<checkout>/, cleared at the start), never the player's own save (`--empty`: an empty save, empty frames and beds). The buttons and titles over the screen are hidden, so the stills show the room.

## Where the tamer stands (room axes: x east, z south, from the floor's middle) and which way it
## faces (degrees about y; 0 faces +z, towards the camera). "door" is the arrival spot.
const SPOTS: Dictionary[String, Array] = {
	"door": [Vector2.INF, 180.0],
	"middle": [Vector2(0.0, 0.6), 180.0],
	"counter": [Vector2(-3.4, 1.75), 180.0],
	"beds": [Vector2(-1.1, -0.6), 180.0],
	"healer-desk": [Vector2(2.4, 1.6), 120.0],
	"corner": [Vector2(3.2, 2.4), 250.0],
}
## Close-ups: what the camera looks at (room axes, x, up, z) and from how far (metres, along the
## follow camera's own direction, so they keep the game's angle).
const CLOSE: Dictionary[String, Array] = {
	"bed": [Vector3(-1.1, 0.4, -2.3), 3.4],
	"beds": [Vector3(0.0, 0.8, -2.5), 6.0],
	"lamp": [Vector3(1.7, 1.5, -3.3), 2.6],
	"check-in": [Vector3(-3.4, 0.8, 0.8), 3.4],
	"healer": [Vector3(-3.4, 1.3, -0.15), 2.6],
	"healer-whole": [Vector3(-3.4, 0.9, -0.15), 3.4],
	"healer-desk": [Vector3(3.4, 0.8, 0.6), 3.2],
	"screen": [Vector3(1.1, 1.2, -2.7), 3.0],
	"plant": [Vector3(4.05, 0.6, 2.8), 3.0],
	"rug": [Vector3(0.0, 0.0, 0.9), 4.6],
	"back-wall": [Vector3(0.0, 1.8, -3.4), 5.0],
}
const MADE_UP: Array[String] = ["bubbo", "diamondknite", "blazehound", "drageen"]
const SETTLE: int = 40


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	var out_dir: String = _arg("--out", "")
	var prefix: String = _arg("--prefix", "")
	if out_dir.is_empty():
		push_error("medical_stills: give -- --out <dir>")
		quit(1)
		return
	DirAccess.make_dir_recursive_absolute(out_dir)
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	var save: GameSave = GameSave.of(root)
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	# A scratch save of this checkout's own, cleared first so nothing a run before left in it shows.
	var scratch: String = "user://tests/%s/medical-stills-never-written.json" % checkout
	for leftover: String in [scratch, scratch + ".bak"]:
		if FileAccess.file_exists(leftover):
			DirAccess.remove_absolute(ProjectSettings.globalize_path(leftover))
	save.use_file(scratch)
	save.titans.clear()
	if not "--empty" in OS.get_cmdline_user_args():
		for id: String in MADE_UP:
			save.add_titan(id, "Made-up " + id)
	await router.go("story")
	var screen: StoryScreen = current_scene as StoryScreen
	var doors: BuildingDoors = screen.get_node("Doors") as BuildingDoors
	for part: Node in screen.find_children("*", "", true, false):
		if part is CanvasLayer:
			(part as CanvasLayer).visible = false
		elif part is Control and (part.get_parent() == screen or not part.get_parent() is Control):
			(part as Control).visible = false
	# Outside first: the tamer on the Medical Center's door path, the follow camera at rest, by day.
	var day: DayCycle = screen.get_node("World/DayCycle") as DayCycle
	day.held = true
	day.time = 0.5
	day.apply()
	for i: int in TownLayout.HOUSES.size():
		if str(TownLayout.HOUSES[i][3]) != "medical":
			continue
		var door: Array[Vector3] = TownLayout.door_of(i)
		for far: Array in [["path", 2.6], ["step", 0.9]]:
			screen.tamer().place_at(door[0] + door[1] * float(far[1]), atan2(-door[1].x, -door[1].z))
			screen.camera().snap()
			await _shoot(out_dir.path_join("%smedical-outside-%s.png" % [prefix, far[0]]), 120)
	var origin: Vector3 = BuildingList.room_origin("medical")
	var arrival: Vector3 = BuildingDoors.room_arrival("medical")
	doors.start_inside("medical", arrival, PI)
	for spot: String in SPOTS:
		var at: Vector2 = SPOTS[spot][0]
		var feet: Vector3 = arrival if at == Vector2.INF else origin + Vector3(at.x, 0.0, at.y)
		screen.tamer().place_at(feet, deg_to_rad(float(SPOTS[spot][1])))
		screen.camera().snap()
		await _shoot(out_dir.path_join("%smedical-%s.png" % [prefix, spot]))
	# Close-ups: the tamer out of the way by the door, a camera of our own at the game's angle.
	screen.tamer().place_at(arrival, PI)
	var eye := Camera3D.new()
	eye.fov = 50.0
	screen.get_node("World").add_child(eye)
	var way: Vector3 = (FollowCamera.OFFSET - FollowCamera.LOOK_AT).normalized()
	for piece: String in CLOSE:
		var target: Vector3 = origin + (CLOSE[piece][0] as Vector3)
		eye.look_at_from_position(target + way * float(CLOSE[piece][1]), target, Vector3.UP)
		eye.make_current()
		await _shoot(out_dir.path_join("%smedical-close-%s.png" % [prefix, piece]))
	quit(0)


func _shoot(file: String, frames: int = SETTLE) -> void:
	for i: int in frames:
		await process_frame
	await RenderingServer.frame_post_draw
	var err: Error = root.get_texture().get_image().save_png(file)
	if err != OK:
		push_error("medical_stills: could not save %s (%s)" % [file, error_string(err)])
	else:
		print("saved ", file)
