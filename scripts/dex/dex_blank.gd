class_name DexBlank
extends Control
## The foot of the right page, over which the stamp (DexStamp) is pressed. For a titan not caught yet it shows where to
## look: a picture postcard of the place, or an old brown one in the mist with a "?" while nobody knows; on a page with
## little room only paw prints that lead to the stamp.

const POSTCARD: String = "res://assets/dex/postcard.gdshader"
## No picture: only prints. NOTHING: not even those.
const PRINTS: String = ""
const NOTHING: String = "-"
const UNKNOWN: String = "?"
const TILT: float = -0.035
const SHAPE: float = 1.42

## A home's name (DexLook.HOME), UNKNOWN, PRINTS or NOTHING.
var picture: String = NOTHING:
	set(value):
		picture = value
		if is_node_ready():
			_show()
var _card: ColorRect
var _mark: Label
var _tape: ColorRect


func _ready() -> void:
	material = DexLook.stamp_look()
	_card = ColorRect.new()
	_card.name = "Postcard"
	_card.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_card)
	move_child(_card, 0)
	var look := ShaderMaterial.new()
	look.shader = load(POSTCARD) as Shader
	look.set_shader_parameter(&"grain", load(DexLook.TILE % "grain"))
	DexLook.wear(_card, look)
	_mark = MenuLook.rounded(MenuLook.ink("Mark", UNKNOWN, 96, Color(DexLook.PENCIL.darkened(0.25), 0.85)))
	_mark.set_anchors_preset(Control.PRESET_FULL_RECT)
	_mark.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_mark.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_card.add_child(_mark)
	_tape = ColorRect.new()
	_tape.name = "Tape"
	_tape.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_tape.color = Color(0.96, 0.80, 0.42, 0.78)
	_tape.size = Vector2(104.0, 30.0)
	_tape.pivot_offset = _tape.size / 2.0
	_tape.rotation = -0.06
	_card.add_child(_tape)
	resized.connect(_show)
	_show()


func _show() -> void:
	var known: bool = picture != UNKNOWN
	var tall: float = minf(size.y - 6.0, 330.0)
	var wide: float = minf(tall * SHAPE, size.x - 70.0)
	_card.visible = picture != NOTHING and picture != PRINTS and tall > 150.0
	if _card.visible:
		var look := _card.material as ShaderMaterial
		look.set_shader_parameter(&"painting", load(DexLook.HOME % (picture if known else "nature")))
		look.set_shader_parameter(&"known", 1.0 if known else 0.0)
		_mark.visible = not known
		_card.size = Vector2(wide, tall)
		_card.position = Vector2(maxf(0.0, (size.x - wide) * 0.5 - 24.0), (size.y - tall) * 0.5)
		_card.pivot_offset = _card.size / 2.0
		_card.rotation = TILT
		_tape.position = Vector2(wide * 0.5 - 52.0, 0.0)
	queue_redraw()


func _draw() -> void:
	if picture == NOTHING or _card.visible or size.y < 70.0:
		return
	var stamp: float = DexStamp.radius(size)
	var tall: float = minf(size.y, 170.0)
	DexTrail.walk(self, Vector2(20.0, size.y - tall * 0.34), Vector2(size.x - stamp * 2.0 - 84.0, size.y - tall * 0.52), tall * 0.10)
