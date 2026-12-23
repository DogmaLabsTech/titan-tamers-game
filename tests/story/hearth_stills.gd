extends SceneTree
## Stills of Hearthfield's buildings and landmarks (HearthTown) for checking
## their look: the game camera with the tamer at each, an overview from high up, and close-ups of each
## building's and landmark's details. Not a test (the check does not run it); run it on a hidden
## screen, from the repo root:
##   env -u WAYLAND_DISPLAY xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 \
##     --rendering-driver opengl3 --audio-driver Dummy --resolution 1366x1024 --fixed-fps 30 \
##     --script tests/story/hearth_stills.gd -- --out <folder> [--only <view,view>] [--time <0 to 1>] \
##     [--tag <suffix>]
## Saves <folder>/<view><suffix>.png for each view. --time holds the time of day (0.5 noon, the
## default; 0.72 evening, 0.9 night).

const FRAMES: int = 40
## Game-camera views: [name, tamer's feet (x, z)].
const GAME: Array[Array] = [
	["game-start", Vector2(0.0, 5.0)],
	["game-street", Vector2(-1.0, -1.0)],
	["game-shop", Vector2(-7.3, -4.6)],
	["game-gym", Vector2(8.7, -8.4)],
	["game-home", Vector2(-7.3, 9.6)],
	["game-medical", Vector2(8.6, 10.2)],
	["game-depot", Vector2(-6.0, 11.4)],
	["game-caboose", Vector2(7.0, 13.0)],
	["game-tower", Vector2(13.0, -3.0)],
	["game-mural", Vector2(-13.5, -3.0)],
	["game-park", Vector2(-9.0, -11.5)],
	["game-gate", Vector2(0.0, -14.0)],
	["game-wild", Vector2(0.0, -24.0)],
	["game-shelter", Vector2(5.5, -18.5)],
	["game-dock", Vector2(13.0, -40.0)],
	["game-lookout", Vector2(12.5, -32.0)],
	["game-dig", Vector2(9.0, -46.0)],
]
## Close-ups and overviews: [name, camera, looking at].
const CLOSE: Array[Array] = [
	["overview-town", Vector3(0.0, 34.0, 30.0), Vector3(0.0, 0.0, -1.0)],
	["overview-wild", Vector3(0.0, 34.0, -8.0), Vector3(0.0, 0.0, -38.0)],
	["close-shop", Vector3(-5.4, 2.6, -1.0), Vector3(-8.6, 2.2, -7.0)],
	["close-shop-window", Vector3(-9.0, 1.4, -3.6), Vector3(-9.6, 1.0, -5.9)],
	["close-gym", Vector3(11.5, 3.0, -4.0), Vector3(8.7, 2.4, -11.0)],
	["close-gym-door", Vector3(9.8, 1.6, -7.0), Vector3(8.7, 1.4, -9.6)],
	["close-home", Vector3(-4.6, 2.4, 11.5), Vector3(-8.0, 1.6, 6.5)],
	["close-home-porch", Vector3(-6.8, 1.3, 9.6), Vector3(-8.5, 0.8, 7.2)],
	["close-medical", Vector3(11.5, 2.6, 12.5), Vector3(8.6, 2.0, 6.5)],
	["close-medical-door", Vector3(9.3, 1.5, 10.6), Vector3(8.6, 1.3, 8.0)],
	["close-depot", Vector3(-6.0, 3.2, 19.5), Vector3(-9.0, 1.8, 14.4)],
	["close-caboose", Vector3(11.0, 2.4, 21.0), Vector3(8.75, 1.8, 16.6)],
	["close-tower", Vector3(11.0, 3.0, -2.0), Vector3(15.2, 5.5, -7.5)],
	["close-mural", Vector3(-12.0, 1.8, -3.0), Vector3(-17.3, 1.2, -3.0)],
	["close-footbridge", Vector3(-8.0, 1.8, -10.5), Vector3(-10.0, 0.2, -14.5)],
	["close-culvert", Vector3(-15.0, 1.4, -12.5), Vector3(-17.3, 0.4, -14.5)],
	["close-arch", Vector3(2.5, 2.6, -12.5), Vector3(0.0, 3.0, -18.0)],
	["close-shelter", Vector3(6.5, 2.4, -17.0), Vector3(9.5, 1.2, -21.5)],
	["close-dock", Vector3(14.0, 1.6, -35.0), Vector3(10.5, 0.0, -38.0)],
	["close-lookout", Vector3(11.5, 2.5, -30.0), Vector3(15.8, 2.0, -32.5)],
	["close-dig", Vector3(7.0, 3.0, -45.5), Vector3(11.0, 0.6, -52.0)],
	["close-mastodon", Vector3(10.0, 2.0, -50.5), Vector3(12.0, 1.0, -55.0)],
]


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	var out: String = _arg("--out", "")
	if out.is_empty():
		push_error("hearth_stills: give -- --out <folder>")
		quit(1)
		return
	DirAccess.make_dir_recursive_absolute(out)
	var only: PackedStringArray = _arg("--only", "").split(",", false)
	var tag: String = _arg("--tag", "")
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	var screen: StoryScreen = current_scene as StoryScreen
	var day: DayCycle = screen.get_node("World/DayCycle") as DayCycle
	day.held = true
	day.time = fposmod(float(_arg("--time", "0.5")), 1.0)
	day.apply()
	var still := Camera3D.new()
	still.fov = 50.0
	still.far = 300.0
	screen.get_node("World").add_child(still)
	var failed: int = 0
	for view: Array in GAME:
		if not only.is_empty() and not view[0] in only:
			continue
		var at: Vector2 = view[1]
		screen.tamer().place_at(Vector3(at.x, WildLayout.floor_height(at.x, at.y), at.y))
		screen.camera().make_current()
		screen.camera().snap()
		failed += await _save(out, view[0] + tag)
	# The close-ups show the world alone (the tamer could stand in a shot): it waits at the start,
	# where nothing stands between it and the game camera, so nothing is faded for it.
	screen.tamer().place_at(TownLayout.START)
	screen.camera().snap()
	screen.tamer().visible = false
	for view: Array in CLOSE:
		if not only.is_empty() and not view[0] in only:
			continue
		still.look_at_from_position(view[1], view[2])
		still.make_current()
		failed += await _save(out, view[0] + tag)
	quit(1 if failed > 0 else 0)


## Lets the frames run, then saves the window as <out>/<name>.png; 1 if it could not.
func _save(out: String, name: String) -> int:
	for i: int in FRAMES:
		await process_frame
	await RenderingServer.frame_post_draw
	var image: Image = root.get_texture().get_image()
	var path: String = out.path_join(name + ".png")
	var err: Error = image.save_png(path)
	if err != OK:
		push_error("hearth_stills: could not save %s (%s)" % [path, error_string(err)])
		return 1
	print("saved %s" % path)
	return 0
