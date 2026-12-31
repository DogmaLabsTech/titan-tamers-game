class_name PauseControls
extends VBoxContainer
## The pause menu's Controls page. With a controller it draws the one in use, every button with a label that says what it
## does in town, in a fight or in the menus (PadBoard), and the player changes buttons right there: pick a label, then
## press the button that should do that; the two trade places (PadLayout says why nothing gets lost by it). Each player
## keeps their own changes, in their save, one set for each kind of controller. For fingers and for the keyboard it lists
## what does what.
## It opens with what the player plays with; a controller taken up while it is open, or another one, is drawn at once.

## Way of playing -> [what you do, how] lines.
const LINES: Dictionary[String, Array] = {
	"touch": [
		["Walk and run", "The stick at the bottom left: push a little to walk, far to run"],
		["Look around", "Slide a finger over the picture"],
		["Bike", "The bike button"],
		["Talk, heal, shop", "The button that shows up"],
		["Pause", "The Pause button at the top"],
	],
	"keyboard": [
		["Walk and run", "W A S D or the arrow keys (hold Shift to walk)"],
		["Look around", "Hold a mouse button and move the mouse. C looks straight ahead"],
		["Talk, heal, Rip a pack", "Enter or Space"],
		["Shop", "E"],
		["Bike", "B"],
		["Your team", "T"],
		["Map", "M"],
		["Call your titan", "F"],
		["Wave", "V"],
		["What do I do next?", "G"],
		["Pause", "Escape"],
		["Back", "Escape or Backspace"],
	],
}
const WAYS: Array[Array] = [["controller", "Controller"], ["touch", "Touch screen"], ["keyboard", "Keyboard"]]
const LOOKS: Array[Array] = [[PadLayout.AUTO, "Auto"], [PadLayout.XBOX, "Xbox"], [PadLayout.PLAYSTATION, "PlayStation"]]
const FOUND: Dictionary[String, String] = {PadLayout.XBOX: "an Xbox style controller", PadLayout.PLAYSTATION: "a PlayStation controller"}
## Seconds it waits for the button that a job should go to.
const WAITS: float = 6.0
const NOT_SAVED: String = "This could not be saved.\nIt works until you close the game."

var menu: PauseMenu
## What it shows: "controller", "touch" or "keyboard".
var way: String = ""
var way_buttons: Dictionary[String, Button] = {}
var look_buttons: Dictionary[String, Button] = {}
var place_buttons: Dictionary[String, Button] = {}
var looks: HBoxContainer
var board: PadBoard
var list: GridContainer
var help: Label
var note: Label
var preset_button: Button
var ok_button: Button
## The button whose job is being moved ("" none), and how much longer it waits.
var waiting: String = ""
var _left: float = 0.0


static func make(of_menu: PauseMenu) -> PauseControls:
	var page := PauseControls.new()
	page.name = "ControlsPage"
	page.menu = of_menu
	page._build()
	return page


## The way of playing the page shows for a GameInput kind (a mouse counts as the keyboard).
static func way_of(kind: String) -> String:
	match kind:
		GameInput.TOUCH:
			return "touch"
		GameInput.CONTROLLER:
			return "controller"
	return "keyboard"


func _build() -> void:
	add_theme_constant_override("separation", 14)
	var top := HBoxContainer.new()
	top.name = "Top"
	top.add_theme_constant_override("separation", 10)
	add_child(top)
	for entry: Array in WAYS:
		way_buttons[entry[0]] = _choice(top, entry[0], entry[1], show_way.bind(entry[0]))
	var gap := Control.new()
	gap.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	gap.mouse_filter = Control.MOUSE_FILTER_IGNORE
	top.add_child(gap)
	looks = HBoxContainer.new()
	looks.name = "Looks"
	looks.add_theme_constant_override("separation", 10)
	top.add_child(looks)
	for entry: Array in LOOKS:
		look_buttons[entry[0]] = _choice(looks, entry[0], entry[1], pick_look.bind(entry[0]))
	board = PadBoard.make(PadLayout.TOWN, true)
	board.size_flags_vertical = Control.SIZE_EXPAND_FILL
	board.picked.connect(_on_picked)
	add_child(board)
	var places := HBoxContainer.new()
	places.name = "Places"
	places.alignment = BoxContainer.ALIGNMENT_CENTER
	places.add_theme_constant_override("separation", 10)
	board.above.add_child(places)
	for entry: Array in PadLayout.PLACES:
		place_buttons[entry[0]] = _choice(places, entry[0], entry[1], show_place.bind(entry[0]))
	help = _said("Help", MenuLook.PAPER_BRIGHT)
	board.below.add_child(help)
	# As tall whatever they say, so that the drawing never jumps.
	board.below.custom_minimum_size = Vector2(0.0, 104.0)
	list = GridContainer.new()
	list.name = "Lines"
	list.columns = 2
	list.add_theme_constant_override("h_separation", 32)
	list.add_theme_constant_override("v_separation", 8)
	list.size_flags_vertical = Control.SIZE_EXPAND_FILL
	add_child(list)
	note = _said("Note", MenuLook.SUN)
	board.below.add_child(note)
	var low := HBoxContainer.new()
	low.name = "Low"
	low.alignment = BoxContainer.ALIGNMENT_CENTER
	low.add_theme_constant_override("separation", 20)
	add_child(low)
	preset_button = Button.new()
	preset_button.name = "Preset"
	preset_button.text = "Put all buttons back"
	preset_button.custom_minimum_size = Vector2(400.0, 80.0)
	preset_button.pressed.connect(put_back)
	low.add_child(preset_button)
	ok_button = Button.new()
	ok_button.name = "Ok"
	ok_button.text = "OK"
	ok_button.custom_minimum_size = Vector2(260.0, 80.0)
	ok_button.pressed.connect(menu.step_back)
	low.add_child(ok_button)
	GameInput.of(menu).kind_changed.connect(_on_kind_changed)
	GameInput.of(menu).buttons_changed.connect(_on_buttons_changed)
	var kind: String = GameInput.of(menu).last_kind
	# A finger on a handheld with a controller of its own still gets the controller: the tabs have the rest.
	show_way("controller" if not Input.get_connected_joypads().is_empty() else way_of(kind))


## One of a few to choose from, the chosen one yellow.
func _choice(row: HBoxContainer, id: String, words: String, on_pick: Callable) -> Button:
	var b := Button.new()
	b.name = id.to_pascal_case()
	b.text = words
	b.toggle_mode = true
	b.custom_minimum_size = Vector2(0.0, 60.0)
	b.add_theme_font_size_override("font_size", 25)
	b.pressed.connect(on_pick)
	row.add_child(b)
	return b


func _said(node_name: String, colour: Color) -> Label:
	var l: Label = MenuLook.light(node_name, "", MenuLook.SMALL, colour)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	# Its lines are broken by hand: a label that wraps by itself is very tall for a moment each time it comes, and pushes
	# the drawing off the page.
	return l


func show_way(which: String) -> void:
	_stop_waiting()
	way = which
	_tell("")
	refresh()


func show_place(which: String) -> void:
	_stop_waiting()
	_tell("")
	board.show_place(which)
	refresh()


## The pictures of one kind of controller whatever is plugged in, or (PadLayout.AUTO) of the one in use.
func pick_look(which: String) -> void:
	_stop_waiting()
	if PadLayout.look != which:
		PadLayout.look = which
		_keep()
	refresh()


## All buttons of this controller back to where they were at first.
func put_back() -> void:
	_stop_waiting()
	PadLayout.reset()
	_keep()
	if note.text.is_empty():
		_tell("All buttons are back.")
	ScreenKit.focus_soon(ok_button)


## Writes the player's buttons into their save, and gives them to the game.
func _keep() -> void:
	_tell("")
	GameInput.of(menu).use_buttons()
	var save: GameSave = menu.party.save
	if PadLayout.is_plain() and save.get_field(PadLayout.FIELD) == null:
		return
	if menu.party.persist_with(func(to: GameSave) -> void: to.set_field(PadLayout.FIELD, PadLayout.to_dict())) != OK:
		_tell(NOT_SAVED)


func _on_kind_changed(kind: String) -> void:
	if not is_inside_tree():
		return
	# A finger or the mouse may be at work on the controller's page: that stays. A controller always gets its own.
	if kind == GameInput.CONTROLLER or way != "controller":
		if way != way_of(kind):
			show_way(way_of(kind))


func _on_buttons_changed() -> void:
	if not waiting.is_empty() and not PadLayout.buttons().has(waiting):
		_stop_waiting()
	if is_inside_tree():
		refresh()


func refresh() -> void:
	var pad: bool = way == "controller"
	for id: String in way_buttons:
		way_buttons[id].set_pressed_no_signal(id == way)
	for id: String in look_buttons:
		look_buttons[id].set_pressed_no_signal(id == PadLayout.look)
	for id: String in place_buttons:
		place_buttons[id].set_pressed_no_signal(id == board.place)
	board.visible = pad
	looks.visible = pad
	list.visible = not pad
	preset_button.visible = pad and PadLayout.is_changed()
	_say_help()
	board.refresh()
	for child: Node in list.get_children():
		list.remove_child(child)
		child.queue_free()
	if not pad:
		for line: Array in LINES[way]:
			for i: int in 2:
				var l := Label.new()
				l.text = line[i]
				l.add_theme_font_size_override("font_size", 27)
				l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART if i == 1 else TextServer.AUTOWRAP_OFF
				l.size_flags_horizontal = Control.SIZE_EXPAND_FILL if i == 1 else Control.SIZE_FILL
				list.add_child(l)
	_link.call_deferred()


## What came of it, in place of the help ("" the help again).
func _tell(words: String) -> void:
	note.text = words
	_say_help()


func _say_help() -> void:
	help.visible = note.text.is_empty()
	note.visible = not help.visible
	if not waiting.is_empty():
		help.text = "Now press the button for\n\"%s\"  (%d)" % [PadLayout.does(waiting, board.place), ceili(_left)]
		return
	match board.place:
		PadLayout.TOWN:
			var ahead: String = PadLayout.name_of("rs")
			if PadLayout.button_of("rs") == "rs" and PadLayout.family() == PadLayout.XBOX:
				ahead = "it in"
			help.text = "Look around: push the right stick.\nPress %s to look straight ahead again.\nPick a label to change its button." % ahead
		PadLayout.FIGHT:
			help.text = "Pick a label to change its button.\nIt trades places with the one you press."
		_:
			help.text = "Pick a label to change its button.\nIt trades places with the one you press."


static func _capital(words: String) -> String:
	return words.left(1).to_upper() + words.substr(1)


## The highlight's way between the rows: tabs, places, labels, the lowest row.
func _link() -> void:
	if not is_inside_tree() or way != "controller":
		return
	var lowest: Button = preset_button if preset_button.visible else ok_button
	var town: Button = place_buttons[PadLayout.TOWN]
	var menus: Button = place_buttons[PadLayout.MENU]
	for id: String in way_buttons:
		way_buttons[id].focus_neighbor_bottom = way_buttons[id].get_path_to(board.end_of(0, false))
	for id: String in look_buttons:
		look_buttons[id].focus_neighbor_bottom = look_buttons[id].get_path_to(board.end_of(1, false))
	for id: String in place_buttons:
		var b: Button = place_buttons[id]
		b.focus_neighbor_top = b.get_path_to(way_buttons["controller"])
		b.focus_neighbor_bottom = b.get_path_to(board.tags[PadLayout.TOUCH] if board.tags.has(PadLayout.TOUCH) else lowest)
	town.focus_neighbor_left = town.get_path_to(board.end_of(0, false))
	menus.focus_neighbor_right = menus.get_path_to(board.end_of(1, false))
	for side: int in 2:
		var first: Button = board.end_of(side, false)
		first.focus_neighbor_top = first.get_path_to(way_buttons["controller"] if side == 0 else look_buttons[PadLayout.AUTO])
		first.set_focus_neighbor(SIDE_RIGHT if side == 0 else SIDE_LEFT, first.get_path_to(town if side == 0 else menus))
		var last: Button = board.end_of(side, true)
		last.focus_neighbor_bottom = last.get_path_to(lowest if side == 0 else ok_button)
	if board.tags.has(PadLayout.TOUCH):
		var touch: Button = board.tags[PadLayout.TOUCH]
		touch.focus_neighbor_top = touch.get_path_to(town)
		touch.focus_neighbor_bottom = touch.get_path_to(lowest)
	preset_button.focus_neighbor_top = preset_button.get_path_to(board.end_of(0, true))
	ok_button.focus_neighbor_top = ok_button.get_path_to(board.end_of(1, true))


func first_focus() -> Control:
	return ok_button


func acts() -> Array:
	return [["pick", "Pick"], ["back", "Back"]]


func tip() -> String:
	return "Tap a label, then the one to trade with." if way == "controller" else ""


## B while it waits for a button is that button (_input); Escape and the Back button only stop the waiting.
func cancel_step() -> bool:
	if waiting.is_empty():
		return false
	_stop_waiting()
	return true


# --- changing a button ---------------------------------------------------------------------------

## A label was picked: the first one waits for a button, a second one (a finger, the mouse) is that button.
func _on_picked(button: String) -> void:
	if not waiting.is_empty():
		_trade(button)
		return
	waiting = button
	_left = WAITS
	_tell("")
	MenuLook.sound(self, "tap")
	board.picture.looked_at = button
	_say_help()


func _stop_waiting() -> void:
	if waiting.is_empty():
		return
	waiting = ""
	_say_help()


## `button` gets the job of the one that waits, and gives its own for it.
func _trade(button: String) -> void:
	var from: String = waiting
	_stop_waiting()
	if button == from:
		_tell("Nothing changed.")
		return
	var problem: String = PadLayout.swap(from, button)
	if not problem.is_empty():
		MenuLook.sound(self, "no")
		_tell(problem)
		return
	_keep()
	MenuLook.sound(self, "heal")
	if note.text.is_empty():
		_tell("%s: %s\n%s: %s" % [_capital(PadLayout.button_name(button)), PadLayout.does(button, board.place),
				_capital(PadLayout.button_name(from)), PadLayout.does(from, board.place)])
	if GameInput.of(self).wants_highlight():
		ScreenKit.focus_soon(board.tags[button])


func _process(delta: float) -> void:
	if waiting.is_empty():
		return
	var said: int = ceili(_left)
	_left -= delta
	if _left <= 0.0:
		_stop_waiting()
	elif ceili(_left) != said:
		_say_help()


## While it waits every button of the controller is an answer, and does nothing else.
func _input(event: InputEvent) -> void:
	if waiting.is_empty() or not event is InputEventJoypadButton or not is_visible_in_tree():
		return
	get_viewport().set_input_as_handled()
	if not event.is_pressed():
		return
	var button: Variant = PadLayout.CODES.find_key((event as InputEventJoypadButton).button_index)
	if button != null and PadLayout.buttons().has(button):
		_trade(button)
