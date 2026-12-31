class_name PadPicture
extends Control
## The controller in use as a drawing, from above, in one of two shapes: the Xbox style one with its left stick up and
## its right one down, and the PlayStation style one with both sticks down and a touchpad (our own drawings, with no
## maker's mark). A button that is pressed on the real controller lights up here, and its sticks lean.
## spot_of() says where a button is, for the lines of PadBoard.

## Half of each outline, from the top middle clockwise (1 is half the drawing's width).
const OUTLINES: Dictionary[String, Array] = {
	PadLayout.XBOX: [Vector2(0.0, -0.47), Vector2(0.30, -0.48), Vector2(0.56, -0.46), Vector2(0.75, -0.36), Vector2(0.87, -0.10), Vector2(0.95, 0.22),
		Vector2(0.985, 0.50), Vector2(0.92, 0.70), Vector2(0.77, 0.70), Vector2(0.62, 0.52), Vector2(0.47, 0.36), Vector2(0.24, 0.31), Vector2(0.0, 0.31)],
	PadLayout.PLAYSTATION: [Vector2(0.0, -0.42), Vector2(0.33, -0.43), Vector2(0.62, -0.42), Vector2(0.80, -0.33), Vector2(0.90, -0.06), Vector2(0.96, 0.28),
		Vector2(0.985, 0.58), Vector2(0.92, 0.74), Vector2(0.78, 0.72), Vector2(0.65, 0.50), Vector2(0.49, 0.38), Vector2(0.25, 0.36), Vector2(0.0, 0.36)],
}
const SPOTS: Dictionary[String, Dictionary] = {
	PadLayout.XBOX: {
		"left_stick": Vector2(-0.54, -0.17), "cross": Vector2(-0.27, 0.10), "faces": Vector2(0.54, -0.17), "right_stick": Vector2(0.27, 0.10),
		"view": Vector2(-0.16, -0.17), "menu": Vector2(0.16, -0.17), "lb": Vector2(-0.55, -0.50), "rb": Vector2(0.55, -0.50),
		"lt": Vector2(-0.58, -0.64), "rt": Vector2(0.58, -0.64),
	},
	PadLayout.PLAYSTATION: {
		"left_stick": Vector2(-0.29, 0.15), "cross": Vector2(-0.60, -0.12), "faces": Vector2(0.60, -0.12), "right_stick": Vector2(0.29, 0.15),
		"view": Vector2(-0.39, -0.33), "menu": Vector2(0.39, -0.33), "lb": Vector2(-0.60, -0.46), "rb": Vector2(0.60, -0.46),
		"lt": Vector2(-0.62, -0.60), "rt": Vector2(0.62, -0.60), "touch": Vector2(0.0, -0.21),
	},
}
const FACES: Dictionary[String, Vector2] = {"a": Vector2(0.0, 0.125), "b": Vector2(0.125, 0.0), "x": Vector2(-0.125, 0.0), "y": Vector2(0.0, -0.125)}
const CROSS: Dictionary[String, Vector2] = {"up": Vector2(0.0, -0.085), "down": Vector2(0.0, 0.085), "left": Vector2(-0.085, 0.0), "right": Vector2(0.085, 0.0)}
const CORNERS: Dictionary[String, Dictionary] = {
	PadLayout.XBOX: {"view": Vector2(-0.34, -0.37), "menu": Vector2(0.34, -0.37), "x": Vector2(0.455, 0.035), "up": Vector2(-0.42, 0.04), "right": Vector2(-0.12, 0.24)},
	PadLayout.PLAYSTATION: {"x": Vector2(0.505, 0.075), "right": Vector2(-0.475, 0.02), "up": Vector2(-0.73, -0.25), "menu": Vector2(0.56, -0.365), "view": Vector2(-0.56, -0.365)},
}
const TOUCHPAD: Vector2 = Vector2(0.30, 0.16)
## The drawing's height for its width.
const SHAPE: float = 0.76
const BODY: Dictionary[String, Color] = {PadLayout.XBOX: Color(0.20, 0.24, 0.37), PadLayout.PLAYSTATION: Color(0.93, 0.92, 0.90)}
const DARK: Color = Color(0.12, 0.14, 0.24)
const LIT: Color = MenuLook.SUN

## The button lit because its label is looked at, "" for none.
var looked_at: String = "":
	set(value):
		looked_at = value
		queue_redraw()
var _down: Dictionary[String, bool] = {}
var _lean: Dictionary[String, Vector2] = {"left_stick": Vector2.ZERO, "right_stick": Vector2.ZERO}


func _init() -> void:
	name = "Picture"
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	resized.connect(queue_redraw)


## Pixels for 1 in the numbers above, and where their middle is.
func _unit() -> float:
	return minf(size.x / 2.02, size.y / (2.0 * SHAPE))


func _middle() -> Vector2:
	return size / 2.0 + Vector2(0.0, -0.03 * _unit())


## Where `button` (or stick) is, in this control.
func spot_of(button: String) -> Vector2:
	var spots: Dictionary = SPOTS[PadLayout.family()]
	var at: Vector2 = spots.get(button, Vector2.ZERO)
	if FACES.has(button):
		at = spots["faces"] + FACES[button]
	elif CROSS.has(button):
		at = spots["cross"] + CROSS[button]
	elif button == "ls":
		at = spots["left_stick"]
	elif button == "rs":
		at = spots["right_stick"]
	return _middle() + at * _unit()


## Where a line to `button` ends: at its edge on the side of `from` (both in this control).
func edge_of(button: String, from: Vector2) -> Vector2:
	var at: Vector2 = spot_of(button)
	var way: Vector2 = at.direction_to(from)
	var unit: float = _unit()
	match button:
		"lt", "rt":
			return at + Vector2(signf(way.x) * 0.13, 0.0) * unit
		"lb", "rb":
			return at + Vector2(signf(way.x) * 0.22, 0.0) * unit
		PadLayout.TOUCH:
			return at - Vector2(0.0, TOUCHPAD.y) * unit
		"left_stick", "right_stick", "ls", "rs":
			return at + way * 0.155 * unit
		"view", "menu":
			return at + way * 0.05 * unit
	return at + way * (0.066 if FACES.has(button) else 0.045) * unit


## A corner a line to `button` goes round, so it crosses no other button (this control's own pixels), or null.
func corner_of(button: String) -> Variant:
	var there: Dictionary = CORNERS[PadLayout.family()]
	return _middle() + there[button] * _unit() if there.has(button) else null


func _process(_delta: float) -> void:
	if not is_visible_in_tree():
		return
	var pad: int = GameInput.of(self).pad
	var changed: bool = false
	for button: String in PadLayout.CODES:
		var down: bool = pad >= 0 and Input.is_joy_button_pressed(pad, PadLayout.CODES[button])
		if down != _down.get(button, false):
			_down[button] = down
			changed = true
	for stick: String in _lean:
		var axes: Array = [JOY_AXIS_LEFT_X, JOY_AXIS_LEFT_Y] if stick == "left_stick" else [JOY_AXIS_RIGHT_X, JOY_AXIS_RIGHT_Y]
		var lean: Vector2 = Vector2(Input.get_joy_axis(pad, axes[0]), Input.get_joy_axis(pad, axes[1])) if pad >= 0 else Vector2.ZERO
		if lean.length() < 0.15:
			lean = Vector2.ZERO
		if not lean.is_equal_approx(_lean[stick]):
			_lean[stick] = lean
			changed = true
	if changed:
		queue_redraw()


func _is_lit(button: String) -> bool:
	return _down.get(button, false) or looked_at == button


func _draw() -> void:
	var family: String = PadLayout.family()
	var unit: float = _unit()
	var body: Color = BODY[family]
	# The triggers stand behind the bumpers, and those behind the body.
	for button: String in ["lt", "rt", "lb", "rb"]:
		_shoulder(button, unit, body)
	var outline: PackedVector2Array = _outline(family, unit)
	var shadow: PackedVector2Array = []
	for at: Vector2 in outline:
		shadow.append(at + Vector2(0.0, unit * 0.035))
	draw_colored_polygon(shadow, Color(MenuLook.NIGHT, 0.55))
	draw_colored_polygon(outline, body)
	outline.append(outline[0])
	draw_polyline(outline, body.lightened(0.25) if body.get_luminance() < 0.5 else body.darkened(0.22), maxf(2.0, unit * 0.014), true)
	if family == PadLayout.PLAYSTATION:
		_touchpad(unit)
	else:
		# The console's own button: nothing of ours.
		draw_circle(_middle() + Vector2(0.0, -0.33) * unit, unit * 0.055, Color(DARK, 0.55), true, -1.0, true)
	for stick: String in ["left_stick", "right_stick"]:
		_stick(stick, unit)
	var cross_at: Vector2 = _middle() + SPOTS[family]["cross"] * unit
	draw_circle(cross_at, unit * 0.165, Color(DARK, 0.35), true, -1.0, true)
	PadGlyph.cross(self, cross_at, unit * 0.135, DARK)
	for way: String in CROSS:
		if _is_lit(way):
			PadGlyph.cross(self, cross_at, unit * 0.135, DARK, way, LIT)
	for button: String in FACES:
		_glow(button, unit * 0.075)
		PadGlyph.paint(self, button, spot_of(button), unit * 0.125, family, LIT if _is_lit(button) else Color.TRANSPARENT)
	for button: String in ["view", "menu"]:
		_glow(button, unit * 0.055)
		PadGlyph.paint(self, button, spot_of(button), unit * 0.09, family, LIT if _is_lit(button) else DARK)


func _glow(button: String, radius: float) -> void:
	if _is_lit(button):
		draw_circle(spot_of(button), radius * 1.25, Color(LIT, 0.35), true, -1.0, true)


func _shoulder(button: String, unit: float, body: Color) -> void:
	var trigger: bool = button in ["lt", "rt"]
	var at: Vector2 = spot_of(button)
	var half: Vector2 = Vector2(0.13, 0.10) * unit if trigger else Vector2(0.22, 0.075) * unit
	var box := StyleBoxFlat.new()
	box.bg_color = LIT if _is_lit(button) else (body.darkened(0.28) if trigger else body.darkened(0.14)) if body.get_luminance() < 0.5 else body.darkened(0.42 if trigger else 0.3)
	box.set_corner_radius_all(roundi(unit * (0.07 if trigger else 0.06)))
	box.border_color = body.lightened(0.15) if body.get_luminance() < 0.5 else body.darkened(0.5)
	box.set_border_width_all(maxi(1, roundi(unit * 0.01)))
	draw_style_box(box, Rect2(at - half, half * 2.0))
	var family: String = PadLayout.family()
	var words: Color = MenuLook.INK if box.bg_color.get_luminance() > 0.5 else MenuLook.PAPER_BRIGHT
	PadGlyph._write(self, str(PadLayout.NAMES[family][button][0]), at - Vector2(0.0, unit * (0.035 if trigger else 0.02)), unit * 0.075, words)


func _touchpad(unit: float) -> void:
	var box := StyleBoxFlat.new()
	box.bg_color = LIT if _is_lit(PadLayout.TOUCH) else Color(0.99, 0.98, 0.97)
	box.border_color = Color(0.62, 0.62, 0.66)
	box.set_border_width_all(maxi(1, roundi(unit * 0.01)))
	box.set_corner_radius_all(roundi(unit * 0.05))
	draw_style_box(box, Rect2(spot_of(PadLayout.TOUCH) - TOUCHPAD * unit, TOUCHPAD * unit * 2.0))


func _stick(stick: String, unit: float) -> void:
	var at: Vector2 = spot_of(stick)
	var click: String = "ls" if stick == "left_stick" else "rs"
	var lit: bool = _is_lit(click) or looked_at == stick
	draw_circle(at, unit * 0.155, Color(DARK, 0.55), true, -1.0, true)
	draw_arc(at, unit * 0.155, 0.0, TAU, 48, LIT if lit else Color(0.5, 0.54, 0.66), unit * 0.014, true)
	var top: Vector2 = at + _lean[stick] * unit * 0.045
	draw_circle(top, unit * 0.115, LIT if lit else Color(0.27, 0.30, 0.42), true, -1.0, true)
	draw_circle(top, unit * 0.085, (LIT.darkened(0.12) if lit else DARK), true, -1.0, true)
	PadGlyph._write(self, "L" if stick == "left_stick" else "R", top, unit * 0.085, MenuLook.INK if lit else MenuLook.PAPER_BRIGHT)


func _outline(family: String, unit: float) -> PackedVector2Array:
	var points: Array[Vector2] = []
	points.assign(OUTLINES[family])
	for i: int in range(points.size() - 2, 0, -1):
		points.append(Vector2(-points[i].x, points[i].y))
	var smooth: PackedVector2Array = []
	var count: int = points.size()
	for i: int in count:
		for step: int in 8:
			smooth.append(_middle() + points[i].cubic_interpolate(points[(i + 1) % count], points[wrapi(i - 1, 0, count)], points[(i + 2) % count], step / 8.0) * unit)
	return smooth
