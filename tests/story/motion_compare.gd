extends SceneTree
## A close, low side view of the tamer for a video of its motion:
## stand, walk, stop, run, stop, turn round, run back, reverse at a run, stop. The route is always the
## same, so the videos of two builds can be compared side by side. Not a test (the
## check does not run it); run it on a hidden screen, from the repo root:
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 \
##     --resolution 960x720 --fixed-fps 30 --write-movie <dir>/frame.png \
##     --script tests/story/motion_compare.gd
## Then make the video with ffmpeg (the line in docs/how-it-works.md).

## [actions held, seconds].
const ROUTE: Array[Array] = [
	[[], 1.0],
	[[StoryControls.WALK_SLOW, StoryControls.UP], 2.5],
	[[], 1.3],
	[[StoryControls.UP], 1.8],
	[[], 1.3],
	[[StoryControls.DOWN], 1.6],
	[[], 0.8],
	[[StoryControls.DOWN], 0.4],
	[[StoryControls.UP], 1.6],
	[[], 1.4],
]
## Where the tamer starts: south on the main path, so the route stays on it.
const FROM: Vector3 = Vector3(0.0, 0.0, 12.0)
## The camera: this far to the east of the tamer and this high, looking at its middle.
const SIDE: Vector3 = Vector3(3.2, 0.8, 0.0)
const AIM: Vector3 = Vector3(0.0, 0.75, 0.0)

var _clock: float = 0.0
var _camera: Camera3D
var _tamer: Tamer


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	StoryControls.ensure_actions()
	var screen: StoryScreen = current_scene as StoryScreen
	_tamer = screen.tamer()
	_tamer.place_at(FROM)
	screen.camera().snap()
	_camera = Camera3D.new()
	_camera.fov = 50.0
	screen.add_child(_camera)
	_camera.make_current()
	for leg: Array in ROUTE:
		for action: StringName in leg[0]:
			Input.action_press(action)
		var until: float = _clock + float(leg[1])
		while _clock < until:
			await process_frame
		for action: StringName in leg[0]:
			Input.action_release(action)
	quit(0)


func _process(delta: float) -> bool:
	_clock += delta
	if _camera != null and _tamer != null:
		var at: Vector3 = _tamer.drawn_position()
		_camera.global_position = at + SIDE
		_camera.look_at(at + AIM, Vector3.UP)
	return false
