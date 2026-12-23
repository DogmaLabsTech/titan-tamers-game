class_name PackView
extends Control
## The sealed foil pack, the "Silver Crest" design (one picture, rendered by art/render.py): five
## worlds round the Horned TT, silver crimped ends and a dashed tear line across the top. Its foil is a surface of its
## own (assets/pack/foil.png, sculpted by art/paint_foil.py): folds and a soft pillow that mirror the shop's window as
## the pack sways or a finger or the mouse leans it (`light`). It tears raggedly: the torn part of the strip curls away
## and shows its silver inside. The screen
## moves `tear` from 0 to 1 as the player swipes, drags or holds A; at 1 the strip comes off
## (`opened`), light pours out (`glow`), and the pack slides down and away (`burst`).

## Where the tear line is, from the top (9.2 % of the pack's height).
const STRIP_SHARE: float = 0.092
const STRIP_HEIGHT: float = 58.0
const EDGE: Color = Color(0.04, 0.05, 0.14)
const CREAM: Color = Color("fdf6e3")
const FOIL_SHADER: Shader = preload("res://assets/pack/foil.gdshader")
const FOIL_PATH: String = "res://assets/pack/foil.png"
const SHADOW: Color = Color(0.09, 0.03, 0.08, 0.34)
## How quickly the pack leans to the light, and how far it sways by itself.
const FOLLOW: float = 7.0
const SWAY: float = 0.32

## The foil is cut into this many upright pieces, so that it can tear raggedly and curl.
const PIECES: int = 44
const INSIDE_DARK: Color = Color(0.20, 0.22, 0.34)
const INSIDE_LIGHT: Color = Color(0.90, 0.93, 1.0)
const RIM: Color = Color(0.97, 0.98, 1.0)

## The pack's picture.
@export var art: Texture2D
## How far the tear has run across the top, 0 to 1.
var tear: float = 0.0:
	set(value):
		tear = clampf(value, 0.0, 1.0)
		_redraw()
## The tear runs from the right edge (a swipe to the left) instead of the left.
var tear_from_right: bool = false:
	set(value):
		tear_from_right = value
		_redraw()
## The torn-off strip flying away, 0 to 1.
var opened: float = 0.0:
	set(value):
		opened = clampf(value, 0.0, 1.0)
		_redraw()
## Light pouring out of the opening, 0 to 1, in `glow_color`.
var glow: float = 0.0:
	set(value):
		glow = maxf(value, 0.0)
		_redraw()
var glow_color: Color = Color.WHITE:
	set(value):
		glow_color = value
		_redraw()
## The whole pack moved by this much (the shake), without changing its layout.
var shake_offset: Vector2 = Vector2.ZERO:
	set(value):
		shake_offset = value
		_redraw()
## A gentle float up and down while it waits, in pixels.
var bob: float = 0.0:
	set(value):
		bob = value
		_redraw()
## The emptied pack falling away, 0 to 1: it slides down and fades.
var burst: float = 0.0:
	set(value):
		burst = clampf(value, 0.0, 1.0)
		_redraw()
## Where the finger or mouse is over the pack, -0.5 to 0.5 each way: the foil leans to it.
var light: Vector2 = Vector2.ZERO

var _age: float = 0.0
var _lean: Vector2 = Vector2.ZERO
var _foil: ShaderMaterial
var _card_back: Texture2D = load(CardView.BACK_PATH)
## How far the torn edge strays from the tear line at each piece's side, in pixels.
var _ragged: PackedFloat32Array = []
## The foil body and strip, and the light and the tear line drawn over them.
var _body: Control
var _over: Control


func _ready() -> void:
	var dice := RandomNumberGenerator.new()
	dice.seed = 1222
	var drift: float = 0.0
	for i: int in PIECES + 1:
		drift = clampf(drift * 0.55 + dice.randf_range(-4.2, 4.2), -6.0, 6.0)
		_ragged.append(drift + (2.2 if i % 2 == 0 else -1.2))
	_foil = ShaderMaterial.new()
	_foil.shader = FOIL_SHADER
	_foil.set_shader_parameter(&"foil", load(FOIL_PATH))
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_body = _layer("Body", _draw_body)
	_body.material = _foil
	_body.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_over = _layer("Over", _draw_over)
	_redraw()


func _layer(layer_name: String, draws: Callable) -> Control:
	var layer := Control.new()
	layer.name = layer_name
	layer.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.set_anchors_preset(Control.PRESET_FULL_RECT)
	layer.draw.connect(draws)
	add_child(layer)
	return layer


func _process(delta: float) -> void:
	if not visible:
		return
	_age += delta
	var sway := Vector2(sin(_age * 0.9), sin(_age * 0.7 + 0.8)) * SWAY
	_lean = _lean.lerp(light * 1.6 + sway, 1.0 - exp(-FOLLOW * delta))
	_foil.set_shader_parameter(&"lean", _lean)


func _redraw() -> void:
	queue_redraw()
	if _body != null:
		_body.queue_redraw()
		_over.queue_redraw()


## The shadow on the boards behind it (it floats before them) and the light from the opening.
func _draw() -> void:
	var rest: Vector2 = shake_offset + Vector2(0.0, bob)
	var shadow := StyleBoxFlat.new()
	# Only the soft part is drawn: a fill of its own would lay a second, hard-edged shadow on it.
	shadow.bg_color = Color.TRANSPARENT
	shadow.shadow_color = Color(SHADOW, SHADOW.a * 1.3 * (1.0 - burst))
	shadow.shadow_size = 44
	shadow.set_corner_radius_all(20)
	draw_style_box(shadow, Rect2(shake_offset * 0.5 + Vector2(44.0, 58.0 - bob * 0.6), size - Vector2(56.0, 66.0)))
	if opened > 0.0 and burst < 1.0:
		draw_set_transform(rest)
		_draw_mouth()
		draw_set_transform(Vector2.ZERO)


## The open pack from above its front: the back's inside, light coming up, and the cards standing in it.
func _draw_mouth() -> void:
	var wide: float = smoothstep(0.0, 0.7, opened)
	var fall := Vector2(0.0, size.y * 0.6 * burst * burst)
	var fade: float = 1.0 - burst
	var points: PackedVector2Array = []
	var colors: PackedColorArray = []
	var rim: PackedVector2Array = []
	for i: int in PIECES + 1:
		var share: float = float(i) / PIECES
		var bow: float = sin(PI * share)
		var lip := Vector2(size.x * share, STRIP_HEIGHT - 27.0 * pow(bow, 0.7) * wide + _ragged[PIECES - i] * 0.8) + fall
		var fold: float = 0.72 + 0.28 * sin(share * 31.0 + 2.0 * sin(share * 9.0))
		points.append(lip)
		points.append(Vector2(size.x * share, STRIP_HEIGHT + 34.0) + fall)
		colors.append(Color(INSIDE_DARK.lerp(INSIDE_LIGHT, 0.75 * fold), fade))
		colors.append(Color(INSIDE_DARK.lerp(glow_color, 0.6 * minf(glow, 1.0)), fade))
		rim.append(lip)
	_strip(self, points, colors)
	draw_polyline(rim, Color(RIM, 0.95 * fade), 2.5, true)
	if glow > 0.0:
		_draw_glow(fade)
	# Three card backs, coming up into the light.
	var card: Vector2 = CardView.DESIGN * size.x * 0.80 / CardView.DESIGN.x
	var rise: float = 6.0 + 20.0 * wide + 26.0 * smoothstep(0.1, 1.0, glow)
	for i: int in 3:
		var turn: float = (i - 1) * 0.035 * wide
		var foot := Vector2(size.x / 2.0 + (i - 1) * 7.0, STRIP_HEIGHT + 6.0 + card.y) + fall
		draw_set_transform(shake_offset + Vector2(0.0, bob) + foot, turn)
		draw_texture_rect(_card_back, Rect2(Vector2(-card.x / 2.0, -card.y - rise + (2 - i) * -5.0), card), false,
				Color(0.62 + 0.17 * i, 0.62 + 0.17 * i, 0.66 + 0.17 * i, fade))
	draw_set_transform(shake_offset + Vector2(0.0, bob) + fall)
	# The light in the pack shines on the cards' feet.
	var bright: float = fade * minf(glow, 1.0)
	draw_polygon(PackedVector2Array([Vector2(6.0, STRIP_HEIGHT - 34.0), Vector2(size.x - 6.0, STRIP_HEIGHT - 34.0), Vector2(size.x - 6.0, STRIP_HEIGHT + 30.0), Vector2(6.0, STRIP_HEIGHT + 30.0)]),
			PackedColorArray([Color(glow_color, 0.0), Color(glow_color, 0.0), Color(glow_color.lightened(0.6), 0.95 * bright), Color(glow_color.lightened(0.6), 0.95 * bright)]))
	draw_set_transform(shake_offset + Vector2(0.0, bob))


## A row of upright pieces in one drawing: `points` and `colors` go top, bottom, top, bottom from left to right.
## `loose` pieces share no side: each brings its own four points.
static func _strip(on: CanvasItem, points: PackedVector2Array, colors: PackedColorArray, uvs: PackedVector2Array = [], picture: Texture2D = null,
		loose: bool = false) -> void:
	if points.is_empty():
		return
	var order: PackedInt32Array = []
	for i: int in range(0, points.size() - 2, 4 if loose else 2):
		order.append_array([i, i + 1, i + 2, i + 1, i + 3, i + 2])
	RenderingServer.canvas_item_add_triangle_array(on.get_canvas_item(), order, points, colors, uvs, PackedInt32Array(), PackedFloat32Array(),
			picture.get_rid() if picture != null else RID())


## Whether the tear has passed this place (0 left to 1 right).
func _torn(share: float) -> bool:
	return tear > 0.0 and (1.0 - share if tear_from_right else share) <= tear


func _draw_body() -> void:
	if art == null:
		return
	var rest: Vector2 = shake_offset + Vector2(0.0, bob)
	var fall := Vector2(0.0, size.y * 0.6 * burst * burst)
	_body.draw_set_transform(rest)
	if tear <= 0.0 and opened <= 0.0:
		# Sealed, as it is most of the time: two plain pictures, not a mesh each frame.
		var cut: float = art.get_height() * STRIP_SHARE
		_body.draw_texture_rect_region(art, Rect2(0.0, 0.0, size.x, STRIP_HEIGHT), Rect2(0.0, 0.0, art.get_width(), cut))
		_body.draw_texture_rect_region(art, Rect2(0.0, STRIP_HEIGHT, size.x, size.y - STRIP_HEIGHT), Rect2(0.0, cut, art.get_width(), art.get_height() - cut))
		_body.draw_set_transform(Vector2.ZERO)
		return
	var fade: float = 1.0 - burst
	var wide: float = smoothstep(0.0, 0.7, opened)
	var points: PackedVector2Array = []
	var colors: PackedColorArray = []
	var uvs: PackedVector2Array = []
	for i: int in PIECES + 1:
		var share: float = float(i) / PIECES
		var stray: float = _ragged[i] if opened > 0.0 or _torn(share) else 0.0
		# The open front sags a little and leans out.
		var sag: float = 15.0 * sin(PI * share) * wide
		points.append(Vector2(size.x * share, STRIP_HEIGHT + stray + sag) + fall)
		points.append(Vector2(size.x * share, size.y) + fall)
		colors.append(Color(1.0 + 0.22 * wide, 1.0 + 0.22 * wide, 1.0 + 0.22 * wide, fade))
		colors.append(Color(1.0, 1.0, 1.0, fade))
		uvs.append(Vector2(share, STRIP_SHARE + stray / size.y))
		uvs.append(Vector2(share, 1.0))
	_strip(_body, points, colors, uvs, art)
	if opened < 1.0:
		_body.draw_set_transform_matrix(_strip_away())
		_draw_strip(_body, false)
	_body.draw_set_transform(Vector2.ZERO)


## Once opened, the strip flies up and away, turning.
func _strip_away() -> Transform2D:
	var away: float = opened * opened
	var side: float = -1.0 if tear_from_right else 1.0
	var centre: Vector2 = size / 2.0
	return Transform2D(deg_to_rad(34.0) * side * away, shake_offset + Vector2(0.0, bob) + centre + Vector2(size.x * 0.55 * side, -size.y * 0.45) * away) \
			* Transform2D(0.0, -centre)


## The strip's middle line, from the side the tear starts on: x and y, and how far it is lifted there (z) and rolled
## over (w), in radians. It is told as torn from the left; a tear from the right is its mirror picture.
func strip_line() -> Array[Vector4]:
	var line: Array[Vector4] = []
	line.resize(PIECES + 1)
	var tip: float = size.x * tear
	var step: float = size.x / PIECES
	var at := Vector2(size.x, STRIP_HEIGHT / 2.0)
	for k: int in range(PIECES, -1, -1):
		var x: float = k * step
		var behind: float = maxf(tip - x, 0.0)
		if behind <= 0.0:
			at.x = x
			line[k] = Vector4(at.x, at.y, 0.0, 0.0)
			continue
		var lift: float = minf(behind / size.x * 1.5, 0.85)
		at.x = minf(at.x, tip)  # The curl starts at the tip itself, or it would jump from piece to piece.
		at += Vector2(-cos(lift), -sin(lift)) * minf(step, behind)
		line[k] = Vector4(at.x, at.y, lift, minf(behind / size.x * 2.5, 2.5))
	return line


## The strip above the tear line. Its torn part curls up from where it is tearing now, and rolls over. `inside` draws
## the pieces that show their silver back, else those that show the print.
func _draw_strip(on: Control, inside: bool) -> void:
	var line: Array[Vector4] = strip_line()
	var points: PackedVector2Array = []
	var colors: PackedColorArray = []
	var uvs: PackedVector2Array = []
	for k: int in PIECES:
		var front: bool = cos((line[k].w + line[k + 1].w) / 2.0) >= 0.0
		if front == inside:
			continue
		for end: int in [k, k + 1]:
			var share: float = float(end) / PIECES
			var middle := Vector2(line[end].x, line[end].y)
			var across := Vector2(-sin(line[end].z), cos(line[end].z))
			var turned: float = cos(line[end].w)
			var stray: float = _ragged[PIECES - end if tear_from_right else end] if line[end].w > 0.0 or opened > 0.0 else 0.0
			var top: Vector2 = middle - across * STRIP_HEIGHT / 2.0 * turned
			var low: Vector2 = middle + across * (STRIP_HEIGHT / 2.0 + stray) * turned
			for point: Vector2 in [top, low]:
				points.append(Vector2(size.x - point.x, point.y) if tear_from_right else point)
			var bright: float = 0.55 + 0.55 * absf(cos(line[end].w - 0.5))
			var tone := Color(bright, bright, bright, 1.0 - opened)
			if inside:
				var fold: float = 0.8 + 0.2 * sin(end * 2.4)
				tone = Color(INSIDE_DARK.lerp(INSIDE_LIGHT, clampf(bright * fold, 0.0, 1.0)), 1.0 - opened)
			colors.append_array([tone, tone])
			var over: float = 1.0 - share if tear_from_right else share
			uvs.append(Vector2(over, 0.0))
			uvs.append(Vector2(over, STRIP_SHARE + stray / size.y))
	_strip(on, points, colors, uvs, null if inside else art, true)


func _draw_over() -> void:
	var rest: Vector2 = shake_offset + Vector2(0.0, bob)
	_over.draw_set_transform(rest)
	_draw_tear()
	if opened < 1.0 and tear > 0.0:
		_over.draw_set_transform_matrix(_strip_away())
		_draw_strip(_over, true)
		_over.draw_set_transform(rest)
	if opened > 0.0 and burst < 1.0:
		_draw_torn_edge(0.0, 1.0, 1.0 - burst)
	if glow > 0.0 and burst < 1.0:
		# The light on the front's edge.
		var bright: float = (1.0 - burst) * minf(glow, 1.0)
		for i: int in 3:
			var tall: float = 10.0 + 16.0 * i
			_over.draw_style_box(_soft(Color(glow_color.lightened(0.55 - 0.12 * i), 0.42 * bright / (1.0 + i * 0.6)), tall),
					Rect2(10.0 - 4.0 * i, STRIP_HEIGHT + 8.0 - tall / 2.0, size.x - 20.0 + 8.0 * i, tall))
	_over.draw_set_transform(Vector2.ZERO)


## The torn foil's pale rim on the front, from share `from` to `to` of the width, with its thin shadow.
func _draw_torn_edge(from: float, to: float, fade: float) -> void:
	var edge: PackedVector2Array = []
	var wide: float = smoothstep(0.0, 0.7, opened)
	var fall: float = size.y * 0.6 * burst * burst
	for i: int in PIECES + 1:
		var share: float = float(i) / PIECES
		if share >= from - 0.001 and share <= to + 0.001:
			edge.append(Vector2(size.x * share, STRIP_HEIGHT + _ragged[i] + 15.0 * sin(PI * share) * wide + fall))
	if edge.size() < 2:
		return
	var below: PackedVector2Array = []
	for point: Vector2 in edge:
		below.append(point + Vector2(0.0, 3.0))
	_over.draw_polyline(below, Color(EDGE, 0.45 * fade), 3.0, true)
	_over.draw_polyline(edge, Color(RIM, fade), 2.4, true)


func _soft(color: Color, tall: float) -> StyleBoxFlat:
	var box := StyleBoxFlat.new()
	box.bg_color = color
	box.set_corner_radius_all(int(tall / 2.0))
	box.shadow_color = Color(color, color.a * 0.5)
	box.shadow_size = int(tall * 0.6)
	return box


## Light from the opening: soft beams going up, wider and brighter with `glow`, each fading out at its end.
func _draw_glow(fade: float) -> void:
	var top := Vector2(size.x / 2.0, STRIP_HEIGHT)
	var strong: float = fade * minf(glow, 1.0)
	for i: int in 9:
		var at: float = (i - 4) / 4.0
		var turn: float = at * 0.55 + 0.05 * sin(_age * 2.0 + i * 1.9)
		var reach: float = size.y * (0.55 + 0.18 * sin(_age * 3.1 + i * 2.3)) * minf(glow, 1.6)
		var foot: Vector2 = top + Vector2(at * size.x * 0.42, 0.0)
		var way := Vector2(sin(turn), -cos(turn))
		var wide: Vector2 = way.orthogonal() * size.x * 0.07
		var near := Color(glow_color.lightened(0.35), 0.42 * strong)
		var gone := Color(glow_color, 0.0)
		draw_polygon(PackedVector2Array([foot - wide, foot + wide, foot + way * reach + wide * 2.6, foot + way * reach - wide * 2.6]),
				PackedColorArray([near, near, gone, gone]))


## The dashed tear line, and the light along it as far as `tear` has run.
func _draw_tear() -> void:
	if opened > 0.0:
		return
	var y: float = STRIP_HEIGHT
	var from: float = 0.0 if tear_from_right else tear
	var to: float = 1.0 - tear if tear_from_right else 1.0
	var x: float = size.x * maxf(0.04, from)
	while x < size.x * minf(0.96, to):
		var end: float = minf(x + 14.0, size.x * 0.96)
		_over.draw_line(Vector2(x, y + 2.0), Vector2(end, y + 2.0), Color(EDGE, 0.5), 3.0)
		_over.draw_line(Vector2(x, y), Vector2(end, y), Color(CREAM, 0.85), 3.0)
		x += 23.0
	if tear <= 0.0:
		return
	var length: float = size.x * tear
	var start: float = size.x - length if tear_from_right else 0.0
	var tip: float = start if tear_from_right else start + length
	_draw_torn_edge(to if tear_from_right else 0.0, 1.0 if tear_from_right else from, 1.0)
	# A spark where it is tearing now.
	for i: int in 6:
		var way := Vector2.from_angle(TAU * i / 6.0 + _age * 5.0) * (26.0 + 8.0 * sin(_age * 20.0 + i * 2.0))
		_over.draw_colored_polygon(PackedVector2Array([Vector2(tip, y) + way, Vector2(tip, y) + way.orthogonal() * 0.13, Vector2(tip, y) - way.orthogonal() * 0.13]),
				Color(1.0, 0.97, 0.8, 0.9))
	_over.draw_circle(Vector2(tip, y), 9.0, Color.WHITE, true, -1.0, true)
