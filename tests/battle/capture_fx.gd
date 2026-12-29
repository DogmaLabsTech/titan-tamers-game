extends SceneTree
## The fight's effects one by one, frame by frame, for looking at (a made-up save, never the player's):
## each move type's cutscene and hit, a plain strike, a guard, a heal, a dodge, a dizzy and a worn-out
## titan, a level-up, an evolution and the ball's catch and break-out, on the wild stage by day or the
## villain's at night.
##   env -u WAYLAND_DISPLAY xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 \
##     --rendering-driver opengl3 --audio-driver Dummy --resolution 1280x720 --fixed-fps 60 \
##     --script tests/battle/capture_fx.gd -- --out <folder> [--setting villain] [--place <id>] [--only fire,evolve] [--every 4] \
##     [--titans <ours>,<theirs>] (the two that fight, a dark one's id with GameTitans.DARK_MARK behind it)
##     [--from 60] [--to 120] (only these frames) [--score 0.6] (how well the ball is thrown: 1 is the golden one)
## (without --rendering-driver: the Mobile renderer, the project's own.)
## Saves <out>/<name>/<frame>.jpg, every --every'th frame (60 a second).

const SAVE: String = "user://tests/capture/fx.json"
## Each type's move: who uses it on whom.
const PAIRS: Dictionary[String, Array] = {
	"fire": ["cinderpup", "vinelet"], "water": ["driplet", "cinderpup"], "nature": ["vinelet", "driplet"],
	"storm": ["sparkit", "driplet"], "cosmic": ["obsidraan", "sparkit"],
}
const ALL: Array[String] = ["fire", "water", "nature", "storm", "cosmic", "short", "theirs", "plain", "guard", "heal",
	"dodge", "dizzy", "faint", "level", "evolve", "catch", "free", "send_out"]

var out: String = "user://fx"
var every: int = 4
var setting: String = "wild"
var place: String = GamePlaces.HEARTHFIELD
var from: int = 0
var to: int = 100000
var titans_asked: PackedStringArray = []
var fight: BattleScreen


func _initialize() -> void:
	_run.call_deferred()


func _arg(key: String, default: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	return args[args.find(key) + 1] if args.has(key) else default


func _run() -> void:
	out = _arg("--out", out)
	every = int(_arg("--every", str(every)))
	setting = _arg("--setting", setting)
	place = _arg("--place", place)
	from = int(_arg("--from", "0"))
	to = int(_arg("--to", "100000"))
	titans_asked = _arg("--titans", "").split(",", false)
	var only: PackedStringArray = _arg("--only", ",".join(ALL)).split(",", false)
	for scene: String in only:
		await _scene(scene)
	quit()


## A fight standing at the player's turn.
func _open(mine: String, foe: String) -> void:
	if fight != null:
		fight.queue_free()
		await process_frame
	DirAccess.make_dir_recursive_absolute(SAVE.get_base_dir())
	for suffix: String in ["", ".bak"]:
		DirAccess.remove_absolute(SAVE + suffix)
	var save: GameSave = GameSave.of(root)
	save.use_file(SAVE)
	var titans: GameTitans = GameTitans.of(root)
	var party: Party = Party.open(save, titans)
	party.fighters.clear()
	party.fighters.append(Fighter.make(titans, mine, 9))
	party.balls = 5
	BattleScreen.shows_in_scripts = false
	fight = BattleScreen.new()
	fight.where = FightPlaces.where(place, setting == FightPlaces.WILD, "", setting == FightPlaces.VILLAIN)
	root.add_child(fight)
	fight.begin(Battle.start(party, [Fighter.make(titans, foe, 9)], false, 7), "Effects")
	# Drawn once at the end: a stage's very first picture is still empty.
	for i: int in 40:
		RenderingServer.render_loop_enabled = i == 39
		await process_frame


func _scene(what: String) -> void:
	var pair: Array = PAIRS.get(what, ["cinderpup", "vinelet"])
	if titans_asked.size() == 2:
		pair = titans_asked
	await _open(pair[0], pair[1])
	BattleScreen.shows_in_scripts = true
	var frames: int = 150
	match what:
		"fire", "water", "nature", "storm", "cosmic":
			_power(0, _move(fight.battle.mine(), what), true, "-14 Super!")
			frames = 200
		"short":
			_power(0, _move(fight.battle.mine(), "fire"), false, "-9")
			frames = 130
		"theirs":
			fight._move_used[1] = _move(fight.battle.foe(), "nature")
			fight._show_news("-9", 0)
			frames = 70
		"plain":
			fight._move_used[0] = null
			fight._show_news("-7", 1)
			frames = 70
		"guard":
			_uses(0, "guard")
			frames = 70
		"heal":
			_uses(0, "heal")
			fight._show_news("+10", 0)
			frames = 90
		"dodge":
			fight._move_used[1] = _move(fight.battle.foe(), "nature")
			fight.camera.cut("mine_hit")  # where the fight shows a dodge
			fight._show_news("Dodged!", 0)
			frames = 75
		"dizzy":
			fight.fx.dizzy(fight.foe_figure, true)
			fight.set_process(false)
			frames = 40
		"faint":
			fight.fx.faint(fight.foe_figure)
			frames = 80
		"level":
			_grow("cinderpup", "cinderpup")
			frames = 160
		"evolve":
			_grow("cinderpup", "blazehound")
			frames = 400
		"catch", "free":
			BattleScreen.shows_in_scripts = false
			fight.battle.foe().take(fight.battle.foe().hp() - 1)
			fight.refresh()
			fight.battle.rng.seed = 1
			fight._on_ball()
			fight.end_catch(float(_arg("--score", "1.0")))
			fight._landed = what == "catch"
			if what == "free":
				fight.catch_game.visible = false
			frames = 370
		"send_out":
			fight.mine_figure.visible = false
			fight._play(FightShows.send_out(fight, 0))
			frames = 100
	var folder: String = out.path_join(what)
	DirAccess.make_dir_recursive_absolute(folder)
	for frame: int in mini(frames, to):
		if what == "dizzy":
			fight.fx.advance(1.0 / 60.0)
		# Only what is kept is drawn: the rest of the fight runs unseen, and fast.
		RenderingServer.render_loop_enabled = frame >= from and (frame % every == 0)
		await process_frame
		if frame % every == 0 and frame >= from and frame < to:
			root.get_texture().get_image().save_jpg("%s/%04d.jpg" % [folder, frame], 0.88)
	RenderingServer.render_loop_enabled = true
	BattleScreen.shows_in_scripts = false


## A fighter's own move of `type`, or a made-up one.
func _move(f: Fighter, type: String) -> GameTitans.Move:
	for move: GameTitans.Move in fight.battle.moves_of(f):
		if move.type == type and move.kind != "heal" and move.kind != "guard":
			return move
	var made := GameTitans.Move.new()
	made.name = "%s Burst" % type.capitalize()
	made.kind = "attack"
	made.type = type
	return made


func _power(side: int, move: GameTitans.Move, full: bool, hit: String) -> void:
	fight._move_used[side] = move
	fight._play(FightShows.power_move(fight, side, move, full))
	fight._held_news = [[hit, "foe" if side == 0 else "me"]]


func _uses(side: int, kind: String) -> void:
	var f: Fighter = fight.battle.mine() if side == 0 else fight.battle.foe()
	for move: GameTitans.Move in fight.battle.moves_of(f):
		if move.kind == kind:
			fight._note_move("%s uses %s!" % [f.title(), move.name], side)
			return
	# It has none: the same look, by hand.
	if kind == "guard":
		fight.fx.shield(fight.figure_of(side))
	else:
		fight.fx.charge(fight.chest_of(side), FightFx.HEAL, 0.5)


func _grow(from: String, to: String) -> void:
	fight._growth = [{"fighter": fight.battle.mine(), "from": from, "to": to, "from_level": 9, "level": 10}]
	fight._play_growth(0.0)
