extends SceneTree
## Frames of a whole fight the anime way (entrance, moves, cutscenes, dodges, the end), played by
## itself with a made-up save (never the player's), for looking at:
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --audio-driver Dummy \
##     --resolution 1920x1080 --fixed-fps 30 --script tests/battle/capture_anime_fight.gd -- \
##     --fight wild --out <folder> [--every 3] [--mine cinderpup] [--foe vinelet] [--frames 900]
## --fight: wild, gym, trainer or villain. Saves every --every'th frame as <frame>.jpg (about 0.2 MB
## each) and lines.txt (the frame each scene and phase began, to find the moments).

const SAVE: String = "user://tests/capture/anime-fight.json"

var out: String = "user://anime-fight"
var kind: String = "wild"
var every: int = 3
var frames: int = 900
var mine_id: String = "cinderpup"
var foe_id: String = ""


func _initialize() -> void:
	_run.call_deferred()


func _arg(key: String, default: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	return args[args.find(key) + 1] if args.has(key) else default


func _run() -> void:
	out = _arg("--out", out)
	kind = _arg("--fight", kind)
	every = int(_arg("--every", str(every)))
	frames = int(_arg("--frames", str(frames)))
	mine_id = _arg("--mine", mine_id)
	foe_id = _arg("--foe", foe_id)
	DirAccess.make_dir_recursive_absolute(out)
	for suffix: String in ["", ".bak"]:
		DirAccess.remove_absolute(SAVE + suffix)
	var save: GameSave = GameSave.of(root)
	save.use_file(SAVE)
	var titans: GameTitans = GameTitans.of(root)
	var party: Party = Party.open(save, titans)
	party.balls = 5
	for id: String in [mine_id, "bubbo"]:
		party.fighters.append(Fighter.make(titans, id, 9))
	BattleScreen.shows_in_scripts = true
	var battle: Battle = _battle(party, titans)
	var fight := BattleScreen.new()
	root.add_child(fight)
	fight.begin(battle, "Capture")
	var log_lines: PackedStringArray = []
	var last: String = ""
	var moves_used: int = 0
	var chose_at: int = 0
	for frame: int in frames:
		await process_frame
		var show: FightShow = fight.show_playing()
		var now: String = "%s %s" % [Battle.Phase.keys()[battle.phase], show.kind if show != null else "-"]
		if now != last:
			log_lines.append("%d %s" % [frame, now])
			last = now
			if battle.phase == Battle.Phase.CHOOSE:
				chose_at = frame
		if frame % every == 0:
			var image: Image = root.get_texture().get_image()
			image.save_jpg("%s/%04d.jpg" % [out, frame], 0.8)
		if fight.popup.visible and fight._settle <= 0.0:
			if battle.phase == Battle.Phase.DIZZY:
				fight._let_go()
			elif battle.phase == Battle.Phase.OVER:
				log_lines.append("%d end card" % frame)
				for k: int in 20:
					await process_frame
				break
		elif battle.phase == Battle.Phase.CHOOSE and fight.buttons.visible and frame - chose_at < 45:
			pass  # a moment on the buttons, to see them
		elif battle.phase == Battle.Phase.CHOOSE and fight.buttons.visible:
			chose_at = frame
			# Each move in turn, the type move first (its full cutscene, then the short one).
			fight._on_move([0, 1, 0, 0][moves_used % 4] if fight.move_buttons[1].visible else 0)
			moves_used += 1
		elif battle.phase == Battle.Phase.DODGE and fight.dodge_time > BattleRules.DODGE_TIME - 0.3 and moves_used % 2 == 0:
			fight.press_dodge()
	var file := FileAccess.open(out + "/lines.txt", FileAccess.WRITE)
	file.store_string("\n".join(log_lines) + "\n")
	file.close()
	BattleScreen.shows_in_scripts = false
	quit()


func _battle(party: Party, titans: GameTitans) -> Battle:
	match kind:
		"gym":
			return Battle.start_gym(party, GameGyms.FIRST, 7)
		"trainer":
			return Battle.start_trainer(party, [Fighter.make(titans, foe_id if not foe_id.is_empty() else "bubbo", 7)], "Puddle", 30, 7)
		"villain":
			return Battle.start_trainer(party, [Fighter.make(titans, foe_id if not foe_id.is_empty() else "hackerlord", 8)], "Hackerlord", 80, 7)
	return Battle.start(party, [Fighter.make(titans, foe_id if not foe_id.is_empty() else "vinelet", 7)], false, 7)
