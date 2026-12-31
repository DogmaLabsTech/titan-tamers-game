class_name TextLook
extends RefCounted
## How every box with words over the game looks: the fight's
## slanted painted slab in evening plum, in the colour of whoever speaks. TextBox is the box people talk in. For the rest:
##   TextLook.card(panel)                  a PanelContainer (a question, the travel list, the shop's counter) as a painted card
##   TextLook.button(b, colour, "a")       a Button (Talk, Travel) as a painted tile; "a": the controller's button that presses it
##   TextLook.plate(label)                 a soft dark stroke behind words that stand on the picture (the goal, a film's words)
## They change only the look: names, words, sizes, presses and signals stay the owner's.

## The box's face, top and foot.
const TOP: Color = Color(0.30, 0.19, 0.36, 0.97)
const LOW: Color = Color(0.15, 0.09, 0.24, 0.97)
const RIM: Color = Color(1.0, 0.94, 0.8, 0.95)
## A name's tag, and a gym leader's.
const TAG: Array[Color] = [Color(1.0, 0.97, 0.88), Color(0.98, 0.88, 0.68)]
const GOLD_TAG: Array[Color] = [Color(1.0, 0.90, 0.48), Color(0.96, 0.70, 0.20)]
const TAG_INK: Color = Color(0.17, 0.08, 0.22)
## For words nobody says (a tip, a sign), and the quiet answer to a question.
const PLAIN: Color = Color(0.46, 0.36, 0.72)
const QUIET: Color = Color(0.36, 0.40, 0.62)
const YES: Color = Color(0.93, 0.34, 0.13)
const GOLD: Color = Color(0.90, 0.60, 0.10)
## The lightest a paint may be (its luminance).
const LIGHTEST: float = 0.58
## The size of spoken words (px at the 1366x1024 base), and with GameSettings.big_words.
const WORDS: int = 42
const BIG_WORDS: int = 54


static func words_size(node: Node) -> int:
	return BIG_WORDS if _settings(node) != null and _settings(node).big_words else WORDS


## True when boxes are to come and go without flying about.
static func calm(node: Node) -> bool:
	return _settings(node) != null and _settings(node).gentle_effects


static func _settings(node: Node) -> GameSettings:
	if not node.is_inside_tree() or not node.has_node(^"/root/Audio"):
		return null
	return GameAudio.of(node).settings


## A colour strong enough to paint with: neither near white nor near black. A grey gives `instead`.
static func paint_of(colour: Color, instead: Color = PLAIN) -> Color:
	if colour.s < 0.12:
		return instead
	var paint := Color.from_hsv(colour.h, clampf(colour.s, 0.55, 0.88), clampf(colour.v, 0.60, 0.84))
	var light: float = paint.get_luminance()
	return paint.darkened(1.0 - LIGHTEST / light) if light > LIGHTEST else paint  # A yellow: white words stand on it.


## The narrowest width that keeps `text` on as few lines as `room` does, so that no word is left alone on the last one.
static func even(font: Font, text: String, pixels: int, room: float) -> float:
	var tall: float = font.get_multiline_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, room, pixels).y
	var least: float = room * 0.45
	var most: float = room
	while most - least > 6.0:
		var middle: float = (least + most) / 2.0
		if font.get_multiline_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, middle, pixels).y <= tall:
			most = middle
		else:
			least = middle
	return minf(ceilf(most) + 4.0, room)


## The slab's shader for a control that draws its own white box (card): kept in step with its size.
static func _slab_on(control: Control, radius: float, lean: float, rim: Color, rim_width: float) -> ShaderMaterial:
	var look := ShaderMaterial.new()
	look.shader = HudSlab.SHADER
	look.set_shader_parameter(&"brush", HudSlab.BRUSH)
	look.set_shader_parameter(&"face_top", TOP)
	look.set_shader_parameter(&"face_low", LOW)
	look.set_shader_parameter(&"radius", radius)
	look.set_shader_parameter(&"lean", lean)
	look.set_shader_parameter(&"rim", rim)
	look.set_shader_parameter(&"rim_width", rim_width)
	look.set_shader_parameter(&"brush_size", 5.0)
	look.set_shader_parameter(&"rough", 0.45)
	look.set_shader_parameter(&"grain", 0.08)
	look.set_shader_parameter(&"shadow", 0.5)
	control.material = look
	var fit: Callable = func() -> void: look.set_shader_parameter(&"box", control.size)
	control.resized.connect(fit)
	fit.call()
	return look


## A panel as a painted card, a wash of `colour` over its top left. `room`: from its edge to what is in it (px).
static func card(panel: PanelContainer, colour: Color = PLAIN, rim: Color = RIM, room: float = 34.0) -> void:
	var white := StyleBoxFlat.new()
	white.bg_color = Color.WHITE
	white.anti_aliasing = false
	white.set_expand_margin_all(HudSlab.PAD)
	white.set_content_margin_all(room)
	white.content_margin_left = room + 14.0
	white.content_margin_right = room + 14.0
	panel.add_theme_stylebox_override("panel", white)
	var look: ShaderMaterial = _slab_on(panel, 28.0, 0.03, rim, 4.0)
	look.set_shader_parameter(&"wash", Color(colour, 0.55))
	look.set_shader_parameter(&"wash_reach", 0.10)
	panel.offset_transform_enabled = true
	panel.offset_transform_visual_only = true
	panel.offset_transform_pivot_ratio = Vector2(0.5, 0.5)
	panel.visibility_changed.connect(_pop.bind(panel))


## A card comes up a little as it is shown (gentle effects: it only fades in).
static func _pop(panel: Control) -> void:
	if not panel.is_visible_in_tree():
		return
	var still: bool = calm(panel)
	if panel.has_meta(&"pop") and (panel.get_meta(&"pop") as Tween) != null:
		(panel.get_meta(&"pop") as Tween).kill()
	var tween: Tween = panel.create_tween().set_parallel()
	panel.set_meta(&"pop", tween)
	panel.self_modulate.a = 1.0
	panel.modulate.a = 0.0
	tween.tween_property(panel, "modulate:a", 1.0, 0.14)
	if not still:
		panel.offset_transform_scale = Vector2.ONE * 0.94
		tween.tween_property(panel, "offset_transform_scale", Vector2.ONE, 0.24).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


## A button as a painted tile with slanted words, its own words and presses kept. `job` (PadLayout): the controller's
## button that presses it, drawn at its left while a controller is in use. inset: how much slimmer than the place to tap
## it is drawn, over and under.
static func button(b: Button, colour: Color = YES, job: String = "", inset: float = 0.0, pixels: int = 38) -> Button:
	var face := ButtonFace.new()
	face.colour = colour
	face.inset = inset
	var room := StyleBoxEmpty.new()
	room.content_margin_left = ButtonFace.ROOM
	room.content_margin_right = ButtonFace.ROOM
	face.room = room
	for state: String in ["normal", "hover", "pressed", "disabled", "focus", "hover_pressed"]:
		b.add_theme_stylebox_override(state, room)
	b.add_theme_font_override("font", HudArt.font("title"))
	b.add_theme_font_size_override("font_size", pixels)
	for state: String in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color", "font_hover_pressed_color"]:
		b.add_theme_color_override(state, HudArt.WORDS)
	b.add_theme_color_override("font_disabled_color", HudArt.GREY_WORDS)
	b.add_theme_color_override("font_outline_color", Color(HudArt.INK, 0.85))
	b.add_theme_constant_override("outline_size", 8)
	if not job.is_empty():
		face.glyph = PadGlyph.of_job(job, 46.0)
	b.add_child(face, false, Node.INTERNAL_MODE_FRONT)
	if face.glyph != null:
		b.add_child(face.glyph, false, Node.INTERNAL_MODE_FRONT)
	return b


## The painted face under a button's words: lighter under the mouse, gold round it under the highlight, grey when off.
class ButtonFace:
	extends HudSlab
	var colour: Color = TextLook.YES
	var inset: float = 0.0
	var glyph: PadGlyph
	## The words' place in the button, and its least gap from the button's ends.
	var room: StyleBoxEmpty
	const ROOM: float = 26.0
	const GAP: float = 14.0
	var _was: Array = []

	func _init() -> void:
		super()
		name = "Painted"
		show_behind_parent = true

	func _ready() -> void:
		super()
		offset_top = inset
		offset_bottom = -inset
		var b := get_parent() as Button
		b.draw.connect(_follow)
		b.resized.connect(_place_glyph)
		if glyph != null:
			GameInput.of(self).kind_changed.connect(func(_kind: String) -> void: _place_glyph())
			glyph.minimum_size_changed.connect(_place_glyph)
		_follow()
		_place_glyph()

	func _follow() -> void:
		var b := get_parent() as Button
		var now: Array = [b.disabled, b.get_draw_mode(), b.has_focus(true), colour, b.toggle_mode and b.button_pressed, b.text]
		if now == _was:
			return
		_was = now
		var on: bool = b.has_focus(true)
		if b.disabled:
			faces(HudArt.GREY_FACE.lightened(0.08), HudArt.GREY_FACE)
			paint(HudTile.GREY_PAINT, 0.3)
		else:
			faces(Color(colour.lightened(0.10), 0.98), Color(colour.darkened(0.34), 0.98))
			paint(Color(colour, 0.9), 1.2)
		var held: bool = b.get_draw_mode() == BaseButton.DRAW_PRESSED or b.get_draw_mode() == BaseButton.DRAW_HOVER_PRESSED
		set_part("lift", 0.22 if held else (0.12 if b.get_draw_mode() == BaseButton.DRAW_HOVER else 0.0))
		rim(HudTile.FOCUS if on else Color(TextLook.RIM, 0.4 if b.disabled else 0.9), 5.0 if on else 3.5)
		glow(Color(HudTile.FOCUS, 0.8) if on else Color.TRANSPARENT, 24.0)
		set_part("shadow", 0.5)
		_place_glyph()

	## The controller's button stands left of the words, the two together in the button's middle.
	func _place_glyph() -> void:
		if glyph == null or not is_inside_tree():
			return
		var b := get_parent() as Button
		glyph.visible = GameInput.of(self).last_kind == GameInput.CONTROLLER
		glyph.size = glyph.custom_minimum_size
		var left: float = ROOM + (glyph.size.x + GAP if glyph.visible else 0.0)
		if not is_equal_approx(room.content_margin_left, left):
			room.content_margin_left = left
		var wide: float = b.get_theme_font("font").get_string_size(b.text, HORIZONTAL_ALIGNMENT_LEFT, -1, b.get_theme_font_size("font_size")).x
		glyph.position = Vector2(left + (b.size.x - left - ROOM - wide) * 0.5 - glyph.size.x - GAP, (b.size.y - glyph.size.y) * 0.5)


## Another colour for a painted button.
static func recolour(b: Button, colour: Color) -> void:
	for child: Node in b.get_children(true):
		if child is ButtonFace and (child as ButtonFace).colour != colour:
			(child as ButtonFace).colour = colour
			b.queue_redraw()


## A dark painted stroke behind a label's words, as wide as they are. It fades with the label.
static func plate(label: Label, colour: Color = Color(LOW, 0.74), room: Vector2 = Vector2(38.0, 10.0)) -> WordsPlate:
	var under := WordsPlate.new()
	under.room = room
	under.faces(Color(colour.lightened(0.12), colour.a), colour)
	label.add_child(under, false, Node.INTERNAL_MODE_FRONT)
	return under


class WordsPlate:
	extends HudSlab
	var room: Vector2 = Vector2.ZERO
	var _was: Array = []

	func _init() -> void:
		super()
		name = "Plate"
		show_behind_parent = true
		set_anchors_preset(Control.PRESET_TOP_LEFT)
		set_part("shadow", 0.18)
		set_part("rim_width", 0.0)

	func _ready() -> void:
		super()
		(get_parent() as Label).draw.connect(_follow)
		_follow()

	func _follow() -> void:
		var label := get_parent() as Label
		var now: Array = [label.text, label.size, label.get_theme_font_size("font_size")]
		if now == _was:
			return
		_was = now
		visible = not label.text.is_empty()
		if not visible:
			return
		var pixels: int = label.get_theme_font_size("font_size")
		var needs: Vector2 = label.get_theme_font("font").get_multiline_string_size(label.text, HORIZONTAL_ALIGNMENT_LEFT, label.size.x, pixels)
		needs.x = minf(needs.x, label.size.x)
		var box: Vector2 = needs + room * 2.0
		var at := Vector2((label.size.x - box.x) * 0.5, -room.y)
		match label.vertical_alignment:
			VERTICAL_ALIGNMENT_CENTER:
				at.y = (label.size.y - box.y) * 0.5
			VERTICAL_ALIGNMENT_BOTTOM:
				at.y = label.size.y - box.y + room.y
		position = at
		size = box
