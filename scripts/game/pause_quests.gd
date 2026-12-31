class_name PauseQuests
extends HBoxContainer
## The pause menu's Quests page: the secret quests this player has found (none is hinted at before that), the ones under way
## first. Moving over one shows its parts, what is done and what to do next; picking one puts its next step on the goal line
## (picking it again gives the line back to the story). PauseHome shows the way here once there is one (any_found).

const LIST_WIDE: float = 470.0
const ROW_TALL: float = 104.0
## The underground group's mark, beside what the player found out about them.
const HUSH_MARK: String = "res://assets/story/quests/hush-mark.png"
const UNDER_WAY: Color = Color(0.55, 0.42, 0.86)

var menu: PauseMenu
var party: Party
var book: QuestBook
## Quest id -> its button.
var rows: Dictionary[String, Button] = {}
## The quest shown on the right.
var shown: String = ""
var detail: VBoxContainer
var parts: VBoxContainer
var follow_button: Button


static func any_found(party: Party) -> bool:
	return not StoryBook.shared().quests.begun(party.quests).is_empty()


static func make(of_menu: PauseMenu) -> PauseQuests:
	var page := PauseQuests.new()
	page.name = "Quests"
	page.menu = of_menu
	page.party = of_menu.party
	page.book = StoryBook.shared().quests
	page._build()
	return page


## The quests' own picture (a magnifying glass with a star in it) on a disc of `colour`.
static func cover(colour: Color = UNDER_WAY) -> PauseAlbum.Sticker:
	var icon := PauseAlbum.Sticker.new()
	icon.name = "Icon"
	icon.picture = load("res://assets/story/quests/secret.svg") as Texture2D
	icon.tint = colour
	icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return icon


func _build() -> void:
	add_theme_constant_override("separation", 28)
	var list := VBoxContainer.new()
	list.name = "List"
	list.add_theme_constant_override("separation", 16)
	for id: String in book.begun(party.quests):
		var row: Button = _row(id)
		rows[id] = row
		list.add_child(row)
	list.add_child(_more())
	var scroll: ScrollContainer = MenuLook.roomy_scroll("Scroll", list)
	scroll.custom_minimum_size.x = LIST_WIDE
	scroll.size_flags_horizontal = Control.SIZE_FILL
	add_child(scroll)
	var card: PanelContainer = MenuLook.card("Card", 690.0)
	card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	card.size_flags_vertical = Control.SIZE_EXPAND_FILL
	add_child(card)
	detail = VBoxContainer.new()
	detail.name = "Detail"
	detail.add_theme_constant_override("separation", 14)
	card.add_child(detail)
	var ids: Array[String] = book.begun(party.quests)
	if not ids.is_empty():
		show_quest(party.quests.follow if ids.has(party.quests.follow) else ids[0])


func _row(id: String) -> Button:
	var row := Button.new()
	row.name = id.to_pascal_case()
	row.custom_minimum_size = Vector2(0.0, ROW_TALL)
	row.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.mouse_filter = Control.MOUSE_FILTER_PASS
	row.focus_entered.connect(show_quest.bind(id))
	row.pressed.connect(func() -> void:
		show_quest(id)
		# A finger or the mouse looks first and has the button on the right.
		if GameInput.of(menu).wants_highlight():
			toggle_follow())
	var line := HBoxContainer.new()
	line.name = "Line"
	line.mouse_filter = Control.MOUSE_FILTER_IGNORE
	line.add_theme_constant_override("separation", 14)
	line.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 14)
	row.add_child(line)
	var over: bool = book.is_done(id, party.quests)
	var icon: Control = cover(MenuLook.SUN if over else UNDER_WAY)
	icon.custom_minimum_size = Vector2(76.0, 76.0)
	icon.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	line.add_child(icon)
	var words := VBoxContainer.new()
	words.mouse_filter = Control.MOUSE_FILTER_IGNORE
	words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	words.alignment = BoxContainer.ALIGNMENT_CENTER
	words.add_theme_constant_override("separation", -4)
	line.add_child(words)
	var title: Label = MenuLook.rounded(MenuLook.ink("Title", str(book.quests[id]["title"]), 32))
	title.clip_text = true
	title.resized.connect(MenuLook.fit.bind(title, 32))
	words.add_child(title)
	words.add_child(MenuLook.ink("State", "", MenuLook.SMALL, MenuLook.INK_SOFT))
	return row


## Under the list: there may be more, and how one is found. Never how many.
func _more() -> PanelContainer:
	var plate := PanelContainer.new()
	plate.name = "More"
	plate.mouse_filter = Control.MOUSE_FILTER_IGNORE
	plate.add_theme_stylebox_override("panel", MenuLook.plate(0.5))
	var words: Label = MenuLook.light("Words", "People keep secrets. Talk to everyone!", MenuLook.SMALL)
	words.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	words.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	plate.add_child(words)
	return plate


func _say_rows() -> void:
	for id: String in rows:
		var all: int = (book.quests[id]["parts"] as Array).size()
		var words: String = "Part %d of %d" % [mini(all, book.parts_done(id, party.quests) + 1), all]
		if book.is_done(id, party.quests):
			words = "Done!"
		elif party.quests.follow == id:
			words += ", on the goal line"
		(rows[id].find_child("State", true, false) as Label).text = words


## Quest `id` on the right.
func show_quest(id: String) -> void:
	shown = id
	_say_rows()
	for old: Node in detail.get_children():
		detail.remove_child(old)
		old.queue_free()
	var quest: Dictionary = book.quests[id]
	var over: bool = book.is_done(id, party.quests)
	detail.add_child(MenuLook.rounded(MenuLook.ink("Title", str(quest["title"]), 44)))
	detail.add_child(_wrapped("About", str(quest["about"]), MenuLook.TEXT, MenuLook.INK_SOFT))
	parts = VBoxContainer.new()
	parts.name = "Parts"
	parts.size_flags_vertical = Control.SIZE_EXPAND_FILL
	parts.add_theme_constant_override("separation", 12)
	detail.add_child(parts)
	var done: int = book.parts_done(id, party.quests)
	var all: Array = quest["parts"]
	for i: int in mini(all.size(), done + 1):
		parts.add_child(_part(i + 1, str(all[i]["name"]), i < done, book.goal_of(id, party.quests)))
	if over:
		parts.add_child(_wrapped("Prize", "You got: " + str(quest["prize"]), MenuLook.TEXT))
		if quest.has("clue"):
			var clue := HBoxContainer.new()
			clue.name = "Clue"
			clue.add_theme_constant_override("separation", 16)
			parts.add_child(clue)
			var words: Label = _wrapped("Words", str(quest["clue"]), MenuLook.TEXT, UNDER_WAY.darkened(0.25))
			words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			if quest.get("hush", false):
				var mark := TextureRect.new()
				mark.name = "Mark"
				mark.texture = load(HUSH_MARK) as Texture2D
				mark.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
				mark.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
				mark.custom_minimum_size = Vector2(64.0, 64.0)
				mark.modulate = UNDER_WAY.darkened(0.25)
				clue.add_child(mark)
			clue.add_child(words)
	else:
		follow_button = Button.new()
		follow_button.name = "Follow"
		follow_button.focus_mode = Control.FOCUS_NONE  # Keys and controllers pick the quest itself.
		follow_button.custom_minimum_size = Vector2(0.0, 84.0)
		follow_button.text = "Take off the goal line" if party.quests.follow == id else "Put on the goal line"
		follow_button.pressed.connect(toggle_follow)
		detail.add_child(follow_button)
	if menu.is_open() and menu.stack[-1] == self:
		menu.show_hints()


## One part: its number (a tick once it is done), its name, and for the one under way what to do now.
func _part(number: int, title: String, done: bool, goal: String) -> HBoxContainer:
	var line := HBoxContainer.new()
	line.name = "Part%d" % number
	line.add_theme_constant_override("separation", 16)
	var mark: Control
	if done:
		mark = TeamLook.picture("tick", 46.0)
	else:
		mark = MenuLook.pill("Number", str(number), UNDER_WAY, Color.WHITE, 28)
		mark.custom_minimum_size = Vector2(46.0, 46.0)
	mark.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	line.add_child(mark)
	var words := VBoxContainer.new()
	words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	words.add_theme_constant_override("separation", 0)
	line.add_child(words)
	words.add_child(_wrapped("Name", title, 32, MenuLook.INK_SOFT if done else MenuLook.INK))
	if not done:
		words.add_child(_wrapped("Goal", goal, MenuLook.TEXT))
	return line


static func _wrapped(node_name: String, text: String, pixels: int, colour: Color = MenuLook.INK) -> Label:
	var l: Label = MenuLook.ink(node_name, text, pixels, colour)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	return l


## The goal line follows the quest shown, or goes back to the story when it does so already.
func toggle_follow() -> void:
	if shown.is_empty() or book.is_done(shown, party.quests):
		return
	party.quests.follow = "" if party.quests.follow == shown else shown
	menu.persist()
	MenuLook.sound(self, "tap")
	show_quest(shown)


func first_focus() -> Control:
	return rows.get(shown)


func acts() -> Array:
	if shown.is_empty() or book.is_done(shown, party.quests):
		return [["back", "Back"]]
	return [["pick", "Take off the goal line" if party.quests.follow == shown else "Put on the goal line"], ["back", "Back"]]


func tip() -> String:
	return "Tap a quest to see what to do next."
