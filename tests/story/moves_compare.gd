extends SceneTree
## The tamer's moves on foot for a video that compares two builds: standing
## (idle), the start into a walk, letting go, the start into a run, the stop, turning round on the
## spot and running back, the stop, then the jump and the landing (Story Mode has no jump button:
## the clips are played straight, where the model has them). The move playing is written in the
## corner. The route is always the same, so the videos of two builds can be compared side by
## side. Not a test (the check does not run it); run it on a hidden screen,
## from the repo root, at 60 frames a second (so the video can also play at half speed):
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 \
##     --resolution 960x720 --fixed-fps 60 --write-movie <dir>/frame.png \
##     --script tests/story/moves_compare.gd -- --view front|three-quarter|side [--bike]
## With --bike it films the bike moves instead: standing, getting on,
## standing on the bike, riding off, riding, letting go to a stop, standing on the bike, getting
## off (BIKE_ROUTE).
## Normal speed: ffmpeg -framerate 60 -i <dir>/frame%08d.png -r 30 ...; half speed: -framerate 30.

## [actions held, seconds].
const ROUTE: Array[Array] = [
	[[], 2.5],
	[[StoryControls.WALK_SLOW, StoryControls.UP], 2.6],
	[[], 1.6],
	[[StoryControls.UP], 2.0],
	[[], 1.6],
	[[StoryControls.DOWN], 2.0],
	[[], 2.0],
]
## [what, seconds]: "ride" presses the ride button (getting on, or off), else the actions held.
const BIKE_ROUTE: Array[Array] = [
	[[], 1.5],
	[["ride"], 2.5],
	[[StoryControls.UP], 3.0],
	[[], 4.0],
	[["ride"], 2.0],
]
## Seconds given to the jump clip, then the landing.
const JUMP_HOLD: float = 0.6
const LAND_HOLD: float = 1.6
const FROM: Vector3 = Vector3(0.0, 0.0, 12.0)
## The camera, from the tamer's feet as it first faces (north): in front, a little above, turned
## round to the tamer's left by the view's angle; it looks at the middle of the body.
const VIEWS: Dictionary[String, float] = {"front": 0.0, "three-quarter": 40.0, "side": 90.0}
const EYE: Vector3 = Vector3(0.0, 1.0, -3.6)
const AIM: Vector3 = Vector3(0.0, 0.8, 0.0)

var _clock: float = 0.0
var _camera: Camera3D
var _tamer: Tamer
var _label: Label
var _eye: Vector3 = EYE
var _what: String = ""


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	var view: String = _arg("--view", "front")
	if not VIEWS.has(view):
		push_error("moves_compare: --view is front, three-quarter or side")
		quit(1)
		return
	_eye = EYE.rotated(Vector3.UP, deg_to_rad(VIEWS[view]))
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	StoryControls.ensure_actions()
	var screen: Node = current_scene
	_tamer = screen.call("tamer") as Tamer
	_tamer.place_at(FROM)
	screen.call("camera").call("snap")
	_camera = Camera3D.new()
	_camera.fov = 40.0
	screen.add_child(_camera)
	_camera.make_current()
	var layer := CanvasLayer.new()
	screen.add_child(layer)
	_label = Label.new()
	_label.position = Vector2(16.0, 12.0)
	_label.add_theme_font_size_override("font_size", 30)
	_label.add_theme_color_override("font_color", Color.WHITE)
	_label.add_theme_color_override("font_outline_color", Color.BLACK)
	_label.add_theme_constant_override("outline_size", 8)
	layer.add_child(_label)
	if OS.get_cmdline_user_args().has("--bike"):
		for leg: Array in BIKE_ROUTE:
			await _hold(leg)
		quit(0)
		return
	for leg: Array in ROUTE:
		await _hold(leg)
	await _jump()
	quit(0)


## Holds a route leg's actions for its seconds ("ride" taps the ride button at its start).
func _hold(leg: Array) -> void:
	for action: Variant in leg[0]:
		if action == "ride":
			for pressed: bool in [true, false]:
				var tap := InputEventAction.new()
				tap.action = StoryControls.RIDE
				tap.pressed = pressed
				Input.parse_input_event(tap)
		else:
			Input.action_press(action)
	await _wait(float(leg[1]))
	for action: Variant in leg[0]:
		if action != "ride":
			Input.action_release(action)


## Plays the jump, then the landing, straight from the model's clips (the game's own move tree
## stopped), if the model has them.
func _jump() -> void:
	var player: AnimationPlayer = _tamer.find_children("*", "AnimationPlayer", true, false).front() as AnimationPlayer
	if not player.has_animation(&"jump"):
		_what = "jump: not in this model"
		await _wait(JUMP_HOLD + LAND_HOLD)
		return
	var tree: AnimationTree = _tamer.find_children("*", "AnimationTree", true, false).front() as AnimationTree
	_tamer.process_mode = Node.PROCESS_MODE_DISABLED
	tree.active = false
	player.process_mode = Node.PROCESS_MODE_ALWAYS
	player.play(&"jump", 0.15)
	_what = "jump"
	await _wait(JUMP_HOLD)
	player.play(&"land", 0.0)
	_what = "land"
	await _wait(LAND_HOLD)


func _wait(seconds: float) -> void:
	var until: float = _clock + seconds
	while _clock < until:
		await process_frame


func _process(delta: float) -> bool:
	_clock += delta
	if _camera != null and _tamer != null:
		var at: Vector3 = _tamer.drawn_position()
		_camera.global_position = at + _eye
		_camera.look_at(at + AIM, Vector3.UP)
		if _tamer.process_mode != Node.PROCESS_MODE_DISABLED:
			_what = String(_tamer.move())
		_label.text = _what
	return false
