class_name PauseControls
extends VBoxContainer
## The pause menu's Controls page: what each button does in Story Mode, for the way the player plays
## now (GameInput.last_kind: touch, a mouse and keyboard, or a controller). It changes when they pick
## up another one.

## Way of playing -> [what you do, how] lines.
const LINES: Dictionary[String, Array] = {
	"touch": [
		["Walk and run", "The stick at the bottom left: push a little to walk, far to run"],
		["Bike", "The bike button"],
		["Talk, heal, shop", "The button that shows up"],
		["Pause", "The Pause button at the top"],
	],
	"keyboard": [
		["Walk and run", "W A S D or the arrow keys (hold Shift to walk)"],
		["Bike", "B"],
		["Talk, heal, Rip a pack", "Enter or Space"],
		["Shop", "E"],
		["Pause", "Escape"],
		["Back", "Escape or Backspace"],
	],
	"controller": [
		["Walk and run", "Left stick or d-pad (hold the left shoulder to walk)"],
		["Bike", "Y"],
		["Talk, heal, Rip a pack", "A"],
		["Shop", "X"],
		["Pause", "Start"],
		["Back", "B"],
	],
}
const TITLES: Dictionary[String, String] = {
	"touch": "Touch screen", "keyboard": "Keyboard and mouse", "controller": "Controller",
}

var menu: PauseMenu
var heading: Label
var list: GridContainer
var ok_button: Button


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
	add_theme_constant_override("separation", 16)
	heading = Label.new()
	heading.name = "Heading"
	heading.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	heading.add_theme_color_override("font_color", GameTheme.SUN)
	add_child(heading)
	list = GridContainer.new()
	list.name = "Lines"
	list.columns = 2
	list.add_theme_constant_override("h_separation", 32)
	list.add_theme_constant_override("v_separation", 14)
	list.size_flags_vertical = Control.SIZE_EXPAND_FILL
	add_child(list)
	ok_button = Button.new()
	ok_button.name = "Ok"
	ok_button.text = "OK"
	ok_button.custom_minimum_size = Vector2(320.0, 104.0)
	ok_button.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	ok_button.pressed.connect(menu.step_back)
	add_child(ok_button)
	GameInput.of(menu).kind_changed.connect(_on_kind_changed)
	refresh()


func _on_kind_changed(_kind: String) -> void:
	if is_inside_tree():
		refresh()


func refresh() -> void:
	var way: String = way_of(GameInput.of(menu).last_kind)
	heading.text = TITLES[way]
	for child: Node in list.get_children():
		list.remove_child(child)
		child.queue_free()
	for line: Array in LINES[way]:
		for i: int in 2:
			var l := Label.new()
			l.text = line[i]
			l.add_theme_font_size_override("font_size", 30)
			l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART if i == 1 else TextServer.AUTOWRAP_OFF
			l.size_flags_horizontal = Control.SIZE_EXPAND_FILL if i == 1 else Control.SIZE_FILL
			list.add_child(l)


func first_focus() -> Control:
	return ok_button
