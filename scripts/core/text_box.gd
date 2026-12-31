class_name TextBox
extends PanelContainer
## The painted box people talk in: a slanted slab low on the screen that leaves the scene in
## view, washed in the colour of whoever speaks, their face breaking out of it at the left, their name on a tag over its
## top edge with the crest of their town, the words, and a Tamer Ball that hops when there is more to read. TalkBox talks
## with it and BattleLife asks with it:
##   box.show_who(TalkFace.of("Hazel"))    nobody: Look.new()
##   box.fit(["Hello!", "A longer line."]) as big as its longest line needs, so it stands still from line to line
##   box.text_label.text = "Hello!"
##   box.arrive() / box.leave()
## Its place is its owner's: put_low() stands it at the foot of the screen. TextBox.new(TextBox.SMALL) is a smaller one for a
## row on a page (the daycare's counter): it is as wide as its container makes it, with OUT px over it for the face.

## Its usual width and height (px at the 1366x1024 base), its widest, and how far it stands from the screen's edges.
const WIDE: float = 1090.0
const WIDEST: float = 1250.0
const TALL: float = 158.0
const GAP: float = 40.0
## A small box: how big its face is beside the usual, its height, its words, and how far the face stands out over it.
const SMALL: float = 0.66
const SMALL_TALL: float = 134.0
const SMALL_WORDS: float = 0.8
const SMALL_END: float = 36.0
const OUT: float = 104.0
## From the box's left edge to the words, with a face and without one, and from the words to its right edge.
const FACE_ROOM: float = 268.0
const BARE_ROOM: float = 74.0
const END_ROOM: float = 112.0
## Over the words (under the tag) and under them.
const OVER: float = 26.0
const UNDER: float = 16.0
const ARRIVE: float = 0.24
const LEAVE: float = 0.14
## A box that comes this soon (s) after another with the same speaker takes its place without a move.
const SAME_TALK: float = 0.4

## Who speaks now, as TalkFace has them.
class Look:
	extends RefCounted
	## The name on the tag ("" none).
	var who: String = ""
	## A few words beside it ("Gym leader").
	var role: String = ""
	var colour: Color = TextLook.PLAIN
	## An icon of HudArt's on the tag ("" none).
	var crest: String = ""
	## Their picture, a strip of TextFace.CELLS (null: not there, or not yet), and the file it comes from.
	var strip: Texture2D
	var path: String = ""
	## What stands in the paint when they have no picture: an icon or an item.
	var emblem: Texture2D
	var leader: bool = false
	## A titan speaks (TextFace.wide).
	var titan: bool = false


var slab: HudSlab
var face: TextFace
var tag: HudSlab
var who_label: Label
var role_label: Label
var text_label: Label
## A line under the words, smaller, in gold ("" none).
var small_label: Label
## Under the words: a picture or bars of the owner's (add_child them here).
var extra: VBoxContainer
## The ball that says there is more.
var next: Control
var look := Look.new()
var _crest: TextureRect
var _glyph: PadGlyph
var _ball: TextureRect
var _column: VBoxContainer
var _margins: MarginContainer
var _clock: float = 0.0
var _age: float = ARRIVE
var _gone: float = -1.0
var _tag_age: float = ARRIVE
var _pixels: int = TextLook.WORDS
var _low: bool = false
var _shrink: float = 1.0

static var _last_who: String = ""
static var _last_time: int = -100000
static var _last_box: TextBox


func _init(shrink: float = 1.0) -> void:
	name = "Box"
	_shrink = shrink
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_theme_stylebox_override("panel", StyleBoxEmpty.new())
	custom_minimum_size = Vector2(0.0, SMALL_TALL) if is_small() else Vector2(WIDE, TALL)
	offset_transform_enabled = true
	offset_transform_visual_only = true
	face = TextFace.new()
	face.shrink = shrink
	face.words_from *= shrink
	var back: Control = _layer("Behind")
	back.add_child(face.behind)
	slab = HudSlab.make(TextLook.TOP, TextLook.LOW, 26.0)
	slab.rim(TextLook.RIM, 4.0)
	slab.set_part("shadow", 0.55)
	add_child(slab)
	_margins = MarginContainer.new()
	_margins.name = "Room"
	_margins.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_margins)
	_column = VBoxContainer.new()
	_column.name = "Words"
	_column.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_column.alignment = BoxContainer.ALIGNMENT_CENTER
	_column.add_theme_constant_override("separation", 4)
	_margins.add_child(_column)
	text_label = HudArt.label("words", TextLook.WORDS)
	text_label.name = "Text"
	text_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	text_label.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	text_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_column.add_child(text_label)
	small_label = HudArt.label("words", 30, HudArt.GOLD, 5)
	small_label.name = "Small"
	small_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	small_label.visible = false
	_column.add_child(small_label)
	extra = VBoxContainer.new()
	extra.name = "More"
	extra.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_column.add_child(extra)
	var front: Control = _layer("Front")
	front.add_child(face)
	tag = HudSlab.make(TextLook.TAG[0], TextLook.TAG[1], 14.0)
	tag.name = "Tag"
	tag.set_anchors_preset(Control.PRESET_TOP_LEFT)
	tag.offset_transform_enabled = true
	tag.offset_transform_visual_only = true
	front.add_child(tag)
	_crest = HudArt.icon_view("", 40.0)
	_crest.name = "Crest"
	tag.add_child(_crest)
	who_label = HudArt.label("title", 34, TextLook.TAG_INK, 0)
	who_label.name = "Who"
	who_label.add_theme_color_override("font_shadow_color", Color.TRANSPARENT)
	tag.add_child(who_label)
	role_label = HudArt.label("words", 26, Color(0.36, 0.17, 0.10), 0)
	role_label.name = "Role"
	role_label.add_theme_color_override("font_shadow_color", Color.TRANSPARENT)
	tag.add_child(role_label)
	next = Control.new()
	next.name = "Next"
	next.mouse_filter = Control.MOUSE_FILTER_IGNORE
	next.size = Vector2(54.0, 54.0)
	next.visible = false
	front.add_child(next)
	_ball = HudArt.icon_view("", 54.0)
	_ball.name = "Ball"
	_ball.texture = HudArt.item(GameItems.TAMER_BALL)
	_ball.pivot_offset = Vector2(27.0, 27.0)
	next.add_child(_ball)
	_glyph = PadGlyph.of_job("a", 32.0)
	_glyph.position = Vector2(-20.0, 30.0)
	_glyph.size = _glyph.custom_minimum_size
	next.add_child(_glyph)
	resized.connect(_lay_out)
	show_who(look)


## Draws one, too faint to see, in the first frames of whatever `under` is (Story Mode, as it opens), so that the first
## talk does not wait for its paint and its letters to be made.
static func warm(under: Node) -> void:
	if DisplayServer.get_name() == "headless":
		return  # Nothing is drawn there.
	var layer := CanvasLayer.new()
	layer.name = "WarmTextBox"
	var faint := Control.new()
	faint.modulate.a = 0.01  # Less is not drawn at all.
	faint.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(faint)
	var box := TextBox.new()
	faint.add_child(box)
	under.add_child(layer)
	var letters: String = "ABCDEFGHIJKLMNOPQRSTUVWXYZ abcdefghijklmnopqrstuvwxyz 0123456789 .,!?'"
	var some := Look.new()
	some.who = letters
	some.role = letters
	some.crest = "nature"
	some.emblem = HudArt.item(GameItems.TAMER_BALL)
	box.show_who(some)
	box.set_small(letters)
	box.next.visible = true
	var rows: Array[String] = [letters]
	box.fit(rows)
	box.say(letters)
	for i: int in 4:
		await layer.get_tree().process_frame
		if not is_instance_valid(layer) or not layer.is_inside_tree():
			return
	layer.queue_free()


## A plain layer over the whole box, whose children stand where they are put.
func _layer(node_name: String) -> Control:
	var layer := Control.new()
	layer.name = node_name
	layer.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(layer)
	return layer


func _ready() -> void:
	GameInput.of(self).kind_changed.connect(_on_kind_changed)
	_on_kind_changed("")
	_lay_out()


func _on_kind_changed(_kind: String) -> void:
	_glyph.visible = GameInput.of(self).last_kind == GameInput.CONTROLLER


## Stands at the foot of the screen, in the middle; it grows upwards.
func put_low() -> void:
	set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	grow_horizontal = Control.GROW_DIRECTION_BOTH
	grow_vertical = Control.GROW_DIRECTION_BEGIN
	_low = true
	offset_left = -custom_minimum_size.x * 0.5
	offset_right = custom_minimum_size.x * 0.5
	offset_top = -GAP - custom_minimum_size.y
	offset_bottom = -GAP


## The room its words have across in a box `wide` px wide.
func room_in(wide: float) -> float:
	return wide - _words_from() - (SMALL_END if is_small() else END_ROOM)


func _words_from() -> float:
	return (FACE_ROOM if has_face() else BARE_ROOM) * _shrink


func is_small() -> bool:
	return _shrink < 1.0


func has_face() -> bool:
	return not look.who.is_empty()


## Makes the box as big as the longest of `lines` needs: two rows in its usual size; a longer one makes it wider first,
## then higher.
func fit(lines: Array[String]) -> void:
	_pixels = TextLook.words_size(self)
	text_label.add_theme_font_size_override("font_size", _pixels)
	var most: float = WIDEST
	if is_inside_tree():
		most = minf(WIDEST, get_viewport_rect().size.x - 2.0 * GAP)
	var wide: float = minf(WIDE, most)
	if _rows(lines, wide) > 2:
		wide = most
	var rows: int = maxi(2, _rows(lines, wide))
	var row: float = text_label.get_theme_font("font").get_height(_pixels)
	row += text_label.get_theme_constant("line_spacing")
	custom_minimum_size = Vector2(wide, maxf(TALL, OVER + UNDER + rows * row + 6.0))
	_lay_words()
	reset_size()
	if _low:
		put_low()


func _rows(lines: Array[String], wide: float) -> int:
	var font: Font = text_label.get_theme_font("font")
	var most: int = 1
	for line: String in lines:
		most = maxi(most, roundi(font.get_multiline_string_size(line, HORIZONTAL_ALIGNMENT_LEFT, room_in(wide), _pixels).y / font.get_height(_pixels)))
	return most


## The words of the line that shows now, broken so that no word stands alone on the last row.
func say(text: String) -> void:
	text_label.text = text
	_lay_words()


func _lay_words() -> void:
	var room: float = room_in(size.x if is_small() else custom_minimum_size.x)
	if room < 100.0:
		return  # A small one that its container has not made room for yet.
	if is_small():
		_pixels = roundi(TextLook.words_size(self) * SMALL_WORDS)
		text_label.add_theme_font_size_override("font_size", _pixels)
	text_label.custom_minimum_size.x = TextLook.even(text_label.get_theme_font("font"), text_label.text, _pixels, room) if not text_label.text.is_empty() else room
	small_label.custom_minimum_size.x = room
	_margins.add_theme_constant_override("margin_left", roundi(_words_from()))
	_margins.add_theme_constant_override("margin_right", roundi(SMALL_END if is_small() else END_ROOM))
	_margins.add_theme_constant_override("margin_top", roundi(OVER if has_face() else (OVER + UNDER) / 2.0))
	_margins.add_theme_constant_override("margin_bottom", roundi(UNDER if has_face() else (OVER + UNDER) / 2.0))


func set_small(text: String) -> void:
	small_label.text = text
	small_label.visible = not text.is_empty()


## Shows who speaks. The same one as before just goes on.
func show_who(now: Look) -> void:
	var other: bool = now.who != look.who
	look = now
	who_label.text = now.who
	who_label.visible = not now.who.is_empty()
	role_label.text = now.role
	role_label.visible = not now.role.is_empty()
	tag.visible = who_label.visible
	var faces: Array[Color] = TextLook.GOLD_TAG if now.leader else TextLook.TAG
	tag.faces(faces[0], faces[1])
	tag.rim(now.colour.darkened(0.15), 4.0)
	_crest.texture = HudArt.icon(now.crest) if not now.crest.is_empty() else null
	slab.paint(now.colour, 0.27 if has_face() else 0.09, false, HudArt.STROKES.find(now.crest) + 1)
	show_strip(now.strip)
	if other:
		_tag_age = 0.0
	_lay_words()
	_lay_out()


## Their picture, once it is there.
func show_strip(strip: Texture2D) -> void:
	look.strip = strip
	face.wide = look.titan
	if strip != null:
		face.show_picture(strip, look.colour, TextFace.CELLS)
	else:
		face.show_picture(look.emblem if has_face() else null, look.colour, 1, 190.0)
	face.stand_in(size)
	face.pop(TextLook.calm(self))


func _lay_out() -> void:
	if is_small():
		_lay_words()
	face.stand_in(size)
	next.position = Vector2(size.x - 96.0, size.y - 72.0)
	var x: float = 18.0
	_crest.visible = _crest.texture != null
	if _crest.visible:
		_crest.position = Vector2(x, 9.0)
		x += 46.0
	else:
		x += 8.0
	var tall: float = 58.0
	who_label.size = who_label.get_minimum_size()
	who_label.position = Vector2(x, (tall - who_label.size.y) * 0.5 - 1.0)
	x += HudArt.width_of(who_label)
	if role_label.visible:
		role_label.size = role_label.get_minimum_size()
		role_label.position = Vector2(x + 14.0, (tall - role_label.size.y) * 0.5 + 1.0)
		x += 14.0 + HudArt.width_of(role_label)
	tag.position = Vector2(FACE_ROOM * _shrink - 8.0, -32.0)
	tag.size = Vector2(x + 28.0, tall)


## Comes up from below; right after another box with the same speaker it is simply there.
func arrive() -> void:
	var same: bool = not look.who.is_empty() and _last_who == look.who and Time.get_ticks_msec() - _last_time < SAME_TALK * 1000.0
	if same and is_instance_valid(_last_box) and _last_box != self and _last_box.leaving():
		_last_box._gone = LEAVE
		_last_box._pose()
	_gone = -1.0
	_age = ARRIVE if same else 0.0
	_tag_age = ARRIVE if same else -0.08
	face.pop(same or TextLook.calm(self))
	_pose()


## Goes down and out (LEAVE seconds, while its owner lets it show and runs advance()).
func leave() -> void:
	_gone = 0.0
	next.visible = false
	_last_who = look.who
	_last_time = Time.get_ticks_msec()
	_last_box = self


func leaving() -> bool:
	return _gone >= 0.0 and _gone < LEAVE


func advance(step: float) -> void:
	_clock += step
	_age = minf(_age + step, ARRIVE)
	_tag_age = minf(_tag_age + step, ARRIVE)
	if _gone >= 0.0:
		_gone += step
	face.advance(step)
	_pose()
	if next.visible:
		# A hop now and then, and a rock as it lands.
		var beat: float = fmod(_clock, 1.1)
		_ball.position.y = -13.0 * sin(PI * clampf(beat / 0.36, 0.0, 1.0))
		_ball.rotation = 0.2 + 0.22 * sin(TAU * clampf((beat - 0.36) / 0.4, 0.0, 1.0)) * (1.0 - clampf((beat - 0.36) / 0.4, 0.0, 1.0))


func _pose() -> void:
	var still: bool = TextLook.calm(self)
	var t: float = _age / ARRIVE
	var out: float = clampf(_gone / LEAVE, 0.0, 1.0) if _gone >= 0.0 else 0.0
	modulate.a = clampf(t * 2.2, 0.0, 1.0) * (1.0 - out)
	offset_transform_position.y = 0.0 if still else 64.0 * (1.0 - HudTile.ease_out(t)) + 26.0 * out * out
	var tag_in: float = clampf(_tag_age / ARRIVE, 0.0, 1.0)
	tag.modulate.a = clampf(tag_in * 2.0, 0.0, 1.0)
	tag.offset_transform_position.x = 0.0 if still else -44.0 * (1.0 - HudTile.ease_out(tag_in))
