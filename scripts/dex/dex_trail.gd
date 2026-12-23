class_name DexTrail
extends Control
## Paw prints in ink across a page about a titan not caught yet: somebody went this way. (The same prints for every
## titan: they tell nothing about it.)

const APART: float = 50.0
const SIDE: float = 15.0

## From where to where, as shares of this node's room, and how far the way bends up in its middle.
var from: Vector2 = Vector2(0.03, 0.80)
var to: Vector2 = Vector2(0.97, 0.45)
var bend: float = 0.25


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	material = DexLook.stamp_look()


func _draw() -> void:
	if size.y > 50.0:
		walk(self, from * size, to * size, bend * size.y)


## The prints of one walk on `on`, left and right, the last ones the freshest.
static func walk(on: CanvasItem, start: Vector2, end: Vector2, up: float) -> void:
	var way := Curve2D.new()
	var across := Vector2(start.distance_to(end) * 0.36, 0.0)
	way.add_point(start, Vector2.ZERO, across + Vector2(0.0, -up))
	way.add_point(end, -across + Vector2(0.0, up * 0.5), Vector2.ZERO)
	var long: float = way.get_baked_length()
	var many: int = maxi(1, int(long / APART))
	for k: int in many + 1:
		var gone: float = long * k / many
		var here: Vector2 = way.sample_baked(gone)
		var ahead: Vector2 = way.sample_baked(minf(gone + 6.0, long)) - way.sample_baked(maxf(gone - 6.0, 0.0))
		var side: float = 1.0 if k % 2 == 0 else -1.0
		on.draw_set_transform(here + ahead.normalized().orthogonal() * SIDE * side, ahead.angle() + PI / 2.0 + 0.12 * side)
		_paw(on, Color(MenuLook.INK_SOFT, lerpf(0.30, 0.72, float(k) / many)))
	on.draw_set_transform(Vector2.ZERO)


## One paw, its toes up: a pad of three lobes and four toes.
static func _paw(on: CanvasItem, ink: Color) -> void:
	var pad := PackedVector2Array()
	for k: int in 32:
		var a: float = TAU * k / 32.0
		pad.append(Vector2(cos(a) * 11.5, sin(a) * 9.0 + 4.0) * (1.0 + 0.10 * cos(3.0 * a + PI / 2.0)))
	on.draw_colored_polygon(pad, ink)
	pad.append(pad[0])
	on.draw_polyline(pad, ink, 1.0, true)
	for toe: Array in [[Vector2(-12.5, -6.0), 4.1], [Vector2(-4.8, -12.5), 4.7], [Vector2(4.8, -12.5), 4.7], [Vector2(12.5, -6.0), 4.1]]:
		on.draw_circle(toe[0], toe[1], ink, true, -1.0, true)
