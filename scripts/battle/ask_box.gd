class_name AskBox
extends Control
## A question over the game (BattleLife's: a fight for the badge, a rematch, what the healer says): TextBox with whoever
## asks, and the answers as painted tiles over its right end, by the thumb. ask() shows it, put_away() lets it go. The
## answers are HudTiles in `answers`, named as their owner names them.

const ANSWER: Vector2 = Vector2(350.0, 96.0)
const STEP_IN: float = 0.06
const APART: float = 12.0
## Colour, how much of the tile it covers, and icon by the answer's name; any other is OTHER.
const KINDS: Dictionary[String, Array] = {
	"Fight": [TextLook.YES, 1.2, "strike", 1], "NotNow": [TextLook.QUIET, 0.24, "back", 0],
}
const OTHER: Array = [Color(0.18, 0.60, 0.40), 1.2, "next", 3]

var box: TextBox
var answers: VBoxContainer
## How open the asker's mouth is now (null: shut).
var mouth_from: Callable


func _init() -> void:
	name = "Asking"
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	visible = false
	box = TextBox.new()
	add_child(box)
	box.put_low()
	answers = VBoxContainer.new()
	answers.name = "Choices"
	answers.mouse_filter = Control.MOUSE_FILTER_IGNORE
	answers.add_theme_constant_override("separation", int(APART))
	add_child(answers)
	box.resized.connect(_place)
	resized.connect(_place)


## `choices`: [[node name, words, what it does]...], the first on top.
func ask(who: String, text: String, small: String, choices: Array, extra: Control) -> void:
	TalkFace.ahead([who] as Array[String])
	var look: TextBox.Look = TalkFace.of(who)
	# Asked for only now: it is a small picture, and there is no talk before it that would hide its coming.
	box.show_who(look)
	box.set_small(small)
	for old: Node in box.extra.get_children():
		box.extra.remove_child(old)
		old.queue_free()
	if extra != null:
		box.extra.add_child(extra)
	var rows: Array[String] = [text]
	box.fit(rows)
	box.say(text)
	for old: Node in answers.get_children():
		answers.remove_child(old)
		old.queue_free()
	for i: int in choices.size():
		var tile: HudTile = HudTile.make(choices[i][0], ANSWER, HudTile.ROW)
		var kind: Array = KINDS.get(str(choices[i][0]), OTHER)
		tile.from = Vector2(130.0, 0.0)
		tile.set_colour(kind[0], kind[1], kind[3])
		tile.show_picture(HudArt.icon(kind[2]), 46.0)
		tile.show_text(str(choices[i][1]))
		tile.pressed.connect(choices[i][2])
		answers.add_child(tile)
		tile.arrive(i * STEP_IN)
	visible = true
	mouse_behavior_recursive = Control.MOUSE_BEHAVIOR_INHERITED
	focus_behavior_recursive = Control.FOCUS_BEHAVIOR_INHERITED
	box.arrive()
	_place()


## The answers stand over the box's right end; one row of them on a box as high as the healer's.
func _place() -> void:
	answers.reset_size()
	var end: float = box.position.x + box.size.x
	answers.position = Vector2(end - answers.size.x - 14.0, box.position.y - answers.size.y - 18.0)


## The question is answered: it takes no more presses and goes.
func put_away() -> void:
	if not visible or box.leaving():
		return
	mouth_from = Callable()
	mouse_behavior_recursive = Control.MOUSE_BEHAVIOR_DISABLED
	focus_behavior_recursive = Control.FOCUS_BEHAVIOR_DISABLED
	box.leave()
	for tile: HudTile in answers.get_children():
		tile.leave(tile.button_pressed or tile.has_focus())


func _process(delta: float) -> void:
	if not visible:
		return
	if box.look.strip == null and TalkFace.coming(box.look):
		var strip: Texture2D = TalkFace.strip(box.look)
		if strip != null:
			box.show_strip(strip)
	box.face.mouth(mouth_from.call() if mouth_from.is_valid() else 0.0)
	box.advance(delta)
	for tile: HudTile in answers.get_children():
		tile.advance(delta)
	if box._gone >= HudTile.LEAVE:
		visible = false
