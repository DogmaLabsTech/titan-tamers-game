extends SceneTree
## Pictures and frames of a fight's flow (the cues, the big move and its answers, the last hit), played
## by itself with a made-up save (never the player's) and the foe's plans set, so every moment comes:
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --rendering-driver opengl3 \
##     --audio-driver Dummy --resolution 1920x1080 --fixed-fps 30 --script tests/battle/capture_flow.gd -- \
##     --out <folder> [--fight wild|gym|villain] [--every 3] [--frames 1500] [--mine magmite,cinderpup] [--foe zaplet] [--film]
## Saves <moment>.jpg for each moment the first time it comes, a while after it began; with --film also every
## --every'th frame as film/<frame>.jpg; and lines.txt (the frame each scene, phase and moment began).

const SAVE: String = "user://tests/capture/flow.json"

## A fight whose foe plans as told: one entry a turn after its first, then as it likes.
class Planned:
	extends Battle
	var plans: Array[Battle.Plan] = []

	func _next_plan(can_guard: bool) -> Battle.Plan:
		var plan: Battle.Plan = plans.pop_front() if not plans.is_empty() and _foe_turns > 1 else Battle.Plan.NONE
		return Battle.Plan.NONE if plan == Battle.Plan.GUARD and not can_guard else plan


var out: String = "user://flow"
var shots: Dictionary[String, int] = {}
var log_lines: PackedStringArray = []


func _initialize() -> void:
	_run.call_deferred()


func _arg(key: String, default: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	return args[args.find(key) + 1] if args.has(key) else default


func _team(titans: GameTitans, ids: String, level: int) -> Array[Fighter]:
	var out_team: Array[Fighter] = []
	for id: String in ids.split(","):
		out_team.append(Fighter.make(titans, id, level))
	return out_team


func _run() -> void:
	out = _arg("--out", out)
	var every: int = int(_arg("--every", "3"))
	var frames: int = int(_arg("--frames", "1500"))
	var film: bool = OS.get_cmdline_user_args().has("--film")
	DirAccess.make_dir_recursive_absolute(out + "/film")
	for suffix: String in ["", ".bak"]:
		DirAccess.remove_absolute(SAVE + suffix)
	var save: GameSave = GameSave.of(root)
	save.use_file(SAVE)
	var titans: GameTitans = GameTitans.of(root)
	var party: Party = Party.open(save, titans)
	party.fighters = _team(titans, _arg("--mine", "magmite,cinderpup"), 8)
	var battle := Planned.new()
	battle.party = party
	battle.titans = titans
	battle.rng.seed = 7
	battle.plans = [Battle.Plan.GATHER, Battle.Plan.NONE, Battle.Plan.GUARD, Battle.Plan.NONE]
	var kind: String = _arg("--fight", "wild")
	battle.gym = kind != "wild"
	battle.foes = GameGyms.team_of(GameGyms.FIRST, titans) if kind == "gym" else _team(titans, _arg("--foe", "zaplet"), 9)
	if kind == "gym":
		battle.gym_data = GameGyms.of(GameGyms.FIRST)
	elif kind == "villain":
		battle.trainer_name = "Hackerlord"
	BattleScreen.shows_in_scripts = true
	var fight := BattleScreen.new()
	fight.where = FightPlaces.where(GamePlaces.HEARTHFIELD, kind == "wild", GameGyms.FIRST if kind == "gym" else "", kind == "villain")
	root.add_child(fight)
	fight.begin(battle, "Capture")
	var pace: FightPace = FightPace.attach(fight, false)
	var last: String = ""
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
		_moments(fight, pace, battle, frame)
		if film and frame % every == 0:
			_save("film/%04d" % frame)
		if fight.popup.visible and fight._settle <= 0.0:
			if battle.phase == Battle.Phase.DIZZY:
				fight._let_go()
			elif battle.phase == Battle.Phase.OVER:
				log_lines.append("%d end card" % frame)
				_save("end-card")
				break
		elif battle.phase == Battle.Phase.CHOOSE and fight.buttons.visible and show == null and frame - chose_at > 40:
			chose_at = frame
			fight._on_move(_answer(battle, pace.cues))
		elif battle.phase == Battle.Phase.DODGE and show == null and fight.dodge_pressed < 0.0:
			# The big one meets the guard or hits; every other attack is dodged late.
			if not battle.incoming_big and fight.dodge_time > BattleRules.DODGE_TIME - 0.3:
				fight.press_dodge()
	var file := FileAccess.open(out + "/lines.txt", FileAccess.WRITE)
	file.store_string("\n".join(log_lines) + "\n")
	file.close()
	BattleScreen.shows_in_scripts = false
	quit()


## The move the bubble points at, else one that makes a combo, else the first.
func _answer(b: Battle, cues: FightCues) -> int:
	var list: Array[GameTitans.Move] = b.moves()
	if cues.answer in cues.fight.move_buttons:
		return cues.fight.move_buttons.find(cues.answer)
	for i: int in list.size():
		if b.combo_with(list[i]):
			return i
	return 0


## Saves each moment once, some frames after it begins (so what pops in is there).
func _moments(fight: BattleScreen, pace: FightPace, battle: Battle, frame: int) -> void:
	var cues: FightCues = pace.cues
	var on: Dictionary[String, int] = {}
	if fight.buttons.visible and not cues.title.is_empty():
		on["bubble " + cues.title.to_lower().trim_suffix("!")] = 14
	if fight.buttons.visible and cues.combo_on >= 0:
		on["combo tag"] = 10
	if cues._combo_left > 0.0:
		on["combo hit"] = 8
	if cues._blocking:
		on["blocking"] = 10
	if fight.foe_figure != null and not battle.foe().is_up() and fight.foe_figure.position.distance_to(fight.spot_of(1)) > 0.25:
		on["thrown back"] = 8
	if fight.show_playing() != null and fight.show_playing().kind == "gather":
		on["gathering"] = 26
	if fight.show_playing() != null and fight.show_playing().kind == "windup" and battle.incoming_big:
		on["big windup"] = 12
	for node: Node in fight.screen_fx.texts.find_children("Slam*", "Label", true, false):
		on["word " + (node as Label).text.to_lower().trim_suffix("!")] = 6
	if pace.slow():
		on["slow beat"] = 5
	for moment: String in on:
		if not shots.has(moment):
			shots[moment] = frame + on[moment]
			log_lines.append("%d * %s" % [frame, moment])
	for moment: String in shots:
		if shots[moment] == frame and (on.has(moment)):
			_save(moment.replace(" ", "-").replace("!", ""))


func _save(what: String) -> void:
	root.get_texture().get_image().save_jpg("%s/%s.jpg" % [out, what], 0.88)
