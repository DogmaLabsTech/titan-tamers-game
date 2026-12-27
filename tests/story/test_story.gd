extends GameTest
## Story Mode opens in the town; the tamer walks by keyboard (WASD and arrows), controller (left
## stick) and the on-screen stick; houses, trees, the hedge and the closed gate stop it; it never
## leaves the town or falls through the ground; the camera follows smoothly; a house or tree in
## front of the tamer fades; Space or A never presses Back; Back still works and the tamer stands
## still while the screen fades away.

## Physics steps per second (Godot's default; the tests count steps, not seconds).
const STEPS_PER_SECOND: int = 60
const SIZES: Array[Vector2i] = [Vector2i(1366, 1024), Vector2i(1920, 1080)]
## A frame shorter than this may land on (almost) the same instant as the one before, so the camera
## may rightly not move in it. A camera that moves only on physics steps (every 16.7 ms) stands
## still in longer frames too.
const MIN_FRAME_USEC: int = 3000

var router: GameRouter


func run() -> void:
	# Checks the high camera (how it follows, what it fades) and steers by the compass; test_shoulder_camera walks with the low one.
	FollowCamera.opens_with = FollowCamera.HIGH
	router = GameRouter.of(root)
	await router.go("story")
	await settle()
	check(screen() != null, "Story Mode opens its own screen (got %s)" % current_scene)
	if screen() == null:
		return
	opens_in_the_town()
	await walks_by_keyboard()
	await walks_by_controller()
	await walks_by_touch_stick()
	await stick_lets_go_without_a_release()
	await mouse_does_not_drive_the_stick()
	await stick_shows_only_for_touch()
	await house_wall_stops_the_tamer()
	await tree_stops_the_tamer()
	await never_leaves_the_town()
	await falls_back_to_the_start()
	await camera_follows_smoothly()
	camera_easing_never_overshoots()
	await blockers_fade()
	await accept_never_presses_back()
	for size: Vector2i in SIZES:
		await check_layout(size)
	await cancel_stays_in_story_mode()
	for how: String in ["tap", "click"]:
		await router.go("story")
		await settle()
		await quit_by_pointer(how)
	await router.go("story")
	await settle()
	await stands_still_while_leaving()


func screen() -> StoryScreen:
	return current_scene as StoryScreen


func tamer() -> Tamer:
	return screen().tamer()


func steps(count: int) -> void:
	for i: int in count:
		await physics_frame


## Puts the tamer at `feet` and lets it settle on the ground.
func place(feet: Vector3) -> void:
	tamer().place_at(feet)
	screen().camera().snap()
	await steps(3)


## Holds `down` for `count` physics steps, then sends `up` and lets the tamer come to a stop.
func hold(down: InputEvent, up: InputEvent, count: int) -> void:
	await send(down)
	await steps(count)
	await send(up)
	await steps(30)


func key(code: Key, pressed: bool) -> InputEventKey:
	var k := InputEventKey.new()
	k.physical_keycode = code
	k.keycode = code
	k.pressed = pressed
	return k


func stick_tilt(axis: JoyAxis, value: float) -> InputEventJoypadMotion:
	var m := InputEventJoypadMotion.new()
	m.axis = axis
	m.axis_value = value
	return m


func opens_in_the_town() -> void:
	var at: Vector3 = tamer().global_position
	check(at.distance_to(TownLayout.START) < 0.2, "the tamer starts at the town's start (got %s)" % at)
	check(root.get_camera_3d() == screen().camera(), "the follow camera is the one in use")
	check(screen().get_node("World/Houses").get_child_count() == TownLayout.HOUSES.size(), "the town has its houses")
	check(screen().get_node_or_null("World/Gate") != null, "the town has its gate")
	for house: Array in TownLayout.HOUSES:
		check(float(house[2]) in [0.0, 180.0], "every house is turned 0 or 180 degrees (SeeThrough's box)")


func walks_by_keyboard() -> void:
	for code: Key in [KEY_W, KEY_UP]:
		await place(TownLayout.START)
		await hold(key(code, true), key(code, false), 40)
		var moved: Vector3 = tamer().global_position - TownLayout.START
		check(moved.z < -2.0, "%s walks north (moved %s)" % [OS.get_keycode_string(code), moved])
		check(absf(moved.x) < 0.1, "%s walks straight (moved %s)" % [OS.get_keycode_string(code), moved])
	var sideways: Dictionary[Key, float] = {KEY_A: -1.0, KEY_D: 1.0, KEY_LEFT: -1.0, KEY_RIGHT: 1.0}
	for code: Key in sideways:
		await place(TownLayout.START)
		await hold(key(code, true), key(code, false), 30)
		var moved: Vector3 = tamer().global_position - TownLayout.START
		check(moved.x * sideways[code] > 1.5, "%s walks sideways (moved %s)" % [OS.get_keycode_string(code), moved])
	# Facing north, S first turns round on the spot (Tamer.TURN_TIME), then walks.
	await place(TownLayout.START)
	await hold(key(KEY_S, true), key(KEY_S, false), 20 + ceili(Tamer.TURN_TIME * 60.0))
	check(tamer().global_position.z > TownLayout.START.z + 1.0, "S walks south")
	# It stands still once the key is let go and its stop has played out (the captured stop brakes
	# gently to the end, a centimetre in its last third of a second: Tamer.STOP_BRAKE).
	await steps(ceili(Tamer.STOP_TIME * 60.0))
	var still: Vector3 = tamer().global_position
	await steps(20)
	check(tamer().global_position.distance_to(still) < 0.01, "the tamer stops when the key is let go")


func walks_by_controller() -> void:
	await place(TownLayout.START)
	await hold(stick_tilt(JOY_AXIS_LEFT_Y, -1.0), stick_tilt(JOY_AXIS_LEFT_Y, 0.0), 40)
	var moved: Vector3 = tamer().global_position - TownLayout.START
	check(moved.z < -2.0, "the left stick walks north (moved %s)" % moved)
	await place(TownLayout.START)
	await hold(stick_tilt(JOY_AXIS_LEFT_X, 0.6), stick_tilt(JOY_AXIS_LEFT_X, 0.0), 40)
	moved = tamer().global_position - TownLayout.START
	check(moved.x > 1.0, "a half-tilted stick walks east (moved %s)" % moved)
	await place(TownLayout.START)
	await hold(stick_tilt(JOY_AXIS_LEFT_X, 0.1), stick_tilt(JOY_AXIS_LEFT_X, 0.0), 40)
	moved = tamer().global_position - TownLayout.START
	check(moved.length() < 0.05, "a resting stick's wobble does not walk (moved %s)" % moved)
	await place(TownLayout.START)
	var pad := InputEventJoypadButton.new()
	pad.button_index = JOY_BUTTON_DPAD_UP
	pad.pressed = true
	var pad_up := InputEventJoypadButton.new()
	pad_up.button_index = JOY_BUTTON_DPAD_UP
	await hold(pad, pad_up, 40)
	check(tamer().global_position.z < TownLayout.START.z - 2.0, "the d-pad walks north")


## A point in the stick's own units, in window pixels (what a finger sends).
func window_point(local: Vector2) -> Vector2:
	var stick: TouchStick = screen().stick()
	return root.get_final_transform() * stick.get_global_transform_with_canvas() * local


func finger(at_local: Vector2, pressed: bool) -> InputEventScreenTouch:
	var t := InputEventScreenTouch.new()
	t.position = window_point(at_local)
	t.pressed = pressed
	return t


func finger_slide(to_local: Vector2) -> InputEventScreenDrag:
	var d := InputEventScreenDrag.new()
	d.position = window_point(to_local)
	return d


## Puts a finger down at `from`, slides it to `to`, holds for `count` steps and lets go.
func swipe_and_hold(from: Vector2, to: Vector2, count: int) -> void:
	await send(finger(from, true))
	await send(finger_slide(to))
	await steps(count)
	await send(finger(to, false))
	await steps(30)


func walks_by_touch_stick() -> void:
	var stick: TouchStick = screen().stick()
	var at: Vector2 = stick.rest_middle()
	await place(TownLayout.START)
	await swipe_and_hold(at, at + Vector2(0.0, -TouchStick.RADIUS), 40)
	var moved: Vector3 = tamer().global_position - TownLayout.START
	check(moved.z < -2.0, "sliding the on-screen stick up walks north (moved %s)" % moved)
	check(stick.vector == Vector2.ZERO and not stick.is_held(), "letting go of the stick stops it")
	await place(TownLayout.START)
	await swipe_and_hold(at, at + Vector2(TouchStick.RADIUS * 0.5, 0.0), 40)
	moved = tamer().global_position - TownLayout.START
	check(moved.x > 1.0, "sliding it halfway right walks east (moved %s)" % moved)
	# A finger on the right half of the screen is not the stick.
	var right_side := Vector2(stick.size.x * 0.8, stick.size.y * 0.7)
	await place(TownLayout.START)
	await swipe_and_hold(right_side, right_side + Vector2(0.0, -TouchStick.RADIUS), 40)
	moved = tamer().global_position - TownLayout.START
	check(moved.length() < 0.05, "a finger on the right half does not walk (moved %s)" % moved)


## A held stick lets go when the app or window loses focus, or the touch is cancelled.
func stick_lets_go_without_a_release() -> void:
	var stick: TouchStick = screen().stick()
	var at: Vector2 = stick.rest_middle()
	for what: int in [Node.NOTIFICATION_APPLICATION_FOCUS_OUT, Node.NOTIFICATION_WM_WINDOW_FOCUS_OUT]:
		await send(finger(at, true))
		await send(finger_slide(at + Vector2(0.0, -TouchStick.RADIUS)))
		stick.notification(what)
		check(not stick.is_held() and stick.vector == Vector2.ZERO, "the stick lets go when focus is lost (%d)" % what)
	await send(finger(at, true))
	await send(finger_slide(at + Vector2(0.0, -TouchStick.RADIUS)))
	var cancel: InputEventScreenTouch = finger(at, false)
	cancel.canceled = true
	await send(cancel)
	check(not stick.is_held(), "the stick lets go when the touch is cancelled")


## Godot copies mouse clicks as touches; a mouse drag must not walk the tamer.
func mouse_does_not_drive_the_stick() -> void:
	var stick: TouchStick = screen().stick()
	var at: Vector2 = window_point(stick.rest_middle())
	await place(TownLayout.START)
	var press := InputEventMouseButton.new()
	press.button_index = MOUSE_BUTTON_LEFT
	press.position = at
	press.pressed = true
	await send(press)
	var slide := InputEventMouseMotion.new()
	slide.position = at + Vector2(0.0, -TouchStick.RADIUS)
	slide.relative = Vector2(0.0, -TouchStick.RADIUS)
	slide.button_mask = MOUSE_BUTTON_MASK_LEFT
	await send(slide)
	await steps(40)
	var release := InputEventMouseButton.new()
	release.button_index = MOUSE_BUTTON_LEFT
	release.position = slide.position
	await send(release)
	var moved: Vector3 = tamer().global_position - TownLayout.START
	check(moved.length() < 0.05, "a mouse drag does not walk the tamer (moved %s)" % moved)
	# The copied touches Godot makes from a mouse carry the emulation device id: they are skipped.
	var copied: InputEventScreenTouch = finger(stick.rest_middle(), true)
	copied.device = InputEvent.DEVICE_ID_EMULATION
	await send(copied)
	check(not stick.is_held(), "a touch copied from the mouse does not take the stick")
	copied.pressed = false
	await send(copied)


func stick_shows_only_for_touch() -> void:
	var stick: TouchStick = screen().stick()
	await send(key(KEY_W, true))
	await send(key(KEY_W, false))
	check(not stick.visible, "the on-screen stick hides when a key is used")
	var at: Vector2 = stick.rest_middle()
	await send(finger(at, true))
	await send(finger(at, false))
	check(stick.visible, "the on-screen stick shows after a touch")
	await send(stick_tilt(JOY_AXIS_LEFT_X, 1.0))
	await send(stick_tilt(JOY_AXIS_LEFT_X, 0.0))
	check(not stick.visible, "the on-screen stick hides when a controller is used")


## Walks north into the first house's south wall from just below it.
func house_wall_stops_the_tamer() -> void:
	var house: Array = TownLayout.HOUSES[0]
	var box: AABB = TownLayout.house_box(0)
	var from := Vector3(box.get_center().x - 1.0, 0.0, box.end.z + 2.0)
	await place(from)
	await hold(key(KEY_W, true), key(KEY_W, false), 90)
	var at: Vector3 = tamer().global_position
	var wall: float = box.end.z
	check(at.z >= wall + 0.3, "the tamer stops at the house's wall (at z %.2f, wall at %.2f)" % [at.z, wall])
	check(at.z < wall + 0.6, "the tamer walked right up to the wall (at z %.2f, wall at %.2f)" % [at.z, wall])


func tree_stops_the_tamer() -> void:
	var tree: Vector3 = TownLayout.TREES[0]
	await place(tree + Vector3(0.0, 0.0, 3.0))
	await hold(key(KEY_W, true), key(KEY_W, false), 90)
	var gap: float = Vector2(tamer().global_position.x - tree.x, tamer().global_position.z - tree.z).length()
	check(gap >= TownLayout.TREE_RADIUS + 0.3, "the tamer does not walk through a tree (%.2f m from its middle)" % gap)


## Walks for 1.5 s (7 m) in eight directions from 4 m inside the hedge (and north to the gate, held
## shut: an open gate leads on into the wild area, tests/story/test_wild_gate.gd); the tamer stays inside
## the hedge and on the ground the whole way.
func never_leaves_the_town() -> void:
	var gate: Gate = screen().get_node("World/Gate") as Gate
	gate.keep_closed = true
	var inner: float = TownLayout.HALF - TownLayout.HEDGE_THICKNESS / 2.0
	var near: float = TownLayout.HALF - 4.0
	var walks: Array[Array] = [
		[Vector3(0.0, 0.0, -near), [KEY_W]], [Vector3(0.0, 0.0, near), [KEY_S]],
		[Vector3(-near, 0.0, -1.0), [KEY_A]], [Vector3(near, 0.0, -1.0), [KEY_D]],
		[Vector3(-near, 0.0, near), [KEY_A, KEY_S]], [Vector3(near, 0.0, near), [KEY_D, KEY_S]],
		[Vector3(near, 0.0, -near + 2.0), [KEY_D, KEY_W]], [Vector3(-near, 0.0, -near + 2.0), [KEY_A, KEY_W]],
	]
	var lowest: float = 0.0
	var furthest: float = 0.0
	for walk: Array in walks:
		await place(walk[0])
		for code: Key in walk[1]:
			await send(key(code, true))
		for i: int in STEPS_PER_SECOND * 3 / 2:
			await physics_frame
			var at: Vector3 = tamer().global_position
			lowest = minf(lowest, at.y)
			furthest = maxf(furthest, maxf(absf(at.x), absf(at.z)))
		for code: Key in walk[1]:
			await send(key(code, false))
	check(furthest < inner, "the tamer stays inside the hedge (got %.2f m out, hedge at %.2f)" % [furthest, inner])
	check(lowest > -0.1, "the tamer never sinks into the ground (lowest %.2f)" % lowest)
	# The walk north ended at the closed gate.
	await place(Vector3(0.0, 0.0, -near))
	await hold(key(KEY_W, true), key(KEY_W, false), STEPS_PER_SECOND * 3 / 2)
	var gate_face: float = TownLayout.GATE_POSITION.z + TownLayout.GATE_SIZE.z / 2.0
	check(tamer().global_position.z > gate_face, "the closed gate stops the tamer (at z %.2f)" % tamer().global_position.z)
	gate.keep_closed = false


## If the tamer ever ends up below the ground, it goes back to the start, and the camera with it.
func falls_back_to_the_start() -> void:
	await place(TownLayout.START)
	tamer().global_position = Vector3(5.0, -20.0, 5.0)
	await steps(3)
	check(tamer().global_position.distance_to(TownLayout.START) < 0.3, "a fallen tamer is back at the start (got %s)" % tamer().global_position)
	var resting: Vector3 = FollowCamera.place_for(TownLayout.START).origin
	check(screen().camera().global_position.distance_to(resting) < 0.5, "the camera jumped back with it")


## While walking north at a steady pace the camera moves north every frame (not only on physics
## steps), never back (a jitter), never in a jump, and does not turn. After the tamer stops it settles at its resting place.
func camera_follows_smoothly() -> void:
	var cam: FollowCamera = screen().camera()
	await place(Vector3(0.0, 0.0, 12.0))
	var facing: Basis = cam.global_basis
	await send(key(KEY_W, true))
	await steps(20)
	var last_z: float = cam.global_position.z
	var last_time: int = Time.get_ticks_usec()
	var back_steps: int = 0
	var still_frames: int = 0
	var biggest: float = 0.0
	var frames: int = 0
	for i: int in 60:
		await process_frame
		var z: float = cam.global_position.z
		var now: int = Time.get_ticks_usec()
		if z > last_z + 0.0001:
			back_steps += 1
		elif z >= last_z and now - last_time >= MIN_FRAME_USEC:
			still_frames += 1
		biggest = maxf(biggest, last_z - z)
		last_z = z
		last_time = now
		frames += 1
	await send(key(KEY_W, false))
	check(back_steps == 0, "the camera never steps back while walking (%d back steps in %d frames)" % [back_steps, frames])
	check(still_frames == 0, "the camera moves on every frame, not only on physics steps (%d still frames of %d)" % [still_frames, frames])
	check(biggest < Tamer.SPEED * 0.1, "the camera never jumps (biggest move in a frame %.3f m)" % biggest)
	check(cam.global_basis.is_equal_approx(facing), "the camera does not turn while following")
	# It looks ahead the way the tamer walks (tests/story/test_camera_feel.gd), never further than that.
	var ahead: float = tamer().drawn_position().z + FollowCamera.OFFSET.z * cam.pull() - cam.global_position.z
	check(ahead <= FollowCamera.LEAD_MAX + 0.01, "the camera runs ahead of the tamer at most its look-ahead (%.2f m)" % ahead)
	# Two seconds after the stop move (Tamer.STOP_TIME) has brought the tamer to a stand.
	await steps(ceili(Tamer.STOP_TIME * STEPS_PER_SECOND) + STEPS_PER_SECOND * 2)
	await wait_frames(30)
	var resting: Vector3 = tamer().drawn_position() + FollowCamera.OFFSET
	check(cam.global_position.distance_to(resting) < 0.1, "the camera settles behind the tamer (%.2f m off)" % cam.global_position.distance_to(resting))


## The easing (a spring with no bounce) approaches its goal from rest and never passes it, even
## after a long frame.
func camera_easing_never_overshoots() -> void:
	var goal := Vector3(0.0, 0.0, -10.0)
	for delta: float in [1.0 / 120.0, 1.0 / 60.0, 1.0 / 30.0, 0.5, 2.0]:
		var at: Vector3 = Vector3.ZERO
		var speed: Vector3 = Vector3.ZERO
		for i: int in 50:
			var next: Array[Vector3] = FollowCamera.spring(at, speed, goal, delta)
			check(next[0].z <= at.z + 0.00001 and next[0].z >= goal.z - 0.00001, "easing with %.3f s frames stays between start and goal" % delta)
			at = next[0]
			speed = next[1]


## A house or tree between the camera and the tamer fades; once the tamer walks clear it is solid
## again. One that is not in the way never fades.
func blockers_fade() -> void:
	var fader: SeeThrough = screen().see_through()
	var houses: Node = screen().get_node("World/Houses")
	var house: Vector3 = TownLayout.HOUSES[0][1]
	# A material the model already had on top must come back after the fade.
	var model: MeshInstance3D = houses.get_child(0).find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D
	var zorblax := StandardMaterial3D.new()
	model.set_surface_override_material(0, zorblax)
	var north_wall: float = TownLayout.house_box(0).position.z
	await place(Vector3(house.x - 0.5, 0.0, north_wall - 0.5))
	await steps(STEPS_PER_SECOND)
	check(fader.fade_of(houses.get_child(0)) > 0.5, "a house in front of the tamer fades (%.2f)" % fader.fade_of(houses.get_child(0)))
	check(fader.fade_of(houses.get_child(1)) == 0.0, "a house that is not in the way stays solid")
	check(drawn_see_through(houses.get_child(0)), "the faded house is drawn see-through")
	await place(Vector3(house.x - 0.5, 0.0, TownLayout.house_box(0).end.z + 1.5))
	await steps(STEPS_PER_SECOND)
	check(fader.fade_of(houses.get_child(0)) == 0.0, "the house is solid again once the tamer is clear (%.2f)" % fader.fade_of(houses.get_child(0)))
	check(not drawn_see_through(houses.get_child(0)), "the house is drawn with its own materials again")
	check(model.get_surface_override_material(0) == zorblax, "the house's own override material is back after the fade")
	model.set_surface_override_material(0, null)
	var tree: Vector3 = TownLayout.TREES[0]
	await place(tree + Vector3(0.0, 0.0, -(TownLayout.TREE_RADIUS + 0.5)))
	await steps(STEPS_PER_SECOND)
	var tree_node: Node = screen().get_node("World/Trees").get_child(0)
	check(fader.fade_of(tree_node) > 0.5, "a tree crown in front of the tamer fades (%.2f)" % fader.fade_of(tree_node))
	await place(TownLayout.START)
	await steps(STEPS_PER_SECOND)


## True when every surface of the model under `node` is drawn by its faded twin, fully cut away: pixels
## left out by the cutaway shader, never blended as a see-through sheet.
func drawn_see_through(node: Node) -> bool:
	var meshes: Array[Node] = node.find_children("*", "MeshInstance3D", true, false)
	if meshes.is_empty():
		return false
	for found: Node in meshes:
		var shape: MeshInstance3D = found as MeshInstance3D
		if shape.name == BuildingList.SHADOW_NODE:
			continue  # A shadow-only copy (BuildingList.cheap_shadows) is never drawn in colour.
		for i: int in shape.mesh.get_surface_count():
			var m: ShaderMaterial = shape.get_surface_override_material(i) as ShaderMaterial
			if m == null or not m.shader.resource_path.get_file().begins_with("see_through") or float(m.get_shader_parameter(&"fade")) < 0.95:
				return false
	return true


## With a keyboard or controller in use nothing on the screen takes the highlight here, so Space, Enter and A
## do not leave Story Mode while walking.
func accept_never_presses_back() -> void:
	await send(key(KEY_W, true))
	await send(key(KEY_W, false))
	await wait_frames(4)
	check(root.gui_get_focus_owner() == null, "nothing takes the highlight in Story Mode (got %s)" % root.gui_get_focus_owner())
	await press_key(KEY_SPACE)
	await press_key(KEY_ENTER)
	await press_button(JOY_BUTTON_A)
	await settle()
	check(router.current == "story", "Space, Enter and A do not leave Story Mode (got %s)" % router.current)


## While Back fades the screen away, held keys no longer walk the tamer.
func stands_still_while_leaving() -> void:
	await place(TownLayout.START)
	router.fade_time = 0.3
	await send(key(KEY_W, true))
	await steps(10)
	router.back()
	await steps(1)
	var walker: Tamer = tamer()
	var at: Vector3 = walker.global_position
	await steps(10)
	check(router.is_busy(), "the fade is still running")
	check(walker.global_position.distance_to(at) < 0.001, "the tamer stands still while the screen fades (moved %.3f m)" % walker.global_position.distance_to(at))
	await send(key(KEY_W, false))
	await settle()
	router.fade_time = 0.0
	check(router.current == GameRouter.MENU, "Back reaches the menu after the fade")


## The stick's touch area and resting place fit the screen and stay clear of Pause.
func check_layout(size: Vector2i) -> void:
	root.size = size
	await wait_frames(3)
	var stick: TouchStick = screen().stick()
	var screen_rect := Rect2(Vector2.ZERO, stick.size)
	var rest := Rect2(stick.rest_middle() - Vector2.ONE * TouchStick.RADIUS, Vector2.ONE * TouchStick.RADIUS * 2.0)
	check(screen_rect.encloses(rest), "at %s the resting stick is fully on screen" % size)
	check(stick.area().has_point(stick.rest_middle()), "at %s the resting stick is in the touch area" % size)
	var pause: Control = (screen().get_node("PauseMenu") as PauseMenu).button
	check(not stick.area().intersects(pause.get_rect()), "at %s the touch area keeps clear of Pause" % size)
	root.size = BASE_SIZE
	await wait_frames(3)


## There is no Back on the screen: a finger leaves by Pause, a mouse player by Escape, then Quit to menu,
## also right after the keyboard was used.
func quit_by_pointer(how: String) -> void:
	await send(key(KEY_W, true))
	await send(key(KEY_W, false))
	check(screen().find_child(ScreenKit.BACK_BUTTON_NAME, true, false) == null, "Story Mode has no Back button")
	var press: Callable = tap if how == "tap" else click
	var pause: PauseMenu = screen().get_node("PauseMenu") as PauseMenu
	if how == "tap":
		await tap_pause(pause.button)
	else:
		await press_key(KEY_ESCAPE)
	check(pause.is_open(), "the menu opens (%s)" % how)
	await create_timer(0.8).timeout  # The cards spring into place first.
	await press.call(pause.main_button("MainMenu"))
	await settle()
	check(router.current == GameRouter.MENU, "a %s on Quit to menu goes to the menu (got %s)" % [how, router.current])


## Escape opens the pause menu (scripts/game/pause_menu.gd) and stays in Story Mode; Backspace
## and the controller's B do nothing while walking (tests/story/test_b_stays_in_story.gd has the rest).
func cancel_stays_in_story_mode() -> void:
	await press_key(KEY_ESCAPE)
	await settle()
	var pause: PauseMenu = current_scene.get_node_or_null("PauseMenu") as PauseMenu if current_scene != null else null
	check(router.current == "story" and pause != null and pause.is_open(), "Escape opens the pause menu (got %s)" % router.current)
	await press_key(KEY_ESCAPE)
	check(pause != null and not pause.is_open() and not paused, "Escape again closes it")
	await press_key(KEY_BACKSPACE)
	await press_button(JOY_BUTTON_B)
	await settle()
	check(router.current == "story", "Backspace and B stay in Story Mode (got %s)" % router.current)
