extends SceneTree
## The whole catch in a wild fight, on a hidden screen, with a made-up save (never the player's): the Heartbeat
## game played by script (perfect, good, missed, perfect, perfect), the Tamer Ball's throw, and both ends of it.
##   xvfb-run -a -s "-screen 0 1366x1024x24" godot --path . --display-driver x11 --audio-driver Dummy \
##     --resolution 1366x1024 --fixed-fps 30 --script tests/items/capture_ball_throw.gd -- --out <folder> \
##     [--only catch,free,night] [--foe vinelet] [--every 1] [--no-close]
## Saves <out>/<run>-<moment>.jpg (MOMENTS), close pictures of the ball after a catch (the stage alone:
## <run>-close-*.jpg) and, with --every N, each Nth frame as <out>/<run>-frame-0001.jpg:
##   ffmpeg -framerate 30 -i <out>/catch-frame-%04d.jpg -pix_fmt yuv420p catch.mp4
## Runs: catch (it holds), free (it breaks out), night (a catch under the villain's purple night).

const SAVE: String = "user://tests/capture/ball-throw.json"
const FLY: float = BallThrow.FLY
const TAKE: float = BallThrow.TAKE_IN
const DROP: float = BallThrow.DROP
## [moment, clock ("game", "throw" or "end"), seconds on it].
const MOMENTS: Array[Array] = [
	["game-1-ready", "game", 1.0], ["game-2-closing", "game", 2.2], ["game-3-perfect", "game", 2.42], ["game-4-good", "game", 3.45],
	["game-5-missed", "game", 4.45], ["game-6-last", "game", 5.75],
	["throw-1-back", "throw", FLY * 0.2], ["throw-2-fly", "throw", FLY * 0.55], ["throw-3-near", "throw", FLY * 0.86], ["throw-4-knock", "throw", FLY + TAKE * 0.05],
	["throw-5-open", "throw", FLY + TAKE * 0.38], ["throw-6-draw", "throw", FLY + TAKE * 0.60], ["throw-7-shut", "throw", FLY + TAKE * 0.94],
	["throw-8-land", "throw", FLY + TAKE + DROP * 0.76], ["throw-9-rock", "throw", FLY + TAKE + DROP + 0.10],
	["throw-9-rock2", "throw", FLY + TAKE + DROP + BallThrow.ROCK_EVERY + 0.10],
	["end-1-click", "end", 0.05], ["end-2-hop", "end", 0.40], ["end-3-burst", "end", 0.52], ["end-4-out", "end", 0.80], ["end-5-rest", "end", 1.2],
]
## The scripted taps: how late on each beat (INF: not at all).
const TAPS: Array[float] = [0.0, 0.2, INF, 0.0, 0.05]

var out: String = "user://ball-throw"
var every: int = 0
var close: bool = true
var foe: String = "vinelet"


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	if args.has("--out"):
		out = args[args.find("--out") + 1]
	if args.has("--every"):
		every = int(args[args.find("--every") + 1])
	if args.has("--foe"):
		foe = args[args.find("--foe") + 1]
	close = not args.has("--no-close")
	var runs: PackedStringArray = "catch,free,night".split(",")
	if args.has("--only"):
		runs = args[args.find("--only") + 1].split(",")
	DirAccess.make_dir_recursive_absolute(out)
	DirAccess.make_dir_recursive_absolute(SAVE.get_base_dir())
	for which: String in runs:
		await _play(which)
	quit(0)


func _play(which: String) -> void:
	for suffix: String in ["", ".bak", ".tmp"]:
		DirAccess.remove_absolute(SAVE + suffix)
	var file: FileAccess = FileAccess.open(SAVE, FileAccess.WRITE)
	file.store_string('{"version": 1, "titans": [], "coins": 20}\n')
	file.close()
	var save: GameSave = GameSave.of(root)
	save.use_file(SAVE)
	var party: Party = Party.open(save, GameTitans.of(root))
	party.fighters.clear()
	party.fighters.append(Fighter.make(party.titans, "cinderpup", 6))
	party.balls = 5
	var their: Array[Fighter] = [Fighter.make(party.titans, foe, 6)]
	var fight := BattleScreen.new()
	fight.where = FightPlaces.where(GamePlaces.ORDER[0], true, "", which == "night")
	root.add_child(fight)
	fight.begin(Battle.start(party, their, false, 5), "A wild titan!")
	fight.battle.foe().take(fight.battle.foe().hp() - 1)
	fight.refresh()
	for i: int in 12:
		await process_frame
	fight._on_ball()
	var game: CatchGame = fight.catch_game
	var tapped: Array[bool] = [false, false, false, false, false]
	var before: Dictionary = {"game": -1.0, "throw": -1.0, "end": -1.0}
	var frame: int = 0
	var decided: bool = false
	for i: int in 700:
		if is_instance_valid(game) and game.running:
			for b: int in CatchGame.BEATS:
				if not tapped[b] and game.clock >= CatchGame.beat_time(b) + TAPS[b]:
					tapped[b] = true
					game.tap()
			if not decided:
				decided = true
				_choose(fight, which != "free")
		await process_frame
		frame += 1
		var now: Dictionary = {"game": game.clock if is_instance_valid(game) and game.running else -1.0, "throw": fight._throw, "end": fight._outcome}
		for moment: Array in MOMENTS:
			var at: float = now[moment[1]]
			if at >= moment[2] and before[moment[1]] < moment[2]:
				await _shot("%s-%s" % [which, moment[0]], root)
		before = now
		if every > 0 and frame % every == 0:
			await _shot("%s-frame-%04d" % [which, frame / every], root)
		if fight.popup.visible or (fight._throw < 0.0 and decided and not fight._ball_busy() and fight.battle.phase != Battle.Phase.THROWN):
			break
	print("BALL THROW %s: %d frames, outcome '%s'" % [which, frame, fight.battle.outcome])
	if close and which != "free":
		await _close_ups(fight, which)
	fight.queue_free()
	for i: int in 3:
		await process_frame


## A seed whose next roll catches (or does not) at the calm the scripted taps reach.
func _choose(fight: BattleScreen, holds: bool) -> void:
	var chance: float = fight.battle.chance_for(CatchGame.calm_of([1.0, CatchGame.GOOD_SCORE, 0.0, 1.0, 1.0] as Array[float]))
	var probe := RandomNumberGenerator.new()
	for s: int in 2000:
		probe.seed = s
		var roll: float = probe.randf()
		if (roll < chance - 0.02) if holds else (roll >= chance + 0.02):
			fight.battle.rng.seed = s
			return


## The ball near the eye, in the stage's own light: from the front, from the side and above, from behind, and open.
func _close_ups(fight: BattleScreen, which: String) -> void:
	var view: SubViewport = fight.get_node("Root/StageView/Viewport") as SubViewport
	var throw: BallThrow = fight.ball_throw
	var eye := Camera3D.new()
	eye.cull_mask = fight.camera.cull_mask
	eye.near = 0.05
	eye.fov = 30.0
	eye.environment = fight.camera.environment
	view.add_child(eye)
	eye.make_current()
	fight.set_process(false)
	throw._no_stream()
	throw._set_flash(0.0, 0.0)
	var at: Vector3 = throw.land_at + Vector3(0.0, throw._half, 0.0)
	for shot: Array in [["front", 0.0, 0.16, 2.3, 0.0], ["side", 0.75, 0.42, 2.3, 0.0], ["back", 2.7, 0.4, 2.3, 0.0], ["open", 0.55, 0.36, 2.9, 1.0]]:
		BallLook.open(throw.ball, shot[4])
		throw._shine(0.3 if shot[4] == 0.0 else 1.4, BallThrow.BLUE, 0.2)
		var way := Vector3(sin(shot[1]) * cos(shot[2]), sin(shot[2]), cos(shot[1]) * cos(shot[2]))
		eye.look_at_from_position(at + way * float(shot[3]) + Vector3(0.0, 0.1 * shot[4], 0.0), at + Vector3(0.0, 0.1 * shot[4], 0.0))
		for i: int in 2:
			await process_frame
		await _shot("%s-close-%s" % [which, shot[0]], view)


func _shot(name: String, from: Viewport) -> void:
	await RenderingServer.frame_post_draw
	from.get_texture().get_image().save_jpg(out.path_join(name + ".jpg"), 0.92)
