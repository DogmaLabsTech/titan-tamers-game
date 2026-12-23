extends SceneTree
## The light, sky and grade of every town in one run (docs/art-style.md, "Light and shadow"): opens Story Mode
## once on a hidden screen, travels from town to town and takes the game camera's street, gym and wild views at
## each time of day, so a change to DayCycle, LookLight or a shared shader can be checked everywhere in about a
## minute. A made-up save with every badge, never the player's. Not part of tests/check.sh. From the repo root:
##   env -u WAYLAND_DISPLAY xvfb-run -a -s "-screen 0 1920x1080x24" godot --display-driver x11 \
##     --rendering-method mobile --rendering-driver vulkan --audio-driver Dummy --path . \
##     --script tests/story/capture_light.gd -- --out <folder> [--places a,b] [--times noon,dusk,night] \
##     [--spots street,gym,wild,sky,room] [--size 1366x1024]
## (--rendering-driver opengl3 instead for the Compatibility renderer.) Spot "sky" stands at the tamer's eyes
## and looks north over the town, 12 degrees up: the sky itself, which the game's steep camera never shows.
## Spot "room" is the shop's room (Hearthfield's), and must be the last spot of the last place.
## Files: <out>/<place>-<spot>-<time>.png.

const SAVE: String = '{"version": 1, "titans": [{"id": "bubbo", "nickname": "Blub"}], "badges": ["first", "tide", "ember", "gale", "star"]}'
const TIMES: Dictionary[String, float] = {"dawn": 0.27, "morning": 0.34, "noon": 0.5, "evening": 0.68, "dusk": 0.73, "twilight": 0.77, "night": 0.92}
const WILD_SPOT: Vector2 = Vector2(-1.0, -31.0)
const HOME_WILD: Vector2 = Vector2(-1.0, -38.0)
## Frames to settle after a move and after a change of hour.
const SETTLE_MOVE: int = 24
const SETTLE_TIME: int = 8

var screen: StoryScreen
var place: String = ""


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	var out: String = _arg("--out", ProjectSettings.globalize_path("user://captures/light"))
	DirAccess.make_dir_recursive_absolute(out)
	var places: PackedStringArray = _arg("--places", ",".join(GamePlaces.ORDER)).split(",")
	var times: PackedStringArray = _arg("--times", "noon,dusk,night").split(",")
	var spots: PackedStringArray = _arg("--spots", "street,wild").split(",")
	var parts: PackedStringArray = _arg("--size", "1366x1024").split("x")
	var size := Vector2i(int(parts[0]), int(parts[1]))
	DisplayServer.window_set_size(size)
	root.size = size
	var file: String = "user://tests/capture-light/save.json"
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var save: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	save.store_string(SAVE)
	save.close()
	GameSave.of(root).use_file(file)
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	screen = current_scene as StoryScreen
	var travel: PlaceTravel = screen.get_node("PlaceTravel") as PlaceTravel
	var day: DayCycle = screen.get_node("World/DayCycle") as DayCycle
	day.held = true
	for item: Node in screen.find_children("*", "CanvasLayer", true, false):
		item.set(&"visible", false)
	for item: Node in screen.get_children():
		if item is Control:
			(item as Control).visible = false
	for id: String in places:
		place = id
		if place != GamePlaces.HEARTHFIELD:
			travel.go_now(place)
		elif places[0] != id:
			push_error("capture_light: put %s first" % id)
			quit(1)
			return
		for spot: String in spots:
			var sky_eye: Camera3D = _go(spot)
			await _frames(SETTLE_MOVE)
			for time_name: String in times:
				day.time = TIMES[time_name]
				day.apply()
				await _frames(SETTLE_TIME)
				await RenderingServer.frame_post_draw
				var path: String = "%s/%s-%s-%s.png" % [out, place, spot, time_name]
				var err: Error = root.get_texture().get_image().save_png(path)
				if err != OK:
					push_error("capture_light: could not save %s (%s)" % [path, error_string(err)])
			if sky_eye != null:
				sky_eye.queue_free()
				screen.camera().make_current()
	print("capture_light: done")
	DirAccess.remove_absolute(file)
	quit(0)


## Puts the tamer (and the game's camera) at `spot`; for "sky" also makes and returns the low camera.
func _go(spot: String) -> Camera3D:
	var home: bool = place == GamePlaces.HEARTHFIELD
	var at: Vector3 = TownLayout.START if home else PlaceMaps.start(place)
	var yaw: float = 0.0
	if spot == "wild":
		at = Vector3(HOME_WILD.x, 0.0, HOME_WILD.y) if home else PlaceMaps.world(place, WILD_SPOT)
	elif spot == "gym":
		var doors: BuildingDoors = screen.get_node("Doors") as BuildingDoors
		var gym: int = doors.houses.buildings.find("gym")
		var door: Array[Vector3] = doors.houses.door_of(gym)
		at = (doors.step_out_of(gym)[0] as Vector3) + door[1] * 2.5
		yaw = atan2(-door[1].x, -door[1].z) + PI
	elif spot == "room":
		var inside: BuildingDoors = screen.get_node("Doors") as BuildingDoors
		inside.start_inside("shop", BuildingDoors.room_arrival("shop"), PI)
		return null
	screen.tamer().place_at(at, yaw)
	screen.camera().snap()
	if spot != "sky":
		return null
	var eye := Camera3D.new()
	eye.fov = 60.0
	eye.far = 400.0
	screen.get_node("World").add_child(eye)
	eye.global_transform = Transform3D(Basis.from_euler(Vector3(deg_to_rad(12.0), 0.0, 0.0)), at + Vector3(0.0, 1.7, 4.0))
	eye.make_current()
	return eye


func _frames(count: int) -> void:
	for i: int in count:
		await process_frame
