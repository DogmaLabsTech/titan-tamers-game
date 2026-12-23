class_name MenuStream
extends Node2D
## A potion running from its bottle onto a titan: a round, shining stream that hangs from the bottle's mouth
## while it runs, thins to a thread as it falls, and turns into a soft glow where it lands.
## MenuStream.pour(page, mouth, target, colour); gone by itself.

## Seconds the first of it falls, how long the bottle runs, and how long the glow takes to go.
const FLIGHT: float = 0.16
const FLOW: float = 0.52
const AFTERGLOW: float = 0.4
const POINTS: int = 16
const CREAM: Color = Color(1.0, 0.97, 0.89)
const WIDE: float = 20.0
const DROPS: int = 5
## The glow's radius, and the sparks that leave it.
const GLOW: float = 70.0
const SPARKS: int = 12
## Where on the target it lands (shares of its size): the titan's head.
const LANDS: Vector2 = Vector2(0.5, 0.24)

var _mouth: Callable
var _from: Vector2
var _to: Vector2
var _colour: Color
var _time: float = 0.0
var _ribbon: Line2D
var _glow: GradientTexture2D
## The bottle has stopped: its upper end is loose.
var _loose: bool = false


## `mouth` returns the place on the screen it runs from, asked for as long as it runs; `target`: what it lands
## on. It rides on `page`, over everything.
static func pour(page: Control, mouth: Callable, target: Control, colour: Color) -> MenuStream:
	if not page.is_inside_tree() or not target.is_inside_tree():
		return null
	var stream := MenuStream.new()
	stream.name = "Stream"
	stream.z_index = 8
	page.add_child(stream)
	stream._mouth = mouth
	stream._colour = colour
	stream._to = page.get_global_transform().affine_inverse() * (target.get_global_transform() * (target.size * LANDS))
	stream._glow = _soft_light(colour)
	stream._ribbon = _line(colour)
	stream.add_child(stream._ribbon)
	stream._follow()
	return stream


static func _soft_light(colour: Color) -> GradientTexture2D:
	var fade := Gradient.new()
	fade.offsets = PackedFloat32Array([0.0, 0.5, 0.72, 1.0])
	fade.colors = PackedColorArray([Color(1.0, 0.98, 0.90, 0.16), Color(1.0, 0.97, 0.86, 0.34), Color(colour.lightened(0.45), 0.42), Color(colour, 0.0)])
	var light := GradientTexture2D.new()
	light.gradient = fade
	light.fill = GradientTexture2D.FILL_RADIAL
	light.fill_from = Vector2(0.5, 0.5)
	light.fill_to = Vector2(1.0, 0.5)
	return light


static func _line(colour: Color) -> Line2D:
	var line := Line2D.new()
	line.width = WIDE
	line.width_curve = _shape(false)
	line.joint_mode = Line2D.LINE_JOINT_ROUND
	line.begin_cap_mode = Line2D.LINE_CAP_ROUND
	line.end_cap_mode = Line2D.LINE_CAP_ROUND
	line.antialiased = true
	# Across it: a cream edge, so it is seen on any titan, then its own colour with the light on its left.
	var across := Gradient.new()
	across.offsets = PackedFloat32Array([0.0, 0.13, 0.20, 0.32, 0.42, 0.52, 0.80, 0.87, 1.0])
	across.colors = PackedColorArray([CREAM, CREAM, colour.darkened(0.10), colour.lightened(0.85), colour.lightened(0.20), colour, colour.darkened(0.10), CREAM, CREAM])
	var paint := GradientTexture2D.new()
	paint.gradient = across
	paint.width = 4
	paint.height = 48
	paint.fill_from = Vector2(0.0, 1.0)
	paint.fill_to = Vector2(0.0, 0.0)
	line.texture = paint
	line.texture_mode = Line2D.LINE_TEXTURE_STRETCH
	return line


## As thick as the bottle's mouth where it leaves it, thinner as it falls; its loose end is a point.
static func _shape(loose: bool) -> Curve:
	var shape := Curve.new()
	shape.add_point(Vector2(0.0, 0.12 if loose else 1.0))
	shape.add_point(Vector2(0.3, 0.74))
	shape.add_point(Vector2(1.0, 0.36))
	return shape


func _follow() -> void:
	if _mouth.is_valid():
		_from = (get_parent() as Control).get_global_transform().affine_inverse() * (_mouth.call() as Vector2)


## Where on its way something is that left `ago` seconds since (0 the mouth, 1 there): out of the mouth a
## little to the side, then down, faster and faster.
func _on_way(ago: float) -> Vector2:
	var t: float = clampf(ago / FLIGHT, 0.0, 1.0)
	t = t * (0.55 + 0.45 * t)
	var bend := Vector2(lerpf(_from.x, _to.x, 0.5) + 12.0, _from.y + 4.0)
	return _from.lerp(bend, t).lerp(bend.lerp(_to, t), t)


func _process(delta: float) -> void:
	_time += delta
	if _time > FLIGHT + FLOW + AFTERGLOW:
		queue_free()
		return
	if _time <= FLOW:
		_follow()
	var head: float = minf(_time, FLIGHT)
	var tail: float = clampf(_time - FLOW, 0.0, FLIGHT)
	var points := PackedVector2Array()
	if head - tail > 0.01:
		for i: int in POINTS:
			var ago: float = lerpf(tail, head, i / float(POINTS - 1))
			var share: float = ago / FLIGHT
			points.append(_on_way(ago) + Vector2(sin(share * 7.0 - _time * 30.0) * 2.6 * share, 0.0))
	if tail > 0.0 and not _loose:
		_loose = true
		_ribbon.width_curve = _shape(true)
	_ribbon.points = points
	queue_redraw()


func _draw() -> void:
	# The last drops, after the stream.
	for k: int in DROPS:
		var ago: float = _time - FLOW - 0.03 * k
		if ago > 0.0 and ago < FLIGHT:
			_drop(_on_way(ago) + Vector2(3.0 * sin(k * 2.4), 0.0), 7.0 - 0.8 * k)
	# Where it lands: a soft light that grows while it runs and goes after it, with sparks flying off it.
	var since: float = _time - FLIGHT
	if since <= 0.0:
		return
	var strong: float = smoothstep(0.0, 0.15, since) * (1.0 - smoothstep(FLOW, FLOW + AFTERGLOW, since))
	var wide: float = GLOW * (0.75 + 0.25 * smoothstep(0.0, FLOW, since) + 0.04 * sin(_time * 22.0))
	draw_texture_rect(_glow, Rect2(_to - Vector2(wide, wide), Vector2(wide, wide) * 2.0), false, Color(1.0, 1.0, 1.0, strong))
	for k: int in SPARKS:
		var age: float = since - FLOW * k / SPARKS
		if age <= 0.0 or age > AFTERGLOW:
			continue
		var share: float = age / AFTERGLOW
		var way := Vector2.from_angle(TAU * ((k * 5) % SPARKS) / SPARKS + 0.3)
		draw_circle(_to + way * lerpf(wide * 0.45, wide * 1.05, share), 5.0 * (1.0 - share), Color(CREAM, 1.0 - share), true, -1.0, true)


func _drop(at: Vector2, wide: float) -> void:
	if wide < 0.6:
		return
	draw_circle(at, wide + 2.0, CREAM, true, -1.0, true)
	draw_circle(at + Vector2(-0.08, -0.12) * wide, wide * 0.80, _colour, true, -1.0, true)
	draw_circle(at + Vector2(-0.30, -0.34) * wide, wide * 0.30, Color(1.0, 1.0, 1.0, 0.9), true, -1.0, true)
