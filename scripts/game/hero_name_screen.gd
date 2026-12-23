class_name HeroNameScreen
extends CanvasLayer
## Where the player types the hero's name: over Story Mode when a save has none yet (StoryLife), and from the pause
## menu's Settings to change it. A keyboard types straight away; a controller or a finger picks the letters under the
## field (the iPad's own keyboard comes up when the field is tapped). Done keeps the name; a blank one gives
## HeroName.FALLBACK. It takes every key and button while it is open. Says `finished` with the name, then frees itself.

## The name to keep, not cleaned; `kept` is false when the player stepped back without changing it.
signal finished(name: String, kept: bool)

const LETTERS: String = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
const COLUMNS: int = 10
const KEY_SIZE: Vector2 = Vector2(88.0, 88.0)
const ASK: String = "What is your name?"
const HELP: String = "The people of the island will call you this."
const HELP_BLANK: String = "Leave it empty and they will call you %s." % HeroName.FALLBACK

## Set by tests that want the screen at the start of Story Mode; other script runs never get it.
static var in_scripts: bool = false

## Can the player step back without a name being kept (changing it, not choosing the first one)?
var can_cancel: bool = false
var field: LineEdit
var keys: GridContainer
var done_button: Button
var note: Label
var _upper: bool = true
var _over: bool = false


## Is it time to ask? Only in the real game, or in a test that wants it.
static func wanted(save: GameSave) -> bool:
	return (in_scripts or Engine.get_main_loop().get_script() == null) and not HeroName.is_set(save)


static func make(name_now: String = "", may_cancel: bool = false) -> HeroNameScreen:
	var screen := HeroNameScreen.new()
	screen.name = "HeroNameScreen"
	screen.can_cancel = may_cancel
	screen._build(name_now)
	return screen


func _build(name_now: String) -> void:
	layer = 45  # Over everything, the Pause button too.
	process_mode = Node.PROCESS_MODE_ALWAYS  # The pause menu stops the game under it.
	var shade := ColorRect.new()
	shade.name = "Shade"
	shade.color = Color(MenuLook.NIGHT, 0.82)
	shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(shade)
	var middle := CenterContainer.new()
	middle.name = "Middle"
	middle.theme = MenuLook.theme()
	middle.mouse_filter = Control.MOUSE_FILTER_IGNORE
	middle.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(middle)
	var column := VBoxContainer.new()
	column.name = "Column"
	column.add_theme_constant_override("separation", 22)
	middle.add_child(column)
	var ask: Label = TeamLook.light("Ask", ASK, 56)
	ask.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	column.add_child(ask)
	field = LineEdit.new()
	field.name = "Field"
	field.text = name_now
	field.max_length = HeroName.LONGEST
	field.custom_minimum_size = Vector2(0.0, 104.0)
	field.alignment = HORIZONTAL_ALIGNMENT_CENTER
	# The letter buttons write here too, so the caret always shows where.
	field.caret_blink = true
	field.caret_force_displayed = true
	field.add_theme_constant_override("caret_width", 5)
	field.add_theme_color_override("caret_color", TeamLook.WARN)
	field.add_theme_font_size_override("font_size", 50)
	field.text_changed.connect(func(_text: String) -> void: _changed())
	field.text_submitted.connect(func(_text: String) -> void: done())
	column.add_child(field)
	keys = GridContainer.new()
	keys.name = "Keys"
	keys.columns = COLUMNS
	keys.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	keys.add_theme_constant_override("h_separation", 10)
	keys.add_theme_constant_override("v_separation", 14)
	column.add_child(keys)
	for letter: String in LETTERS:
		_key(letter, letter, 40, type.bind(letter))
	_key("Space", "space", 24, type.bind(" "))
	_key("Delete", "del", 28, delete)
	_key("Clear", "clear", 24, clear)
	_key("Lower", "abc", 30, _toggle_case)
	done_button = TeamLook.button("Done", "Done", "tick", 110.0, 38, done)
	done_button.theme_type_variation = &"SunButton"
	column.add_child(done_button)
	note = TeamLook.light("Note", "", 28, TeamLook.SUN)
	note.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	column.add_child(note)
	_join_keys()
	_upper = field.text.is_empty()
	_changed()


func _key(node_name: String, text: String, pixels: int, on_press: Callable) -> void:
	var b := Button.new()
	b.name = node_name
	b.text = text
	b.custom_minimum_size = KEY_SIZE
	b.add_theme_font_size_override("font_size", pixels)
	b.pressed.connect(on_press)
	b.button_down.connect(func() -> void: TeamLook.swell(b, 0.94, 0.05))
	b.button_up.connect(func() -> void: TeamLook.swell(b, 1.0, 0.12))
	keys.add_child(b)


## Where the d-pad goes from each key, told outright; it never leaves this screen. Down from the last row is Done.
func _join_keys() -> void:
	var all: Array[Node] = keys.get_children()
	for i: int in all.size():
		var b := all[i] as Button
		b.focus_neighbor_left = b.get_path_to(all[i - 1] if i % COLUMNS > 0 else all[i])
		b.focus_neighbor_right = b.get_path_to(all[i + 1] if i % COLUMNS < COLUMNS - 1 else all[i])
		b.focus_neighbor_top = b.get_path_to(all[i - COLUMNS] if i >= COLUMNS else field)
		b.focus_neighbor_bottom = b.get_path_to(all[i + COLUMNS] if i + COLUMNS < all.size() else done_button)
	field.focus_neighbor_top = ^"."
	field.focus_neighbor_bottom = field.get_path_to(all[0])
	done_button.focus_neighbor_top = done_button.get_path_to(all[all.size() - 5])
	for control: Control in [field, done_button]:
		control.focus_neighbor_left = ^"."
		control.focus_neighbor_right = ^"."
	done_button.focus_neighbor_bottom = ^"."
	# Tab goes round field, letters and Done.
	field.focus_previous = field.get_path_to(done_button)
	done_button.focus_next = done_button.get_path_to(field)


func _ready() -> void:
	for child: Node in keys.get_children():
		var b := child as Button
		for state: String in ["normal", "hover", "pressed"]:
			var paper: StyleBox = b.get_theme_stylebox(state).duplicate()
			paper.set_content_margin_all(4.0)
			b.add_theme_stylebox_override(state, paper)
	GameInput.of(self).kind_changed.connect(func(_kind: String) -> void: _focus_first())
	_focus_first.call_deferred()


## A keyboard player types straight into the field; a controller starts on the letters. A finger or a mouse needs no
## highlight, and the iPad's own keyboard only comes when the field is tapped.
func _focus_first() -> void:
	var held: Control = get_viewport().gui_get_focus_owner()
	if held != null and is_ancestor_of(held):
		return
	match GameInput.of(self).last_kind:
		GameInput.CONTROLLER:
			(keys.get_child(0) as Control).grab_focus()
		GameInput.TOUCH:
			if held != null:
				held.release_focus()  # Whatever lies under this screen.
		_:
			_edit()


func _edit() -> void:
	field.grab_focus()
	field.edit()
	field.caret_column = field.text.length()


## Everything the player presses is for this screen: Escape and B step back when that is allowed (else B rubs out a
## letter), and a letter typed with the highlight on a button goes into the field.
func _input(event: InputEvent) -> void:
	if _over:
		return
	var typed := event as InputEventKey
	if typed != null and typed.pressed and not field.has_focus():
		if typed.physical_keycode == KEY_BACKSPACE:
			get_viewport().set_input_as_handled()
			delete()
			return
		if typed.unicode > 32 and typed.unicode != 127 and not typed.ctrl_pressed and not typed.meta_pressed:
			get_viewport().set_input_as_handled()
			_edit()
			_write(field.text + char(typed.unicode))
			return
	if event.is_action("ui_cancel") and not (typed != null and typed.physical_keycode == KEY_BACKSPACE):
		get_viewport().set_input_as_handled()
		if event.is_pressed() and not event.is_echo():
			if can_cancel:
				_finish(false)
			elif typed == null:
				delete()


## What nothing here used goes no further: not to the tamer, the bike or the pause menu.
func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey or event is InputEventJoypadButton or event is InputEventJoypadMotion:
		get_viewport().set_input_as_handled()


## The button of `letter` ("Space", "Delete", "Clear", "Lower" for the others).
func key(letter: String) -> Button:
	return keys.get_node(letter) as Button


func _changed() -> void:
	note.text = HELP if not HeroName.clean(field.text).is_empty() else HELP_BLANK


func _write(text: String) -> void:
	field.text = text.left(HeroName.LONGEST)
	field.caret_column = field.text.length()
	_show_case(field.text.is_empty())
	_changed()


## A letter button: a big letter first, small ones after it (Lower changes that).
func type(letter: String) -> void:
	if field.text.length() >= HeroName.LONGEST:
		note.text = "Names are at most %d letters." % HeroName.LONGEST
		TeamLook.sound(self, "no")
		return
	_write(field.text + (letter if _upper else letter.to_lower()))
	TeamLook.sound(self, "key")


func delete() -> void:
	_write(field.text.left(maxi(0, field.text.length() - 1)))
	TeamLook.sound(self, "rub")


func clear() -> void:
	_write("")
	TeamLook.sound(self, "rub")


func _toggle_case() -> void:
	_show_case(not _upper)


func _show_case(upper: bool) -> void:
	_upper = upper
	for letter: String in LETTERS:
		key(letter).text = letter if _upper else letter.to_lower()
	key("Lower").text = "abc" if _upper else "ABC"


## Keeps the name as it is now.
func done() -> void:
	_finish(true)


func _finish(kept: bool) -> void:
	if _over:
		return
	_over = true
	finished.emit(field.text, kept)
	queue_free()
