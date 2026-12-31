class_name PadBoard
extends MarginContainer
## The controller in use drawn in the middle (PadPicture), and round it a label for each of its buttons with what it does
## now, a line from each label to its button. It follows the controller, the player's changes and the place asked for
## (PadLayout.PLACES). With `can_pick` the labels are buttons themselves: `picked` says which one was pressed.

signal picked(button: String)

## The labels down each side, from the top: as the buttons lie on each controller, so that few lines cross.
const SIDES: Dictionary[String, Array] = {
	PadLayout.XBOX: [["lt", "lb", "view", "left_stick", "ls", "up", "left", "down", "right"], ["rt", "rb", "menu", "y", "b", "a", "x", "right_stick", "rs"]],
	PadLayout.PLAYSTATION: [["lt", "lb", "view", "up", "left", "down", "right", "left_stick", "ls"], ["rt", "rb", "menu", "y", "b", "a", "x", "right_stick", "rs"]],
}
const LABEL_WIDE: float = 336.0
const LABEL_TALL: float = 48.0
const WORDS_SIZE: int = 24
const CHANGED: Color = MenuLook.SUN


## One label: the button's picture and what it does.
class Tag:
	extends Button
	var id: String = ""
	var words: Label
	var changed: bool = false

	func show_job(place: String) -> void:
		if PadLayout.STICKS.has(id):
			words.text = str(PadLayout.STICKS[id][place])
			return
		words.text = PadLayout.does(id, place)
		changed = PadLayout.job_of(id) != id
		words.add_theme_color_override("font_color", PadBoard.CHANGED if changed else MenuLook.PAPER_BRIGHT)


var place: String = PadLayout.TOWN
var can_pick: bool = false
var picture: PadPicture
var tags: Dictionary[String, Tag] = {}
## Over and under the drawing: room for what a page puts there.
var above: VBoxContainer
var below: VBoxContainer
var _sides: Array[VBoxContainer] = []
var _touch_place: CenterContainer
var _lines: Control
var _family: String = ""


static func make(for_place: String, picks: bool) -> PadBoard:
	var board := PadBoard.new()
	board.name = "Board"
	board.place = for_place
	board.can_pick = picks
	board._build()
	return board


func _build() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	var row := HBoxContainer.new()
	row.name = "Row"
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_theme_constant_override("separation", 26)
	add_child(row)
	for side: int in 2:
		var column := VBoxContainer.new()
		column.name = "Left" if side == 0 else "Right"
		column.mouse_filter = Control.MOUSE_FILTER_IGNORE
		column.alignment = BoxContainer.ALIGNMENT_CENTER
		column.add_theme_constant_override("separation", 8)
		_sides.append(column)
	var middle := VBoxContainer.new()
	middle.name = "Middle"
	middle.mouse_filter = Control.MOUSE_FILTER_IGNORE
	middle.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	middle.add_theme_constant_override("separation", 10)
	row.add_child(_sides[0])
	row.add_child(middle)
	row.add_child(_sides[1])
	above = VBoxContainer.new()
	above.name = "Above"
	above.mouse_filter = Control.MOUSE_FILTER_IGNORE
	middle.add_child(above)
	_touch_place = CenterContainer.new()
	_touch_place.name = "Touchpad"
	_touch_place.mouse_filter = Control.MOUSE_FILTER_IGNORE
	middle.add_child(_touch_place)
	picture = PadPicture.new()
	picture.size_flags_vertical = Control.SIZE_EXPAND_FILL
	picture.custom_minimum_size = Vector2(420.0, 300.0)
	middle.add_child(picture)
	below = VBoxContainer.new()
	below.name = "Below"
	below.mouse_filter = Control.MOUSE_FILTER_IGNORE
	below.alignment = BoxContainer.ALIGNMENT_CENTER
	middle.add_child(below)
	_lines = Control.new()
	_lines.name = "Lines"
	_lines.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_lines.draw.connect(_draw_lines)
	add_child(_lines)
	picture.resized.connect(_lines.queue_redraw)


func _ready() -> void:
	GameInput.of(self).buttons_changed.connect(refresh)
	refresh()


func show_place(which: String) -> void:
	place = which
	refresh()


func refresh() -> void:
	if not is_inside_tree():
		return
	if _family != PadLayout.family():
		_family = PadLayout.family()
		_make_tags()
	for id: String in tags:
		tags[id].show_job(place)
		MenuLook.fit(tags[id].words, WORDS_SIZE)
	picture.queue_redraw()
	_lines.queue_redraw()


func _make_tags() -> void:
	var had: String = ""
	for id: String in tags:
		if tags[id].has_focus():
			had = id
		tags[id].get_parent().remove_child(tags[id])
		tags[id].queue_free()
	tags.clear()
	for side: int in 2:
		for id: String in SIDES[_family][side]:
			_sides[side].add_child(_tag(id, side == 0))
	if _family == PadLayout.PLAYSTATION:
		_touch_place.add_child(_tag(PadLayout.TOUCH, false))
	_touch_place.visible = _family == PadLayout.PLAYSTATION
	_link()
	if not had.is_empty():
		ScreenKit.focus_soon(tags.get(had, tags["a"]))


## `outside`: its picture stands at its right end, next to the drawing.
func _tag(id: String, outside: bool) -> Tag:
	var tag := Tag.new()
	tag.id = id
	tag.name = id.to_pascal_case()
	tag.custom_minimum_size = Vector2(LABEL_WIDE, LABEL_TALL)
	tag.focus_mode = Control.FOCUS_ALL if can_pick and PadLayout.CODES.has(id) else Control.FOCUS_NONE
	if not can_pick or not PadLayout.CODES.has(id):
		tag.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var rest: StyleBoxFlat = MenuLook.plate(0.5 if PadLayout.CODES.has(id) else 0.28, 16)
	for state: String in ["normal", "pressed", "disabled", "hover_pressed"]:
		tag.add_theme_stylebox_override(state, rest)
	tag.add_theme_stylebox_override("hover", MenuLook.plate(0.8, 16))
	var row := HBoxContainer.new()
	row.name = "Row"
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_theme_constant_override("separation", 12)
	row.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	row.offset_left = 12.0
	row.offset_right = -12.0
	tag.add_child(row)
	var glyph: PadGlyph = PadGlyph.of_button(id, 38.0)
	var room := CenterContainer.new()
	room.name = "Button"
	room.mouse_filter = Control.MOUSE_FILTER_IGNORE
	room.custom_minimum_size = Vector2(60.0, 0.0)
	room.add_child(glyph)
	tag.words = MenuLook.light("Does", "", WORDS_SIZE)
	tag.words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	tag.words.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	tag.words.size_flags_vertical = Control.SIZE_FILL
	tag.words.clip_text = true
	tag.words.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT if outside else HORIZONTAL_ALIGNMENT_LEFT
	tag.words.resized.connect(func() -> void: MenuLook.fit(tag.words, WORDS_SIZE))
	for part: Control in ([tag.words, room] if outside else [room, tag.words]) as Array[Control]:
		row.add_child(part)
	tags[id] = tag
	tag.item_rect_changed.connect(_lines.queue_redraw)
	if can_pick:
		tag.pressed.connect(func() -> void: picked.emit(id))
		tag.focus_entered.connect(_look_at.bind(id))
		tag.focus_exited.connect(_look_at.bind(""))
		tag.mouse_entered.connect(_look_at.bind(id))
		tag.mouse_exited.connect(_look_at.bind(""))
	return tag


func _look_at(id: String) -> void:
	picture.looked_at = id
	_lines.queue_redraw()


## The highlight goes down a side, and straight across to the other one.
func _link() -> void:
	if not can_pick:
		return
	var sides: Array[Array] = [_buttons_of(0), _buttons_of(1)]
	for side: int in 2:
		for i: int in sides[side].size():
			var tag: Tag = tags[sides[side][i]]
			var across: Array = sides[1 - side]
			tag.set_focus_neighbor(SIDE_RIGHT if side == 0 else SIDE_LEFT, tag.get_path_to(tags[across[mini(i, across.size() - 1)]]))
			tag.set_focus_neighbor(SIDE_LEFT if side == 0 else SIDE_RIGHT, ^".")
			if i > 0:
				tag.focus_neighbor_top = tag.get_path_to(tags[sides[side][i - 1]])
			if i < sides[side].size() - 1:
				tag.focus_neighbor_bottom = tag.get_path_to(tags[sides[side][i + 1]])


func _buttons_of(side: int) -> Array:
	return SIDES[_family if not _family.is_empty() else PadLayout.family()][side].filter(func(id: String) -> bool: return PadLayout.CODES.has(id))


## The first and the last label of a side (0 left, 1 right) that can be picked.
func end_of(side: int, last: bool) -> Tag:
	var ids: Array = _buttons_of(side)
	return tags[ids[-1] if last else ids[0]]


func _draw_lines() -> void:
	var to_here: Transform2D = _lines.get_global_transform().affine_inverse()
	for round_no: int in 2:  # The one looked at last, over the others.
		for id: String in tags:
			var lit: bool = picture.looked_at == id
			if lit != (round_no == 1):
				continue
			var tag: Tag = tags[id]
			var rect: Rect2 = to_here * tag.get_global_rect()
			var on_picture: Transform2D = to_here * picture.get_global_transform()
			var from := Vector2(rect.end.x if picture.spot_of(id).x < picture.size.x / 2.0 else rect.position.x, rect.get_center().y)
			var points: PackedVector2Array = [from]
			if id == PadLayout.TOUCH:
				points[0] = Vector2(rect.get_center().x, rect.end.y)
			else:
				points.append(from + Vector2(16.0 * signf(rect.size.x / 2.0 + rect.position.x - from.x) * -1.0, 0.0))
				var corner: Variant = picture.corner_of(id)
				if corner != null:
					points.append(on_picture * (corner as Vector2))
			points.append(on_picture * picture.edge_of(id, on_picture.affine_inverse() * points[-1]))
			var colour: Color = MenuLook.SUN if lit else MenuLook.PAPER
			var wide: float = 4.0 if lit else 2.5
			_lines.draw_polyline(points, Color(MenuLook.NIGHT, 0.55), wide + 3.0, true)
			_lines.draw_polyline(points, colour, wide, true)
			_lines.draw_circle(points[-1], wide + 2.5, Color(MenuLook.NIGHT, 0.8), true, -1.0, true)
			_lines.draw_circle(points[-1], wide + 1.0, colour, true, -1.0, true)
