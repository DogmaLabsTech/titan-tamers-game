class_name PlayerPicker
extends Control
## The main menu's players: a button at the top right that says whose game is open, and behind it "Who is playing?",
## a card for every player's save (GamePlayers) and one that starts a new game. The menu adds it (PlayerPicker.make)
## and asks is_asking() before it moves its cards; from the front card, up goes to the button.
## With two saves or more it asks on its own once, when the game has started (the menu calls ask_at_start), so nobody
## plays on in the other one's game by mistake; the player of last time is under the highlight then.
## Picking a card opens that save; "New game" opens an empty one beside the others and says `new_game`, and Story Mode
## does the rest (the name, then the film). No card here changes or removes a save.

signal new_game
## The save that is open is another one now.
signal changed

const ASK: String = "Who is playing?"
const SMALL_WORDS: String = "Players and New game"
const NEW: String = "New game"
const NEW_WORDS: String = "Start from the very beginning. Every other game stays as it is."
const TIP: String = "Tap a player to go on with their game."
const NOT_KEPT: String = "The last changes in this game could not be saved. Pick again to leave it anyway."
const DAMAGED: String = "This game cannot be read"
const CARD: Vector2 = Vector2(380.0, 372.0)
const PICTURE_TALL: float = 188.0
const GAP: int = 30
const BADGE: float = 46.0
const MONTHS: PackedStringArray = ["January", "February", "March", "April", "May", "June", "July", "August",
	"September", "October", "November", "December"]
const FADE: float = 0.22

## Once per game start: it has asked on its own.
static var _asked_at_start: bool = false

## Whether the menu may ask now (not in its intro, not while a section opens): the menu sets it.
var may_ask: Callable = func() -> bool: return true
var button: Button
var veil: ColorRect
var grid: GridContainer
var back: Button
var note: Label
var hints: MenuHints
## The players' cards, then the one of the new game.
var cards: Array[Button] = []
var _players: Array[GamePlayers.Player] = []
var _whose: Label
var _scroll: ScrollContainer
## The card picked while the last changes could not be saved: picked again, it goes on without them.
var _warned: Button
var _fade: Tween


static func make() -> PlayerPicker:
	var p := PlayerPicker.new()
	p.name = "PlayerPicker"
	p.set_anchors_preset(Control.PRESET_FULL_RECT)
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	p._build()
	return p


## Forgets that it asked this game start, as if the game had just started (for tests).
static func forget_session() -> void:
	_asked_at_start = false


## What to call a player.
static func title_of(player: GamePlayers.Player) -> String:
	var name: String = HeroName.clean(player.name)
	return name if not name.is_empty() else "Player %d" % player.number


func _build() -> void:
	button = Button.new()
	button.name = "Players"
	button.custom_minimum_size = Vector2(300.0, float(GameTheme.BUTTON_MIN_HEIGHT))
	button.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	button.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	button.offset_right = -float(ScreenKit.MARGIN)
	button.offset_left = button.offset_right
	button.offset_top = float(ScreenKit.MARGIN)
	button.pressed.connect(ask)
	add_child(button)
	var lines := VBoxContainer.new()
	lines.set_anchors_preset(Control.PRESET_FULL_RECT)
	lines.alignment = BoxContainer.ALIGNMENT_CENTER
	lines.mouse_filter = Control.MOUSE_FILTER_IGNORE
	lines.add_theme_constant_override("separation", 0)
	button.add_child(lines)
	_whose = MenuLook.ink("Whose", "", 34)
	var small: Label = MenuLook.ink("Small", SMALL_WORDS, MenuLook.SMALLEST, MenuLook.INK_SOFT)
	for line: Label in [_whose, small]:
		line.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		line.add_theme_constant_override("outline_size", 0)
		line.add_theme_color_override("font_shadow_color", Color.TRANSPARENT)
		if line == _whose:
			line.add_theme_color_override("font_color", MenuLook.INK)
		lines.add_child(line)
	veil = ColorRect.new()
	veil.name = "Question"
	veil.color = Color(MenuLook.NIGHT, 0.93)
	veil.set_anchors_preset(Control.PRESET_FULL_RECT)
	veil.mouse_filter = Control.MOUSE_FILTER_STOP
	veil.theme = MenuLook.theme()
	veil.visible = false
	veil.z_index = 20  # Over the menu's cards, which stand in front of one another.
	add_child(veil)
	var page := MarginContainer.new()
	page.name = "Page"
	page.set_anchors_preset(Control.PRESET_FULL_RECT)
	page.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for side: String in ["left", "top", "right", "bottom"]:
		page.add_theme_constant_override("margin_" + side, ScreenKit.MARGIN if side != "bottom" else 24)
	veil.add_child(page)
	var column := VBoxContainer.new()
	column.name = "Column"
	column.mouse_filter = Control.MOUSE_FILTER_IGNORE
	column.add_theme_constant_override("separation", 14)
	page.add_child(column)
	var head := Control.new()
	head.name = "Head"
	head.custom_minimum_size.y = 96.0
	head.mouse_filter = Control.MOUSE_FILTER_IGNORE
	column.add_child(head)
	var title := Label.new()
	title.name = "Ask"
	title.text = ASK
	title.theme_type_variation = &"HeadingLabel"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	title.set_anchors_preset(Control.PRESET_FULL_RECT)
	title.mouse_filter = Control.MOUSE_FILTER_IGNORE
	head.add_child(title)
	back = Button.new()
	back.name = "Back"
	back.text = "Back"
	back.custom_minimum_size = Vector2(200.0, 92.0)
	back.pressed.connect(close)
	head.add_child(back)
	var middle := CenterContainer.new()
	middle.name = "Middle"
	middle.mouse_filter = Control.MOUSE_FILTER_IGNORE
	middle.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	middle.size_flags_vertical = Control.SIZE_EXPAND_FILL
	grid = GridContainer.new()
	grid.name = "Cards"
	grid.add_theme_constant_override("h_separation", GAP)
	grid.add_theme_constant_override("v_separation", GAP)
	middle.add_child(grid)
	_scroll = MenuLook.roomy_scroll("Scroll", middle)
	column.add_child(_scroll)
	note = MenuLook.light("Note", "", 28, MenuLook.SUN)
	note.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	note.visible = false
	column.add_child(note)
	hints = MenuHints.make()
	column.add_child(hints)


func _ready() -> void:
	GameInput.of(self).kind_changed.connect(_on_kind_changed)
	resized.connect(_lay_out)
	say_whose()


## Under `over` (Close the game), where there is one.
func stand_under(over: Button) -> void:
	button.offset_top = over.offset_top + float(GameTheme.BUTTON_MIN_HEIGHT) + 20.0


## Where the highlight goes from the button: down to `card`, the menu's front one, and up to `over` (null: nowhere).
func stand_over(card: Control, over: Button) -> void:
	for side: Side in [SIDE_LEFT, SIDE_TOP, SIDE_RIGHT]:
		button.set_focus_neighbor(side, button.get_path_to(button))
	button.set_focus_neighbor(SIDE_BOTTOM, button.get_path_to(card))
	card.set_focus_neighbor(SIDE_TOP, card.get_path_to(button))
	card.focus_next = card.get_path_to(button)
	button.focus_previous = button.get_path_to(card)
	var last: Control = over if over != null else button
	button.focus_next = button.get_path_to(over if over != null else card)
	card.focus_previous = card.get_path_to(last)
	if over != null:
		button.set_focus_neighbor(SIDE_TOP, button.get_path_to(over))
		over.set_focus_neighbor(SIDE_BOTTOM, over.get_path_to(button))
		over.focus_previous = over.get_path_to(button)
		over.focus_next = over.get_path_to(card)


## Shows the button (it fades in), or takes it away at once.
func show_button(on: bool) -> void:
	if _fade != null:
		_fade.kill()
	button.visible = on
	if on and is_inside_tree():
		button.modulate.a = 0.0
		_fade = create_tween()
		_fade.tween_property(button, "modulate:a", 1.0, FADE)


## The button says whose game is open.
func say_whose() -> void:
	var save: GameSave = GameSave.of(self)
	var number: int = GamePlayers.number_of(save.path)
	if number > 0 and not GamePlayers.has_save(number):
		_whose.text = "New player"
	else:
		_whose.text = HeroName.of(save) if HeroName.is_set(save) else "Player %d" % maxi(number, 1)
	_whose.add_theme_font_size_override("font_size", 34 if _whose.text.length() < 10 else 27)


func is_asking() -> bool:
	return veil.visible


## Asks once a game start, when there is more than one to pick from. True when it asks now.
func ask_at_start() -> bool:
	if _asked_at_start:
		return false
	_asked_at_start = true
	if GamePlayers.number_of(GameSave.of(self).path) == 0 or GamePlayers.numbers().size() < 2:
		return false
	ask()
	return is_asking()


func ask() -> void:
	if not is_inside_tree() or is_asking() or not may_ask.call():
		return
	_fill()
	_warned = null
	note.visible = false
	veil.visible = true
	_show_hints()
	_lay_out()
	for i: int in cards.size():
		MenuLook.spring_in(cards[i], 0.03 * i, 0.9)
	_highlight()


## Back to the menu, with the game that was open.
func close() -> void:
	if not is_asking():
		return
	veil.visible = false
	if GameInput.of(self).wants_highlight():
		button.grab_focus()


func _fill() -> void:
	for card: Button in cards:
		grid.remove_child(card)
		card.queue_free()
	cards.clear()
	_players = GamePlayers.all()
	for player: GamePlayers.Player in _players:
		var card: Button = _card(player)
		card.pressed.connect(_on_picked.bind(card, player.number))
		cards.append(card)
	var fresh: Button = _new_card()
	fresh.pressed.connect(_on_picked.bind(fresh, 0))
	cards.append(fresh)
	for card: Button in cards:
		grid.add_child(card)


## number 0: a new game.
func _on_picked(card: Button, number: int) -> void:
	if not is_asking():
		return
	var save: GameSave = GameSave.of(self)
	var was: String = save.path
	var anyway: bool = card == _warned
	var done: Error = GamePlayers.change_to(save, number, anyway) if number > 0 else GamePlayers.start_new(save, anyway)
	if done != OK:
		_warned = card
		note.text = NOT_KEPT
		note.visible = true
		return
	if save.path != was or number == 0:
		_forget_the_last_player()
	say_whose()
	veil.visible = false
	changed.emit()
	if number == 0:
		new_game.emit()


## What the game remembers outside the save while it runs, and the next player must not get: the hour of the day, the
## room Story Mode was to open in, and that Glim has said who it is.
static func _forget_the_last_player() -> void:
	DayCycle.forget_the_hour()
	RoomLife.come_back_to = ""
	PlaceTravel.come_back_area = ""
	DexDetail.forget_meeting()


func _card(player: GamePlayers.Player) -> Button:
	var here: bool = player.file == GameSave.of(self).path
	var card: Button = _blank("Player%d" % player.number)
	var lines: VBoxContainer = card.get_node("Lines") as VBoxContainer
	var picture: Control = _window(lines)
	var species: GameTitans.Titan = _first_titan(player)
	if species != null:
		picture.add_child(TeamLook.place(species.type, false, 18.0))
		picture.add_child(_titan(species))
	if here:
		var now: PanelContainer = MenuLook.pill("Now", "Last played" if not _played_now() else "Playing now", MenuLook.GOOD)
		now.position = Vector2(10.0, 10.0)
		picture.add_child(now)
	var name: Label = MenuLook.rounded(MenuLook.ink("Name", title_of(player), 36))
	name.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	name.clip_text = true
	name.resized.connect(func() -> void: MenuLook.fit(name, 36))
	lines.add_child(name)
	if player.damaged:
		lines.add_child(_words("Damaged", DAMAGED, MenuLook.BAD))
		return card
	var badges := HBoxContainer.new()
	badges.name = "Badges"
	badges.alignment = BoxContainer.ALIGNMENT_CENTER
	badges.mouse_filter = Control.MOUSE_FILTER_IGNORE
	badges.add_theme_constant_override("separation", 6)
	for gym: String in GameGyms.ORDER:
		var badge := TextureRect.new()
		badge.texture = MapLook.badge(gym, player.badges.has(str(GameGyms.of(gym)["badge"])))
		badge.custom_minimum_size = Vector2.ONE * BADGE
		badge.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		badge.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		badge.mouse_filter = Control.MOUSE_FILTER_IGNORE
		badges.add_child(badge)
	lines.add_child(badges)
	var titans: int = maxi(player.titans, 1)
	lines.add_child(_words("Facts", "%d %s, %s" % [titans, "titan" if titans == 1 else "titans", day_words(player.saved_at)], MenuLook.INK_SOFT))
	return card


func _new_card() -> Button:
	var card: Button = _blank("NewGame")
	card.theme_type_variation = &"SunButton"
	var lines: VBoxContainer = card.get_node("Lines") as VBoxContainer
	var picture: Control = _window(lines)
	var frame := Panel.new()  # Cuts the picture to the round corners the players' have.
	frame.set_anchors_preset(Control.PRESET_FULL_RECT)
	frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
	frame.clip_children = CanvasItem.CLIP_CHILDREN_ONLY
	frame.add_theme_stylebox_override("panel", TeamLook.face(Color.WHITE, 18))
	picture.add_child(frame)
	var art := TextureRect.new()
	art.texture = load("res://assets/menu/mode-story.webp") as Texture2D
	art.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	art.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	art.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	art.mouse_filter = Control.MOUSE_FILTER_IGNORE
	art.set_anchors_preset(Control.PRESET_FULL_RECT)
	frame.add_child(art)
	var name: Label = MenuLook.rounded(MenuLook.ink("Name", NEW, 36))
	name.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	lines.add_child(name)
	var words: Label = _words("Facts", NEW_WORDS, MenuLook.INK)
	words.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	lines.add_child(words)
	return card


func _blank(node_name: String) -> Button:
	var card := Button.new()
	card.name = node_name
	card.custom_minimum_size = CARD
	card.mouse_filter = Control.MOUSE_FILTER_PASS  # A finger's drag that starts on a card moves the list.
	var lines := VBoxContainer.new()
	lines.name = "Lines"
	lines.set_anchors_preset(Control.PRESET_FULL_RECT)
	lines.offset_left = 16.0
	lines.offset_top = 16.0
	lines.offset_right = -16.0
	lines.offset_bottom = -18.0
	lines.mouse_filter = Control.MOUSE_FILTER_IGNORE
	lines.add_theme_constant_override("separation", 5)
	card.add_child(lines)
	card.focus_entered.connect(func() -> void:
		MenuLook.swell(card, MenuLook.PICKED)
		_show_whole.call_deferred(card))
	card.focus_exited.connect(func() -> void: MenuLook.swell(card, 1.0))
	card.button_down.connect(func() -> void: MenuLook.swell(card, MenuLook.PRESSED))
	card.button_up.connect(func() -> void: MenuLook.swell(card, MenuLook.PICKED if card.has_focus() else 1.0))
	return card


func _window(lines: VBoxContainer) -> Control:
	var picture := Control.new()
	picture.name = "Picture"
	picture.custom_minimum_size.y = PICTURE_TALL
	picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
	lines.add_child(picture)
	return picture


## The first titan of the team, as its card has it.
func _titan(species: GameTitans.Titan) -> TextureRect:
	var shown := TextureRect.new()
	shown.name = "Titan"
	shown.texture = HudArt.face(species)
	shown.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	shown.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	shown.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	shown.mouse_filter = Control.MOUSE_FILTER_IGNORE
	shown.set_anchors_preset(Control.PRESET_FULL_RECT)
	shown.offset_top = 4.0
	return shown


func _first_titan(player: GamePlayers.Player) -> GameTitans.Titan:
	var titans: GameTitans = GameTitans.of(self)
	var first: Fighter = Fighter.from_dict(titans, player.first) if not player.first.is_empty() else null
	return first.species if first != null else titans.get_titan(BattleRules.STARTER[0])


func _words(node_name: String, text: String, colour: Color) -> Label:
	var words: Label = MenuLook.ink(node_name, text, MenuLook.SMALL, colour)
	words.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	return words


## Has a section been open since the game started? Then the open game is being played, not only the last one played.
func _played_now() -> bool:
	return not GameRouter.of(self).came_from.is_empty()


## "played today", "played December 24" (the day where the player is).
static func day_words(saved_at: int) -> String:
	var away: int = int(Time.get_time_zone_from_system()["bias"]) * 60
	var then: Dictionary = Time.get_datetime_dict_from_unix_time(saved_at + away)
	var now: Dictionary = Time.get_datetime_dict_from_unix_time(int(Time.get_unix_time_from_system()) + away)
	if then["year"] == now["year"] and then["month"] == now["month"] and then["day"] == now["day"]:
		return "played today"
	return "played %s %d" % [MONTHS[int(then["month"]) - 1], then["day"]]


## How many cards stand side by side, and where the highlight goes from each: never to the menu behind.
func _lay_out() -> void:
	if not is_asking():
		return
	var room: float = size.x - ScreenKit.MARGIN * 2.0
	var side_by_side: int = clampi(int((room + GAP) / (CARD.x + GAP)), 1, cards.size())
	grid.columns = side_by_side
	for i: int in cards.size():
		var card: Button = cards[i]
		var column: int = i % side_by_side
		var below: int = mini(i + side_by_side, cards.size() - 1) if i / side_by_side < (cards.size() - 1) / side_by_side else i
		card.focus_neighbor_left = card.get_path_to(cards[i - 1] if column > 0 else card)
		card.focus_neighbor_right = card.get_path_to(cards[i + 1] if column < side_by_side - 1 and i + 1 < cards.size() else card)
		card.focus_neighbor_top = card.get_path_to(cards[i - side_by_side] if i >= side_by_side else back)
		card.focus_neighbor_bottom = card.get_path_to(cards[below])
		card.focus_next = card.get_path_to(cards[i + 1] if i + 1 < cards.size() else back)
		card.focus_previous = card.get_path_to(cards[i - 1] if i > 0 else back)
	for side: Side in [SIDE_LEFT, SIDE_TOP, SIDE_RIGHT]:
		back.set_focus_neighbor(side, back.get_path_to(back))
	back.focus_neighbor_bottom = back.get_path_to(cards[0])
	back.focus_next = back.get_path_to(cards[0])
	back.focus_previous = back.get_path_to(cards[cards.size() - 1])


## Scrolls on until the card's ring is in sight too (the list itself stops at the card's edge).
func _show_whole(card: Button) -> void:
	if not is_instance_valid(card) or not card.has_focus() or not _scroll.get_v_scroll_bar().visible:
		return
	var top: float = card.get_parent_control().global_position.y + card.position.y - _scroll.global_position.y
	_scroll.scroll_vertical += int(minf(top - 20.0, 0.0) + maxf(top + card.size.y + 20.0 - _scroll.size.y, 0.0))


## The card of the game that is open, else the first.
func _open_card() -> Button:
	for i: int in _players.size():
		if _players[i].file == GameSave.of(self).path:
			return cards[i]
	return cards[0]


func _highlight() -> void:
	if GameInput.of(self).wants_highlight():
		_open_card().grab_focus()
	else:
		get_viewport().gui_release_focus()


func _show_hints() -> void:
	hints.show_for(GameInput.of(self).last_kind, [["pick", "Play"], ["back", "Back"]], TIP)


func _on_kind_changed(_kind: String) -> void:
	if not is_asking():
		return
	_show_hints()
	var held: Control = get_viewport().gui_get_focus_owner()
	if held == null or not veil.is_ancestor_of(held):
		_highlight.call_deferred()


func _input(event: InputEvent) -> void:
	if is_asking() and event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		close()
