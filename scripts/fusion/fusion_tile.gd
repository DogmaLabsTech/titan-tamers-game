class_name FusionTile
extends Button
## One mix to choose in the Fusion Lab: the faces of the two that go in, a plus, an arrow and what comes out. What the
## player does not have shows as a dark outline, and the mix itself has a question mark until it has been made once.

const WIDE: Vector2 = Vector2(236.0, 178.0)

var mix: GameTitans.Titan
var faces: Array[MenuPortrait] = []
var name_label: Label
## Shown as the one the lab is about.
var chosen: bool = false:
	set(value):
		chosen = value
		_dress()
var _question: MarginContainer
var _windows: Array[Control] = []


static func make(titans: GameTitans, of_mix: GameTitans.Titan) -> FusionTile:
	var tile := FusionTile.new()
	tile.name = "Mix_" + of_mix.id
	tile.mix = of_mix
	tile._build(titans)
	return tile


func _build(titans: GameTitans) -> void:
	custom_minimum_size = WIDE
	material = MenuLook.painted(WIDE.y)
	mouse_filter = Control.MOUSE_FILTER_PASS  # a finger may start on it and drag the row
	var margin := MarginContainer.new()
	margin.name = "Inside"
	margin.set_anchors_preset(Control.PRESET_FULL_RECT)
	margin.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for side: String in ["left", "right"]:
		margin.add_theme_constant_override("margin_" + side, 12)
	margin.add_theme_constant_override("margin_top", 14)
	margin.add_theme_constant_override("margin_bottom", 12 + MenuLook.LIP)
	add_child(margin)
	var column := VBoxContainer.new()
	column.name = "Column"
	column.mouse_filter = Control.MOUSE_FILTER_IGNORE
	column.alignment = BoxContainer.ALIGNMENT_CENTER
	column.add_theme_constant_override("separation", 4)
	margin.add_child(column)
	var row := HBoxContainer.new()
	row.name = "Row"
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 3)
	column.add_child(row)
	var three: Array[GameTitans.Titan] = [titans.get_titan(mix.fused_from[0]), titans.get_titan(mix.fused_from[1]), mix]
	for i: int in 3:
		if i > 0:
			var sign: Label = MenuLook.rounded(MenuLook.ink("Sign%d" % i, ["+", "="][i - 1], 26, MenuLook.INK_SOFT))
			sign.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
			row.add_child(sign)
		var window := Control.new()
		window.name = ["Left", "Right", "Mix"][i]
		window.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		window.mouse_filter = Control.MOUSE_FILTER_IGNORE
		row.add_child(window)
		_windows.append(window)
		var face: MenuPortrait = MenuPortrait.make(three[i])
		face.set_anchors_preset(Control.PRESET_FULL_RECT)
		window.add_child(face)
		faces.append(face)
	_question = MenuLook.question(5)
	_windows[2].add_child(_question)
	name_label = MenuLook.ink("Name", "", 27)
	name_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	column.add_child(name_label)
	resized.connect(_fit_faces)
	focus_entered.connect(_dress)
	focus_exited.connect(_dress)
	mouse_entered.connect(_dress, CONNECT_DEFERRED)
	mouse_exited.connect(_dress)


## Four cards fit beside the button. Keep the faces nearly square on a narrow screen.
func _fit_faces() -> void:
	for window: Control in _windows:
		window.custom_minimum_size.y = minf(96.0, size.x * 0.26)


## `there`: whether the player has the left one, the right one and the mix.
func show_state(there: Array[bool]) -> void:
	for i: int in 3:
		faces[i].modulate = Color.WHITE if there[i] else Color(0.16, 0.20, 0.36, 0.55)
	_question.visible = not there[2]
	name_label.text = mix.name if there[2] else "???"


func _dress() -> void:
	if chosen:
		add_theme_stylebox_override("normal", MenuLook.paper("chosen"))
		add_theme_stylebox_override("hover", MenuLook.paper("chosen"))
	else:
		remove_theme_stylebox_override("normal")
		remove_theme_stylebox_override("hover")
	if is_visible_in_tree():
		MenuLook.swell(self, 1.02 if chosen or has_focus() else 1.0)
