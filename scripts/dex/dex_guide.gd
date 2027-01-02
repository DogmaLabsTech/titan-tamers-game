class_name DexGuide
extends Control
## The Titan-dex's guide along the foot of a titan's page: Glim (DexGlim) beside a sheet of paper with what it says. It says it
## aloud, sentence by sentence (DexTalk), the word it is at lit up, so a child can read along; the game's music goes down
## meanwhile. The button says it again, or stops it.

## It has said everything (not when it was stopped).
signal finished

const GLIM: float = 236.0
## Where the paper starts, under Glim's side.
const PAPER_LEFT: float = 168.0
const TALL: float = 172.0
const BIGGEST: int = 32
## Words smaller than this are not shown: what it says next then waits for a sheet of its own.
const LEAST: int = 28
## Seconds between two sentences.
const REST: float = 0.24
## How loud the music is meanwhile (a share of full).
const MUSIC: float = 0.35
const LIT: Color = Color(1.0, 0.80, 0.22, 0.85)
const TO_COME: Color = Color(0.42, 0.43, 0.54)
const AGAIN: String = "Again"
const STOP: String = "Stop"

var glim: DexGlim
var words: RichTextLabel
var button: Button
var player: AudioStreamPlayer
var _lines: Array[DexTalk.Line] = []
var _said: PackedStringArray = []
## The number of the first word of each line, and which sheet it is on.
var _firsts: PackedInt32Array = []
var _sheets: PackedInt32Array = []
var _now: int = -1
var _at: float = 0.0
var _wait: float = 0.0
var _word: int = -1


func _init() -> void:
	name = "Guide"
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _ready() -> void:
	var paper := PanelContainer.new()
	paper.name = "Paper"
	paper.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	paper.offset_left = PAPER_LEFT
	var sheet := MenuLook.paper("bright").duplicate() as StyleBoxTexture
	sheet.content_margin_left = 66.0
	sheet.content_margin_right = 20.0
	sheet.content_margin_top = 12.0
	sheet.content_margin_bottom = 18.0
	paper.add_theme_stylebox_override("panel", sheet)
	paper.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(paper)
	var row := HBoxContainer.new()
	row.name = "Row"
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_theme_constant_override("separation", 18)
	paper.add_child(row)
	words = RichTextLabel.new()
	words.name = "Says"
	words.bbcode_enabled = true
	words.scroll_active = false
	words.mouse_filter = Control.MOUSE_FILTER_IGNORE
	words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	words.size_flags_vertical = Control.SIZE_EXPAND_FILL
	words.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	words.add_theme_font_override("normal_font", MenuLook.font())
	words.add_theme_color_override("default_color", MenuLook.INK)
	words.add_theme_color_override("font_shadow_color", Color.TRANSPARENT)
	words.add_theme_constant_override("outline_size", 0)
	words.add_theme_constant_override("line_separation", 5)
	words.resized.connect(_fit)
	row.add_child(words)
	button = Button.new()
	button.name = "Talk"
	button.text = AGAIN
	button.focus_mode = Control.FOCUS_ALL
	button.theme_type_variation = &"SunButton"
	button.custom_minimum_size = Vector2(136.0, 92.0)
	button.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	button.add_theme_font_size_override("font_size", 28)
	button.add_theme_stylebox_override("focus", DexLook.dark_ring())
	MenuLook.rounded_button(button)
	button.pressed.connect(_on_pressed)
	row.add_child(button)
	glim = DexGlim.new()
	glim.name = "Glim"
	add_child(glim)
	resized.connect(_place_glim)
	_place_glim()
	player = AudioStreamPlayer.new()
	player.name = "Voice"
	player.bus = GameAudio.VOICE_BUS
	add_child(player)
	set_process(false)


func _place_glim() -> void:
	glim.size = Vector2(GLIM, GLIM)
	glim.position = Vector2(-10.0, size.y - GLIM + 6.0)


## Says these lines, `after` seconds from now, in place of what it was saying.
func say(lines: Array[DexTalk.Line], after: float = 0.0) -> void:
	hush()
	_lines = lines
	_now = -1
	_sheets = []
	_said = []
	_firsts = []
	for line: DexTalk.Line in lines:
		_firsts.append(_said.size())
		_said.append_array(line.say.split(" ", false))
	_fit()
	_start(after)


func _start(after: float) -> void:
	_now = -1
	_at = 0.0
	_wait = after
	_word = -1
	_show_words(-1)
	if _lines.is_empty():
		return
	glim.talking = true
	button.text = STOP
	set_process(true)


## Stops talking; the words stay.
func hush() -> void:
	set_process(false)
	player.stop()
	glim.talking = false
	glim.mouth = 0
	button.text = AGAIN
	# (The sheet it was at stays.)
	_show_words(_said.size())


func is_talking() -> bool:
	return is_processing()


## Everything it says now, as it stands on the paper.
func text() -> String:
	return " ".join(_said)


## The number of the word it is at (-1: none).
func word() -> int:
	return _word if is_talking() else -1


func _on_pressed() -> void:
	if is_talking():
		hush()
	else:
		_start(0.0)


## The first and the last word (not with it) of the sheet that shows.
func _sheet_words() -> Vector2i:
	if _sheets.is_empty():
		return Vector2i(0, _said.size())
	var sheet: int = _sheets[clampi(_now, 0, _sheets.size() - 1)]
	var last: int = _sheets.rfind(sheet) + 1
	return Vector2i(_firsts[_sheets.find(sheet)], _firsts[last] if last < _firsts.size() else _said.size())


func _process(delta: float) -> void:
	# The music comes back by itself when nobody holds it down (GameAudio).
	var audio: GameAudio = GameAudio.of(self)
	audio.duck = minf(audio.duck, MUSIC)
	if _wait > 0.0:
		_wait -= delta
		glim.mouth = 0
		return
	if _now < 0:
		_begin(0)
	else:
		_at += delta
	var line: DexTalk.Line = _lines[_now]
	if player.playing:
		# The voice leads: what is seen goes along with what is heard.
		var heard: float = player.get_playback_position() + AudioServer.get_time_since_last_mix()
		if absf(heard - _at) > 0.12:
			_at = heard
	if _at >= line.seconds:
		glim.mouth = 0
		if _now + 1 >= _lines.size():
			hush()
			glim.smile()
			finished.emit()
			return
		if _at >= line.seconds + REST:
			_begin(_now + 1)
		return
	var beat: int = int(_at * DexTalk.mouths_a_second())
	glim.mouth = int(line.mouth[beat]) if beat < line.mouth.length() else 0
	var k: int = 0
	while k + 1 < line.starts.size() and line.starts[k + 1] <= _at:
		k += 1
	if _firsts[_now] + k != _word:
		_word = _firsts[_now] + k
		_show_words(_word)
		if line.voice.is_empty() and is_visible_in_tree():
			audio.sfx("text_blip", 1.25 + 0.05 * (_word * 3 % 5))


func _begin(which: int) -> void:
	_now = which
	_at = 0.0
	_size_words()
	_show_words(_word)
	player.stop()
	if not _lines[which].voice.is_empty():
		player.stream = load(_lines[which].voice) as AudioStream
		player.play()


## The words, the one at `lit` on a stroke of yellow, those to come paler. (-1: all to come, past the last: all said.)
func _show_words(lit: int) -> void:
	var shown: Vector2i = _sheet_words()
	words.text = _dressed(_said.slice(shown.x, shown.y), lit - shown.x)


## Shares the sentences out over as few sheets as they need, so the words are big enough on each.
func _fit() -> void:
	if words.size.x < 50.0 or _said.is_empty():
		return
	_sheets = []
	var sheet: int = 0
	var so_far: String = ""
	for line: DexTalk.Line in _lines:
		var more: String = (so_far + " " + line.say).strip_edges()
		if not so_far.is_empty() and _tall_at(more, LEAST) > words.size.y:
			sheet += 1
			more = line.say
		so_far = more
		_sheets.append(sheet)
	_size_words()
	_show_words(_word if is_talking() else _said.size())


## The words of the sheet that shows, as big as it has room for.
func _size_words() -> void:
	if words.size.x < 50.0 or _sheets.is_empty():
		return
	var shown: Vector2i = _sheet_words()
	var here: String = " ".join(_said.slice(shown.x, shown.y))
	var pixels: int = BIGGEST
	while pixels > MenuLook.SMALLEST and _tall_at(here, pixels) > words.size.y:
		pixels -= 1
	words.add_theme_font_size_override("normal_font_size", pixels)


## How tall the words get at this size: the label itself says it, with the words dressed as they will be. (The font's own
## sum for the bare sentence can come out a hair narrower, and then a whole line shorter.)
func _tall_at(what: String, pixels: int) -> float:
	words.add_theme_font_size_override("normal_font_size", pixels)
	words.text = _dressed(what.split(" ", false), -1)
	return words.get_content_height()


## The words with their colours: the one at `lit` on a stroke of yellow, those to come paler. Every word has a colour of its
## own, also the ones said, so that none moves when the light goes on to the next.
static func _dressed(some: PackedStringArray, lit: int) -> String:
	var parts: PackedStringArray = []
	for i: int in some.size():
		var one: String = "[color=#%s]%s[/color]" % [(TO_COME if i > lit else MenuLook.INK).to_html(false), some[i].replace("[", "[lb]")]
		parts.append("[bgcolor=#%s]%s[/bgcolor]" % [LIT.to_html(), one] if i == lit else one)
	return " ".join(parts)
