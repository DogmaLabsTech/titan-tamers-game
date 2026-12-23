class_name BinderOverlay
extends CanvasLayer
## The card binder over Benny's shop (the "My binder" button on the end panel): the pause menu's
## paper look, a Close button and the binder (CardBinder). Cancel (B, Escape, Backspace) closes the big card
## first, then the binder; the shop below takes no input meanwhile.

signal closed

const FRAME_MARGIN: float = 30.0

var binder: CardBinder
var close_button: Button
var dim: ColorRect
var _focus_before: Control


static func open_over(screen: Control) -> BinderOverlay:
	var overlay := BinderOverlay.new()
	overlay.name = "BinderOverlay"
	overlay._focus_before = screen.get_viewport().gui_get_focus_owner()
	overlay._build(GameSave.of(screen), GameTitans.of(screen))
	screen.add_child(overlay)
	return overlay


func _build(save: GameSave, titans: GameTitans) -> void:
	layer = 20
	dim = ColorRect.new()
	dim.name = "Dim"
	dim.color = Color(0.09, 0.05, 0.12, 0.84)
	dim.theme = MenuLook.theme()
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	dim.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(dim)
	var frame := PanelContainer.new()
	frame.name = "Frame"
	frame.add_theme_stylebox_override("panel", StyleBoxEmpty.new())
	frame.set_anchors_preset(Control.PRESET_FULL_RECT)
	for side: Side in [SIDE_LEFT, SIDE_TOP]:
		frame.set_offset(side, FRAME_MARGIN)
	for side: Side in [SIDE_RIGHT, SIDE_BOTTOM]:
		frame.set_offset(side, -FRAME_MARGIN)
	dim.add_child(frame)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 16)
	frame.add_child(column)
	var top := HBoxContainer.new()
	top.add_theme_constant_override("separation", 24)
	column.add_child(top)
	close_button = Button.new()
	close_button.name = "Close"
	close_button.text = "Close"
	close_button.custom_minimum_size = Vector2(220.0, 96.0)
	close_button.pressed.connect(close)
	top.add_child(close_button)
	var title := Label.new()
	title.name = "Title"
	title.text = "Card binder"
	title.theme_type_variation = "HeadingLabel"
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	top.add_child(title)
	# Keeps the title in the middle.
	var balance := Control.new()
	balance.custom_minimum_size = Vector2(220.0, 0.0)
	top.add_child(balance)
	var holder := Control.new()
	holder.name = "Pages"
	holder.size_flags_vertical = Control.SIZE_EXPAND_FILL
	column.add_child(holder)
	binder = CardBinder.make(save, titans, close_button)
	holder.add_child(binder)
	binder.pages_changed.connect(_point_close_down)
	_point_close_down()
	close_button.focus_neighbor_left = NodePath(".")
	close_button.focus_neighbor_top = NodePath(".")
	close_button.focus_neighbor_right = NodePath(".")


## d-pad down from Close goes to the binder's first card (or the big card's Close): again after every
## page turn, as the cards are new buttons then.
func _point_close_down() -> void:
	close_button.focus_neighbor_bottom = close_button.get_path_to(binder.first_focus())


func _ready() -> void:
	if GameInput.of(self).wants_highlight():
		ScreenKit.focus_soon(binder.first_focus())


func _process(_delta: float) -> void:
	# The shop below gives its pack the highlight on a first key or button press; while the binder is
	# up the highlight belongs here.
	var focus: Control = get_viewport().gui_get_focus_owner()
	if focus != null and not dim.is_ancestor_of(focus):
		binder.first_focus().grab_focus()
	elif focus == null and GameInput.of(self).wants_highlight():
		binder.first_focus().grab_focus()


func _unhandled_input(event: InputEvent) -> void:
	# The shop below must not see a key or button while the binder is up.
	if event.is_action_pressed("ui_cancel") and not event.is_echo():
		if not binder.cancel_step():
			close()
	elif not event.is_action("ui_accept"):
		return
	get_viewport().set_input_as_handled()


func close() -> void:
	if is_queued_for_deletion():
		return
	queue_free()
	closed.emit()
	if _focus_before != null and is_instance_valid(_focus_before) and GameInput.of(self).wants_highlight():
		ScreenKit.focus_soon(_focus_before)
