class_name TalkBox
extends CanvasLayer
## The talking box at the foot of Story Mode: who speaks (their face, their name and their town's crest: TextBox,
## TalkFace), and their words typing out at the player's text speed (GameSettings.text_speed, through the Audio autoload).
## A tap or click anywhere, the accept button (Enter, Space, A) or cancel (Escape, Backspace, B) shows the whole
## line at once, then goes on to the next; after the last it closes and says `finished`.
## A line with a "voice" (StoryVoice's recording of it) is said aloud too, the face's mouth going with it; going on to
## the next stops it. While it is open it takes every key and button press, so nothing else (Back, the bike, the
## counters) reacts; StoryLife holds the tamer and the wild titans still meanwhile.
## It is as big as the longest line of a talk needs, so it stands still from line to line. Closed (`visible` false), it
## takes a moment to go: `view` shows that.

signal finished
## A line comes up: which one (0 the first).
signal line_shown(index: int)

## Letters a second at text speed 1.
const LETTERS_PER_SECOND: float = 40.0
## The box's usual height (px at the 1366x1024 base) and its gap from the screen's foot.
const HEIGHT: float = TextBox.TALL
const GAP: float = TextBox.GAP

## [{who, text, voice}] still to show, the current one first.
var queue: Array[Dictionary] = []
## Letters of the current line shown so far.
var shown: float = 0.0
## The next line's number (line_shown).
var _index: int = 0
## Set by tests: a fixed text speed instead of the player's.
var speed_override: float = -1.0
var catcher: Button
## What is seen of it: a layer of its own, for the moment it goes.
var view: CanvasLayer
var box: TextBox
var who_label: Label
var text_label: Label
## Shows when a press goes on to the next line.
var hint: Control
var _open: bool = false
var _flap: float = 0.0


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
	view = CanvasLayer.new()
	view.name = "View"
	view.layer = layer
	view.visible = false
	add_child(view)
	box = TextBox.new()
	view.add_child(box)
	box.put_low()
	who_label = box.who_label
	text_label = box.text_label
	hint = box.next
	visibility_changed.connect(_on_visibility_changed)


## Hidden by somebody else while it talks: gone at once.
func _on_visibility_changed() -> void:
	if not visible and _open:
		view.visible = false


func is_open() -> bool:
	return _open and visible


## Opens the box with `lines` ([{who, text}]); an empty list says `finished` at once.
func say(lines: Array[Dictionary]) -> void:
	queue = lines.duplicate()
	_index = 0
	if queue.is_empty():
		_close()
		return
	var were: bool = is_open()
	_open = true
	visible = true
	view.visible = true
	view.layer = layer  # The opening lifts the box over its film.
	var names: Array[String] = []
	var texts: Array[String] = []
	for line: Dictionary in queue:
		names.append(str(line.get("who", "")))
		texts.append(str(line.get("text", "")))
	TalkFace.ahead(names)
	if voices() != null:
		var said: Array[String] = []
		for line: Dictionary in queue:
			said.append(str(line.get("voice", "")))
		voices().ahead(said)
	box.show_who(TalkFace.of(names[0]))
	box.fit(texts)
	if not were:
		box.arrive()
	_show_line()


func _show_line() -> void:
	var line: Dictionary = queue[0]
	var who: String = str(line.get("who", ""))
	if who != box.look.who:
		box.show_who(TalkFace.of(who))
	box.say(str(line.get("text", "")))
	shown = 0.0
	_flap = 0.0
	text_label.visible_characters = 0
	hint.visible = false
	if voices() != null:
		voices().say(str(line.get("voice", "")))
	line_shown.emit(_index)
	_index += 1


## True while the current line is still typing out.
func typing() -> bool:
	return is_open() and not queue.is_empty() and shown < text_label.get_total_character_count()


## A tap, click, accept or cancel: finish the line, or go on to the next (closing after the last).
func advance() -> void:
	if not is_open():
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
	if is_open():
		box.leave()
	_open = false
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
	return str(queue[0].get("voice", "")) if is_open() and not queue.is_empty() else ""


func text_speed() -> float:
	if speed_override > 0.0:
		return speed_override
	var audio: GameAudio = GameAudio.of(self)
	if audio != null and audio.settings != null:
		return audio.settings.text_speed
	return GameSettings.TEXT_SPEED_DEFAULT


func _process(delta: float) -> void:
	if not view.visible:
		return
	view.layer = layer
	_move(delta)
	if not typing():
		return
	shown += delta * LETTERS_PER_SECOND * text_speed()
	if shown >= text_label.get_total_character_count():
		text_label.visible_characters = -1
		hint.visible = true
	else:
		text_label.visible_characters = int(shown)


## The box's own life: it comes and goes, the face looks up as soon as its picture is there, the mouth goes with the
## voice (or with the letters, for a line that is only read).
func _move(delta: float) -> void:
	if box.look.strip == null and TalkFace.coming(box.look):
		var strip: Texture2D = TalkFace.strip(box.look)
		if strip != null:
			box.show_strip(strip)
	var open: float = 0.0
	if not voice().is_empty() and voices() != null and voices().player.playing:
		open = voices().mouth()
	elif typing():
		_flap += delta
		open = absf(sin(PI * PersonLife.FLAPS * _flap))
	box.face.mouth(open)
	box.advance(delta)
	if not _open and not box.leaving():
		view.visible = false


## Before anything else gets them: accept and cancel go on, every other key or button is kept
## from the game while the box is open (pointer presses reach the catcher).
func _input(event: InputEvent) -> void:
	if not is_open():
		return
	if not (event is InputEventKey or event is InputEventJoypadButton):
		return
	get_viewport().set_input_as_handled()
	if event.is_echo() or not event.is_pressed():
		return
	if event.is_action("ui_accept") or event.is_action("ui_cancel"):
		advance()
