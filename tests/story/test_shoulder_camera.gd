extends GameTest
## The low camera over the tamer's shoulder (ShoulderRig, FollowCamera.style "a", "b" and "c"): the game
## opens with a; the stick walks the way the view looks; mouse, finger and right
## stick turn it (not a drag on a button, the walking finger or while the tamer is held); it swings behind the tamer
## when nobody steers; it is never in or behind something solid and stays in its room; it moves smoothly; coming out of
## a door it does not spin; talking, both people are on screen. What it needs from the world round it (things that open,
## ceilings, crests, the edges of town) and from the settings: test_low_view.gd. Walls, rooms and talks run on their own
## (test_shoulder_walls.gd): the check stops a test after two minutes.

const STEPS_PER_SECOND: int = 60
## The most its place may change speed (m/s²) and its view may turn (degrees a second) through a walk's starts, stops
## and turns with nobody steering.
const MOST_ACCELERATION: float = 45.0
const MOST_TURN: float = 100.0
## How many frames in a row something solid may stand before the tamer while the camera eases closer.
const EASES_IN: int = 15

var router: GameRouter
var file: String


func run() -> void:
	await open_story()
	check(FollowCamera.style_asked(PackedStringArray()) == "a" and (cam().rig != null or cam().style == FollowCamera.HIGH), "the game opens with the low camera a")
	check(FollowCamera.style_asked(PackedStringArray(["--camera=a"])) == "a", "--camera=a asks for the low one")
	for style: String in ShoulderRig.FRAMINGS:
		cam().set_style(style)
		await steps(2)
		framed(style)
	cam().set_style("a")
	await walks_the_way_it_looks()
	await turns_by_mouse_finger_and_stick()
	await swings_behind()
	await looks_over_water()
	await slides_along_a_wall()
	await moves_smoothly()
	await gives_the_high_camera_back()
	tidy()


## Story Mode on a made-up save, never the player's.
func open_story() -> void:
	router = GameRouter.of(root)
	file = "user://tests/shoulder-camera-%d.json" % OS.get_process_id()
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	GameSave.of(root).use_file(file)
	await router.go("story")
	StoryControls.ensure_actions()
	await steps(3)


func tidy() -> void:
	for suffix: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)


func screen() -> StoryScreen:
	return current_scene as StoryScreen


func tamer() -> Tamer:
	return screen().tamer()


func cam() -> FollowCamera:
	return screen().camera()


func steps(count: int) -> void:
	for i: int in count:
		await physics_frame
	await process_frame


func place(feet: Vector3, yaw: float = 0.0) -> void:
	tamer().place_at(feet, yaw)
	cam().snap()
	await steps(3)


func on_screen(point: Vector3, share: float = 0.03) -> bool:
	var view: Rect2 = cam().get_viewport().get_visible_rect()
	return not cam().is_position_behind(point) and view.grow(-view.size.y * share).has_point(cam().unproject_position(point))


func framed(style: String) -> void:
	var feet: Vector3 = tamer().drawn_position()
	var tall: float = absf(cam().unproject_position(feet).y - cam().unproject_position(feet + Vector3(0.0, 1.5, 0.0)).y) / cam().get_viewport().get_visible_rect().size.y
	print("%s: the tamer is %.2f of the screen high" % [style, tall])
	check(tall > 0.2 and tall < 0.45, "%s: the tamer is about a third of the screen high (%.2f)" % [style, tall])
	check(on_screen(feet) and on_screen(feet + Vector3(0.0, 1.6, 0.0)), "%s: all of the tamer is on screen" % style)
	check(cam().unproject_position(cam().global_position + Vector3(0.0, 0.0, -1000.0)).y > 0.0, "%s: the horizon is on screen" % style)


func walks_the_way_it_looks() -> void:
	for degrees: int in [0, 90, 180, -90]:
		await place(Vector3(0.0, 0.0, -1.0), deg_to_rad(degrees))
		cam().rig.look(deg_to_rad(degrees))
		await steps(2)
		var from: Vector3 = tamer().global_position
		Input.action_press(StoryControls.UP)
		await steps(50)
		Input.action_release(StoryControls.UP)
		var went: Vector3 = (tamer().global_position - from).normalized()
		check(went.dot(Vector3(0.0, 0.0, -1.0).rotated(Vector3.UP, deg_to_rad(degrees))) > 0.97, "looking %d degrees round, up walks that way (%s)" % [degrees, went])
		await steps(40)


func drag(from: Vector2, by: Vector2, finger: int) -> void:
	if finger < 0:
		var down := InputEventMouseButton.new()
		down.button_index = MOUSE_BUTTON_LEFT
		down.button_mask = MOUSE_BUTTON_MASK_LEFT
		down.pressed = true
		down.position = from
		await send(down)
		var move := InputEventMouseMotion.new()
		move.button_mask = MOUSE_BUTTON_MASK_LEFT
		move.position = from + by
		move.relative = by
		await send(move)
		var up := InputEventMouseButton.new()
		up.button_index = MOUSE_BUTTON_LEFT
		up.position = from + by
		await send(up)
		return
	var touch := InputEventScreenTouch.new()
	touch.index = finger
	touch.position = from
	touch.pressed = true
	await send(touch)
	var slide := InputEventScreenDrag.new()
	slide.index = finger
	slide.position = from + by
	slide.relative = by
	await send(slide)
	var lift := InputEventScreenTouch.new()
	lift.index = finger
	lift.position = from + by
	await send(lift)


func turns_by_mouse_finger_and_stick() -> void:
	await place(Vector3(0.0, 0.0, 5.0))
	var size: Vector2 = cam().get_viewport().get_visible_rect().size
	for how: Array in [["the mouse", size * Vector2(0.6, 0.5), -1, true], ["a finger", size * Vector2(0.75, 0.5), 0, true],
			["the walking stick's finger", size * Vector2(0.2, 0.8), 0, false], ["a press on Pause", (screen().get_node("PauseMenu") as PauseMenu).button.get_global_rect().get_center(), -1, false]]:
		cam().rig.look(0.0)
		if how[0] == "a press on Pause":
			# Let go off the button, so it does not open the menu.
			await drag(how[1], Vector2(0.0, 300.0), how[2])
		else:
			await drag(how[1], Vector2(200.0, 0.0), how[2])
		await steps(20)
		check((absf(cam().rig.yaw) > 0.4) == bool(how[3]), "a drag by %s %s the view (%.2f)" % [how[0], "turns" if how[3] else "does not turn", cam().rig.yaw])
	cam().rig.look(0.0)
	tamer().held = true
	await drag(size * Vector2(0.6, 0.5), Vector2(200.0, 0.0), -1)
	check(absf(cam().rig.yaw) < 0.01, "nothing turns it while the tamer is held")
	tamer().held = false
	var push := InputEventJoypadMotion.new()
	push.device = 1
	push.axis = JOY_AXIS_RIGHT_X
	push.axis_value = 1.0
	await send(push)
	check(FollowCamera._look_stick([0, 1] as Array[int]).x > 0.9, "the right stick of the second controller counts too")
	push.axis_value = 0.0
	await send(push)
	# No controller is connected here: the rig is handed the stick itself.
	cam().set_process(false)
	cam().rig.stick = Vector2(1.0, 0.0)
	for i: int in 30:
		cam().rig.advance(1.0 / STEPS_PER_SECOND)
	cam().rig.stick = Vector2.ZERO
	cam().set_process(true)
	check(cam().rig.yaw < -0.5, "the right stick to the right looks right (%.2f)" % cam().rig.yaw)
	await a_finger_elsewhere_or_left_behind()
	cam().rig.look(0.0, 200.0)
	check(cam().rig.pitch <= ShoulderRig.PITCH_DOWN, "it looks down no further than its limit (%.0f)" % cam().rig.pitch)
	cam().rig.look(0.0, -200.0)
	check(cam().rig.pitch >= ShoulderRig.PITCH_UP, "nor up (%.0f)" % cam().rig.pitch)


func a_finger_elsewhere_or_left_behind() -> void:
	var ride: RideButton = screen().get_node("RideButton") as RideButton
	cam().rig.look(0.0)
	ride.visible = true
	# The first touch only shows the touch controls.
	await finger(true, Vector2(600.0, 300.0))
	await finger(false, Vector2(600.0, 300.0))
	await finger(true, ride.get_global_transform_with_canvas() * ride.middle())
	check(ride.holds(0), "the finger is on the bike button")
	await slide(ride.get_global_transform_with_canvas() * ride.middle(), Vector2(-200.0, 0.0))
	await steps(20)
	check(absf(cam().rig.yaw) < 0.01, "a finger on the bike button does not turn the view (%.2f)" % cam().rig.yaw)
	await finger(false, Vector2.ZERO)
	await steps(120)
	check(tamer().is_riding(), "the tap got it on the bike")
	ride._press()
	await steps(120)
	check(not tamer().is_riding(), "off the bike again")
	var middle: Vector2 = cam().get_viewport().get_visible_rect().size * Vector2(0.7, 0.45)
	# Held still, the finger keeps the view: no swing behind the tamer.
	await place(Vector3(-11.0, 0.0, -1.0))
	cam().rig.look(0.0)
	await finger(true, middle)
	tamer().held = false
	Input.action_press(StoryControls.RIGHT)
	await steps(150)
	Input.action_release(StoryControls.RIGHT)
	check(absf(cam().rig.yaw) < 0.03, "a finger held still keeps the view (%.2f)" % cam().rig.yaw)
	await finger(false, middle)
	await place(Vector3(0.0, 0.0, 5.0))
	cam().rig.look(0.0)
	await finger(true, middle)
	paused = true
	await process_frame
	paused = false
	await slide(middle, Vector2(200.0, 0.0))
	await steps(20)
	check(absf(cam().rig.yaw) < 0.01, "a finger from before a pause no longer turns it (%.2f)" % cam().rig.yaw)
	await finger(false, middle)


func finger(down: bool, at: Vector2) -> void:
	var touch := InputEventScreenTouch.new()
	touch.position = at
	touch.pressed = down
	await send(touch)


func slide(from: Vector2, by: Vector2) -> void:
	var move := InputEventScreenDrag.new()
	move.position = from + by
	move.relative = by
	await send(move)


func swings_behind() -> void:
	await place(Vector3(-11.0, 0.0, -1.0))
	cam().rig.look(0.0)
	Input.action_press(StoryControls.RIGHT)
	await steps(int(ShoulderRig.STEER_REST * STEPS_PER_SECOND * 0.7))
	check(absf(cam().rig.yaw) < 0.03, "just after steering it stays where it was turned (%.2f)" % cam().rig.yaw)
	await steps(150)
	Input.action_release(StoryControls.RIGHT)
	check(cam().rig.yaw < -0.4, "then it swings round behind the tamer walking right (%.2f)" % cam().rig.yaw)
	await place(Vector3(0.0, 0.0, -8.0))
	cam().rig.look(0.0)
	Input.action_press(StoryControls.DOWN)
	await steps(180)
	Input.action_release(StoryControls.DOWN)
	check(absf(cam().rig.yaw) < 0.1, "walking towards the view does not spin it (%.2f)" % cam().rig.yaw)
	await place(Vector3(-1.5, 0.0, 5.0))
	cam().rig.look(0.0)
	cam().rig._rest = ShoulderRig.STEER_REST
	Input.action_press(StoryControls.DOWN)
	Input.action_press(StoryControls.RIGHT)
	await steps(70)
	check(tamer().ground_speed() > Tamer.WALK_FROM, "the tamer still walks")
	Input.action_release(StoryControls.DOWN)
	Input.action_release(StoryControls.RIGHT)
	check(absf(cam().rig.yaw) < 0.1, "nor walking towards it and to one side (%.2f)" % cam().rig.yaw)


## Whether the camera's ball touches anything it should stay out of, or something solid hides the tamer's shoulders.
func blocked() -> String:
	var space: PhysicsDirectSpaceState3D = tamer().get_world_3d().direct_space_state
	var query := PhysicsShapeQueryParameters3D.new()
	var ball := SphereShape3D.new()
	ball.radius = ShoulderRig.BALL * 0.8
	query.shape = ball
	query.exclude = [tamer().get_rid()]
	query.transform = Transform3D(Basis.IDENTITY, cam().global_position)
	for hit: Dictionary in space.intersect_shape(query, 8):
		if not ShoulderRig.is_small(hit["collider"] as CollisionObject3D):
			return "in %s" % (hit["collider"] as Node).get_path()
	var out: Array[RID] = [tamer().get_rid()]
	for i: int in 6:
		var ray := PhysicsRayQueryParameters3D.create(tamer().drawn_position() + Vector3(0.0, 1.45, 0.0), cam().global_position, 1, out)
		var seen: Dictionary = space.intersect_ray(ray)
		if seen.is_empty():
			break
		if not ShoulderRig.is_small(seen["collider"] as CollisionObject3D):
			return "behind %s" % (seen["collider"] as Node).get_path()
		out.append(seen["rid"])
	return ""


## Runs along the house fronts, between the trees and at the hedges, the view turning all the while.
func never_in_or_behind_something_solid() -> void:
	var bad: PackedStringArray = []
	var looks: int = 0
	var hidden: int = 0
	var lost: int = 0
	for from: Vector3 in [Vector3(-9.0, 0.0, 9.5), Vector3(9.0, 0.0, 9.0), Vector3(-15.5, 0.0, 8.0), Vector3(15.5, 0.0, -6.0), Vector3(-8.0, 0.0, -3.5), Vector3(4.0, 0.0, -12.0), Vector3(-15.0, 0.0, 15.5)]:
		await place(from)
		for i: int in 160:
			tamer().held = true
			tamer().held_push = Vector2.from_angle(i * 0.05)
			cam().rig.turn_by(Vector2(9.0, 0.0))
			await physics_frame
			await process_frame
			looks += 1
			if not on_screen(tamer().drawn_position() + Vector3(0.0, 1.15, 0.0), 0.0):
				lost += 1
			var why: String = blocked()
			# It eases closer: something may pass in front of the tamer for a moment, never for longer.
			hidden = hidden + 1 if why.begins_with("behind") else 0
			if hidden > 0 and hidden <= EASES_IN:
				continue
			if not why.is_empty() and not why in bad:
				bad.append(why)
	tamer().held = false
	tamer().held_push = Vector2.ZERO
	check(lost == 0, "and the tamer never leaves the picture (%d of %d looks)" % [lost, looks])
	check(bad.is_empty(), "in %d looks the camera is never in or behind something solid (%s)" % [looks, ", ".join(bad)])


## The view turned so that a wall is close behind it: it turns along the wall until there is room, the tamer in view.
func slides_along_a_wall() -> void:
	for spot: Array in [["the shop's side", Vector3(-3.9, 0.0, -7.0), -PI / 2.0], ["the shop's front", Vector3(-8.0, 0.0, -3.4), PI], ["the west hedge", Vector3(-16.9, 0.0, 3.0), -PI / 2.0]]:
		await place(spot[1])
		cam().rig.look(spot[2])
		await steps(5)
		var squeezed: float = cam().rig.open_share()
		await steps(240)
		print("%s: %.2f free, then %.2f" % [spot[0], squeezed, cam().rig.open_share()])
		check(cam().rig.open_share() > 0.6 and on_screen(tamer().drawn_position() + Vector3(0.0, 1.0, 0.0)), "at %s it slides round to where there is room (%.2f free)" % [spot[0], cam().rig.open_share()])


## Water is stopped by unseen walls (and the bridge's by thin rails): the camera looks over them from its whole way back.
func looks_over_water() -> void:
	var short: PackedStringArray = []
	for turn: int in 8:
		await place(Vector3(-2.5, 0.0, -33.0))
		cam().rig.look(TAU * turn / 8.0)
		await steps(40)
		if cam().rig.open_share() < 0.8:
			short.append("%d: %.2f" % [turn * 45, cam().rig.open_share()])
	check(short.is_empty(), "at the park's bridge the camera keeps its way back all the way round (%s)" % ", ".join(short))


func moves_smoothly() -> void:
	await place(Vector3(0.0, 0.0, 12.0))
	cam().set_process(false)
	var delta: float = 1.0 / STEPS_PER_SECOND
	var before: Vector3 = cam().global_position
	var speed: Vector3 = Vector3.ZERO
	var most_push: float = 0.0
	var most_turn: float = 0.0
	var yaw: float = cam().rig.yaw
	var first: bool = true
	for leg: Array in [[[], 0.3], [[StoryControls.UP], 1.6], [[], 1.0], [[StoryControls.UP, StoryControls.RIGHT], 1.4], [[StoryControls.DOWN], 1.4], [[], 1.0]]:
		for action: StringName in leg[0]:
			Input.action_press(action)
		for i: int in int(float(leg[1]) * STEPS_PER_SECOND):
			await physics_frame
			cam()._process(delta)
			var now: Vector3 = (cam().global_position - before) / delta
			if not first:
				if (now - speed).length() / delta > MOST_ACCELERATION:
					print("%s frame %d: %.0f m/s², open %.2f" % [leg, i, (now - speed).length() / delta, cam().rig.open_share()])
				most_push = maxf(most_push, (now - speed).length() / delta)
				most_turn = maxf(most_turn, absf(angle_difference(yaw, cam().rig.yaw)) / delta)
			first = false
			speed = now
			before = cam().global_position
			yaw = cam().rig.yaw
		for action: StringName in leg[0]:
			Input.action_release(action)
	cam().set_process(true)
	print("low camera: most %.1f m/s², %.0f degrees a second" % [most_push, rad_to_deg(most_turn)])
	check(most_push < MOST_ACCELERATION, "it never jerks (%.1f m/s²)" % most_push)
	check(rad_to_deg(most_turn) < MOST_TURN, "nor swings fast by itself (%.0f degrees a second)" % rad_to_deg(most_turn))
	check(absf(cam().global_rotation.z) < 0.001, "it never rolls")


func rooms_and_doors() -> void:
	var doors: BuildingDoors = screen().get_node("Doors") as BuildingDoors
	for name: String in BuildingList.NAMES:
		# A step in from the door: the walk below never goes back out through it.
		doors.start_inside(name, BuildingDoors.room_arrival(name) + Vector3(0.0, 0.0, -1.2), 0.0)
		await steps(3)
		var middle: Vector3 = BuildingList.room_origin(name)
		var half: Vector2 = BuildingList.room_size(name) / 2.0
		var out: int = 0
		for i: int in 200:
			cam().rig.turn_by(Vector2(12.0 if i % 100 < 50 else -12.0, 0.0))
			tamer().held = true
			tamer().held_push = Vector2.from_angle(i * 0.04) * 0.6
			await physics_frame
			await process_frame
			var at: Vector3 = cam().global_position - middle
			if absf(at.x) > half.x or at.z < -half.y:
				out += 1
		tamer().held = false
		tamer().held_push = Vector2.ZERO
		check(doors.trip == BuildingDoors.Trip.INSIDE, "the tamer is still in the %s" % name)
		check(out == 0, "in the %s it stays off the walls (%d frames past them)" % [name, out])
		check(absf(cam().rig.yaw) <= ShoulderRig.ROOM_YAW + 0.01, "and its back to the open front")
		for side: float in [-1.0, 1.0]:
			tamer().place_at(middle + Vector3(side * (half.x - 0.36), 0.0, half.y * 0.5), 0.0)
			cam().snap()
			await steps(40)
			check(cam().rig.open_share() > 0.8 and on_screen(tamer().drawn_position()), "in the %s with a wall close on the %s the view does not climb over the tamer (%.2f free)" % [name, "right" if side > 0.0 else "left", cam().rig.open_share()])
	# After a talk in a room it looks the way it did before.
	doors.start_inside("shop", BuildingDoors.room_arrival("shop") + Vector3(0.0, 0.0, -2.0), 0.0)
	await steps(5)
	cam().rig.look(0.2, 20.0)
	cam().talk_with = (screen().get_node("RoomLife") as RoomLife).keeper_of("shop")
	await steps(90)
	check(cam().global_position.y > 2.0, "talking in a room it stays over the furniture (%.2f m up)" % cam().global_position.y)
	cam().talk_with = null
	await steps(150)
	check(absf(cam().rig.yaw - 0.2) < 0.05 and absf(cam().rig.pitch - 20.0) < 1.5, "after the talk it looks as before (%.2f, %.0f)" % [cam().rig.yaw, cam().rig.pitch])
	cam().rig.look(0.0, -14.0)
	await steps(60)
	check(cam().global_position.y > 2.0, "looking up in a room too (%.2f m up)" % cam().global_position.y)
	doors._back_in_town()
	# Walks in at the shop's door and out again.
	var step: Array = doors.step_out_of(1)
	await place(step[0])
	await steps(40)
	Input.action_press(StoryControls.UP)
	for i: int in 400:
		await physics_frame
		if doors.trip == BuildingDoors.Trip.INSIDE:
			break
	Input.action_release(StoryControls.UP)
	check(doors.trip == BuildingDoors.Trip.INSIDE and absf(cam().rig.yaw) < 0.01, "walking in, it looks into the room (%d)" % doors.trip)
	Input.action_press(StoryControls.DOWN)
	for i: int in 400:
		await physics_frame
		if doors.trip == BuildingDoors.Trip.OUTSIDE:
			break
	await steps(30)
	check(doors.trip == BuildingDoors.Trip.OUTSIDE and absf(angle_difference(cam().rig.yaw, PI)) < 0.2, "coming out it stands behind the tamer, looking away from the door (%.2f)" % cam().rig.yaw)
	check(tamer().global_position.z > (step[0] as Vector3).z + 1.5, "and the stick held down goes on walking away")
	cam().rig.turn_by(Vector2(60.0, 0.0))
	var gone: float = tamer().global_position.z
	await steps(20)
	check(tamer().global_position.z > gone + 0.5, "also while the player turns the view (%.2f m)" % (tamer().global_position.z - gone))
	Input.action_release(StoryControls.DOWN)
	await steps(3)
	check(is_equal_approx(tamer().view_yaw, cam().rig.yaw), "let go, the stick means the view's way again out there too")
	# Walking north towards the camera when a door takes the tamer in: the stick held on goes on walking north.
	await place(Vector3(0.0, 0.0, 8.0))
	cam().rig.look(PI)
	Input.action_press(StoryControls.DOWN)
	await steps(10)
	doors.start_inside("shop", BuildingDoors.room_arrival("shop"), 0.0)
	await steps(50)
	check(doors.trip == BuildingDoors.Trip.INSIDE and tamer().global_position.z < BuildingList.room_origin("shop").z + BuildingList.room_size("shop").y / 2.0 - 0.5, "walking in backwards the tamer goes on into the room")
	Input.action_release(StoryControls.DOWN)
	await steps(3)
	check(is_equal_approx(tamer().view_yaw, cam().rig.yaw), "let go, the stick means the view's way again")
	doors._back_in_town()


func frames_a_talk() -> void:
	await place(Vector3(0.0, 0.0, 3.0))
	var other: StoryFigure = StoryFigure.make("someone", "girl", Color.WHITE)
	screen().get_node("World").add_child(other)
	for off: Vector2 in [Vector2(0.0, -1.4), Vector2(1.4, 0.0), Vector2(-1.0, 1.0)]:
		await place(Vector3(0.0, 0.0, 3.0))
		other.stand_at(Vector2(off.x, 3.0 + off.y))
		cam().talk_with = other
		await steps(120)
		var heads: Array[Vector3] = [tamer().drawn_position() + Vector3(0.0, 1.3, 0.0), other.global_position + Vector3(0.0, 1.3, 0.0)]
		var box_top: float = cam().get_viewport().get_visible_rect().size.y * 0.66
		for head: Vector3 in heads:
			check(on_screen(head) and cam().unproject_position(head).y < box_top, "talking to someone at %s both faces show over the box (%s)" % [off, cam().unproject_position(head)])
		check(cam().unproject_position(heads[0]).distance_to(cam().unproject_position(heads[1])) > 100.0, "and neither hides the other")
		cam().talk_with = null
		await steps(60)
	other.queue_free()


func gives_the_high_camera_back() -> void:
	await place(Vector3(0.0, 0.0, 5.0), 1.0)
	cam().set_style(FollowCamera.HIGH)
	await steps(2)
	check(tamer().view_yaw == 0.0 and cam().fov == FollowCamera.HIGH_FOV, "back at the high camera, up is north again")
	check(cam().global_transform.is_equal_approx(FollowCamera.place_for(tamer().drawn_position())), "at its own resting place (%s)" % cam().global_transform)
