class_name CueArt
extends RefCounted
## How the fight's cues (FightCues) are drawn: painted cards with soft shadows and a hand's wobble in
## their edge, and one small sign for each thing a button can be (the types, a plain strike, mend,
## guard, ball, team). Everything is drawn; cue_paint.gdshader lays brushwork over it.

const INK: Color = Color(0.2, 0.12, 0.17)
const CREAM: Color = Color(1.0, 0.97, 0.9)
const PAINT: String = "res://assets/battle/cue_paint.gdshader"
const BRUSH: String = "res://assets/titans/look/land_noise.png"
const TYPES: Array[String] = ["fire", "water", "nature", "storm", "cosmic"]

static var _font: Font
static var _paint: ShaderMaterial


## The game's font, made once: GameTheme.font() makes a new one each time, too dear for every frame.
static func font() -> Font:
	if _font == null:
		_font = GameTheme.font()
	return _font


static func paint() -> ShaderMaterial:
	if _paint == null:
		_paint = ShaderMaterial.new()
		_paint.shader = load(PAINT)
		_paint.set_shader_parameter(&"brush", load(BRUSH))
	return _paint


static func wide(words: String, size: int) -> float:
	return font().get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x


static func disc(on: CanvasItem, at: Vector2, radius: float, of: Color) -> void:
	on.draw_colored_polygon(_oval(at, Vector2(radius, radius)), of)


static func _oval(at: Vector2, reach: Vector2, turn: float = 0.0) -> PackedVector2Array:
	var points := PackedVector2Array()
	for i: int in 24:
		points.append(at + (Vector2.from_angle(TAU * i / 24.0) * reach).rotated(turn))
	return points


## A card's outline: `box` big, its top `lean` px to the right of its foot, round corners and edges
## that wander a little, as a brush does.
static func card(box: Vector2, lean: float, round_by: float = 20.0) -> PackedVector2Array:
	var corners: Array[Vector2] = [Vector2(lean, 0.0), Vector2(box.x + lean, 0.0), Vector2(box.x, box.y), Vector2(0.0, box.y)]
	var line := PackedVector2Array()
	for i: int in 4:
		var p: Vector2 = corners[i]
		var from: Vector2 = p.move_toward(corners[(i + 3) % 4], round_by)
		var to: Vector2 = p.move_toward(corners[(i + 1) % 4], round_by)
		for k: int in 5:
			var u: float = k / 4.0
			line.append(from.lerp(p, u).lerp(p.lerp(to, u), u))
		var next: Vector2 = corners[(i + 1) % 4].move_toward(p, round_by)
		var steps: int = maxi(1, int(to.distance_to(next) / 36.0))
		var out: Vector2 = (next - to).normalized().orthogonal()
		for k: int in range(1, steps):
			line.append(to.lerp(next, float(k) / steps) + out * 1.6 * sin(k * 2.3 + i * 1.7))
	return line


## A closed line round `shape`.
static func rim(on: CanvasItem, shape: PackedVector2Array, of: Color, thick: float) -> void:
	var line: PackedVector2Array = shape.duplicate()
	line.append(shape[0])
	line.append(shape[1])
	on.draw_polyline(line, of, thick, true)


## `shape` moved by `by`.
static func moved(shape: PackedVector2Array, by: Vector2) -> PackedVector2Array:
	return Transform2D(0.0, by) * shape


## A card at `at`: a soft shadow, a rim in `colour` on a darker one, and its `fill`.
static func draw_card(on: CanvasItem, shape: PackedVector2Array, colour: Color, fill: Color, alpha: float) -> void:
	for k: int in 3:
		on.draw_colored_polygon(moved(shape, Vector2(2.0, 4.0) * (k + 1)), Color(INK, 0.13 * alpha))
	rim(on, shape, Color(colour.darkened(0.5), alpha), 13.0)
	rim(on, shape, Color(colour, alpha), 8.0)
	on.draw_colored_polygon(shape, Color(fill, alpha))


## What `move` is, as a sign: its care, its type, or a plain strike.
static func sign_of(move: GameTitans.Move) -> String:
	if move.kind == "guard" or move.kind == "heal":
		return move.kind
	return "strike" if move.type.is_empty() else move.type


static func sign_colour(sign_name: String) -> Color:
	match sign_name:
		"guard":
			return Color(0.42, 0.62, 0.92)
		"heal":
			return Color(0.32, 0.76, 0.42)
		"team":
			return Color(0.3, 0.5, 0.86)
		"ball":
			return Color(0.2, 0.36, 0.72)
		"strike":
			return Color(0.6, 0.58, 0.62)
		"!":
			return Color(0.95, 0.4, 0.26)
	return FightScreenFx.type_colour(sign_name)


## A sign in a disc of its colour, `r` its radius.
static func draw_sign(on: CanvasItem, sign_name: String, at: Vector2, r: float, alpha: float) -> void:
	var of: Color = sign_colour(sign_name)
	disc(on, at + Vector2(1.5, 3.0), r + 3.0, Color(INK, 0.22 * alpha))
	disc(on, at, r + 3.0, Color(of.darkened(0.45), alpha))
	disc(on, at, r, Color(of, alpha))
	disc(on, at - Vector2(0.0, r * 0.12), r * 0.8, Color(of.lightened(0.14), alpha))
	var white := Color(1.0, 0.99, 0.95, alpha)
	var s: float = r * 0.68
	match sign_name:
		"fire":
			on.draw_colored_polygon(_at(at, s, [0.05, -1.1, 0.34, -0.55, 0.62, -0.2, 0.7, 0.3, 0.42, 0.8, 0.0, 0.98, -0.42, 0.8, -0.7, 0.3, -0.56, -0.18, -0.3, -0.05, -0.2, -0.55]), white)
			on.draw_colored_polygon(_at(at, s, [0.04, 0.0, 0.28, 0.36, 0.22, 0.7, 0.0, 0.84, -0.22, 0.7, -0.26, 0.4]), Color(of, alpha))
		"water":
			var drop := PackedVector2Array([at + Vector2(0.0, -1.1) * s])
			for i: int in 17:
				var a: float = -0.45 + (PI + 0.9) * i / 16.0
				drop.append(at + Vector2(cos(a) * 0.66, 0.3 + sin(a) * 0.66) * s)
			on.draw_colored_polygon(drop, white)
		"nature":
			on.draw_colored_polygon(_at(at, s, [0.85, -0.85, 0.8, -0.1, 0.45, 0.5, -0.1, 0.68, -0.55, 0.5, -0.68, 0.0, -0.4, -0.5, 0.15, -0.78]), white)
			on.draw_line(at + Vector2(-0.85, 0.9) * s, at + Vector2(0.4, -0.4) * s, white, r * 0.12, true)
			on.draw_line(at + Vector2(-0.42, 0.45) * s, at + Vector2(0.42, -0.42) * s, Color(of, alpha), r * 0.08, true)
		"storm":
			on.draw_colored_polygon(_at(at, s, [0.3, -1.05, -0.62, 0.16, -0.08, 0.16, -0.3, 1.05, 0.62, -0.2, 0.08, -0.2]), white)
		"guard":
			on.draw_colored_polygon(_at(at, s, [0.0, -1.0, 0.8, -0.72, 0.74, 0.15, 0.42, 0.66, 0.0, 1.0, -0.42, 0.66, -0.74, 0.15, -0.8, -0.72]), white)
		"heal":
			on.draw_colored_polygon(_at(at, s, [-0.28, -0.85, 0.28, -0.85, 0.28, -0.28, 0.85, -0.28, 0.85, 0.28, 0.28, 0.28, 0.28, 0.85, -0.28, 0.85, -0.28, 0.28, -0.85, 0.28, -0.85, -0.28, -0.28, -0.28]), white)
		"ball":
			_draw_ball(on, at, s, alpha)
		"team":
			for side: float in [-1.0, 1.0]:
				# Two heads and their shoulders.
				disc(on, at + Vector2(0.46 * side, -0.42) * s, s * 0.32, white)
				on.draw_colored_polygon(_at(at + Vector2(0.46 * s * side, 0.0), s, [-0.42, 0.75, -0.4, 0.3, -0.22, 0.04, 0.22, 0.04, 0.4, 0.3, 0.42, 0.75]), white)
		"!":
			on.draw_colored_polygon(_at(at, s, [-0.25, -1.0, 0.25, -1.0, 0.14, 0.3, -0.14, 0.3]), white)
			disc(on, at + Vector2(0.0, 0.74) * s, s * 0.21, white)
		"strike":
			on.draw_colored_polygon(_star(at, s, 4, 0.34), white)
		_:
			on.draw_colored_polygon(_star(at, s, 5, 0.46), white)


## The Tamer Ball as its model is: a cut blue crystal in a gold setting with two little horns.
static func _draw_ball(on: CanvasItem, at: Vector2, s: float, alpha: float) -> void:
	var gold := Color(1.0, 0.8, 0.32, alpha)
	for side: float in [-1.0, 1.0]:
		on.draw_colored_polygon(_at(at, s, [0.2 * side, -0.78, 0.62 * side, -1.22, 0.62 * side, -0.6]), gold)
	disc(on, at, s * 0.98, gold)
	var rim_points := PackedVector2Array()
	var table := PackedVector2Array()
	for i: int in 8:
		var way := Vector2.from_angle(TAU * (i + 0.5) / 8.0)
		rim_points.append(at + way * s * 0.82)
		table.append(at + way * s * 0.42)
	on.draw_colored_polygon(rim_points, Color(0.36, 0.72, 1.0, alpha))
	for i: int in 8:
		# Facets lighter toward the top left, where the light is.
		var lit: float = 0.5 - 0.5 * Vector2.from_angle(TAU * (i + 1.0) / 8.0).dot(Vector2(0.7, 0.7))
		on.draw_colored_polygon(PackedVector2Array([rim_points[i], rim_points[(i + 1) % 8], table[(i + 1) % 8], table[i]]), Color(Color(0.2, 0.5, 0.92).lerp(Color(0.8, 0.95, 1.0), lit), alpha))
	on.draw_colored_polygon(table, Color(0.72, 0.92, 1.0, alpha))


static func _at(at: Vector2, by: float, xy: Array) -> PackedVector2Array:
	var points := PackedVector2Array()
	for i: int in range(0, xy.size(), 2):
		points.append(at + Vector2(xy[i], xy[i + 1]) * by)
	return points


static func _star(at: Vector2, r: float, points: int, inner: float) -> PackedVector2Array:
	var star := PackedVector2Array()
	for i: int in points * 2:
		star.append(at + Vector2.from_angle(-PI / 2.0 + PI * i / points) * r * (1.0 if i % 2 == 0 else inner))
	return star


## A small arrow pointing up (it hits harder) or right (this beats that).
static func draw_arrow(on: CanvasItem, at: Vector2, r: float, of: Color, up: bool) -> void:
	var shape := PackedVector2Array()
	for p: Vector2 in [Vector2(0.0, -1.0), Vector2(0.9, 0.05), Vector2(0.36, 0.05), Vector2(0.36, 0.95), Vector2(-0.36, 0.95), Vector2(-0.36, 0.05), Vector2(-0.9, 0.05)]:
		shape.append(at + (p if up else p.rotated(PI / 2.0)) * r)
	on.draw_colored_polygon(shape, of)
