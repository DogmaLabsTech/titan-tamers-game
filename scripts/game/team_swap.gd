class_name TeamSwap
extends Control
## "Who makes room for Zorb?": the one place where a titan from Glimmerland and one of the team trade places, laid over
## the screen that opens it (a titan's page in the Titan-dex, the card at the end of a catch). For a titan at home it shows
## the team of six to pick from; for one of the team, all who are at home. A pick swaps the two (Party.swap: level, name,
## health and all go along, and a worn-out titan never goes first) and writes the save at once. "Not now", B or Escape
## change nothing. The team keeps its size, so it is never short or empty.
## Works by touch, mouse, controller and keyboard: every choice is a big card (TeamCard).

## It is over: `swapped` or not. What happened is in `said`.
signal done(swapped: bool)

## Where the titans live that are not on the team, as the player reads it.
const LAND: String = "Glimmerland"
const WIDEST: float = 1180.0
const EDGE: float = 48.0
const GAP: Vector2 = Vector2(22.0, 16.0)
## From this width on the cards stand two across.
const TWO_ACROSS: float = 900.0

var party: Party
## The titan it is about.
var uid: String = ""
## What happened, in one line ("" while nothing has).
var said: String = ""
## The one that went home, and the one that joined the team (after a swap).
var went: Fighter
var came: Fighter
var cards: Array[TeamCard] = []
var not_now: Button
var note: Label
var _title: Label
var _under: Label
var _column: VBoxContainer
var _grid: GridContainer
var _scroll: ScrollContainer
var _over: bool = false


## True when `uid` can trade places with someone: there is one on the other side.
static func can_swap(of_party: Party, uid: String) -> bool:
	return of_party.index_of(uid) >= 0 and not of_party.at_home().is_empty()


static func make(of_party: Party, of_uid: String) -> TeamSwap:
	var pick := TeamSwap.new()
	pick.name = "TeamSwap"
	pick.party = of_party
	pick.uid = of_uid
	pick._build()
	return pick


func _build() -> void:
	theme = MenuLook.theme()
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	var dim := ColorRect.new()
	dim.name = "Dim"
	dim.color = Color(MenuLook.NIGHT, 0.95)
	dim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(dim)
	var middle := CenterContainer.new()
	middle.name = "Middle"
	middle.mouse_filter = Control.MOUSE_FILTER_IGNORE
	middle.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(middle)
	_column = VBoxContainer.new()
	_column.name = "Column"
	_column.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_column.add_theme_constant_override("separation", 20)
	middle.add_child(_column)
	var mine: Fighter = party.fighters[party.index_of(uid)]
	var joins: bool = not party.on_team(uid)
	_column.add_child(_head(mine, joins))
	_grid = GridContainer.new()
	_grid.name = "Choices"
	_grid.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_grid.add_theme_constant_override("h_separation", int(GAP.x))
	_grid.add_theme_constant_override("v_separation", int(GAP.y))
	# Room inside for the highlight's ring and the flag at a card's corner: the list cuts off what sticks out.
	var room := MarginContainer.new()
	room.name = "Room"
	room.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	for side: String in ["left", "top", "right", "bottom"]:
		room.add_theme_constant_override("margin_" + side, 16)
	room.add_child(_grid)
	_scroll = ScrollContainer.new()
	_scroll.name = "List"
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_scroll.follow_focus = true
	_scroll.scroll_deadzone = 16
	_scroll.add_child(room)
	_column.add_child(_scroll)
	var from: int = 0 if joins else BattleRules.TEAM_SIZE
	var to: int = BattleRules.TEAM_SIZE if joins else party.fighters.size()
	for i: int in range(from, to):
		var card: TeamCard = TeamCard.make(party.fighters[i], i)
		card.name = "Pick%d" % i
		card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		card.grip.visible = false
		card.pressed.connect(_on_pick.bind(card.uid))
		card.focus_entered.connect(func() -> void: TeamLook.sound(self, "look"))
		_grid.add_child(card)
		cards.append(card)
	note = TeamLook.light("Note", "", 28, TeamLook.SUN)
	note.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	note.custom_minimum_size = Vector2(0.0, 38.0)
	_column.add_child(note)
	not_now = Button.new()
	not_now.name = "NotNow"
	not_now.text = "Not now"
	not_now.custom_minimum_size = Vector2(300.0, 88.0)
	not_now.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	not_now.add_theme_font_size_override("font_size", 32)
	MenuLook.rounded_button(not_now)
	not_now.pressed.connect(close)
	_column.add_child(not_now)
	resized.connect(_lay_out)


## The titan's face beside what is asked.
func _head(mine: Fighter, joins: bool) -> HBoxContainer:
	var head := HBoxContainer.new()
	head.name = "Head"
	head.mouse_filter = Control.MOUSE_FILTER_IGNORE
	head.add_theme_constant_override("separation", 26)
	var face: TeamFace = TeamFace.make(mine.species)
	face.custom_minimum_size = Vector2(170.0, 126.0)
	face.sleep(not mine.is_up())
	head.add_child(face)
	var words := VBoxContainer.new()
	words.mouse_filter = Control.MOUSE_FILTER_IGNORE
	words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	words.alignment = BoxContainer.ALIGNMENT_CENTER
	words.add_theme_constant_override("separation", 4)
	head.add_child(words)
	_title = TeamLook.plump(TeamLook.light("Title", ("Who makes room for %s?" if joins else "Who takes %s's place?") % mine.title(), 46), TeamLook.PAPER)
	_title.clip_text = true
	_title.resized.connect(func() -> void: TeamLook.fit(_title, 46))
	words.add_child(_title)
	_under = TeamLook.light("Under", "The one you pick goes to %s. You can always swap back." % LAND if joins
			else "The one you pick joins your team. %s goes to %s." % [mine.title(), LAND], 27)
	_under.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	words.add_child(_under)
	return head


func _ready() -> void:
	_lay_out()
	for i: int in mini(cards.size(), 8):
		TeamLook.arrive(cards[i], 0.03 * i)
	for card: TeamCard in cards:
		card.slide_meter(party.fighters[party.index_of(card.uid)].health_share())
	GameInput.of(self).kind_changed.connect(_on_kind_changed)
	if GameInput.of(self).wants_highlight():
		ScreenKit.focus_soon(first_focus())
	TeamLook.sound(self, "lift")


func _on_kind_changed(_kind: String) -> void:
	if GameInput.of(self).wants_highlight() and not _holds_focus():
		ScreenKit.focus_soon(first_focus())


func _holds_focus() -> bool:
	var on: Control = get_viewport().gui_get_focus_owner()
	return on != null and is_ancestor_of(on)


func first_focus() -> Control:
	return cards[0] if not cards.is_empty() else not_now


func _lay_out() -> void:
	if size.x < 16.0:
		return
	var wide: float = minf(size.x - 2.0 * EDGE, WIDEST)
	_column.custom_minimum_size.x = wide
	_grid.columns = 2 if wide >= TWO_ACROSS else 1
	var lines: int = ceili(float(cards.size()) / _grid.columns)
	var tall: float = lines * TeamCard.TALL + maxi(lines - 1, 0) * GAP.y + 32.0
	# Whole when it fits, else it scrolls between the question and the button.
	_scroll.custom_minimum_size.y = minf(tall, size.y - 430.0)
	_link()


## The d-pad's and Tab's ways: round the cards and the button, never out to the screen underneath.
func _link() -> void:
	var across: int = _grid.columns
	for i: int in cards.size():
		var card: TeamCard = cards[i]
		card.focus_neighbor_left = card.get_path_to(cards[i - 1] if i % across > 0 else card)
		card.focus_neighbor_right = card.get_path_to(cards[i + 1] if i % across < across - 1 and i + 1 < cards.size() else card)
		card.focus_neighbor_top = card.get_path_to(cards[i - across] if i >= across else card)
		card.focus_neighbor_bottom = card.get_path_to(cards[i + across] if i + across < cards.size() else not_now)
	var ring: Array[Button] = []
	ring.assign(cards)
	ring.append(not_now)
	for i: int in ring.size():
		ring[i].focus_next = ring[i].get_path_to(ring[(i + 1) % ring.size()])
		ring[i].focus_previous = ring[i].get_path_to(ring[posmod(i - 1, ring.size())])
	for side: Side in [SIDE_LEFT, SIDE_RIGHT, SIDE_BOTTOM]:
		not_now.set_focus_neighbor(side, not_now.get_path_to(not_now))
	if not cards.is_empty():
		not_now.focus_neighbor_top = not_now.get_path_to(cards[cards.size() - 1])


func _on_pick(other: String) -> void:
	if _over:
		return
	# By who they are: the list may have changed since the cards were made (another copy of the game).
	var a: int = party.index_of(uid)
	var b: int = party.index_of(other)
	if a < 0 or b < 0:
		_say_no("That titan is not here any more.", null)
		return
	var team_at: int = mini(a, b)
	var joins: Fighter = party.fighters[maxi(a, b)]
	var goes: Fighter = party.fighters[team_at]
	if not party.swap_problem(a, b).is_empty():
		_say_no("%s is worn out and can't go first." % joins.title() if not joins.is_up() else party.swap_problem(a, b), _card_of(other))
		return
	party.swap(a, b)
	if party.persist() != OK:
		_put_back(joins.uid, goes.uid)
		# Out of the save's memory too: the next write that works would bring the swap after all.
		party.put()
		_say_no("This could not be saved.", _card_of(other))
		return
	came = joins
	went = goes
	said = "%s is on your team! %s lives in %s now." % [joins.title(), goes.title(), LAND]
	TeamLook.sound(self, "swap")
	_end(true)


## Back as it was, by who they are: the write may have taken in another copy's changes before it failed.
func _put_back(one: String, other: String) -> void:
	var a: int = party.index_of(one)
	var b: int = party.index_of(other)
	if a < 0 or b < 0:
		return
	var moved: Fighter = party.fighters[a]
	party.fighters[a] = party.fighters[b]
	party.fighters[b] = moved


func _card_of(of_uid: String) -> TeamCard:
	for card: TeamCard in cards:
		if card.uid == of_uid:
			return card
	return null


func _say_no(words: String, card: TeamCard) -> void:
	note.text = words
	TeamLook.sound(self, "no")
	for one: TeamCard in cards:
		one.allow()
	if card != null:
		card.refuse()


## Closes it with nothing changed.
func close() -> void:
	_end(false)


func _end(swapped: bool) -> void:
	if _over:
		return
	_over = true
	done.emit(swapped)
	queue_free()


## B and Escape close only this. (Never the router: that would leave the screen underneath.) The buttons that turn a page
## do nothing meanwhile.
func _unhandled_input(event: InputEvent) -> void:
	for turn: StringName in [PauseMenu.PAGE_BEFORE, PauseMenu.PAGE_AFTER]:
		if InputMap.has_action(turn) and event.is_action(turn):
			get_viewport().set_input_as_handled()
			return
	if event.is_action_pressed("ui_cancel") and not event.is_echo():
		get_viewport().set_input_as_handled()
		close()
