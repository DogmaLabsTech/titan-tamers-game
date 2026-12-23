extends SceneTree
## Pictures of how two fighters live while they wait and react (TitanFigure's life), side on and close: the breath,
## the look at the other one, each little thing, the ducking when the other attacks, the head shake after a hit, the worn-out
## droop. Not a test (the check does not run it). Run it on a hidden screen:
##   xvfb-run -a -s "-screen 0 1280x720x24" godot --path . --display-driver x11 --audio-driver Dummy --resolution 1280x720 \
##     --script tests/battle/capture_fighter_life.gd -- --out <folder> [--mine <titan>] [--foe <titan>] [--place <id>]
## With `--film` it saves 15 pictures a second of all of it in order (f0000.jpg ...) in place of one a moment.

const SAVE: String = "user://tests/capture/life.json"
## [name, seconds it lasts, seconds in when its picture is taken].
const MOMENTS: Array[Array] = [["rest", 1.6, 1.5], ["glance", 1.9, 0.8], ["round", 2.5, 0.7], ["sniff", 1.6, 0.8], ["tilt", 1.6, 0.8],
	["hop", 0.9, 0.36], ["brace", 1.2, 0.4], ["shake", 1.3, 0.62], ["weary", 2.0, 1.9]]
## What the other one does meanwhile: in a fight each has a mind of its own.
const OTHER_THING: Dictionary[String, String] = {"glance": "tilt", "round": "sniff", "sniff": "round", "tilt": "glance", "hop": "tilt"}


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var out: String = _value(args, "--out", "user://life")
	DirAccess.make_dir_recursive_absolute(out)
	DirAccess.make_dir_recursive_absolute(SAVE.get_base_dir())
	for suffix: String in ["", ".bak", ".tmp"]:
		DirAccess.remove_absolute(SAVE + suffix)
	var file: FileAccess = FileAccess.open(SAVE, FileAccess.WRITE)
	file.store_string('{"version": 1, "titans": [], "coins": 20}\n')
	file.close()
	var save: GameSave = GameSave.of(root)
	save.use_file(SAVE)
	var party: Party = Party.open(save, GameTitans.of(root))
	party.fighters.clear()
	party.fighters.append(Fighter.make(party.titans, _value(args, "--mine", "blazehound"), 12))
	var their: Array[Fighter] = [Fighter.make(party.titans, _value(args, "--foe", "tsunamaw"), 12)]
	var fight := BattleScreen.new()
	fight.where = FightPlaces.where(_value(args, "--place", GamePlaces.HEARTHFIELD), true, "", false)
	root.add_child(fight)
	fight.begin(Battle.start(party, their, false, 5), "Life")
	var view: SubViewport = fight.get_node("Root/StageView/Viewport") as SubViewport
	var eye := Camera3D.new()
	eye.cull_mask = fight.camera.cull_mask
	fight.camera.get_parent().add_child(eye)
	eye.transform = Transform3D(Basis(), Vector3(0.0, 1.5, 6.0)).looking_at(Vector3(0.0, 0.8, 0.0), Vector3.UP)
	eye.fov = 36.0
	eye.make_current()
	var film: bool = args.has("--film")
	var shown: int = 0
	var clock: float = 0.0
	for i: int in 40:
		await process_frame
	var mine: TitanFigure = fight.mine_figure
	var foe: TitanFigure = fight.foe_figure
	for moment: Array in MOMENTS:
		match moment[0]:
			"brace":
				foe.act("attack")
			"shake":
				mine.act("hit")
			"weary":
				mine.weary = 1.0
				foe.weary = 1.0
			"rest":
				pass
			_:
				mine.start_fidget(moment[0])
				foe.start_fidget(OTHER_THING.get(moment[0], "glance"))
		var t: float = 0.0
		var taken: bool = false
		while t < float(moment[1]):
			await process_frame
			var delta: float = root.get_process_delta_time()
			t += delta
			clock += delta
			if film and clock * 15.0 >= shown:
				view.get_texture().get_image().save_jpg("%s/f%04d.jpg" % [out, shown], 0.85)
				shown += 1
			elif not film and not taken and t >= float(moment[2]):
				# The quick ones at their height, however slow the frames.
				for figure: TitanFigure in [mine, foe]:
					if moment[0] == "hop" and figure == mine:
						figure.start_fidget("hop")
						figure._fidget_t = float(TitanFigure.FIDGETS["hop"]) * 0.46
					elif moment[0] == "shake" and figure == mine:
						figure._shake_t = TitanFigure.SHAKE_TIME * 0.09
				await process_frame
				view.get_texture().get_image().save_jpg("%s/%s.jpg" % [out, moment[0]], 0.88)
				taken = true
	quit()


func _value(args: PackedStringArray, option: String, otherwise: String) -> String:
	var i: int = args.find(option)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else otherwise
