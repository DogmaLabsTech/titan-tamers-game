class_name TextFace
extends Control
## Whoever speaks, breaking out of a painted text box (TextBox, the fight's box of lines) at its left: a cut-out picture
## on a dab of paint (assets/ui/text_face.gdshader). `behind` (the dab) goes in before the box's slab, this after it.
##   face.show_picture(strip, colour, 4)   a strip of 4: mouth shut, a little open, open, eyes shut (TalkFace)
##   face.mouth(0.7)                       0 shut to 1 open
## Nothing here takes a press.

const SHADER: Shader = preload("res://assets/ui/text_face.gdshader")
const BRUSH: Texture2D = preload("res://assets/titans/look/land_noise.png")
## The cells of a strip.
const SHUT: int = 0
const HALF: int = 1
const OPEN: int = 2
const ASLEEP: int = 3
const CELLS: int = 4
## How big the picture and the dab are, where the picture's middle stands (from the box's left edge), and how much of it
## goes below the box's foot (a share).
const PERSON: float = 380.0
const DAB: float = 330.0
const MIDDLE: float = 118.0
const SUNK: float = 0.07
const POP: float = 0.26
const BLINK_EVERY: Vector2 = Vector2(2.0, 5.0)
const BLINK_TIME: float = 0.13

var picture: Texture2D
## A smaller box's (TextBox.new(0.66)) face is so much smaller.
var shrink: float = 1.0
## A titan, whose wings and ears reach out over the box's end: they fade out there, where a person's shoulder is cut clean.
var wide: bool = false
## Where the speaker's words begin, from the box's left edge.
var words_from: float = 262.0
## The dab of paint, for behind the box's slab.
var behind: Control
var _cells: int = 1
var _cell: int = -1
var _side: float = PERSON
var _look: ShaderMaterial
var _dab: ShaderMaterial
var _age: float = POP
var _blink_in: float = 2.5
var _open: float = 0.0
var _still: bool = false


class Dab:
	extends Control
	func _draw() -> void:
		draw_rect(Rect2(Vector2.ZERO, size), Color.WHITE)


func _init() -> void:
	name = "Face"
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_look = ShaderMaterial.new()
	_look.shader = SHADER
	material = _look
	_dab = ShaderMaterial.new()
	_dab.shader = SHADER
	_dab.set_shader_parameter(&"part", 0)
	_dab.set_shader_parameter(&"brush", BRUSH)
	behind = Dab.new()
	behind.name = "Dab"
	behind.mouse_filter = Control.MOUSE_FILTER_IGNORE
	behind.material = _dab
	for part: Control in [self, behind]:
		part.visible = false
		part.offset_transform_enabled = true
		part.offset_transform_visual_only = true
		part.offset_transform_pivot_ratio = Vector2(0.5, 0.9)


## `texture` (null: nobody) on `colour`. `side`: how big it is drawn.
func show_picture(texture: Texture2D, colour: Color, cells: int = 1, side: float = PERSON) -> void:
	picture = texture
	_cells = cells
	_side = side * shrink
	_dab.set_shader_parameter(&"paint", colour)
	_look.set_shader_parameter(&"cells", float(cells))
	_cell = -1
	_open = 0.0
	_show_cell(SHUT)
	visible = texture != null
	behind.visible = visible
	queue_redraw()


## Stands it at the left end of a box `box` big (both in the same place, the box's own corner at 0, 0).
func stand_in(box: Vector2) -> void:
	var at := Vector2(MIDDLE * shrink - _side * 0.5, box.y - _side * (1.0 - SUNK))
	position = at
	size = Vector2(_side, _side)
	# A titan fills its picture: the paint has to look out round it.
	var dab: float = DAB * shrink if _cells == CELLS else _side * 1.12
	behind.position = Vector2(at.x + (_side - dab) * 0.5 - 15.0 * shrink, at.y + 23.0 * shrink if _cells == CELLS else at.y - 34.0 * shrink)
	behind.size = Vector2(dab, dab)
	behind.queue_redraw()
	_look.set_shader_parameter(&"panel", Vector4(5.0 - at.x, 5.0 - at.y, box.x - 10.0, box.y - 9.0))
	_look.set_shader_parameter(&"free_over", 12.0 - at.y)
	_look.set_shader_parameter(&"soft", 44.0 if wide else 1.0)
	_look.set_shader_parameter(&"words_from", words_from - at.x)
	queue_redraw()


func _draw() -> void:
	if picture != null:
		draw_texture_rect(picture, Rect2(Vector2.ZERO, size), false)


## Pops up out of the box. still: is just there (gentle effects, the same face as a moment ago).
func pop(still: bool = false) -> void:
	_still = still
	_age = POP if still else 0.0
	advance(0.0)


## How open the mouth is now (0 to 1).
func mouth(open: float) -> void:
	_open = open


func advance(step: float) -> void:
	if not visible:
		return
	_age = minf(_age + step, POP)
	var t: float = _age / POP
	var up: float = HudTile.ease_out(t)
	offset_transform_scale = Vector2.ONE * lerpf(0.82, 1.0, up)
	offset_transform_position = Vector2(0.0, 46.0 * (1.0 - up))
	modulate.a = clampf(t * 2.5, 0.0, 1.0)
	behind.offset_transform_scale = Vector2.ONE * lerpf(0.4, 1.0, HudTile.ease_out(clampf(t * 1.4, 0.0, 1.0)))
	behind.offset_transform_rotation = -0.5 * (1.0 - up)
	behind.modulate.a = modulate.a
	if _cells < CELLS:
		return
	_blink_in -= step
	if _blink_in <= 0.0:
		_show_cell(ASLEEP)
		if _blink_in <= -BLINK_TIME:
			_blink_in = randf_range(BLINK_EVERY.x, BLINK_EVERY.y)
	else:
		_show_cell(OPEN if _open > 0.55 else (HALF if _open > 0.18 else SHUT))


func _show_cell(which: int) -> void:
	if which != _cell:
		_cell = which
		_look.set_shader_parameter(&"cell", float(which))


## The cell shown now (tests read it).
func cell() -> int:
	return _cell
