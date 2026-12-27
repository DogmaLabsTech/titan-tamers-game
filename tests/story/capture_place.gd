extends SceneTree
## Stills of one place from the same views for every place (the world kit, docs/world-kit.md), so
## places can be compared like for like: the game's own camera over the tamer at a spot,
## and a high overview of the whole town and wild area. Builds the place as the game does (Story Mode
## on a hidden screen; a made-up save with every badge, never the player's).
## Not part of tests/check.sh. From the repo root:
##   env -u WAYLAND_DISPLAY xvfb-run -a -s "-screen 0 1920x1080x24" godot --display-driver x11 \
##     --rendering-driver opengl3 --audio-driver Dummy --path . --script tests/story/capture_place.gd -- \
##     <place id> [--spot overview|street|gym|wild|all|<x,z,yaw>] [--time dawn|noon|dusk|night] \
##     [--size 1366x1024|1920x1080] [--out <folder>] [--profile] [--check] [--no-stills]
## <place id>: hearthfield (Hearthfield), shellport, cinder-hollow, galecrest, starfall-summit, or a
## zorblax (the world kit's made-up place with every key: tests/story/world_kit_demo.gd). --spot: all (the default) takes the four named views;
## street is the tamer at the town's start facing north, gym before the gym's door, wild in the wild
## area, overview from high above; x,z,yaw is the tamer at (x, z) from the place's middle (in the world
## for hearthfield) turned yaw degrees. --time: noon by default. --size: 1366x1024 by default.
## --out: user://captures/places by default. Files: <out>/<place>-<spot>-<time>-<width>.png.
## --profile also prints, per view, the draw calls, triangles and frame time (averaged over 60 frames;
## under xvfb the GL is software, so compare frame times only with each other), at noon, dusk and night and
## at both sizes in one run (only the --time or --size given, when one is), then each view's worst case:
##   WORST <place> <view> draw_calls=<n> (<time> <size>) triangles=<n> (<time> <size>) <share of the budget> ok|OVER
## --check: as --profile, and the run fails (exit 1) when a game-camera view is over the budget (BUDGET_CALLS,
## BUDGET_TRIANGLES; the overview is for looking only). --no-stills: no pictures. tests/check_budget.sh
## runs it for every place.
## --camera=a: from the low camera the game opens with, not the high one the views and the budget were made for.

const SAVE: String = '{"version": 1, "titans": [{"id": "bubbo", "nickname": "Blub"}], "badges": ["first", "tide", "ember", "gale", "star"]}'
const TIMES: Dictionary[String, float] = {"dawn": 0.27, "noon": 0.5, "dusk": 0.73, "night": 0.92}
const NAMED: Array[String] = ["overview", "street", "gym", "wild"]
## The wild area's spot (from a place's middle; Hearthfield's in the world) and the overview: its
## middle (from the place's middle) and the camera's place from there.
const WILD_SPOT: Vector2 = Vector2(-1.0, -31.0)
const HOME_WILD: Vector2 = Vector2(-1.0, -38.0)
const OVERVIEW_MIDDLE: Vector3 = Vector3(0.0, 0.0, -19.0)
const OVERVIEW_EYE: Vector3 = Vector3(0.0, 66.0, 46.0)
const OVERVIEW_FOV: float = 52.0
## Frames to let the place settle (shadows, the camera's glide) and to average a profile over.
const SETTLE: int = 40
const PROFILE_FRAMES: int = 60
## The budget of one game-camera view (docs/world-kit.md, "Budget"), and what a profile goes through.
const BUDGET_CALLS: int = 245
const BUDGET_TRIANGLES: int = 132000
const PROFILE_TIMES: Array[String] = ["noon", "dusk", "night"]
const PROFILE_SIZES: Array[String] = ["1366x1024", "1920x1080"]

var screen: StoryScreen
var travel: PlaceTravel
var place: String = ""
var out_folder: String = ""
var width: String = ""
## The HUD's layers and controls the overview hid (shown again after it).
var _hud_hidden: Array[Node] = []
## A profile's worst case per view: {view: [draw calls, where, triangles, where]}.
var worst: Dictionary[String, Array] = {}
var stills: bool = true


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	# The views to compare and the budget are the high camera's; --camera=a gives the one the game opens with.
	FollowCamera.opens_with = FollowCamera.HIGH
	place = args[0] if not args.is_empty() and not args[0].begins_with("--") else ""
	if place == WorldKitDemo.ID:
		PlaceMaps.add_test_place(place, WorldKitDemo.data())
	if place.is_empty() or not (place == GamePlaces.HEARTHFIELD or PlaceMaps.has(place)):
		push_error("capture_place: give a place id first (%s)" % ", ".join(GamePlaces.ORDER))
		quit(1)
		return
	out_folder = _arg("--out", ProjectSettings.globalize_path("user://captures/places"))
	DirAccess.make_dir_recursive_absolute(out_folder)
	var profile: bool = args.has("--profile") or args.has("--check")
	stills = not args.has("--no-stills")
	var times: Array[String] = PROFILE_TIMES if profile and not args.has("--time") else ([_arg("--time", "noon")] as Array[String])
	var sizes: Array[String] = PROFILE_SIZES if profile and not args.has("--size") else ([_arg("--size", "1366x1024")] as Array[String])
	if not TIMES.has(times[0]):
		push_error("capture_place: --time is one of %s" % ", ".join(TIMES.keys()))
		quit(1)
		return
	_resize(sizes[0])
	var file: String = "user://tests/capture-place/save.json"
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var save: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	save.store_string(SAVE)
	save.close()
	GameSave.of(root).use_file(file)
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	screen = current_scene as StoryScreen
	travel = screen.get_node("PlaceTravel") as PlaceTravel
	if place != GamePlaces.HEARTHFIELD:
		travel.go_now(place)
	var day: DayCycle = screen.get_node("World/DayCycle") as DayCycle
	day.held = true
	var spot: String = _arg("--spot", "all")
	var spots: Array[String] = NAMED if spot == "all" else ([spot] as Array[String])
	for size: String in sizes:
		_resize(size)
		for time_name: String in times:
			day.time = TIMES[time_name]
			day.apply()
			for view: String in spots:
				await _take(view, time_name, profile)
	DirAccess.remove_absolute(file)
	var over: int = 0
	for view: String in worst:
		over += 1 if _report(view) else 0
	if args.has("--check") and (over > 0 or worst.size() < spots.size()):
		push_error("capture_place: %d view(s) of %s over the budget, %d of %d measured" % [over, place, worst.size(), spots.size()])
		quit(1)
		return
	quit(0)


func _resize(words: String) -> void:
	var parts: PackedStringArray = words.split("x")
	var size := Vector2i(int(parts[0]), int(parts[1]))
	DisplayServer.window_set_size(size)
	root.size = size
	width = str(size.x)


## Prints view `view`'s worst case and says whether it is over the budget.
func _report(view: String) -> bool:
	var w: Array = worst[view]
	var looking: bool = view == "overview"
	var over: bool = not looking and is_over(int(w[0]), int(w[2]))
	var share: float = maxf(float(w[0]) / BUDGET_CALLS, float(w[2]) / BUDGET_TRIANGLES) * 100.0
	print("WORST %s %s draw_calls=%d (%s) triangles=%d (%s) %d%% %s" % [place, view, w[0], w[1], w[2], w[3], ceili(share),
			"for looking only" if looking else ("OVER" if over else "ok")])
	return over


static func is_over(calls: int, triangles: int) -> bool:
	return calls > BUDGET_CALLS or triangles > BUDGET_TRIANGLES


## One view: the tamer put at its spot (or the overview camera on), settled, saved, and profiled.
func _take(view: String, time_name: String, profile: bool) -> void:
	var overview: Camera3D = null
	if view == "overview":
		overview = _overview_camera()
		_show_hud(false)
	else:
		var at: Array = _spot(view)
		if at.is_empty():
			push_error("capture_place: no spot '%s'" % view)
			return
		screen.tamer().place_at(at[0], at[1])
		screen.camera().snap()
	await _frames(SETTLE)
	var label: String = view.replace(",", "_")
	if stills:
		await _save("%s/%s-%s-%s-%s.png" % [out_folder, place, label, time_name, width])
	if profile:
		await _profile(label, time_name)
	if overview != null:
		_show_hud(true)
		overview.queue_free()
		screen.camera().make_current()
		await _frames(2)


## Where the tamer stands for a named view (or "x,z,yaw"): [feet in the world, yaw in radians].
func _spot(view: String) -> Array:
	var home: bool = place == GamePlaces.HEARTHFIELD
	match view:
		"street":
			return [TownLayout.START if home else PlaceMaps.start(place), 0.0]
		"wild":
			return [Vector3(HOME_WILD.x, 0.0, HOME_WILD.y) if home else PlaceMaps.world(place, WILD_SPOT), 0.0]
		"gym":
			var doors: BuildingDoors = screen.get_node("Doors") as BuildingDoors
			var gym: int = doors.houses.buildings.find("gym")
			if gym < 0:
				return []
			var door: Array[Vector3] = doors.houses.door_of(gym)
			return [(doors.step_out_of(gym)[0] as Vector3) + door[1] * 2.5, atan2(-door[1].x, -door[1].z) + PI]
	var parts: PackedStringArray = view.split(",")
	if parts.size() != 3:
		return []
	var flat := Vector2(float(parts[0]), float(parts[1]))
	return [Vector3(flat.x, 0.0, flat.y) if home else PlaceMaps.world(place, flat), deg_to_rad(float(parts[2]))]


func _overview_camera() -> Camera3D:
	var middle: Vector3 = OVERVIEW_MIDDLE + (Vector3.ZERO if place == GamePlaces.HEARTHFIELD else PlaceMaps.origin(place))
	var eye := Camera3D.new()
	eye.name = "OverviewCamera"
	eye.fov = OVERVIEW_FOV
	eye.far = 400.0
	screen.get_node("World").add_child(eye)
	eye.look_at_from_position(middle + OVERVIEW_EYE, middle, Vector3.UP)
	eye.make_current()
	screen.tamer().place_at(TownLayout.START if place == GamePlaces.HEARTHFIELD else PlaceMaps.start(place))
	return eye


## The screen's buttons and words (its CanvasLayers), hidden for the overview: only the place shows.
## Hides the HUD for the overview, then shows again only what was showing before (the title the
## story hides, a closed panel or veil stay hidden).
func _show_hud(on: bool) -> void:
	if on:
		for item: Object in _hud_hidden:
			item.set(&"visible", true)
		_hud_hidden.clear()
		return
	var items: Array[Node] = screen.find_children("*", "CanvasLayer", true, false)
	items.append_array(screen.get_children().filter(func(n: Node) -> bool: return n is Control))
	for item: Node in items:
		if item.get(&"visible"):
			item.set(&"visible", false)
			_hud_hidden.append(item)


func _profile(view: String, time_name: String) -> void:
	var start: int = Time.get_ticks_usec()
	var calls: int = 0
	var triangles: int = 0
	for i: int in PROFILE_FRAMES:
		await RenderingServer.frame_post_draw
		calls = maxi(calls, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME))
		triangles = maxi(triangles, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))
	var ms: float = (Time.get_ticks_usec() - start) / 1000.0 / PROFILE_FRAMES
	var at: String = "%s %dx%d" % [time_name, root.size.x, root.size.y]
	print("PROFILE %s %s %s draw_calls=%d triangles=%d frame_ms=%.1f" % [place, view, at, calls, triangles, ms])
	worst[view] = worse(worst.get(view, [0, "", 0, ""]), calls, triangles, at)


## The worst case `so_far` ([draw calls, where, triangles, where]) with one more measurement.
static func worse(so_far: Array, calls: int, triangles: int, at: String) -> Array:
	var out: Array = so_far.duplicate()
	if calls > int(out[0]):
		out[0] = calls
		out[1] = at
	if triangles > int(out[2]):
		out[2] = triangles
		out[3] = at
	return out


func _frames(count: int) -> void:
	for i: int in count:
		await process_frame


func _save(path: String) -> void:
	await RenderingServer.frame_post_draw
	var image: Image = root.get_texture().get_image()
	var err: Error = image.save_png(path)
	if err != OK:
		push_error("capture_place: could not save %s (%s)" % [path, error_string(err)])
	else:
		print("saved %s (%dx%d)" % [path, image.get_width(), image.get_height()])
