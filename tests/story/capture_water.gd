extends SceneTree
## Every kind of water in Story Mode from low by its shore, where it mirrors the sky (water_sky.gdshaderinc), in one
## run: noon, sunset and night, stills or a film, and what a frame costs. A made-up save with every badge, never the
## player's. Not part of tests/check.sh. From the repo root:
##   env -u WAYLAND_DISPLAY xvfb-run -a -s "-screen 0 1920x1080x24" godot --display-driver x11 --rendering-driver opengl3 \
##     --rendering-method gl_compatibility --audio-driver Dummy --fixed-fps 30 --path . --script tests/story/capture_water.gd -- \
##     --out <folder> [--views pond,river,...] [--times noon,sunset,night] [--size 1280x720] [--profile] [--film <seconds>]
## Files: <out>/<view>-<time>.png; a film's frames <out>/<view>-<time>/0001.jpg and on, the camera drifting sideways.
## With --day <seconds> a film runs from noon into the night in that time (its first --times is not used).
## --profile prints draw calls, triangles and the frame's time (software GL here: compare two runs only with each other).

const SAVE: String = '{"version": 1, "titans": [{"id": "bubbo", "nickname": "Blub"}], "badges": ["first", "tide", "ember", "gale", "star"]}'
const TIMES: Dictionary[String, float] = {"dawn": 0.27, "morning": 0.34, "noon": 0.5, "evening": 0.68, "sunset": 0.725, "twilight": 0.77, "night": 0.92}
## Each view: its place, where the camera stands and what it looks at (m from the place's middle; the world in Hearthfield).
const VIEWS: Dictionary[String, Array] = {
	"pond": ["hearthfield", Vector3(7.6, 1.5, -32.2), Vector3(6.6, 0.0, -40.0)],
	"pond-sun": ["hearthfield", Vector3(3.6, 1.5, -43.2), Vector3(8.6, 0.0, -35.6)],
	"pond-west": ["hearthfield", Vector3(12.6, 1.5, -38.6), Vector3(5.0, 0.0, -38.0)],
	"river": ["hearthfield", Vector3(-9.0, 1.7, -36.6), Vector3(-17.0, -0.3, -43.4)],
	"creek": ["hearthfield", Vector3(-4.2, 1.6, -11.0), Vector3(-7.4, -0.3, -15.4)],
	"tide-river": ["shellport", Vector3(7.6, 2.4, 17.2), Vector3(12.0, 0.0, 25.0)],
	"tide-river-west": ["shellport", Vector3(-6.4, 2.4, 17.4), Vector3(-19.0, 0.0, 24.0)],
	"gorge": ["shellport", Vector3(-6.6, 1.8, -24.0), Vector3(-12.6, 0.0, -29.0)],
	"falls": ["shellport", Vector3(-5.4, 1.8, -47.0), Vector3(-8.2, 1.2, -55.0)],
	"brook": ["shellport", Vector3(-3.4, 1.4, -23.4), Vector3(-6.4, 0.0, -26.4)],
	"puddle": ["shellport", Vector3(-7.4, 1.3, 1.2), Vector3(-5.4, 0.0, -0.8)],
	"lake": ["cinder-hollow", Vector3(-8.0, 1.6, -31.6), Vector3(-14.0, 0.0, -36.0)],
	"ember": ["cinder-hollow", Vector3(19.6, 2.4, 2.0), Vector3(28.0, 0.0, -5.0)],
	"mill-puddle": ["cinder-hollow", Vector3(-0.4, 1.3, 15.4), Vector3(1.1, 0.0, 12.8)],
	"spring": ["starfall-summit", Vector3(-13.6, 1.4, -42.4), Vector3(-16.4, 0.0, -45.4)],
	"lantern-pond": ["lantern-hollow", Vector3(4.4, 1.7, -11.0), Vector3(8.0, 0.0, -17.0)],
	"cove": ["moonwater-cove", Vector3(-1.0, 1.8, -3.0), Vector3(0.6, 0.2, -14.0)],
	"throne": ["moonwater-cove", Vector3(2.6, 1.9, -28.4), Vector3(0.0, 1.8, -35.4)],
	"cove-pool": ["moonwater-cove", Vector3(1.6, 1.8, -25.4), Vector3(0.0, 0.0, -31.4)],
}
const DEFAULT_TIMES: String = "noon,sunset,night"
const SETTLE_PLACE: int = 24
const SETTLE_TIME: int = 6
const PROFILE_FRAMES: int = 30
## A film's camera goes this far sideways a second (m).
const DRIFT: float = 0.22

var screen: StoryScreen
var day: DayCycle
var eye: Camera3D
var out: String = ""


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	out = _arg("--out", ProjectSettings.globalize_path("user://captures/water"))
	DirAccess.make_dir_recursive_absolute(out)
	var views: PackedStringArray = _arg("--views", ",".join(VIEWS.keys())).split(",")
	var times: PackedStringArray = _arg("--times", DEFAULT_TIMES).split(",")
	var parts: PackedStringArray = _arg("--size", "1280x720").split("x")
	var size := Vector2i(int(parts[0]), int(parts[1]))
	DisplayServer.window_set_size(size)
	root.size = size
	var file: String = "user://tests/capture-water-%d/save.json" % OS.get_process_id()
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var save: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	save.store_string(SAVE)
	save.close()
	GameSave.of(root).use_file(file)
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	screen = current_scene as StoryScreen
	day = screen.get_node("World/DayCycle") as DayCycle
	day.held = true
	eye = Camera3D.new()
	eye.fov = 50.0
	eye.far = 400.0
	screen.get_node("World").add_child(eye)
	var here: String = GamePlaces.HEARTHFIELD
	for view: String in views:
		if not VIEWS.has(view):
			push_error("capture_water: no view '%s'" % view)
			continue
		var place: String = VIEWS[view][0]
		if place != here:
			(screen.get_node("PlaceTravel") as PlaceTravel).go_now(place)
			here = place
		_stand(view)
		RenderingServer.render_loop_enabled = false
		await _frames(SETTLE_PLACE)
		RenderingServer.render_loop_enabled = true
		await _take(view, times)
	print("capture_water: done")
	DirAccess.remove_absolute(file)
	DirAccess.remove_absolute(file.get_base_dir())
	quit(0)


## Puts the camera at `view`, the tamer behind it (so the place round it is awake), and hides the buttons and words.
func _stand(view: String) -> void:
	var middle: Vector3 = Vector3.ZERO if VIEWS[view][0] == GamePlaces.HEARTHFIELD else PlaceMaps.origin(VIEWS[view][0])
	var from: Vector3 = middle + VIEWS[view][1]
	var to: Vector3 = middle + VIEWS[view][2]
	var back: Vector3 = (from - to) * Vector3(1.0, 0.0, 1.0)
	var feet: Vector3 = from + back.normalized() * 1.5
	screen.tamer().place_at(Vector3(feet.x, 0.0, feet.z), 0.0)
	eye.look_at_from_position(from, to, Vector3.UP)
	eye.make_current()
	for item: Node in screen.find_children("*", "CanvasLayer", true, false):
		item.set(&"visible", false)
	for item: Node in screen.get_children():
		if item is Control:
			(item as Control).visible = false


func _take(view: String, times: PackedStringArray) -> void:
	var film: float = float(_arg("--film", "0"))
	var whole_day: float = float(_arg("--day", "0"))
	if whole_day > 0.0:
		await _film(view, "day", whole_day, true)
		return
	for name: String in times:
		day.time = TIMES[name]
		day.apply()
		await _frames(SETTLE_TIME)
		if film > 0.0:
			await _film(view, name, film, false)
			continue
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png("%s/%s-%s.png" % [out, view, name])
		if OS.get_cmdline_user_args().has("--profile"):
			await _profile(view, name)


func _film(view: String, name: String, seconds: float, through_the_day: bool) -> void:
	var folder: String = "%s/%s-%s" % [out, view, name]
	DirAccess.make_dir_recursive_absolute(folder)
	var side: Vector3 = eye.global_basis.x
	var start: Vector3 = eye.global_position - side * DRIFT * seconds / 2.0
	var count: int = int(seconds * 30.0)
	for i: int in count:
		var gone: float = float(i) / count
		eye.global_position = start + side * DRIFT * seconds * gone
		if through_the_day:
			day.time = lerpf(TIMES["noon"], TIMES["night"], gone)
			day.apply()
		await process_frame
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_jpg("%s/%04d.jpg" % [folder, i + 1], 0.94)


func _profile(view: String, name: String) -> void:
	var viewport: RID = root.get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(viewport, true)
	var calls: int = 0
	var triangles: int = 0
	var took: PackedFloat64Array = []
	for i: int in PROFILE_FRAMES:
		var from: int = Time.get_ticks_usec()
		await RenderingServer.frame_post_draw
		took.append((Time.get_ticks_usec() - from) / 1000.0)
		calls = maxi(calls, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME))
		triangles = maxi(triangles, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))
	took.sort()
	print("PROFILE %s %s draw_calls=%d triangles=%d frame_ms=%.1f" % [view, name, calls, triangles, took[took.size() / 2]])


func _frames(count: int) -> void:
	for i: int in count:
		await process_frame
