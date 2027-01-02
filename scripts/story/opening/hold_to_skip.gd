class_name HoldToSkip
extends CanvasLayer
## "Skip" for a scene, that one press by mistake never sets off: it must be held down for HOLD seconds, while its
## bar fills. The button at the top right takes a finger or the mouse; B, Escape and Backspace do the same from a
## controller or a keyboard, and its words say which. A short press of those is `tapped` (the scene goes on a line, as
## cancel does in every talk). Says `skipped` once each time it is held to the end.
## With `rests` it goes out of sight after a while, over a film, and comes back with any key, touch or move of the mouse.

signal skipped
signal tapped

const HOLD: float = 1.0
## A press shorter than this is a tap.
const TAP: float = 0.3
const SIZE: Vector2 = Vector2(330.0, 84.0)
const GAP: float = 32.0
## Seconds in sight before it rests, and to fade.
const SEEN: float = 3.5
const FADE: float = 0.5
const WORDS: Dictionary[String, String] = {
	GameInput.CONTROLLER: "Hold %s to skip", GameInput.KEYBOARD: "Hold Esc to skip",
	GameInput.TOUCH: "Hold to skip", GameInput.MOUSE: "Hold to skip",
}

var button: Button
var label: Label
## How full the bar is (0 to 1).
var filled: float = 0.0
var rests: bool = false
var _seen: float = 0.0
var _bar: HudSlab
var _held: float = -1.0
var _by_key: bool = false


func _init() -> void:
	name = "HoldToSkip"
	layer = 47
	button = Button.new()
	button.name = "Skip"
	button.focus_mode = Control.FOCUS_NONE
	button.custom_minimum_size = SIZE
	button.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	button.offset_left = -GAP - SIZE.x
	button.offset_right = -GAP
	button.offset_top = GAP
	button.offset_bottom = GAP + SIZE.y
	for state: String in ["normal", "hover", "pressed", "focus", "disabled", "hover_pressed"]:
		button.add_theme_stylebox_override(state, StyleBoxEmpty.new())
	button.button_down.connect(_press.bind(false))
	button.button_up.connect(_let_go)
	add_child(button)
	_bar = HudSlab.make(Color(TextLook.TOP, 0.84), Color(TextLook.LOW, 0.84))
	_bar.name = "Bar"
	_bar.rim(Color(TextLook.RIM, 0.75), 3.0)
	button.add_child(_bar)
	label = Label.new()
	label.name = "Words"
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	label.set_anchors_preset(Control.PRESET_FULL_RECT)
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.add_theme_font_size_override("font_size", 28)
	label.add_theme_color_override("font_color", GameTheme.CREAM)
	button.add_child(label)


func _ready() -> void:
	GameInput.of(self).kind_changed.connect(func(_kind: String) -> void: _say())
	GameInput.of(self).buttons_changed.connect(_say)
	_say()
	_fill(0.0)


func _say() -> void:
	if not is_inside_tree():
		return
	label.text = str(WORDS.get(GameInput.of(self).last_kind, WORDS[GameInput.TOUCH])).replace("%s", PadLayout.name_of("b"))


func _press(by_key: bool) -> void:
	_held = 0.0
	_by_key = by_key


func _let_go() -> void:
	var was: float = _held
	_held = -1.0
	_fill(0.0)
	if _by_key and was >= 0.0 and was < TAP:
		tapped.emit()


func _fill(share: float) -> void:
	filled = share
	# Gold paint runs across it.
	_bar.paint(Color(TextLook.GOLD, 0.95) if share > 0.0 else Color.TRANSPARENT, share * 1.15)


func _process(delta: float) -> void:
	_seen = _seen + delta if rests and _held < 0.0 else 0.0
	button.modulate.a = clampf((SEEN + FADE - _seen) / FADE, 0.0, 1.0)
	if _held < 0.0:
		return
	_held += delta
	_fill(clampf(_held / HOLD, 0.0, 1.0))
	if _held >= HOLD:
		_held = -1.0
		_fill(0.0)
		skipped.emit()


## Cancel belongs to this while the scene plays.
func _input(event: InputEvent) -> void:
	_seen = 0.0
	if not visible or not event.is_action("ui_cancel"):
		return
	get_viewport().set_input_as_handled()
	if event.is_echo():
		return
	if event.is_pressed():
		_press(true)
	elif _by_key:
		_let_go()
