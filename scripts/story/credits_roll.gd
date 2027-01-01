class_name CreditsRoll
extends CanvasLayer
## The credits after the ending: a dark screen whose lines (data/story/credits.json: "parts", each a
## heading and its lines, and "seconds" for the whole roll) scroll up from below, over the ending's
## tune. It ends by itself once the last line has gone by, or earlier with a tap, a click, accept
## or cancel (keyboard or controller) once it has run SKIP_AFTER seconds (so the press that closed
## the last talk does not skip it). Says `finished` once and frees itself. StoryLife shows it.

signal finished

const DATA: String = "res://data/story/credits.json"
## Presses before this many seconds are not taken as a skip.
const SKIP_AFTER: float = 1.0
const HEAD_SIZE: int = 64
const LINE_SIZE: int = 40
const GAP: int = 70
const TUNE: String = "ending"

var catcher: Button
var column: VBoxContainer
## Seconds the roll has run.
var time: float = 0.0
var seconds: float = 40.0
## Who played: put where the file says HeroName.HERO. "" for a save without a name; its comma goes too.
var hero: String = ""
## The handbook plays the tune itself while the story's music is paused.
var play_tune: bool = true
var _done: bool = false


static func make(path: String = DATA, player: String = "") -> CreditsRoll:
	var roll := CreditsRoll.new()
	roll.name = "CreditsRoll"
	roll.hero = player
	roll._build(path)
	return roll


func _build(path: String) -> void:
	# Over everything, the Pause button too (it cannot be used while the credits roll).
	layer = 40
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	if not data is Dictionary:
		push_warning("CreditsRoll: %s is not a credits file" % path)
		data = {}
	seconds = maxf(5.0, float((data as Dictionary).get("seconds", seconds)))
	var shade := ColorRect.new()
	shade.name = "Shade"
	shade.color = GameTheme.NIGHT
	shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(shade)
	column = VBoxContainer.new()
	column.name = "Lines"
	column.mouse_filter = Control.MOUSE_FILTER_IGNORE
	column.add_theme_constant_override("separation", 10)
	column.anchor_left = 0.0
	column.anchor_right = 1.0
	add_child(column)
	for part: Variant in (data as Dictionary).get("parts", []):
		if not part is Dictionary:
			continue
		_line(str(part.get("head", "")), HEAD_SIZE, GameTheme.SUN)
		for words: Variant in part.get("lines", []):
			_line(str(words), LINE_SIZE, GameTheme.CREAM)
		var space := Control.new()
		space.custom_minimum_size = Vector2(0.0, GAP)
		space.mouse_filter = Control.MOUSE_FILTER_IGNORE
		column.add_child(space)
	catcher = Button.new()
	catcher.name = "Catcher"
	catcher.flat = true
	catcher.focus_mode = Control.FOCUS_NONE
	catcher.set_anchors_preset(Control.PRESET_FULL_RECT)
	for state: String in ["normal", "hover", "pressed", "focus", "disabled", "hover_pressed"]:
		catcher.add_theme_stylebox_override(state, StyleBoxEmpty.new())
	catcher.pressed.connect(skip)
	add_child(catcher)


func _line(words: String, font_size: int, colour: Color) -> void:
	if words.is_empty():
		return
	var l := Label.new()
	l.text = words.replace(HeroName.HERO, hero) if not hero.is_empty() else words.replace(", " + HeroName.HERO, "")
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.add_theme_font_size_override("font_size", font_size)
	l.add_theme_color_override("font_color", colour)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	column.add_child(l)


func _ready() -> void:
	var audio: GameAudio = GameAudio.of(self)
	if play_tune and audio != null:
		audio.music(TUNE)
	_place()


## Where the lines stand now: from just below the screen up past its top over `seconds`.
func _place() -> void:
	var high: float = get_viewport().get_visible_rect().size.y
	var tall: float = column.get_combined_minimum_size().y
	column.offset_top = lerpf(high, -tall, clampf(time / seconds, 0.0, 1.0))
	column.offset_bottom = column.offset_top + tall


func _process(delta: float) -> void:
	time += delta
	_place()
	if time >= seconds:
		_end()


## A tap, click, accept or cancel: ends the roll (not in its first SKIP_AFTER seconds).
func skip() -> void:
	if time >= SKIP_AFTER:
		_end()


## True once the lines have scrolled into view (tests read it).
func showing() -> bool:
	return not _done and column.offset_top < get_viewport().get_visible_rect().size.y


func _end() -> void:
	if _done:
		return
	_done = true
	finished.emit()
	queue_free()


## Takes every key and controller button while it shows: accept and cancel skip.
func _input(event: InputEvent) -> void:
	if _done or not (event is InputEventKey or event is InputEventJoypadButton):
		return
	get_viewport().set_input_as_handled()
	if event.is_pressed() and not event.is_echo() and (event.is_action("ui_accept") or event.is_action("ui_cancel")):
		skip()
