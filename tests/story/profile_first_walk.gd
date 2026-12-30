extends SceneTree
## Times Story Mode's first minute on screen, with a made-up save (never the player's): the opening, a trip, standing
## still and the first walk by day and by night. What DrawAhead and FightWarm draw while the screen is dark may not
## stop the game later. Not a test (the check does not run it); run it on a hidden screen, never on the real desktop:
##   gamescope --backend headless -W 1920 -H 1080 -w 1920 -h 1080 -r 120 -- godot --fullscreen --path . \
##     --audio-driver Dummy --script tests/story/profile_first_walk.gd -- --place cinder-hollow
## The graphics card's programs are kept between runs: for a player's first time after an update, give it an empty
## XDG_DATA_HOME and MESA_SHADER_CACHE_DIR; run it again with the same two for every time after that.
## `-- --cold-walk` draws nothing ahead, to compare.
## Prints one JSON line for each part: frames, the worst one (ms), how many took over 25 and 50 ms, and how many
## programs were made meanwhile. The opening and the trip count their dark frames too.

const SAVE: String = "user://tests/profile/first-walk.json"
## Enough to open every place a trip can go to.
const BADGES: Array[String] = ["first", "tide", "ember", "gale", "star"]
const LEG: float = 2.0
const MADE: Array[Performance.Monitor] = [Performance.PIPELINE_COMPILATIONS_CANVAS, Performance.PIPELINE_COMPILATIONS_MESH,
	Performance.PIPELINE_COMPILATIONS_SURFACE, Performance.PIPELINE_COMPILATIONS_DRAW, Performance.PIPELINE_COMPILATIONS_SPECIALIZATION]

var _frames: PackedFloat64Array = []
var _last: int = 0
var _made: int = 0


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var place: String = args[args.find("--place") + 1] if args.has("--place") else GamePlaces.HEARTHFIELD
	for suffix: String in ["", ".bak", ".tmp"]:
		DirAccess.remove_absolute(SAVE + suffix)
	DirAccess.make_dir_recursive_absolute(SAVE.get_base_dir())
	var out: FileAccess = FileAccess.open(SAVE, FileAccess.WRITE)
	out.store_string(JSON.stringify({"version": 1, "titans": [], "coins": 20, "badges": BADGES}))
	out.close()
	GameSave.of(root).use_file(SAVE)
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	DrawAhead.in_scripts = not args.has("--cold-walk")
	process_frame.connect(func() -> void:
		var now: int = Time.get_ticks_usec()
		_frames.append((now - _last) / 1000.0)
		_last = now)
	await process_frame
	_start()
	await GameRouter.of(root).go("story")
	_say("opening")
	var screen: StoryScreen = current_scene as StoryScreen
	if place != GamePlaces.HEARTHFIELD:
		var way: PlaceTravel = screen.get_node("PlaceTravel") as PlaceTravel
		_start()
		if not way.go(place):
			push_error("profile_first_walk: no trip to '%s'" % place)
			quit(1)
			return
		while way.travelling():
			await process_frame
		_say("trip")
	var day: DayCycle = screen.get_node("World/DayCycle") as DayCycle
	day.held = true
	StoryControls.ensure_actions()
	for at: float in [0.5, 0.92]:
		_start()
		day.time = at
		day.apply()
		await create_timer(LEG).timeout
		_say("stand at %.2f" % at)
		_start()
		for way: StringName in [StoryControls.UP, StoryControls.RIGHT, StoryControls.DOWN, StoryControls.LEFT, StoryControls.LEFT, StoryControls.UP]:
			Input.action_press(way)
			await create_timer(LEG).timeout
			Input.action_release(way)
		_say("walk at %.2f" % at)
	quit()


func _programs() -> int:
	var sum: int = 0
	for one: Performance.Monitor in MADE:
		sum += int(Performance.get_monitor(one))
	return sum


func _start() -> void:
	_frames.clear()
	_last = Time.get_ticks_usec()
	_made = _programs()


func _say(part: String) -> void:
	var worst: float = 0.0
	var over: Array[int] = [0, 0]
	for ms: float in _frames:
		worst = maxf(worst, ms)
		over[0] += int(ms > 25.0)
		over[1] += int(ms > 50.0)
	print(JSON.stringify({"part": part, "frames": _frames.size(), "worst_ms": snappedf(worst, 0.1), "over_25": over[0], "over_50": over[1],
		"programs": _programs() - _made}))
