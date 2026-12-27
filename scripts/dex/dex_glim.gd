class_name DexGlim
extends Control
## Glim, the Titan-dex's guide: a little lantern firefly, our own design (scripts/dex/blender/build_glim.py), put together from
## one sheet of pictures: its wings, its body with a face for every mouth and every look of its eyes, and the glow of its
## light. It flies where it is, blinks, and its mouth goes with what it says (`mouth`: DexTalk.Line).

const SHEET: String = "res://assets/dex/guide/glim.webp"
const CELL: float = 384.0
enum Eyes { OPEN, BLINK, HAPPY }
const WINGS_ROW: int = 3
## The wings' pictures as they beat, and how many beats of them a second.
const BEAT: Array[int] = [0, 1, 2, 1]
const FAST: float = 17.0
const BLINK: float = 0.13

## 0 shut, 1 a little open, 2 wide, 3 round.
var mouth: int = 0
var talking: bool = false
var _time: float = 0.0
var _next_blink: float = 2.0
var _happy: float = 0.0
var _bright: float = 0.6
var _sheet: Texture2D
var _glow: GradientTexture2D


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_sheet = load(SHEET) as Texture2D
	_glow = GradientTexture2D.new()
	_glow.fill = GradientTexture2D.FILL_RADIAL
	_glow.fill_from = Vector2(0.5, 0.5)
	_glow.fill_to = Vector2(1.0, 0.5)
	_glow.width = 128
	_glow.height = 128
	_glow.gradient = Gradient.new()
	_glow.gradient.offsets = PackedFloat32Array([0.0, 0.35, 1.0])
	_glow.gradient.colors = PackedColorArray([Color(1.0, 0.82, 0.36, 0.95), Color(1.0, 0.70, 0.24, 0.38), Color(1.0, 0.62, 0.18, 0.0)])


## It smiles with its eyes for a moment.
func smile(seconds: float = 1.3) -> void:
	_happy = seconds


func _process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	_time += delta
	_happy = maxf(0.0, _happy - delta)
	_next_blink -= delta
	if _next_blink < -BLINK:
		# (Not by chance: a still taken at the same moment is the same picture.)
		_next_blink = 2.1 + 1.6 * absf(sin(_time * 3.7))
	_bright = lerpf(_bright, 1.0 if talking and mouth > 0 else (0.75 if talking else 0.55), 1.0 - exp(-delta * 14.0))
	queue_redraw()


func _eyes() -> Eyes:
	if _happy > 0.0:
		return Eyes.HAPPY
	return Eyes.BLINK if _next_blink < 0.0 else Eyes.OPEN


func _draw() -> void:
	var side: float = minf(size.x, size.y)
	var bob: float = sin(_time * 2.3) * side * 0.022
	var lean: float = sin(_time * 1.35) * 0.035 + (sin(_time * 7.0) * 0.022 if talking else 0.0)
	var middle: Vector2 = size / 2.0 + Vector2(sin(_time * 1.1) * side * 0.012, bob)
	var all := Rect2(-Vector2.ONE * side / 2.0, Vector2.ONE * side)
	draw_set_transform(middle, lean)
	# Its light, from its lantern.
	var glow: float = side * (0.94 + 0.10 * sin(_time * 3.1))
	draw_texture_rect(_glow, Rect2(Vector2(0.0, side * 0.27) - Vector2.ONE * glow / 2.0, Vector2.ONE * glow), false, Color(1.0, 1.0, 1.0, 0.80 * _bright))
	draw_texture_rect_region(_sheet, all, _cell(BEAT[int(_time * FAST) % BEAT.size()], WINGS_ROW))
	draw_texture_rect_region(_sheet, all, _cell(clampi(mouth, 0, 3), _eyes()))


static func _cell(across: int, down: int) -> Rect2:
	return Rect2(Vector2(across, down) * CELL, Vector2.ONE * CELL)
