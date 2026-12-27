extends SceneTree
## Speed profile of a fight on screen (BattleScreen), with a made-up save (never the player's): the
## two titans stand and idle while their moves fly. Not a test (the check does not run it); run it on
## a hidden screen, from the repo root:
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --audio-driver Dummy \
##     --resolution 1920x1080 --script tests/battle/profile_fight.gd
## `-- --story` measures Story Mode's town instead (the screen a fight takes the place of), to compare.
## `-- --place shellport --setting town` measures that place's stage (FightPlaces; default Hearthfield's wild area).
## `-- --hide Grass,Props` hides those stage nodes first (to see what each part costs).
## `-- --catch` measures the Heartbeat catch game instead of moves (it starts again whenever it ends).
## `-- --shows` plays the entrance and the power-move cutscenes too (a script skips them otherwise).
## Vsync is off while it runs (see _run).
## Prints one JSON line: the fight stage's GPU time (mean, 95th percentile, worst), the frame time,
## and the most draw calls and triangles seen in a frame.

const WARMUP: int = 90
const FRAMES: int = 450
const SAVE: String = "user://tests/profile/fight.json"


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	for suffix: String in ["", ".bak", ".tmp"]:
		DirAccess.remove_absolute(SAVE + suffix)
	DirAccess.make_dir_recursive_absolute(SAVE.get_base_dir())
	var out: FileAccess = FileAccess.open(SAVE, FileAccess.WRITE)
	out.store_string('{"version": 1, "titans": [], "coins": 20}\n')
	out.close()
	var save: GameSave = GameSave.of(root)
	save.use_file(SAVE)
	var party: Party = Party.open(save, GameTitans.of(root))
	party.fighters.clear()
	party.fighters.append(Fighter.make(party.titans, "blazehound", 12))
	var their: Array[Fighter] = [Fighter.make(party.titans, "tsunamaw", 30)]
	# Unthrottled, so the GPU runs at its full clock and the times compare (with vsync a light frame
	# runs at a low clock and takes as long as a heavy one).
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	var args: PackedStringArray = OS.get_cmdline_user_args()
	if args.has("--story"):
		await _story()
		return
	BattleScreen.shows_in_scripts = args.has("--shows")
	var fight := BattleScreen.new()
	# `-- --place <id> --setting <wild|town|gym|villain>` measures that place's stage (FightPlaces).
	var place: String = _value(args, "--place", GamePlaces.HEARTHFIELD)
	var setting: String = _value(args, "--setting", FightPlaces.WILD)
	if not FightPlaces.LOOKS.has(place) or not FightPlaces.SETTINGS.has(setting):
		push_error("profile_fight: no stage '%s %s'" % [place, setting])
		quit(1)
		return
	var gym: String = GamePlaces.gym_of(place) if setting == FightPlaces.GYM else ""
	fight.where = FightPlaces.where(place, setting in [FightPlaces.WILD, FightPlaces.NIGHT], gym, setting == FightPlaces.VILLAIN, null, setting == FightPlaces.NIGHT)
	root.add_child(fight)
	fight.begin(Battle.start(party, their, not gym.is_empty(), 5, gym if not gym.is_empty() else GameGyms.FIRST), "Profile")
	var view: SubViewport = fight.get_node("Root/StageView/Viewport") as SubViewport
	var hidden: String = args[args.find("--hide") + 1] if args.has("--hide") else ""
	for part: String in hidden.split(",", false):
		for found: Node in view.find_children(part, "", true, false):
			if found is Node3D:
				(found as Node3D).visible = false
			elif found is WorldEnvironment:
				(found as WorldEnvironment).environment = Environment.new()
	RenderingServer.viewport_set_measure_render_time(view.get_viewport_rid(), true)
	RenderingServer.viewport_set_measure_render_time(root.get_viewport_rid(), true)
	var catching: bool = args.has("--catch")
	if catching:
		fight.battle.foe().take(fight.battle.foe().hp() - 1)
		fight.refresh()
		fight._on_ball()
		if fight.catch_game == null:
			push_error("profile_fight --catch: the throw did not start (no ball, or no catching in this fight)")
			quit(1)
			return
	for i: int in WARMUP:
		await process_frame
	var frame_ms: PackedFloat64Array = []
	var gpu_ms: PackedFloat64Array = []
	var draw_calls: int = 0
	var primitives: int = 0
	for i: int in FRAMES:
		# A move every two seconds (its shot, burst and number are part of the cost).
		if catching:
			# Taps on the beats, and the game held in its beats (it never ends).
			var game: CatchGame = fight.catch_game
			if game.clock > CatchGame.beat_time(CatchGame.BEATS - 1):
				game.clock = CatchGame.LEAD_IN
				for b: int in CatchGame.BEATS:
					game.scores[b] = -1.0
			if game.on_beat():
				game.tap()
		elif i % 60 == 0 and fight.battle.phase == Battle.Phase.CHOOSE:
			fight._on_move(0)
		if fight.battle.phase == Battle.Phase.DODGE and fight.dodge_time > 1.1:
			fight.press_dodge()
		var started: int = Time.get_ticks_usec()
		await process_frame
		frame_ms.append((Time.get_ticks_usec() - started) / 1000.0)
		gpu_ms.append(RenderingServer.viewport_get_measured_render_time_gpu(view.get_viewport_rid())
				+ RenderingServer.viewport_get_measured_render_time_gpu(root.get_viewport_rid()))
		draw_calls = maxi(draw_calls, int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)))
		primitives = maxi(primitives, int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)))
	print(JSON.stringify({
		"scene": "catch" if catching else "fight", "shows": BattleScreen.shows_in_scripts, "place": place, "setting": setting, "hidden": hidden, "size": "%dx%d" % [root.size.x, root.size.y], "gpu": RenderingServer.get_video_adapter_name(),
		"gpu_ms": _stats(gpu_ms), "frame_ms": _stats(frame_ms), "max_draw_calls": draw_calls, "max_triangles": primitives,
	}))
	quit(0)


func _story() -> void:
	GameRouter.of(root).fade_time = 0.0
	await GameRouter.of(root).go("story")
	RenderingServer.viewport_set_measure_render_time(root.get_viewport_rid(), true)
	for i: int in WARMUP:
		await process_frame
	var gpu_ms: PackedFloat64Array = []
	var draw_calls: int = 0
	var primitives: int = 0
	for i: int in FRAMES:
		await process_frame
		gpu_ms.append(RenderingServer.viewport_get_measured_render_time_gpu(root.get_viewport_rid()))
		draw_calls = maxi(draw_calls, int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)))
		primitives = maxi(primitives, int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)))
	print(JSON.stringify({"scene": "story", "size": "%dx%d" % [root.size.x, root.size.y], "gpu_ms": _stats(gpu_ms),
		"max_draw_calls": draw_calls, "max_triangles": primitives}))
	quit(0)


func _stats(values: PackedFloat64Array) -> Dictionary:
	var sorted: Array = Array(values)
	sorted.sort()
	var total: float = 0.0
	for v: float in sorted:
		total += v
	return {"mean": snappedf(total / maxf(1.0, sorted.size()), 0.01), "p95": snappedf(sorted[int(sorted.size() * 0.95)], 0.01),
		"worst": snappedf(sorted[-1], 0.01)}


## The value after `flag` in `args`, or `fallback` when it is not there.
static func _value(args: PackedStringArray, flag: String, fallback: String) -> String:
	var i: int = args.find(flag)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback
