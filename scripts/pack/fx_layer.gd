class_name FxLayer
extends Control
## The light show around the pack and the cards, over the whole screen: a dark room round the focus, turning beams of
## light, a glow and a ring of light (one shader, assets/pack/show_light.gdshader, on a layer under the rest), stars and
## paper confetti that fly and fall, and a white flash. The screen sets where
## (`focus`) and how much; the stars and the paper move on their own in _process.

const LIGHT_SHADER: Shader = preload("res://assets/pack/show_light.gdshader")

const GRAVITY: float = 900.0
const CONFETTI: Array[Color] = [Color(1.0, 0.4, 0.4), Color(0.4, 0.8, 1.0), Color(0.5, 1.0, 0.5), Color(1.0, 0.85, 0.3), Color(0.85, 0.5, 1.0)]

## The middle of the show, in this layer's pixels.
var focus: Vector2 = Vector2.ZERO:
	set(value):
		focus = value
		_tell(&"focus", value)
## Turning rays behind the focus, 0 (none) to 1, in `rays_color`.
var rays: float = 0.0:
	set(value):
		rays = clampf(value, 0.0, 1.0)
		_tell(&"rays", rays)
var rays_color: Color = Color.WHITE:
	set(value):
		rays_color = value
		_tell(&"rays_colour", value)
## The screen darkens around the focus, 0 to 1.
var dim: float = 0.0:
	set(value):
		dim = clampf(value, 0.0, 1.0)
		_tell(&"dim", dim)
## A white flash over everything, 0 to 1.
var flash: float = 0.0:
	set(value):
		flash = clampf(value, 0.0, 1.0)
		queue_redraw()
## A ring of light leaving the focus: 0 to 1 is its life (it grows and fades); 0 is none.
var ring: float = 0.0:
	set(value):
		ring = clampf(value, 0.0, 1.0)
		_tell(&"ring", ring)
var ring_color: Color = Color.WHITE:
	set(value):
		ring_color = value
		_tell(&"ring_colour", value)
## A soft glow behind the card, 0 to 1, in `aura_color`: it tells how special the card is.
var aura: float = 0.0:
	set(value):
		aura = clampf(value, 0.0, 1.0)
		_tell(&"aura", aura)
var aura_color: Color = Color.WHITE:
	set(value):
		aura_color = value
		_tell(&"aura_colour", value)
## How far the glow reaches, across and down.
var aura_size: Vector2 = Vector2(560.0, 860.0):
	set(value):
		aura_size = value
		_tell(&"aura_size", value)
var _light: ColorRect
var _spot: GradientTexture2D
var _spin: float = 0.0
## Each spark: [position, velocity, colour, seconds left, size, turn, a piece of paper].
var _sparks: Array[Array] = []


func _ready() -> void:
	_spot = ShopRoom.soft_spot()
	_light = ColorRect.new()
	_light.name = "Light"
	_light.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_light.set_anchors_preset(Control.PRESET_FULL_RECT)
	_light.show_behind_parent = true
	var shows := ShaderMaterial.new()
	shows.shader = LIGHT_SHADER
	_light.material = shows
	add_child(_light)
	resized.connect(func() -> void: _tell(&"area", size))
	for told: Array in [[&"area", size], [&"focus", focus], [&"rays", rays], [&"rays_colour", rays_color], [&"dim", dim], [&"ring", ring],
			[&"ring_colour", ring_color], [&"aura", aura], [&"aura_colour", aura_color], [&"aura_size", aura_size]]:
		_tell(told[0], told[1])


## Hands the light's shader a value; with nothing lit the layer is not drawn at all.
func _tell(what: StringName, value: Variant) -> void:
	if _light == null:
		return
	(_light.material as ShaderMaterial).set_shader_parameter(what, value)
	_light.visible = dim > 0.0 or rays > 0.0 or aura > 0.0 or (ring > 0.0 and ring < 1.0)


## Throws `count` sparks out of the focus: in `color`, mixed with confetti colours when `confetti`.
func burst(count: int, color: Color, confetti: bool = false) -> void:
	for i: int in count:
		var angle: float = randf() * TAU
		var speed: float = randf_range(350.0, 900.0)
		var paper: bool = confetti and i % 2 == 0
		var c: Color = CONFETTI[i % CONFETTI.size()] if paper else color.lightened(0.2 + randf() * 0.5)
		_sparks.append([focus, Vector2.from_angle(angle) * speed + Vector2(0.0, -250.0), c, randf_range(0.9, 1.6), randf_range(9.0, 20.0), randf() * TAU, paper])
	queue_redraw()


func spark_count() -> int:
	return _sparks.size()


## Stops everything at once (leaving the screen, or skipping).
func clear() -> void:
	_sparks.clear()
	rays = 0.0
	dim = 0.0
	flash = 0.0
	ring = 0.0
	aura = 0.0


func _process(delta: float) -> void:
	_spin += delta * (0.4 + rays * 0.6)
	if rays > 0.0:
		_tell(&"spin", _spin)
	if _sparks.is_empty():
		return
	var alive: Array[Array] = []
	for s: Array in _sparks:
		var v: Vector2 = s[1]
		# The air slows them; paper flutters down, stars fall faster.
		s[1] = v * exp(-(2.6 if s[6] else 1.5) * delta) + Vector2(0.0, GRAVITY * (0.55 if s[6] else 0.7) * delta)
		s[0] = (s[0] as Vector2) + v * delta
		s[3] = float(s[3]) - delta
		if float(s[3]) > 0.0:
			alive.append(s)
	_sparks = alive
	queue_redraw()


func _draw() -> void:
	for s: Array in _sparks:
		var c: Color = s[2]
		c.a = smoothstep(0.0, 0.45, float(s[3]))
		var at: Vector2 = s[0]
		var big: float = s[4]
		if s[6]:
			_paper(at, big, float(s[5]) + _spin * 9.0, c)
		else:
			_star(at, big * (0.7 + 0.3 * sin(_spin * 26.0 + float(s[5]))), float(s[5]), c)
	if flash > 0.0:
		draw_rect(Rect2(Vector2.ZERO, size), Color(1.0, 0.98, 0.93, flash))


## A small piece of paper turning over as it falls: thin when it is seen from its edge, darker on its back.
func _paper(at: Vector2, big: float, turn: float, color: Color) -> void:
	var across: Vector2 = Vector2.from_angle(turn * 0.35) * big * 0.62
	var down: Vector2 = across.orthogonal() * 0.62 * cos(turn)
	var c: Color = color if cos(turn) > 0.0 else Color(color.darkened(0.28), color.a)
	if absf(cos(turn)) > 0.06:
		draw_colored_polygon(PackedVector2Array([at - across - down, at + across - down, at + across + down, at - across + down]), c)


## A four-pointed star of light with a soft glow round it.
func _star(at: Vector2, big: float, turn: float, color: Color) -> void:
	draw_texture_rect(_spot, Rect2(at - Vector2.ONE * big * 1.9, Vector2.ONE * big * 3.8), false, Color(color, color.a * 0.5))
	var points: PackedVector2Array = []
	for i: int in 8:
		points.append(at + Vector2.from_angle(TAU * i / 8.0 + turn * 0.2) * (big if i % 2 == 0 else big * 0.26))
	draw_colored_polygon(points, Color(color.lightened(0.55), color.a))
