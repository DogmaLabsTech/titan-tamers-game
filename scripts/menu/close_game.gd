class_name CloseGame
extends Control
## The main menu's way out of the game: a button at the top right, "Close the game", and the question behind it, so
## one wrong press never ends the game. The menu adds it (CloseGame.make) under its intro's catcher and asks
## is_asking() before it moves its cards. From the front card, up goes to the button and down goes back; in the
## question "Keep playing" holds the highlight first, and B or Escape says the same.
## Not on an iPad or phone, where a game never closes itself (Apple's rule): there it is left by going home.

const WORDS: String = "Close the game"
const ASK: String = "Close the game?"
const STAY: String = "Keep playing"
## Asked instead when what the player last did is still not in the save (a full disk).
const ASK_UNSAVED: String = "Your last changes could not be saved. Close the game anyway?"
const FONT: int = 30
const PANEL_WIDTH: float = 760.0
## The button comes and goes with this fade (s).
const FADE: float = 0.22

## Ends the game. Tests swap it for one that only takes note.
var end_game: Callable = func() -> void:
	# As when a window is closed: whoever still has something to keep does it now.
	get_tree().root.propagate_notification(NOTIFICATION_WM_CLOSE_REQUEST)
	get_tree().quit()
## Whether the menu may ask now (not in its intro, not while a section opens): the menu sets it.
var may_ask: Callable = func() -> bool: return true
var button: Button
var veil: ColorRect
var words: Label
var stay: Button
var leave: Button
var _fade: Tween


## True where the player may close the game from inside it.
static func offered() -> bool:
	return not OS.has_feature("mobile") and not OS.has_feature("web")


static func make() -> CloseGame:
	var c := CloseGame.new()
	c.name = "CloseGame"
	c.set_anchors_preset(Control.PRESET_FULL_RECT)
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	c._build()
	return c


func _build() -> void:
	button = _button("Close", WORDS, ask)
	button.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	button.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	button.offset_right = -float(ScreenKit.MARGIN)
	button.offset_left = button.offset_right
	button.offset_top = float(ScreenKit.MARGIN)
	add_child(button)
	veil = ColorRect.new()
	veil.name = "Question"
	veil.color = Color(GameTheme.NIGHT, 0.72)
	veil.set_anchors_preset(Control.PRESET_FULL_RECT)
	veil.mouse_filter = Control.MOUSE_FILTER_STOP
	veil.visible = false
	veil.z_index = 20  # Over the cards, which stand in front of one another (MainMenu._layout_cards).
	add_child(veil)
	var middle := CenterContainer.new()
	middle.set_anchors_preset(Control.PRESET_FULL_RECT)
	middle.mouse_filter = Control.MOUSE_FILTER_IGNORE
	veil.add_child(middle)
	var panel := PanelContainer.new()
	panel.name = "Panel"
	middle.add_child(panel)
	var room := MarginContainer.new()
	for side: String in ["left", "top", "right", "bottom"]:
		room.add_theme_constant_override("margin_" + side, 36)
	panel.add_child(room)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 36)
	room.add_child(column)
	words = Label.new()
	words.name = "Words"
	words.custom_minimum_size.x = PANEL_WIDTH
	words.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	words.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	words.add_theme_font_size_override("font_size", 46)
	words.add_theme_color_override("font_color", GameTheme.INK)
	words.add_theme_constant_override("outline_size", 0)
	words.add_theme_color_override("font_shadow_color", Color.TRANSPARENT)
	column.add_child(words)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 28)
	column.add_child(row)
	stay = _button("Stay", STAY, answer.bind(false))
	leave = _button("Leave", WORDS, answer.bind(true))
	for choice: Button in [stay, leave]:
		choice.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(choice)
	stay.add_theme_stylebox_override("normal", GameTheme.box(GameTheme.SUN, GameTheme.INK, 4))
	# The highlight goes between the two answers and nowhere else.
	for side: Side in [SIDE_LEFT, SIDE_TOP, SIDE_RIGHT, SIDE_BOTTOM]:
		stay.set_focus_neighbor(side, stay.get_path_to(leave if side in [SIDE_LEFT, SIDE_RIGHT] else stay))
		leave.set_focus_neighbor(side, leave.get_path_to(stay if side in [SIDE_LEFT, SIDE_RIGHT] else leave))
	for step: String in ["focus_next", "focus_previous"]:
		stay.set(step, stay.get_path_to(leave))
		leave.set(step, leave.get_path_to(stay))


func _button(node_name: String, text: String, press: Callable) -> Button:
	var b := Button.new()
	b.name = node_name
	b.text = text
	b.custom_minimum_size = Vector2(300.0, float(GameTheme.BUTTON_MIN_HEIGHT))
	b.add_theme_font_size_override("font_size", FONT)
	b.pressed.connect(press)
	return b


func _ready() -> void:
	GameInput.of(self).kind_changed.connect(_on_kind_changed)


## Shows the button (it fades in), or takes it away at once.
func show_button(on: bool) -> void:
	if _fade != null:
		_fade.kill()
	button.visible = on
	if on and is_inside_tree():
		button.modulate.a = 0.0
		_fade = create_tween()
		_fade.tween_property(button, "modulate:a", 1.0, FADE)


## Down from the button goes to `card`, the menu's front one, and the menu's cards go up to the button.
func stand_over(card: Control) -> void:
	for side: Side in [SIDE_LEFT, SIDE_TOP, SIDE_RIGHT]:
		button.set_focus_neighbor(side, button.get_path_to(button))
	button.set_focus_neighbor(SIDE_BOTTOM, button.get_path_to(card))
	for step: String in ["focus_next", "focus_previous"]:
		button.set(step, button.get_path_to(card))
		card.set(step, card.get_path_to(button))
	card.set_focus_neighbor(SIDE_TOP, card.get_path_to(button))


func is_asking() -> bool:
	return veil.visible


func ask() -> void:
	if not is_inside_tree() or is_asking() or not may_ask.call():
		return
	words.text = ASK
	veil.visible = true
	_highlight()


## `yes`: the game ends. A save that failed is tried once more first, and the player is told when it fails again.
func answer(yes: bool) -> void:
	if not is_asking():
		return
	if not yes:
		veil.visible = false
		if GameInput.of(self).wants_highlight():
			button.grab_focus()
		return
	var save: GameSave = GameSave.of(self)
	if save.unsaved and words.text != ASK_UNSAVED and save.save_game() != OK:
		words.text = ASK_UNSAVED
		_highlight()
		return
	end_game.call()


## "Keep playing" is what a second press in a hurry lands on.
func _highlight() -> void:
	if GameInput.of(self).wants_highlight():
		stay.grab_focus()
	else:
		get_viewport().gui_release_focus()


func _on_kind_changed(_kind: String) -> void:
	if is_asking():
		_highlight.call_deferred()


func _input(event: InputEvent) -> void:
	if is_asking() and event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		answer(false)
