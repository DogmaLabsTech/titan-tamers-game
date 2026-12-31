class_name StoryControls
extends RefCounted
## Walking input for Story Mode: WASD and the arrow keys, the controller's left stick and d-pad, and
## the on-screen stick (TouchStick). Keys run; Shift held walks (a stick walks or runs by how far
## it is pushed; the controller's left shoulder held walks too). B, or the controller's Y, gets on and off the bike (on touch screens: RideButton).
## The shared actions in project.godot (ui_left/right/up/down) have no WASD and a 0.5 stick deadzone,
## too coarse for walking. So Story Mode adds its own
## story_move_* actions to the running game's input map.

const LEFT: StringName = &"story_move_left"
const RIGHT: StringName = &"story_move_right"
const UP: StringName = &"story_move_up"
const DOWN: StringName = &"story_move_down"
## Held: walk instead of run (Shift, or the controller's left shoulder for d-pad players).
const WALK_SLOW: StringName = &"story_walk"
## Pressed: get on the bike, or off it.
const RIDE: StringName = &"story_ride"
const DEADZONE: float = 0.2

## Action -> [keys, d-pad button, left-stick direction].
const MAP: Dictionary[StringName, Array] = {
	LEFT: [[KEY_A, KEY_LEFT], JOY_BUTTON_DPAD_LEFT, [JOY_AXIS_LEFT_X, -1.0]],
	RIGHT: [[KEY_D, KEY_RIGHT], JOY_BUTTON_DPAD_RIGHT, [JOY_AXIS_LEFT_X, 1.0]],
	UP: [[KEY_W, KEY_UP], JOY_BUTTON_DPAD_UP, [JOY_AXIS_LEFT_Y, -1.0]],
	DOWN: [[KEY_S, KEY_DOWN], JOY_BUTTON_DPAD_DOWN, [JOY_AXIS_LEFT_Y, 1.0]],
}


## Action -> [keys, controller button or -1]: actions that are only pressed or held.
const BUTTONS: Dictionary[StringName, Array] = {
	WALK_SLOW: [[KEY_SHIFT], JOY_BUTTON_LEFT_SHOULDER],
	RIDE: [[KEY_B], JOY_BUTTON_Y],
}


## Adds the story actions once per run (later calls change nothing).
static func ensure_actions() -> void:
	for action: StringName in BUTTONS:
		if InputMap.has_action(action):
			continue
		InputMap.add_action(action)
		var keys_and_button: Array = BUTTONS[action]
		for key: int in keys_and_button[0]:
			var k := InputEventKey.new()
			k.physical_keycode = key as Key
			InputMap.action_add_event(action, k)
		if int(keys_and_button[1]) >= 0:
			var b := InputEventJoypadButton.new()
			b.button_index = int(keys_and_button[1]) as JoyButton
			b.device = -1
			InputMap.action_add_event(action, b)
	for action: StringName in MAP:
		if InputMap.has_action(action):
			continue
		InputMap.add_action(action, DEADZONE)
		var spec: Array = MAP[action]
		for key: int in spec[0]:
			var k := InputEventKey.new()
			k.physical_keycode = key as Key
			InputMap.action_add_event(action, k)
		var b := InputEventJoypadButton.new()
		b.button_index = int(spec[1]) as JoyButton
		b.device = -1
		InputMap.action_add_event(action, b)
		var axis: Array = spec[2]
		var m := InputEventJoypadMotion.new()
		m.axis = int(axis[0]) as JoyAxis
		m.axis_value = float(axis[1])
		m.device = -1
		InputMap.action_add_event(action, m)
	PadLayout.fit()


## Where the player wants to walk on the ground: x east, y south (towards the camera), length 0 to 1.
## Keys, controller and the on-screen stick add up; the result never goes past full speed.
static func walk_vector(stick: Vector2) -> Vector2:
	var keys_and_pad: Vector2 = Input.get_vector(LEFT, RIGHT, UP, DOWN)
	return (keys_and_pad + stick).limit_length(1.0)


## True while the player holds the walk key (Shift or the left shoulder): the tamer walks, never runs.
static func walk_held() -> bool:
	return Input.is_action_pressed(WALK_SLOW)
