extends SceneTree
## Pictures of the item models under the game's light (LookLight), toon-shaded as the game shows them.
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --audio-driver Dummy \
##     --resolution 1920x1080 --script tests/items/capture_items.gd -- --out <file.png> [--items tamer-ball,coin] [--close]
## The sheet: one column per item, one row per angle (front, three-quarter, side), each item the same
## size. --close: bigger, for one or two items. --flat: the plain materials, not toon-shaded.

const ANGLES: Array[float] = [0.0, 40.0, 90.0]
const ROW_NAMES: Array[String] = ["front", "three-quarter", "side"]


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var out: String = _arg(args, "--out", "user://item-sheet.png")
	var ids: Array[String] = ItemModel.IDS.duplicate()
	if args.has("--items"):
		ids.assign(_arg(args, "--items", "").split(","))
	var close: bool = args.has("--close")
	var toon: bool = not args.has("--flat")
	var world := Node3D.new()
	root.add_child(world)
	LookLight.add_to(world)
	var gap: float = 0.62 if not close else 1.0
	var tall: float = 0.42 if not close else 0.95
	var cols: int = ids.size()
	for row: int in ANGLES.size():
		for col: int in cols:
			var item: Node3D = ItemModel.make(ids[col], tall, toon)
			if item == null:
				continue
			world.add_child(item)
			var box: AABB = ItemModel.bounds(item)
			item.position = Vector3((col - (cols - 1) / 2.0) * gap, -(row - 1) * gap * 1.05 - box.get_center().y, 0.0)
			item.rotation_degrees.y = -ANGLES[row]
			var label := Label3D.new()
			label.text = ItemModel.NAMES.get(ids[col], ids[col]) if row == 0 else ""
			label.font_size = 40
			label.pixel_size = 0.0012
			label.outline_size = 12
			label.position = Vector3((col - (cols - 1) / 2.0) * gap, gap * 1.05 + 0.55 * gap, 0.0)
			world.add_child(label)
		var side := Label3D.new()
		side.text = ROW_NAMES[row]
		side.font_size = 32
		side.pixel_size = 0.0012
		side.outline_size = 10
		side.position = Vector3(-(cols / 2.0) * gap + 0.02, -(row - 1) * gap * 1.05 + 0.4 * gap, 0.0)
		side.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
		world.add_child(side)
	var camera := Camera3D.new()
	camera.fov = 22.0
	var half_up: float = tan(deg_to_rad(camera.fov / 2.0))
	var aspect: float = float(root.size.x) / float(root.size.y)
	var far: float = maxf((cols * gap + 0.5) / 2.0 / (half_up * aspect), (3.9 * gap * 1.05) / 2.0 / half_up)
	camera.position = Vector3(0.0, 0.25 * gap, far)
	world.add_child(camera)
	camera.look_at(Vector3(0.0, 0.15 * gap, 0.0))
	camera.current = true
	for i: int in 30:
		await process_frame
	DirAccess.make_dir_recursive_absolute(out.get_base_dir())
	var err: int = root.get_texture().get_image().save_png(out)
	print("ITEM SHEET %s: %s" % [out, error_string(err)])
	quit(0 if err == OK else 1)


func _arg(args: PackedStringArray, name: String, fallback: String) -> String:
	var at: int = args.find(name)
	return args[at + 1] if at >= 0 and at + 1 < args.size() else fallback
