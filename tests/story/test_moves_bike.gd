extends GameTest
## The tamer's bike: B (or the controller's Y, or the touch button) gets on with the mount move,
## the bike comes out and its longer shape blocks; riding is faster than running; the wheels turn
## at ground speed and the feet stay on the turning pedals; it leans into turns; letting go it
## stops with one foot down; B again brakes and gets off. Getting on is refused where the bike
## would overlap a house, and in a doorway. A house and a fence stop the bike further out than
## the tamer on foot. The touch ride button shows only for touch, and a tap gets on.

## Compares each wheel as drawn with the tamer's drawn wheel angle, every frame after the tamer's
## own _process (process_frame, which tests await, comes before every node's _process).
class WheelProbe extends Node:
	var tamer: Tamer
	var worst: float = 0.0
	var frames: int = 0

	func _init() -> void:
		process_priority = 1000

	func _process(_delta: float) -> void:
		var want: Basis = Basis(Vector3.RIGHT, -tamer.drawn_wheel_angle())
		for front: bool in [true, false]:
			var shown: Basis = tamer.bike().wheel(front).basis.orthonormalized()
			for axis: int in 3:
				worst = maxf(worst, shown[axis].distance_to(want[axis]))
		frames += 1


var router: GameRouter
var refused: int = 0


func run() -> void:
	# Checks the distances and shadows as the places are built: the low camera changes them while it is on.
	FollowCamera.opens_with = FollowCamera.HIGH
	router = GameRouter.of(root)
	await router.go("story")
	await wait_frames(5)
	check(screen() != null, "Story Mode opens its own screen (got %s)" % current_scene)
	if screen() == null:
		return
	tamer().ride_refused.connect(func() -> void: refused += 1)
	bike_is_light(tamer().bike())
	await gets_on_and_off_by_key()
	await gets_on_by_controller()
	await press_before_a_jump_back_is_dropped()
	await pedals_wait_for_the_feet()
	await rides_faster_than_running()
	await wheels_turn_at_ground_speed()
	await feet_stay_on_the_pedals()
	await leans_into_turns()
	await refuses_where_the_bike_overlaps()
	await refuses_in_a_doorway()
	await refused_on_the_run_keeps_going()
	await no_getting_off_in_the_air()
	await house_and_fence_block_the_bike()
	await ride_button_shows_only_for_touch()
	await bike_moves_are_smooth_in_play()


func screen() -> StoryScreen:
	return current_scene as StoryScreen


func tamer() -> Tamer:
	return screen().tamer()


func steps(count: int) -> void:
	for i: int in count:
		await physics_frame


func place(feet: Vector3, facing: float = 0.0) -> void:
	tamer().place_at(feet)
	tamer().rotation.y = facing
	screen().camera().snap()
	await steps(3)


func key(code: Key, pressed: bool) -> InputEventKey:
	var k := InputEventKey.new()
	k.physical_keycode = code
	k.keycode = code
	k.pressed = pressed
	return k


func tap_key(code: Key) -> void:
	await send(key(code, true))
	await send(key(code, false))


## Gets on with B and waits until the mount move is over.
func get_on() -> void:
	await tap_key(KEY_B)
	await steps(ceili(Tamer.MOUNT_TIME * 60.0) + 2)


## Lets go of everything, gets off and waits until the tamer stands on foot.
func get_off() -> void:
	for code: Key in [KEY_W, KEY_A, KEY_S, KEY_D]:
		await send(key(code, false))
	if not tamer().is_riding():
		return
	await tap_key(KEY_B)
	var waited: int = 0
	while tamer().is_riding() and waited < 400:
		await steps(1)
		waited += 1


func flat(v: Vector3) -> Vector2:
	return Vector2(v.x, v.z)


func gets_on_and_off_by_key() -> void:
	await place(TownLayout.START)
	check(not tamer().bike().visible and tamer().bike_shape().disabled, "on foot the bike is hidden and does not block")
	await tap_key(KEY_B)
	check(tamer().is_riding() and tamer().move() == Tamer.MOUNT, "B gets on with the mount move (plays %s)" % tamer().move())
	check(tamer().bike().visible, "the bike comes out")
	await steps(ceili(Tamer.MOUNT_TIME * 60.0) + 2)
	check(tamer().move() == Tamer.RIDE_IDLE, "after getting on it stands on the bike (plays %s)" % tamer().move())
	check(not tamer().bike_shape().disabled, "on the bike the longer shape blocks")
	check(tamer().moves().state() == &"ride_idle", "the model shows one foot down (shows %s)" % tamer().moves().state())
	await tap_key(KEY_B)
	check(tamer().move() == Tamer.DISMOUNT, "B again gets off (plays %s)" % tamer().move())
	await steps(ceili(Tamer.MOUNT_TIME * 60.0) + 2)
	check(not tamer().is_riding() and tamer().move() == Tamer.IDLE, "then it stands on foot (plays %s)" % tamer().move())
	check(not tamer().bike().visible and tamer().bike_shape().disabled, "the bike is put away")


func gets_on_by_controller() -> void:
	await place(TownLayout.START)
	await press_button(JOY_BUTTON_Y)
	check(tamer().is_riding(), "the controller's Y gets on")
	await steps(40)
	await get_off()


## A B press heard just before the tamer is put somewhere new (a fall back to the start) does not
## get on there.
func press_before_a_jump_back_is_dropped() -> void:
	await place(TownLayout.START)
	Input.parse_input_event(key(KEY_B, true))
	Input.flush_buffered_events()
	tamer().place_at(TownLayout.START)
	Input.parse_input_event(key(KEY_B, false))
	Input.flush_buffered_events()
	await steps(5)
	check(not tamer().is_riding(), "a press from before the jump back does not get on")


## Full speed on the bike is about RIDE_SPEED, faster than a run; letting go it slows to a stop
## with one foot down, the crank set ready.
## Getting off with the pedals anywhere, they go the short way to where the move has the feet, in half a second: no pedal
## comes round through a leg that is stepping down.
func pedals_wait_for_the_feet() -> void:
	for off: float in [-2.6, -1.0, 1.0, 2.6]:
		await place(TownLayout.START)
		await get_on()
		var from: float = Bike.IDLE_CRANK + off
		tamer().set("_crank_now", from)
		await tap_key(KEY_B)
		check(tamer().move() == Tamer.DISMOUNT, "B gets off with the pedals %.1f round (plays %s)" % [off, tamer().move()])
		var furthest: float = absf(off)
		for i: int in 30:
			await steps(1)
			furthest = maxf(furthest, absf(float(tamer().get("_crank_now")) - Bike.IDLE_CRANK))
		var left: float = absf(float(tamer().get("_crank_now")) - Bike.IDLE_CRANK)
		check(furthest < absf(off) + 0.01 and left < 0.1, "from %.1f the pedals go the short way to the feet (%.2f at the furthest, %.2f left)" % [off, furthest, left])
		await steps(ceili(Tamer.MOUNT_TIME * 60.0))


func rides_faster_than_running() -> void:
	await place(TownLayout.START + Vector3(0.0, 0.0, 6.0))
	await get_on()
	await send(key(KEY_W, true))
	var fastest: float = 0.0
	for i: int in 150:
		await steps(1)
		fastest = maxf(fastest, tamer().ground_speed())
	check(fastest > Tamer.RIDE_SPEED - 0.6, "riding reaches about %.0f m/s (%.2f)" % [Tamer.RIDE_SPEED, fastest])
	check(fastest > Tamer.SPEED + 2.0, "riding is faster than running (%.2f m/s)" % fastest)
	check(tamer().move() == Tamer.RIDE and tamer().moves().state() == &"ride", "riding plays ride (plays %s)" % tamer().move())
	await send(key(KEY_W, false))
	await steps(200)
	check(tamer().move() == Tamer.RIDE_IDLE, "letting go it stops, one foot down (plays %s, %.2f m/s)" % [tamer().move(), tamer().ground_speed()])
	check(absf(angle_difference(tamer().crank_angle(), Bike.IDLE_CRANK)) < 0.05,
		"stopped, the right pedal is set up ready (crank at %.2f)" % tamer().crank_angle())
	# Setting the pedal ready from just past the ready angle goes on forward round, never back
	# (the short way would be back). The test puts the crank there itself.
	tamer()._crank_now = Bike.IDLE_CRANK + 1.0
	var back: float = 0.0
	var crank: float = tamer().crank_angle()
	for i: int in 120:
		await steps(1)
		back = minf(back, angle_difference(crank, tamer().crank_angle()))
		crank = tamer().crank_angle()
	check(back > -0.001, "the pedals never turn backwards to get ready (%.3f rad)" % back)
	check(absf(angle_difference(tamer().crank_angle(), Bike.IDLE_CRANK)) < 0.05, "and they get there (crank at %.2f)" % tamer().crank_angle())
	await get_off()


## Over a ride the wheels turn by the ground covered over their radius, and the drawn wheels show it.
func wheels_turn_at_ground_speed() -> void:
	await place(TownLayout.START + Vector3(0.0, 0.0, 6.0))
	await get_on()
	await send(key(KEY_W, true))
	await steps(30)
	var wheel: float = tamer().wheel_angle()
	var from: Vector3 = tamer().global_position
	var went: float = 0.0
	var at: Vector3 = from
	for i: int in 60:
		await steps(1)
		went += flat(tamer().global_position - at).length()
		at = tamer().global_position
	var turned: float = tamer().wheel_angle() - wheel
	check(went > 4.0, "the bike went a way (%.2f m)" % went)
	check(absf(turned * Bike.WHEEL_RADIUS - went) < went * 0.02,
		"the wheels turned %.2f rad for %.2f m of ground (radius %.2f)" % [turned, went, Bike.WHEEL_RADIUS])
	var probe := WheelProbe.new()
	probe.tamer = tamer()
	root.add_child(probe)
	await wait_frames(20)
	probe.queue_free()
	check(probe.frames > 10 and probe.worst < 0.001, "both wheels are drawn at the drawn wheel angle (off by %.4f)" % probe.worst)
	await get_off()


## Riding, each foot stays the same distance from its pedal while the crank turns round.
func feet_stay_on_the_pedals() -> void:
	await place(TownLayout.START + Vector3(0.0, 0.0, 6.0))
	await get_on()
	await send(key(KEY_W, true))
	await steps(40)
	var sk: Skeleton3D = tamer().look().find_child("Skeleton3D", true, false) as Skeleton3D
	var crank: float = tamer().crank_angle()
	var wheel: float = tamer().wheel_angle()
	var turned: float = 0.0
	var gaps: Dictionary[String, Array] = {"L": [], "R": []}
	for i: int in 50:
		await physics_frame
		await process_frame
		turned += absf(angle_difference(crank, tamer().crank_angle()))
		crank = tamer().crank_angle()
		for tag: String in ["L", "R"]:
			var foot: Vector3 = (sk.global_transform * sk.get_bone_global_pose(sk.find_bone("foot." + tag))).origin
			gaps[tag].append(foot.distance_to(tamer().bike().pedal(tag).global_position))
	check(turned > TAU, "the crank turned round at least once (%.2f rad)" % turned)
	var wheel_turned: float = tamer().wheel_angle() - wheel
	check(absf(turned * Bike.WHEEL_TURNS_PER_CRANK - wheel_turned) < 0.05 * wheel_turned,
		"the pedals turn with the wheels (crank %.2f rad, wheels %.2f rad)" % [turned, wheel_turned])
	for tag: String in ["L", "R"]:
		var spread: float = (gaps[tag].max() as float) - (gaps[tag].min() as float)
		check(spread < 0.02 and (gaps[tag].max() as float) < 0.2,
			"the %s foot stays on its pedal (%.3f to %.3f m away)" % [tag, gaps[tag].min(), gaps[tag].max()])
	await get_off()


## Steering right leans right (negative), left leans left; riding straight it comes upright. Both
## rides are on Tree Street, south of the start.
func leans_into_turns() -> void:
	# West, then bearing right (north-west).
	# On Tree Street (Hearthfield's depot strip south of it is full of props and the rail bank).
	var most: float = await lean_while_turning(Vector3(4.0, 0.0, 11.2), PI / 2.0, KEY_A)
	check(most < -4.0, "steering right it leans right (%.1f degrees)" % most)
	# East, then bearing left (north-east).
	most = await lean_while_turning(Vector3(-4.0, 0.0, 11.2), -PI / 2.0, KEY_D)
	check(most > 4.0, "steering left it leans left (%.1f degrees)" % most)


## Rides along `along` from `from`, then adds W to bear north for half a second; returns the
## biggest lean in that turn (signed), after checking the look leans with it and comes upright
## again once it rides straight.
func lean_while_turning(from: Vector3, facing: float, along: Key) -> float:
	await place(from, facing)
	await get_on()
	await send(key(along, true))
	await steps(40)
	await send(key(KEY_W, true))
	var most: float = 0.0
	for i: int in 30:
		await steps(1)
		if absf(tamer().lean()) > absf(most):
			most = tamer().lean()
	await process_frame
	var up: Vector3 = tamer().look().global_transform.basis.y
	check(up.dot(Vector3.UP) < cos(deg_to_rad(2.0)), "the look leans with the bike (up is %s)" % up)
	await send(key(along, false))
	await steps(90)
	# But for the roll from side to side while it still stands on the pedals.
	check(absf(tamer().lean()) < 1.0, "riding straight it comes upright (%.1f degrees)" % tamer().lean())
	await get_off()
	return most


## Facing a house wall close up, the bike would stick into it: B is refused and nothing changes.
func refuses_where_the_bike_overlaps() -> void:
	var box: AABB = TownLayout.house_box(0)
	var near: Vector3 = Vector3(box.position.x + 1.0, 0.0, box.end.z + 0.6)
	await place(near)
	var before: int = refused
	await tap_key(KEY_B)
	check(tamer().move() == Tamer.NO, "refused, it shakes its head (plays %s)" % tamer().move())
	await steps(5)
	check(not tamer().is_riding() and not tamer().bike().visible, "next to a wall it does not get on")
	check(refused == before + 1, "it says no (ride_refused)")
	await steps(ceili(tamer().moves().length(Tamer.NO) * 60.0))
	var front: Vector3 = -tamer().look().global_transform.basis.z
	check(front.dot(Vector3.FORWARD) > 0.99, "shaking its head does not turn it (faces %s)" % front)
	# Turned along the wall the bike fits.
	await place(near, -PI / 2.0)
	await tap_key(KEY_B)
	check(tamer().is_riding(), "turned along the wall it gets on")
	await steps(40)
	await get_off()


## In front of a door the bike would fit, but getting on there is refused.
func refuses_in_a_doorway() -> void:
	var house: Array = TownLayout.HOUSES[0]
	var door: Vector3 = (house[1] as Vector3) + TownLayout.door_offset(0)
	await place(door + Vector3(0.0, 0.0, 1.0), -PI / 2.0)
	var before: int = refused
	await tap_key(KEY_B)
	await steps(5)
	check(not tamer().is_riding(), "in a doorway it does not get on")
	check(refused == before + 1, "it says no in the doorway (ride_refused)")
	await place(door + Vector3(0.0, 0.0, Tamer.DOORWAY + 0.6), -PI / 2.0)
	await tap_key(KEY_B)
	check(tamer().is_riding(), "a step further out it gets on")
	await steps(40)
	await get_off()


## Running past a door, B is refused but the tamer runs on: no shake of the head, no slowing.
func refused_on_the_run_keeps_going() -> void:
	var door: Vector3 = (TownLayout.HOUSES[0][1] as Vector3) + TownLayout.door_offset(0)
	await place(Vector3(door.x - 3.5, 0.0, door.z + 1.0), -PI / 2.0)
	await send(key(KEY_D, true))
	var waited: int = 0
	while tamer().global_position.x < door.x - 0.3 and waited < 120:
		await steps(1)
		waited += 1
	var before: int = refused
	var speed: float = tamer().ground_speed()
	await tap_key(KEY_B)
	await steps(10)
	check(refused == before + 1 and not tamer().is_riding(), "running past a door, getting on is refused")
	check(tamer().move() != Tamer.NO, "on the run the refusal does not stop it to shake its head (plays %s)" % tamer().move())
	check(tamer().ground_speed() > speed - 0.3, "and it does not slow down (%.2f m/s, was %.2f)" % [tamer().ground_speed(), speed])
	await send(key(KEY_D, false))
	await steps(50)


## Asked to get off while in the air (lifted off the ground here by the test), it waits until it
## lands: a rider in the air reads 0 m/s over the ground but is not stopped.
func no_getting_off_in_the_air() -> void:
	await place(TownLayout.START)
	await get_on()
	tamer().global_position += Vector3(0.0, 2.0, 0.0)
	await steps(3)
	check(not tamer().is_on_floor(), "the rider is in the air")
	await tap_key(KEY_B)
	var off_in_air: bool = false
	var waited: int = 0
	while not tamer().is_on_floor() and waited < 120:
		await steps(1)
		waited += 1
		off_in_air = off_in_air or (tamer().move() == Tamer.DISMOUNT and not tamer().is_on_floor())
	check(not off_in_air, "it does not get off in the air")
	await steps(ceili(Tamer.MOUNT_TIME * 60.0) + 10)
	check(not tamer().is_riding(), "once down it gets off")


## Rides straight at a house wall and at a fence: the bike stops with its front at the wall,
## further out than the tamer stops on foot.
func house_and_fence_block_the_bike() -> void:
	# The Medical Center (south-east of the middle): its back wall is at its box's north side, the
	# cross path 3 m north of it (further out the garden fences stand).
	var box: AABB = TownLayout.house_box(2)
	var lane: float = box.position.x + 0.8
	var foot_gap: float = await stop_gap(Vector3(lane, 0.0, box.position.z - 3.0), PI, box.position.z, false)
	var bike_gap: float = await stop_gap(Vector3(lane, 0.0, box.position.z - 3.0), PI, box.position.z, true)
	check(foot_gap > 0.2 and foot_gap < 0.6, "on foot the tamer stops at the house (%.2f m out)" % foot_gap)
	check(bike_gap > foot_gap + 0.25, "the bike stops further out than the tamer on foot (%.2f m)" % bike_gap)
	check(bike_gap < 1.4, "the bike rides up to the house (%.2f m out)" % bike_gap)
	# The gym garden's white fence row west of its door path (Hearthfield's shop garden has a low
	# brick planter wall instead), ridden at from Main Street.
	var fence: Vector3 = TownLayout.FENCES[2][0]
	var fence_gap: float = await stop_gap(Vector3(fence.x + 0.5, 0.0, fence.z + 3.0), 0.0, fence.z, true)
	check(fence_gap > 0.7 and fence_gap < 1.4, "the bike stops at the fence (%.2f m out)" % fence_gap)


## Goes from `from`, facing `facing`, straight ahead (on the bike or on foot) until it stops;
## returns how far its middle stays from the line z = `wall_z`.
func stop_gap(from: Vector3, facing: float, wall_z: float, riding: bool) -> float:
	await place(from, facing)
	if riding:
		await get_on()
	var ahead: Key = KEY_S if facing == PI else KEY_W
	await send(key(ahead, true))
	await steps(180)
	var gap: float = absf(tamer().global_position.z - wall_z)
	await send(key(ahead, false))
	await steps(5)
	if riding:
		await get_off()
	return gap


## A point in the ride button's own units, in window pixels (what a finger sends).
func window_point(button: RideButton, local: Vector2) -> Vector2:
	return root.get_final_transform() * button.get_global_transform_with_canvas() * local


func finger(at: Vector2, pressed: bool, index: int = 0) -> InputEventScreenTouch:
	var t := InputEventScreenTouch.new()
	t.position = at
	t.pressed = pressed
	t.index = index
	return t


func ride_button_shows_only_for_touch() -> void:
	await place(TownLayout.START)
	var button: RideButton = screen().get_node("RideButton") as RideButton
	await tap_key(KEY_W)
	check(not button.visible, "the ride button hides when a key is used")
	# A touch on the open screen shows the button; then a second finger taps it, as while the
	# first one holds the stick.
	var open_screen: Vector2 = window_point(button, Vector2(button.size.x * 0.6, button.size.y * 0.4))
	await send(finger(open_screen, true))
	await send(finger(open_screen, false))
	check(button.visible, "the ride button shows after a touch")
	check(not tamer().is_riding(), "a touch elsewhere does not get on")
	var at: Vector2 = window_point(button, button.middle())
	await send(finger(at, true, 1))
	await send(finger(at, false, 1))
	check(tamer().is_riding(), "tapping the ride button gets on")
	await steps(roundi(Tamer.MOUNT_TIME * 60.0) + 4)
	# A finger on the button (getting off) when the app loses focus and its lift is never heard:
	# the next tap with that finger still works (gets on again).
	await send(finger(at, true, 2))
	button.notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	await steps(80)
	check(not tamer().is_riding(), "the held tap got off")
	await send(finger(at, true, 2))
	await send(finger(at, false, 2))
	check(tamer().is_riding(), "after losing focus the next tap with that finger gets on again")
	await steps(roundi(Tamer.MOUNT_TIME * 60.0) + 4)
	# While the screen is hidden the button takes no taps.
	screen().visible = false
	await send(finger(at, true, 1))
	await send(finger(at, false, 1))
	screen().visible = true
	await steps(5)
	check(tamer().is_riding() and tamer().move() != Tamer.DISMOUNT, "a hidden button takes no taps (plays %s)" % tamer().move())
	await press_button(JOY_BUTTON_A)
	check(not button.visible, "the ride button hides when a controller is used")
	await get_off()


## The bike moves as the game draws them: getting on, standing on the
## bike, setting off, riding, slowing to a stop, getting off, and getting off from a ride, every
## drawn frame. Per move, no bone turns faster than its BIKE_SMOOTH limit in a 30th of a second
## and none changes how fast it turns by more than the move's kick limit from one frame to the next
## (a pop, or a pose snapped for one frame). Riding and standing on the bike, each hand stays on
## its grip (HAND_ON_GRIP) and each foot on its pedal.
const BIKE_UPPER: Array[String] = ["spine", "chest", "neck", "head", "upper_arm.L", "forearm.L", "hand.L", "fingers.L",
	"thumb.L", "upper_arm.R", "forearm.R", "hand.R", "fingers.R", "thumb.R"]
const BIKE_LEGS: Array[String] = ["thigh.L", "shin.L", "foot.L", "thigh.R", "shin.R", "foot.R"]
## Limits per move and group (degrees per 30th of a second), set just above the worst runs. A bone snapped SNAP_DEG for
## one frame reads over them in any move (snaps_are_caught).
const BIKE_SMOOTH: Dictionary[String, float] = {
	"mount upper": 20.0, "mount legs": 13.0, "mount kick": 17.0,
	"dismount upper": 17.0, "dismount legs": 14.0, "dismount kick": 11.0,
	"ride_idle upper": 8.0, "ride_idle legs": 7.0, "ride_idle kick": 7.0,
	"ride upper": 13.0, "ride legs": 16.0, "ride kick": 13.0,
	"idle upper": 10.0, "idle legs": 8.0, "idle kick": 10.0,
}
## A frame that shows more than this many steps at once came late (a busy computer): how fast things turn is not read from it.
const LATE: float = 2.5
## At least this share of each move's frames is read all the same, or the run says nothing about how smooth it was.
const FRAMES_READ: float = 0.9
## How far (degrees) the check's own planted snap turns a bone for one frame.
const SNAP_DEG: float = 15.0
## The most a wrist may be from its grip while riding or standing on the bike (m).
const HAND_ON_GRIP: float = 0.03
## Riding, the seat of the joggers rests on the saddle (build_bike.py SEAT: its top, and the wide back
## part of it one sits on, along the middle: the thighs hang down beside its nose): the lowest cloth
## there is no higher over the top than SIT_OVER and sinks in no deeper than SIT_INTO (cloth gives a
## little, and the saddle is 45 mm thick).
const SADDLE_TOP: float = 0.70
const SADDLE_HALF: float = 0.03
const SADDLE_FROM: float = 0.20
const SADDLE_TO: float = 0.33
const SEAT_EVERY: int = 5
const SEAT_LOOKS: int = 8
const SIT_OVER: float = 0.005
const SIT_INTO: float = 0.040
## The bike's budget (docs/art-style.md), and the import setting its shadows' lighter copies need.
const BIKE_TRIANGLES: int = 9000
## The most lod_bias its parts, and their shadow copies, may have to still save triangles.
const BIKE_DETAIL: float = 0.5
const BIKE_SHADOW_DETAIL: float = 0.15
const BIKE_IMPORT: String = "res://assets/story/tamer/bike.glb.import"
## A move counts as settled (its fade-in over) this many seconds after it began.
const SETTLED: float = 0.5
## The move, the physics steps and the drawn time (seconds) behind the pose now on the skeleton, and behind the last one looked at (watch_while).
var _made_move: StringName = &""
var _made_steps: int = 0
var _made_time: float = 0.0
var _seen_steps: int = 0
var _seen_time: float = 0.0


func bike_moves_are_smooth_in_play() -> void:
	var sk: Skeleton3D = tamer().look().find_child("Skeleton3D", true, false) as Skeleton3D
	var bones: Array[String] = BIKE_UPPER + BIKE_LEGS
	# Each drawn frame: [move, physics steps since the last, {bone: turn against the skeleton}].
	var kept: Array[Array] = []
	var grip_gap: Dictionary[String, float] = {"L": 0.0, "R": 0.0}
	var since: Array = [&"", 0.0]
	# The rider pedalling along, braking and standing on the pedals: SEAT_LOOKS poses each.
	var seated: Dictionary[String, Array] = {"riding": [], "braking": [], "speeding up": []}
	var watch := func(move: StringName, ticks: float) -> void:
		var turns: Dictionary[String, Quaternion] = {}
		for bone: String in bones:
			turns[bone] = sk.get_bone_global_pose(sk.find_bone(bone)).basis.get_rotation_quaternion()
		kept.append([move, ticks, turns])
		if move != since[0]:
			since[0] = move
			since[1] = 0.0
		since[1] = float(since[1]) + ticks / Engine.physics_ticks_per_second
		if (move == Tamer.RIDE or move == Tamer.RIDE_IDLE) and float(since[1]) > SETTLED:
			# A look at the seat every SEAT_EVERY frames, SEAT_LOOKS times: they fall all round the crank's turn.
			var haste: float = tamer()._haste
			var how: Array = seated["riding" if absf(haste) < 0.05 else "braking" if haste < 0.0 else "speeding up"]
			if move == Tamer.RIDE and how.size() < SEAT_LOOKS and kept.size() % SEAT_EVERY == 0:
				how.append(SkinKit.keep_pose(sk))
			for tag: String in ["L", "R"]:
				grip_gap[tag] = maxf(grip_gap[tag], hand_to_grip(sk, tag))
	await place(TownLayout.START + Vector3(0.0, 0.0, 6.0))
	await steps(30)
	_made_steps = Engine.get_physics_frames()
	_made_move = tamer().move()
	_seen_steps = _made_steps
	# Getting on, standing on the bike, riding off, riding, letting go to a stop, getting off.
	await watch_while(watch, func() -> void: await tap_key(KEY_B), 80)
	await watch_while(watch, func() -> void: await send(key(KEY_W, true)), 120)
	await watch_while(watch, func() -> void: await send(key(KEY_W, false)), 200)
	await watch_while(watch, func() -> void: await tap_key(KEY_B), 60)
	# On again, riding off at once, and getting off from the ride (it brakes, then gets off).
	await watch_while(watch, func() -> void: await tap_key(KEY_B), 30)
	await watch_while(watch, func() -> void: await send(key(KEY_W, true)), 90)
	await watch_while(watch, func() -> void:
		await send(key(KEY_W, false))
		await tap_key(KEY_B), 260)
	check(not tamer().is_riding(), "the bike play ends on foot (plays %s)" % tamer().move())
	enough_frames_read(kept)
	var readings: Dictionary[String, float] = bike_readings(kept)
	for what: String in readings:
		print("bike smooth %s: %.1f" % [what, readings[what]])
	print("bike hands from the grips: L %.3f m, R %.3f m" % [grip_gap["L"], grip_gap["R"]])
	for move: StringName in [Tamer.MOUNT, Tamer.DISMOUNT, Tamer.RIDE_IDLE, Tamer.RIDE]:
		check(readings.has("%s legs" % move), "the bike play shows %s" % move)
	for what: String in readings:
		check(BIKE_SMOOTH.has(what), "the bike play's %s reading has a limit" % what)
		var limit: float = BIKE_SMOOTH.get(what, 0.0)
		check(readings[what] < limit, "on the bike the %s reading stays under its limit (%.1f, limit %.1f)"
			% [what, readings[what], limit])
	for tag: String in ["L", "R"]:
		check(grip_gap[tag] < HAND_ON_GRIP, "on the bike the %s hand stays on its grip (%.3f m at the most)" % [tag, grip_gap[tag]])
	snaps_are_caught(kept, readings)
	for how: String in seated:
		check(seated[how].size() >= 4, "the bike play is long enough %s to look at the seat (%d looks)" % [how, seated[how].size()])
		if not seated[how].is_empty():
			rider_sits(sk, seated[how], how)


## In each of the riding poses `poses` (spread over a turn of the crank), the joggers rest on the saddle:
## neither over it nor deep in it. `how` it rides: speeding up it stands on the pedals, over the saddle on purpose
## (test_tamer_acts checks that it does), but no way of riding sinks into it.
func rider_sits(sk: Skeleton3D, poses: Array, how: String) -> void:
	var body: MeshInstance3D = SkinKit.skinned_body(sk)
	var before: Array = SkinKit.keep_pose(sk)
	var most: float = -INF
	var least: float = INF
	for pose: Array in poses:
		SkinKit.restore(sk, pose)
		var lowest: float = INF
		for at: Vector3 in SkinKit.posed_skin(sk, body):
			# The skeleton and the bike share the tamer's look: both stand on its feet, facing -z.
			if absf(at.x) < SADDLE_HALF and at.z > SADDLE_FROM and at.z < SADDLE_TO:
				lowest = minf(lowest, at.y)
		most = maxf(most, lowest - SADDLE_TOP)
		least = minf(least, lowest - SADDLE_TOP)
	SkinKit.restore(sk, before)
	print("bike seat, %s: the joggers' lowest point %.3f to %.3f m over the saddle in %d poses" % [how, least, most, poses.size()])
	check(most < INF, "%s, the rider is over the saddle" % how)
	check(how == "speeding up" or most < SIT_OVER, "%s, the rider sits on the saddle, not over it (%.3f m over)" % [how, most])
	check(-least < SIT_INTO, "%s, the rider does not sink into the saddle (%.3f m in)" % [how, -least])


## The bike keeps to its budget, and its shadow comes from lighter shadow-only copies (Bike._ready()),
## which only exist while its import makes levels of detail.
func bike_is_light(bike: Bike) -> void:
	var triangles: int = 0
	var parts: int = 0
	var shadows: int = 0
	for node: Node in bike.find_children("*", "MeshInstance3D", true, false):
		var part: MeshInstance3D = node as MeshInstance3D
		if part.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
			shadows += 1 if part.lod_bias <= BIKE_SHADOW_DETAIL else 0
			continue
		check(part.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, "the bike's %s casts its shadow by its copy only" % part.name)
		parts += 1
		check(part.lod_bias <= BIKE_DETAIL, "the bike's %s takes its lighter detail early" % part.name)
		for surface: int in part.mesh.get_surface_count():
			triangles += (part.mesh.surface_get_arrays(surface)[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
	check(parts > 0 and shadows == parts, "each of the bike's %d parts has a lighter shadow copy (%d)" % [parts, shadows])
	check(triangles > 0 and triangles <= BIKE_TRIANGLES, "the bike keeps to its budget (%d triangles, at most %d)" % [triangles, BIKE_TRIANGLES])
	var import := ConfigFile.new()
	check(import.load(BIKE_IMPORT) == OK and import.get_value("params", "meshes/generate_lods", false) == true,
		"the bike's import makes levels of detail for the shadow copies (%s)" % BIKE_IMPORT)


## Runs `act` and watches from its first frame until `count` physics steps from its start have passed: a look at every drawn
## frame whose pose has moved on by a step or more.
func watch_while(watch: Callable, act: Callable, count: int) -> void:
	var from: int = Engine.get_physics_frames()
	act.call()  # not waited for: the frames its key presses take are watched too
	while Engine.get_physics_frames() - from < count:
		await process_frame
		# A test wakes on process_frame, before the nodes' _process: the pose it sees was made in the frame before, from the
		# steps (_made_steps), the time (_made_time) and the move (_made_move) there were then.
		if _made_steps > _seen_steps:
			# Every move is drawn by the frames' own time: one that came late (a busy computer) moves the pose on by all of it,
			# however few steps ran in it.
			watch.call(_made_move, (_made_time - _seen_time) * Engine.physics_ticks_per_second)
			_seen_steps = _made_steps
			_seen_time = _made_time
		_made_steps = Engine.get_physics_frames()
		_made_move = tamer().move()
		_made_time += root.get_process_delta_time()


## Late frames are left out of the readings (LATE): of every move at least FRAMES_READ of its frames came in time.
## The check bites: with every fifth frame late, no move passes.
func enough_frames_read(kept: Array[Array]) -> void:
	var shares: Dictionary[StringName, float] = shares_read(kept)
	for move: StringName in shares:
		print("bike frames read of %s: %.1f %%" % [move, shares[move] * 100.0])
		check(shares[move] >= FRAMES_READ, "the %s is read in %.0f %% of its frames (at least %.0f %%)" % [move, shares[move] * 100.0, FRAMES_READ * 100.0])
	var late: Array[Array] = kept.duplicate()
	for i: int in range(0, late.size(), 5):
		late[i] = [kept[i][0], LATE + 1.0, kept[i][2]]
	var fewer: Dictionary[StringName, float] = shares_read(late)
	for move: StringName in fewer:
		print("bike frames read of %s with every fifth late: %.1f %%" % [move, fewer[move] * 100.0])
		check(fewer[move] < FRAMES_READ, "too few frames read of the %s are caught (%.0f %%)" % [move, fewer[move] * 100.0])


## The share of each move's frames that came in time (LATE).
func shares_read(kept: Array[Array]) -> Dictionary[StringName, float]:
	var shown: Dictionary[StringName, int] = {}
	var read: Dictionary[StringName, int] = {}
	for i: int in range(1, kept.size()):
		var move: StringName = kept[i][0]
		shown[move] = shown.get(move, 0) + 1
		if float(kept[i][1]) <= LATE:
			read[move] = read.get(move, 0) + 1
	var shares: Dictionary[StringName, float] = {}
	for move: StringName in shown:
		shares[move] = float(read.get(move, 0)) / shown[move]
	return shares


## Per move ("<move> upper", "<move> legs", "<move> kick"), the fastest turn of any bone, and the
## biggest change of any bone's turning (its axis and speed together, so a pose snapped off and back
## for one frame reads about twice its snap even in fast pedalling, where the turn alone is high),
## in degrees per 30th of a second. A frame is counted against the move it shows; its turn is from
## the frame before.
func bike_readings(kept: Array[Array]) -> Dictionary[String, float]:
	var out: Dictionary[String, float] = {}
	var spin: Dictionary[String, Vector3] = {}
	var per_30th: float = Engine.physics_ticks_per_second / 30.0
	for i: int in range(1, kept.size()):
		var move: StringName = kept[i][0]
		var ticks: float = kept[i][1]
		var before: Dictionary = kept[i - 1][2]
		var now: Dictionary = kept[i][2]
		if ticks > LATE:
			spin.clear()
			continue
		for bone: String in now:
			var turn: Quaternion = ((now[bone] as Quaternion) * (before[bone] as Quaternion).inverse()).normalized()
			if turn.w < 0.0:
				turn = -turn
			# Degrees per 30th of a second, about the turn's axis.
			var angle: float = turn.get_angle()
			var spin_now: Vector3 = (turn.get_axis() * rad_to_deg(angle) if angle > 1e-6 else Vector3.ZERO) / ticks * per_30th
			var group: String = "%s %s" % [move, "legs" if bone in BIKE_LEGS else "upper"]
			out[group] = maxf(out.get(group, 0.0), spin_now.length())
			if spin.has(bone):
				var kick: String = "%s kick" % move
				out[kick] = maxf(out.get(kick, 0.0), spin_now.distance_to(spin[bone]))
			spin[bone] = spin_now
	return out


## The check bites: in a copy of the play, each bike move in turn gets one frame where a shin (and
## the foot it carries) or a forearm (and the hand and fingers) is turned SNAP_DEG off and back;
## each must read over that move's limit. Getting on and off, a snap in the first frame is caught as well.
func snaps_are_caught(kept: Array[Array], readings: Dictionary[String, float]) -> void:
	for move: StringName in [Tamer.MOUNT, Tamer.DISMOUNT, Tamer.RIDE_IDLE, Tamer.RIDE]:
		for limb: Array in [["legs", ["shin.R", "foot.R"]], ["upper", ["forearm.R", "hand.R", "fingers.R", "thumb.R"]]]:
			# A frame in the middle of the move's run, with frames either side in the same move, and its first one.
			var run: Array[int] = []
			var first: int = -1
			for i: int in kept.size():
				if kept[i][0] == move:
					run.append(i)
					if first < 0 and i > 0 and kept[i - 1][0] != move and float(kept[i][1]) <= LATE:
						first = i
			check(run.size() >= 5, "the play has %s frames to plant a snap in" % move)
			if run.size() < 5:
				continue
			var places: Dictionary[String, int] = {"middle": run[run.size() / 2]}
			if move == Tamer.MOUNT or move == Tamer.DISMOUNT:
				check(first >= 0, "the first frame of a %s is read" % move)
				places["first frame"] = maxi(first, run[0])
			for place: String in places:
				var at: int = places[place]
				var faulty: Array[Array] = kept.duplicate()
				var turns: Dictionary = (kept[at][2] as Dictionary).duplicate()
				var snap := Quaternion(Vector3.RIGHT, deg_to_rad(SNAP_DEG))
				for bone: String in limb[1]:
					turns[bone] = snap * (turns[bone] as Quaternion)
				faulty[at] = [kept[at][0], kept[at][1], turns]
				var got: Dictionary[String, float] = bike_readings(faulty)
				var group: String = "%s %s" % [move, limb[0]]
				var kick: String = "%s kick" % move
				var caught: bool = got[group] >= BIKE_SMOOTH[group] or got[kick] >= BIKE_SMOOTH[kick]
				print("bike snap planted in the %s of %s's %s reads %.1f, kick %.1f (limits %.1f, %.1f)"
					% [place, move, limb[0], got[group], got[kick], BIKE_SMOOTH[group], BIKE_SMOOTH[kick]])
				check(caught, "a %.0f degree one-frame snap in the %s of %s's %s is caught (reads %.1f, kick %.1f)"
					% [SNAP_DEG, place, move, limb[0], got[group], got[kick]])


## How far (m) the wrist is from where it holds its grip (build_bike.py GRIP, build_tamer.py
## TO_WRIST), on the bike as drawn.
func hand_to_grip(sk: Skeleton3D, tag: String) -> float:
	var s: float = 1.0 if tag == "R" else -1.0
	# Blender (x, y, z) is Godot (x, z, -y); the kid faces -Z.
	var grip_blender := Vector3((0.22 + 0.014) * s, 0.18 - 0.062, 0.9 + 0.036)
	var want: Vector3 = tamer().bike().global_transform * Vector3(grip_blender.x, grip_blender.z, -grip_blender.y)
	var wrist: Vector3 = (sk.global_transform * sk.get_bone_global_pose(sk.find_bone("hand." + tag))).origin
	return wrist.distance_to(want)
