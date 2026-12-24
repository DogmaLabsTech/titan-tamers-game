extends SceneTree
## Stills of Story Mode's prompts (Talk, Travel, Heal, Shop with Rip a pack) as a finger sees them, on a hidden screen
## and with a made-up save (never the player's). From the repo root, once per size:
##   xvfb-run -a -s "-screen 0 1920x1200x24" godot --path . --display-driver x11 --rendering-driver opengl3 \
##     --rendering-method gl_compatibility --audio-driver Dummy --resolution 1560x1024 --fixed-fps 30 \
##     --script tests/story/capture_prompts.gd -- --out <folder> --device=ipad
## (an iPad: 1366x1024, 1486x1024, 1560x1024; the ROG: 1820x1024 --device=rog.) Writes <folder>/<size>-<prompt>.png.

var out: String = ""
var file: String = ""
var screen: StoryScreen


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	out = args[args.find("--out") + 1] if args.has("--out") else ""
	if out.is_empty():
		push_error("capture_prompts: give -- --out <folder>")
		quit(1)
		return
	DirAccess.make_dir_recursive_absolute(out)
	StoryLife.in_scripts = true
	file = "user://tests/%s/capture-prompts.json" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var save: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	save.store_string(JSON.stringify({"version": 1, "titans": [], "coins": 90, "balls": 5, "badges": ["first"],
		"flags": ["met_rowan", "first_catch", "beat_juno", "got_sprout", "ch1_done", "road_shellport"],
		"fighters": [{"uid": "a", "id": "cinderpup", "level": 6}, {"uid": "b", "id": "vinelet", "level": 5}]}))
	save.close()
	GameSave.of(root).use_file(file)
	# Only the pictures themselves are drawn: the world is slow to draw without a graphics card.
	RenderingServer.render_loop_enabled = false
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	await _frames(20)
	screen = current_scene as StoryScreen
	var day: DayCycle = screen.get_node("World/DayCycle") as DayCycle
	day.held = true
	day.time = 0.5
	day.apply()
	var story: StoryLife = screen.get_node("StoryLife") as StoryLife
	var rooms: RoomLife = screen.get_node("RoomLife") as RoomLife
	var doors: BuildingDoors = screen.get_node("Doors") as BuildingDoors
	GameInput.of(root).last_kind = GameInput.TOUCH
	GameInput.of(root).kind_changed.emit(GameInput.TOUCH)
	await _stand(story.figures["tinker"].global_position + Vector3(1.2, 0.0, 0.0))
	await _shot("talk")
	await _stand(story.travel.sign_spot() + Vector3(1.2, 0.0, 0.4))
	await _shot("travel")
	for room: String in ["medical", "shop"]:
		doors.start_inside(room, rooms.counter_spot(room), 0.0)
		await _frames(30)
		await _shot(room)
	for suffix: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)
	quit(0)


func _stand(at: Vector3) -> void:
	screen.tamer().place_at(at, 0.0)
	await _frames(4)
	screen.camera().snap()
	await _frames(20)


func _frames(count: int) -> void:
	for i: int in count:
		await process_frame


func _shot(name: String) -> void:
	RenderingServer.render_loop_enabled = true
	await _frames(3)
	await RenderingServer.frame_post_draw
	var image: Image = root.get_texture().get_image()
	RenderingServer.render_loop_enabled = false
	image.save_png(out.path_join("%dx%d-%s.png" % [image.get_width(), image.get_height(), name]))
