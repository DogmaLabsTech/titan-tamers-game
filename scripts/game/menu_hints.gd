class_name MenuHints
extends HBoxContainer
## The line at the bottom of the pause menu: for a controller or keyboard, the buttons that work here
## and what they do; for a finger or the mouse, one friendly sentence.

## Act -> the job (PadLayout) whose button does it on a controller, and the keys of a keyboard: [words, colour] each.
const CONTROLLER: Dictionary[String, String] = {
	"pick": "a", "back": "b", "before": "lb", "after": "rb", "buttons": "y", "dex": "x", "map": "view",
}
const KEYS: Dictionary[String, Array] = {
	"pick": [["Enter", MenuLook.PAPER]], "back": [["Esc", MenuLook.PAPER]],
	"before": [["Q", MenuLook.PAPER]], "after": [["E", MenuLook.PAPER]],
}


## What it shows now, to show it anew when the controller's buttons change.
var _kind: String = ""
var _acts: Array = []
var _tip: String = ""


static func make() -> MenuHints:
	var line := MenuHints.new()
	line.name = "Hints"
	line.alignment = BoxContainer.ALIGNMENT_CENTER
	line.mouse_filter = Control.MOUSE_FILTER_IGNORE
	line.add_theme_constant_override("separation", 10)
	line.custom_minimum_size = Vector2(0.0, 46.0)
	return line


func _ready() -> void:
	GameInput.of(self).buttons_changed.connect(func() -> void:
		if is_inside_tree() and not _kind.is_empty():
			show_for(_kind, _acts, _tip))


## acts: [[act, words], ...]. tip: the sentence for touch and mouse. kind: GameInput.last_kind.
func show_for(kind: String, acts: Array, tip: String) -> void:
	_kind = kind
	_acts = acts
	_tip = tip
	for child: Node in get_children():
		remove_child(child)
		child.queue_free()
	if kind != GameInput.CONTROLLER and kind != GameInput.KEYBOARD:
		add_child(MenuLook.light("Tip", tip, 25, Color(MenuLook.PAPER, 0.92)))
		return
	for i: int in acts.size():
		if i > 0:
			var gap := Control.new()
			gap.custom_minimum_size = Vector2(22.0, 0.0)
			gap.mouse_filter = Control.MOUSE_FILTER_IGNORE
			add_child(gap)
		var button: Control = glyph_for(kind, str(acts[i][0]))
		if button != null:
			add_child(button)
		add_child(MenuLook.light("Words%d" % i, str(acts[i][1]), 25, Color(MenuLook.PAPER, 0.92)))


## The button that does `act` on the device in use, null for a finger or the mouse.
static func glyph_for(kind: String, act: String) -> Control:
	if kind == GameInput.CONTROLLER:
		return PadGlyph.of_job(CONTROLLER[act], 40.0)
	if kind != GameInput.KEYBOARD or not KEYS.has(act):
		return null
	var look: Array = KEYS[act][0]
	return glyph(str(look[0]), look[1])


## One key of the keyboard.
static func glyph(text: String, colour: Color) -> PanelContainer:
	var dark: bool = colour.get_luminance() < 0.6
	var p: PanelContainer = MenuLook.pill("Button" + text, text, colour, Color.WHITE if dark else MenuLook.INK, 23)
	var s: StyleBoxFlat = p.get_theme_stylebox("panel") as StyleBoxFlat
	s.set_corner_radius_all(20 if dark else 9)
	s.border_color = colour.darkened(0.3)
	s.border_width_bottom = 4
	s.content_margin_left = 10.0
	s.content_margin_right = 10.0
	p.custom_minimum_size = Vector2(40.0, 40.0)
	p.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	(p.get_node("Words") as Label).vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	return p
