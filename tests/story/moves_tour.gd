extends SceneTree
## Scripted tours for the moves videos, seen through the game's own camera. Not a test (the check
## does not run it); run it on a hidden screen, from the repo root:
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 \
##     --resolution 1366x1024 --fixed-fps 30 --write-movie <dir>/frame.png \
##     --script tests/story/moves_tour.gd -- [--bike]
## Then make the video with ffmpeg (the line in docs/how-it-works.md). Without --bike: stand, walk (Shift) up the main path,
## run on, skid to a stop, turn round and run back. With --bike: get on, ride up the main path and
## round the corner east along the cross path (leaning into the corner, then a little weave), stop
## with one foot down and get off.

## [actions held, seconds, how far they are pushed (1 if left out)]. RIDE in a leg is pressed once
## at its start.
const WALK_RUN: Array[Array] = [
	[[], 0.8],
	[[StoryControls.WALK_SLOW, StoryControls.UP], 2.5],
	[[StoryControls.UP], 2.0],
	[[], 1.2],
	[[StoryControls.DOWN], 1.6],
	[[], 1.4],
]
## On the bike the keys are pushed three quarters (about 6 m/s), so the corners fit the paths.
const BIKE: Array[Array] = [
	[[], 0.6],
	[[StoryControls.RIDE], 1.0],
	[[StoryControls.UP], 1.6, 0.75],
	[[StoryControls.UP, StoryControls.RIGHT], 0.45, 0.75],
	[[StoryControls.RIGHT], 0.9, 0.75],
	[[StoryControls.RIGHT, StoryControls.UP], 0.25, 0.75],
	[[StoryControls.RIGHT, StoryControls.DOWN], 0.25, 0.75],
	[[StoryControls.RIGHT], 0.4, 0.75],
	[[], 2.6],
	[[StoryControls.RIDE], 1.5],
]

## Game time in seconds (with --fixed-fps every frame is exactly one frame's worth).
var _clock: float = 0.0


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	StoryControls.ensure_actions()
	var route: Array[Array] = BIKE if "--bike" in OS.get_cmdline_user_args() else WALK_RUN
	if route == BIKE:
		var screen: StoryScreen = current_scene as StoryScreen
		screen.tamer().place_at(TownLayout.START + Vector3(0.0, 0.0, 4.0))
		screen.camera().snap()
	for leg: Array in route:
		var held: Array = (leg[0] as Array).filter(func(a: StringName) -> bool: return a != StoryControls.RIDE)
		if StoryControls.RIDE in leg[0]:
			var ask := InputEventAction.new()
			ask.action = StoryControls.RIDE
			ask.pressed = true
			Input.parse_input_event(ask)
			var done := InputEventAction.new()
			done.action = StoryControls.RIDE
			Input.parse_input_event(done)
		var strength: float = float(leg[2]) if leg.size() > 2 else 1.0
		for action: StringName in held:
			Input.action_press(action, strength)
		var until: float = _clock + float(leg[1])
		while _clock < until:
			await process_frame
		for action: StringName in held:
			Input.action_release(action)
	quit(0)


func _process(delta: float) -> bool:
	_clock += delta
	return false
