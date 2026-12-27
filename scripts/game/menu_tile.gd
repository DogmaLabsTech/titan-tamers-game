class_name MenuTile
extends Button
## A paper card to press, with a picture in a small painted scene (MenuScene), a name, a line under it
## and, when asked for, a count in its corner and a health bar. The pause menu's pages, the bag's
## items and badges and the lists to pick from are all made of these. The one under the highlight, the
## mouse or `chosen` grows a little and its model moves.

## The highlight came to it. (Not the mouse: on its way to a button beside the cards it crosses others.)
signal looked_at

const EDGE: int = 12
## The most pixels a picked card gets wider.
const MOST_GROWN: float = 12.0

var scene: MenuScene
## The scene's place on the card.
var window: Control
var model: MenuIcon
var portrait: MenuPortrait
var pinned: MenuIcon
var name_label: Label
## The name's own size, before a long one is made to fit.
var _name_size: int = 0
var line_label: Label
var words: VBoxContainer
var name_row: HBoxContainer
var count_pill: PanelContainer
var level_pill: PanelContainer
var heart: TextureRect
## Titans in the window besides `portrait` (the first page's Team card has three): they hop when it is picked.
var friends: Array[MenuPortrait] = []
var meter: MenuMeter
var meter_row: HBoxContainer
## Shown as the one the page is about, without the highlight too (a finger or the mouse picked it).
var chosen: bool = false:
	set(value):
		chosen = value
		_dress()
var _hovered: bool = false
var _was_picked: bool = false
var _question: MarginContainer
var _sleep: Label


## `icon_id`: a MenuIcon model ("" for none: use show_titan). across: the picture on the left and the
## words beside it, else the picture on top. picture: how big the model is drawn.
static func make(node_name: String, icon_id: String, tint: Color, title: String, line: String = "",
		across: bool = true, picture: int = 120) -> MenuTile:
	var tile := MenuTile.new()
	tile.name = node_name
	tile._build(icon_id, tint, title, line, across, picture)
	return tile


func _build(icon_id: String, tint: Color, title: String, line: String, across: bool, picture: int) -> void:
	material = MenuLook.painted(180.0)
	# In a list a finger may start on a card and scroll.
	mouse_filter = Control.MOUSE_FILTER_PASS
	var margin := MarginContainer.new()
	margin.name = "Inside"
	margin.set_anchors_preset(Control.PRESET_FULL_RECT)
	margin.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for side: String in ["left", "top", "right"]:
		margin.add_theme_constant_override("margin_" + side, EDGE)
	margin.add_theme_constant_override("margin_bottom", EDGE + MenuLook.LIP)
	add_child(margin)
	var box: BoxContainer = HBoxContainer.new() if across else VBoxContainer.new()
	box.name = "Box"
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	box.add_theme_constant_override("separation", 18 if across else 4)
	margin.add_child(box)
	window = Control.new()
	window.name = "Window"
	window.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if across:
		window.custom_minimum_size = Vector2(picture * 1.12, 0.0)
	else:
		window.size_flags_vertical = Control.SIZE_EXPAND_FILL
	box.add_child(window)
	scene = MenuScene.make(tint, 0.66, 16.0, false, float(absi(hash(name)) % 17))
	scene.set_anchors_preset(Control.PRESET_FULL_RECT)
	window.add_child(scene)
	if not icon_id.is_empty() and MenuIcon.has_model(icon_id):
		model = MenuIcon.make(icon_id, picture)
		model.custom_minimum_size = Vector2.ZERO
		model.set_anchors_preset(Control.PRESET_FULL_RECT)
		window.add_child(model)
		scene.painted.connect(func() -> void: model.stand_in_grass(scene.kind == MenuScene.Kind.MEADOW))
		model.stand_in_grass(true)
	words = VBoxContainer.new()
	words.name = "Words"
	words.mouse_filter = Control.MOUSE_FILTER_IGNORE
	words.add_theme_constant_override("separation", 0)
	if across:
		words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		words.alignment = BoxContainer.ALIGNMENT_CENTER
	box.add_child(words)
	name_label = MenuLook.ink("Name", title, MenuLook.NAME if across else 28)
	line_label = MenuLook.ink("Line", line, MenuLook.SMALL, MenuLook.INK_SOFT)
	name_row = HBoxContainer.new()
	name_row.name = "NameRow"
	name_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	name_row.add_theme_constant_override("separation", 8)
	words.add_child(name_row)
	name_row.add_child(name_label)
	name_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	words.add_child(line_label)
	for l: Label in [name_label, line_label]:
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT if across else HORIZONTAL_ALIGNMENT_CENTER
	name_label.clip_text = true
	name_label.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	line_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART if across else TextServer.AUTOWRAP_OFF
	line_label.visible = not line.is_empty()
	name_label.resized.connect(_fit_name)
	focus_entered.connect(_on_focus)
	# After the event is through: a finger's touch comes with a made-up mouse first, which is no hovering.
	mouse_entered.connect(_on_mouse_entered, CONNECT_DEFERRED)
	mouse_exited.connect(func() -> void:
		_hovered = false
		_dress())
	focus_exited.connect(_dress)
	button_down.connect(func() -> void: MenuLook.swell(self, MenuLook.PRESSED, 0.07))
	button_up.connect(_dress)
	visibility_changed.connect(_dress)


## The name, as big as `pixels` or a little smaller when it is long.
func show_name(title: String, pixels: int = 0) -> void:
	name_label.text = title
	if pixels > 0:
		_name_size = pixels
	_fit_name()


func _fit_name() -> void:
	if _name_size == 0:
		_name_size = name_label.get_theme_font_size("font_size")
	MenuLook.fit(name_label, _name_size)


## The words under the name ("" hides them).
func say(line: String) -> void:
	line_label.text = line
	line_label.visible = not line.is_empty()


## For a card in a list: how tall it is. grows: its picture, its words and its bar get bigger with it.
func set_tall(tall: float, grows: bool = false) -> void:
	custom_minimum_size.y = tall
	window.custom_minimum_size.x = (tall if grows else minf(tall, 136.0)) * 0.9
	var big: float = clampf(inverse_lerp(128.0, 200.0, tall), 0.0, 1.0) if grows else 0.0
	_name_size = roundi(lerpf(28.0, 42.0, big))
	name_label.add_theme_font_size_override("font_size", _name_size)
	line_label.add_theme_font_size_override("font_size", roundi(lerpf(23.0, 31.0, big)))
	words.add_theme_constant_override("separation", roundi(lerpf(0.0, 8.0, big)))
	if meter != null:
		meter.custom_minimum_size.y = lerpf(18.0, 28.0, big)
	_fit_name()


## Lets the model stand out over the top of its window by `pixels`, and fill more of it.
func stand_out(pixels: float) -> void:
	if model != null:
		model.fill_more(0.92)
		model.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		model.offset_top = -pixels


## A page's own sign as a pin on the card's upper left corner, when its picture shows something else (the Team
## card: its titans stand there, its tab has the paw).
func pin(icon_id: String) -> void:
	var plate := Panel.new()
	plate.name = "Pin"
	plate.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var round_one := StyleBoxFlat.new()
	round_one.bg_color = MenuLook.INK
	round_one.border_color = MenuLook.PAPER_BRIGHT
	round_one.set_border_width_all(4)
	round_one.set_corner_radius_all(30)
	round_one.anti_aliasing_size = 1.2
	plate.add_theme_stylebox_override("panel", round_one)
	plate.position = Vector2(-10.0, -12.0)
	plate.size = Vector2(60.0, 60.0)
	add_child(plate)
	pinned = MenuIcon.make(icon_id, 46, 0.0)
	pinned.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 7)
	plate.add_child(pinned)


## The card springs into its place, `after` seconds from now (a page opening deals its cards out): motion, no fade.
func arrive(after: float) -> void:
	MenuLook.spring_in(self, after, 0.72, _dress.bind(MenuLook.ARRIVE_TIME))


## A titan's head and shoulders in the window, instead of a model.
func show_titan(species: GameTitans.Titan) -> void:
	if portrait != null:
		if portrait.species == species:
			return
		portrait.queue_free()
	portrait = MenuPortrait.make(species)
	portrait.set_anchors_preset(Control.PRESET_FULL_RECT)
	scene.add_sibling(portrait)


## A small round label on the card's upper right corner, standing out over its edge.
func _sticker(node_name: String, pixels: int) -> PanelContainer:
	var made: PanelContainer = MenuLook.pill(node_name, "", MenuLook.INK, MenuLook.PAPER_BRIGHT, pixels)
	made.size_flags_horizontal = Control.SIZE_SHRINK_END
	made.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	var edge := made.get_theme_stylebox("panel") as StyleBoxFlat
	edge.border_color = MenuLook.PAPER_BRIGHT
	edge.set_border_width_all(3)
	var corner := MarginContainer.new()
	corner.name = node_name + "Corner"
	corner.mouse_filter = Control.MOUSE_FILTER_IGNORE
	corner.set_anchors_preset(Control.PRESET_FULL_RECT)
	corner.offset_top = -13.0
	corner.offset_right = 9.0
	corner.add_child(made)
	add_child(corner)
	return made


## Its level on the card's corner ("Lv 6"), so a long name has the whole row.
func show_level(level: int) -> void:
	if level_pill == null:
		level_pill = _sticker("Level", 23)
	MenuLook.say(level_pill, "Lv %d" % level)


## Worn out: the titan is dimmer and says "Zzz".
func show_asleep(on: bool) -> void:
	if portrait != null:
		portrait.sleep(on)
	if on and _sleep == null:
		_sleep = MenuLook.rounded(MenuLook.light("Sleep", "Zzz", 27, Color(0.80, 0.90, 1.0)))
		_sleep.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT, Control.PRESET_MODE_MINSIZE, 3)
		_sleep.grow_horizontal = Control.GROW_DIRECTION_BEGIN
		_sleep.rotation = -0.16
		scene.get_parent().add_child(_sleep)
	if _sleep != null:
		_sleep.visible = on


## A heart after the health bar: this titan's health is full. Without one its room stays, see-through, so the bar
## keeps its length when the heart comes.
func show_heart(on: bool) -> void:
	if meter_row == null:
		return
	if heart == null:
		heart = TextureRect.new()
		heart.name = "Heart"
		heart.texture = MenuLook.heart()
		heart.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		heart.custom_minimum_size = Vector2(26.0, 26.0)
		heart.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		heart.mouse_filter = Control.MOUSE_FILTER_IGNORE
		meter_row.add_child(heart)
	heart.modulate = MenuLook.HEART if on else Color(MenuLook.HEART, 0.0)
	heart.visible = meter.visible  # A worn-out titan has no bar: its line has the room.


## A count on the card's upper right corner, clear of its picture; the picture goes pale when there are none.
func show_count(count: int) -> void:
	if count_pill == null:
		count_pill = _sticker("Count", 28)
	MenuLook.say(count_pill, "x%d" % count)
	MenuLook.dye(count_pill, MenuLook.INK if count > 0 else Color(MenuLook.INK_SOFT, 0.8))
	_pale(count <= 0)
	if model != null:
		model.drain(count <= 0)


## Not won yet: it is carved in stone, with a small "?" in the corner of its picture.
func lock(on: bool, tint: Color = Color.WHITE) -> void:
	_pale(on)
	if model != null:
		model.lock(on, tint)
	if on and _question == null:
		_question = MenuLook.question(5)
		window.add_child(_question)
	if _question != null:
		_question.visible = on


## A washed-out scene and softer words: none left, or not won yet.
func _pale(on: bool) -> void:
	scene.grey(on)
	name_label.add_theme_color_override("font_color", MenuLook.INK_SOFT if on else MenuLook.INK)


## A health bar under the name (none for a worn-out titan: its line says so).
func show_meter(now: float, after: float = 0.0) -> void:
	if meter == null:
		meter = MenuMeter.make("Health", 18.0)
		meter.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		meter_row = HBoxContainer.new()
		meter_row.name = "HealthRow"
		meter_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
		meter_row.add_theme_constant_override("separation", 8)
		words.add_child(meter_row)
		words.move_child(meter_row, 1)
		meter_row.add_child(meter)
	meter.visible = now > 0.0 or after > 0.0
	meter.show_share(now, after)


func _on_mouse_entered() -> void:
	if not is_inside_tree() or not is_hovered() or GameInput.of(self).last_kind == GameInput.TOUCH:
		return
	_hovered = true
	_dress()


## The highlight came. A press by finger or mouse gives a button the focus too, and that is no looking: a touch
## comes as a made-up mouse press first, so who it was is known only once the event is through.
func _on_focus() -> void:
	_dress()
	_look.call_deferred()


func _look() -> void:
	if is_inside_tree() and has_focus() and GameInput.of(self).wants_highlight():
		looked_at.emit()
		MenuLook.sound(self, "move")


## Its size and motion for how it stands: picked (highlight, mouse, chosen) or not.
func _dress(seconds: float = MenuLook.QUICK) -> void:
	var picked: bool = is_visible_in_tree() and (has_focus() or _hovered or chosen)
	if chosen and not has_focus():
		add_theme_stylebox_override("normal", MenuLook.paper("chosen"))
		add_theme_stylebox_override("hover", MenuLook.paper("chosen"))
	else:
		remove_theme_stylebox_override("normal")
		remove_theme_stylebox_override("hover")
	z_index = 1 if picked else 0
	if is_visible_in_tree():
		# A card as wide as the page grows by no more than its neighbours leave free.
		MenuLook.swell(self, minf(MenuLook.PICKED, 1.0 + MOST_GROWN / maxf(size.x, 1.0)) if picked else 1.0, seconds)
	# A model behind the titans is not seen, so it is not drawn either.
	if model != null:
		model.lively(picked and model.visible)
	if picked and not _was_picked:
		_hop()
	_was_picked = picked


## The model or the titans jump (it was used, it got something).
func jump() -> void:
	if model != null and model.visible:
		model.pop()
	_hop()


func _hop() -> void:
	for i: int in friends.size():
		friends[i].hop(0.07 * i)
	if portrait != null:
		portrait.hop()
