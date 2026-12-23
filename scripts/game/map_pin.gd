class_name MapPin
extends Button
## A place on the map: its name on a paper tag with its gym's badge (in stone until it is won, a padlock while the place
## is closed), under its painted town. The button is the town and the tag together, big enough for a finger. A place
## that is off the board waits at its edge under a smaller tag that points to it, so it can always be reached.
## PauseMap moves it with the board (follow) and says what it shows (show_state).

const TAG_TALL: float = 50.0
const MEDAL: float = 62.0
const TEXT: int = 26
const SMALL_MEDAL: float = 48.0
const SMALL_TEXT: int = 21
## Half of the town above the tag that also takes the press.
const TOWN: Vector2 = Vector2(74.0, 58.0)
## Room between a badge at the edge and the board's frame.
const EDGE: float = 34.0
## Places whose name hangs lower once the map is near, off a landmark (shares of the map's height): Shellport's
## covered bridge.
const LOWER: Dictionary[String, float] = {"shellport": 0.040}

var id: String
var words: String
var gym: String
var open: bool = false
var won: bool = false
var chosen: bool = false
## Off the board: a smaller tag waits at its edge, with a point toward the town (with the tamer's face where the tamer is).
var away: bool = false
var here: bool = false
## Where its town is, in the board's pixels (also when that is off it).
var town: Vector2 = Vector2.ZERO
var _small: float = 150.0
var _wide: float = 200.0
var _pop: float = 1.0
var _pop_tween: Tween
var _shake: float = 0.0
var _time: float = 0.0
var _tags: Dictionary[String, StyleBoxTexture] = {}
var _ring: StyleBoxFlat
var _face: Texture2D
var _badge: AtlasTexture
var _lock: Texture2D
var _placed: bool = false
var _from: float = INF


static func make(place: String) -> MapPin:
	var pin := MapPin.new()
	pin.id = place
	pin.name = place.to_pascal_case().replace("-", "")
	pin.words = GamePlaces.title(place)
	pin.gym = GamePlaces.gym_of(place)
	pin.mouse_filter = Control.MOUSE_FILTER_PASS  # A drag that starts on a place still moves the map.
	for kind: String in ["tag", "tag-sun", "tag-off"]:
		pin._tags[kind] = MapLook.paper(kind)
	pin._ring = MapLook.ring(22)
	pin._face = MapLook.art("face")
	pin._lock = MapLook.art("lock")
	pin.action_mode = BaseButton.ACTION_MODE_BUTTON_RELEASE
	for state: String in ["normal", "hover", "pressed", "disabled", "focus", "hover_pressed"]:
		pin.add_theme_stylebox_override(state, StyleBoxEmpty.new())
	return pin


func _ready() -> void:
	_small = get_theme_default_font().get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, SMALL_TEXT).x + SMALL_MEDAL + 28.0
	_wide = get_theme_default_font().get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, TEXT).x + MEDAL + 38.0
	focus_entered.connect(queue_redraw)
	focus_exited.connect(queue_redraw)
	mouse_entered.connect(queue_redraw)
	mouse_exited.connect(queue_redraw)
	button_down.connect(queue_redraw)
	button_up.connect(queue_redraw)


func show_state(is_open: bool, is_won: bool) -> void:
	open = is_open
	won = is_won
	_badge = MapLook.badge(gym, won)
	queue_redraw()


func choose(on: bool) -> void:
	if on and not chosen:
		pop(1.14)
	chosen = on
	z_index = 1 if on else 0
	queue_redraw()


func pop(how: float, springy: bool = true) -> void:
	if not is_inside_tree():
		return
	if _pop_tween != null:
		_pop_tween.kill()
	_pop = how
	_pop_tween = create_tween()
	if springy:
		_pop_tween.tween_property(self, "_pop", 1.0, 0.45).set_trans(Tween.TRANS_ELASTIC).set_ease(Tween.EASE_OUT)
	else:
		_pop_tween.tween_property(self, "_pop", 1.0, 0.18).set_trans(Tween.TRANS_SINE)


## A closed place shakes its head.
func shake() -> void:
	_shake = 1.0


func _process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	_time += delta
	_shake = maxf(_shake - delta * 2.4, 0.0)
	if has_focus(true) or _pop != 1.0 or _shake > 0.0:
		queue_redraw()


## Stands the pin at its spot on the board, or at the board's edge when that is off it or its name would lie under `taken`
## (the words along the top and the buttons along the bottom).
func follow(view: MapView, taken: Array[Rect2] = []) -> void:
	var at: Vector2 = view.to_board(GamePlaces.map_spot(id))
	var full := Vector2(maxf(_wide, TOWN.x * 2.0), TOWN.y + _gap(view) + TAG_TALL + 8.0)
	var rect := Rect2(at - Vector2(full.x / 2.0, TOWN.y), full)
	var board := Rect2(Vector2.ZERO, view.size).grow(-EDGE)
	var was: bool = away
	town = at
	away = not board.grow(24.0).encloses(Rect2(at - Vector2(40.0, 30.0), Vector2(80.0, 60.0)))
	var held := Rect2(rect.position.clamp(board.position, (board.end - full).max(board.position)), full)
	for other: Rect2 in taken:
		away = away or other.intersects(Rect2(held.position + Vector2(0.0, full.y - TAG_TALL - 4.0), Vector2(full.x, TAG_TALL)))
	if away:
		var small := Vector2(_small if has_words() else SMALL_MEDAL + 10.0, TAG_TALL + 8.0)
		rect = Rect2((at - small / 2.0).clamp(board.position, board.end - small), small)
	else:
		rect = held
	if not size.is_equal_approx(rect.size) or was != away:
		size = rect.size
		queue_redraw()
		if was != away and _placed:
			pop(1.25 if away else 0.8, false)  # It eases into its other size.
	_placed = true
	if away:
		queue_redraw()  # Its arrow turns.
	_from = position.y if was and away else INF
	position = rect.position


## At the board's edge: slides softly to this height, or stands there `at_once`.
func slide(y: float, at_once: bool) -> void:
	position.y = y if at_once or _from == INF else lerpf(_from, y, 1.0 - exp(-get_process_delta_time() * 16.0))


## At the board's edge a closed place is only its lock, until it is chosen: fewer names in the way.
func has_words() -> bool:
	return not away or open or chosen


## How far under the middle of the town its tag hangs: farther when the map is near and the town is big.
func _gap(view: MapView) -> float:
	return clampf(view.tall * 0.052, 24.0, 74.0) + view.tall * float(LOWER.get(id, 0.0)) * smoothstep(1.2, 1.7, view.near())


## Where the name stands, in the board's pixels.
func tag_rect() -> Rect2:
	if away:
		return Rect2(position + Vector2(0.0, 4.0), Vector2(size.x, TAG_TALL))
	return Rect2(position + Vector2(size.x / 2.0 - _wide / 2.0, size.y - TAG_TALL - 4.0), Vector2(_wide, TAG_TALL))


func _draw() -> void:
	var tall_of: float = TAG_TALL if not away else TAG_TALL - 6.0
	var wide_of: float = size.x if away else _wide
	var medal: float = SMALL_MEDAL if away else MEDAL
	var text: int = SMALL_TEXT if away else TEXT
	var middle: Vector2 = size / 2.0 if away else Vector2(size.x / 2.0, size.y - TAG_TALL / 2.0 - 4.0)
	var grow: float = _pop * (0.96 if is_pressed() else 1.0) * (1.06 if chosen and not away else 1.0)
	draw_set_transform(middle + Vector2(sin(_shake * 26.0) * 9.0 * _shake, 0.0), 0.0, Vector2.ONE * grow)
	var tag := Rect2(-wide_of / 2.0, -tall_of / 2.0, wide_of, tall_of)
	var kind: String = "tag-sun" if chosen else ("tag" if open else "tag-off")
	if away:
		_point(tag, position + middle)
	if not has_words():
		_medal(Vector2(0.0, -2.0), medal)
		return
	draw_style_box(_tags[kind], tag)
	if has_focus(true):
		draw_style_box(_ring, tag.grow(1.5 * sin(_time * 5.0)))
	elif is_hovered():
		draw_rect(tag.grow(-3.0), Color(1.0, 1.0, 1.0, 0.18))
	var font: Font = get_theme_default_font()
	var line: float = font.get_ascent(text) - font.get_descent(text)
	draw_string(font, Vector2(tag.position.x + medal + (8.0 if away else 14.0), line / 2.0 - 2.0), words, HORIZONTAL_ALIGNMENT_LEFT, -1, text,
			MapLook.INK if open or chosen else MapLook.SHUT.darkened(0.25))
	var at := Vector2(tag.position.x + medal / 2.0 - (2.0 if away else 4.0), -4.0 if not away else -2.0)
	if away and here:
		draw_texture_rect(_face, Rect2(at - Vector2.ONE * medal * 0.52, Vector2.ONE * medal * 1.04), false)
	else:
		_medal(at, medal)


## A small arrow head that sticks out of the tag toward the town.
func _point(tag: Rect2, middle: Vector2) -> void:
	var way: Vector2 = (town - middle).normalized()
	if way.is_zero_approx():
		return
	var half: Vector2 = tag.size / 2.0
	var out: float = minf(half.x / maxf(absf(way.x), 0.001), half.y / maxf(absf(way.y), 0.001))
	var side: Vector2 = way.orthogonal() * 13.0
	var foot: Vector2 = way * (out - 5.0)
	var shape: PackedVector2Array = [foot + side, way * (out + 17.0), foot - side]
	draw_colored_polygon(shape, MapLook.SUN if chosen else (MapLook.PAPER if open else Color(0.86, 0.84, 0.80)))
	draw_polyline(shape, MapLook.LINE, 3.0, true)


func _medal(at: Vector2, wide_of: float) -> void:
	var r: float = wide_of / 2.0
	draw_circle(at + Vector2(0.0, 4.0), r + 1.0, Color(MapLook.NIGHT, 0.30), true, -1.0, true)
	draw_circle(at, r, MapLook.LINE, true, -1.0, true)
	var type: Color = GameTheme.TYPE_COLORS.get(str(GameGyms.GYMS[gym]["type"]), MapLook.PAPER)
	draw_circle(at, r - 3.0, (type.lerp(MapLook.PAPER, 0.45) if won else MapLook.PAPER) if open else Color(0.78, 0.77, 0.80), true, -1.0, true)
	if not open:
		var lock := Vector2.ONE * wide_of * 0.92
		draw_texture_rect(_lock, Rect2(at - lock / 2.0, lock), false)
		return
	var side: float = wide_of * (0.98 if won else 0.86)
	draw_texture_rect(_badge, Rect2(at - Vector2.ONE * side / 2.0, Vector2.ONE * side), false)
