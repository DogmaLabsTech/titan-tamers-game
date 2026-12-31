class_name QuestNote
extends CanvasLayer
## The little card at the top of the screen when a secret quest is found, a part of it is done, or all of it is: small words
## over big ones, with the star of a helper on it. It takes no press and holds nothing up; QuestLife shows one at a time, when
## nobody is talking.

const SHOWN: float = 2.6
const IN_TIME: float = 0.28
const OUT_TIME: float = 0.3
const FOUND: Color = Color(0.72, 0.62, 1.0)

var plate: PanelContainer


static func make(small: String, big: String, over: bool) -> QuestNote:
	var note := QuestNote.new()
	note.name = "QuestNote"
	note.layer = 25
	note._build(small, big, MenuLook.SUN if over else FOUND)
	return note


func _build(small: String, big: String, colour: Color) -> void:
	plate = PanelContainer.new()
	plate.name = "Plate"
	plate.theme = MenuLook.theme()
	plate.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var dark: StyleBoxFlat = TeamLook.face(Color(TeamLook.INK, 0.94), 26, colour, 3)
	dark.set_content_margin_all(14.0)
	dark.content_margin_left = 24.0
	dark.content_margin_right = 34.0
	plate.add_theme_stylebox_override("panel", dark)
	var row := HBoxContainer.new()
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_theme_constant_override("separation", 18)
	plate.add_child(row)
	var star: Control = PauseQuests.cover(colour)
	star.custom_minimum_size = Vector2(74.0, 74.0)
	row.add_child(star)
	var words := VBoxContainer.new()
	words.mouse_filter = Control.MOUSE_FILTER_IGNORE
	words.alignment = BoxContainer.ALIGNMENT_CENTER
	words.add_theme_constant_override("separation", -2)
	row.add_child(words)
	words.add_child(MenuLook.light("Small", small, 25, colour))
	words.add_child(MenuLook.rounded(MenuLook.light("Big", big, 38)))
	add_child(plate)


func _ready() -> void:
	plate.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	var top: float = 96.0
	var goal := get_parent().get_node_or_null("Title") as Label
	if goal != null:
		top = goal.get_rect().end.y + 14.0
	plate.pivot_offset = plate.get_combined_minimum_size() / 2.0
	plate.position.y = top - 40.0
	plate.scale = Vector2.ONE * 0.8
	MenuLook.sound(self, "badge")
	var tween := create_tween().set_parallel()
	tween.tween_property(plate, "position:y", top, IN_TIME).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tween.tween_property(plate, "scale", Vector2.ONE, IN_TIME).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tween.chain().tween_interval(SHOWN)
	tween.chain().tween_property(plate, "position:y", top - 60.0, OUT_TIME).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tween.tween_property(plate, "modulate:a", 0.0, OUT_TIME)
	tween.chain().tween_callback(queue_free)
