class_name HudSlab
extends Control
## The one panel the fight's HUD is made of (FightHud's tiles, plates, box of lines and cards): a
## slanted, softly rounded slab with a painted face, drawn by assets/battle/hud_slab.gdshader in one
## rectangle. It fills its parent, takes no input and leans inside its own box.
##   var slab := HudSlab.make(HudSlab.top, HudSlab.low)
##   slab.paint(colour, 0.35)   a wash of paint from its left
##   slab.set_part("glow", c)   any of the shader's settings (sent only when it changes)

const SHADER: Shader = preload("res://assets/battle/hud_slab.gdshader")
const BRUSH: Texture2D = preload("res://assets/titans/look/land_noise.png")
## The slant of every panel and bar: the tops lean forward (px across for each px up).
const LEAN: float = 0.2
## Room round the box for the shadow and the glow (px).
const PAD: float = 34.0
## A panel's own dark face, top and bottom: warm plum over the sunny field, deep blue over a villain's
## purple night (set_night, before the HUD is built).
const DAY: Array[Color] = [Color(0.51, 0.35, 0.45, 0.95), Color(0.32, 0.19, 0.33, 0.95)]
const NIGHT: Array[Color] = [Color(0.2, 0.22, 0.42, 0.97), Color(0.07, 0.08, 0.2, 0.97)]
static var top: Color = DAY[0]
static var low: Color = DAY[1]

var look: ShaderMaterial
var _sent: Dictionary[String, Variant] = {}


static func set_night(on: bool) -> void:
	top = NIGHT[0] if on else DAY[0]
	low = NIGHT[1] if on else DAY[1]


static func make(upper: Color = top, lower: Color = low, radius: float = 18.0) -> HudSlab:
	var slab := HudSlab.new()
	slab.set_part("face_top", upper)
	slab.set_part("face_low", lower)
	slab.set_part("radius", radius)
	return slab


func _init() -> void:
	name = "Slab"
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	look = ShaderMaterial.new()
	look.shader = SHADER
	look.set_shader_parameter("brush", BRUSH)
	look.set_shader_parameter("lean", LEAN)
	material = look
	resized.connect(_fit)


func _ready() -> void:
	_fit()


func _fit() -> void:
	set_part("box", size)
	queue_redraw()


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size).grow(PAD), Color.WHITE)


func set_part(part: String, value: Variant) -> void:
	if _sent.has(part) and _sent[part] == value:
		return
	_sent[part] = value
	look.set_shader_parameter(part, value)


func faces(upper: Color, lower: Color) -> void:
	set_part("face_top", upper)
	set_part("face_low", lower)


## A wash of `colour` over `reach` of the width, from the left (or the right), with a type's own brush
## stroke (HudArt.stroke_of; 0: a dry brush).
func paint(colour: Color, reach: float, from_right: bool = false, stroke: int = 0) -> void:
	set_part("stroke", stroke)
	set_part("wash", colour)
	set_part("wash_reach", reach)
	set_part("wash_side", 1.0 if from_right else 0.0)


func rim(colour: Color, width: float) -> void:
	set_part("rim", colour)
	set_part("rim_width", width)


func glow(colour: Color, reach: float = 20.0) -> void:
	set_part("glow", colour)
	set_part("glow_size", minf(reach, PAD))


## `texture` clipped to the slab at `where` (px of this control); null takes it off.
func picture(texture: Texture2D, where: Rect2 = Rect2()) -> void:
	set_part("picture", texture)
	set_part("picture_at", Vector4(where.position.x, where.position.y, where.size.x, where.size.y) if texture != null else Vector4.ZERO)
