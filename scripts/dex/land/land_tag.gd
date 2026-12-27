class_name LandTag
extends Button
## A titan in Glimmerland to press: a clear button over it that goes where it goes, with its name over its head, and a little flag
## when it is on the team. Picked (the highlight, or the mouse over it) its name stands on a plate with its level.

## The smallest a finger has to hit (pixels).
const LEAST: Vector2 = Vector2(110.0, 110.0)
const HEAD_ROOM: float = 52.0

var titan: LandTitan
var picked: bool = false
var _plate: PanelContainer
var _flag: TextureRect
var _name: Label
var _level: Label
var _bare: StyleBoxEmpty
var _dressed: StyleBoxFlat


static func make(of_titan: LandTitan, on_team: bool) -> LandTag:
	var tag := LandTag.new()
	tag.name = "Tag_" + of_titan.fighter.uid.validate_node_name()
	tag.titan = of_titan
	tag._build()
	tag.show_team(on_team)
	return tag


func _build() -> void:
	focus_mode = Control.FOCUS_ALL
	# (A finger may start on a titan and swipe on to the next place.)
	mouse_filter = Control.MOUSE_FILTER_PASS
	mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	_bare = StyleBoxEmpty.new()
	for state: String in ["normal", "hover", "pressed", "focus", "disabled", "hover_pressed"]:
		add_theme_stylebox_override(state, _bare)
	_dressed = TeamLook.face(Color(TeamLook.NIGHT, 0.82), 20, TeamLook.SUN, 4)
	for box: StyleBox in [_dressed, _bare]:
		box.content_margin_left = 14.0
		box.content_margin_right = 14.0
		box.content_margin_top = 3.0
		box.content_margin_bottom = 3.0
	_plate = PanelContainer.new()
	_plate.name = "Plate"
	_plate.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_plate.set_anchors_preset(Control.PRESET_CENTER_TOP)
	_plate.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_plate.offset_top = 0.0
	add_child(_plate)
	var row := HBoxContainer.new()
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_theme_constant_override("separation", 8)
	_plate.add_child(row)
	_flag = TeamLook.picture("flag", 28.0)
	row.add_child(_flag)
	_name = TeamLook.light("Name", titan.fighter.title(), 25)
	row.add_child(_name)
	_level = TeamLook.light("Level", "Level %d" % titan.fighter.level, 25, TeamLook.SUN)
	row.add_child(_level)
	pick(false)


func show_team(on: bool) -> void:
	_flag.visible = on


func pick(on: bool) -> void:
	picked = on
	_level.visible = on
	_plate.add_theme_stylebox_override("panel", _dressed if on else _bare)
	_plate.reset_size()
	if on:
		titan.greet()


## Lies over its titan, as `camera` sees it.
func follow(camera: Camera3D) -> void:
	var foot: Vector2 = camera.unproject_position(titan.position)
	var head: Vector2 = camera.unproject_position(titan.position + Vector3(0.0, titan.tall, 0.0))
	var tall: float = maxf(foot.y - head.y, 1.0)
	var box: Vector2 = Vector2(tall * 0.95, tall + HEAD_ROOM + 10.0).max(LEAST)
	size = box
	position = Vector2(foot.x - box.x / 2.0, foot.y + 10.0 - box.y).round()
