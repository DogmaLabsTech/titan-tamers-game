class_name MapView
extends Control
## The painted board of the map page: the island on its sea (assets/game/map/board.gdshader), which slides and grows.
##   view.to_board(spot)         where a spot of the map (0 to 1 across and down, GamePlaces "map") is on the board
##   view.whole()                the whole island
##   view.look_at_spot(spot, near)  glides to a spot; near: 1 is the whole island, NEAREST the closest
## A finger or the mouse drags it, two fingers or the wheel make it grow round where they are; a controller's right
## stick slides it and its triggers grow it (ACTIONS; on the keyboard + and -). It never leaves the island.
## `dragged` is true while (and just after) a finger or the mouse moves it, so a place under it is not pressed.

const ASPECT: float = 1.5
const NEAREST: float = 2.7
## The room round the island when all of it shows (shares of the map's height).
const ROOM: Vector2 = Vector2(0.09, 0.11)
## A finger that moves less than this (pixels) is a tap.
const TAP: float = 14.0
const GLIDE: float = 7.0
const WHEEL: float = 1.18
const STICK_SPEED: float = 900.0
const GROW_SPEED: float = 2.2
## Action -> its keys, controller sticks and triggers ([axis, direction]).
const ACTIONS: Dictionary[StringName, Dictionary] = {
	&"map_near": {"keys": [KEY_EQUAL, KEY_PLUS, KEY_KP_ADD], "axis": [JOY_AXIS_TRIGGER_RIGHT, 1.0]},
	&"map_far": {"keys": [KEY_MINUS, KEY_KP_SUBTRACT], "axis": [JOY_AXIS_TRIGGER_LEFT, 1.0]},
	&"map_left": {"keys": [KEY_A], "axis": [JOY_AXIS_RIGHT_X, -1.0]},
	&"map_right": {"keys": [KEY_D], "axis": [JOY_AXIS_RIGHT_X, 1.0]},
	&"map_up": {"keys": [KEY_W], "axis": [JOY_AXIS_RIGHT_Y, -1.0]},
	&"map_down": {"keys": [KEY_S], "axis": [JOY_AXIS_RIGHT_Y, 1.0]},
}

## The board slid or grew (the pins follow).
signal moved

var sheet: ColorRect
var look: ShaderMaterial
## What the board shows now, and where it is gliding to: the spot in its middle (across * ASPECT, down) and how many
## pixels the whole map is tall.
var middle: Vector2 = Vector2(ASPECT / 2.0, 0.5)
var tall: float = 600.0
var goal_middle: Vector2 = middle
## Just moved without a glide: what follows it goes along at once.
var jumped: bool = true
var goal_tall: float = tall
## True once the board has its size.
var ready_to_show: bool = false
var dragged: bool = false
## Each place's paint, 0 (the pencil drawing) to 1, in GamePlaces.ORDER.
var paint: PackedFloat32Array = [1.0, 1.0, 1.0, 1.0, 1.0]
var _speed: Vector2 = Vector2.ZERO
var _fingers: Dictionary[int, Vector2] = {}
var _mouse_down: bool = false
## The left button is down, wherever the mouse is.
var _mouse_pressed: bool = false
var _way: float = 0.0
## Shows the whole island whatever size the board gets, until the player or the page looks at something.
var _all: bool = true


static func make() -> MapView:
	var view := MapView.new()
	view.name = "Board"
	view.clip_contents = true
	view.mouse_filter = Control.MOUSE_FILTER_STOP
	view._build()
	return view


static func ensure_actions() -> void:
	for action: StringName in ACTIONS:
		if InputMap.has_action(action):
			continue
		InputMap.add_action(action, 0.25)
		for code: Key in ACTIONS[action]["keys"]:
			var key := InputEventKey.new()
			key.physical_keycode = code
			InputMap.action_add_event(action, key)
		var tilt := InputEventJoypadMotion.new()
		tilt.axis = ACTIONS[action]["axis"][0]
		tilt.axis_value = ACTIONS[action]["axis"][1]
		tilt.device = -1
		InputMap.action_add_event(action, tilt)
	PadLayout.fit()


func _build() -> void:
	ensure_actions()
	look = ShaderMaterial.new()
	look.shader = load("res://assets/game/map/board.gdshader")
	look.set_shader_parameter("island", MapLook.art("island"))
	look.set_shader_parameter("lines", MapLook.art("island-lines"))
	look.set_shader_parameter("sea", MapLook.art("sea"))
	var spots: PackedVector2Array = []
	for id: String in GamePlaces.ORDER:
		spots.append(_flat(GamePlaces.map_spot(id)))
	look.set_shader_parameter("spots", spots)
	sheet = ColorRect.new()
	sheet.name = "Sheet"
	sheet.material = look
	sheet.mouse_filter = Control.MOUSE_FILTER_IGNORE
	sheet.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(sheet)
	resized.connect(_on_resized)


static func _flat(spot: Vector2) -> Vector2:
	return Vector2(spot.x * ASPECT, spot.y)


## How tall the map is when all of the island shows.
func whole_tall() -> float:
	return minf(size.x / (ASPECT + 2.0 * ROOM.x), size.y / (1.0 + 2.0 * ROOM.y))


## How near the board is: 1 the whole island, up to NEAREST.
func near() -> float:
	return tall / maxf(whole_tall(), 1.0)


## How near it will be when it has glided there.
func goal_near() -> float:
	return goal_tall / maxf(whole_tall(), 1.0)


func to_board(spot: Vector2) -> Vector2:
	return (_flat(spot) - middle) * tall + size / 2.0


## The spot of the map under a point of the board.
func to_map(at: Vector2) -> Vector2:
	var flat: Vector2 = middle + (at - size / 2.0) / tall
	return Vector2(flat.x / ASPECT, flat.y)


func whole(at_once: bool = false) -> void:
	_all = true
	_speed = Vector2.ZERO
	goal_tall = whole_tall()
	goal_middle = _held(Vector2(ASPECT / 2.0, 0.5), goal_tall)
	if at_once:
		_jump()


func look_at_spot(spot: Vector2, how_near: float, at_once: bool = false) -> void:
	_all = false
	_speed = Vector2.ZERO
	goal_tall = whole_tall() * clampf(how_near, 1.0, NEAREST)
	goal_middle = _held(_flat(spot), goal_tall)
	if at_once:
		_jump()


## True when the board shows (or is gliding to) all of the island.
func is_whole() -> bool:
	return goal_tall <= whole_tall() * 1.02


## Grows (above 1) or shrinks the map round a point of the board.
func grow(share: float, at: Vector2) -> void:
	_all = false
	var before: float = goal_tall
	goal_tall = clampf(goal_tall * share, whole_tall(), whole_tall() * NEAREST)
	var off: Vector2 = at - size / 2.0
	goal_middle = _held(goal_middle + off / before - off / goal_tall, goal_tall)


## Slides the map with a finger or stick (pixels).
func slide(by: Vector2, at_once: bool = false) -> void:
	_all = false
	goal_middle = _held(goal_middle - by / goal_tall, goal_tall)
	if at_once:
		middle = goal_middle


## The middle, held so that the board never leaves the island behind.
func _held(at: Vector2, how_tall: float) -> Vector2:
	var half: Vector2 = size / 2.0 / maxf(how_tall, 1.0)
	var out: Vector2 = at
	for i: int in 2:
		var land: float = ASPECT if i == 0 else 1.0
		var low: float = half[i] - ROOM[i]
		var high: float = land - half[i] + ROOM[i]
		out[i] = land / 2.0 if low >= high else clampf(at[i], low, high)
	return out


func _jump() -> void:
	jumped = true
	middle = goal_middle
	tall = goal_tall
	_show()


func _on_resized() -> void:
	if size.x < 8.0 or size.y < 8.0:
		return
	if _all or not ready_to_show:
		ready_to_show = true
		whole(true)
	else:
		goal_tall = clampf(goal_tall, whole_tall(), whole_tall() * NEAREST)
		goal_middle = _held(goal_middle, goal_tall)
		_jump()


func _process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	var push := Vector2(Input.get_axis(&"map_left", &"map_right"), Input.get_axis(&"map_up", &"map_down"))
	if push.length() > 0.05:
		slide(-push * STICK_SPEED * delta)
	var more: float = Input.get_axis(&"map_far", &"map_near")
	if absf(more) > 0.05:
		grow(pow(GROW_SPEED, more * delta), size / 2.0)
	if _fingers.is_empty() and not _mouse_down and _speed.length() > 12.0:
		slide(_speed * delta)
		_speed *= exp(-delta * 5.0)
	elif not _speed.is_zero_approx():
		_speed *= exp(-delta * 14.0)  # A finger that rests on the map throws nothing when it lifts.
	var share: float = 1.0 - exp(-delta * GLIDE)
	middle = middle.lerp(goal_middle, share)
	tall = lerpf(tall, goal_tall, share)
	_show()


func _show() -> void:
	look.set_shader_parameter("board", size)
	look.set_shader_parameter("middle", middle)
	look.set_shader_parameter("tall", tall)
	look.set_shader_parameter("opened", paint)
	moved.emit()


## A finger or the mouse may lift outside the board, where the board itself is not told; and a place keeps the mouse's
## press for itself (hold() then hands it on).
func _input(event: InputEvent) -> void:
	if event.device == InputEvent.DEVICE_ID_EMULATION or not is_visible_in_tree():
		return
	if event is InputEventScreenTouch and not (event as InputEventScreenTouch).pressed:
		_fingers.erase((event as InputEventScreenTouch).index)
	elif event is InputEventMouseButton and (event as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
		_mouse_pressed = event.is_pressed()
		if _mouse_pressed:
			_start()
		else:
			_mouse_down = false


## The game lost its window, or the page went away: nothing is held any more.
func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT or what == NOTIFICATION_WM_WINDOW_FOCUS_OUT \
			or (what == NOTIFICATION_VISIBILITY_CHANGED and not is_visible_in_tree()):
		_fingers.clear()
		_mouse_down = false
		_mouse_pressed = false
		_speed = Vector2.ZERO


## A place on the board was pressed: with the mouse, a drag from there moves the map like any other.
func hold() -> void:
	if _mouse_pressed:
		_mouse_down = true


func _gui_input(event: InputEvent) -> void:
	# A touch made from the mouse, or a mouse made from a touch, is a copy.
	if event.device == InputEvent.DEVICE_ID_EMULATION:
		return
	if event is InputEventScreenTouch:
		_finger(event as InputEventScreenTouch)
	elif event is InputEventScreenDrag:
		_finger_moves(event as InputEventScreenDrag)
	elif event is InputEventMagnifyGesture:
		grow((event as InputEventMagnifyGesture).factor, (event as InputEventMagnifyGesture).position)
	elif event is InputEventMouseButton:
		var press := event as InputEventMouseButton
		match press.button_index:
			MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN:
				if press.pressed:
					grow(WHEEL if press.button_index == MOUSE_BUTTON_WHEEL_UP else 1.0 / WHEEL, press.position)
					accept_event()
			MOUSE_BUTTON_LEFT:
				_mouse_down = press.pressed
	elif event is InputEventMouseMotion and _mouse_down:
		if not ((event as InputEventMouseMotion).button_mask & MOUSE_BUTTON_MASK_LEFT):
			_mouse_down = false  # It lifted where the game could not see it (another window).
			return
		_drag((event as InputEventMouseMotion).relative)


func _start() -> void:
	dragged = false
	_way = 0.0
	_speed = Vector2.ZERO


func _finger(touch: InputEventScreenTouch) -> void:
	if touch.pressed:
		if _fingers.is_empty():
			_start()
		_fingers[touch.index] = touch.position
	else:
		_fingers.erase(touch.index)
	if _fingers.size() > 1:
		dragged = true


func _finger_moves(drag: InputEventScreenDrag) -> void:
	if not _fingers.has(drag.index):
		return
	if _fingers.size() == 1:
		_fingers[drag.index] = drag.position
		_drag(drag.relative)
		return
	# Two fingers: the map stays under both.
	var other: Vector2 = drag.position
	for index: int in _fingers:
		if index != drag.index:
			other = _fingers[index]
			break
	var before: Vector2 = _fingers[drag.index]
	_fingers[drag.index] = drag.position
	var share: float = drag.position.distance_to(other) / maxf(before.distance_to(other), 1.0)
	slide((drag.position - before) / 2.0)
	grow(share, (drag.position + other) / 2.0)
	middle = goal_middle
	tall = goal_tall


func _drag(by: Vector2) -> void:
	_way += by.length()
	if _way < TAP:
		return
	dragged = true
	slide(by, true)
	_speed = _speed.lerp(by / maxf(get_process_delta_time(), 0.001), 0.35).limit_length(2600.0)
