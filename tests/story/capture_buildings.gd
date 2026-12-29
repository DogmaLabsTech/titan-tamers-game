extends SceneTree
## Every building of every town from the player's height, and what each view costs to draw. Not part of
## tests/check.sh. On a hidden screen, never the real desktop, from the repo root:
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --rendering-driver opengl3 \
##     --rendering-method gl_compatibility --audio-driver Dummy --fixed-fps 30 --script tests/story/capture_buildings.gd -- \
##     --out <folder> [--places a,b] [--only home,shop,marks,theatre] [--views diag,other,close,game,back] \
##     [--times noon,night] [--size 1280x720]
## --places in GamePlaces' order, Hearthfield first when it is one of them. --only: the buildings (home, shop,
## medical, gym), "marks" for every landmark big enough to be a building (MARK_SIZE), or a landmark's model name.
## Views: diag (from the front left), other (from the front right), close (the door from near), game (the game's own
## camera, the tamer walking up to the door), back (from behind), roof (from above). Prints "COST <file> draws tris" for each picture.
## Files: <out>/<place>-<building>-<view>-<time>.png.

const SAVE: String = '{"version": 1, "titans": [{"id": "bubbo", "nickname": "Blub"}], "badges": ["first", "tide", "ember", "gale", "star"]}'
const TIMES: Dictionary[String, float] = {"morning": 0.34, "noon": 0.5, "evening": 0.68, "dusk": 0.73, "night": 0.92}
const EYE: float = 1.7
const MARK_SIZE: Vector3 = Vector3(2.0, 2.2, 1.8)
const SETTLE: int = 10

var screen: StoryScreen
var eye: Camera3D


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	var out: String = _arg("--out", ProjectSettings.globalize_path("user://captures/buildings"))
	DirAccess.make_dir_recursive_absolute(out)
	var places: PackedStringArray = _arg("--places", ",".join(GamePlaces.ORDER)).split(",")
	var only: PackedStringArray = _arg("--only", "home,shop,medical,gym,marks").split(",")
	var views: PackedStringArray = _arg("--views", "diag").split(",")
	var times: PackedStringArray = _arg("--times", "noon").split(",")
	var parts: PackedStringArray = _arg("--size", "1280x720").split("x")
	var size := Vector2i(int(parts[0]), int(parts[1]))
	if DisplayServer.window_get_size() != size:
		DisplayServer.window_set_size(size)
	root.size = size
	var file: String = "user://tests/capture-buildings-%d/save.json" % OS.get_process_id()
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var save: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	save.store_string(SAVE)
	save.close()
	GameSave.of(root).use_file(file)
	RenderingServer.render_loop_enabled = false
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
	eye = Camera3D.new()
	eye.fov = 60.0
	eye.far = 400.0
	screen.get_node("World").add_child(eye)
	for place: String in places:
		if place != GamePlaces.HEARTHFIELD:
			travel.go_now(place)
			await _frames(SETTLE)
		for thing: Array in _things(place, only):
			for view: String in views:
				_look(thing, view)
				await _frames(SETTLE)
				for time_name: String in times:
					day.time = TIMES[time_name]
					day.apply()
					await _frames(3)
					await _save("%s/%s-%s-%s-%s.png" % [out, place, thing[0], view, time_name])
	print("capture_buildings: done")
	DirAccess.remove_absolute(file)
	quit(0)


## What to picture in `place`: [name, its middle on the ground, its half size, its height, the way its front looks,
## the spot before its door].
func _things(place: String, only: PackedStringArray) -> Array[Array]:
	var out: Array[Array] = []
	var houses: HouseLife = (screen.get_node("Doors") as BuildingDoors).houses
	for index: int in houses.get_child_count():
		var name: String = houses.buildings[index]
		if not name in only:
			continue
		var node: Node3D = houses.get_child(index) as Node3D
		var size: Vector3 = houses.shapes[index]["size"]
		var door: Array[Vector3] = houses.door_of(index)
		out.append([name, node.global_position, Vector2(size.x, size.z) / 2.0, size.y, door[1], door[0]])
	var marks: Array[Array] = []
	if place == GamePlaces.HEARTHFIELD:
		for node: Node in screen.get_node("World/Landmarks").get_children():
			marks.append([SeeThrough.model_box(node), node, String(node.name).to_kebab_case()])
	else:
		var area: PlaceArea = houses.get_parent() as PlaceArea
		var list: Array = area.data.get("landmarks", [])
		for i: int in area.landmarks.get_child_count():
			marks.append([SeeThrough.model_box(area.landmarks.get_child(i)), area.landmarks.get_child(i), str(list[i]["model"]).get_file().get_basename()])
	for mark: Array in marks:
		var box: AABB = mark[0]
		var named: String = mark[2]
		if not named in only and not ("marks" in only and box.size.x >= MARK_SIZE.x and box.size.y >= MARK_SIZE.y and box.size.z >= MARK_SIZE.z and box.size.x < 14.0 and box.size.z < 14.0):
			continue
		var out_way: Vector3 = (mark[1] as Node3D).global_basis.z.normalized()
		var middle: Vector3 = box.get_center() * Vector3(1, 0, 1) + Vector3(0, box.position.y, 0)
		out.append([named, middle, Vector2(box.size.x, box.size.z) / 2.0, box.size.y, out_way, middle + out_way * box.size.z / 2.0])
	return out


func _look(thing: Array, view: String) -> void:
	var middle: Vector3 = thing[1]
	var half: Vector2 = thing[2]
	var high: float = thing[3]
	var way: Vector3 = thing[4]
	var side: Vector3 = Vector3.UP.cross(way)
	var door: Vector3 = thing[5]
	var reach: float = maxf(half.x, half.y)
	if view == "game":
		screen.tamer().place_at(door + way * 4.2, atan2(-way.x, -way.z) + PI)
		screen.camera().snap()
		screen.camera().make_current()
		return
	# The tamer stands out of the picture, so nothing fades for it.
	screen.tamer().place_at(middle + way * (half.y + 16.0) + side * 9.0)
	var from: Vector3
	var at: Vector3 = middle + Vector3.UP * minf(high * 0.44, 3.4)
	var back: float = half.y + maxf(high * 0.95, reach * 1.15)
	match view:
		"other":
			from = middle + way * back + side * (half.x + 1.2)
		"close":
			from = door + way * 2.9 - side * 1.5
			at = door + Vector3.UP * 1.45 - way * 0.4
		"roof":
			from = middle + way * (half.y + 5.0) + side * (half.x + 4.0) + Vector3.UP * (high + 3.5)
			at = middle + Vector3.UP * high * 0.6
			eye.look_at_from_position(from, at)
			eye.make_current()
			return
		"back":
			from = middle - way * back - side * (half.x + 1.0)
		_:
			from = middle + way * back - side * (half.x + 1.2)
	from.y = middle.y + EYE
	eye.look_at_from_position(from, at)
	eye.make_current()


func _frames(count: int) -> void:
	for i: int in count:
		await process_frame


func _save(path: String) -> void:
	RenderingServer.render_loop_enabled = true
	await process_frame
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	var image: Image = root.get_texture().get_image()
	var draws: int = int(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME))
	var tris: int = int(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))
	RenderingServer.render_loop_enabled = false
	var err: Error = image.save_png(path)
	if err != OK:
		push_error("capture_buildings: could not save %s (%s)" % [path, error_string(err)])
	print("COST %s %d %d" % [path.get_file(), draws, tris])
