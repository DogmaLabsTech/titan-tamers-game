class_name TouchStick
extends Control
## The on-screen thumbstick for touch screens (iPad, the ROG's screen). A finger put down anywhere in
## the lower left of the screen becomes the stick's middle; sliding it walks the tamer that way.
## It shows only while the player plays by touch: a key, mouse or controller hides it, a touch
## brings it back. Mouse clicks never drive it (Godot copies them as touches; those are skipped).

## How far the finger slides for full speed, in screen units (the 1366x1024 base layout).
const RADIUS: float = 120.0
const KNOB_RADIUS: float = 56.0
## Below this share of RADIUS the tamer stands still (a resting thumb wobbles).
const DEADZONE: float = 0.15
## Where the stick rests when no finger is on it, from the bottom-left corner.
const REST_FROM_CORNER: Vector2 = Vector2(230.0, 230.0)
## The touch area: the left part of the screen, below the Back button.
const AREA_WIDTH_SHARE: float = 0.5
const AREA_TOP: float = 220.0

## Where the player pushes: x right, y down, length 0 to 1.
var vector: Vector2 = Vector2.ZERO
var _finger: int = -1
var _middle: Vector2 = Vector2.ZERO
var _knob: Vector2 = Vector2.ZERO


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_preset(Control.PRESET_FULL_RECT)
	var controls: GameInput = GameInput.of(self)
	visible = controls.last_kind == GameInput.TOUCH
	controls.kind_changed.connect(_on_kind_changed)
	resized.connect(queue_redraw)


func _exit_tree() -> void:
	var controls: GameInput = GameInput.of(self)
	if controls.kind_changed.is_connected(_on_kind_changed):
		controls.kind_changed.disconnect(_on_kind_changed)


## A finger the game never hears lifted (the app or window loses focus mid-touch) must not keep
## the tamer walking.
func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT or what == NOTIFICATION_WM_WINDOW_FOCUS_OUT:
		_release()


func _on_kind_changed(kind: String) -> void:
	visible = kind == GameInput.TOUCH
	if not visible:
		_release()


## The touch area, in this control's own units.
func area() -> Rect2:
	return Rect2(0.0, AREA_TOP, size.x * AREA_WIDTH_SHARE, maxf(size.y - AREA_TOP, 0.0))


## The stick's middle while no finger is on it.
func rest_middle() -> Vector2:
	return Vector2(REST_FROM_CORNER.x, size.y - REST_FROM_CORNER.y)


func is_held() -> bool:
	return _finger >= 0


## Whether the finger `index` is the one on the stick (the low camera is turned by the others).
func holds(index: int) -> bool:
	return is_held() and _finger == index


## The events are left for others too: Controls must see the touch to show the stick.
func _input(event: InputEvent) -> void:
	if event.device == InputEvent.DEVICE_ID_EMULATION:
		return
	if event is InputEventScreenTouch:
		var touch: InputEventScreenTouch = event as InputEventScreenTouch
		var at: Vector2 = _local(touch.position)
		if touch.pressed and _finger < 0 and area().has_point(at):
			_finger = touch.index
			_middle = at
			_move_to(at)
		elif (not touch.pressed or touch.canceled) and touch.index == _finger:
			_release()
	elif event is InputEventScreenDrag:
		var drag: InputEventScreenDrag = event as InputEventScreenDrag
		if drag.index == _finger:
			_move_to(_local(drag.position))


func _local(viewport_position: Vector2) -> Vector2:
	return get_global_transform_with_canvas().affine_inverse() * viewport_position


func _move_to(at: Vector2) -> void:
	var push: Vector2 = (at - _middle) / RADIUS
	push = push.limit_length(1.0)
	_knob = push * RADIUS
	vector = push if push.length() >= DEADZONE else Vector2.ZERO
	queue_redraw()


func _release() -> void:
	_finger = -1
	vector = Vector2.ZERO
	_knob = Vector2.ZERO
	queue_redraw()


func _draw() -> void:
	var middle: Vector2 = _middle if is_held() else rest_middle()
	var alpha: float = 0.55 if is_held() else 0.3
	draw_circle(middle, RADIUS, Color(1.0, 1.0, 1.0, alpha * 0.45))
	draw_arc(middle, RADIUS, 0.0, TAU, 48, Color(1.0, 1.0, 1.0, alpha), 4.0, true)
	draw_circle(middle + _knob, KNOB_RADIUS, Color(1.0, 1.0, 1.0, alpha + 0.3))
