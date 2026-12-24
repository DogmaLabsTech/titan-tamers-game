extends SceneBuilder
## Builds scenes/upload/upload.tscn, the Upload a Titan screen. Run: godot --headless --script scenes/upload/build_upload.gd
## Four views under Views, one shown at a time by scripts/upload/upload.gd:
##   Home    - Take a picture / Pick a picture, how many are left today, My Drawings (the waiting list)
##   Camera  - the live camera with Snap! (on a device that has one)
##   Confirm - the picture big, Use this / Try again
##   Form    - the picture, name (Pick for me), type, how it moves, size, up to three moves, Send!

const SCENE_PATH: String = "res://scenes/upload/upload.tscn"
const GAP: int = 20
const CHOICE_HEIGHT: float = 120.0
const BIG_BUTTON: Vector2 = Vector2(440.0, 150.0)


func _initialize() -> void:
	var color: Color = GameTheme.SECTION_COLORS["upload"]
	var root := Control.new()
	root.name = "Upload"
	root.set_script(load("res://scripts/upload/upload.gd"))
	var screen: SectionScreen = root as SectionScreen
	screen.section = "upload"
	screen.set_anchors_preset(Control.PRESET_FULL_RECT)
	screen.add_child(ScreenKit.backdrop(color.lightened(0.25), color.darkened(0.35)))
	screen.add_child(ScreenKit.title(GameRouter.TITLES["upload"]))
	var views := Control.new()
	views.name = "Views"
	views.set_anchors_preset(Control.PRESET_FULL_RECT)
	views.offset_top = ScreenKit.MARGIN * 2 + GameTheme.BUTTON_MIN_HEIGHT
	views.offset_left = ScreenKit.MARGIN
	views.offset_right = -ScreenKit.MARGIN
	views.offset_bottom = -ScreenKit.MARGIN
	views.mouse_filter = Control.MOUSE_FILTER_IGNORE
	screen.add_child(views)
	views.add_child(_home())
	views.add_child(_camera())
	views.add_child(_confirm())
	views.add_child(_form())
	screen.add_child(ScreenKit.back_button())
	save_scene(root, SCENE_PATH)


func _view(view_name: String) -> VBoxContainer:
	var v := VBoxContainer.new()
	v.name = view_name
	v.set_anchors_preset(Control.PRESET_FULL_RECT)
	v.add_theme_constant_override("separation", GAP)
	v.visible = view_name == "Home"
	return v


func _button(button_name: String, text: String, min_size: Vector2 = BIG_BUTTON) -> Button:
	var b := Button.new()
	b.name = button_name
	b.text = text
	b.custom_minimum_size = min_size
	b.focus_mode = Control.FOCUS_ALL
	return b


func _label(label_name: String, text: String, centred: bool = true) -> Label:
	var l := Label.new()
	l.name = label_name
	l.text = text
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	if centred:
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


func _row(row_name: String) -> HBoxContainer:
	var r := HBoxContainer.new()
	r.name = row_name
	r.alignment = BoxContainer.ALIGNMENT_CENTER
	r.add_theme_constant_override("separation", GAP * 2)
	return r


func _home() -> VBoxContainer:
	var v: VBoxContainer = _view("Home")
	var actions: HBoxContainer = _row("Actions")
	actions.add_child(_button("TakeButton", "Take a picture"))
	actions.add_child(_button("PickButton", "Pick a picture"))
	v.add_child(actions)
	v.add_child(_label("Note", ""))
	v.add_child(_label("Status", ""))
	var heading: Label = _label("ListTitle", "My Drawings")
	heading.add_theme_font_size_override("font_size", 48)
	v.add_child(heading)
	var scroll: ScrollContainer = ScreenKit.scroll_list("ListScroll")
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	var list := VBoxContainer.new()
	list.name = "List"
	list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	list.add_theme_constant_override("separation", GAP)
	list.add_child(_label("Empty", "Your drawings will show up here!"))
	scroll.add_child(list)
	v.add_child(scroll)
	return v


func _picture(picture_name: String) -> TextureRect:
	var t := TextureRect.new()
	t.name = picture_name
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	t.size_flags_vertical = Control.SIZE_EXPAND_FILL
	t.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return t


func _camera() -> VBoxContainer:
	var v: VBoxContainer = _view("Camera")
	v.add_child(_picture("Preview"))
	var row: HBoxContainer = _row("CameraActions")
	row.add_child(_button("SnapButton", "Snap!"))
	row.add_child(_button("CameraCancelButton", "Not now"))
	v.add_child(row)
	return v


func _confirm() -> VBoxContainer:
	var v: VBoxContainer = _view("Confirm")
	v.add_child(_picture("Photo"))
	var row: HBoxContainer = _row("ConfirmActions")
	row.add_child(_button("UseButton", "Use this"))
	row.add_child(_button("RetryButton", "Try again"))
	v.add_child(row)
	return v


func _form() -> ScrollContainer:
	var scroll: ScrollContainer = ScreenKit.scroll_list("Form")
	scroll.visible = false
	scroll.set_anchors_preset(Control.PRESET_FULL_RECT)
	var box := VBoxContainer.new()
	box.name = "FormBox"
	box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	box.add_theme_constant_override("separation", GAP)
	scroll.add_child(box)

	var top := HBoxContainer.new()
	top.name = "Top"
	top.add_theme_constant_override("separation", GAP * 2)
	var thumb: TextureRect = _picture("FormPhoto")
	thumb.custom_minimum_size = Vector2(280.0, 210.0)
	thumb.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	top.add_child(thumb)
	var name_box := VBoxContainer.new()
	name_box.name = "NameSection"
	name_box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	name_box.add_child(_label("NameTitle", "Name", false))
	var name_row := HBoxContainer.new()
	name_row.name = "NameRow"
	name_row.add_theme_constant_override("separation", GAP)
	name_row.add_child(_text_box("NameEdit", "Name it!"))
	var dice: Button = _button("DiceButton", "Pick for me", Vector2(300.0, CHOICE_HEIGHT))
	dice.mouse_filter = Control.MOUSE_FILTER_PASS
	name_row.add_child(dice)
	name_box.add_child(name_row)
	name_box.add_child(_hint("Give it a name!"))
	top.add_child(name_box)
	box.add_child(top)

	box.add_child(_choices("Type", "Type", DrawingRules.TYPES, 5))
	box.add_child(_choices("Body", "How it moves", DrawingRules.BODIES, 3))
	box.add_child(_choices("Size", "Size", DrawingRules.SIZES, 3))

	var moves := VBoxContainer.new()
	moves.name = "MovesSection"
	moves.add_child(_label("MovesTitle", "Moves (if you like)", false))
	var move_row := HBoxContainer.new()
	move_row.name = "MoveRow"
	move_row.add_theme_constant_override("separation", GAP)
	for i: int in DrawingRules.MOVES_MAX:
		move_row.add_child(_text_box("Move%d" % (i + 1), DrawingRules.MOVE_EXAMPLES[i]))
	moves.add_child(move_row)
	box.add_child(moves)

	var send: Button = _button("SendButton", "Send!", Vector2(520.0, 150.0))
	send.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	send.mouse_filter = Control.MOUSE_FILTER_PASS
	send.add_theme_font_size_override("font_size", 52)
	box.add_child(send)
	box.add_child(_label("FormNote", ""))
	return scroll


## A cream text box like the buttons, with dark words and a yellow ring while typing in it.
func _text_box(box_name: String, placeholder: String) -> LineEdit:
	var e := LineEdit.new()
	e.name = box_name
	e.max_length = DrawingRules.TEXT_MAX
	e.placeholder_text = placeholder
	e.custom_minimum_size = Vector2(0.0, CHOICE_HEIGHT)
	e.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	e.add_theme_stylebox_override("normal", GameTheme.box(GameTheme.CREAM, GameTheme.INK, 4))
	e.add_theme_stylebox_override("focus", GameTheme.focus_ring())
	e.add_theme_color_override("font_color", GameTheme.INK)
	e.add_theme_color_override("font_placeholder_color", Color(GameTheme.INK, 0.45))
	e.add_theme_color_override("caret_color", GameTheme.INK)
	return e


func _hint(text: String) -> Label:
	var h: Label = _label("Hint", text, false)
	h.add_theme_color_override("font_color", GameTheme.SUN)
	h.visible = false
	return h


## A section of big picture-less choice buttons: a title, a hint for when it is missed, and a grid.
## Each button carries its choice id as meta "value" (a type's button wears its type's colour).
func _choices(section_name: String, title: String, choices: Dictionary[String, String], columns: int) -> VBoxContainer:
	var s := VBoxContainer.new()
	s.name = section_name + "Section"
	s.add_child(_label("Title", title, false))
	s.add_child(_hint("Pick one!"))
	var grid := GridContainer.new()
	grid.name = "Choices"
	grid.columns = columns
	grid.add_theme_constant_override("h_separation", GAP)
	grid.add_theme_constant_override("v_separation", GAP)
	for value: String in choices:
		var b: Button = _button(section_name + value.capitalize().replace(" ", ""), choices[value], Vector2(0.0, CHOICE_HEIGHT))
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.mouse_filter = Control.MOUSE_FILTER_PASS  # A drag that starts on a choice still scrolls the form.
		b.toggle_mode = true
		b.set_meta("value", value)
		var face: Color = GameTheme.TYPE_COLORS.get(value, GameTheme.CREAM)
		b.add_theme_stylebox_override("normal", GameTheme.box(face, GameTheme.INK, 4))
		b.add_theme_stylebox_override("hover", GameTheme.box(face.lightened(0.2), GameTheme.INK, 4))
		# Picked: dark with a thick yellow edge and yellow words, unlike every face colour.
		b.add_theme_stylebox_override("pressed", GameTheme.box(GameTheme.INK, GameTheme.SUN, 12))
		b.add_theme_stylebox_override("hover_pressed", GameTheme.box(GameTheme.INK, GameTheme.SUN, 12))
		b.add_theme_color_override("font_pressed_color", GameTheme.SUN)
		b.add_theme_color_override("font_hover_pressed_color", GameTheme.SUN)
		grid.add_child(b)
	s.add_child(grid)
	return s
