class_name RideButton
extends Control
## The on-screen bike button for touch screens (iPad, the ROG's screen), at the bottom right of
## Story Mode: a tap gets on the bike or off it, the same as B or the controller's Y (it sends the
## story_ride action). Like TouchStick it shows only while the player plays by touch, and reads the
## touches itself, so a second finger can tap it while the first one holds the stick.

## The button's size and where its middle is, from the bottom-right corner (1366x1024 base layout).
const RADIUS: float = 64.0
const FROM_CORNER: Vector2 = Vector2(170.0, 170.0)

var _held: int = -1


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
## the button held, or the next tap with that finger would be lost.
func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT or what == NOTIFICATION_WM_WINDOW_FOCUS_OUT:
		_held = -1
		queue_redraw()


func _on_kind_changed(kind: String) -> void:
	visible = kind == GameInput.TOUCH
	_held = -1
	queue_redraw()


## The button's middle, in this control's own units.
func middle() -> Vector2:
	return Vector2(size.x - FROM_CORNER.x, size.y - FROM_CORNER.y)


## Whether the finger `index` is the one on the button (the low camera is turned by the others).
func holds(index: int) -> bool:
	return _held == index


## The events are left for others too: Controls must see the touch to keep the button shown.
func _input(event: InputEvent) -> void:
	if not is_visible_in_tree() or event.device == InputEvent.DEVICE_ID_EMULATION:
		return
	var touch: InputEventScreenTouch = event as InputEventScreenTouch
	if touch == null:
		return
	var at: Vector2 = get_global_transform_with_canvas().affine_inverse() * touch.position
	if touch.pressed and _held < 0 and at.distance_to(middle()) <= RADIUS:
		_held = touch.index
		_press()
	elif (not touch.pressed or touch.canceled) and touch.index == _held:
		_held = -1
	queue_redraw()


func _press() -> void:
	var ask := InputEventAction.new()
	ask.action = StoryControls.RIDE
	ask.pressed = true
	Input.parse_input_event(ask)
	var done := InputEventAction.new()
	done.action = StoryControls.RIDE
	done.pressed = false
	Input.parse_input_event(done)


func _draw() -> void:
	var c: Vector2 = middle()
	var alpha: float = 0.6 if _held >= 0 else 0.35
	draw_circle(c, RADIUS, Color(1.0, 1.0, 1.0, alpha * 0.45))
	draw_arc(c, RADIUS, 0.0, TAU, 48, Color(1.0, 1.0, 1.0, alpha), 4.0, true)
	# A little bike: two wheels, the frame between them, a saddle and handlebar.
	var ink := Color(1.0, 1.0, 1.0, alpha + 0.35)
	var back: Vector2 = c + Vector2(-26.0, 12.0)
	var front: Vector2 = c + Vector2(26.0, 12.0)
	draw_arc(back, 16.0, 0.0, TAU, 24, ink, 4.0, true)
	draw_arc(front, 16.0, 0.0, TAU, 24, ink, 4.0, true)
	var pedals: Vector2 = c + Vector2(-2.0, 12.0)
	var seat: Vector2 = c + Vector2(-12.0, -14.0)
	var bars: Vector2 = c + Vector2(18.0, -18.0)
	draw_polyline(PackedVector2Array([back, pedals, seat, back]), ink, 4.0, true)
	draw_polyline(PackedVector2Array([pedals, bars, front]), ink, 4.0, true)
	draw_line(seat + Vector2(-8.0, 0.0), seat + Vector2(6.0, 0.0), ink, 5.0, true)
	draw_line(bars, bars + Vector2(-8.0, -4.0), ink, 5.0, true)
