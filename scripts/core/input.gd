class_name GameInput
extends Node
## Autoload "Controls": one way to read input on all three devices (iPad touch, ROG Ally controller and
## touch, PC mouse, keyboard and controller).
## - Screens use the actions below, never raw keys or buttons: ui_accept opens, ui_cancel goes back,
##   ui_left/right/up/down move the highlight. Buttons get taps and clicks on their own.
## - `device` is "ipad", "rog" or "pc", for the few places that must differ.
## - `last_kind` says what the player used last ("touch", "mouse", "keyboard", "controller").
## - `buttons_changed`: a controller's buttons are the player's own (PadLayout). The triggers come as buttons too.
## The actions live in project.godot; tools/write_input_map.gd writes them there from ACTIONS.

signal kind_changed(kind: String)
## The controller's buttons are others now, or look different: another family of controller, another player, a change on
## the Controls page (PadLayout). What shows a button shows it anew.
signal buttons_changed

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
## A trigger is a button that goes down when it is pulled this far, and up again under the second number.
const TRIGGER_DOWN: float = 0.5
const TRIGGER_UP: float = 0.35

var device: String = PC
var last_kind: String = ""
## What the system says of a controller: (device) -> {"name", "maker", "product"}. Tests put theirs here.
var tell_pad: Callable = _ask_system
## The controller used last (-1 none yet).
var pad: int = -1
## "device axis" of the triggers seen so far -> whether each is down.
var _triggers: Dictionary[Vector2i, bool] = {}


## The running "Controls" autoload. Use this rather than the bare name Controls: scene builders and
## tests run as scripts where autoload names do not compile.
static func of(node: Node) -> GameInput:
	return node.get_node("/root/Controls") as GameInput


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	device = detect_device()
	last_kind = TOUCH if device == IPAD else MOUSE
	Input.joy_connection_changed.connect(_on_pad_connected)
	GameSave.of(self).loaded.connect(read_buttons)
	var there: Array[int] = Input.get_connected_joypads()
	if not there.is_empty():
		_meet(there[0])
	read_buttons()


## The buttons of the player whose save is open now.
func read_buttons() -> void:
	PadLayout.read(GameSave.of(self).get_field(PadLayout.FIELD))
	use_buttons()


## PadLayout changed: the actions get their buttons, and the screens show them.
func use_buttons() -> void:
	PadLayout.fit()
	buttons_changed.emit()


static func _ask_system(id: int) -> Dictionary:
	if not Input.get_connected_joypads().has(id):
		return {}
	var info: Dictionary = Input.get_joy_info(id)
	return {"name": "%s %s" % [Input.get_joy_name(id), info.get("raw_name", "")], "maker": str(info.get("vendor_id", 0)).to_int(), "product": str(info.get("product_id", 0)).to_int()}


func _on_pad_connected(id: int, connected: bool) -> void:
	if connected:
		_meet(id)
		return
	for trigger: Vector2i in _triggers.keys():
		if trigger.x == id:
			_move_trigger(trigger, 0.0)
			_triggers.erase(trigger)
	if id != pad:
		return
	pad = -1
	var left: Array[int] = Input.get_connected_joypads()
	if not left.is_empty():
		_meet(left[0])


## The controller `id` is the one in use. True when that changed what a button does (another family, with other changes).
func _meet(id: int) -> bool:
	if id == pad:
		return false
	pad = id
	var about: Dictionary = tell_pad.call(id)
	var family: String = PadLayout.family_of(str(about.get("name", "")).strip_edges(), int(about.get("maker", 0)))
	var ps4: bool = PadLayout.is_ps4(str(about.get("name", "")), int(about.get("product", 0)))
	if family == PadLayout.seen and ps4 == PadLayout.seen_ps4:
		return false
	var before: Dictionary = PadLayout.changes[PadLayout.family()]
	PadLayout.seen = family
	PadLayout.seen_ps4 = ps4
	var other: bool = before != PadLayout.changes[PadLayout.family()]
	use_buttons()
	return other


## The triggers as buttons (PadLayout.TRIGGER_LEFT and TRIGGER_RIGHT). Read here and not from their events: another screen
## may have kept those for itself, and a button that never came up again would stay down for good.
func _process(_delta: float) -> void:
	for id: int in Input.get_connected_joypads():
		for axis: JoyAxis in PadLayout.TRIGGERS.values():
			_triggers.get_or_add(Vector2i(id, axis), false)
	for trigger: Vector2i in _triggers:
		_move_trigger(trigger, Input.get_joy_axis(trigger.x, trigger.y as JoyAxis))


func _move_trigger(trigger: Vector2i, pull: float) -> void:
	var down: bool = pull >= (TRIGGER_UP if _triggers[trigger] else TRIGGER_DOWN)
	if down == _triggers[trigger]:
		return
	_triggers[trigger] = down
	var press := InputEventJoypadButton.new()
	press.device = trigger.x
	press.button_index = PadLayout.TRIGGER_LEFT if trigger.y == JOY_AXIS_TRIGGER_LEFT else PadLayout.TRIGGER_RIGHT
	press.pressed = down
	Input.parse_input_event(press)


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
	if event is InputEventJoypadMotion and PadLayout.TRIGGERS.values().has((event as InputEventJoypadMotion).axis):
		_triggers.get_or_add(Vector2i(event.device, (event as InputEventJoypadMotion).axis), false)
	if _uses_pad(event) and _meet(event.device):
		# Meant for the buttons this controller has: they count from the next press on.
		get_viewport().set_input_as_handled()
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


## A button pressed or a stick pushed: not one let go, nor a stick that only trembles.
static func _uses_pad(event: InputEvent) -> bool:
	if event.device < 0:
		return false
	return (event is InputEventJoypadButton and event.is_pressed()) \
			or (event is InputEventJoypadMotion and absf((event as InputEventJoypadMotion).axis_value) > STICK_DEADZONE)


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
