extends SceneTree
## A scripted tour for hearing Story Mode's sounds (StorySound): stand in town (birds, wind), walk to
## the north-west house's porch (cobbles, then the wooden step; the door creaks open, and thuds shut
## after the tamer runs off), get on the bike (the bell), ride up the main path and coast (tyres on
## cobbles, the freewheel's ticks), ride through the gate (it creaks open) and round the wild area's
## dirt path, get off by the pond and walk along its grass to the shore (water, leaves).
## Not a test (the check does not run it). Run it on a hidden screen, from
## the repo root; Godot's movie mode records the picture and the sound together:
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 \
##     --resolution 1366x1024 --fixed-fps 30 --write-movie <dir>/tour.avi --script tests/story/sound_tour.gd
## then: ffmpeg -i <dir>/tour.avi -c:v libx264 -pix_fmt yuv420p -c:a aac -b:a 128k tour.mp4
## It prints each leg's start time (seconds into the video).

## The tour: [what, then points (x, z) or seconds]. walk holds the walk key, run runs, ride pedals at
## three quarters, coast lets go on the bike, wait stands, mount presses the ride key.
const TOUR: Array[Array] = [
	["wait", 2.0],
	["walk", Vector2(0.0, -1.0), Vector2(-7.3, -1.0), Vector2(-7.3, -5.6)],
	["wait", 2.0],
	["run", Vector2(-7.3, -1.2), Vector2(0.0, -1.2), Vector2(0.0, 3.0)],
	["wait", 1.5],
	["mount", 1.0],
	["ride", Vector2(0.0, -9.0)],
	["coast", 1.8],
	["ride", Vector2(0.0, -13.0), Vector2(0.0, -23.0), Vector2(-2.5, -28.0), Vector2(-3.5, -34.0), Vector2(-1.5, -40.0), Vector2(2.5, -45.0)],
	["coast", 2.0],
	["mount", 1.2],
	["walk", Vector2(5.0, -43.5), Vector2(7.0, -42.4)],
	["wait", 3.0],
]
## Close enough to a point to aim for the next one (metres): on foot, and on the bike (it turns wide).
const NEAR: float = 0.6
const NEAR_RIDING: float = 1.6
const RIDE_PUSH: float = 0.75
const LEG_LIMIT: float = 25.0
## The video's frames a second (--fixed-fps above).
const FPS: float = 30.0

var _walker: Tamer
var _clock: float = 0.0


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	StoryControls.ensure_actions()
	_walker = (current_scene as StoryScreen).tamer()
	for i: int in 10:
		await process_frame
	for leg: Array in TOUR:
		print("SOUND TOUR %5.1f s  %s at (%.1f, %.1f)" % [_clock, leg[0], _walker.global_position.x, _walker.global_position.z])
		await _leg(leg)
	print("SOUND TOUR %5.1f s  end" % _clock)
	quit(0)


func _leg(leg: Array) -> void:
	var what: String = leg[0]
	match what:
		"wait", "coast":
			await _frames(float(leg[1]))
		"mount":
			Input.action_press(StoryControls.RIDE)
			await _frames(0.1)
			Input.action_release(StoryControls.RIDE)
			await _frames(float(leg[1]))
		_:
			if what == "walk":
				Input.action_press(StoryControls.WALK_SLOW)
			for i: int in range(1, leg.size()):
				await _go_to(leg[i], RIDE_PUSH if what == "ride" else 1.0, NEAR_RIDING if what == "ride" else NEAR)
			Input.action_release(StoryControls.WALK_SLOW)
	_let_go()


func _go_to(point: Vector2, strength: float, near: float) -> void:
	var started: float = _clock
	while _clock - started < LEG_LIMIT:
		var at := Vector2(_walker.global_position.x, _walker.global_position.z)
		if at.distance_to(point) < near:
			return
		var d: Vector2 = (point - at).normalized() * strength
		Input.action_press(StoryControls.RIGHT, maxf(d.x, 0.0))
		Input.action_press(StoryControls.LEFT, maxf(-d.x, 0.0))
		Input.action_press(StoryControls.DOWN, maxf(d.y, 0.0))
		Input.action_press(StoryControls.UP, maxf(-d.y, 0.0))
		await _frames(0.0)
	push_error("sound_tour: did not reach %s in %.0f s (stuck at %s)" % [point, LEG_LIMIT, _walker.global_position])


func _let_go() -> void:
	for action: StringName in [StoryControls.LEFT, StoryControls.RIGHT, StoryControls.UP, StoryControls.DOWN]:
		Input.action_release(action)


## Waits `seconds` (at least one frame), counting the video's clock.
func _frames(seconds: float) -> void:
	var count: int = maxi(1, roundi(seconds * FPS))
	for i: int in count:
		await process_frame
		_clock += 1.0 / FPS
