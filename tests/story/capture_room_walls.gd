extends SceneTree
## Top-down pictures of each building's room with its collision drawn on (RoomFloorKit), and the
## numbers behind them in the log. Not a test (the check does not run it). Run on a hidden screen,
## from the repo root:
##   xvfb-run -a -s "-screen 0 1366x1024x24" godot --path . --display-driver x11 --audio-driver Dummy \
##     --resolution 1366x1024 --script tests/story/capture_room_walls.gd -- --out <dir>
## Saves <dir>/<name>-walls.png for every building. Drawn on: each block's and wall's outline (red),
## where the tamer's middle cannot go (a red tint), where it can go from the door (a green tint),
## and the widest way to each target (yellow, the target a white dot).

## Metres the picture shows from top to bottom.
const VIEW_HEIGHT: float = 8.2
const SETTLE: int = 20


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var at: int = args.find("--out")
	var out_dir: String = args[at + 1] if at >= 0 and at + 1 < args.size() else "user://room-walls"
	DirAccess.make_dir_recursive_absolute(out_dir)
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	var screen: StoryScreen = current_scene as StoryScreen
	var doors: BuildingDoors = screen.get_node("Doors") as BuildingDoors
	# The pictures show the room only: no buttons or titles over it.
	for part: Node in screen.find_children("*", "", true, false):
		if part is CanvasLayer:
			(part as CanvasLayer).visible = false
		elif part is Control and (part.get_parent() == screen or not part.get_parent() is Control):
			(part as Control).visible = false
	var eye := Camera3D.new()
	eye.projection = Camera3D.PROJECTION_ORTHOGONAL
	eye.size = VIEW_HEIGHT
	eye.far = 60.0
	screen.get_node("World").add_child(eye)
	for name: String in BuildingList.NAMES:
		var arrival: Vector3 = BuildingDoors.room_arrival(name)
		doors.start_inside(name, arrival, 0.0)
		var origin: Vector3 = BuildingList.room_origin(name)
		var middle := Vector3(origin.x, 20.0, origin.z + RoomFloorKit.OUT_PAST / 2.0)
		eye.global_transform = Transform3D(Basis.from_euler(Vector3(-PI / 2.0, 0.0, 0.0)), middle)
		eye.make_current()
		for i: int in SETTLE:
			await process_frame
		await RenderingServer.frame_post_draw
		var image: Image = root.get_texture().get_image()
		image.convert(Image.FORMAT_RGBA8)
		var room: Node3D = screen.get_node("World/Rooms/" + name.capitalize()) as Node3D
		var kit := RoomFloorKit.new(room, name)
		_draw(image, kit, Vector2(arrival.x - origin.x, arrival.z - origin.z), Vector2(middle.x - origin.x, middle.z - origin.z))
		var file: String = out_dir.path_join("%s-walls.png" % name)
		var err: Error = image.save_png(file)
		if err != OK:
			push_error("capture_room_walls: could not save %s (%s)" % [file, error_string(err)])
			quit(1)
			return
		print("saved %s" % file)
	quit(0)


func _draw(image: Image, kit: RoomFloorKit, arrival: Vector2, middle: Vector2) -> void:
	var size := Vector2(image.get_width(), image.get_height())
	var per_metre: float = size.y / VIEW_HEIGHT
	var to_pixel: Callable = func(p: Vector2) -> Vector2i:
		return Vector2i(((p - middle) * per_metre + size / 2.0).round())
	var reach: Dictionary[int, bool] = kit.reachable(arrival)
	var half_cell: int = maxi(1, int(RoomFloorKit.CELL * per_metre / 2.0))
	for i: int in kit.cols * kit.rows:
		var tint: Color
		if kit.gap[i] < RoomFloorKit.RADIUS:
			tint = Color(0.9, 0.1, 0.1, 0.35)
		elif reach.has(i):
			tint = Color(0.1, 0.9, 0.2, 0.18)
		else:
			continue
		var c: Vector2i = to_pixel.call(kit.spot_of(i))
		for dx: int in range(-half_cell, half_cell + 1):
			for dy: int in range(-half_cell, half_cell + 1):
				_blend(image, c + Vector2i(dx, dy), tint)
	for s: Array in kit.shapes:
		_outline(image, s, to_pixel, per_metre)
	var narrowest: float = INF
	for target: Array in RoomFloorKit.TARGETS[kit.name]:
		var stand: Vector2 = kit.stand_spot(target[1], arrival, RoomFloorKit.WAY_GAP)
		# Measured from just out of the door gap, as test_room_walk_<name>.gd measures it.
		var way: Array = kit.widest_way(Vector2(0.0, kit.half.y + RoomFloorKit.OUT_PAST - RoomFloorKit.CELL), stand)
		print("%s: %s stands at %s, %.2f m from it; widest way %.2f m" % [kit.name, target[0], stand, stand.distance_to(target[1]), 2.0 * float(way[0])])
		if float(way[0]) >= 0.0:
			narrowest = minf(narrowest, 2.0 * float(way[0]))
		for p: Vector2 in way[1]:
			_dot(image, to_pixel.call(p), 2, Color(1.0, 0.85, 0.1))
		_dot(image, to_pixel.call(stand), 6, Color.WHITE)
	var k: int = 0
	for s: Array in kit.blocks():
		print("%s: block %d at %s reaches %.2f m past the furniture shown" % [kit.name, k, s[0], kit.overhang(s)])
		k += 1
	var open: Dictionary[int, bool] = kit.open_in_picture(RoomFloorKit.WALKWAY)
	var shut: int = 0
	for i: int in open:
		if not reach.has(i):
			shut += 1
			_dot(image, to_pixel.call(kit.spot_of(i)), 2, Color(1.0, 0.0, 1.0))
	print("%s: narrowest way to a target %.2f m; %d cells open in the picture the tamer cannot reach" % [kit.name, narrowest, shut])


func _blend(image: Image, p: Vector2i, tint: Color) -> void:
	if p.x < 0 or p.y < 0 or p.x >= image.get_width() or p.y >= image.get_height():
		return
	image.set_pixelv(p, image.get_pixelv(p).blend(tint))


func _dot(image: Image, p: Vector2i, r: int, colour: Color) -> void:
	for dx: int in range(-r, r + 1):
		for dy: int in range(-r, r + 1):
			if dx * dx + dy * dy <= r * r:
				_blend(image, p + Vector2i(dx, dy), colour)


func _outline(image: Image, s: Array, to_pixel: Callable, per_metre: float) -> void:
	var middle: Vector2 = s[0]
	var points: Array[Vector2] = []
	if s[1] is float:
		for a: int in 64:
			points.append(middle + Vector2.from_angle(TAU * a / 64.0) * float(s[1]))
	else:
		var h: Vector2 = s[1]
		points = [middle + Vector2(-h.x, -h.y), middle + Vector2(h.x, -h.y), middle + Vector2(h.x, h.y), middle + Vector2(-h.x, h.y)]
	for k: int in points.size():
		var a: Vector2 = points[k]
		var b: Vector2 = points[(k + 1) % points.size()]
		var n: int = maxi(1, int(a.distance_to(b) * per_metre))
		for t: int in n + 1:
			_dot(image, to_pixel.call(a.lerp(b, float(t) / n)), 1, Color(0.95, 0.05, 0.05))
