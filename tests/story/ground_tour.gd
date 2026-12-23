extends SceneTree
## A short video of the ground reacting to the tamer: it walks down the wild area's dirt path and
## along the pond's muddy shore (prints, step dust), through the grass (it parts), then rides the bike
## back over the dirt (tyre track, grass parting at the wheels). A lower camera than the game's
## follows, so the marks show. Not a test; run it on a hidden screen, from the repo root:
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 \
##     --resolution 1366x1024 --fixed-fps 30 --write-movie <dir>/frame.png --script tests/story/ground_tour.gd
## then ffmpeg (docs/how-it-works.md).

## [where to go (x, z), on the bike]: down the path, onto the shore, along it, through the grass to
## the path, then back by bike over the dirt.
const ROUTE: Array[Array] = [
	[Vector2(0.0, -23.0), false], [Vector2(-1.5, -27.0), false], [Vector2(1.5, -30.5), false],
	[Vector2(2.7, -35.5), false], [Vector2(2.6, -40.0), false], [Vector2(-1.5, -40.0), false],
	[Vector2(-3.4, -34.0), true], [Vector2(-2.5, -28.0), true], [Vector2(0.0, -23.5), true],
]
const START: Vector2 = Vector2(0.0, -19.5)
const NEAR: float = 0.8
## The camera: this far up and behind the tamer, easing after it.
const CAMERA_OFFSET: Vector3 = Vector3(0.0, 4.2, 4.6)
const CAMERA_EASE: float = 3.0
const LIMIT_SECONDS: float = 60.0

var _screen: StoryScreen
var _eye: Camera3D


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	StoryControls.ensure_actions()
	_screen = current_scene as StoryScreen
	var tamer: Tamer = _screen.tamer()
	tamer.place_at(WildLayout.ground_at(START.x, START.y))
	_screen.camera().snap()
	_eye = Camera3D.new()
	_eye.fov = 50.0
	_screen.get_node("World").add_child(_eye)
	_eye.current = true
	_place_eye(1.0)
	for i: int in 20:
		await _frame()
	var frames: int = 0
	for leg: Array in ROUTE:
		if bool(leg[1]) != tamer.is_riding():
			_let_go()
			for i: int in 15:
				await _frame()
			await _tap_ride()
			for i: int in 25:
				await _frame()
		var target: Vector2 = leg[0]
		while Vector2(tamer.global_position.x, tamer.global_position.z).distance_to(target) > NEAR and frames < LIMIT_SECONDS * 30:
			_push(target - Vector2(tamer.global_position.x, tamer.global_position.z), bool(leg[1]))
			await _frame()
			frames += 1
	_let_go()
	for i: int in 45:
		await _frame()
	quit(0)


func _frame() -> void:
	await process_frame
	_place_eye(1.0 - exp(-CAMERA_EASE / 30.0))


func _place_eye(share: float) -> void:
	var at: Vector3 = _screen.tamer().drawn_position()
	var wanted: Vector3 = at + CAMERA_OFFSET
	_eye.global_position = _eye.global_position.lerp(wanted, share)
	_eye.look_at(_eye.global_position - CAMERA_OFFSET + Vector3(0.0, 0.3, 0.0))


## Walks (half a push: a walk, not a run, so steps are clear) or rides towards `direction`.
func _push(direction: Vector2, riding: bool) -> void:
	var d: Vector2 = direction.normalized() * (0.75 if riding else 0.3)
	Input.action_press(StoryControls.RIGHT, maxf(d.x, 0.0))
	Input.action_press(StoryControls.LEFT, maxf(-d.x, 0.0))
	Input.action_press(StoryControls.DOWN, maxf(d.y, 0.0))
	Input.action_press(StoryControls.UP, maxf(-d.y, 0.0))


func _let_go() -> void:
	for action: StringName in [StoryControls.LEFT, StoryControls.RIGHT, StoryControls.UP, StoryControls.DOWN]:
		Input.action_release(action)


func _tap_ride() -> void:
	for down: bool in [true, false]:
		var k := InputEventKey.new()
		k.physical_keycode = KEY_B
		k.keycode = KEY_B
		k.pressed = down
		Input.parse_input_event(k)
		Input.flush_buffered_events()
		await _frame()
		await _frame()
