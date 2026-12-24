class_name GameInput
extends Node
## Autoload "Controls": one way to read input on all three devices (iPad touch, ROG Ally controller and
## touch, PC mouse, keyboard and controller).
## - Screens use the actions below, never raw keys or buttons: ui_accept opens, ui_cancel goes back,
##   ui_left/right/up/down move the highlight. Buttons get taps and clicks on their own.
## - `device` is "ipad", "rog" or "pc", for the few places that must differ.
## - `last_kind` says what the player used last ("touch", "mouse", "keyboard", "controller").
## The actions live in project.godot; tools/write_input_map.gd writes them there from ACTIONS.

signal kind_changed(kind: String)

const IPAD: String = "ipad"
const ROG: String = "rog"
const PC: String = "pc"
const TOUCH: String = "touch"
const MOUSE: String = "mouse"
const KEYBOARD: String = "keyboard"
const CONTROLLER: String = "controller"

## Action -> its keys and controller buttons/stick directions. A stick entry is [axis, direction].
const ACTIONS: Dictionary[String, Dictionary] = {
	"ui_accept": {"keys": [KEY_ENTER, KEY_KP_ENTER, KEY_SPACE], "buttons": [JOY_BUTTON_A], "axes": []},
	"ui_cancel": {"keys": [KEY_ESCAPE, KEY_BACKSPACE], "buttons": [JOY_BUTTON_B], "axes": []},
	"ui_left": {"keys": [KEY_LEFT], "buttons": [JOY_BUTTON_DPAD_LEFT], "axes": [[JOY_AXIS_LEFT_X, -1.0]]},
	"ui_right": {"keys": [KEY_RIGHT], "buttons": [JOY_BUTTON_DPAD_RIGHT], "axes": [[JOY_AXIS_LEFT_X, 1.0]]},
	"ui_up": {"keys": [KEY_UP], "buttons": [JOY_BUTTON_DPAD_UP], "axes": [[JOY_AXIS_LEFT_Y, -1.0]]},
	"ui_down": {"keys": [KEY_DOWN], "buttons": [JOY_BUTTON_DPAD_DOWN], "axes": [[JOY_AXIS_LEFT_Y, 1.0]]},
}
const STICK_DEADZONE: float = 0.5

var device: String = PC
var last_kind: String = ""


## The running "Controls" autoload. Use this rather than the bare name Controls: scene builders and
## tests run as scripts where autoload names do not compile.
static func of(node: Node) -> GameInput:
	return node.get_node("/root/Controls") as GameInput


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	device = detect_device()
	last_kind = TOUCH if device == IPAD else MOUSE


## Which of the three devices this is. `-- --device=rog` on the command line overrides it (tests,
## screenshots).
static func detect_device(args: PackedStringArray = OS.get_cmdline_user_args()) -> String:
	for arg: String in args:
		if arg.begins_with("--device="):
			var forced: String = arg.trim_prefix("--device=")
			if forced in [IPAD, ROG, PC]:
				return forced
	if OS.has_feature("ios"):
		return IPAD
	# A ROG Ally is only recognised under Linux; with another
	# system on it, pass --device=rog.
	if OS.get_name() == "Linux":
		var product: String = FileAccess.get_file_as_string("/sys/class/dmi/id/product_name")
		if product.contains("ROG Ally"):
			return ROG
	return PC


## Builds the input events for one action from ACTIONS (used by tools/write_input_map.gd and the tests).
static func events_for(action: String) -> Array[InputEvent]:
	var spec: Dictionary = ACTIONS[action]
	var events: Array[InputEvent] = []
	for key: int in spec["keys"]:
		var k := InputEventKey.new()
		k.physical_keycode = key as Key
		events.append(k)
	for button: int in spec["buttons"]:
		var b := InputEventJoypadButton.new()
		b.button_index = button as JoyButton
		b.device = -1
		events.append(b)
	for axis: Array in spec["axes"]:
		var m := InputEventJoypadMotion.new()
		m.axis = int(axis[0]) as JoyAxis
		m.axis_value = float(axis[1])
		m.device = -1
		events.append(m)
	return events


## True when the player is using buttons (controller or keyboard), so screens show the highlight.
## With touch or a mouse there is nothing to highlight: the finger or pointer is the selection.
func wants_highlight() -> bool:
	return last_kind == CONTROLLER or last_kind == KEYBOARD


func _input(event: InputEvent) -> void:
	# Touch made from a mouse click (and the reverse) is a copy, not what the player used.
	if event.device == InputEvent.DEVICE_ID_EMULATION:
		return
	var kind: String = last_kind
	if event is InputEventScreenTouch or event is InputEventScreenDrag:
		kind = TOUCH
	elif event is InputEventMouseButton or event is InputEventMouseMotion:
		kind = MOUSE
	elif event is InputEventKey:
		kind = KEYBOARD
	elif event is InputEventJoypadButton:
		kind = CONTROLLER
	elif event is InputEventJoypadMotion and absf((event as InputEventJoypadMotion).axis_value) > STICK_DEADZONE:
		kind = CONTROLLER
	if kind != last_kind:
		last_kind = kind
		kind_changed.emit(kind)
	if event is InputEventKey and event.is_pressed() and (event as InputEventKey).physical_keycode == KEY_BACKSPACE:
		_rub_out()
	if _is_pointer_release(event):
		# Godot gives a pressed button the focus, which draws the controller ring. A finger or
		# mouse needs no ring, so take it away when the press ends and the button has acted on it
		# (taking it during the press would cancel the tap). Text fields keep their focus.
		_drop_button_focus.call_deferred()


## Backspace in the text field being typed in. It is ui_cancel too, and a LineEdit stops typing on that before it looks
## at Backspace, so the letter is deleted here and the key goes no further (nothing goes back). B and Escape do.
func _rub_out() -> void:
	var field := get_viewport().gui_get_focus_owner() as LineEdit
	if field == null or not field.is_editing():
		return
	if field.has_selection():
		field.delete_text(field.get_selection_from_column(), field.get_selection_to_column())
		field.deselect()
	else:
		field.delete_char_at_caret()
	get_viewport().set_input_as_handled()


func _is_pointer_release(event: InputEvent) -> bool:
	return (event is InputEventScreenTouch or event is InputEventMouseButton) and not event.is_pressed()


func _drop_button_focus() -> void:
	var viewport: Viewport = get_viewport()
	if viewport != null and viewport.gui_get_focus_owner() is BaseButton and not wants_highlight():
		viewport.gui_release_focus()
