class_name TeamLook
extends RefCounted
## What the Team page and the name page are drawn with: their colours, words, icons, painted places and sounds.
## Paper and buttons come from the theme of the menu the pages stand in, so they always look like its other pages.

const PLACE: String = "res://assets/game/team/place_%s.webp"
const FRONT: String = "res://assets/game/team/front_%s.webp"
const PLACE_SHADER: String = "res://assets/game/team/place.gdshader"
const ICONS: String = "res://assets/game/team/icons/%s.svg"
const PAPER: Color = Color(1.0, 0.985, 0.93)
const INK: Color = Color(0.13, 0.15, 0.29)
const SOFT: Color = Color(0.33, 0.33, 0.45)
const NIGHT: Color = Color(0.05, 0.11, 0.23)
const SUN: Color = Color(1.0, 0.80, 0.22)
const GOOD: Color = Color(0.27, 0.71, 0.38)
const WARN: Color = Color(0.93, 0.62, 0.16)
const BAD: Color = Color(0.86, 0.34, 0.28)
const LEARN: Color = Color(0.30, 0.58, 0.93)
## A type's colour as a face for ink words: soft, so they read on it.
const TYPES: Dictionary[String, Color] = {
	"fire": Color(1.0, 0.76, 0.60), "water": Color(0.68, 0.87, 1.0), "nature": Color(0.77, 0.91, 0.62),
	"storm": Color(1.0, 0.89, 0.53), "cosmic": Color(0.85, 0.77, 0.99), "": Color(0.92, 0.87, 0.77),
}
## No words are smaller than this (at the 1366x1024 base).
const SMALLEST: int = 23
## But for a name or a move that would be cut otherwise (twelve Ws).
const TINIEST: int = 17
## What an act sounds like: [a GameAudio sound, its pitch].
const SOUNDS: Dictionary[String, Array] = {
	"look": ["text_blip", 1.2], "lift": ["dodge", 1.5], "swap": ["dodge", 1.2], "no": ["weak_hit", 1.3], "key": ["text_blip", 1.5],
	"rub": ["text_blip", 0.8], "named": ["beat_good", 1.1],
}


## The game's own font with a little more room between words: heavy small letters run into one line without it.
static var _words: Font


static func _find_words() -> bool:
	var ours: Theme = ThemeDB.get_project_theme()
	if ours == null or not ours.default_font is FontVariation:
		return false
	var wider := ours.default_font.duplicate() as FontVariation
	wider.spacing_space += 3
	_words = wider
	return true


static func icon(name: String) -> Texture2D:
	return load(ICONS % name) as Texture2D


## An icon as a picture `pixels` high.
static func picture(name: String, pixels: float) -> TextureRect:
	var t := TextureRect.new()
	t.name = "Icon"
	t.texture = icon(name)
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	t.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	t.custom_minimum_size = Vector2(pixels, pixels)
	t.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	t.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return t


## The icon for a move: its type, or what it does.
static func move_icon(move: GameTitans.Move) -> String:
	if move.kind == "guard" or move.kind == "heal":
		return move.kind
	return type_icon(move.type)


static func type_icon(type: String) -> String:
	return type if TYPES.has(type) and not type.is_empty() else "plain"


## Ink words for paper.
static func ink(node_name: String, text: String, pixels: int, colour: Color = INK) -> Label:
	var l := Label.new()
	l.name = node_name
	l.text = text
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if _words != null or _find_words():
		l.add_theme_font_override("font", _words)
	l.add_theme_font_size_override("font_size", pixels)
	l.add_theme_color_override("font_color", colour)
	l.add_theme_constant_override("outline_size", 0)
	l.add_theme_color_override("font_shadow_color", Color.TRANSPARENT)
	return l


## Cream words for the dark behind the pages.
static func light(node_name: String, text: String, pixels: int, colour: Color = PAPER) -> Label:
	var l: Label = ink(node_name, text, pixels, colour)
	l.add_theme_color_override("font_outline_color", Color(NIGHT, 0.8))
	l.add_theme_constant_override("outline_size", 9)
	return l


## A big name: round and plump, an edge in the letters' own colour.
static func plump(l: Label, colour: Color = INK) -> Label:
	l.add_theme_color_override("font_outline_color", colour)
	l.set_meta(&"plump", true)
	_thicken(l, l.get_theme_font_size("font_size"))
	return l


static func _thicken(l: Label, pixels: int) -> void:
	# Small letters would run into each other.
	l.add_theme_constant_override("outline_size", maxi(3, roundi(pixels * 0.11)) if pixels > 27 else 0)


## Brings a label's words down in size (from `pixels`, never under TINIEST) until they fit its width; the label has
## clip_text on, so they never push their neighbours away.
static func fit(l: Label, pixels: int) -> void:
	var words: Font = l.get_theme_font("font")
	var now: int = pixels
	while now > TINIEST and l.size.x > 1.0 and words.get_string_size(l.text, HORIZONTAL_ALIGNMENT_LEFT, -1, now).x + now * 0.12 > l.size.x:
		now -= 1
	if now != l.get_theme_font_size("font_size"):
		l.add_theme_font_size_override("font_size", now)
		if l.has_meta(&"plump"):
			_thicken(l, now)


## A flat round-cornered face; `edge` paints a border.
static func face(colour: Color, corner: int, edge: Color = Color.TRANSPARENT, wide: int = 0) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = colour
	s.set_corner_radius_all(corner)
	s.corner_detail = 10
	if wide > 0:
		s.border_color = edge
		s.set_border_width_all(wide)
	return s


## A small round label: a PanelContainer with a row "Row" holding an icon (when named) and "Words".
static func pill(node_name: String, text: String, colour: Color = INK, words: Color = PAPER, pixels: int = SMALLEST, icon_name: String = "") -> PanelContainer:
	var p := PanelContainer.new()
	p.name = node_name
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var s: StyleBoxFlat = face(colour, 20, PAPER, 3)
	s.content_margin_left = 13.0
	s.content_margin_right = 13.0
	s.content_margin_top = 2.0
	s.content_margin_bottom = 2.0
	p.add_theme_stylebox_override("panel", s)
	var row := HBoxContainer.new()
	row.name = "Row"
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_theme_constant_override("separation", 6)
	p.add_child(row)
	if not icon_name.is_empty():
		row.add_child(picture(icon_name, pixels * 1.15))
	row.add_child(ink("Words", text, pixels, words))
	return p


## A paper button with its icon right before its words, both in its middle.
static func button(node_name: String, text: String, icon_name: String, tall: float, pixels: int, on_press: Callable) -> Button:
	var b := Button.new()
	b.name = node_name
	b.custom_minimum_size = Vector2(0.0, tall)
	b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	b.pressed.connect(on_press)
	var row := HBoxContainer.new()
	row.name = "Row"
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 9)
	row.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	row.offset_bottom = -6.0
	b.add_child(row)
	row.add_child(picture(icon_name, pixels * 1.45))
	row.add_child(ink("Words", text, pixels))
	return b


static func say(of_pill: PanelContainer, text: String) -> void:
	(of_pill.get_node("Row/Words") as Label).text = text


## A painted place behind (front: before) a titan, in a round-cornered window. type "": its painting comes later
## (put_place).
static func place(type: String, front: bool, corner: float) -> TextureRect:
	var t := TextureRect.new()
	t.name = "Front" if front else "Place"
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	t.mouse_filter = Control.MOUSE_FILTER_IGNORE
	t.set_anchors_preset(Control.PRESET_FULL_RECT)
	var look := ShaderMaterial.new()
	look.shader = load(PLACE_SHADER) as Shader
	look.set_shader_parameter(&"radius", corner)
	t.material = look
	t.resized.connect(func() -> void: look.set_shader_parameter(&"size", t.size))
	if not type.is_empty():
		put_place(t, type, front)
	return t


## Changes the painting of a place().
static func put_place(t: TextureRect, type: String, front: bool = false) -> void:
	t.texture = load(place_path(type, front)) as Texture2D


## The painting behind (front: before) a titan of `type`; a type without one stands in nature's.
static func place_path(type: String, front: bool = false) -> String:
	return (FRONT if front else PLACE) % (type if ResourceLoader.exists(PLACE % type) else "nature")


## The files the team page opens with for these titans, the first one on its stage.
static func files(team: Array[Fighter]) -> Array[String]:
	var out: Array[String] = []
	if not team.is_empty():
		out.append(place_path(team[0].species.type, true))
	for f: Fighter in team:
		if not out.has(place_path(f.species.type)):
			out.append(place_path(f.species.type))
	return out


static func set_look(item: CanvasItem, what: StringName, value: Variant) -> void:
	(item.material as ShaderMaterial).set_shader_parameter(what, value)


## A health bar's colour: green, amber when low, red when nearly gone.
static func health_colour(share: float) -> Color:
	return GOOD if share > 0.5 else (WARN if share > 0.2 else BAD)


## Plays what `act` (SOUNDS) sounds like; silent outside the game's tree.
static func sound(node: Node, act: String) -> void:
	if node.is_inside_tree() and node.has_node("/root/Audio") and SOUNDS.has(act):
		GameAudio.of(node).sfx(str(SOUNDS[act][0]), float(SOUNDS[act][1]))


## Grows a control a little from its middle to `to` times its size; its last such move stops.
static func swell(control: Control, to: float, seconds: float = 0.14) -> void:
	if not control.is_inside_tree():
		return
	if control.has_meta(&"team_swell"):
		(control.get_meta(&"team_swell") as Tween).kill()
	control.pivot_offset = control.size / 2.0
	var tween: Tween = control.create_tween()
	control.set_meta(&"team_swell", tween)
	tween.tween_property(control, "scale", Vector2.ONE * to, seconds).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


## Springs into its place `after` seconds from now, from a little smaller: motion, never a see-through card. (Told
## every frame: a container laying its children out puts their size back.)
static func arrive(control: Control, after: float) -> void:
	var seconds: float = 0.26
	var tween: Tween = control.create_tween()
	control.set_meta(&"team_swell", tween)
	tween.tween_method(func(t: float) -> void:
		control.pivot_offset = control.size / 2.0
		control.scale = Vector2.ONE * (0.8 + 0.2 * float(Tween.interpolate_value(0.0, 1.0, maxf(t - after, 0.0), seconds, Tween.TRANS_BACK, Tween.EASE_OUT))),
		0.0, after + seconds, after + seconds)


## A burst of golden stars over `control`; they go by themselves.
static func sparkle(control: Control, amount: int = 24) -> void:
	if not control.is_inside_tree():
		return
	var burst := CPUParticles2D.new()
	burst.name = "Sparkles"
	burst.position = control.size / 2.0
	burst.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	burst.emission_rect_extents = control.size * 0.36
	burst.one_shot = true
	burst.amount = amount
	burst.lifetime = 0.9
	burst.explosiveness = 0.85
	burst.direction = Vector2.UP
	burst.spread = 60.0
	burst.initial_velocity_min = 60.0
	burst.initial_velocity_max = 200.0
	burst.gravity = Vector2(0.0, 140.0)
	burst.angular_velocity_min = -140.0
	burst.angular_velocity_max = 140.0
	burst.scale_amount_min = 0.12
	burst.scale_amount_max = 0.34
	burst.texture = icon("cosmic")
	burst.color = SUN.lightened(0.3)
	burst.z_index = 5
	burst.finished.connect(burst.queue_free)
	control.add_child(burst)
	burst.emitting = true
