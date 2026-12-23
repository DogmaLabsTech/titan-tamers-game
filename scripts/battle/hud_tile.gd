class_name HudTile
extends Button
## A button of the fight's HUD: a slanted painted slab (HudSlab) with a picture or an icon, a title and
## a note. Its `text` (title, then the note on a second line) is what it says; the tile draws those
## words itself. It moves on the fight's clock (advance): it sweeps in, comes forward under the
## highlight or the mouse and gives under a press. Only its look moves: the place to tap stands still.
##   HudTile.make("Bag", Vector2(150, 120), HudTile.STACK)   the icon over the word
##   HudTile.make("Potion", Vector2(0, 100), HudTile.ROW)    the picture left of the words

const ROW: int = 0
const STACK: int = 1
const GREY_PAINT: Color = Color(0.33, 0.33, 0.43)
const FOCUS: Color = Color(1.0, 0.86, 0.26)
## How long a tile takes to sweep in (s), and how fast it answers the highlight and a press (a second).
const ARRIVE: float = 0.3
const ANSWER: float = 9.0
## How long it takes to go once a choice is made (s): the chosen one gives and flashes, the others
## sweep out.
const LEAVE: float = 0.24
const SWEEP: float = 0.15

var layout: int = ROW
var slab: HudSlab
var title: Label
var note: Label
var picture: TextureRect
## The controller's button on the tile in focus ("A").
var hint: Label
var colour: Color = HudArt.PLAIN
## The paint's share of the tile's width.
var reach: float = 0.3
## Its brush stroke (HudArt.stroke_of).
var stroke: int = 0
## How big the picture is drawn (px), and how far it stands out over the top edge.
var picture_size: float = 64.0
var picture_rise: float = 0.0
## The picture and the title stand together in the middle (a card's one button).
var centred: bool = false
## The words are centred in the room right of the picture.
var words_centred: bool = false
## A small picture that stands where the note would, while it is visible (it says it without words).
var cue: Control
## Room kept free right of the words (a bar, a badge).
var right_room: float = 0.0
## Where it sweeps in from (px), and how it comes forward under the highlight.
var from: Vector2 = Vector2(110.0, 0.0)
var forward: Vector2 = Vector2(-12.0, 0.0)
## The tile calls for a press: its own colour glows round it and a light sweeps over it (gold is only
## for the tile in focus).
var calling: bool = false
var _arrive: float = ARRIVE
var _leave: float = -1.0
var _chosen: bool = false
var _heat: float = 0.0
var _press: float = 0.0
var _clock: float = 0.0
var _said: String = ""
var _was_grey: int = -1


static func make(node_name: String, minimum: Vector2, how: int = ROW) -> HudTile:
	var tile := HudTile.new()
	tile.set_up(node_name, minimum, how)
	return tile


func set_up(node_name: String, minimum: Vector2, how: int) -> void:
	name = node_name
	layout = how
	custom_minimum_size = minimum
	focus_mode = Control.FOCUS_ALL
	clip_text = true
	# The words are the tile's own labels: the button's drawing of them is left out.
	for state: String in ["normal", "hover", "pressed", "disabled", "focus", "hover_pressed"]:
		add_theme_stylebox_override(state, StyleBoxEmpty.new())
	for state: String in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color", "font_disabled_color", "font_hover_pressed_color", "font_outline_color"]:
		add_theme_color_override(state, Color.TRANSPARENT)
	offset_transform_enabled = true
	offset_transform_visual_only = true
	offset_transform_pivot_ratio = Vector2(0.5, 0.5)
	slab = HudSlab.make()
	add_child(slab)
	picture = HudArt.icon_view("", picture_size)
	add_child(picture)
	title = HudArt.label("title", 36 if how == ROW else 30)
	title.name = "Title"
	add_child(title)
	note = HudArt.label("words", 31, HudArt.QUIET, 6)
	note.name = "Note"
	add_child(note)
	hint = HudArt.label("title", 24, HudArt.INK, 0)
	hint.name = "Hint"
	hint.text = "A"
	hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hint.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	hint.size = Vector2(38.0, 38.0)
	hint.visible = false
	var ring := StyleBoxFlat.new()
	ring.bg_color = FOCUS
	ring.set_corner_radius_all(19)
	hint.add_theme_stylebox_override("normal", ring)
	hint.add_theme_constant_override("shadow_offset_y", 0)
	add_child(hint)
	resized.connect(lay_out)


func _ready() -> void:
	lay_out()
	advance(0.0)


## The px the left edge stands in at height `y` (the slab leans forward).
func lean_at(y: float) -> float:
	return HudSlab.LEAN * (size.y - y)


func show_text(words: String) -> void:
	text = words
	_read_text()


func _read_text() -> void:
	_said = text
	title.text = text.get_slice("\n", 0)
	note.text = text.get_slice("\n", 1) if text.contains("\n") else ""
	lay_out()


## Its picture: an icon or a texture (null: none).
func show_picture(texture: Texture2D, pixels: float, rise: float = 0.0) -> void:
	picture.texture = texture
	picture_size = pixels
	picture_rise = rise
	lay_out()


func lay_out() -> void:
	if title == null:
		return
	picture.visible = picture.texture != null
	picture.custom_minimum_size = Vector2.ZERO
	picture.size = Vector2(picture_size, picture_size)
	# On the bottom left corner, over the paint: clear of the words, the power and the health.
	hint.position = Vector2(-9.0, size.y - 31.0)
	if layout == STACK:
		var tall: float = title.get_minimum_size().y
		var top: float = (size.y - picture_size - tall) * 0.5 + 2.0
		picture.position = Vector2((size.x - picture_size) * 0.5 + 3.0, top)
		# The word is centred on the slab at its own height, which leans left of the tile's middle.
		title.size = Vector2(size.x - 6.0, tall)
		title.position = Vector2(0.0, top + picture_size - 1.0)
		title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		note.visible = false
		return
	var x: float = lean_at(size.y * 0.5) + 14.0
	if picture.visible:
		picture.position = Vector2(x, (size.y - picture_size) * 0.5 - picture_rise)
		x += picture_size + 14.0
	else:
		x += 14.0
	if centred:
		_fit(title, INF)
		x = (size.x - HudArt.width_of(title) - (picture_size + 14.0 if picture.visible else 0.0)) * 0.5
		if picture.visible:
			# The picture after the words: an arrow that points on.
			picture.position.x = x + HudArt.width_of(title) + 14.0
	var room: float = maxf(size.x - x - right_room - 26.0, 10.0)
	_fit(title, room)
	_fit(note, room)
	var cued: bool = cue != null and cue.visible
	note.visible = not note.text.is_empty() and not cued
	var high: float = title.get_minimum_size().y
	var under: float = note.get_minimum_size().y - 4.0 if note.visible else 0.0
	if cued:
		under = cue.size.y + 4.0
	var y: float = (size.y - high - under) * 0.5
	title.size = Vector2(room, high)
	title.position = Vector2(x + 3.0, y)
	note.size = Vector2(room, under + 4.0)
	note.position = Vector2(x - 3.0, y + high - 4.0)
	note.clip_text = true
	var side: HorizontalAlignment = HORIZONTAL_ALIGNMENT_CENTER if words_centred else HORIZONTAL_ALIGNMENT_LEFT
	title.horizontal_alignment = side
	note.horizontal_alignment = side
	if cued:
		cue.position = Vector2(x - 3.0 + ((room - cue.size.x) * 0.5 if words_centred else 0.0), y + high)


## Words too long for the tile are drawn smaller, down to 18 px (`big` is their own size).
func _fit(label: Label, room: float) -> void:
	if not label.has_meta(&"big"):
		label.set_meta(&"big", label.get_theme_font_size("font_size"))
	var pixels: int = label.get_meta(&"big")
	label.add_theme_font_size_override("font_size", pixels)
	var wide: float = HudArt.width_of(label)
	if wide > room:
		label.add_theme_font_size_override("font_size", maxi(18, floori(pixels * room / wide)))


## Sweeps in after `wait` seconds.
func arrive(wait: float) -> void:
	_arrive = -wait
	_leave = -1.0
	advance(0.0)


## Goes, after a choice: `chosen` is the one that was pressed.
func leave(chosen: bool) -> void:
	_leave = 0.0
	_chosen = chosen


func _go(step: float) -> void:
	_leave += step
	if _chosen:
		# A squash and a flash, then it fades.
		offset_transform_scale = Vector2.ONE * (1.0 - 0.1 * sin(PI * clampf(_leave / SWEEP, 0.0, 1.0)))
		slab.set_part("lift", 0.75 * (1.0 - smoothstep(0.0, LEAVE, _leave)))
		slab.rim(Color.WHITE, 5.0)
		modulate.a = 1.0 - smoothstep(SWEEP, LEAVE, _leave)
	else:
		var out: float = smoothstep(0.0, 1.0, _leave / SWEEP)
		offset_transform_position = from * 0.6 * out
		modulate.a = 1.0 - out


func advance(step: float) -> void:
	if slab == null:
		return
	if _leave >= 0.0:
		_go(step)
		return
	if text != _said:
		_read_text()
	_clock += step
	# A finger's or mouse's press gives a hidden focus: no ring for it. Only a real mouse hovers.
	var focused: bool = has_focus(true)
	var near: bool = focused or (is_hovered() and not disabled and GameInput.of(self).last_kind == GameInput.MOUSE)
	_heat = move_toward(_heat, 1.0 if near else 0.0, step * ANSWER)
	_press = move_toward(_press, 1.0 if button_pressed or get_draw_mode() == DRAW_PRESSED else 0.0, step * ANSWER * 1.8)
	_arrive = minf(_arrive + step, ARRIVE)
	var in_by: float = ease_out(clampf(_arrive / ARRIVE, 0.0, 1.0))
	var warm: float = smoothstep(0.0, 1.0, _heat)
	offset_transform_position = from * (1.0 - in_by) + forward * warm
	offset_transform_scale = Vector2.ONE * (1.0 + 0.025 * warm - 0.06 * _press)
	modulate.a = clampf(_arrive / ARRIVE * 1.6, 0.0, 1.0)
	_show_state(focused, warm)


func _show_state(focused: bool, warm: float) -> void:
	# A choice that only waits a moment (a card that opened by itself) is not greyed meanwhile.
	var off: bool = disabled and not has_meta(&"settling")
	var grey: int = 1 if off else 0
	if grey != _was_grey:
		_was_grey = grey
		title.add_theme_color_override("font_color", HudArt.GREY_WORDS if off else HudArt.WORDS)
		note.add_theme_color_override("font_color", HudArt.GREY_WORDS if off else note_colour())
		picture.modulate = Color(0.62, 0.62, 0.72, 0.8) if off else Color.WHITE
		show_face()
	var beat: float = 0.5 + 0.5 * sin(_clock * 5.0)
	slab.set_part("lift", 0.16 * warm + 0.3 * _press)
	if focused:
		slab.rim(FOCUS, 5.0)
		slab.glow(Color(FOCUS, 0.55 + 0.3 * beat), 26.0)
	elif calling and not off:
		slab.rim(Color(1.0, 1.0, 1.0, 0.7 + 0.3 * beat), 3.0)
		slab.glow(Color(colour.lightened(0.25), 0.3 + 0.45 * beat), 22.0)
	else:
		slab.rim(Color(HudArt.CREAM, 0.16 if off else 0.62 + 0.35 * warm), 2.5)
		slab.glow(Color.TRANSPARENT)
	# A light sweeps over a tile that calls, every 2.4 s.
	slab.set_part("sheen", fmod(_clock, 2.4) / 0.7 * 1.3 - 0.15 if calling and not off else -1.0)
	hint.visible = focused and not off and GameInput.of(self).last_kind == GameInput.CONTROLLER


func note_colour() -> Color:
	return HudArt.QUIET


## The slab's paint for what the tile is now.
func show_face() -> void:
	if _was_grey == 1:
		slab.faces(HudArt.GREY_FACE.lightened(0.05), HudArt.GREY_FACE)
		slab.paint(GREY_PAINT, reach)
	elif layout == STACK:
		slab.faces(Color(colour.lightened(0.06), 0.96), Color(colour.darkened(0.42), 0.96))
		slab.paint(Color.TRANSPARENT, 0.0)
	else:
		slab.faces(HudSlab.top.lerp(Color(colour.darkened(0.5), 0.95), 0.25), HudSlab.low.lerp(Color(colour.darkened(0.7), 0.95), 0.25))
		slab.paint(colour, reach, false, stroke)


## The face behind the note's words now (the paint, where it reaches them).
func shown_face() -> Color:
	if _was_grey == 1:
		return HudArt.GREY_FACE if reach < 0.5 else GREY_PAINT
	return colour if reach >= 0.5 or layout == STACK else HudSlab.low


func set_colour(paint: Color, share: float = -1.0, brush: int = 0) -> void:
	colour = paint
	stroke = brush
	if share >= 0.0:
		reach = share
	show_face()


## Out fast, a touch past the end, then home.
static func ease_out(t: float) -> float:
	var back: float = 1.3
	return 1.0 + (back + 1.0) * pow(t - 1.0, 3.0) + back * pow(t - 1.0, 2.0)
