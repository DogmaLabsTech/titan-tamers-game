class_name DexCard
extends Button
## A titan's place on a page of the Titan-dex. Caught: a photo of it in its home, on a paper card, with its type's stamp,
## its number and its name. Not caught: an empty place in pencil with its shape in ink and "???", and nothing else.
## The one under the highlight or the mouse grows a little and its titan hops.
## The picture is only made when somebody looks: wake().

const EDGE: float = 11.0

var species: GameTitans.Titan
var caught: bool = false
## The titan the page is about (in the evolution line).
var chosen: bool = false
var photo: DexPhoto
var picture: TextureRect
var _window: Control
var _name: Label
var _name_size: int = 28
var _stamp: Panel
var _hovered: bool = false
var _was_picked: bool = false


## number: its place in the dex (0: none shown). name_size: its name's, smaller when the name is long.
static func make(of: GameTitans.Titan, is_caught: bool, room: Vector2, number: int = 0, name_size: int = 28, is_chosen: bool = false) -> DexCard:
	var card := DexCard.new()
	card.species = of
	card.caught = is_caught
	card.chosen = is_chosen
	card.set_meta("titan", of.id)
	card.focus_mode = Control.FOCUS_ALL
	card._build(room, number, name_size)
	return card


func _build(room: Vector2, number: int, name_size: int) -> void:
	if caught:
		var kind: String = "chosen" if chosen else "paper"
		add_theme_stylebox_override("normal", MenuLook.paper(kind))
		add_theme_stylebox_override("hover", MenuLook.paper("chosen" if chosen else "bright"))
		add_theme_stylebox_override("pressed", MenuLook.paper(kind, true))
	else:
		for state: String in ["normal", "hover", "pressed"]:
			add_theme_stylebox_override(state, StyleBoxEmpty.new())
	var small: bool = room.x < 210.0
	var line: float = name_size * 1.32
	_window = Control.new()
	_window.name = "Window"
	_window.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_window.set_anchors_preset(Control.PRESET_FULL_RECT)
	_window.offset_left = EDGE
	_window.offset_top = EDGE
	_window.offset_right = -EDGE
	_window.offset_bottom = -(line + (12.0 if small else 20.0))
	add_child(_window)
	if caught:
		var home: DexHome = DexHome.make(0.62, 0.90, 14.0, false, absi(hash(species.id)) % 17)
		home.set_anchors_preset(Control.PRESET_FULL_RECT)
		home.show_type(species.type)
		_window.add_child(home)
	var label: Label = MenuLook.ink("Name", species.name if caught else DexDetail.UNKNOWN, name_size, MenuLook.INK if caught else DexLook.PENCIL)
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	label.offset_left = EDGE
	label.offset_right = -EDGE
	label.offset_top = -(line + (11.0 if small else 17.0))
	label.offset_bottom = -(11.0 if small else 17.0)
	add_child(label)
	_name = label
	_name_size = name_size
	if number > 0:
		var tag: Label = MenuLook.ink("Number", "%d" % number, 23, MenuLook.PAPER_BRIGHT if caught else DexLook.PENCIL)
		# (An outline, so it reads over the picture: ink on a photo, paper on a shape.)
		tag.add_theme_color_override("font_outline_color", MenuLook.INK if caught else MenuLook.PAPER)
		tag.add_theme_constant_override("outline_size", 9)
		tag.position = Vector2(EDGE + 9.0, EDGE + 4.0)
		add_child(tag)
	if caught and not small:
		var stamp: Panel = DexLook.stamp(species.type)
		add_child(stamp)
		_stamp = stamp
	take_room(room)


## Another size (the page got wider or narrower): what does not stretch with the card by itself.
func take_room(room: Vector2) -> void:
	custom_minimum_size = room
	if caught:
		material = MenuLook.painted(room.y)
	_name.add_theme_font_size_override("font_size", DexBook.fitting_font_size(_name.text, room.x - EDGE * 2.0 - 2.0, _name_size, 17))
	if _stamp != null:
		_stamp.position = Vector2(room.x - 40.0, -7.0)


func _ready() -> void:
	focus_entered.connect(_on_focus)
	focus_exited.connect(_dress)
	# After the event is through: a finger's touch comes with a made-up mouse first, which is no hovering.
	mouse_entered.connect(_on_mouse_entered, CONNECT_DEFERRED)
	mouse_exited.connect(func() -> void:
		_hovered = false
		_dress())
	button_down.connect(func() -> void: MenuLook.swell(self, MenuLook.PRESSED, 0.07))
	button_up.connect(_dress)


## Makes its picture, once.
func wake() -> void:
	if picture != null:
		return
	if caught:
		photo = DexPhoto.make(species)
		picture = photo
	else:
		picture = TextureRect.new()
		picture.name = "Shape"
		picture.texture = DexLook.outline_of(species)
		picture.self_modulate = DexDetail.SILHOUETTE
		picture.material = DexLook.shape_look()
		picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		picture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		picture.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
	picture.set_anchors_preset(Control.PRESET_FULL_RECT)
	if not caught:
		picture.offset_left = 9.0
		picture.offset_top = 20.0
		picture.offset_right = -9.0
	_window.add_child(picture)


func _draw() -> void:
	if caught:
		return
	# An empty place in the book: a little darker paper, and pencil dashes round it.
	var rect := Rect2(Vector2(4.0, 4.0), size - Vector2(8.0, 12.0))
	var fill := StyleBoxFlat.new()
	fill.bg_color = Color(DexLook.PENCIL, 0.11 if not _was_picked else 0.05)
	fill.set_corner_radius_all(18)
	draw_style_box(fill, rect)
	DexLook.dashes(self, rect.grow(-2.0), 18.0, Color(MenuLook.SUN.darkened(0.15), 1.0) if chosen else Color(DexLook.PENCIL, 0.48), 5.0 if chosen else 2.6)


func _on_mouse_entered() -> void:
	if not is_inside_tree() or not is_hovered() or GameInput.of(self).last_kind == GameInput.TOUCH:
		return
	_hovered = true
	_dress()


func _on_focus() -> void:
	_dress()
	_tick.call_deferred()


func _tick() -> void:
	if is_inside_tree() and has_focus() and GameInput.of(self).wants_highlight():
		MenuLook.sound(self, "move")


func _dress(seconds: float = MenuLook.QUICK) -> void:
	var picked: bool = is_visible_in_tree() and (has_focus() or _hovered)
	z_index = 1 if picked else 0
	if is_visible_in_tree():
		MenuLook.swell(self, MenuLook.PICKED if picked else 1.0, seconds)
	if picked and not _was_picked and photo != null:
		photo.hop()
	if picked != _was_picked:
		_was_picked = picked
		queue_redraw()


## The grid laid its cards out again, which takes a picked card's growth away.
func regrow() -> void:
	if has_focus() or _hovered:
		_dress(0.0)


## It springs into its place, `after` seconds from now.
func arrive(after: float) -> void:
	MenuLook.spring_in(self, after, 0.78, _dress.bind(MenuLook.ARRIVE_TIME))
