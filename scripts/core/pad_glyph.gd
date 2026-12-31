class_name PadGlyph
extends Control
## The picture of one controller button, drawn here (no brand's marks: plain letters and shapes), as it looks on the
## controller in use, for the player's own layout:
##   add_child(PadGlyph.of_job("a", 40.0))    the button that picks now (it follows every change of buttons)
##   add_child(PadGlyph.of_button("x", 40.0)) the button x itself, whatever it does
## paint() draws the same on any canvas (PadPicture). `button` is a name of PadLayout.CODES or PadLayout.STICKS.

const INK: Color = Color(0.13, 0.15, 0.29)
const KEY: Color = Color(0.36, 0.42, 0.56)
const LIGHT: Color = Color(1.0, 0.985, 0.93)
const PICKED: Color = Color(1.0, 0.80, 0.22)
const FACES: Dictionary[String, Color] = {
	"a": Color(0.30, 0.62, 0.33), "b": Color(0.80, 0.30, 0.27), "x": Color(0.24, 0.48, 0.80), "y": Color(0.86, 0.62, 0.14),
}
## How wide each is, for its height (1 unless it is here).
const WIDE: Dictionary[String, float] = {"lb": 1.4, "rb": 1.4, "lt": 1.25, "rt": 1.25, "touch": 1.6}

static var _font: Font

var tall: float = 40.0
var job: String = "":
	set(value):
		if value != job:
			job = value
			_fit()
var button: String = ""


static func of_job(which: String, pixels: float) -> PadGlyph:
	var glyph := PadGlyph.new()
	glyph.job = which
	glyph._size_to(pixels)
	return glyph


static func of_button(which: String, pixels: float) -> PadGlyph:
	var glyph := PadGlyph.new()
	glyph.button = which
	glyph._size_to(pixels)
	return glyph


func _size_to(pixels: float) -> void:
	tall = pixels
	name = "Glyph"
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_fit()


func _ready() -> void:
	GameInput.of(self).buttons_changed.connect(_fit)


func _exit_tree() -> void:
	if GameInput.of(self).buttons_changed.is_connected(_fit):
		GameInput.of(self).buttons_changed.disconnect(_fit)


func _enter_tree() -> void:
	if is_node_ready() and not GameInput.of(self).buttons_changed.is_connected(_fit):
		GameInput.of(self).buttons_changed.connect(_fit)
		_fit()


## The button it shows now.
func shown() -> String:
	return PadLayout.button_of(job) if not job.is_empty() else button


func _fit() -> void:
	custom_minimum_size = Vector2(tall * width_of(shown()), tall)
	queue_redraw()


func _draw() -> void:
	paint(self, shown(), size / 2.0, tall, PadLayout.family())


static func width_of(which: String) -> float:
	return WIDE.get(which, 1.0)


## Draws button `which` of `family` round `at`, `pixels` tall. `fill`: another colour for its key (picked, or grey).
static func paint(on: CanvasItem, which: String, at: Vector2, pixels: float, family: String, fill: Color = Color.TRANSPARENT) -> void:
	var half: float = pixels / 2.0
	var key: Color = fill if fill.a > 0.0 else KEY
	var marks: Color = LIGHT if key.get_luminance() < 0.6 else INK
	var words: String = str(PadLayout.NAMES[family][which][0]) if PadLayout.NAMES[family].has(which) else ""
	match which:
		"a", "b", "x", "y":
			if fill.a <= 0.0:
				key = FACES[which] if family == PadLayout.XBOX else INK
				marks = LIGHT
			_disc(on, at, half, key)
			if family == PadLayout.XBOX:
				_write(on, words, at, pixels * 0.66, marks)
			else:
				_shape(on, which, at, half * 0.44, marks, pixels * 0.085)
		"lb", "rb", "lt", "rt":
			var wide: float = half * width_of(which)
			var box := StyleBoxFlat.new()
			box.bg_color = key
			box.border_color = key.darkened(0.35)
			box.border_width_bottom = roundi(pixels * 0.08)
			box.anti_aliasing = true
			# A trigger is round at the top, a bumper on its outer side.
			box.set_corner_radius_all(roundi(pixels * 0.2))
			if which in ["lt", "rt"]:
				box.corner_radius_top_left = roundi(pixels * 0.45)
				box.corner_radius_top_right = roundi(pixels * 0.45)
			elif which == "lb":
				box.corner_radius_top_left = roundi(pixels * 0.45)
			else:
				box.corner_radius_top_right = roundi(pixels * 0.45)
			on.draw_style_box(box, Rect2(at - Vector2(wide, half), Vector2(wide, half) * 2.0))
			_write(on, words, at, pixels * 0.56, marks)
		"ls", "rs":
			_disc(on, at, half, key)
			on.draw_arc(at, half * 0.76, 0.0, TAU, 40, Color(marks, 0.5), pixels * 0.05, true)
			# Pressed down: an arrow under its letter.
			_write(on, words, at - Vector2(0.0, pixels * 0.10), pixels * 0.44, marks)
			_arrow(on, at + Vector2(0.0, pixels * 0.27), Vector2.DOWN, pixels * 0.13, marks)
		"left_stick", "right_stick":
			_disc(on, at, half * 0.72, key)
			_write(on, "L" if which == "left_stick" else "R", at, pixels * 0.46, marks)
			for way: Vector2 in [Vector2.UP, Vector2.DOWN, Vector2.LEFT, Vector2.RIGHT]:
				_arrow(on, at + way * half * 0.9, way, pixels * 0.10, key)
		"up", "down", "left", "right":
			cross(on, at, half, KEY, which, PICKED if fill.a <= 0.0 else fill)
		"view", "menu":
			_disc(on, at, half, key)
			_small_mark(on, which, at, pixels, family, marks)
		"touch":
			var pad := StyleBoxFlat.new()
			pad.bg_color = key
			pad.set_corner_radius_all(roundi(pixels * 0.2))
			pad.border_color = Color(marks, 0.6)
			pad.set_border_width_all(maxi(1, roundi(pixels * 0.05)))
			var side := Vector2(half * width_of(which), half * 0.86)
			on.draw_style_box(pad, Rect2(at - side, side * 2.0))
			_arrow(on, at + Vector2(0.0, pixels * 0.1), Vector2.DOWN, pixels * 0.16, marks)
			on.draw_line(at - Vector2(0.0, pixels * 0.24), at, marks, pixels * 0.09, true)


## The four-way pad, its `lit` arm in `light`.
static func cross(on: CanvasItem, at: Vector2, half: float, key: Color, lit: String = "", light: Color = PICKED) -> void:
	var arm: float = half * 0.36
	var ways: Dictionary[String, Vector2] = {"up": Vector2.UP, "down": Vector2.DOWN, "left": Vector2.LEFT, "right": Vector2.RIGHT}
	var box := StyleBoxFlat.new()
	box.bg_color = key
	box.set_corner_radius_all(roundi(half * 0.16))
	on.draw_style_box(box, Rect2(at - Vector2(half, arm), Vector2(half, arm) * 2.0))
	on.draw_style_box(box, Rect2(at - Vector2(arm, half), Vector2(arm, half) * 2.0))
	for id: String in ways:
		var way: Vector2 = ways[id]
		if id == lit:
			var arm_box := StyleBoxFlat.new()
			arm_box.bg_color = light
			arm_box.set_corner_radius_all(roundi(half * 0.16))
			var middle: Vector2 = at + way * (half + arm) / 2.0
			var reach := Vector2((half - arm) / 2.0, arm) if way.y == 0.0 else Vector2(arm, (half - arm) / 2.0)
			on.draw_style_box(arm_box, Rect2(middle - reach, reach * 2.0))
		_arrow(on, at + way * half * 0.68, way, half * 0.2, INK if id == lit else Color(LIGHT, 0.85))


static func _disc(on: CanvasItem, at: Vector2, radius: float, key: Color) -> void:
	on.draw_circle(at, radius, key.darkened(0.35), true, -1.0, true)
	on.draw_circle(at - Vector2(0.0, radius * 0.07), radius * 0.93, key, true, -1.0, true)


static func _shape(on: CanvasItem, which: String, at: Vector2, reach: float, colour: Color, thick: float) -> void:
	match which:
		"a":
			on.draw_line(at - Vector2(reach, reach) * 0.85, at + Vector2(reach, reach) * 0.85, colour, thick, true)
			on.draw_line(at + Vector2(-reach, reach) * 0.85, at + Vector2(reach, -reach) * 0.85, colour, thick, true)
		"b":
			on.draw_arc(at, reach, 0.0, TAU, 40, colour, thick, true)
		"x":
			var r: float = reach * 0.86
			_loop(on, [at + Vector2(-r, -r), at + Vector2(r, -r), at + Vector2(r, r), at + Vector2(-r, r)], colour, thick)
		"y":
			_loop(on, [at + Vector2(0.0, -reach * 1.08), at + Vector2(reach * 1.0, reach * 0.72), at + Vector2(-reach * 1.0, reach * 0.72)], colour, thick)


static func _loop(on: CanvasItem, corners: Array, colour: Color, thick: float) -> void:
	for i: int in corners.size():
		on.draw_line(corners[i], corners[(i + 1) % corners.size()], colour, thick, true)
		on.draw_circle(corners[i], thick / 2.0, colour, true, -1.0, true)


## What stands on the two small middle buttons: two windows or three rays, and three lines.
static func _small_mark(on: CanvasItem, which: String, at: Vector2, pixels: float, family: String, colour: Color) -> void:
	var thick: float = pixels * 0.07
	if which == "menu":
		for i: int in [-1, 0, 1]:
			var y: float = pixels * 0.15 * i
			on.draw_line(at + Vector2(-pixels * 0.2, y), at + Vector2(pixels * 0.2, y), colour, thick, true)
	elif family == PadLayout.XBOX:
		var side: float = pixels * 0.27
		on.draw_rect(Rect2(at + Vector2(-side * 0.95, -side * 0.85), Vector2(side, side)), colour, false, thick)
		on.draw_rect(Rect2(at + Vector2(-side * 0.2, -side * 0.2), Vector2(side, side)), colour, true)
	else:
		for turn: float in [-0.7, 0.0, 0.7]:
			var way: Vector2 = Vector2.UP.rotated(turn)
			var from: Vector2 = at + Vector2(0.0, pixels * 0.16)
			on.draw_line(from + way * pixels * 0.12, from + way * pixels * 0.36, colour, thick, true)


static func _arrow(on: CanvasItem, at: Vector2, way: Vector2, reach: float, colour: Color) -> void:
	var side: Vector2 = way.orthogonal()
	on.draw_colored_polygon(PackedVector2Array([at + way * reach, at - way * reach * 0.6 + side * reach, at - way * reach * 0.6 - side * reach]), colour)


static func _write(on: CanvasItem, words: String, at: Vector2, pixels: float, colour: Color) -> void:
	if words.is_empty():
		return
	if _font == null:
		_font = GameTheme.font()
	var font: Font = _font
	var size: int = maxi(1, roundi(pixels))
	var wide: float = font.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
	on.draw_string(font, at + Vector2(-wide / 2.0, (font.get_ascent(size) - font.get_descent(size)) / 2.0), words, HORIZONTAL_ALIGNMENT_LEFT, -1, size, colour)
