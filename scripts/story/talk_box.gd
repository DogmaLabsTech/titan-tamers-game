class_name TalkBox
extends CanvasLayer
## The talking box at the bottom of Story Mode: who speaks, and their words typing out at the
## player's text speed (GameSettings.text_speed, through the Audio autoload). A tap or click
## anywhere, the accept button (Enter, Space, A) or cancel (Escape, Backspace, B) shows the whole
## line at once, then goes on to the next; after the last it closes and says `finished`.
## A line with a "voice" (StoryVoice's recording of it) is said aloud too; going on to the next stops it.
## While it is open it takes every key and button press, so nothing else (Back, the bike, the
## counters) reacts; StoryLife holds the tamer and the wild titans still meanwhile.

signal finished
## A line comes up: which one (0 the first).
signal line_shown(index: int)

## Letters a second at text speed 1.
const LETTERS_PER_SECOND: float = 40.0
## The box's height (px at the 1366x1024 base) and its gap from the screen's sides and bottom.
const HEIGHT: float = 250.0
const GAP: float = 40.0

## [{who, text, voice}] still to show, the current one first.
var queue: Array[Dictionary] = []
## Letters of the current line shown so far.
var shown: float = 0.0
## The next line's number (line_shown).
var _index: int = 0
## Set by tests: a fixed text speed instead of the player's.
var speed_override: float = -1.0
var catcher: Button
var box: PanelContainer
var who_label: Label
var text_label: Label
var hint: Label


func _init() -> void:
	name = "TalkBox"
	layer = 12
	visible = false
	catcher = Button.new()
	catcher.name = "Catcher"
	catcher.flat = true
	catcher.focus_mode = Control.FOCUS_NONE
	catcher.set_anchors_preset(Control.PRESET_FULL_RECT)
	for state: String in ["normal", "hover", "pressed", "focus", "disabled", "hover_pressed"]:
		catcher.add_theme_stylebox_override(state, StyleBoxEmpty.new())
	catcher.pressed.connect(advance)
	add_child(catcher)
	box = PanelContainer.new()
	box.name = "Box"
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	box.add_theme_stylebox_override("panel", GameTheme.box(Color(GameTheme.NIGHT, 0.94), GameTheme.CREAM, 6))
	box.anchor_left = 0.0
	box.anchor_right = 1.0
	box.anchor_top = 1.0
	box.anchor_bottom = 1.0
	box.offset_left = GAP
	box.offset_right = -GAP
	box.offset_top = -GAP - HEIGHT
	box.offset_bottom = -GAP
	add_child(box)
	var column := VBoxContainer.new()
	column.mouse_filter = Control.MOUSE_FILTER_IGNORE
	column.add_theme_constant_override("separation", 6)
	box.add_child(column)
	who_label = Label.new()
	who_label.name = "Who"
	who_label.add_theme_color_override("font_color", GameTheme.SUN)
	column.add_child(who_label)
	text_label = Label.new()
	text_label.name = "Text"
	text_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	text_label.size_flags_vertical = Control.SIZE_EXPAND_FILL
	text_label.add_theme_font_size_override("font_size", 40)
	column.add_child(text_label)
	hint = Label.new()
	hint.name = "Next"
	hint.text = "Next  >"
	hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	hint.add_theme_font_size_override("font_size", 26)
	column.add_child(hint)


func is_open() -> bool:
	return visible


## Opens the box with `lines` ([{who, text}]); an empty list says `finished` at once.
func say(lines: Array[Dictionary]) -> void:
	queue = lines.duplicate()
	_index = 0
	if queue.is_empty():
		_close()
		return
	visible = true
	if voices() != null:
		var said: Array[String] = []
		for line: Dictionary in queue:
			said.append(str(line.get("voice", "")))
		voices().ahead(said)
	_show_line()


func _show_line() -> void:
	var line: Dictionary = queue[0]
	who_label.text = str(line.get("who", ""))
	who_label.visible = not who_label.text.is_empty()
	text_label.text = str(line.get("text", ""))
	shown = 0.0
	text_label.visible_characters = 0
	hint.visible = false
	if voices() != null:
		voices().say(str(line.get("voice", "")))
	line_shown.emit(_index)
	_index += 1


## True while the current line is still typing out.
func typing() -> bool:
	return visible and not queue.is_empty() and shown < text_label.get_total_character_count()


## A tap, click, accept or cancel: finish the line, or go on to the next (closing after the last).
func advance() -> void:
	if not visible:
		return
	if typing():
		shown = text_label.get_total_character_count()
		text_label.visible_characters = -1
		hint.visible = true
		return
	queue.pop_front()
	if queue.is_empty():
		_close()
	else:
		_show_line()


func _close() -> void:
	visible = false
	queue.clear()
	if voices() != null:
		voices().hush()
	finished.emit()


func voices() -> GameVoices:
	var audio: GameAudio = GameAudio.of(self) if is_inside_tree() else null
	return audio.voices if audio != null else null


## The recording the line on the screen has ("" when it is only read).
func voice() -> String:
	return str(queue[0].get("voice", "")) if visible and not queue.is_empty() else ""


func text_speed() -> float:
	if speed_override > 0.0:
		return speed_override
	var audio: GameAudio = GameAudio.of(self)
	if audio != null and audio.settings != null:
		return audio.settings.text_speed
	return GameSettings.TEXT_SPEED_DEFAULT


func _process(delta: float) -> void:
	if not typing():
		return
	shown += delta * LETTERS_PER_SECOND * text_speed()
	if shown >= text_label.get_total_character_count():
		text_label.visible_characters = -1
		hint.visible = true
	else:
		text_label.visible_characters = int(shown)


## Before anything else gets them: accept and cancel go on, every other key or button is kept
## from the game while the box is open (pointer presses reach the catcher).
func _input(event: InputEvent) -> void:
	if not visible:
		return
	if not (event is InputEventKey or event is InputEventJoypadButton):
		return
	get_viewport().set_input_as_handled()
	if event.is_echo() or not event.is_pressed():
		return
	if event.is_action("ui_accept") or event.is_action("ui_cancel"):
		advance()
