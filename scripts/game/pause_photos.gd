class_name PausePhotos
extends VBoxContainer
## Six prints to a page. Open one to see it big, with everyone named.

const PER_PAGE: int = 6

var menu: PauseMenu
var prints: Array[Dictionary]
var grid: GridContainer
var pages: HBoxContainer
var number: Label
var before: Button
var after: Button
var big: PanelContainer
var photo: TextureRect
var words: Label
var ask: HBoxContainer
var question: Label
var discard: Button
var no: Button
var yes: Button
var picked: int = 0
var start_camera: Button


static func make(of_menu: PauseMenu) -> PausePhotos:
	var page := PausePhotos.new()
	page.name = "Photos"
	page.menu = of_menu
	page._build()
	return page


func _build() -> void:
	add_theme_constant_override("separation", 20)
	grid = GridContainer.new()
	grid.columns = 3
	grid.add_theme_constant_override("h_separation", 22)
	grid.add_theme_constant_override("v_separation", 20)
	grid.size_flags_vertical = Control.SIZE_EXPAND_FILL
	add_child(grid)
	pages = _row()
	before = _button(pages, "Previous", _turn.bind(-PER_PAGE))
	number = MenuLook.light("Number", "", 28)
	pages.add_child(number)
	after = _button(pages, "Next", _turn.bind(PER_PAGE))

	big = MenuLook.card("Print", 640.0)
	big.size_flags_vertical = Control.SIZE_EXPAND_FILL
	big.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	add_child(big)
	var column := VBoxContainer.new()
	big.add_child(column)
	photo = _picture(column)
	words = _caption(column, 30)
	ask = _row()
	question = MenuLook.light("Question", "Throw this photo away?", 30)
	ask.add_child(question)
	no = _button(ask, "No", _confirm.bind(false))
	yes = _button(ask, "Yes", _remove)
	discard = _button(ask, "Throw away", _confirm.bind(true))
	_sheet()


func _row() -> HBoxContainer:
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 24)
	add_child(row)
	return row


func _button(row: HBoxContainer, text: String, act: Callable) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size = Vector2(190.0, 80.0)
	b.add_theme_font_size_override("font_size", 28)
	MenuLook.rounded_button(b)
	b.pressed.connect(act)
	row.add_child(b)
	return b


func _picture(column: VBoxContainer) -> TextureRect:
	var image := TextureRect.new()
	image.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	image.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	image.size_flags_vertical = Control.SIZE_EXPAND_FILL
	image.mouse_filter = Control.MOUSE_FILTER_IGNORE
	column.add_child(image)
	return image


func _caption(column: VBoxContainer, pixels: int) -> Label:
	var label: Label = MenuLook.ink("Caption", "", pixels)
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	column.add_child(label)
	return label


func _sheet() -> void:
	big.hide()
	photo.texture = null
	ask.hide()
	grid.show()
	for old: Node in grid.get_children():
		grid.remove_child(old)
		old.queue_free()
	prints = PhotoBook.list_of(menu.party.save)
	picked = clampi(picked, 0, maxi(0, prints.size() - 1))
	pages.visible = not prints.is_empty()
	if prints.is_empty():
		grid.hide()
		_empty()
		return
	var start: int = picked - picked % PER_PAGE
	var end: int = mini(start + PER_PAGE, prints.size())
	before.visible = start > 0
	after.visible = end < prints.size()
	number.text = "%d of %d photos" % [prints.size(), PhotoBook.MOST]
	if before.visible or after.visible:
		number.text = "%d to %d of %d" % [start + 1, end, prints.size()] if end != start + 1 else "%d of %d" % [end, prints.size()]
	if prints.size() == PhotoBook.MOST:
		number.text += "    Your book is full. Pick one to throw away."
	for i: int in range(start, start + PER_PAGE):
		var slot: Control = _print(i) if i < end else Control.new()
		slot.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		slot.size_flags_vertical = Control.SIZE_EXPAND_FILL
		grid.add_child(slot)


func _empty() -> void:
	var centre := CenterContainer.new()
	centre.size_flags_vertical = Control.SIZE_EXPAND_FILL
	add_child(centre)
	var card: PanelContainer = MenuLook.card("First", 480.0)
	centre.add_child(card)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 18)
	card.add_child(column)
	var meadow: MenuScene = MenuScene.make(MenuLook.CATCHING)
	meadow.custom_minimum_size = Vector2(580, 300)
	column.add_child(meadow)
	var empty: Label = MenuLook.rounded(MenuLook.ink("Empty", "Take your first photo!", 32))
	empty.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	column.add_child(empty)
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	column.add_child(row)
	start_camera = _button(row, "Camera", _camera)
	start_camera.theme_type_variation = "SunButton"


func _camera() -> void:
	menu.step_back()
	menu.open_camera()


func _print(i: int) -> Button:
	var b := Button.new()
	b.name = "Photo%d" % i
	var column := VBoxContainer.new()
	column.mouse_filter = Control.MOUSE_FILTER_IGNORE
	column.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 18)
	b.add_child(column)
	var image: TextureRect = _picture(column)
	var picture: Image = Image.load_from_file(PhotoBook.folder(menu.party.save).path_join(prints[i].file))
	if picture != null:
		image.texture = ImageTexture.create_from_image(picture)
	var label: Label = _caption(column, 25)
	label.text = PhotoBook.line(prints[i])
	b.pressed.connect(_enlarge.bind(i, image.texture))
	return b


func _turn(by: int) -> void:
	picked = picked - picked % PER_PAGE + by
	_sheet()
	_focus()


func _enlarge(i: int, picture: Texture2D) -> void:
	picked = i
	photo.texture = picture
	if picture != null:
		big.custom_minimum_size.x = minf(size.x, 36.0 + 640.0 * picture.get_width() / picture.get_height())
	words.text = PhotoBook.line(prints[i], true)
	grid.hide()
	pages.hide()
	big.show()
	ask.show()
	_confirm(false)


func _confirm(on: bool) -> void:
	question.text = "Throw this photo away?"
	no.text = "No"
	discard.visible = not on
	question.visible = on
	no.visible = on
	yes.visible = on
	_focus()


func _remove() -> void:
	if PhotoBook.throw_away(menu.party.save, prints[picked].file) != OK:
		question.text = "I could not throw it away."
		no.text = "Back"
		yes.hide()
		_focus()
		return
	_sheet()
	_focus()


func _focus() -> void:
	menu.show_hints()
	if GameInput.of(self).wants_highlight():
		ScreenKit.focus_soon(first_focus())


func first_focus() -> Control:
	if prints.is_empty():
		return start_camera
	if big.visible:
		return no if no.visible else discard
	return grid.get_child(picked % PER_PAGE) as Control


func cancel_step() -> bool:
	if not big.visible:
		return false
	if no.visible:
		_confirm(false)
	else:
		big.hide()
		ask.hide()
		grid.show()
		pages.show()
		_focus()
	return true


func acts() -> Array:
	if prints.is_empty():
		return [["pick", "Camera"], ["back", "Back"]]
	return [["pick", "Pick" if big.visible else "Open"], ["back", "Back"]]


func tip() -> String:
	if prints.is_empty():
		return "Your photos will go here."
	return "Tap a photo to see it big." if grid.visible else "Back takes you to your photos."
