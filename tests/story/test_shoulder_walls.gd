extends "res://tests/story/test_shoulder_camera.gd"
## The slow half of test_shoulder_camera.gd (the check stops a test after two minutes): the low camera is never in or
## behind something solid, stays in its room, comes out of a door without spinning, shows both people who talk, and goes
## on turning the player's way with a wall behind it.

## Beside a wall and in a corner of two: [name, the tamer's feet].
const WALL_SPOTS: Array[Array] = [["the shop's side", Vector3(-4.05, 0.0, -7.0)], ["the west hedge's corner", Vector3(-16.9, 0.0, 11.9)]]
## How far each push is asked to turn the view (radians), in steps of a 60th of a second.
const ASKED: float = 1.0


func run() -> void:
	await open_story()
	cam().set_style("a")
	await turns_on_past_walls()
	await never_in_or_behind_something_solid()
	await rooms_and_doors()
	await frames_a_talk()
	tidy()


## With a wall close behind it, a light, half or full push of the stick, the mouse or a finger, on Slow too, turns the
## view as far as it asks for, either way: the slide along the wall must not push back. Let go, the tamer comes back
## into the picture. The steps are taken here, not waited for: there are many.
func turns_on_past_walls() -> void:
	var settings: GameSettings = GameAudio.of(root).settings
	var was: float = settings.view_speed
	for spot: Array in WALL_SPOTS:
		await place(spot[1])
		var towards: float = _tightest()
		cam().set_process(false)
		for speed: float in [0.6, 1.0]:
			settings.view_speed = speed
			for push: float in [0.35, 0.6, 1.0]:
				for by: String in ["stick", "mouse", "finger"]:
					for side: float in [-1.0, 1.0]:
						_turns_on(spot[0], towards, by, push, speed, side)
		settings.view_speed = was
		cam().set_process(true)


## The way to look (yaw) with the least room behind it, from where the tamer stands.
func _tightest() -> float:
	var best: float = 0.0
	var least: float = 1.0
	for i: int in 48:
		cam().snap()
		cam().rig.look(TAU * i / 48.0, 9.0)
		cam().rig.advance(1.0 / STEPS_PER_SECOND)
		if cam().rig.open_share() < least:
			least = cam().rig.open_share()
			best = cam().rig.yaw
	check(least < ShoulderRig.SLIDE_STEERED, "there is a wall close behind it to turn past (%.2f free)" % least)
	return best


func _turns_on(place_name: String, towards: float, by: String, push: float, speed: float, side: float) -> void:
	var rig: ShoulderRig = cam().rig
	var what: String = "at %s, the %s pushed %.2f to the %s at speed %.1f" % [place_name, by, push, "right" if side > 0.0 else "left", speed]
	cam().snap()
	rig.look(towards + side * ASKED * 0.5, 9.0)
	for i: int in 5:
		rig.advance(1.0 / STEPS_PER_SECOND)
	# The stick's own turn a step; the mouse and the finger are moved as fast as that, a whole unit every so often.
	var a_step: float = push * push * ShoulderRig.STICK_SPEED.x * speed / STEPS_PER_SECOND
	var units: float = a_step / (ShoulderRig.DRAG_TURN * speed)
	var at: Vector2 = screen().get_viewport().get_visible_rect().size * Vector2(0.6, 0.5)
	if by != "stick":
		_hand(by, at, true)
	var turned: float = 0.0
	var before: float = rig.yaw
	var moved: float = 0.0
	for i: int in ceili(ASKED / a_step):
		if by == "stick":
			rig.stick = Vector2(push * side, 0.0)
			rig.turn_speed = speed
			rig.advance(1.0 / STEPS_PER_SECOND)
		else:
			var now: float = roundf(units * (i + 1))
			if now > moved:
				_hand_moves(by, at, Vector2((now - moved) * side, 0.0))
				moved = now
			cam()._process(1.0 / STEPS_PER_SECOND)
		turned -= angle_difference(before, rig.yaw) * side
		before = rig.yaw
	check(turned > ASKED * 0.8, "%s, the view turns on (%.2f of %.2f)" % [what, turned, ASKED])
	if by != "stick":
		_hand(by, at, false)
	for i: int in 240:
		cam()._process(1.0 / STEPS_PER_SECOND)
	check(rig.open_share() > 0.6 and on_screen(tamer().drawn_position() + Vector3(0.0, 1.0, 0.0)), "%s, then let go, the tamer is back in the picture (%.2f free)" % [what, rig.open_share()])


## A finger or the mouse's left button goes down or up at `at`, heard at once.
func _hand(by: String, at: Vector2, down: bool) -> void:
	if by == "finger":
		var touch := InputEventScreenTouch.new()
		touch.index = 3
		touch.position = at
		touch.pressed = down
		root.push_input(touch, true)
		return
	var button := InputEventMouseButton.new()
	button.button_index = MOUSE_BUTTON_LEFT
	button.button_mask = MOUSE_BUTTON_MASK_LEFT if down else 0
	button.pressed = down
	button.position = at
	root.push_input(button, true)


func _hand_moves(by: String, at: Vector2, units: Vector2) -> void:
	if by == "finger":
		var slid := InputEventScreenDrag.new()
		slid.index = 3
		slid.position = at
		slid.relative = units
		root.push_input(slid, true)
		return
	var move := InputEventMouseMotion.new()
	move.button_mask = MOUSE_BUTTON_MASK_LEFT
	move.position = at
	move.relative = units
	root.push_input(move, true)
