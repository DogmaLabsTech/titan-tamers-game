extends SceneTree
## Screenshots of the town and close-ups of its pieces, on a hidden screen.
## Not a test (the check does not run it). From the repo root:
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --resolution 1366x1024 \
##     --fixed-fps 30 --script tests/story/capture_town.gd -- --out <file.png> --view <view> [--frames <n>]
## --frames: how many frames to let run before the shot (45 by default); two shots of one view at
## different frame counts show the wind (crowns move, trunks stay).
## Views: town (the whole town from above the south hedge), house (the first house's front),
## house-side (its east gable),
## house-back (a house turned round, seen from behind), gate, tree, tree-pine, tree-fruit (the first
## tree spot of that kind), fade (the tamer behind the first house, which fades), door (the tamer on
## the first house's porch step, its door open), bushes (the town's bushes, from above the middle).

const FRAMES: int = 45


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	var out: String = _arg("--out", "")
	var view: String = _arg("--view", "town")
	if out.is_empty():
		push_error("capture_town: give -- --out <file.png>")
		quit(1)
		return
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	var screen: StoryScreen = current_scene as StoryScreen
	if not _frame(screen, view):
		push_error("capture_town: unknown view %s" % view)
		quit(1)
		return
	for i: int in int(_arg("--frames", str(FRAMES))):
		await process_frame
	await RenderingServer.frame_post_draw
	var image: Image = root.get_texture().get_image()
	var err: Error = image.save_png(out)
	if err != OK:
		push_error("capture_town: could not save %s (%s)" % [out, error_string(err)])
		quit(1)
		return
	print("saved %s (%dx%d)" % [out, image.get_width(), image.get_height()])
	quit(0)


## Sets up the view; false for a view it does not know.
func _frame(screen: StoryScreen, view: String) -> bool:
	var first_house: Vector3 = TownLayout.HOUSES[0][1]
	match view:
		"town":
			_look(screen, Vector3(0.0, 30.0, 27.0), Vector3(0.0, 0.0, -3.0))
		"house":
			_look(screen, first_house + Vector3(3.5, 4.0, 8.5), first_house + Vector3(0.0, 1.8, 0.0))
		"house-side":
			_look(screen, first_house + Vector3(8.5, 3.5, 2.5), first_house + Vector3(0.0, 2.2, 0.0))
		"house-back":
			var turned: Vector3 = TownLayout.HOUSES[2][1]
			_look(screen, turned + Vector3(-3.5, 4.5, 9.0), turned + Vector3(0.0, 1.8, 0.0))
		"door":
			var step: Vector3 = first_house + TownLayout.door_offset(0) + Vector3(0.0, 0.0, 0.5)
			screen.tamer().place_at(step)
			_look(screen, first_house + Vector3(2.5, 3.2, 8.0), first_house + Vector3(0.5, 1.6, 1.5))
		"bushes":
			_look(screen, Vector3(0.0, 17.0, 14.0), Vector3(0.0, 0.0, -1.0))
		"gate":
			_look(screen, TownLayout.GATE_POSITION + Vector3(2.0, 3.0, 7.0), TownLayout.GATE_POSITION + Vector3(0.0, 1.5, 0.0))
		"fade":
			var north_wall: float = TownLayout.house_box(0).position.z
			screen.tamer().place_at(Vector3(first_house.x - 0.5, 0.0, north_wall - 0.5))
			screen.camera().snap()
		_:
			if not view in TownPieces.TREE_KINDS:
				return false
			var spot: int = range(TownLayout.TREES.size()).filter(func(i: int) -> bool: return TownPieces.tree_kind(i, false) == view)[0]
			var tree: Vector3 = TownLayout.TREES[spot]
			_look(screen, _clear_spot(tree, [Vector3(2.5, 3.2, 6.5), Vector3(-2.5, 3.2, 6.5), Vector3(0.0, 5.0, 7.0)]), tree + Vector3(0.0, 2.0, 0.0))
	return true


## The first of `offsets` from `tree` that is not inside a house or another tree's crown.
func _clear_spot(tree: Vector3, offsets: Array[Vector3]) -> Vector3:
	for offset: Vector3 in offsets:
		var at: Vector3 = tree + offset
		var ground := Vector3(at.x, 0.0, at.z)
		var clear: bool = true
		for i: int in TownLayout.HOUSES.size():
			if TownLayout.house_box(i).grow(1.0).has_point(ground + Vector3(0.0, 0.5, 0.0)):
				clear = false
		for other: Vector3 in TownLayout.TREES:
			if other != tree and Vector2(other.x - at.x, other.z - at.z).length() < 2.0:
				clear = false
		if clear:
			return at
	push_warning("capture_town: no clear camera spot near the tree at %s; the picture may be blocked" % tree)
	return tree + offsets[-1]


## Swaps the follow camera for a still one at `from`, looking at `at`.
func _look(screen: StoryScreen, from: Vector3, at: Vector3) -> void:
	var cam := Camera3D.new()
	cam.fov = 50.0
	screen.get_node("World").add_child(cam)
	cam.look_at_from_position(from, at)
	cam.make_current()
