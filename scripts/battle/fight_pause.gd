class_name FightPause
extends CanvasLayer
## Pause in a fight, from the controller: everything stands still, and the controller is drawn with what each button does
## in a fight (PadBoard). Any of Pause, Back and Pick goes on.

static func open(fight: BattleScreen) -> FightPause:
	var there: FightPause = fight.get_node_or_null("FightPause") as FightPause
	if there != null:
		return there
	var pause := FightPause.new()
	pause.name = "FightPause"
	pause.layer = 60
	pause.process_mode = Node.PROCESS_MODE_ALWAYS
	fight.add_child(pause)
	return pause


var go_on: Button
var board: PadBoard
## What had the highlight in the fight: it gets it back.
var _before: Control


func _ready() -> void:
	_before = get_viewport().gui_get_focus_owner()
	get_tree().paused = true
	MenuLook.sound(self, "open")
	var shade := ColorRect.new()
	shade.name = "Shade"
	shade.color = Color(MenuLook.NIGHT, 0.93)
	shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	shade.theme = MenuLook.theme()
	add_child(shade)
	var margin := MarginContainer.new()
	margin.set_anchors_preset(Control.PRESET_FULL_RECT)
	for side: String in ["left", "right", "top", "bottom"]:
		margin.add_theme_constant_override("margin_" + side, 40)
	shade.add_child(margin)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 20)
	margin.add_child(column)
	var title := Label.new()
	title.name = "Title"
	title.theme_type_variation = "HeadingLabel"
	title.text = "Paused"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	column.add_child(title)
	board = PadBoard.make(PadLayout.FIGHT, false)
	board.size_flags_vertical = Control.SIZE_EXPAND_FILL
	column.add_child(board)
	go_on = Button.new()
	go_on.name = "GoOn"
	go_on.text = "Go on"
	go_on.custom_minimum_size = Vector2(320.0, 88.0)
	go_on.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	go_on.pressed.connect(close)
	column.add_child(go_on)
	for side: Side in [SIDE_LEFT, SIDE_TOP, SIDE_RIGHT, SIDE_BOTTOM]:
		go_on.set_focus_neighbor(side, ^".")
	ScreenKit.focus_soon(go_on)


func close() -> void:
	if is_queued_for_deletion():
		return
	MenuLook.sound(self, "close")
	if _before != null and is_instance_valid(_before) and _before.is_visible_in_tree():
		ScreenKit.focus_soon(_before)
	queue_free()


func _exit_tree() -> void:
	get_tree().paused = false


## Nothing under it hears a button or a key.
func _input(event: InputEvent) -> void:
	if not (event is InputEventKey or event is InputEventJoypadButton):
		return
	if event.is_echo() or not event.is_pressed():
		return
	if event.is_action_pressed(FightButtons.PAUSE) or event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		close()
