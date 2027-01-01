class_name BuddyBubble
extends Node2D
## A little picture over the walking titan. Drawn at the screen's size, even from the high camera.

const LASTS: float = 2.0
const INK: Color = GameTheme.INK
const PAPER: Color = GameTheme.CREAM

const SPOTS: Dictionary[String, Vector2] = {"heart": Vector2(80, 0), "drop": Vector2(128, 0), "!": Vector2(80, 48), "z": Vector2(128, 48)}
static var _sheet: Texture2D

var picture: String = ""
var age: float = 0.0
var _drops: bool
var _steam: bool
var _chest: Vector2
var _side: float
var _tip: float
var _size: float


func _ready() -> void:
	clear()
	if _sheet == null:
		_sheet = _paint()


func pop(what: String, drops: bool = false, steam: bool = false) -> void:
	picture = what
	age = 0.0
	_side = 0.0
	_drops = drops
	_steam = steam
	queue_redraw()
	set_process(true)


func clear() -> void:
	picture = ""
	visible = false
	set_process(false)


func _process(delta: float) -> void:
	age += delta
	var pal := get_parent() as Buddy
	if age >= LASTS or not pal.is_visible_in_tree() or pal._tamer.held:
		clear()
		return
	var eye: Camera3D = get_viewport().get_camera_3d()
	var head: Vector3 = pal.figure.global_position + Vector3.UP * pal.figure.height
	visible = eye != null and eye.is_position_in_frustum(head)
	if not visible:
		return
	var top: Vector2 = eye.unproject_position(head)
	var tamer: Vector2 = eye.unproject_position(pal._tamer.global_position + Vector3.UP)
	# Leave room for the tamer. Keep to one side while their heads cross.
	var gap: float = top.x - tamer.x
	if _side == 0.0 or absf(gap) > 150.0:
		_side = -1.0 if gap < 0.0 else 1.0
	var chest: Vector2 = eye.unproject_position(head - Vector3.UP * pal.figure.height * 0.4)
	_size = clampf(top.distance_to(chest) / 58.0, 0.45, 1.3)
	var aside: float = (1.0 - smoothstep(0.0, 150.0, absf(gap))) * _side
	position = top + Vector2(aside * (42.0 + 50.0 * _size), -72.0 + 38.0 * absf(aside) * (1.3 - _size))
	position = position.clamp(Vector2(48, 48), get_viewport_rect().size - Vector2(48, 52))
	_chest = chest - position
	_tip = Vector2.DOWN.angle_to(_chest)
	modulate.a = smoothstep(0.0, 0.12, age) * (1.0 - smoothstep(LASTS - 0.25, LASTS, age))
	queue_redraw()


func _draw() -> void:
	if picture.is_empty():
		return
	if _drops or _steam:
		_spray()
	draw_set_transform(Vector2.ZERO, _tip)
	draw_texture_rect_region(_sheet, Rect2(-40, -40, 80, 96), Rect2(0, 0, 80, 96))
	draw_set_transform(Vector2.ZERO)
	draw_texture_rect_region(_sheet, Rect2(-24, -24, 48, 48), Rect2(SPOTS[picture], Vector2(48, 48)))


## A few beads thrown clear, a wisp rising off a fire titan.
func _spray() -> void:
	for i: int in 6:
		var t: float = (age - 0.12 - (i % 3) * 0.07) / 0.54
		if t <= 0.0 or t >= 1.0:
			continue
		var side: float = 1.0 if i < 3 else -1.0
		var out: float = side * (42.0 + 86.0 * t)
		var at := Vector2(out, 180.0 * t * t - (110.0 + 54.0 * (i % 3)) * t)
		if _steam:
			at = Vector2(out * 0.65, -95.0 * t)
		var wide: float = (20.0 + 32.0 * t if _steam else 16.0 - 6.0 * t) * _size
		var box := Rect2(_chest + at * _size - Vector2.ONE * wide * 0.5, Vector2.ONE * wide)
		var spot := Rect2(176, 48 if _steam else 0, 48, 48)
		draw_texture_rect_region(_sheet, box, spot, Color(Color.WHITE, sin(PI * t)))


## One little sheet, drawn once. The bubble turns to point at the titan. Its picture stays upright.
static func _paint() -> Texture2D:
	var sheet := Image.create(224, 96, false, Image.FORMAT_RGBA8)
	for y: int in 96:
		for x: int in 80:
			var p := Vector2(x - 39.5, y - 39.5)
			var edge: float = minf(p.length() - 36.0, maxf(absf(p.x) * 0.84 + (p.y - 49.0) * 0.54, 22.0 - p.y))
			sheet.set_pixel(x, y, Color(INK.lerp(PAPER, clampf(-3.5 - edge, 0.0, 1.0)), clampf(0.5 - edge, 0.0, 1.0)))
	sheet.blit_rect(MenuLook.heart_sticker().get_image(), Rect2i(0, 0, 48, 48), Vector2i(80, 0))
	for y: int in 48:
		for x: int in 48:
			var p := Vector2(x - 23.5, y - 23.5)
			var stem: float = p.distance_to(Vector2(0, clampf(p.y, -15.0, 2.0)))
			var bang: float = minf(stem, p.distance_to(Vector2(0, 16)))
			sheet.set_pixel(80 + x, 48 + y, Color(INK, clampf(5.5 - bang, 0.0, 1.0)))
			var bar: float = p.abs().distance_to(Vector2(minf(absf(p.x), 12.0), 13))
			var slash: float = p.distance_to(Geometry2D.get_closest_point_to_segment(p, Vector2(-12, 13), Vector2(12, -13)))
			sheet.set_pixel(128 + x, 48 + y, Color(INK, clampf(4.5 - minf(bar, slash), 0.0, 1.0)))
			var drop: float = p.distance_to(Vector2(0, 6)) - 14.5 if p.y > -1.5 else absf(p.x) * 0.86 - (p.y + 22.0) * 0.52
			var blue: Color = GameTheme.TYPE_COLORS["water"]
			var light: float = clampf(4.0 - p.distance_to(Vector2(-5, 4)), 0.0, 1.0)
			var colour: Color = INK.lerp(blue, clampf(-2.5 - drop, 0.0, 1.0)).lerp(Color.WHITE, light)
			sheet.set_pixel(128 + x, y, Color(colour, clampf(0.5 - drop, 0.0, 1.0)))
			sheet.set_pixel(176 + x, y, Color(blue.lerp(Color.WHITE, 1.0 - smoothstep(5.0, 16.0, (p + Vector2.ONE * 4.0).length())), 1.0 - smoothstep(18.0, 22.0, p.length())))
			sheet.set_pixel(176 + x, 48 + y, Color(PAPER, 0.52 * (1.0 - smoothstep(4.0, 23.0, p.length()))))
	return ImageTexture.create_from_image(sheet)
