extends SceneTree
## Pictures of every fight stage (FightStage): each place's wild area, town, gym and villain night,
## from the fight's camera (the whole screen) and from the anime fight's shots (the stage alone),
## with the stage's triangles and draw calls in each frame. A made-up save, never the player's.
## Not a test (the check does not run it); run it on a hidden screen:
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --rendering-driver opengl3 \
##     --audio-driver Dummy --resolution 1920x1080 --script tests/battle/capture_fight_stages.gd -- --out <folder> \
##     [--only <place>] [--setting <setting>] [--shots wide,over_foe,...] [--mine <titan>] [--foe <titan>] [--no-hud]
##     [--shots "game,round -1 0,round 1 -1"] (the player looking round, right and up)
##     [--wide "eye x,y,z,look x,y,z,fov"] (another still view to try)
## For the iPad: a 1366x1024 screen and --resolution 1366x1024.
## Prints one JSON line per picture: {place, setting, shot, triangles, draw_calls}.

const SAVE: String = "user://tests/capture/fight-stages.json"
const SHOTS: Array[String] = ["game", "over_foe", "tamer", "leader", "sky", "high", "establish", "mine_low"]

var out: String = "user://fight-stages"


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	if args.has("--out"):
		out = args[args.find("--out") + 1]
	DirAccess.make_dir_recursive_absolute(out)
	var places: Array[String] = GamePlaces.ORDER.duplicate()
	if args.has("--only"):
		places = [args[args.find("--only") + 1]]
	var settings: Array[String] = FightPlaces.SETTINGS.duplicate()
	if args.has("--setting"):
		settings = [args[args.find("--setting") + 1]]
	var shots: Array[String] = SHOTS.duplicate()
	if args.has("--shots"):
		shots.assign(args[args.find("--shots") + 1].split(","))
	var mine_id: String = args[args.find("--mine") + 1] if args.has("--mine") else "blazehound"
	var foe_id: String = args[args.find("--foe") + 1] if args.has("--foe") else "tsunamaw"
	var wide: PackedFloat64Array = args[args.find("--wide") + 1].split_floats(",") if args.has("--wide") else PackedFloat64Array()
	for suffix: String in ["", ".bak", ".tmp"]:
		DirAccess.remove_absolute(SAVE + suffix)
	DirAccess.make_dir_recursive_absolute(SAVE.get_base_dir())
	var file: FileAccess = FileAccess.open(SAVE, FileAccess.WRITE)
	file.store_string('{"version": 1, "titans": [], "coins": 20}\n')
	file.close()
	var save: GameSave = GameSave.of(root)
	save.use_file(SAVE)
	var party: Party = Party.open(save, GameTitans.of(root))
	for place: String in places:
		for setting: String in settings:
			party.fighters.clear()
			party.fighters.append(Fighter.make(party.titans, mine_id, 12))
			var their: Array[Fighter] = [Fighter.make(party.titans, foe_id, 30)]
			var gym: String = GamePlaces.gym_of(place) if setting == FightPlaces.GYM else ""
			var fight := BattleScreen.new()
			fight.where = FightPlaces.where(place, setting in [FightPlaces.WILD, FightPlaces.NIGHT], gym, setting == FightPlaces.VILLAIN, null, setting == FightPlaces.NIGHT)
			root.add_child(fight)
			var started: int = Time.get_ticks_msec()
			fight.begin(Battle.start(party, their, not gym.is_empty(), 5, gym if not gym.is_empty() else GameGyms.FIRST), "Stage")
			print(JSON.stringify({"place": place, "setting": setting, "build_ms": Time.get_ticks_msec() - started}))
			var view: SubViewport = fight.get_node("Root/StageView/Viewport") as SubViewport
			# The shots from a camera of their own: the fight moves its own one back every frame.
			var eye := Camera3D.new()
			eye.cull_mask = fight.camera.cull_mask
			eye.near = fight.camera.near
			eye.far = fight.camera.far
			fight.camera.get_parent().add_child(eye)
			var all: Array[Array] = FightStage.shots(BattleScreen.MINE_AT, BattleScreen.FOE_AT, 1.0)
			for shot: String in shots:
				if shot.begins_with("round") or (shot == "game" and wide.size() < 7):
					# "round 1 -1": the player looks that way (right and up).
					var way: PackedFloat64Array = shot.trim_prefix("round").strip_edges().split_floats(" ")
					fight.camera.gaze = Vector2(way[0], way[1]) if shot.begins_with("round") else Vector2.ZERO
					fight.camera.make_current()
				elif shot == "game":
					eye.transform = Transform3D(Basis(), Vector3(wide[0], wide[1], wide[2])).looking_at(Vector3(wide[3], wide[4], wide[5]), Vector3.UP)
					eye.fov = wide[6]
					eye.make_current()
				else:
					for s: Array in all:
						if s[0] == shot:
							eye.transform = FightStage.shot_view(s)
							eye.fov = float(s[3])
							eye.make_current()
				for i: int in 40:
					await process_frame
				if fight.stage_set != null and fight.stage_set.bolt != null:
					# Held a moment after its brightest, however slow the frames: the bolt still there, the moon's shadows again.
					fight.stage_set.strike()
					fight.stage_set._process(FightSet.FLASH_TIME * 0.28)
					fight.stage_set.set_process(false)
					await process_frame
					await process_frame
				var rid: RID = view.get_viewport_rid()
				var tris: int = RenderingServer.viewport_get_render_info(rid, RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE,
					RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME)
				var calls: int = RenderingServer.viewport_get_render_info(rid, RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE,
					RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME)
				var shadow_tris: int = RenderingServer.viewport_get_render_info(rid, RenderingServer.VIEWPORT_RENDER_INFO_TYPE_SHADOW,
					RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME)
				var image: Image = (root.get_texture() if (shot == "game" or shot.begins_with("round")) and not args.has("--no-hud") else view.get_texture()).get_image()
				if fight.stage_set != null:
					fight.stage_set.set_process(true)
				image.save_jpg("%s/%s-%s-%s.jpg" % [out, place, setting, shot], 0.82)
				print(JSON.stringify({"place": place, "setting": setting, "shot": shot, "triangles": tris,
					"shadow_triangles": shadow_tris, "draw_calls": calls}))
			fight.queue_free()
			await process_frame
	quit()
