extends GameTest
## The follow camera's feel (scripts/story/follow_camera.gd): it looks ahead the way the tamer goes;
## starting, stopping and turning right round never jerk it (its speed changes smoothly, far more
## smoothly than the tamer's own); it pulls back further at a run than at a walk, and further on the
## bike; and its view never goes past the world's ground. The tours (the tamer always on screen):
## test_camera_tours.gd.

const STEPS_PER_SECOND: int = 60
## Where the camera looks ahead once the tamer runs steadily (LEAD_TIME at 5 m/s is 2 m).
const LEAD_AT_RUN: float = 1.5
## The most the camera's speed may change in a second (its acceleration, m/s²) and how fast that
## may change (m/s³), through start, stop and turning back. A camera nailed to the tamer changes
## speed as the tamer does (over 60 m/s² and 3000 m/s³ when it sets off).
const MOST_ACCELERATION: float = 30.0
const MOST_JERK: float = 300.0
## The tamer's feet and head stay at least this far inside the screen's edge (share of its size).
const SCREEN_MARGIN: float = 0.05
const SIZES: Array[Vector2i] = [Vector2i(1366, 1024), Vector2i(1920, 1080)]

var router: GameRouter


func run() -> void:
	router = GameRouter.of(root)
	# Opens with the high camera: what it checks is that camera's, or it walks by its fixed north.
	FollowCamera.opens_with = FollowCamera.HIGH
	await router.go("story")
	await steps(3)
	check(screen() != null, "Story Mode opens its own screen (got %s)" % current_scene)
	if screen() == null:
		return
	StoryControls.ensure_actions()
	await checks()


## The checks of this file (test_camera_tours.gd, which shares the helpers, runs the tours instead:
## all in one file would outlast the check's two minutes per test).
func checks() -> void:
	await looks_ahead_the_way_it_goes()
	await never_jerks_on_start_stop_and_turning_back()
	await pulls_back_at_a_run_and_more_on_the_bike()
	await stays_inside_the_world()


func screen() -> StoryScreen:
	return current_scene as StoryScreen


func tamer() -> Tamer:
	return screen().tamer()


func cam() -> FollowCamera:
	return screen().camera()


func steps(count: int) -> void:
	for i: int in count:
		await physics_frame


func place(feet: Vector3) -> void:
	if tamer().is_riding():
		await ride_toggle()
	tamer().place_at(feet)
	cam().snap()
	await steps(3)


func release_all() -> void:
	for action: StringName in [StoryControls.UP, StoryControls.DOWN, StoryControls.LEFT, StoryControls.RIGHT, StoryControls.WALK_SLOW]:
		Input.action_release(action)


## Presses the ride button once and waits for getting on or off to finish.
func ride_toggle() -> void:
	var ask := InputEventAction.new()
	ask.action = StoryControls.RIDE
	ask.pressed = true
	Input.parse_input_event(ask)
	Input.flush_buffered_events()
	await steps(2)
	var done := InputEventAction.new()
	done.action = StoryControls.RIDE
	done.pressed = false
	Input.parse_input_event(done)
	Input.flush_buffered_events()
	await steps(int(STEPS_PER_SECOND * (Tamer.MOUNT_TIME + 1.2)))


## Where the camera is ahead of its resting place for the tamer now, along the ground.
func ahead_now() -> Vector3:
	var rest: Vector3 = FollowCamera.eye_for(tamer().drawn_position(), cam().pull())
	var off: Vector3 = cam().global_position - rest
	return Vector3(off.x, 0.0, off.z)


func looks_ahead_the_way_it_goes() -> void:
	# [where it starts, the key held, the way that goes]
	var runs: Array[Array] = [
		[Vector3(0.0, 0.0, 16.0), StoryControls.UP, Vector3.FORWARD],
		[Vector3(0.0, 0.0, -14.0), StoryControls.DOWN, Vector3.BACK],
		[Vector3(-12.0, 0.0, -1.0), StoryControls.RIGHT, Vector3.RIGHT],
		[Vector3(12.0, 0.0, -1.0), StoryControls.LEFT, Vector3.LEFT],
	]
	for leg: Array in runs:
		await place(leg[0])
		Input.action_press(leg[1])
		# Long enough to turn round, run up to speed and let the look-ahead settle.
		await steps(int(STEPS_PER_SECOND * 2.5))
		var ahead: Vector3 = ahead_now()
		var way: Vector3 = leg[2]
		Input.action_release(leg[1])
		check(ahead.dot(way) >= LEAD_AT_RUN, "running %s the camera looks ahead that way (%.2f m)" % [leg[1], ahead.dot(way)])
		check(ahead.dot(way) <= FollowCamera.LEAD_MAX + 0.3, "running %s the camera looks ahead no more than its most (%.2f m)" % [leg[1], ahead.dot(way)])
		check((ahead - way * ahead.dot(way)).length() < 0.3, "running %s the camera does not swing sideways (%s)" % [leg[1], ahead])
		await steps(STEPS_PER_SECOND * 3)
		check(ahead_now().length() < 0.15, "after stopping %s the camera comes back to its resting place (%.2f m off)" % [leg[1], ahead_now().length()])


## Drives the camera by hand, one physics step at a time (so every frame is exactly as long), while
## the tamer sets off, stops with a skid, sets off again, turns right round and stops; then compares
## how smoothly the camera's and the tamer's speeds change.
func never_jerks_on_start_stop_and_turning_back() -> void:
	await place(Vector3(0.0, 0.0, 14.0))
	var camera: FollowCamera = cam()
	camera.set_process(false)
	var plan: Array[Array] = [[[], 0.3], [[StoryControls.UP], 1.6], [[], 1.4], [[StoryControls.UP], 1.2], [[StoryControls.DOWN], 1.8], [[], 2.0]]
	var at: PackedVector3Array = []
	var feet: PackedVector3Array = []
	var delta: float = 1.0 / STEPS_PER_SECOND
	for leg: Array in plan:
		for action: StringName in leg[0]:
			Input.action_press(action)
		for i: int in int(float(leg[1]) * STEPS_PER_SECOND):
			await physics_frame
			camera.follow(tamer().global_position, tamer().velocity, FollowCamera.pull_for(tamer()), delta)
			at.append(camera.global_position)
			feet.append(tamer().global_position)
		release_all()
	camera.set_process(true)
	var mine: Vector2 = roughness(at, delta)
	var its: Vector2 = roughness(feet, delta)
	print("camera acceleration %.1f m/s², jerk %.0f m/s³; tamer %.1f, %.0f" % [mine.x, mine.y, its.x, its.y])
	check(mine.x <= MOST_ACCELERATION, "the camera's speed never jumps on start, stop or turning back (most %.1f m/s² a second, limit %.0f; the tamer's %.1f)" % [mine.x, MOST_ACCELERATION, its.x])
	check(mine.y <= MOST_JERK, "the camera eases in and out, never jerks (most %.0f m/s³, limit %.0f; the tamer's %.0f)" % [mine.y, MOST_JERK, its.y])
	check(its.y > MOST_JERK, "the tamer's own start is sharp, so the test can tell (%.0f m/s³)" % its.y)


## The most acceleration (x) and jerk (y) along a path sampled every `delta` seconds.
func roughness(path: PackedVector3Array, delta: float) -> Vector2:
	var most := Vector2.ZERO
	var speed_before := Vector3.ZERO
	var push_before := Vector3.ZERO
	for i: int in range(1, path.size()):
		var speed: Vector3 = (path[i] - path[i - 1]) / delta
		if i >= 2:
			var push: Vector3 = (speed - speed_before) / delta
			most.x = maxf(most.x, push.length())
			if i >= 3:
				most.y = maxf(most.y, ((push - push_before) / delta).length())
			push_before = push
		speed_before = speed
	return most


## The camera's steady height above the tamer, standing, walking, running and riding.
func pulls_back_at_a_run_and_more_on_the_bike() -> void:
	var heights: Dictionary[String, float] = {}
	await place(Vector3(0.0, 0.0, 14.0))
	await steps(STEPS_PER_SECOND * 3)
	heights["standing"] = height_now()
	await place(Vector3(0.0, 0.0, 14.0))
	Input.action_press(StoryControls.WALK_SLOW)
	Input.action_press(StoryControls.UP)
	await steps(STEPS_PER_SECOND * 3)
	heights["walking"] = height_now()
	release_all()
	await place(Vector3(0.0, 0.0, 14.0))
	Input.action_press(StoryControls.UP)
	await steps(STEPS_PER_SECOND * 3)
	heights["running"] = height_now()
	release_all()
	await place(Vector3(0.0, 0.0, 14.0))
	await ride_toggle()
	check(tamer().is_riding(), "the tamer gets on the bike for the pull-back check")
	Input.action_press(StoryControls.UP)
	await steps(STEPS_PER_SECOND * 3)
	heights["riding"] = height_now()
	# On the bike the camera aims furthest ahead (its spring trails more), yet settles no further
	# ahead than LEAD_MAX.
	var riding_ahead: float = -ahead_now().z
	check(riding_ahead > LEAD_AT_RUN and riding_ahead <= FollowCamera.LEAD_MAX + 0.3, "riding, the camera looks ahead at most its most (%.2f m)" % riding_ahead)
	release_all()
	await steps(STEPS_PER_SECOND * 2)
	await ride_toggle()
	print("camera heights: %s" % heights)
	check(absf(heights["walking"] - heights["standing"]) < 0.2, "walking the camera stays where it stands (%s)" % heights)
	check(heights["running"] > heights["walking"] + 0.8, "running the camera pulls back (%s)" % heights)
	check(heights["riding"] > heights["running"] + 0.8, "on the bike it pulls back further (%s)" % heights)
	check(heights["riding"] < FollowCamera.OFFSET.y * 1.4, "even on the bike it stays near (%s)" % heights)
	await place(Vector3(0.0, 0.0, 14.0))
	await steps(STEPS_PER_SECOND * 4)
	check(absf(height_now() - heights["standing"]) < 0.1, "back on foot and still it comes in again (%.2f m, standing %.2f m)" % [height_now(), heights["standing"]])


func height_now() -> float:
	return cam().global_position.y - tamer().drawn_position().y


## True when everything the camera sees of the ground is on the world's ground (FollowCamera.WORLD).
func view_inside_world() -> bool:
	var view: Rect2 = cam().get_viewport().get_visible_rect()
	var world: Rect2 = FollowCamera.WORLD.grow(0.05)
	for corner: Vector2 in [view.position, Vector2(view.end.x, view.position.y), view.end, Vector2(view.position.x, view.end.y)]:
		var ground: Vector3 = cam().ground_under(corner)
		if not world.has_point(Vector2(ground.x, ground.z)):
			return false
	return true


## Pushes the camera after a tamer far out at each corner of the world (out where the hedges stop
## it, so only the camera's own rule can keep it in), riding fast: its view stays on the ground.
func stays_inside_the_world() -> void:
	var camera: FollowCamera = cam()
	camera.set_process(false)
	var edge: Rect2 = FollowCamera.WORLD
	var corners: Array[Vector3] = [
		Vector3(edge.position.x, 0.0, edge.position.y), Vector3(edge.end.x, 0.0, edge.position.y),
		Vector3(edge.position.x, 0.0, edge.end.y), Vector3(edge.end.x, 0.0, edge.end.y),
	]
	for size: Vector2i in SIZES:
		root.size = size
		await steps(2)
		for corner: Vector3 in corners:
			camera.global_transform = FollowCamera.place_for(Vector3.ZERO)
			var outside: int = 0
			var from := Vector3.ZERO
			for i: int in STEPS_PER_SECOND * 12:
				var feet: Vector3 = from.lerp(corner, minf(float(i) / (STEPS_PER_SECOND * 8.0), 1.0))
				camera.follow(feet, (corner - from).normalized() * Tamer.RIDE_SPEED, FollowCamera.PULL_BIKE, 1.0 / STEPS_PER_SECOND)
				if not view_inside_world():
					outside += 1
			check(outside == 0, "at %s riding to %s the camera never shows past the world's edge (%d frames out)" % [size, corner, outside])
	root.size = BASE_SIZE
	camera.set_process(true)
	await steps(2)


## Plays a tour's legs ([actions, seconds, push]) from `start` and checks every few frames that the
## tamer's feet and head are well inside the screen and the view stays on the world.
func keeps_the_tamer_on_screen_through(size: Vector2i, script: String, route_name: String, start: Vector3) -> void:
	var route: Array = (load("res://tests/story/" + script) as GDScript).get_script_constant_map()[route_name]
	await place(start)
	var view: Rect2 = cam().get_viewport().get_visible_rect()
	var inner: Rect2 = view.grow_individual(-view.size.x * SCREEN_MARGIN, -view.size.y * SCREEN_MARGIN, -view.size.x * SCREEN_MARGIN, -view.size.y * SCREEN_MARGIN)
	var samples: int = 0
	var off_screen: int = 0
	var outside: int = 0
	for leg: Array in route:
		if StoryControls.RIDE in leg[0]:
			var ask := InputEventAction.new()
			ask.action = StoryControls.RIDE
			ask.pressed = true
			Input.parse_input_event(ask)
			Input.flush_buffered_events()
		var push: float = float(leg[2]) if leg.size() > 2 else 1.0
		for action: StringName in leg[0]:
			if action != StoryControls.RIDE:
				Input.action_press(action, push)
		for i: int in int(float(leg[1]) * STEPS_PER_SECOND):
			await physics_frame
			if i == 2 and StoryControls.RIDE in leg[0]:
				Input.action_release(StoryControls.RIDE)
			if i % 3 != 0:
				continue
			await process_frame
			samples += 1
			var feet: Vector3 = tamer().drawn_position()
			for point: Vector3 in [feet + Vector3(0.0, 0.1, 0.0), feet + Vector3(0.0, 1.6, 0.0)]:
				if cam().is_position_behind(point) or not inner.has_point(cam().unproject_position(point)):
					off_screen += 1
			if not view_inside_world():
				outside += 1
		release_all()
	await steps(STEPS_PER_SECOND)
	if tamer().is_riding():
		await ride_toggle()
	check(samples > 40, "at %s the %s %s tour is sampled all along (%d samples)" % [size, script, route_name, samples])
	check(off_screen == 0, "at %s through the %s %s tour the tamer stays on screen (%d points off)" % [size, script, route_name, off_screen])
	check(outside == 0, "at %s through the %s %s tour the camera never shows past the world (%d frames)" % [size, script, route_name, outside])
