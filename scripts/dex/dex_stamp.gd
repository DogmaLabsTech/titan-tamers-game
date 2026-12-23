class_name DexStamp
extends Control
## The ink stamp at the foot of a titan's page, where there is no evolution line to fill it: "Caught!" in two rings, a
## little askew, in the type's colour; or "Not yet" in grey ink, on the page of one not caught.

const CAUGHT: String = "Caught!"
const NOT_YET: String = "Not yet"
const TILT: float = -0.17

var words: String = CAUGHT:
	set(value):
		words = value
		queue_redraw()
var colour: Color = Color.BLACK:
	set(value):
		colour = value
		queue_redraw()


func _ready() -> void:
	# The paper shows through the ink.
	material = DexLook.stamp_look()


## How big it is in a space of this size.
static func radius(space: Vector2) -> float:
	return minf(space.y * 0.5 - 6.0, 92.0)


func _draw() -> void:
	var r: float = radius(size)
	if r < 40.0:
		return
	var ink := Color(colour.darkened(0.12), 0.80 * colour.a)
	draw_set_transform(Vector2(size.x - r - 34.0, size.y - r - 10.0), TILT)
	draw_arc(Vector2.ZERO, r, 0.0, TAU, 96, ink, r * 0.055, true)
	draw_arc(Vector2.ZERO, r * 0.88, 0.0, TAU, 96, ink, r * 0.022, true)
	for side: float in [-1.0, 1.0]:
		for k: int in 3:
			_star(Vector2((k - 1) * r * 0.34, side * r * (0.60 if k == 1 else 0.52)), r * (0.13 if k == 1 else 0.09), ink)
	var font: Font = MenuLook.round_font()
	var pixels: int = roundi(r * 0.42)
	var wide: float = font.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, pixels).x
	var band := StyleBoxFlat.new()
	band.bg_color = ink
	band.set_corner_radius_all(roundi(r * 0.10))
	band.anti_aliasing_size = 1.2
	draw_style_box(band, Rect2(-r * 1.10, -r * 0.29, r * 2.20, r * 0.58))
	draw_string(font, Vector2(-wide / 2.0, pixels * 0.36), words, HORIZONTAL_ALIGNMENT_LEFT, -1, pixels, MenuLook.PAPER_BRIGHT)


func _star(at: Vector2, r: float, ink: Color) -> void:
	var points := PackedVector2Array()
	for k: int in 10:
		points.append(at + Vector2.from_angle(PI * k / 5.0 - PI / 2.0) * r * (1.0 if k % 2 == 0 else 0.45))
	draw_colored_polygon(points, ink)
	points.append(points[0])
	draw_polyline(points, ink, 1.0, true)  # (A polygon alone has jagged edges.)
