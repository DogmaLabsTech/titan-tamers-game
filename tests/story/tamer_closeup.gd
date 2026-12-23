extends SceneTree
## Close-up screenshots of the tamer in the town: standing, walking, running, the stop (a settling
## step), the turn on the spot, looking round, getting on the bike, stopped on it, riding and
## leaning into a turn (no shot of the start step: it is over in a fraction of a second). Not a
## test (the check does not run it); run it on a hidden screen, from the
## repo root, once per screen size:
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 \
##     --resolution 1366x1024 --script tests/story/tamer_closeup.gd -- --out-dir <dir>
## Writes <dir>/tamer-<shot>-<w>x<h>.png.

## Where the close-up camera sits, from the tamer's feet (it looks at the chest).
const FRONT_EYE: Vector3 = Vector3(1.3, 1.5, -2.9)
const SIDE_EYE: Vector3 = Vector3(2.6, 1.3, -0.6)
const BACK_EYE: Vector3 = Vector3(-1.2, 1.6, 2.8)
const LOOK_AT: Vector3 = Vector3(0.0, 0.8, 0.0)
## A step is "mid-step" when one ankle is at least this much higher than the other (metres).
const MID_STEP_LIFT: float = 0.06
const STEP_FRAMES: int = 120

var _camera: Camera3D
var _tamer: Tamer
var _out: String = ""
var _tag: String = ""


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find("--out-dir")
	if i < 0 or i + 1 >= args.size():
		push_error("usage: -- --out-dir <dir>")
		quit(1)
		return
	_out = args[i + 1]
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	StoryControls.ensure_actions()
	var screen: StoryScreen = current_scene as StoryScreen
	_tamer = screen.tamer()
	_camera = Camera3D.new()
	_camera.fov = 40.0
	screen.get_node("World").add_child(_camera)
	_camera.current = true
	# The window's real pixels (the visible rect is in the stretched layout's units).
	var size: Vector2i = DisplayServer.window_get_size()
	_tag = "%dx%d" % [size.x, size.y]
	await _hold_shot(FRONT_EYE, 60)
	_save("standing")
	if not await _gait_shots():
		quit(1)
		return
	await _turn_and_look_shots()
	await _bike_shots()
	quit(0)


## Walking (Shift held) and running north, each caught mid-step, then the stop.
func _gait_shots() -> bool:
	for running: bool in [false, true]:
		_tamer.place_at(TownLayout.START)
		if not running:
			Input.action_press(StoryControls.WALK_SLOW)
		Input.action_press(StoryControls.UP)
		await _hold_shot(SIDE_EYE, 40)
		var waited: int = 0
		while absf(_ankle("foot.L").y - _ankle("foot.R").y) < MID_STEP_LIFT and waited < STEP_FRAMES:
			await _hold_shot(SIDE_EYE, 1)
			waited += 1
		if absf(_ankle("foot.L").y - _ankle("foot.R").y) < MID_STEP_LIFT:
			push_error("no mid-step within %d frames (move: %s)" % [STEP_FRAMES, _tamer.move()])
			return false
		_save("run" if running else "walk")
		Input.action_release(StoryControls.UP)
		Input.action_release(StoryControls.WALK_SLOW)
	await _hold_shot(SIDE_EYE, 8)
	_save("stop")
	await _hold_shot(SIDE_EYE, 60)
	return true


func _turn_and_look_shots() -> void:
	_tamer.place_at(TownLayout.START)
	await _hold_shot(FRONT_EYE, 20)
	Input.action_press(StoryControls.DOWN)
	await _hold_shot(FRONT_EYE, 7)
	_save("turn")
	Input.action_release(StoryControls.DOWN)
	# Facing the camera again for the look round.
	_tamer.place_at(TownLayout.START)
	# Standing still, it looks round within LOOK_EVERY + LOOK_SPREAD seconds.
	var waited: int = 0
	while _tamer.move() != Tamer.IDLE_LOOK and waited < 900:
		await _hold_shot(FRONT_EYE, 1)
		waited += 1
	await _hold_shot(FRONT_EYE, 40)
	_save("look-left")
	await _hold_shot(FRONT_EYE, 60)
	_save("look-cap")
	await _hold_shot(FRONT_EYE, 60)


func _bike_shots() -> void:
	_tamer.place_at(TownLayout.START)
	await _hold_shot(SIDE_EYE, 10)
	_ride_button()
	await _hold_shot(SIDE_EYE, 8)
	_save("mount")
	await _hold_shot(SIDE_EYE, 40)
	_save("bike-stopped")
	await _hold_shot(FRONT_EYE, 1)
	_save("bike-stopped-front")
	Input.action_press(StoryControls.UP)
	await _hold_shot(SIDE_EYE, 50)
	_save("riding")
	Input.action_press(StoryControls.RIGHT)
	await _hold_shot(BACK_EYE, 14)
	_save("riding-lean")
	Input.action_release(StoryControls.RIGHT)
	Input.action_release(StoryControls.UP)
	await _hold_shot(BACK_EYE, 90)


func _ride_button() -> void:
	var ask := InputEventAction.new()
	ask.action = StoryControls.RIDE
	ask.pressed = true
	Input.parse_input_event(ask)
	var done := InputEventAction.new()
	done.action = StoryControls.RIDE
	Input.parse_input_event(done)


## Keeps the close-up camera on the tamer for `frames` frames.
func _hold_shot(eye: Vector3, frames: int) -> void:
	for n: int in frames:
		await process_frame
		var feet: Vector3 = _tamer.drawn_position()
		_camera.look_at_from_position(feet + eye, feet + LOOK_AT)
	await RenderingServer.frame_post_draw


func _ankle(bone: String) -> Vector3:
	var sk: Skeleton3D = _tamer.look().find_child("Skeleton3D", true, false) as Skeleton3D
	return (sk.global_transform * sk.get_bone_global_pose(sk.find_bone(bone))).origin


func _save(shot: String) -> void:
	var path: String = _out.path_join("tamer-%s-%s.png" % [shot, _tag])
	var err: Error = root.get_texture().get_image().save_png(path)
	if err != OK:
		push_error("could not save %s (%s)" % [path, error_string(err)])
	else:
		print("saved ", path)
