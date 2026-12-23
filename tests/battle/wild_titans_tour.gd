extends SceneTree
## A short video of the wild titans from the game's own camera: five of them (Coalcub,
## Magmite, Bubbo, Frostnip, Sparkit) wander round the tamer, then a titan
## rustles in the tall grass beside it and the tamer walks in. Not a test; run it on a hidden screen,
## from the repo root:
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --audio-driver Dummy --display-driver x11 \
##     --resolution 1920x1080 --fixed-fps 30 --write-movie <dir>/frame.png \
##     --script tests/battle/wild_titans_tour.gd [-- --near]
## then ffmpeg (docs/how-it-works.md). --near swaps the game camera for a low one close to Coalcub and Frostnip, so
## legs and feet show.

## The tamer stands here (x, z), on the path.
const STAND: Vector2 = Vector2(-1.0, -26.5)
## The wanderers: [species, home (x, z)], open ground round the tamer.
const WANDERERS: Array[Array] = [
	["coalcub", Vector2(-3.8, -23.6)], ["magmite", Vector2(3.0, -24.6)], ["bubbo", Vector2(3.6, -29.6)],
	["frostnip", Vector2(-1.2, -21.6)], ["sparkit", Vector2(-4.4, -30.0)],
]
## The rustle (x, z), just inside the tall grass west of the tamer.
const RUSTLE: Vector2 = Vector2(-7.0, -27.0)
const WANDER_SECONDS: float = 12.0
const AFTER_MEET_SECONDS: float = 2.5
const NEAR_OFFSET: Vector3 = Vector3(-2.2, 1.7, 3.6)
const NEAR_AIM: Vector2 = Vector2(-2.6, -22.8)

const SAVE: String = "user://tests/capture/wild-tour-save.json"

var _screen: StoryScreen


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	# A made-up save of its own, started fresh, never the player's.
	var save: GameSave = GameSave.of(root)
	for suffix: String in ["", ".bak"]:
		DirAccess.remove_absolute(SAVE + suffix)
	save.use_file(SAVE)
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	StoryControls.ensure_actions()
	_screen = current_scene as StoryScreen
	var tamer: Tamer = _screen.tamer()
	tamer.place_at(WildLayout.ground_at(STAND.x, STAND.y), PI / 2.0)
	_screen.camera().snap()
	if OS.get_cmdline_user_args().has("--near"):
		var eye := Camera3D.new()
		eye.fov = 45.0
		_screen.get_node("World").add_child(eye)
		var aim: Vector3 = WildLayout.ground_at(NEAR_AIM.x, NEAR_AIM.y)
		eye.global_position = aim + NEAR_OFFSET
		eye.look_at(aim + Vector3(0.0, 0.4, 0.0))
		eye.current = true
	var wild: WildLife = (_screen.get_node("BattleLife") as BattleLife).wild
	while not wild.wanderers.is_empty():
		wild._remove(0)
	for entry: Array in WANDERERS:
		wild.place_wanderer(entry[0], entry[1])
	wild._rustle_wait = 1000.0
	for i: int in int(WANDER_SECONDS * 30.0):
		await process_frame
	wild.rustle_at(RUSTLE)
	wild._rustle_left = 1000.0
	for i: int in 45:
		await process_frame
	WildLife.meet_in_scripts = true
	wild._calm = 0.0
	Input.action_press(StoryControls.LEFT, 0.3)
	for i: int in 300:
		await process_frame
		if (_screen.get_node("BattleLife") as BattleLife).fight != null or tamer.held:
			break
	Input.action_release(StoryControls.LEFT)
	for i: int in int(AFTER_MEET_SECONDS * 30.0):
		await process_frame
	WildLife.meet_in_scripts = false
	quit(0)
