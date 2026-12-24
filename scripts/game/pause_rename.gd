class_name PauseRename
extends HBoxContainer
## The pause menu's name page for one fighter: the titan big at the side with its name tag, which changes as the name
## is spelled, and beside it a text field (a keyboard types, the iPad shows its own keyboard) with letter buttons
## under it, so a controller or a finger can spell a name too. "Surprise me" puts a name in. Done keeps the name
## (Party.rename, written at once) and steps back; an empty name gives back the species name. Cancel steps back
## without keeping it.

const LETTERS: String = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
const COLUMNS: int = 10
const KEY_SIZE: Vector2 = Vector2(72.0, 92.0)
const KEY_WIDE: Vector2 = Vector2(86.0, 92.0)
const TAG_SIZE: int = 44
## Names to be surprised by, for each type (NAME_LONGEST letters at most).
const IDEAS: Dictionary[String, Array] = {
	"fire": ["Ember", "Toasty", "Sunny", "Pepper", "Blaze", "Marshmallow"], "water": ["Splash", "Bubbles", "Puddle", "Misty", "Ripple", "Coral"],
	"nature": ["Clover", "Sprout", "Maple", "Berry", "Acorn", "Mossy"], "storm": ["Zippy", "Sparky", "Rumble", "Flash", "Breezy", "Thunder"],
	"cosmic": ["Nova", "Comet", "Luna", "Twinkle", "Stardust", "Orbit"],
}

var menu: PauseMenu
var uid: String = ""
var field: LineEdit
var keys: GridContainer
var done_button: Button
var idea_button: Button
var stage: TeamStage
var tag_label: Label
var count_label: Label
var note: Label
var _species: GameTitans.Titan
var _tag: PanelContainer
var _upper: bool = true


static func make(of_menu: PauseMenu, fighter_index: int) -> PauseRename:
	var page := PauseRename.new()
	page.name = "Rename"
	page.menu = of_menu
	page.uid = of_menu.party.fighters[fighter_index].uid
	page._build(of_menu.party.fighters[fighter_index])
	return page


func _build(f: Fighter) -> void:
	_species = f.species
	add_theme_constant_override("separation", 28)
	var card := PanelContainer.new()
	card.name = "Card"
	card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	add_child(card)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 14)
	card.add_child(column)
	stage = TeamStage.make()
	stage.size_flags_vertical = Control.SIZE_EXPAND_FILL
	column.add_child(stage)
	stage.show_titan(f.species, not f.is_up())
	column.add_child(_build_tag())
	var side := VBoxContainer.new()
	side.name = "Side"
	side.alignment = BoxContainer.ALIGNMENT_CENTER
	side.add_theme_constant_override("separation", 20)
	add_child(side)
	var ask: Label = TeamLook.light("Ask", "A new name for %s" % f.title(), 38)
	ask.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	side.add_child(ask)
	side.add_child(_build_field(f))
	_build_keys(side)
	var row := HBoxContainer.new()
	row.name = "Ends"
	row.add_theme_constant_override("separation", 20)
	side.add_child(row)
	idea_button = TeamLook.button("Idea", "Surprise me", "dice", 100.0, 32, _surprise)
	done_button = TeamLook.button("Done", "Done", "tick", 100.0, 32, keep)
	done_button.theme_type_variation = &"SunButton"
	row.add_child(idea_button)
	row.add_child(done_button)
	_join_keys()
	note = TeamLook.light("Note", "", 28, TeamLook.SUN)
	note.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	side.add_child(note)
	resized.connect(_lay_out)
	_show_name()


## The name on a tag, as it will be.
func _build_tag() -> PanelContainer:
	_tag = PanelContainer.new()
	_tag.name = "Tag"
	var tint: Color = TeamLook.TYPES.get(_species.type, TeamLook.TYPES[""])
	var face: StyleBoxFlat = TeamLook.face(tint, 20, tint.darkened(0.22), 4)
	face.set_content_margin_all(10.0)
	_tag.add_theme_stylebox_override("panel", face)
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 10)
	_tag.add_child(row)
	row.add_child(TeamLook.picture(TeamLook.type_icon(_species.type), 48.0))
	tag_label = TeamLook.plump(TeamLook.ink("Name", "", TAG_SIZE))
	tag_label.custom_minimum_size = Vector2(0.0, 60.0)
	tag_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	tag_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	tag_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	tag_label.clip_text = true
	tag_label.resized.connect(func() -> void: TeamLook.fit(tag_label, TAG_SIZE))
	row.add_child(tag_label)
	return _tag


func _build_field(f: Fighter) -> LineEdit:
	field = LineEdit.new()
	field.name = "Field"
	field.text = f.nickname
	field.max_length = Party.NAME_LONGEST
	field.caret_column = field.text.length()
	field.custom_minimum_size = Vector2(0.0, 96.0)
	field.alignment = HORIZONTAL_ALIGNMENT_CENTER
	# The letter buttons write here too, so the caret always shows where.
	field.caret_blink = true
	field.caret_force_displayed = true
	field.add_theme_constant_override("caret_width", 5)
	field.add_theme_color_override("caret_color", TeamLook.WARN)
	field.add_theme_font_size_override("font_size", 42)
	field.text_changed.connect(func(_text: String) -> void: _show_name())
	field.text_submitted.connect(func(_text: String) -> void: keep())
	# How many letters, on a dark label at its right end, so it reads on a light or a dark field.
	var count: PanelContainer = TeamLook.pill("Count", "")
	count.set_anchors_and_offsets_preset(Control.PRESET_CENTER_RIGHT, Control.PRESET_MODE_MINSIZE)
	count.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	count.grow_vertical = Control.GROW_DIRECTION_BOTH
	count.offset_right = -18.0
	count.offset_left = -18.0
	count.offset_top = 0.0
	count.offset_bottom = 0.0
	count_label = count.get_node("Row/Words") as Label
	field.add_child(count)
	return field


func _build_keys(parent: Control) -> void:
	keys = GridContainer.new()
	keys.name = "Keys"
	keys.columns = COLUMNS
	keys.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	keys.add_theme_constant_override("h_separation", 8)
	keys.add_theme_constant_override("v_separation", 14)
	parent.add_child(keys)
	for letter: String in LETTERS:
		_key(letter, letter, _type.bind(letter))
	_key("Space", "", _type.bind(" "))
	_key("Delete", "", _delete)
	_key("Clear", "Clear", _clear)
	_key("Lower", "abc", _toggle_case)
	(keys.get_node("Clear") as Button).add_theme_font_size_override("font_size", 25)
	(keys.get_node("Space") as Button).draw.connect(_draw_space)
	(keys.get_node("Delete") as Button).draw.connect(_draw_delete)


func _key(node_name: String, text: String, on_press: Callable) -> void:
	var b := Button.new()
	b.name = node_name
	b.text = text
	b.custom_minimum_size = KEY_SIZE
	b.add_theme_font_size_override("font_size", 38 if text.length() < 2 else 30)
	b.pressed.connect(on_press)
	b.button_down.connect(func() -> void: TeamLook.swell(b, 0.94, 0.05))
	b.button_up.connect(func() -> void: TeamLook.swell(b, 1.0, 0.12))
	keys.add_child(b)


## A long low bracket: a space.
func _draw_space() -> void:
	var b := keys.get_node("Space") as Button
	var middle: Vector2 = b.size / 2.0
	b.draw_polyline([middle + Vector2(-20.0, -4.0), middle + Vector2(-20.0, 9.0), middle + Vector2(20.0, 9.0), middle + Vector2(20.0, -4.0)], TeamLook.INK, 6.0, true)


## An arrow with a cross in it: rubs the last letter out.
func _draw_delete() -> void:
	var b := keys.get_node("Delete") as Button
	var m: Vector2 = b.size / 2.0 - Vector2(0.0, 3.0)
	b.draw_colored_polygon([m + Vector2(-27.0, 0.0), m + Vector2(-9.0, -19.0), m + Vector2(25.0, -19.0), m + Vector2(25.0, 19.0), m + Vector2(-9.0, 19.0)], TeamLook.INK)
	for way: float in [-1.0, 1.0]:
		b.draw_line(m + Vector2(0.0, -8.0 * way), m + Vector2(16.0, 8.0 * way), TeamLook.PAPER, 5.0, true)


## Where the d-pad goes from each key, told outright: the keys spring into place as the page opens, and a quick thumb
## must not land on the wrong letter meanwhile. Down from the last row is Done.
func _join_keys() -> void:
	var all: Array[Node] = keys.get_children()
	for i: int in all.size():
		var b := all[i] as Button
		b.focus_neighbor_left = b.get_path_to(all[i - 1] if i % COLUMNS > 0 else all[i])
		b.focus_neighbor_right = b.get_path_to(all[i + 1] if i % COLUMNS < COLUMNS - 1 else all[i])
		b.focus_neighbor_top = b.get_path_to(all[i - COLUMNS] if i >= COLUMNS else field)
		b.focus_neighbor_bottom = b.get_path_to(all[i + COLUMNS] if i + COLUMNS < all.size() else done_button)
	field.focus_neighbor_bottom = field.get_path_to(all[0])
	idea_button.focus_neighbor_top = idea_button.get_path_to(all[all.size() - 8])
	done_button.focus_neighbor_top = done_button.get_path_to(all[all.size() - 3])
	# The two under the letters lead to each other: left to a guess, Godot 4.8 goes back up to the letters.
	idea_button.focus_neighbor_right = idea_button.get_path_to(done_button)
	done_button.focus_neighbor_left = done_button.get_path_to(idea_button)
	for end: Array in [[idea_button, SIDE_LEFT], [done_button, SIDE_RIGHT], [idea_button, SIDE_BOTTOM], [done_button, SIDE_BOTTOM],
			[field, SIDE_LEFT], [field, SIDE_RIGHT]]:
		(end[0] as Control).set_focus_neighbor(end[1], ^".")


## Bigger keys where the page is wide; the rest of the width is the picture's.
func _lay_out() -> void:
	for child: Node in keys.get_children():
		(child as Control).custom_minimum_size = KEY_WIDE if size.x >= 1500.0 else KEY_SIZE


func _ready() -> void:
	# The menu's theme is known here: the keys get its paper, with less room round the letter than a wide button has.
	for child: Node in keys.get_children():
		var b := child as Button
		for state: String in ["normal", "hover", "pressed"]:
			var paper: StyleBox = b.get_theme_stylebox(state).duplicate()
			paper.set_content_margin_all(4.0)
			b.add_theme_stylebox_override(state, paper)
	for i: int in keys.get_child_count():
		TeamLook.arrive(keys.get_child(i) as Control, 0.012 * (i % COLUMNS + i / COLUMNS))


## A letter typed while the field is not being typed in (after a click nothing has the highlight, or a letter button
## has it) goes to the end of the name like the ones after it: the field takes over before the key gets to it.
func _input(event: InputEvent) -> void:
	var typed := event as InputEventKey
	if typed == null or not typed.pressed or typed.unicode <= 32 or typed.unicode == 127 or field.is_editing() \
			or typed.ctrl_pressed or typed.alt_pressed or typed.meta_pressed or menu.stack.is_empty() or menu.stack[-1] != self:
		return  # (Closed, the page is seen a moment longer.)
	field.grab_focus()
	field.edit()
	field.caret_column = field.text.length()


## Backspace while the field is not being typed in deletes the last letter (GameInput does it while it is);
## the pause menu leaves Backspace to this page.
func _unhandled_key_input(event: InputEvent) -> void:
	if PauseMenu._is_backspace(event) and event.is_pressed() and not field.is_editing():
		get_viewport().set_input_as_handled()
		_delete()


func first_focus() -> Control:
	# A keyboard player types straight into the field; a controller starts on the letters.
	if GameInput.of(self).last_kind == GameInput.KEYBOARD:
		return field
	return keys.get_child(0) as Control


## For the menu's bottom line.
func acts() -> Array:
	return [["pick", "Pick"], ["back", "Back"]]


func tip() -> String:
	return "Tap the letters, or tap the name to type."


## The letter button for `letter` ("Space", "Delete", "Clear", "Lower" for the others).
func key(letter: String) -> Button:
	return keys.get_node(letter) as Button


## The name as it is now, on the tag and counted.
func _show_name() -> void:
	var now: String = field.text.strip_edges()
	tag_label.text = now if not now.is_empty() else _species.name
	TeamLook.fit(tag_label, TAG_SIZE)
	count_label.text = "%d of %d" % [field.text.length(), Party.NAME_LONGEST]
	count_label.add_theme_color_override("font_color", TeamLook.SUN if field.text.length() >= Party.NAME_LONGEST else TeamLook.PAPER)
	if note != null:
		note.text = ""


## Puts words in the field, as if they were typed.
func _write(text: String) -> void:
	field.text = text
	field.caret_column = text.length()
	_show_name()
	TeamLook.swell(_tag, 1.0)


func _type(letter: String) -> void:
	if field.text.length() >= Party.NAME_LONGEST:
		note.text = "Names are at most %d letters." % Party.NAME_LONGEST
		TeamLook.sound(self, "no")
		return
	_write(field.text + (letter if _upper else letter.to_lower()))
	TeamLook.sound(self, "key")


func _delete() -> void:
	_write(field.text.substr(0, maxi(0, field.text.length() - 1)))
	TeamLook.sound(self, "rub")


func _clear() -> void:
	_write("")
	TeamLook.sound(self, "rub")


func _toggle_case() -> void:
	_upper = not _upper
	for letter: String in LETTERS:
		key(letter).text = letter if _upper else letter.to_lower()
	key("Lower").text = "abc" if _upper else "ABC"


## A name out of IDEAS that it does not have yet and nobody else in the team does.
func _surprise() -> void:
	var taken: Array = menu.party.fighters.map(func(f: Fighter) -> String: return f.nickname)
	var free: Array = (IDEAS.get(_species.type, IDEAS["nature"]) as Array).filter(func(idea: String) -> bool: return idea != field.text and not taken.has(idea))
	if free.is_empty():
		free = [""]  # All of them are in the team already: its own kind's name.
	_write(str(free.pick_random()))
	TeamLook.sound(self, "swap")
	stage.hello()


## Keeps the name and steps back to the team.
func keep() -> void:
	var at: int = _index()
	if at < 0:
		menu.step_back()
		return
	var fighter: Fighter = menu.party.fighters[at]
	var before: String = fighter.nickname
	menu.party.rename(at, field.text)
	var changed: bool = fighter.nickname != before
	if not menu.persist():
		fighter.nickname = before
		note.text = "This could not be saved."
		TeamLook.sound(self, "no")
		return
	menu.step_back()
	if changed and not menu.stack.is_empty() and menu.stack[-1] is PauseTeam:
		(menu.stack[-1] as PauseTeam).named(uid)


func _index() -> int:
	for i: int in menu.party.fighters.size():
		if menu.party.fighters[i].uid == uid:
			return i
	return -1
