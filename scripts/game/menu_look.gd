class_name MenuLook
extends RefCounted
## The pause menu's shared look (docs/menu-look.md): the colours, the theme every page gets
## (PauseMenu's frame carries it), paper cards, pills, words, motion and the sound each act makes.
## A new page uses these, MenuTile (a card with a picture), MenuIcon (a 3D model as a picture),
## MenuStage (the big turning model), MenuMeter (a health bar) and MenuHints, and looks like the rest.

# Colours: warm paper and ink on an evening blue, with the game's sun yellow for what is picked.
const PAPER: Color = Color(0.992, 0.957, 0.867)
const PAPER_BRIGHT: Color = Color(1.0, 0.985, 0.93)
const INK: Color = Color(0.13, 0.15, 0.29)
const INK_SOFT: Color = Color(0.33, 0.33, 0.45)
const NIGHT: Color = Color(0.05, 0.11, 0.23)
const SUN: Color = Color(1.0, 0.80, 0.22)
const GOOD: Color = Color(0.27, 0.71, 0.38)
const WARN: Color = Color(0.93, 0.62, 0.16)
const BAD: Color = Color(0.86, 0.34, 0.28)
const HEART: Color = Color(0.93, 0.36, 0.45)
## One colour for each page (its tile, its tab) and for each pocket of the bag.
const PAGE_COLOURS: Dictionary[String, Color] = {
	"Team": Color(0.95, 0.52, 0.33), "Bag": Color(0.95, 0.72, 0.28), "Map": Color(0.38, 0.72, 0.47),
	"Dex": Color(0.25, 0.68, 0.70), "Binder": Color(0.90, 0.45, 0.55), "Settings": Color(0.46, 0.58, 0.82),
	"MainMenu": Color(0.62, 0.55, 0.78),
}
const CATCHING: Color = Color(0.33, 0.62, 0.93)
const HEALING: Color = Color(0.40, 0.73, 0.45)
const BADGES: Color = Color(0.93, 0.70, 0.27)

# Sizes, at the 1366x1024 base size.
const CORNER: int = 24
const LIP: int = 8
const TITLE: int = 54
const NAME: int = 32
const TEXT: int = 27
const SMALL: int = 24
## No words are smaller than this.
const SMALLEST: int = 23

## What an act in the menu sounds like: [a GameAudio sound, its pitch]. The one place to change them.
const SOUNDS: Dictionary[String, Array] = {
	"open": ["dodge", 1.25], "close": ["dodge", 0.95], "move": ["text_blip", 1.2], "page": ["dodge", 1.6],
	"tap": ["text_blip", 0.8], "no": ["weak_hit", 1.3], "heal": ["heal", 1.0], "wake": ["heal", 1.2], "badge": ["beat_good", 1.0],
}

# Motion (seconds, and how much bigger a picked card gets).
const QUICK: float = 0.14
const CLOSE_TIME: float = 0.2
const ARRIVE_TIME: float = 0.24
const PICKED: float = 1.03
const PRESSED: float = 0.97

const PAPER_SHADER: String = "res://assets/game/menu/paper.gdshader"
const PAPERS: String = "res://assets/game/menu/painted/%s.png"
const SWASH: String = "res://assets/game/menu/painted/swash.png"
## How a sheet's picture is cut up (paint_menu_art.py: MARGIN and SIDE): its shadow, and its corner.
const SHEET_SHADOW: float = 16.0
const SHEET_CORNER: float = 32.0
## How thick the edge of round letters is, a share of their size.
const ROUND: float = 0.12

static var _theme: Theme
static var _font: Font
static var _round_font: Font
static var _papers: Dictionary[String, StyleBoxTexture] = {}


## The theme of every page in the pause menu. Buttons are paper with a lower edge they press down on;
## words are cream on the evening blue (InkLabel and friends: ink, for words on paper).
static func theme() -> Theme:
	if _theme != null:
		return _theme
	var t := Theme.new()
	t.default_font = font()
	t.default_font_size = GameTheme.FONT_SIZE
	t.set_stylebox("normal", "Button", paper())
	t.set_stylebox("hover", "Button", paper("bright"))
	# Yellow means picked: a button held down, and the chosen one of a few (the text speed).
	t.set_stylebox("pressed", "Button", paper("picked", true))
	t.set_stylebox("hover_pressed", "Button", paper("picked", true))
	t.set_stylebox("disabled", "Button", paper("off"))
	t.set_stylebox("focus", "Button", ring())
	for state: String in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color", "font_hover_pressed_color"]:
		t.set_color(state, "Button", INK)
	t.set_color("font_disabled_color", "Button", Color(INK, 0.55))
	t.set_constant("h_separation", "Button", 16)
	t.set_constant("icon_max_width", "Button", 0)
	t.set_type_variation("SunButton", "Button")
	t.set_stylebox("normal", "SunButton", paper("sun"))
	t.set_stylebox("hover", "SunButton", paper("sun_bright"))
	t.set_stylebox("pressed", "SunButton", paper("sun", true))
	t.set_color("font_color", "Label", PAPER_BRIGHT)
	# Strong, as the rest of the game has it: a page's own words may stand on paper too (the card binder's).
	# light() and the headings, which stand on the blue, are finer.
	t.set_color("font_outline_color", "Label", INK)
	t.set_constant("outline_size", "Label", 12)
	t.set_color("font_shadow_color", "Label", Color(NIGHT, 0.45))
	t.set_constant("shadow_offset_x", "Label", 0)
	t.set_constant("shadow_offset_y", "Label", 3)
	t.set_type_variation("HeadingLabel", "Label")
	t.set_font_size("font_size", "HeadingLabel", TITLE)
	# Big words are round and plump: an edge in their own colour, and a dark one round that.
	t.set_constant("outline_size", "HeadingLabel", roundi(TITLE * ROUND))
	t.set_font("font", "HeadingLabel", round_font())
	t.set_color("font_outline_color", "HeadingLabel", PAPER_BRIGHT)
	t.set_constant("shadow_outline_size", "HeadingLabel", 18)
	t.set_color("font_shadow_color", "HeadingLabel", Color(NIGHT, 0.62))
	t.set_type_variation("InkLabel", "Label")
	t.set_color("font_color", "InkLabel", INK)
	t.set_constant("outline_size", "InkLabel", 0)
	t.set_color("font_shadow_color", "InkLabel", Color.TRANSPARENT)
	t.set_stylebox("panel", "PanelContainer", paper())
	t.set_stylebox("normal", "LineEdit", _padded(paper("bright"), 12.0))
	t.set_stylebox("focus", "LineEdit", ring())
	t.set_color("font_color", "LineEdit", INK)
	t.set_color("font_placeholder_color", "LineEdit", Color(INK, 0.45))
	t.set_color("caret_color", "LineEdit", INK)
	for bar: String in ["VScrollBar", "HScrollBar"]:
		t.set_stylebox("scroll", bar, _rail(Color(PAPER, 0.12)))
		for state: String in ["grabber", "grabber_highlight", "grabber_pressed"]:
			t.set_stylebox(state, bar, _rail(Color(PAPER, 0.55 if state == "grabber" else 0.85)))
	_theme = t
	return t


static func font() -> Font:
	if _font == null:
		_font = GameTheme.font()
	return _font


## The same letters a little further apart, for words with an edge in their own colour (rounded()).
static func round_font() -> Font:
	if _round_font == null:
		var wide := (font() as FontVariation).duplicate() as FontVariation
		wide.spacing_glyph = 2
		_round_font = wide
	return _round_font


## A paper card or button face (PAPERS): a hand-cut sheet with a darker lower edge and a soft shadow, painted by
## scripts/game/paint_menu_art.py. down: the same sheet pressed.
static func paper(kind: String = "paper", down: bool = false) -> StyleBoxTexture:
	var key: String = kind + ("_down" if down else "")
	if not _papers.has(key):
		var s := StyleBoxTexture.new()
		s.texture = load(PAPERS % key) as Texture2D
		s.set_texture_margin_all(SHEET_SHADOW + SHEET_CORNER)
		s.set_expand_margin_all(SHEET_SHADOW)
		# The sides and the middle repeat, so the cut edge is never stretched.
		s.axis_stretch_horizontal = StyleBoxTexture.AXIS_STRETCH_MODE_TILE_FIT
		s.axis_stretch_vertical = StyleBoxTexture.AXIS_STRETCH_MODE_TILE_FIT
		s.set_content_margin_all(18.0)
		_papers[key] = s
	return _papers[key]


## A dark see-through plate, for words on the evening blue (the purse, the lines at the bottom).
static func plate(alpha: float = 0.5, corner: int = CORNER) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = Color(NIGHT, alpha)
	s.set_corner_radius_all(corner)
	s.set_content_margin_all(12.0)
	s.content_margin_left = 20.0
	s.content_margin_right = 20.0
	return s


## The highlight of a keyboard or controller: a sun-yellow ring that stands off the card and glows.
static func ring(corner: int = CORNER) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.draw_center = false
	s.border_color = SUN
	s.set_border_width_all(6)
	s.set_corner_radius_all(corner + 7)
	s.corner_detail = 12
	s.set_expand_margin_all(7.0)
	s.shadow_color = Color(1.0, 0.78, 0.25, 0.38)
	s.shadow_size = 9
	return s


static func _rail(colour: Color) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = colour
	s.set_corner_radius_all(6)
	s.set_content_margin_all(6.0)
	return s


static func _padded(s: StyleBox, all: float) -> StyleBox:
	var own: StyleBox = s.duplicate()
	own.set_content_margin_all(all)
	return own


## The brush grain for a node that draws a paper box; `tall` is about how high the node is.
static func painted(tall: float, strength: float = 0.035) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load(PAPER_SHADER) as Shader
	m.set_shader_parameter(&"tall", tall)
	m.set_shader_parameter(&"strength", strength)
	return m


## A paper card to put things on. Its words are ink (ink()).
static func card(node_name: String, tall: float = 300.0) -> PanelContainer:
	var p := PanelContainer.new()
	p.name = node_name
	p.add_theme_stylebox_override("panel", paper())
	p.material = painted(tall)
	return p


## Ink words for paper.
static func ink(node_name: String, text: String, font_size: int = TEXT, colour: Color = INK) -> Label:
	var l := Label.new()
	l.name = node_name
	l.text = text
	l.theme_type_variation = &"InkLabel"
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	l.add_theme_font_size_override("font_size", font_size)
	if colour != INK:
		l.add_theme_color_override("font_color", colour)
	return l


## Cream words for the evening blue.
static func light(node_name: String, text: String, font_size: int = TEXT, colour: Color = PAPER_BRIGHT) -> Label:
	var l := Label.new()
	l.name = node_name
	l.text = text
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	l.add_theme_font_size_override("font_size", font_size)
	l.add_theme_color_override("font_color", colour)
	l.add_theme_color_override("font_outline_color", Color(NIGHT, 0.55))
	l.add_theme_constant_override("outline_size", 6)
	return l


## Brings a label's words down in size (from `pixels`, never under SMALLEST) until they fit its width. The label
## has clip_text on, so its words never push its neighbours away.
static func fit(l: Label, pixels: int) -> void:
	var words: Font = l.get_theme_font("font")
	var now: int = pixels
	while now > SMALLEST and l.size.x > 1.0 and words.get_string_size(l.text, HORIZONTAL_ALIGNMENT_LEFT, -1, now).x > l.size.x:
		now -= 1
	if now != l.get_theme_font_size("font_size"):
		l.add_theme_font_size_override("font_size", now)


## Makes a name or a heading round and plump: its letters get an edge in their own colour (and on the blue a dark
## one round that). For the few big words; small ones stay as they are, which reads better.
static func rounded(l: Label) -> Label:
	var pixels: int = l.get_theme_font_size("font_size")
	var on_blue: bool = l.theme_type_variation != &"InkLabel"
	var own: Color = l.get_theme_color("font_color") if l.has_theme_color_override("font_color") else INK
	l.add_theme_color_override("font_outline_color", own)
	l.add_theme_constant_override("outline_size", maxi(3, roundi(pixels * ROUND)))
	l.add_theme_font_override("font", round_font())
	if on_blue:
		l.add_theme_color_override("font_shadow_color", Color(NIGHT, 0.6))
		l.add_theme_constant_override("shadow_outline_size", maxi(8, roundi(pixels * 0.42)))
	return l


## The same for a button's words (one that is never switched off).
static func rounded_button(b: Button) -> Button:
	b.add_theme_color_override("font_outline_color", INK)
	b.add_theme_constant_override("outline_size", 4)
	b.add_theme_font_override("font", round_font())
	return b


## A small rounded label (a count, a type, a level): the PanelContainer holds a Label named "Words".
static func pill(node_name: String, text: String, fill: Color = INK, words: Color = PAPER_BRIGHT, font_size: int = SMALL) -> PanelContainer:
	var p := PanelContainer.new()
	p.name = node_name
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var s := StyleBoxFlat.new()
	s.bg_color = fill
	s.set_corner_radius_all(18)
	s.content_margin_left = 14.0
	s.content_margin_right = 14.0
	s.content_margin_top = 2.0
	s.content_margin_bottom = 2.0
	p.add_theme_stylebox_override("panel", s)
	var l: Label = ink("Words", text, font_size, words)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	p.add_child(l)
	return p


## Changes a pill's words.
static func say(of_pill: PanelContainer, text: String) -> void:
	(of_pill.get_node("Words") as Label).text = text


## Changes a pill's colour.
static func dye(of_pill: PanelContainer, fill: Color) -> void:
	(of_pill.get_theme_stylebox("panel") as StyleBoxFlat).bg_color = fill


## A section's heading: the words on a dry brush stroke of the section's colour.
static func section(node_name: String, text: String, colour: Color) -> PanelContainer:
	var stroke := PanelContainer.new()
	stroke.name = node_name
	stroke.mouse_filter = Control.MOUSE_FILTER_IGNORE
	stroke.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	var paint := StyleBoxTexture.new()
	paint.texture = load(SWASH) as Texture2D
	paint.modulate_color = colour.darkened(0.12)
	paint.content_margin_left = 26.0
	paint.content_margin_right = 96.0
	paint.content_margin_top = 1.0
	paint.content_margin_bottom = 3.0
	paint.expand_margin_left = 8.0
	stroke.add_theme_stylebox_override("panel", paint)
	stroke.add_child(rounded(light("Words", text, 30)))
	return stroke


## A list that scrolls only when it must: while everything fits nothing is cut off (the highlight's ring and
## a grown card may stand out over the edge); when it scrolls it is cut, with room inside for the ring.
static func roomy_scroll(node_name: String, content: Control) -> ScrollContainer:
	var scroll := ScrollContainer.new()
	scroll.name = node_name
	scroll.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.follow_focus = true
	scroll.clip_contents = false
	# A finger may start its drag on a card (MenuTile lets it through); a small wobble is still a tap.
	scroll.scroll_deadzone = 16
	var margin := MarginContainer.new()
	margin.name = "Room"
	margin.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	margin.size_flags_vertical = Control.SIZE_EXPAND_FILL
	margin.add_child(content)
	scroll.add_child(margin)
	var bar: VScrollBar = scroll.get_v_scroll_bar()
	bar.visibility_changed.connect(func() -> void:
		scroll.clip_contents = bar.visible
		for side: String in ["left", "top", "right", "bottom"]:
			margin.add_theme_constant_override("margin_" + side, 20 if bar.visible else 0))
	return scroll


## Plays what `act` (SOUNDS) sounds like. Silent for a node outside the game's tree.
static func sound(node: Node, act: String) -> void:
	if not SOUNDS.has(act) or not node.is_inside_tree() or not node.has_node("/root/Audio"):
		return
	GameAudio.of(node).sfx(str(SOUNDS[act][0]), float(SOUNDS[act][1]))


## A health bar's colour: green, amber when low, red when nearly gone.
static func health_colour(share: float) -> Color:
	return GOOD if share > 0.5 else (WARN if share > 0.2 else BAD)


## Makes a control grow a little from its middle to `to` times its size.
static func swell(control: Control, to: float, seconds: float = QUICK) -> void:
	if not control.is_inside_tree():
		return
	if control.has_meta(&"swell"):
		var last: Tween = control.get_meta(&"swell") as Tween
		if last != null:
			last.kill()
	control.pivot_offset = control.size / 2.0
	var tween: Tween = control.create_tween()
	control.set_meta(&"swell", tween)
	tween.tween_property(control, "scale", Vector2.ONE * to, seconds).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


## `control` is not there, then springs into its place from `small` of its size, `after` seconds from now.
## then: what brings it to its full size (swell to 1 when left out).
static func spring_in(control: Control, after: float, small: float, then: Callable = Callable()) -> void:
	control.modulate.a = 0.0
	var tween: Tween = control.create_tween()
	tween.tween_interval(after)
	tween.tween_callback(func() -> void:
		control.modulate.a = 1.0
		control.pivot_offset = control.size / 2.0
		control.scale = Vector2.ONE * small
		if then.is_valid():
			then.call()
		else:
			swell(control, 1.0, ARRIVE_TIME))


## A short burst of golden sparkles over `control` (a titan healed, a badge looked at). They go by themselves.
## on_top false: behind whatever is drawn after `control` (a card's words). around: from its edges, so what is in
## its middle (a titan's face) stays in sight.
static func sparkle(control: Control, amount: int = 22, colour: Color = SUN, picture: Texture2D = null, bigger: float = 1.0,
		on_top: bool = true, around: bool = false) -> void:
	if not control.is_inside_tree():
		return
	var burst := CPUParticles2D.new()
	burst.name = "Sparkles"
	burst.position = control.size / 2.0
	burst.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	burst.emission_rect_extents = control.size * 0.3
	if around:
		var places := PackedVector2Array()
		for k: int in 14:
			var way := Vector2.from_angle(PI * k / 13.0 + PI) * Vector2(0.52, 0.40) + Vector2(0.0, 0.16)
			places.append(way * control.size)
		burst.emission_shape = CPUParticles2D.EMISSION_SHAPE_POINTS
		burst.emission_points = places
	burst.one_shot = true
	burst.emitting = true
	burst.amount = amount
	burst.lifetime = 0.9
	burst.explosiveness = 0.85
	burst.direction = Vector2.UP
	burst.spread = 60.0
	burst.initial_velocity_min = 60.0
	burst.initial_velocity_max = 190.0
	burst.gravity = Vector2(0.0, 120.0)
	burst.angular_velocity_min = -120.0
	burst.angular_velocity_max = 120.0
	burst.scale_amount_min = 0.35 * bigger
	burst.scale_amount_max = 0.9 * bigger
	burst.texture = picture if picture != null else _star()
	burst.color = colour
	var fade := Gradient.new()
	fade.set_color(0, Color.WHITE)
	fade.set_color(1, Color(1.0, 1.0, 1.0, 0.0))
	burst.color_ramp = fade
	burst.z_index = 5 if on_top else 0
	burst.finished.connect(burst.queue_free)
	control.add_child(burst)


## A small "?" in the lower right corner of a picture, `inside` pixels from its edges: not won yet.
static func question(inside: int) -> MarginContainer:
	var mark: PanelContainer = pill("Question", "?", INK, PAPER_BRIGHT, SMALLEST)
	mark.size_flags_horizontal = Control.SIZE_SHRINK_END
	mark.size_flags_vertical = Control.SIZE_SHRINK_END
	var corner := MarginContainer.new()
	corner.name = "QuestionCorner"
	corner.mouse_filter = Control.MOUSE_FILTER_IGNORE
	corner.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, inside)
	corner.add_child(mark)
	return corner


## Words that pop up at `at` (in `control`'s own space, their middle) and fade ("+24", a titan that got health back).
static func float_words(control: Control, text: String, at: Vector2, colour: Color = GOOD) -> void:
	if not control.is_inside_tree():
		return
	var l: Label = light("Float", text, 36, colour.lightened(0.45))
	l.add_theme_constant_override("outline_size", 14)
	l.add_theme_color_override("font_outline_color", INK)
	l.z_index = 6
	control.add_child(l)
	l.reset_size()
	l.position = at - l.size / 2.0
	l.pivot_offset = l.size / 2.0
	l.scale = Vector2.ONE * 0.5
	var tween: Tween = l.create_tween()
	tween.tween_property(l, "scale", Vector2.ONE, 0.2).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tween.tween_property(l, "position:y", l.position.y - 6.0, 1.2).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN)
	tween.parallel().tween_property(l, "modulate:a", 0.0, 0.4).set_delay(0.8)
	tween.tween_callback(l.queue_free)


## An item's model flies in an arc from a place on the screen to `target`, getting smaller, and is gone when it
## arrives (the berry given to a titan). It rides on `page`.
static func toss(page: Control, id: String, from: Vector2, target: Control, seconds: float) -> void:
	if not page.is_inside_tree() or not target.is_inside_tree():
		return
	var to_page: Transform2D = page.get_global_transform().affine_inverse()
	var start: Vector2 = to_page * from
	var end: Vector2 = to_page * (target.get_global_transform() * (target.size / 2.0))
	var top: Vector2 = (start + end) / 2.0 + Vector2(0.0, -190.0)
	var icon: MenuIcon = MenuIcon.make(id, 170, 0.0)
	# A page lays its children out side by side: this one goes its own way.
	icon.top_level = true
	icon.size = Vector2(170.0, 170.0)
	icon.pivot_offset = icon.size / 2.0
	icon.z_index = 8
	page.add_child(icon)
	var home: Transform2D = page.get_global_transform()
	var ride: Callable = func(t: float) -> void:
		icon.global_position = home * start.lerp(top, t).lerp(top.lerp(end, t), t) - icon.size / 2.0
		icon.scale = Vector2.ONE * lerpf(1.0, 0.42, t)
		icon.rotation = t * 1.1
	ride.call(0.0)
	var tween: Tween = icon.create_tween()
	tween.tween_method(ride, 0.0, 1.0, seconds).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN)
	tween.tween_callback(icon.queue_free)


static var _star_picture: Texture2D
static var _heart_picture: Texture2D
static var _heart_sticker: Texture2D


## A plump heart, drawn once.
static func heart() -> Texture2D:
	if _heart_picture == null:
		_heart_picture = _drawn(48, func(p: Vector2) -> float:
			var q := Vector2(absf(p.x) * 0.66, -p.y * 0.66 + 0.54)
			# Two round tops and a point (a heart's distance, near enough for a soft edge).
			if q.x + q.y > 1.0:
				return (q - Vector2(0.25, 0.75)).length() - sqrt(2.0) / 4.0
			var low: float = maxf(q.x + q.y, 0.0) / 2.0
			return minf((q - Vector2(0.0, 1.0)).length(), (q - Vector2(low, low)).length()) * signf(q.x - q.y))
	return _heart_picture


## The same as a sticker: red with a cream edge and a light on it, so it is seen on anything.
static func heart_sticker() -> Texture2D:
	if _heart_sticker == null:
		var red: Image = heart().get_image()
		red.resize(38, 38, Image.INTERPOLATE_LANCZOS)
		var image: Image = heart().get_image()
		for y: int in image.get_height():
			for x: int in image.get_width():
				var inside: float = red.get_pixel(clampi(x - 5, 0, 37), clampi(y - 5, 0, 37)).a if x >= 5 and y >= 5 and x < 43 and y < 43 else 0.0
				var light: float = clampf(1.6 - Vector2(x - 16, y - 15).length() / 4.5, 0.0, 1.0)
				image.set_pixel(x, y, Color(PAPER_BRIGHT.lerp(HEART.lerp(Color.WHITE, light * 0.8), inside), image.get_pixel(x, y).a))
		_heart_sticker = ImageTexture.create_from_image(image)
	return _heart_sticker


## A white picture of a shape: `far` gives how far outside it a point (-1 to 1) is.
static func _drawn(pixels: int, far: Callable) -> Texture2D:
	var image := Image.create(pixels, pixels, false, Image.FORMAT_RGBA8)
	for y: int in pixels:
		for x: int in pixels:
			var p: Vector2 = (Vector2(x + 0.5, y + 0.5) / pixels - Vector2(0.5, 0.5)) * 2.0
			image.set_pixel(x, y, Color(1.0, 1.0, 1.0, clampf(0.5 - float(far.call(p)) * pixels / 2.0, 0.0, 1.0)))
	return ImageTexture.create_from_image(image)


## A soft four-point sparkle, drawn once.
static func _star() -> Texture2D:
	if _star_picture != null:
		return _star_picture
	const SIZE: int = 32
	var image := Image.create(SIZE, SIZE, false, Image.FORMAT_RGBA8)
	for y: int in SIZE:
		for x: int in SIZE:
			var p := (Vector2(x + 0.5, y + 0.5) / SIZE - Vector2(0.5, 0.5)).abs() * 2.0
			var arms: float = sqrt(p.x) + sqrt(p.y)
			image.set_pixel(x, y, Color(1.0, 1.0, 1.0, clampf((1.0 - arms) * 6.0, 0.0, 1.0)))
	_star_picture = ImageTexture.create_from_image(image)
	return _star_picture
