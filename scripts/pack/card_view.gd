class_name CardView
extends Control
## One trading card, built from layers, laid out on DESIGN pixels (the screen scales the node).
## The front, back to front: the frame in the type's colour with a raised metal line, the pictures (the type's world,
## the gold window and the titan cut-out before it; across the whole card on Full Art and Rainbow), the plates (name bar,
## ribbon, cream box), the words and a thin gloss. What makes a version special is a foil in the frame and the world,
## under the words, so they stay easy to read (assets/pack/foil_kit.gdshaderinc). The back is one picture, silver and ice.
## `glow` lights a halo in `glow_color` behind the card. `alive` makes the card a thing in the hand: it sways a little,
## leans to the finger or mouse (`light`) and turns in depth, and its foil answers.

## The card's own size; 0.716 wide for 1 high.
const DESIGN: Vector2 = Vector2(430.0, 600.0)
## The design's unit.
const EM: float = 20.0
const CORNER: float = 24.0
const BACK_CORNER: float = 33.0
const BACK_PATH: String = "res://assets/pack/card-back.png"
const ART_SHADER: Shader = preload("res://assets/pack/card_art.gdshader")
const FRAME_SHADER: Shader = preload("res://assets/pack/card_frame.gdshader")
const PLATE_SHADER: Shader = preload("res://assets/pack/card_plate.gdshader")
const SHINE_SHADER: Shader = preload("res://assets/pack/card_shine.gdshader")
const TILT_SHADER: Shader = preload("res://assets/pack/card_tilt.gdshader")

const NAVY: Color = Color("14183a")
const CREAM: Color = Color("fdf6e3")
const GOLD: Color = Color("e8b84a")
const GOLD_INK: Color = Color("3a2705")

## The cream box's text: the sizes, and the space the words have inside it.
const FLAVOR_SIZE: int = 17
const LORE_SIZE: int = 14
const TEXT_PAD: float = 14.0
const TEXT_GAP: float = 5.0

## How far a living card turns toward the finger (radians), how far it sways on its own (a share of that), and how
## quickly it follows (a share of the way each second, about).
const TURN: float = 0.20
const SWAY: float = 0.30
const FOLLOW: float = 9.0
## The space round the card its turned picture may need, in card pixels.
const TILT_ROOM: float = 48.0

var titan_name: String = ""
var titan_type: String = ""
var rarity: String = "common"
## One of PackPrints.VERSIONS.
var version: String = "normal"
var flavor: String = ""
var lore: String = ""
## The titan's number and how many there are ("No. 002", "002/039").
var number: int = 0
## A titan of the Fusion Lab: it has no number in the Titan-dex.
var from_lab: bool = false
var total: int = 0
## The titan's cut-out.
var art: Texture2D
var world: Texture2D
var face_up: bool = true:
	set(value):
		face_up = value
		_face.visible = value
		_back.visible = not value
		queue_redraw()
## The halo behind the card, 0 to 1 (more than 1 pulses bigger).
var glow: float = 0.0:
	set(value):
		glow = maxf(value, 0.0)
		queue_redraw()
var glow_color: Color = Color.WHITE:
	set(value):
		glow_color = value
		queue_redraw()
## Moves the drawing (the shake) without changing the layout.
var shake_offset: Vector2 = Vector2.ZERO:
	set(value):
		shake_offset = value
		_face.position = value
		_back.position = value
		queue_redraw()
## A small card, as in the binder: the picture is larger and the long words are left out (they could not be read).
var brief: bool = false:
	set(value):
		brief = value
		_frame_world()
		for layer: Control in [_trim, _hero, _world, _plates, _words]:
			layer.queue_redraw()
## Where the light falls, from the finger or mouse over the card: -0.5 to 0.5 each way.
var light: Vector2 = Vector2.ZERO:
	set(value):
		light = value.clamp(Vector2(-0.5, -0.5), Vector2(0.5, 0.5))
		if not alive:
			lean = light
## True for the card in the player's hand: it sways and leans to `light` in depth. False: it lies flat and still.
var alive: bool = false:
	set(value):
		alive = value
		set_process(value)
		if not value:
			lean = light
			turned = Vector2.ZERO
## How the card is held to the light now, -0.5 to 0.5 each way: its foil and its depth follow it.
var lean: Vector2 = Vector2.ZERO:
	set(value):
		lean = value
		for layer: CanvasItem in _lit:
			(layer.material as ShaderMaterial).set_shader_parameter(&"lean", lean)
		_world.queue_redraw()
		_hero.queue_redraw()
## How far the card is turned in depth, in radians: to the side and up or down.
var turned: Vector2 = Vector2.ZERO:
	set(value):
		if value == turned:
			return
		turned = value
		_turn(_face)
		_turn(_back)

var _face: Control
var _back: Control
var _frame: Control
var _world: Control
var _trim: Control
var _hero: Control
var _plates: Control
var _words: Control
var _shine: ColorRect
## The layers whose shader follows `lean`.
var _lit: Array[CanvasItem] = []
var _tilt: ShaderMaterial
var _age: float = 0.0
var _fonts: Dictionary = {}
## The textures the drawing uses: a canvas command does not keep its texture alive.
var _textures: Dictionary = {}


func _init() -> void:
	size = DESIGN
	pivot_offset = DESIGN / 2.0
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_face = _layer(self, "Face")
	_frame = _layer(_face, "Frame")
	_world = _layer(_face, "World")
	_trim = _layer(_face, "Trim")
	_hero = _layer(_face, "Hero")
	_plates = _layer(_face, "Plates")
	_words = _layer(_face, "Words")
	_shine = ColorRect.new()
	_shine.name = "Shine"
	_shine.size = DESIGN
	_shine.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_shine.material = _shaded(SHINE_SHADER)
	_face.add_child(_shine)
	_back = _layer(self, "Back")
	_back.visible = false
	# A side that turns in depth holds its drawings in layers of its own (_turn).
	var crest: Control = _layer(_back, "Crest")
	crest.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_frame.material = _shaded(FRAME_SHADER)
	_plates.material = _shaded(PLATE_SHADER)
	for layer: Control in [_world, _hero]:
		layer.material = _shaded(ART_SHADER)
		layer.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	(_hero.material as ShaderMaterial).set_shader_parameter(&"hero", true)
	_lit = [_frame, _world, _hero, _plates, _shine]
	_words.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_frame.draw.connect(_draw_frame)
	_world.draw.connect(_draw_world)
	_trim.draw.connect(_draw_trim)
	_plates.draw.connect(_draw_plates)
	_hero.draw.connect(_draw_hero)
	_words.draw.connect(_draw_words)
	crest.draw.connect(_draw_back.bind(crest))


func _ready() -> void:
	# Godot turns this on for every node that has a _process: only a living card needs it.
	set_process(alive)


static func _shaded(shader: Shader) -> ShaderMaterial:
	var made := ShaderMaterial.new()
	made.shader = shader
	return made


func _process(delta: float) -> void:
	_age += delta
	var sway := Vector2(sin(_age * 1.15), sin(_age * 0.83 + 1.0)) * 0.5 * SWAY
	lean = lean.lerp(light + sway * (1.0 - light.length()), 1.0 - exp(-FOLLOW * delta))
	turned = Vector2(-lean.x, lean.y) * 2.0 * TURN


## Draws `side` (the face or the back, with all its layers) into one picture first and shows that turned in depth.
func _turn(side: Control) -> void:
	var item: RID = side.get_canvas_item()
	if turned.length_squared() < 0.000001:
		RenderingServer.canvas_item_set_canvas_group_mode(item, RenderingServer.CANVAS_GROUP_MODE_DISABLED)
		side.material = null
		# The group leaves its own picture among the side's drawings until it is drawn again.
		side.queue_redraw()
		return
	if _tilt == null:
		_tilt = _shaded(TILT_SHADER)
	if side.material == null:
		RenderingServer.canvas_item_set_canvas_group_mode(item, RenderingServer.CANVAS_GROUP_MODE_TRANSPARENT, TILT_ROOM, true, TILT_ROOM, false)
		side.material = _tilt
	_tilt.set_shader_parameter(&"turn", turned)


## Fills the card from a titan species. `of_number` is its place in the Titan-dex, from 1.
func show_titan(t: GameTitans.Titan, card_version: String = "normal", of_number: int = 0, of_total: int = 0) -> void:
	titan_name = t.name
	titan_type = t.type
	rarity = t.rarity
	version = card_version if PackPrints.rank(card_version) >= 0 else "normal"
	flavor = t.flavor
	lore = t.lore
	number = of_number
	from_lab = not t.fused_from.is_empty()
	total = of_total
	art = load(t.cutout) as Texture2D if ResourceLoader.exists(t.cutout) else null
	if art == null:
		push_warning("CardView: no card art for %s (%s)" % [t.id, t.cutout])
	var world_path: String = "res://assets/backdrops/battle-%s.webp" % t.type
	world = load(world_path) as Texture2D if ResourceLoader.exists(world_path) else null
	var rank: int = PackPrints.rank(version)
	for layer: CanvasItem in _lit:
		(layer.material as ShaderMaterial).set_shader_parameter(&"version", rank)
	(_frame.material as ShaderMaterial).set_shader_parameter(&"colour", GameTheme.TYPE_COLORS.get(titan_type, GOLD))
	(_hero.material as ShaderMaterial).set_shader_parameter(&"foil", 0.5 if version == "sparkle" else 0.0)
	_frame_world()
	(_plates.material as ShaderMaterial).set_shader_parameter(&"metal", version == "gold")
	for layer: Control in [_frame, _world, _trim, _hero, _plates, _words]:
		layer.queue_redraw()


## Tells the world's shader the window it is seen through.
func _frame_world() -> void:
	var seen: Rect2 = Rect2(Vector2.ZERO, DESIGN) if is_full_art() else art_rect()
	(_world.material as ShaderMaterial).set_shader_parameter(&"window", Vector4(seen.position.x, seen.position.y, seen.size.x, seen.size.y))


## The titan fills the whole card and the words float over it.
func is_full_art() -> bool:
	return version == "fullart" or version == "rainbow"


## Where the art window is (the whole upper card on a full-art one).
func art_rect() -> Rect2:
	if is_full_art():
		return Rect2(0.0, 0.0, DESIGN.x, DESIGN.y * 0.74)
	return Rect2(EM, 4.2 * EM, DESIGN.x - 2.0 * EM, _window_height())


func _window_height() -> float:
	return DESIGN.y * (0.745 if brief else 0.56)


## The box the flavor and lore stand in.
func text_box() -> Rect2:
	if is_full_art():
		return Rect2(EM, DESIGN.y - 2.4 * EM - 6.3 * EM, DESIGN.x - 2.0 * EM, 6.3 * EM)
	var top: float = 5.2 * EM + DESIGN.y * 0.56
	return Rect2(EM, top, DESIGN.x - 2.0 * EM, DESIGN.y - 2.4 * EM - top)


## How high the flavor and lore are together, at the box's width.
func text_height() -> float:
	var sizes: Vector2i = text_sizes()
	return _text_height_at(sizes)


## The flavor's and the lore's font sizes: the design's, made smaller together for a titan with a
## lot to say, so the words never leave the box.
func text_sizes() -> Vector2i:
	var sizes := Vector2i(FLAVOR_SIZE, LORE_SIZE)
	while sizes.y > 9 and _text_height_at(sizes) > text_box().size.y - 4.0:
		sizes -= Vector2i(1, 1)
	return sizes


func _text_height_at(sizes: Vector2i) -> float:
	var width: float = text_box().size.x - 2.0 * TEXT_PAD
	return _wrapped_height(_font(800), flavor, width, sizes.x) + TEXT_GAP \
			+ _wrapped_height(_font(500, true), lore, width, sizes.y)


func footer_left() -> String:
	return "Fusion Lab" if from_lab else "First Roar %03d/%03d" % [number, total]


func footer_right() -> String:
	return PackPrints.NAMES[version]


func ribbon_left() -> String:
	return "%s titan" % titan_type.capitalize()


func ribbon_right() -> String:
	return "Fusion" if from_lab else "No. %03d" % number


# ---- drawing -----------------------------------------------------------------------------------

func _layer(parent: Control, layer_name: String) -> Control:
	var layer := Control.new()
	layer.name = layer_name
	layer.size = DESIGN
	layer.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(layer)
	return layer


func _draw() -> void:
	var corner: float = CORNER if face_up else BACK_CORNER
	var rect := Rect2(shake_offset, DESIGN)
	# A soft shadow under the card.
	_box(self, Rect2(rect.position + Vector2(4.0, 14.0), rect.size), Color(0.02, 0.0, 0.06, 0.22), corner, 22)
	if glow > 0.0:
		for i: int in 5:
			var pad: float = (10.0 + i * 12.0) * glow
			var c := Color(glow_color, 0.2 * minf(glow, 1.0) * (1.0 - i / 5.0))
			_box(self, rect.grow(pad), c, corner + pad)


func _draw_back(crest: Control) -> void:
	crest.draw_texture_rect(_picture(BACK_PATH), Rect2(Vector2.ZERO, DESIGN), false)


func _draw_frame() -> void:
	if is_full_art():
		return  # The world covers the whole card.
	# The shader paints it: the type's colour, or gold.
	_frame.draw_rect(Rect2(Vector2.ZERO, DESIGN), Color.WHITE)


## The gold window round the picture, a half-round moulding: the titan stands before it.
func _draw_trim() -> void:
	if is_full_art():
		return
	var window: Rect2 = art_rect()
	var gold: Color = Color("ffe9a8") if version == "gold" else GOLD
	_outline(_trim, window.grow(3.0), Color(NAVY, 0.55), 2.0, 11.0)
	_outline(_trim, window.grow(1.5), gold.darkened(0.34), 5.0, 10.0)
	_outline(_trim, window.grow(1.0), gold, 3.0, 9.0)
	_outline(_trim, window.grow(0.5), gold.lightened(0.55), 1.0, 9.0)


func _draw_world() -> void:
	if world == null:
		return
	var window: Rect2 = art_rect()
	if is_full_art():
		window = Rect2(Vector2.ZERO, DESIGN)
	# Cover the window, a little larger than it so the parallax never shows an edge.
	var source: Vector2 = world.get_size()
	var fit: float = maxf(window.size.x / source.x, window.size.y / source.y) * 1.12
	var shown: Vector2 = window.size / fit
	var at: Vector2 = (source - shown) / 2.0 + lean * 0.9 * EM / fit
	_world.draw_texture_rect_region(world, window, Rect2(at, shown))


func _draw_hero() -> void:
	if art == null:
		return
	var window: Rect2 = art_rect()
	var area: Rect2
	if is_full_art():
		area = Rect2(window.position + Vector2(0.0, window.size.y * 0.14), Vector2(window.size.x, window.size.y * 0.86))
	else:
		# A little larger than the window: horns and tails stand out over its gold edge.
		area = Rect2(window.position + window.size * Vector2(-0.005, 0.015), window.size * Vector2(1.01, 0.975))
	var source: Vector2 = art.get_size()
	var fit: float = minf(area.size.x / source.x, area.size.y / source.y)
	var shown: Vector2 = source * fit
	var at: Vector2 = area.position + (area.size - shown) / 2.0 + lean * Vector2(-0.6, -0.4) * EM
	for step: int in 3:
		_hero.draw_texture_rect(art, Rect2(at + Vector2(3.0 + step * 1.5, 7.0 + step * 4.0) - lean * 10.0, shown), false, Color(0.0, 0.0, 0.0, 0.16))
	_hero.draw_texture_rect(art, Rect2(at, shown), false)


## The name bar, ribbon and box, where they lie.
func _name_bar() -> Rect2:
	return Rect2(EM, EM, DESIGN.x - 2.0 * EM, 2.7 * EM)


func _ribbon() -> Rect2:
	var top: float = 4.2 * EM + _window_height() - 0.75 * EM
	if is_full_art() and not brief:
		top = DESIGN.y - 9.2 * 18.0 - 29.0
	return Rect2(1.4 * EM, top, DESIGN.x - 2.8 * EM, 31.0)


## The boxes the words stand on, over the titan.
func _draw_plates() -> void:
	var gold: bool = version == "gold"
	var bar: Rect2 = _name_bar()
	_box(_plates, Rect2(bar.position + Vector2(0.0, 4.0), bar.size), Color(0.0, 0.0, 0.0, 0.28), 13.0, 5)
	_panel(bar, 13.0, CREAM, Color("ead9b2"))
	_edge(bar, 13.0)
	if not brief:
		var box: Rect2 = text_box()
		_box(_plates, Rect2(box.position + Vector2(0.0, 2.0), box.size), Color(0.0, 0.0, 0.0, 0.25), 11.0, 4)
		_panel(box, 11.0, CREAM, Color("f3e6c6"))
		_edge(box, 11.0)
	# The ribbon lies over the box where they meet: a gold bar with rounded ends and a lit upper edge.
	var ribbon: Rect2 = _ribbon()
	var round_: float = ribbon.size.y / 2.0
	_box(_plates, Rect2(ribbon.position + Vector2(0.0, 3.0), ribbon.size), Color(0.0, 0.0, 0.0, 0.32), round_, 4)
	_gradient_box(_plates, ribbon, round_, PackedColorArray([Color("fff0b4"), Color("eebc4c"), Color("c98f27"), Color("e6b144")]),
			PackedFloat32Array([0.0, 0.32, 0.8, 1.0]), Vector2(0.0, 0.0), Vector2(0.0, 1.0))
	_outline(_plates, ribbon, Color("8a5c12") if not gold else Color("a8740f"), 1.5, round_)
	_outline(_plates, ribbon.grow(-2.0), Color(1.0, 0.97, 0.8, 0.45), 1.0, round_ - 2.0)


## A plate's own edge: light above, dark below, so it stands up from the card.
func _edge(rect: Rect2, radius: float) -> void:
	var full: bool = is_full_art()
	_outline(_plates, rect, Color(GOLD, 0.65) if full else Color("b98f45", 0.55), 1.5, radius)
	var lit := StyleBoxFlat.new()
	lit.draw_center = false
	lit.border_color = Color(1.0, 1.0, 1.0, 0.16 if full else 0.75)
	lit.border_width_top = 2
	lit.set_corner_radius_all(int(radius) - 2)
	_plates.draw_style_box(lit, rect.grow(-2.0))


func _draw_words() -> void:
	var gold: bool = version == "gold"
	var full: bool = is_full_art()
	var ink: Color = CREAM if full else (GOLD_INK if gold else NAVY)

	# The name bar: type gem, name, stars.
	var bar: Rect2 = _name_bar()
	var gem_path: String = "res://assets/pack/gem-%s.png" % titan_type
	var gem := Rect2(bar.position.x + 7.0, bar.get_center().y - 23.0, 46.0, 46.0)
	if ResourceLoader.exists(gem_path):
		_words.draw_texture_rect(_picture(gem_path), Rect2(gem.position + Vector2(0.0, 2.5), gem.size), false, Color(0.0, 0.0, 0.0, 0.3))
		_words.draw_texture_rect(_picture(gem_path), gem, false)
	var stars: int = PackRules.rank(rarity) + 1
	var star_radius: float = 11.5
	var stars_width: float = stars * star_radius * 2.0
	for i: int in stars:
		var at := Vector2(bar.end.x - 11.0 - stars_width + star_radius * (2.0 * i + 1.0), bar.get_center().y)
		_star(at, star_radius + 1.5, Color("6f4706") if not full else Color(0.0, 0.0, 0.0, 0.6))
		_star(at, star_radius - 0.8, Color("eda91c"))
		_star(at - Vector2(0.8, 1.2), star_radius * 0.5, Color("ffc94a"))
	var name_width: float = bar.end.x - 20.0 - stars_width - (gem.end.x + 8.0)
	_line(_font(900), titan_name, Vector2(gem.end.x + 8.0, bar.get_center().y), name_width, 29, ink, HORIZONTAL_ALIGNMENT_LEFT)

	# The ribbon's words.
	var ribbon: Rect2 = _ribbon()
	var ribbon_size: int = 22 if brief else 18
	_line(_font(800), ribbon_left(), Vector2(ribbon.position.x + 18.0, ribbon.get_center().y), 200.0, ribbon_size, NAVY, HORIZONTAL_ALIGNMENT_LEFT)
	_line(_font(800), ribbon_right(), Vector2(ribbon.end.x - 18.0 - 140.0, ribbon.get_center().y), 140.0, ribbon_size, NAVY, HORIZONTAL_ALIGNMENT_RIGHT)

	_draw_footer(CREAM if not gold else GOLD_INK)
	if brief:
		return

	# The cream box.
	var box: Rect2 = text_box()
	var width: float = box.size.x - 2.0 * TEXT_PAD
	var sizes: Vector2i = text_sizes()
	var y: float = box.position.y + maxf((box.size.y - _text_height_at(sizes)) / 2.0 + 2.0, 2.0)
	var flavor_font: Font = _font(800)
	_words.draw_multiline_string(flavor_font, Vector2(box.position.x + TEXT_PAD, y + flavor_font.get_ascent(sizes.x)),
			flavor, HORIZONTAL_ALIGNMENT_LEFT, width, sizes.x, -1, ink)
	y += _wrapped_height(flavor_font, flavor, width, sizes.x) + TEXT_GAP
	var lore_font: Font = _font(500, true)
	_words.draw_multiline_string(lore_font, Vector2(box.position.x + TEXT_PAD, y + lore_font.get_ascent(sizes.y)),
			lore, HORIZONTAL_ALIGNMENT_LEFT, width, sizes.y, -1, ink)


## The footer: the set and number, the version and its mark, with a dark edge on everything but gold.
func _draw_footer(foot_ink: Color) -> void:
	var edge: Color = Color(1.0, 0.95, 0.75, 0.5) if version == "gold" else Color(NAVY, 0.85)
	var foot_y: float = DESIGN.y - 27.0
	var foot_font: Font = _font(800)
	if brief:
		var width: float = DESIGN.x - 2.0 * EM
		_words.draw_string_outline(foot_font, Vector2(EM, foot_y + 5.0), footer_right(), HORIZONTAL_ALIGNMENT_CENTER, width, 24, 7, edge)
		_words.draw_string(foot_font, Vector2(EM, foot_y + 5.0), footer_right(), HORIZONTAL_ALIGNMENT_CENTER, width, 24, foot_ink)
		return
	_words.draw_string_outline(foot_font, Vector2(1.2 * EM, foot_y + 5.0), footer_left(), HORIZONTAL_ALIGNMENT_LEFT, -1, 15, 5, edge)
	_line(foot_font, footer_left(), Vector2(1.2 * EM, foot_y), 220.0, 15, foot_ink, HORIZONTAL_ALIGNMENT_LEFT)
	var name_of: String = footer_right()
	var name_wide: float = foot_font.get_string_size(name_of, HORIZONTAL_ALIGNMENT_LEFT, -1, 15).x
	var name_at := Vector2(DESIGN.x - 1.2 * EM - name_wide, foot_y)
	_words.draw_string_outline(foot_font, name_at + Vector2(0.0, 5.0), name_of, HORIZONTAL_ALIGNMENT_LEFT, -1, 15, 5, edge)
	_line(foot_font, name_of, name_at, name_wide + 2.0, 15, foot_ink, HORIZONTAL_ALIGNMENT_LEFT)
	_mark(Vector2(name_at.x - 6.0, foot_y - 1.0), foot_ink)


## The box behind words: cream, or dark on a full-art card, or gold metal on a Gold one.
func _panel(rect: Rect2, radius: float, top: Color, bottom: Color) -> void:
	if is_full_art():
		top = Color(NAVY, 0.76)
		bottom = top
	elif version == "gold":
		top = Color("fff5cc")
		bottom = Color("e9c262")
	_gradient_box(_plates, rect, radius, PackedColorArray([top, bottom]), PackedFloat32Array([0.0, 1.0]), Vector2(0.0, 0.0), Vector2(0.0, 1.0))


## The version's mark, to the left of `right`: a dot, one or two diamonds, one or two four-pointed
## stars or a cluster of diamonds (shapes, so it reads without colour; drawn, so no device lacks it).
func _mark(right: Vector2, color: Color) -> void:
	var at := right - Vector2(6.0, 0.0)
	match version:
		"normal":
			_words.draw_circle(at, 5.0, color, true, -1.0, true)
		"sparkle":
			_diamond(at, 6.0, color)
		"shiny":
			_diamond(at, 6.0, color)
			_diamond(at - Vector2(13.0, 0.0), 6.0, color)
		"fullart":
			_sparkle(at, 7.5, color)
		"rainbow":
			_sparkle(at, 7.5, color)
			_sparkle(at - Vector2(15.0, 0.0), 7.5, color)
		"gold":
			for offset: Vector2 in [Vector2(0.0, -5.0), Vector2(5.0, 0.0), Vector2(0.0, 5.0), Vector2(-5.0, 0.0)]:
				_diamond(at + offset, 3.6, color)


func _diamond(at: Vector2, radius: float, color: Color) -> void:
	_words.draw_colored_polygon(PackedVector2Array([at + Vector2(0.0, -radius), at + Vector2(radius * 0.8, 0.0),
			at + Vector2(0.0, radius), at + Vector2(-radius * 0.8, 0.0)]), color)


func _sparkle(at: Vector2, radius: float, color: Color) -> void:
	var points: PackedVector2Array = []
	for i: int in 8:
		points.append(at + Vector2.from_angle(TAU * i / 8.0 - PI / 2.0) * (radius if i % 2 == 0 else radius * 0.3))
	_words.draw_colored_polygon(points, color)


func _star(at: Vector2, radius: float, color: Color) -> void:
	var points: PackedVector2Array = []
	for i: int in 10:
		points.append(at + Vector2.from_angle(TAU * i / 10.0 - PI / 2.0) * (radius if i % 2 == 0 else radius * 0.45))
	_words.draw_colored_polygon(points, color)


## One line with its middle at `at.y`, made smaller when it would not fit `width`.
func _line(font: Font, text: String, at: Vector2, width: float, font_size: int, color: Color, align: HorizontalAlignment) -> void:
	var fitted: int = font_size
	while fitted > 8 and font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, fitted).x > width:
		fitted -= 1
	var baseline: float = at.y + (font.get_ascent(fitted) - font.get_descent(fitted)) / 2.0
	_words.draw_string(font, Vector2(at.x, baseline), text, align, width, fitted, color)


func _wrapped_height(font: Font, text: String, width: float, font_size: int) -> float:
	return font.get_multiline_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, width, font_size).y


func _font(weight: int, italic: bool = false) -> Font:
	var key: String = "%d%s" % [weight, italic]
	if not _fonts.has(key):
		var font := FontVariation.new()
		font.base_font = load(GameTheme.FONT_PATH)
		font.variation_opentype = {TextServerManager.get_primary_interface().name_to_tag("wght"): weight}
		if italic:
			font.variation_transform = Transform2D(Vector2(1.0, 0.2), Vector2(0.0, 1.0), Vector2.ZERO)
		_fonts[key] = font
	return _fonts[key]


func _box(on: CanvasItem, rect: Rect2, color: Color, radius: float, soft: int = 0) -> void:
	var box := StyleBoxFlat.new()
	box.bg_color = color
	box.set_corner_radius_all(int(radius))
	if soft > 0:
		box.shadow_color = color
		box.shadow_size = soft
	on.draw_style_box(box, rect)


func _outline(on: CanvasItem, rect: Rect2, color: Color, width: float, radius: float) -> void:
	var box := StyleBoxFlat.new()
	box.draw_center = false
	box.border_color = color
	box.set_border_width_all(ceili(width))
	box.set_corner_radius_all(int(radius))
	on.draw_style_box(box, rect)


## A rounded rectangle filled with a gradient from `from` to `to` (in shares of the rectangle).
func _gradient_box(on: CanvasItem, rect: Rect2, radius: float, colors: PackedColorArray, offsets: PackedFloat32Array, from: Vector2, to: Vector2) -> void:
	var texture: Texture2D = _gradient(colors, offsets, from, to)
	var points: PackedVector2Array = []
	var uvs: PackedVector2Array = []
	var centres: Array[Vector2] = [Vector2(rect.end.x - radius, rect.position.y + radius), rect.end - Vector2(radius, radius),
			Vector2(rect.position.x + radius, rect.end.y - radius), rect.position + Vector2(radius, radius)]
	for corner: int in 4:
		for step: int in 7:
			var p: Vector2 = centres[corner] + Vector2.from_angle(-PI / 2.0 + PI / 2.0 * (corner + step / 6.0)) * radius
			# A pill's corner circles meet: a point twice over would break the polygon.
			if points.is_empty() or (p.distance_to(points[points.size() - 1]) > 0.01 and p.distance_to(points[0]) > 0.01):
				points.append(p)
				uvs.append((p - rect.position) / rect.size)
	on.draw_polygon(points, PackedColorArray([Color.WHITE]), uvs, texture)


func _picture(path: String) -> Texture2D:
	if not _textures.has(path):
		_textures[path] = load(path) as Texture2D
	return _textures[path]


func _gradient(colors: PackedColorArray, offsets: PackedFloat32Array, from: Vector2, to: Vector2) -> Texture2D:
	var key: String = str(colors, offsets, from, to)
	if not _textures.has(key):
		var gradient := Gradient.new()
		gradient.offsets = offsets
		gradient.colors = colors
		var texture := GradientTexture2D.new()
		texture.gradient = gradient
		texture.fill_from = from
		texture.fill_to = to
		texture.width = 64
		texture.height = 64
		_textures[key] = texture
	return _textures[key]
