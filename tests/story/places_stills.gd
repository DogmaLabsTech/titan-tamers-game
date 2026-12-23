extends SceneTree
## Stills of the island's other places (PlaceMaps) from the game camera on a hidden screen:
## for each place its town (the tamer at its start) and its wild area, at noon, and
## Hearthfield's signpost with the travel panel open. From the repo root:
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --rendering-driver opengl3 \
##     --audio-driver Dummy --resolution 1920x1080 --script tests/story/places_stills.gd -- --out <folder>
## Files: <folder>/<width>-travel.png, <width>-<place>-town.png, <width>-<place>-wild.png.
## A made-up save in user://tests/ (every badge before the summit's), never the player's.

const SAVE: String = '{"version": 1, "titans": [], "badges": ["first", "tide", "ember", "gale"]}'
## The wild area's still: the tamer this far into it (from the place's middle).
const WILD_SPOT: Vector2 = Vector2(-1.0, -31.0)
const FRAMES: int = 40


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	var folder: String = _arg("--out", "")
	if folder.is_empty():
		push_error("places_stills: give -- --out <folder>")
		quit(1)
		return
	DirAccess.make_dir_recursive_absolute(folder)
	var file: String = "user://tests/places-stills.json"
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var out: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	out.store_string(SAVE)
	out.close()
	GameSave.of(root).use_file(file)
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	var screen: StoryScreen = current_scene as StoryScreen
	var day: DayCycle = screen.get_node("World/DayCycle") as DayCycle
	day.held = true
	day.time = 0.5
	day.apply()
	var travel: PlaceTravel = screen.get_node("PlaceTravel") as PlaceTravel
	var width: String = str(DisplayServer.window_get_size().x)
	screen.tamer().place_at(PlaceTravel.HOME_SIGN + Vector3(1.2, 0.0, 0.4))
	screen.camera().snap()
	await _frames(FRAMES)
	travel.open_panel()
	await _frames(10)
	await _save("%s/%s-travel.png" % [folder, width])
	travel.close_panel()
	for id: String in PlaceMaps.PLACES:
		travel.go_now(id)
		await _frames(FRAMES)
		await _save("%s/%s-%s-town.png" % [folder, width, id])
		screen.tamer().place_at(PlaceMaps.world(id, WILD_SPOT))
		screen.camera().snap()
		await _frames(FRAMES)
		await _save("%s/%s-%s-wild.png" % [folder, width, id])
	DirAccess.remove_absolute(file)
	quit(0)


func _frames(count: int) -> void:
	for i: int in count:
		await process_frame


func _save(path: String) -> void:
	await RenderingServer.frame_post_draw
	var image: Image = root.get_texture().get_image()
	var err: Error = image.save_png(path)
	if err != OK:
		push_error("places_stills: could not save %s (%s)" % [path, error_string(err)])
	else:
		print("saved %s (%dx%d)" % [path, image.get_width(), image.get_height()])
