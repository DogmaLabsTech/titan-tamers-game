class_name DexMap
extends Control
## The island on a titan's page, in the pause map's own paint (assets/game/map/board.gdshader), all of it, with a light where
## the titan lives. A place whose road is closed is still a pencil drawing, as on the map. Only to look at: nothing to press.

const ASPECT: float = 1.5
## The room round the island (shares of the map's height).
const ROOM: Vector2 = Vector2(0.05, 0.045)
const NAME: int = 23
const HERE: float = 82.0

## Every place's button on the map, small: its name on a tag.
var _spots: Array[DexWhere.Spot] = []
var _open: Array[String] = []
## Its face for the pins (null: a question mark).
var _face: Texture2D
var _sheet: ColorRect
var _pins: Control
var _time: float = 0.0
var _tags: Dictionary[String, StyleBoxTexture] = {}


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_sheet = ColorRect.new()
	_sheet.name = "Island"
	_sheet.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_sheet.set_anchors_preset(Control.PRESET_FULL_RECT)
	var look := ShaderMaterial.new()
	look.shader = load("res://assets/game/map/board.gdshader") as Shader
	look.set_shader_parameter(&"island", MapLook.art("island"))
	look.set_shader_parameter(&"lines", MapLook.art("island-lines"))
	look.set_shader_parameter(&"sea", MapLook.art("sea"))
	look.set_shader_parameter(&"inset", 1.0)
	var flat: PackedVector2Array = []
	for id: String in GamePlaces.ORDER:
		flat.append(GamePlaces.map_spot(id) * Vector2(ASPECT, 1.0))
	look.set_shader_parameter(&"spots", flat)
	_sheet.material = look
	add_child(_sheet)
	_pins = Control.new()
	_pins.name = "Pins"
	_pins.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_pins.set_anchors_preset(Control.PRESET_FULL_RECT)
	_pins.draw.connect(_draw_pins)
	add_child(_pins)
	for kind: String in ["tag", "tag-sun", "tag-off"]:
		_tags[kind] = MapLook.paper(kind)
	resized.connect(_fit)
	_fit()


## titan: whose face stands on the lights ("": a question mark, for one not caught yet).
func show_spots(spots: Array[DexWhere.Spot], open: Array[String], titan: String) -> void:
	_spots = spots
	_open = open
	_face = MapLook.titan(titan) if MapLook.has_titan(titan) else null
	var paint: PackedFloat32Array = []
	for id: String in GamePlaces.ORDER:
		paint.append(1.0 if open.has(id) else 0.0)
	(_sheet.material as ShaderMaterial).set_shader_parameter(&"opened", paint)
	_pins.queue_redraw()


## The places with a light on them.
func lit() -> PackedStringArray:
	var found: PackedStringArray = []
	for spot: DexWhere.Spot in _spots:
		found.append(GamePlaces.on_map(spot.place))
	return found


func _tall() -> float:
	return minf(size.x / (ASPECT + 2.0 * ROOM.x), size.y / (1.0 + 2.0 * ROOM.y))


## Where a place is on this map, in pixels.
func at(place: String) -> Vector2:
	return (GamePlaces.map_spot(place) * Vector2(ASPECT, 1.0) - Vector2(ASPECT, 1.0) / 2.0) * _tall() + size / 2.0


func _fit() -> void:
	var look := _sheet.material as ShaderMaterial
	look.set_shader_parameter(&"board", size)
	look.set_shader_parameter(&"middle", Vector2(ASPECT / 2.0, 0.5))
	look.set_shader_parameter(&"tall", maxf(_tall(), 1.0))
	_pins.queue_redraw()


func _process(delta: float) -> void:
	if is_visible_in_tree() and not _spots.is_empty():
		_time += delta
		_pins.queue_redraw()


func _draw_pins() -> void:
	var lives: PackedStringArray = lit()
	for id: String in GamePlaces.ORDER:
		if not lives.has(id):
			_tag(id, at(id) + Vector2(0.0, 30.0), "tag" if _open.has(id) else "tag-off")
	for id: String in lives:
		var here: Vector2 = at(id)
		var beat: float = fposmod(_time * 0.55, 1.0)
		for k: float in [0.0, 0.5]:
			var far: float = fposmod(beat + k, 1.0)
			_pins.draw_arc(here, 20.0 + 48.0 * far, 0.0, TAU, 48, Color(1.0, 0.92, 0.45, 0.95 * (1.0 - far)), 6.0 * (1.0 - far) + 1.0, true)
		_tag(id, here + Vector2(0.0, 36.0), "tag-sun")
		# A drop-shaped pin with the titan's face, its point on the town.
		var hop: float = absf(sin(_time * 2.4)) * 7.0
		var middle: Vector2 = here - Vector2(0.0, HERE * 0.72 + hop)
		var r: float = HERE / 2.0
		_pins.draw_circle(here + Vector2(0.0, 1.0), 9.0, Color(MapLook.NIGHT, 0.35), true, -1.0, true)
		for ring: Array in [[r + 4.0, MapLook.INK], [r, MapLook.SUN], [r - 6.0, MapLook.PAPER]]:
			var wide: float = ring[0]
			_pins.draw_circle(middle, wide, ring[1], true, -1.0, true)
			if wide > r - 5.0:
				var down: float = here.y - hop - middle.y - (0.0 if wide > r else 7.0)
				_pins.draw_colored_polygon(PackedVector2Array([middle + Vector2(-wide * 0.72, wide * 0.66), middle + Vector2(0.0, down), middle + Vector2(wide * 0.72, wide * 0.66)]), ring[1])
		_pins.draw_circle(middle, r - 6.0, MapLook.PAPER, true, -1.0, true)
		var face := Rect2(middle - Vector2.ONE * (r - 7.0), Vector2.ONE * (r - 7.0) * 2.0)
		if _face != null:
			_pins.draw_texture_rect(_face, face, false)
		else:
			var mark: Font = MenuLook.round_font()
			_pins.draw_string(mark, middle + Vector2(-r, mark.get_ascent(50) * 0.37), "?", HORIZONTAL_ALIGNMENT_CENTER, r * 2.0, 50, MapLook.INK)


func _tag(id: String, middle: Vector2, kind: String) -> void:
	var font: Font = MenuLook.font()
	var words: String = GamePlaces.title(id)
	var wide: float = font.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, NAME).x + 30.0
	var rect := Rect2(middle - Vector2(wide / 2.0, 19.0), Vector2(wide, 38.0))
	# Out from under a pin that stands over it.
	for place: String in lit():
		var pin := Rect2(at(place) - Vector2(HERE * 0.62, HERE * 1.42), Vector2(HERE * 1.24, HERE * 1.42))
		if place != id and pin.intersects(rect):
			rect.position.x = pin.end.x if middle.x > at(place).x else pin.position.x - wide
	rect.position = rect.position.clamp(Vector2(6.0, 6.0), (size - rect.size - Vector2(6.0, 6.0)).max(Vector2(6.0, 6.0)))
	_pins.draw_style_box(_tags[kind], rect)
	_pins.draw_string(font, rect.position + Vector2(15.0, 19.0 + font.get_ascent(NAME) * 0.36), words, HORIZONTAL_ALIGNMENT_LEFT, -1, NAME, MapLook.INK if kind != "tag-off" else MapLook.INK_SOFT)
