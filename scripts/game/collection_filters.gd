class_name CollectionFilters
extends HBoxContainer
## The row of choices in the Titan-dex and the card binder. One stays yellow while the highlight moves.

signal picked(key: String)

var active: Button
var _group := ButtonGroup.new()


static func make(more: PackedStringArray) -> CollectionFilters:
	var row := CollectionFilters.new()
	row.name = "Filters"
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 10)
	row.active = row._chip("all")
	row.active.button_pressed = true
	for type: String in GameTheme.TYPE_COLORS:
		row._chip(type)
	for key: String in more:
		row._chip(key)
	return row


func _chip(key: String) -> Button:
	var b := Button.new()
	b.name = key
	b.text = key.capitalize() if key != "not_yet" else "Not yet"
	b.custom_minimum_size = Vector2(68.0, 56.0)
	b.toggle_mode = true
	b.button_group = _group
	b.add_theme_font_size_override("font_size", 23)
	var paper: Color = MenuLook.PAPER
	if GameTheme.TYPE_COLORS.has(key):
		paper = TeamLook.TYPES[key]
		b.icon = HudArt.icon(HudArt.type_icon(key))
		b.add_theme_constant_override("icon_max_width", 32)
		b.add_theme_constant_override("h_separation", 5)
	b.add_theme_stylebox_override("normal", _face(paper))
	b.add_theme_stylebox_override("hover", _face(paper.lightened(0.3)))
	b.add_theme_stylebox_override("pressed", _face(MenuLook.SUN))
	b.add_theme_stylebox_override("hover_pressed", _face(MenuLook.SUN))
	var ring: StyleBoxFlat = MenuLook.ring(20)
	ring.set_expand_margin_all(6.0)
	ring.set_border_width_all(4)
	b.add_theme_stylebox_override("focus", ring)
	b.toggled.connect(_on_toggled.bind(b))
	add_child(b)
	return b


func _on_toggled(on: bool, button: Button) -> void:
	if on:
		active = button
		picked.emit(active.name)


func reset() -> void:
	(get_child(0) as Button).button_pressed = true


static func _face(colour: Color) -> StyleBoxFlat:
	var face := StyleBoxFlat.new()
	face.bg_color = colour
	face.set_corner_radius_all(22)
	face.corner_detail = 6
	face.border_color = colour.darkened(0.24)
	face.border_width_bottom = 5
	face.content_margin_left = 9.0
	face.content_margin_right = 9.0
	return face


## A row with a way back even when no cards match.
func link(above: Control, below: Control) -> void:
	for i: int in get_child_count():
		var b := get_child(i) as Button
		b.focus_neighbor_left = b.get_path_to(get_child(maxi(0, i - 1)))
		b.focus_neighbor_right = b.get_path_to(get_child(mini(get_child_count() - 1, i + 1)))
		b.focus_neighbor_top = b.get_path_to(above if above != null else b)
		b.focus_neighbor_bottom = b.get_path_to(below if below != null else b)
