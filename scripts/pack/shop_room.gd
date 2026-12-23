class_name ShopRoom
extends Control
## The back of Benny's card shop, the same shop as in Story Mode: a picture of a set modelled in Blender
## (scripts/pack/blender/build_shop_set.py: shelves, the niche the pack hangs before, frames and a string of bulbs),
## with what lives drawn over it here: the neon OPEN sign, a titan in each frame, the bulbs' glow and dust in the warm
## light. It stands centred, so it fits 4:3 and 16:9.

const SET: Texture2D = preload("res://assets/pack/shop-back.webp")
const GLOW: Color = Color(1.0, 0.80, 0.50)
const PINK: Color = Color("ff4f86")
## The set's pixels to one of the game's.
const FINER: float = 1.125
## The frames on the wall (their middle, from the screen's middle and top): the titan in each and its backdrop.
const POSTERS: Array[Array] = [["obsidraan", 528.0, "cosmic"], ["mossling", 736.0, "nature"]]
const POSTER_X: float = 455.0
const POSTER_SIZE: Vector2 = Vector2(180.0, 167.0)
const NEON: Rect2 = Rect2(350.0, 326.0, 210.0, 84.0)
const MOTES: int = 26

## The OPEN sign is lit and the pictures are bright. Off behind the end row, so its cards and names stand clear.
var decor: bool = true:
	set(value):
		decor = value
		queue_redraw()

var _age: float = 0.0
var _titans: Array[Texture2D] = []
var _worlds: Array[Texture2D] = []
var _spot: GradientTexture2D
## Drawn over the set each frame: the bulbs and the dust.
var _air: Control
var _lit: float = 1.0


func _ready() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	for poster: Array in POSTERS:
		_titans.append(load("res://assets/cards/cut/%s.webp" % poster[0]) as Texture2D)
		_worlds.append(load("res://assets/backdrops/battle-%s.webp" % poster[2]) as Texture2D)
	_spot = soft_spot()
	_air = Control.new()
	_air.name = "Air"
	_air.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_air.set_anchors_preset(Control.PRESET_FULL_RECT)
	var adds := CanvasItemMaterial.new()
	adds.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	_air.material = adds
	_air.draw.connect(_draw_air)
	add_child(_air)


## A round soft light, white in the middle and gone at its edge.
static func soft_spot() -> GradientTexture2D:
	var gradient := Gradient.new()
	gradient.offsets = PackedFloat32Array([0.0, 0.25, 0.6, 1.0])
	gradient.colors = PackedColorArray([Color.WHITE, Color(1, 1, 1, 0.55), Color(1, 1, 1, 0.13), Color(1, 1, 1, 0)])
	var texture := GradientTexture2D.new()
	texture.gradient = gradient
	texture.fill = GradientTexture2D.FILL_RADIAL
	texture.fill_from = Vector2(0.5, 0.5)
	texture.fill_to = Vector2(1.0, 0.5)
	texture.width = 64
	texture.height = 64
	return texture


func _process(delta: float) -> void:
	_age += delta
	# The sign flickers now and then.
	var at: float = fmod(_age, 7.0) / 7.0
	var lit: float = 0.55 if at > 0.955 and at < 0.975 else 1.0
	if lit != _lit:
		_lit = lit
		queue_redraw()
	_air.queue_redraw()


func _draw() -> void:
	var middle: float = size.x / 2.0
	# The set covers the screen; wider than 16:9 it grows a little.
	var shown: Vector2 = SET.get_size() / FINER
	var fit: float = maxf(1.0, maxf(size.x / shown.x, size.y / shown.y))
	draw_texture_rect(SET, Rect2(Vector2(middle - shown.x * fit / 2.0, 0.0), shown * fit), false)
	if decor:
		_neon(Rect2(Vector2(middle, 0.0) + NEON.position, NEON.size))
	for i: int in POSTERS.size():
		_poster(Vector2(middle + POSTER_X, POSTERS[i][1]), _titans[i], _worlds[i])


## The word in glass tubes: a wide glow on the board, the tube in its colour and its hot middle.
func _neon(rect: Rect2) -> void:
	var haze: Rect2 = rect.grow(70.0)
	draw_texture_rect(_spot, haze, false, Color(PINK, 0.42 * _lit))
	var box := StyleBoxFlat.new()
	box.draw_center = false
	box.set_corner_radius_all(26)
	var tube: Rect2 = rect.grow(-7.0)
	for step: Array in [[13, 0.10], [8, 0.28], [5, 1.0]]:
		box.border_color = Color(PINK, float(step[1]) * _lit)
		box.set_border_width_all(int(step[0]))
		draw_style_box(box, tube.grow((float(step[0]) - 5.0) / 2.0))
	box.border_color = Color(1.0, 0.86, 0.91, 0.95 * _lit)
	box.set_border_width_all(2)
	draw_style_box(box, tube.grow(-1.5))
	var font: Font = get_theme_default_font()
	var at := Vector2(rect.position.x, rect.position.y + 57.0)
	for step: Array in [[22, 0.10], [14, 0.22], [7, 0.85]]:
		draw_string_outline(font, at, "OPEN", HORIZONTAL_ALIGNMENT_CENTER, rect.size.x, 44, int(step[0]), Color(PINK, float(step[1]) * _lit))
	draw_string(font, at, "OPEN", HORIZONTAL_ALIGNMENT_CENTER, rect.size.x, 44, Color(1.0, 0.93, 0.95, _lit))


## A titan before its world, in one of the set's frames, with the frame's own shade on it.
func _poster(centre: Vector2, titan: Texture2D, world: Texture2D) -> void:
	var paper := Rect2(centre - POSTER_SIZE / 2.0, POSTER_SIZE)
	var window: Rect2 = paper.grow(-9.0)
	var source: Vector2 = world.get_size()
	var part: Vector2 = window.size * minf(source.x / window.size.x, source.y / window.size.y)
	draw_texture_rect_region(world, window, Rect2((source - part) / 2.0, part), Color(0.92, 0.86, 0.86) if decor else Color(0.42, 0.34, 0.44))
	var full: Vector2 = titan.get_size()
	var fit: float = minf(window.size.x / full.x, window.size.y / full.y) * 0.95
	var at := Rect2(window.get_center() - full * fit / 2.0, full * fit)
	draw_texture_rect(titan, Rect2(at.position + Vector2(3.0, 5.0), at.size), false, Color(0.0, 0.0, 0.0, 0.35))
	draw_texture_rect(titan, at, false, Color(0.96, 0.92, 0.90) if decor else Color(0.45, 0.38, 0.45))
	var shade := StyleBoxFlat.new()
	shade.draw_center = false
	for i: int in 4:
		shade.border_color = Color(0.12, 0.03, 0.10, 0.10)
		shade.set_border_width_all(2 + 3 * i)
		draw_style_box(shade, window)


## The bulbs glow and breathe; dust drifts through the light before the niche.
func _draw_air() -> void:
	var middle: float = size.x / 2.0
	for k: int in 7:
		for share: float in [0.12, 0.37, 0.63, 0.88]:
			var x: float = -60.0 + (k + share) * 310.0
			if x > 650.0 and x < 1398.0:
				continue
			var y: float = 182.0 + 46.0 * pow(sin(PI * share), 0.8)
			var at := Vector2(middle + (x - 1024.0) / FINER, y / FINER)
			var beat: float = 0.85 + 0.15 * sin(_age * 1.3 + x * 0.013)
			_air.draw_texture_rect(_spot, Rect2(at - Vector2.ONE * 46.0, Vector2.ONE * 92.0), false, Color(GLOW, 0.34 * beat))
	for i: int in MOTES:
		var seed_: float = i * 12.9898
		var life: float = fposmod(_age * (0.035 + 0.03 * fposmod(sin(seed_) * 43.7, 1.0)) + fposmod(seed_ * 0.37, 1.0), 1.0)
		var x: float = middle + (fposmod(sin(seed_ * 1.7) * 91.3, 1.0) - 0.5) * 1100.0 + sin(_age * 0.4 + seed_) * 34.0
		var at := Vector2(x, lerpf(size.y - 150.0, 130.0, life))
		var big: float = 5.0 + 6.0 * fposmod(sin(seed_ * 2.3) * 17.1, 1.0)
		_air.draw_texture_rect(_spot, Rect2(at - Vector2.ONE * big, Vector2.ONE * big * 2.0), false, Color(GLOW, 0.42 * sin(PI * life)))
