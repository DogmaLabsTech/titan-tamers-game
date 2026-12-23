class_name HudBar
extends Control
## A slanted bar of the fight's HUD (health, XP), drawn by assets/battle/hud_bar.gdshader in one
## rectangle. `part` and `trail` are shares of the whole (0..1).

const SHADER: Shader = preload("res://assets/battle/hud_bar.gdshader")

var look: ShaderMaterial
var _sent: Dictionary[String, Variant] = {}


static func make(colour: Color, ticks: int = 0, radius: float = 8.0) -> HudBar:
	var bar := HudBar.new()
	bar.set_part("colour", colour)
	bar.set_part("ticks", float(ticks))
	bar.set_part("radius", radius)
	return bar


func _init() -> void:
	name = "Bar"
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	look = ShaderMaterial.new()
	look.shader = SHADER
	look.set_shader_parameter("lean", HudSlab.LEAN)
	material = look
	resized.connect(_fit)


func _ready() -> void:
	_fit()


func _fit() -> void:
	set_part("box", size)
	queue_redraw()


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color.WHITE)


func set_part(part: String, value: Variant) -> void:
	if _sent.has(part) and _sent[part] == value:
		return
	_sent[part] = value
	look.set_shader_parameter(part, value)


## Shows `share` of the bar, with the chunk a hit left up to `chunk` (left out: none).
func fill(share: float, chunk: float = -1.0) -> void:
	set_part("part", clampf(share, 0.0, 1.0))
	set_part("trail", clampf(maxf(share, chunk), 0.0, 1.0))
