extends SceneTree
## A fight played from a script, filmed from the game camera, with a made-up save (never the player's):
## five clips, each as numbered frames in <out>/<clip>/ and a still at its key moment as <out>/<clip>.png:
##   fight    moves, hits, a dodge and a counter
##   catch    the Heartbeat catch game, the Tamer Ball's throw, rocks and GOTCHA!
##   swap     a team of six, swapping one for another
##   levelup  a win that levels a titan up
##   evolve   a win that evolves a titan (its 3D model, old to new)
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --audio-driver Dummy \
##     --resolution 1920x1080 --fixed-fps 30 --script tests/battle/capture_fight_tour.gd -- --out <folder> [--only <clip>] [--stills] [--shows]
## --shows plays the entrance, the attack scenes and the win as in the game (they are skipped in scripts otherwise).
## --stills saves only the stills (no frames). Frames are JPEGs (a clip is a few hundred). A video:
##   ffmpeg -framerate 30 -i <folder>/<clip>/%04d.jpg -pix_fmt yuv420p <clip>.mp4

var out: String = "user://fight-tour"
var only: String = ""
var frames_on: bool = true
var fight: BattleScreen
var clip: String = ""
var frame: int = 0
var save_file: String = "user://tests/capture/fight-tour.json"


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	if args.has("--out"):
		out = args[args.find("--out") + 1]
	if args.has("--only"):
		only = args[args.find("--only") + 1]
	frames_on = not args.has("--stills")
	BattleScreen.shows_in_scripts = args.has("--shows")
	DirAccess.make_dir_recursive_absolute(out)
	GameRouter.of(root).fade_time = 0.0
	for name: String in ["fight", "catch", "swap", "levelup", "evolve"]:
		if only.is_empty() or only == name:
			await call("clip_" + name)
	quit(0)


func party(ids: Array, level: int) -> Party:
	for suffix: String in ["", ".bak", ".tmp"]:
		DirAccess.remove_absolute(save_file + suffix)
	DirAccess.make_dir_recursive_absolute(save_file.get_base_dir())
	var f: FileAccess = FileAccess.open(save_file, FileAccess.WRITE)
	f.store_string('{"version": 1, "titans": [], "coins": 20}\n')
	f.close()
	var save: GameSave = GameSave.of(root)
	save.use_file(save_file)
	var p: Party = Party.open(save, GameTitans.of(root))
	p.fighters.clear()
	for id: String in ids:
		p.fighters.append(Fighter.make(p.titans, id, level))
	p.balls = 5
	return p


func open(p: Party, their: Array, opening: String, seed_value: int = 7) -> void:
	if fight != null:
		fight.queue_free()
		await wait(2)
	var foes: Array[Fighter] = []
	for pair: Array in their:
		foes.append(Fighter.make(p.titans, pair[0], pair[1]))
	fight = BattleScreen.new()
	root.add_child(fight)
	fight.begin(Battle.start(p, foes, false, seed_value), opening)


func start_clip(name: String) -> void:
	clip = name
	frame = 0
	if frames_on:
		DirAccess.make_dir_recursive_absolute(out.path_join(name))


## Waits `n` frames, saving each into the clip.
func wait(n: int) -> void:
	for i: int in n:
		await process_frame
		if frames_on and not clip.is_empty():
			frame += 1
			root.get_texture().get_image().save_jpg(out.path_join(clip).path_join("%04d.jpg" % frame), 0.92)


func still(name: String = "") -> void:
	root.get_texture().get_image().save_png(out.path_join((clip if name.is_empty() else name) + ".png"))


## Waits until `done` is true (at most `limit` frames).
func until(done: Callable, limit: int = 600) -> void:
	for i: int in limit:
		if done.call():
			return
		await wait(1)


func choosing() -> bool:
	return fight.battle.phase == Battle.Phase.CHOOSE and not fight.popup.visible and not fight._ball_busy() and fight._show == null


func clip_fight() -> void:
	start_clip("fight")
	await open(party(["cinderpup", "bubbo"], 6), [["vinelet", 6]], "A wild Vinelet!")
	await until(choosing, 900)
	await wait(45)
	still("fight-start")
	fight._on_move(0)
	await wait(14)
	still("fight-hit")
	await until(func() -> bool: return fight.battle.phase == Battle.Phase.DODGE)
	await wait(int(BattleRules.DODGE_TIME * 30.0) - 8)
	fight.press_dodge()
	await until(choosing)
	await wait(20)
	fight._on_move(1)
	await until(func() -> bool: return fight.battle.phase == Battle.Phase.DODGE)
	await wait(12)
	still("fight-dodge")
	await until(choosing)
	await wait(30)
	still()
	clip = ""


func clip_catch() -> void:
	start_clip("catch")
	await open(party(["cinderpup"], 6), [["vinelet", 5]], "A wild Vinelet!", 3)
	await until(choosing, 900)
	await wait(30)
	fight.battle.foe().take(fight.battle.foe().hp() - 3)
	fight.refresh()
	await wait(20)
	var chance: float = fight.battle.chance_for(1.0)
	var probe := RandomNumberGenerator.new()
	for s: int in 500:
		probe.seed = s
		if probe.randf() < chance - 0.02:
			fight.battle.rng.seed = s
			break
	fight._on_ball()
	await wait(20)
	still("catch-ready")
	# The Heartbeat played by taps on the beats (the last one a little late: GOOD).
	var game: CatchGame = fight.catch_game
	for i: int in CatchGame.BEATS:
		var late: float = 0.18 if i == CatchGame.BEATS - 1 else 0.0
		await until(func() -> bool: return game.clock >= CatchGame.beat_time(i) - 0.2 + late, 300)
		if i == 2:
			still("catch-heartbeat")
		await until(func() -> bool: return game.clock >= CatchGame.beat_time(i) + late, 300)
		game.tap()
		if i == 2:
			await wait(3)
			still("catch-perfect")
	await until(func() -> bool: return fight._throw >= 0.0, 300)
	await wait(16)
	still("catch-fly")
	await wait(40)
	still("catch-rock")
	await until(func() -> bool: return fight.catch_game != null and not fight.catch_game.result.is_empty(), 300)
	await wait(8)
	still("catch-gotcha")
	await until(func() -> bool: return fight.popup.visible, 900)
	await wait(30)
	still()
	clip = ""


func clip_swap() -> void:
	start_clip("swap")
	await open(party(["cinderpup", "bubbo", "vinelet", "sparkit", "pebblump", "zaplet"], 6), [["splashfin", 7]], "A wild Splashfin!")
	await until(choosing, 900)
	await wait(30)
	fight._on_swap()
	await wait(30)
	still("swap-team")
	fight._swap_to(2)
	await wait(10)
	still()
	await until(choosing, 900)
	await wait(20)
	still("swap-in")
	clip = ""


func clip_levelup() -> void:
	start_clip("levelup")
	var p: Party = party(["vinelet", "bubbo"], 3)
	p.fighters[0].xp = BattleRules.XP_PER_LEVEL - 1
	await open(p, [["sparkit", 2]], "A wild Sparkit!")
	await until(choosing, 900)
	await wait(20)
	await win()
	await wait(50)
	still()
	await until(func() -> bool: return fight.popup.visible, 900)
	await wait(30)
	still("levelup-card")
	clip = ""


func clip_evolve() -> void:
	start_clip("evolve")
	var p: Party = party(["cinderpup", "bubbo"], 4)
	var titans: GameTitans = GameTitans.of(root)
	var lead: Fighter = p.fighters[0]
	lead.level = maxi(1, titans.get_titan("cinderpup").evolves_at_level - 1)
	lead.xp = BattleRules.XP_PER_LEVEL - 1
	await open(p, [["vinelet", 3]], "A wild Vinelet!")
	await until(choosing, 900)
	await wait(20)
	await win()
	await wait(60)
	still("evolve-glow")
	await wait(60)
	still()
	await until(func() -> bool: return fight.popup.visible, 1200)
	await wait(30)
	still("evolve-card")
	clip = ""


## Knocks the wild titan out with our first move and lets it go.
func win() -> void:
	fight.battle.foe().take(fight.battle.foe().hp() - 1)
	fight.refresh()
	fight._on_move(0)
	await until(func() -> bool: return fight.popup.visible and fight.battle.phase == Battle.Phase.DIZZY or fight.battle.phase == Battle.Phase.OVER)
	if fight.battle.phase == Battle.Phase.DIZZY:
		await wait(int(BattleScreen.SETTLE * 30.0) + 4)
		fight._let_go()
