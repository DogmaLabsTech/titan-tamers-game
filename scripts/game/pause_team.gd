class_name PauseTeam
extends HBoxContainer
## The pause menu's Team page: every fighter as a card in a list (the team of TEAM_SIZE first, then the ones at
## home; TeamCard), and the one picked shown big: its 3D model alive in its type's painted place (TeamStage), its
## level, type, health, what it has learned (XP) and its moves. Move swaps it with the next one picked (in the team,
## or with one at home; Party.swap keeps a healthy titan in front), and so does dragging a card by its dots onto
## another. Rename opens the name page, Give item uses a Potion, Big Potion or Wake-Up Berry on it. Every change is
## written at once (Party.persist). Cancel while picking where to move steps out of that first.
## Paper and buttons are the menu's own (its theme); the rest is TeamLook's.

## How long two cards take to trade places (seconds).
const PASSING: float = 0.82
const FLIGHT: float = 0.52
## On the way the one that moved goes this far out to the right, the other to the left, and they are
## smaller: all faces stay in sight.
const APART: Vector2 = Vector2(140.0, -58.0)
## How long a line about what just happened stays (seconds).
const SAID: float = 3.0
const LIST_WIDE: float = 508.0
## From this width on the big picture stands beside the words, not over them.
const SIDE_BY_SIDE: float = 960.0
## So much of a card's neighbour is seen past it.
const PEEK: float = 24.0
## The strip under the list, for what tells that more follow.
const STRIP: float = 58.0
const ROOM_TOP: float = 4.0
## How near the list's edge a dragged card scrolls it, and how fast at most (pixels a second).
const EDGE_ZONE: float = 90.0
const EDGE_SPEED: float = 620.0
const FACTS_WIDE: float = 500.0
## A move's card where they stand one under another.
const MOVE_TALL: float = 98.0

var menu: PauseMenu
var party: Party
var scroll: ScrollContainer
var rows: VBoxContainer
var detail: VBoxContainer
var card: PanelContainer
var halves: BoxContainer
var stage: TeamStage
var facts: VBoxContainer
var name_label: Label
var _friend: TextureRect
var species_label: Label
var level_label: Label
var type_pill: PanelContainer
var xp_bar: TeamMeter
var xp_label: Label
var hp_bar: TeamMeter
var hp_label: Label
var moves: BoxContainer
var note: Label
var move_button: Button
var rename_button: Button
var item_button: Button
## The fighter shown (Party.fighters index), and the one waiting to move (-1: none).
var selected: int = 0
var moving: int = -1
## Who is shown: writing may take in another copy's changes, and the team may stand in another order after it.
var _shown: String = ""
var _toast: PanelContainer
var _toast_icon: TextureRect
var _toast_line: HBoxContainer
var _toast_face: TeamFace
var _calm: StyleBoxFlat
var _name_size: int = 46
var _dealt: bool = false
var _scrolled: float = 0.0
var _pointer: Vector2 = Vector2.ZERO
var _dragged: bool = false
var _hush: Tween
var _flying: Tween
## The paintings of the types in the list, held while the page is open: changing titans never waits for one.
var _paintings: Array[Texture2D] = []
var _coming: PackedStringArray = []
## More titans below: an arrow that nods, and words before it.
var _more: HBoxContainer
var _home: Label
## The cards on their way to their new places: uid -> where from (on the screen), and how much of the way is left.
var _from: Dictionary[String, Vector2] = {}
var _way_left: float = 0.0
## Do cards fly (not in the tests, unless one asks for it)?
var flies: bool = DisplayServer.get_name() != "headless"
## Where each row lies in the list, whatever it is doing.
var _rest: Array[float] = []
## Another one goes first now: the flag comes to its card when it is there.
var _led: bool = false


static func make(of_menu: PauseMenu) -> PauseTeam:
	var page := PauseTeam.new()
	page.name = "Team"
	page.menu = of_menu
	page.party = of_menu.party
	page._build()
	return page


## What stands in the big picture (null until its model is read).
var figure: Node3D:
	get:
		return stage.subject.get_child(0) as Node3D if stage.subject != null else null


func _build() -> void:
	add_theme_constant_override("separation", 26)
	_build_list()
	detail = VBoxContainer.new()
	detail.name = "Detail"
	detail.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	detail.add_theme_constant_override("separation", 16)
	add_child(detail)
	card = PanelContainer.new()
	card.name = "Card"
	card.size_flags_vertical = Control.SIZE_EXPAND_FILL
	detail.add_child(card)
	halves = BoxContainer.new()
	halves.name = "Halves"
	halves.vertical = true
	halves.add_theme_constant_override("separation", 14)
	card.add_child(halves)
	stage = TeamStage.make()
	stage.size_flags_vertical = Control.SIZE_EXPAND_FILL
	stage.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	halves.add_child(stage)
	_build_toast()
	facts = VBoxContainer.new()
	facts.name = "Facts"
	facts.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	facts.alignment = BoxContainer.ALIGNMENT_CENTER
	facts.add_theme_constant_override("separation", 10)
	halves.add_child(facts)
	_build_facts()
	var actions := HBoxContainer.new()
	actions.name = "Actions"
	actions.add_theme_constant_override("separation", 20)
	detail.add_child(actions)
	move_button = TeamLook.button("Move", "Move", "swap", 92.0, 30, _on_move)
	rename_button = TeamLook.button("Rename", "Rename", "pencil", 92.0, 30, _on_rename)
	item_button = TeamLook.button("GiveItem", "Give item", "potion", 92.0, 30, _on_give_item)
	for b: Button in [move_button, rename_button, item_button]:
		actions.add_child(b)
	for b: Button in [move_button, rename_button, item_button]:
		b.focus_entered.connect(func() -> void:
			_aim_at(-1)
			if moving >= 0:
				say("Pick where %s goes." % party.fighters[moving].title(), "swap")
			_hints())
	for b: Button in [move_button, rename_button, item_button]:
		b.focus_exited.connect(_hints)
	detail.resized.connect(_lay_out)
	refresh()


func _build_list() -> void:
	scroll = ScrollContainer.new()
	scroll.name = "List"
	scroll.custom_minimum_size = Vector2(LIST_WIDE, 0.0)
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	# (_bring scrolls to the highlight: follow_focus would go after a card on its way.)
	# A small wobble of a finger is still a tap.
	scroll.scroll_deadzone = 16
	# Under it a strip: an arrow while more follow, and how many are at home while they are out of sight.
	var around := VBoxContainer.new()
	around.name = "Around"
	around.add_theme_constant_override("separation", 0)
	add_child(around)
	around.add_child(scroll)
	var strip := CenterContainer.new()
	strip.name = "Strip"
	strip.custom_minimum_size = Vector2(0.0, STRIP)
	strip.mouse_filter = Control.MOUSE_FILTER_IGNORE
	around.add_child(strip)
	_more = HBoxContainer.new()
	_more.name = "More"
	_more.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_more.add_theme_constant_override("separation", 12)
	strip.add_child(_more)
	_home = TeamLook.light("Words", "", 28)
	_more.add_child(_home)
	var arrow := Panel.new()
	arrow.name = "Arrow"
	arrow.mouse_filter = Control.MOUSE_FILTER_IGNORE
	arrow.custom_minimum_size = Vector2(46.0, 46.0)
	arrow.add_theme_stylebox_override("panel", TeamLook.face(TeamLook.SUN, 23, TeamLook.PAPER, 4))
	arrow.draw.connect(func() -> void:
		var nod: float = 2.5 * sin(Time.get_ticks_msec() * 0.005)
		arrow.draw_polyline([Vector2(12.0, 18.0 + nod), Vector2(23.0, 30.0 + nod), Vector2(34.0, 18.0 + nod)], TeamLook.INK, 6.0, true))
	_more.add_child(arrow)
	# Let go between two cards, a dragged one goes to the nearest. (Anywhere in the list may be right by then: it is
	# asked only when the finger moves, and the list may have scrolled under it since.)
	scroll.set_drag_forwarding(Callable(),
		func(_at: Vector2, data: Variant) -> bool: return data is Dictionary and (data as Dictionary).get("kind") == TeamCard.DRAG_KIND,
		func(_at: Vector2, data: Variant) -> void: _on_dropped(str((data as Dictionary)["uid"]), _card_at(_pointer)))
	# Room inside for the highlight's ring, the corner labels and a card that grows: the list cuts off what sticks out.
	var room := MarginContainer.new()
	room.name = "Room"
	room.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	for side: Array in [["left", 26], ["right", 20], ["top", 4], ["bottom", 18]]:
		room.add_theme_constant_override("margin_" + side[0], side[1])
	scroll.add_child(room)
	rows = VBoxContainer.new()
	rows.name = "Rows"
	rows.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	rows.add_theme_constant_override("separation", 15)
	room.add_child(rows)
	rows.sort_children.connect(_place_flying)
	rows.sort_children.connect(_fade_edges)
	scroll.get_v_scroll_bar().value_changed.connect(func(_to: float) -> void: _fade_edges())


func _build_facts() -> void:
	var top := HBoxContainer.new()
	top.name = "Top"
	top.add_theme_constant_override("separation", 14)
	facts.add_child(top)
	_friend = FriendshipHearts.badge(40.0)
	top.add_child(_friend)
	name_label = TeamLook.plump(TeamLook.ink("Name", "", 46))
	name_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	name_label.clip_text = true
	name_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	name_label.resized.connect(func() -> void: FriendshipHearts.fit_name(name_label, _name_size))
	top.add_child(name_label)
	level_label = TeamLook.ink("Level", "", 34)
	level_label.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	top.add_child(level_label)
	species_label = TeamLook.ink("Species", "", 25, TeamLook.SOFT)
	species_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	facts.add_child(species_label)
	var bars := GridContainer.new()
	bars.name = "Bars"
	bars.columns = 3
	bars.add_theme_constant_override("h_separation", 12)
	bars.add_theme_constant_override("v_separation", 8)
	facts.add_child(bars)
	bars.add_child(TeamLook.picture("heal", 34.0))
	hp_bar = TeamMeter.make("HealthBar", 26.0, TeamLook.GOOD, true)
	bars.add_child(hp_bar)
	hp_label = TeamLook.ink("Health", "", 26)
	bars.add_child(hp_label)
	bars.add_child(TeamLook.picture("cosmic", 34.0))
	xp_bar = TeamMeter.make("Xp", 26.0, TeamLook.LEARN)
	bars.add_child(xp_bar)
	xp_label = TeamLook.ink("Learned", "", 26)
	bars.add_child(xp_label)
	for l: Label in [hp_label, xp_label]:
		l.custom_minimum_size = Vector2(206.0, 0.0)
	moves = BoxContainer.new()
	moves.name = "Moves"
	moves.add_theme_constant_override("separation", 12)
	facts.add_child(moves)


## What just happened or what to do next, on a dark label over the big picture's lower edge.
func _build_toast() -> void:
	type_pill = TeamLook.pill("Type", "Fire", TeamLook.INK, TeamLook.PAPER, 26, "fire")
	type_pill.position = Vector2(14.0, 14.0)
	stage.add_child(type_pill)
	_toast = PanelContainer.new()
	_toast.name = "Toast"
	_toast.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var dark: StyleBoxFlat = TeamLook.face(Color(TeamLook.INK, 0.92), 22, TeamLook.SUN, 3)
	dark.content_margin_left = 22.0
	dark.content_margin_right = 22.0
	dark.content_margin_top = 8.0
	dark.content_margin_bottom = 8.0
	_calm = dark
	_toast.add_theme_stylebox_override("panel", dark)
	_toast.visible = false
	# Room of its own: a long line grows up from the picture's lower edge.
	var room := MarginContainer.new()
	room.name = "ToastRoom"
	room.mouse_filter = Control.MOUSE_FILTER_IGNORE
	room.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 14)
	stage.add_child(room)
	_toast.size_flags_vertical = Control.SIZE_SHRINK_END
	room.add_child(_toast)
	note = TeamLook.ink("Note", "", 28, TeamLook.PAPER)
	note.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	note.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_toast_line = HBoxContainer.new()
	_toast_line.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_toast_line.add_theme_constant_override("separation", 12)
	_toast.add_child(_toast_line)
	_toast_icon = TeamLook.picture("swap", 40.0)
	_toast_line.add_child(_toast_icon)
	_toast_line.add_child(note)


## The picture over the words, or beside them where the page is wide (the moves then stand one under another).
func _lay_out() -> void:
	var side: bool = detail.size.x >= SIDE_BY_SIDE
	halves.vertical = not side
	halves.add_theme_constant_override("separation", 24 if side else 14)
	facts.size_flags_horizontal = Control.SIZE_FILL if side else Control.SIZE_EXPAND_FILL
	facts.custom_minimum_size = Vector2(FACTS_WIDE if side else 0.0, 0.0)
	facts.add_theme_constant_override("separation", 26 if side else 10)
	var turned: bool = moves.vertical != side
	moves.vertical = side
	_name_size = 58 if side else 46
	level_label.add_theme_font_size_override("font_size", 40 if side else 34)
	for bar: TeamMeter in [hp_bar, xp_bar]:
		bar.custom_minimum_size.y = 32.0 if side else 26.0
	species_label.add_theme_font_size_override("font_size", 29 if side else 25)
	FriendshipHearts.fit_name(name_label, _name_size)
	# A long name is written smaller; what stands under it stays where it is.
	name_label.custom_minimum_size.y = name_label.get_theme_font("font").get_height(_name_size)
	if turned:
		_show_moves(party.fighters[selected])


func _ready() -> void:
	# The cards are dealt out once, as the page opens.
	_dealt = true
	for i: int in party.fighters.size():
		if row(i) != null and i < 8:
			TeamLook.arrive(row(i), 0.03 * i)
	for i: int in party.fighters.size():
		row(i).slide_meter(party.fighters[i].health_share())
	if DisplayServer.get_name() == "headless":
		return  # Its renderer cannot take a picture from another thread.
	for f: Fighter in party.fighters:
		var path: String = TeamLook.FRONT % f.species.type
		if not _coming.has(path) and ResourceLoader.exists(path) and ResourceLoader.load_threaded_request(path) == OK:
			_coming.append(path)


func first_focus() -> Control:
	return row(selected)


## For the menu's bottom line: what the controller's and the keyboard's buttons do here now.
func acts() -> Array:
	if moving < 0:
		return [["pick", "Pick"], ["back", "Back"]]
	if move_button.has_focus():
		return [["pick", "Stop"], ["back", "Stop"]]
	var on_a_card: bool = is_inside_tree() and get_viewport().gui_get_focus_owner() is TeamCard
	return [["pick", "Swap here" if on_a_card else "Pick"], ["back", "Stop"]]


## The same for a finger or the mouse.
func tip() -> String:
	return "Tap the titan to swap with." if moving >= 0 else "Drag a card by its dots to move it. Tap your titan to say hello."


## The list card of fighter `index`.
func row(index: int) -> TeamCard:
	return rows.get_node_or_null("Row%d" % index) as TeamCard


func _index_of(uid: String) -> int:
	for i: int in party.fighters.size():
		if party.fighters[i].uid == uid:
			return i
	return -1


## Builds the list again and shows the picked fighter.
func refresh() -> void:
	for child: Node in rows.get_children():
		rows.remove_child(child)
		child.queue_free()
	selected = _index_of(_shown) if _index_of(_shown) >= 0 else clampi(selected, 0, party.fighters.size() - 1)
	for i: int in party.fighters.size():
		if i == 0:
			_heading("Team", "Team")
		elif i == BattleRules.TEAM_SIZE:
			_heading("AtHome", "In %s" % TeamSwap.LAND)
		var made: TeamCard = TeamCard.make(party.fighters[i], i, i < BattleRules.TEAM_SIZE)
		made.pressed.connect(_on_row_pressed.bind(i))
		made.focus_entered.connect(_on_row_focused.bind(i))
		made.dropped.connect(_on_dropped.bind(i))
		rows.add_child(made)
		if _dealt:
			made.meter.slide_to(party.fighters[i].health_share(), 0.0)
	for i: int in party.fighters.size():
		row(i).focus_neighbor_right = row(i).get_path_to(move_button)
		# Told outright: one that is scrolled out of the list would not be found.
		if i > 0:
			row(i).focus_neighbor_top = row(i).get_path_to(row(i - 1))
			row(i - 1).focus_neighbor_bottom = row(i - 1).get_path_to(row(i))
	show_fighter(selected)
	_hints()


func _heading(node_name: String, text: String) -> void:
	var line := HBoxContainer.new()
	line.name = node_name
	line.mouse_filter = Control.MOUSE_FILTER_IGNORE
	line.add_theme_constant_override("separation", 10)
	line.add_child(TeamLook.picture("flag" if node_name == "Team" else "home", 34.0))
	var count: int = mini(party.fighters.size(), BattleRules.TEAM_SIZE) if node_name == "Team" else party.fighters.size() - BattleRules.TEAM_SIZE
	line.add_child(TeamLook.plump(TeamLook.light("Words", text, 30)))
	line.add_child(TeamLook.light("Count", "%d of %d" % [count, BattleRules.TEAM_SIZE] if node_name == "Team" else str(count), 25, TeamLook.SUN))
	rows.add_child(line)


func _hints() -> void:
	if is_inside_tree() and menu.has_method("show_hints"):
		menu.call("show_hints")


## Says something on the big picture ("" takes it away), with an icon before it.
func say(text: String, icon_name: String = "") -> void:
	if _hush != null:
		_hush.kill()
	for i: int in party.fighters.size():
		if row(i) != null:
			row(i).allow()
	if _toast_face != null:
		_toast_face.queue_free()
		_toast_face = null
	note.text = text
	_toast.visible = not text.is_empty()
	stage.step_back(not text.is_empty())
	if text.is_empty():
		return
	_toast_icon.visible = not icon_name.is_empty()
	if not icon_name.is_empty():
		_toast_icon.texture = TeamLook.icon(icon_name)
	_toast.add_theme_stylebox_override("panel", _calm)
	TeamLook.swell(_toast, 1.0)


## What was said goes away by itself.
func _hush_after(seconds: float) -> void:
	if is_inside_tree():
		_hush = create_tween()
		_hush.tween_interval(seconds)
		_hush.tween_callback(say.bind(""))


## Says no, in red; `about`: whose fault it is, shown by its face (its card shakes too: _swap).
func refuse(text: String, about: Fighter = null) -> void:
	say(text)
	if about != null:
		_toast_face = TeamFace.make(about.species)
		_toast_face.custom_minimum_size = Vector2(84.0, 60.0)
		_toast_face.sleep(not about.is_up())
		_toast_line.add_child(_toast_face)
		_toast_line.move_child(_toast_face, 0)
	var red := _calm.duplicate() as StyleBoxFlat
	red.bg_color = Color(0.46, 0.17, 0.22, 0.95)
	red.border_color = Color(1.0, 0.62, 0.55)
	_toast.add_theme_stylebox_override("panel", red)
	_hush_after(SAID * 1.5)
	TeamLook.sound(self, "no")


## A card on its way out of the list fades, and is gone before half of it is cut off: no hard line through a card.
func _fade_edges() -> void:
	if not is_inside_tree() or scroll.size.y < 1.0:
		return
	for child: Node in rows.get_children():
		var line := child as Control
		var top_edge: float = line.position.y + ROOM_TOP - scroll.scroll_vertical
		var seen: float = minf(top_edge + line.size.y, scroll.size.y) - maxf(top_edge, 0.0)
		line.modulate.a = smoothstep(0.5, 0.95, seen / maxf(line.size.y, 1.0))
	# (Not taken out of its strip: that would lay the list out again.)
	_more.modulate.a = 1.0 if scroll.scroll_vertical + scroll.size.y < rows.size.y - TeamCard.TALL * 0.4 else 0.0
	var home := rows.get_node_or_null("AtHome") as Control
	_home.visible = home != null and home.modulate.a < 0.5 and home.position.y > scroll.scroll_vertical
	_home.text = "%d in %s" % [party.fighters.size() - BattleRules.TEAM_SIZE, TeamSwap.LAND]


func _input(event: InputEvent) -> void:
	# Where the finger or the mouse is, as the events say: asking the system for the pointer misses fingers.
	if event is InputEventMouse:
		_pointer = (scroll.make_input_local(event) as InputEventMouse).position


func _exit_tree() -> void:
	# A picture asked for in the background must be fetched, or its reading stays open.
	for path: String in _coming:
		ResourceLoader.load_threaded_get(path)
	_coming.clear()


## While a card is dragged: the one under it says so, and held near the list's top or bottom it scrolls the list, so it
## can go from the team to home.
func _process(delta: float) -> void:
	for path: String in _coming:
		if ResourceLoader.load_threaded_get_status(path) != ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			_paintings.append(ResourceLoader.load_threaded_get(path) as Texture2D)
			_coming.remove_at(_coming.find(path))
			break
	if _more.is_visible_in_tree():
		_more.get_node("Arrow").queue_redraw()
	if not get_viewport().gui_is_dragging():
		if _dragged:
			_dragged = false
			_aim_at(-1)
		return
	_dragged = true
	var under: int = _card_at(_pointer)
	var taken: Variant = get_viewport().gui_get_drag_data()
	_aim_at(under if not taken is Dictionary or under != _index_of(str((taken as Dictionary).get("uid"))) else -1)
	if _pointer.x < 0.0 or _pointer.x > scroll.size.x:
		return
	var push: float = clampf((_pointer.y - scroll.size.y + EDGE_ZONE) / EDGE_ZONE, 0.0, 1.0) - clampf((EDGE_ZONE - _pointer.y) / EDGE_ZONE, 0.0, 1.0)
	_scrolled = _scrolled + push * EDGE_SPEED * delta if push != 0.0 else 0.0
	var whole: int = int(_scrolled)
	scroll.scroll_vertical += whole
	_scrolled -= whole


## The card at a point of the list, or the nearest one when that is between two (-1: none).
func _card_at(at: Vector2) -> int:
	if not Rect2(Vector2.ZERO, scroll.size).has_point(at):
		return -1
	var best: int = -1
	var nearest: float = PEEK
	for i: int in party.fighters.size():
		var y: float = row(i).position.y + ROOM_TOP - scroll.scroll_vertical
		var off: float = maxf(maxf(y - at.y, at.y - y - row(i).size.y), 0.0)
		if off < nearest:
			nearest = off
			best = i
	return best


## Card `index` is the one to trade places with (-1: none is).
func _aim_at(index: int) -> void:
	for i: int in party.fighters.size():
		if row(i) != null:
			row(i).aim(i == index)


## Scrolls so that card `index` is seen whole, with the heading over the first one and a bit of its neighbours.
func _bring(index: int) -> void:
	var card_there: TeamCard = row(index)
	if card_there == null or not is_inside_tree() or index >= _rest.size():
		return
	var top_edge: float = 0.0 if index == 0 else _rest[index] - PEEK
	var end_edge: float = _rest[index] + card_there.size.y + PEEK
	if scroll.scroll_vertical > top_edge:
		scroll.scroll_vertical = floori(top_edge)
	elif scroll.scroll_vertical + scroll.size.y < end_edge:
		scroll.scroll_vertical = ceili(end_edge - scroll.size.y)


func _on_row_focused(index: int) -> void:
	# A finger or the mouse picks by letting go (pressed): it may only be scrolling.
	if not GameInput.of(self).wants_highlight():
		return
	_bring.call_deferred(index)
	if moving < 0:
		if index != selected:
			say("")
			TeamLook.sound(self, "look")
		show_fighter(index)
		return
	_aim_at(index if index != moving else -1)
	if index != moving:
		TeamLook.sound(self, "look")
		say("Swap %s and %s?" % [party.fighters[moving].title(), party.fighters[index].title()], "swap")
	else:
		say("Pick where %s goes." % party.fighters[moving].title(), "swap")


func _on_row_pressed(index: int) -> void:
	if moving >= 0:
		_swap(moving, index)
		return
	if index != selected:
		say("")
	show_fighter(index)
	row(index).face.hop()
	# With a controller or the keyboard a pick goes on to what can be done with it.
	if GameInput.of(self).wants_highlight():
		ScreenKit.focus_soon(move_button)


## A card was dragged onto card `index`.
func _on_dropped(uid: String, index: int) -> void:
	var from: int = _index_of(uid)
	# The list may have scrolled under a finger that held still.
	if _card_at(_pointer) >= 0:
		index = _card_at(_pointer)
	if from >= 0 and index >= 0:
		# The drop is still being told round: the cards are made anew after it.
		_swap.call_deferred(from, index)


## The two trade places, are saved, and their cards fly to where they go now.
func _swap(from: int, to: int) -> void:
	moving = -1
	if from == to:
		say("")
		refresh()
		_focus_row(to)
		return
	var problem: String = party.swap_problem(from, to)
	if not problem.is_empty():
		var down: Fighter = party.fighters[to if from == 0 else from]
		var tired: bool = not down.is_up()
		refresh()
		_focus_row(selected)
		refuse("%s is worn out%sand can't go first." % [down.title(), "\n" if moves.vertical else " "] if tired else problem, down if tired else null)
		if tired:
			row(_index_of(down.uid)).refuse()
		return
	var uids: Array[String] = [party.fighters[from].uid, party.fighters[to].uid]
	var names: Array[String] = [party.fighters[from].title(), party.fighters[to].title()]
	var places: Array[Vector2] = [rows.global_position + row(from).position, rows.global_position + row(to).position]
	party.swap(from, to)
	_shown = uids[0]
	if menu.persist():
		say("")
		TeamLook.sound(self, "swap")
		_fly(uids, places, func() -> void:
			if moving < 0 and note.text.is_empty():
				say("%s and %s traded places!" % names, "swap")
				_hush_after(SAID))
	else:
		# Back as it was, by hand: swap() could refuse the way back (a worn-out titan was in front). By who they are:
		# the write may have taken in another copy's changes before it failed.
		var one: int = _index_of(uids[0])
		var other: int = _index_of(uids[1])
		if one >= 0 and other >= 0:
			var moved: Fighter = party.fighters[one]
			party.fighters[one] = party.fighters[other]
			party.fighters[other] = moved
		refuse("This could not be saved.")
	refresh()
	_focus_row(selected)


## The cards of `uids` will come from the places they had (`places`, on the screen) as soon as the new list is laid out;
## `landed` is called when they are there.
func _fly(uids: Array[String], places: Array[Vector2], landed: Callable) -> void:
	if not is_inside_tree() or not flies:
		landed.call()
		return
	if _flying != null:
		_flying.kill()
	_from.clear()
	for k: int in uids.size():
		_from[uids[k]] = places[k]
	_way_left = 1.0
	# They fly out over the list's sides. (What is scrolled out of it is see-through: _fade_edges.)
	scroll.clip_contents = false
	# Those are not cut off for a finger either then, and lie under the menu's Back button.
	rows.mouse_behavior_recursive = Control.MOUSE_BEHAVIOR_DISABLED
	_led = uids.has(party.fighters[0].uid)
	_flying = create_tween()
	_flying.tween_method(func(left: float) -> void:
		_way_left = left
		rows.queue_sort(), 1.0, 0.0, FLIGHT)
	_flying.tween_callback(func() -> void:
		_from.clear()
		scroll.clip_contents = true
		rows.mouse_behavior_recursive = Control.MOUSE_BEHAVIOR_INHERITED
		if row(0) != null:
			row(0).lead(true)
		_led = false
		_say_where()
		_mark()
		landed.call())


## Right after the list laid its cards out, before they are drawn: the one that moved goes first, in front and a
## little to the right; the other gives way to the left, under it. Neither goes behind a card they pass.
func _place_flying() -> void:
	_rest.clear()
	for i: int in party.fighters.size():
		_rest.append(row(i).position.y if row(i) != null else 0.0)
	if moving >= 0 and row(moving) != null:
		row(moving).keep_lifted()
	if _from.is_empty():
		return
	row(0).lead(not _led)
	var first: bool = true
	for uid: String in _from:
		var made: TeamCard = row(_index_of(uid))
		if made != null:
			var gone: float = 1.0 - _way_left
			gone = clampf(gone * 1.1 if first else (gone - 0.09) * 1.1, 0.0, 1.0)
			var left: float = 1.0 - float(Tween.interpolate_value(0.0, 1.0, gone, 1.0, Tween.TRANS_CUBIC, Tween.EASE_IN_OUT))
			made.position += (_from[uid] - rows.global_position - made.position) * left
			made.position.x += sin(gone * PI) * (APART.x if first else APART.y)
			made.pivot_offset = made.size / 2.0
			made.scale = Vector2.ONE * lerpf(1.0, PASSING, sin(gone * PI))
			# Both in front of the cards they pass, the one that was moved on top.
			made.z_index = 3 if first else 2
		first = false


## Shows fighter `index` in the detail side.
func show_fighter(index: int) -> void:
	if index < 0 or index >= party.fighters.size():
		return
	var way: float = 0.0 if index == selected else signf(index - selected)
	selected = index
	var f: Fighter = party.fighters[index]
	var other: bool = _shown != f.uid
	_shown = f.uid
	_friend.visible = f.hearts() == Fighter.FULL_HEARTS
	name_label.text = f.title()
	FriendshipHearts.fit_name(name_label, _name_size)
	level_label.text = "Level %d" % f.level
	_say_where()
	var type: String = TeamLook.type_icon(f.species.type)
	TeamLook.say(type_pill, f.species.type.capitalize())
	(type_pill.get_node("Row/Icon") as TextureRect).texture = TeamLook.icon(type)
	type_pill.size = Vector2.ZERO
	hp_label.text = "Health %d / %d" % [f.hp(), f.max_hp()] if f.is_up() else "Worn out (0 / %d)" % f.max_hp()
	hp_label.add_theme_color_override("font_color", TeamLook.INK if f.is_up() else TeamLook.BAD.darkened(0.15))
	if other:
		hp_bar.fill_to(f.health_share())
	else:
		hp_bar.slide_to(f.health_share())
	var top_level: bool = f.level >= BattleRules.MAX_LEVEL
	xp_label.text = "Top level!" if top_level else "%d to level %d" % [BattleRules.XP_PER_LEVEL - f.xp, f.level + 1]
	var learned: float = 1.0 if top_level else float(f.xp) / float(BattleRules.XP_PER_LEVEL)
	if other:
		xp_bar.fill_to(learned)
	else:
		xp_bar.slide_to(learned)
	_show_moves(f)
	stage.show_titan(f.species, not f.is_up(), way)
	var near: Array[String] = []
	for i: int in [index + 1, index - 1]:
		if i >= 0 and i < party.fighters.size():
			near.append(party.fighters[i].species.id)
	stage.read_ahead(near)
	for b: Button in [move_button, rename_button, item_button]:
		b.focus_neighbor_left = b.get_path_to(row(index)) if b == move_button else NodePath()
		b.focus_neighbor_top = b.get_path_to(row(index))
	_mark()


## What kind it is and where it stands: first only when its card is there (_fly).
func _say_where() -> void:
	var f: Fighter = party.fighters[selected]
	var where: String = "in the team" if selected < BattleRules.TEAM_SIZE else "lives in %s" % TeamSwap.LAND
	if selected == 0 and f.is_up() and not _led:
		where = "goes first in a fight"
	species_label.text = "%s, %s" % [f.species.name, where] if not f.nickname.is_empty() else where.substr(0, 1).to_upper() + where.substr(1)


func _mark() -> void:
	# While a card is lifted these are quieter; pressed all the same, they stop the picking and do their work.
	for b: Button in [rename_button, item_button]:
		b.modulate.a = 0.75 if moving >= 0 else 1.0
	for i: int in party.fighters.size():
		if row(i) != null:
			row(i).mark(i == selected, i == moving)


## The names of the moves on show.
func move_names() -> PackedStringArray:
	var names: PackedStringArray = []
	for child: Node in moves.get_children():
		names.append((child.find_child("Name", true, false) as Label).text)
	return names


func _show_moves(f: Fighter) -> void:
	for child: Node in moves.get_children():
		moves.remove_child(child)
		child.queue_free()
	for id: String in f.species.moves:
		var made: PanelContainer = _move_card(party.titans.get_move(id), id)
		made.custom_minimum_size.y = MOVE_TALL if moves.vertical else 0.0
		moves.add_child(made)


## One move: its type's colour and icon, its name, and what it does in a few words.
func _move_card(move: GameTitans.Move, id: String) -> PanelContainer:
	var pixels: int = 31 if moves.vertical else 26
	var known: GameTitans.Move = move if move != null else GameTitans.Move.new()
	var p := PanelContainer.new()
	p.name = id.to_pascal_case().replace("-", "")
	p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var tint: Color = {"guard": Color(0.76, 0.85, 1.0), "heal": Color(1.0, 0.80, 0.84)}.get(known.kind, TeamLook.TYPES.get(known.type, TeamLook.TYPES[""]))
	# Printed on the paper, not a button: no edge, a soft colour, the icon on a round patch.
	var back: StyleBoxFlat = TeamLook.face(Color(tint, 0.55), 18)
	back.set_content_margin_all(9.0)
	p.add_theme_stylebox_override("panel", back)
	var line := HBoxContainer.new()
	line.mouse_filter = Control.MOUSE_FILTER_IGNORE
	line.add_theme_constant_override("separation", 16 if moves.vertical else 8)
	p.add_child(line)
	var wide: float = 66.0 if moves.vertical else 46.0
	var patch := PanelContainer.new()
	patch.mouse_filter = Control.MOUSE_FILTER_IGNORE
	patch.custom_minimum_size = Vector2(wide, wide)
	patch.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	patch.add_theme_stylebox_override("panel", TeamLook.face(tint.darkened(0.06), roundi(wide / 2.0)))
	var badge: TextureRect = TeamLook.picture(TeamLook.move_icon(known), wide * 0.70)
	badge.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	patch.add_child(badge)
	line.add_child(patch)
	var words := VBoxContainer.new()
	words.mouse_filter = Control.MOUSE_FILTER_IGNORE
	words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	words.alignment = BoxContainer.ALIGNMENT_CENTER
	words.add_theme_constant_override("separation", -2)
	line.add_child(words)
	var title: Label = TeamLook.ink("Name", known.name if move != null else id, pixels)
	title.clip_text = true
	title.resized.connect(func() -> void: TeamLook.fit(title, pixels))
	words.add_child(title)
	words.add_child(TeamLook.ink("Does", _does(known), pixels - 3, TeamLook.SOFT))
	return p


## What a move does, as short as can be.
static func _does(move: GameTitans.Move) -> String:
	match move.kind:
		"guard":
			return "Keeps safe"
		"heal":
			return "Heals"
	var strong_on: String = BattleRules.BEATS.get(move.type, "")
	if not strong_on.is_empty():
		return "Beats " + strong_on
	return "Very strong" if move.power >= 9 else "Hits hard"


func _focus_row(index: int) -> void:
	if GameInput.of(self).wants_highlight() and row(index) != null:
		ScreenKit.focus_soon(row(index))


func _on_move() -> void:
	if moving >= 0:
		cancel_step()
		return
	if party.fighters.size() < 2:
		say("You need two titans to move one.")
		_hush_after(SAID)
		return
	moving = selected
	say("Pick where %s goes." % party.fighters[selected].title(), "swap")
	TeamLook.sound(self, "lift")
	_mark()
	_hints()
	_focus_row(selected)


func _stop_moving() -> void:
	if moving >= 0:
		moving = -1
		_aim_at(-1)
		say("")
		_mark()
		_hints()


## Cancel while picking where to move: stop picking (the menu then stays on this page).
func cancel_step() -> bool:
	if moving < 0:
		return false
	_stop_moving()
	_focus_row(selected)
	return true


func _on_rename() -> void:
	_stop_moving()
	say("")
	menu.push(PauseRename.make(menu, selected), "Rename")


## It has a new name (the name page is gone): it is glad.
func named(uid: String) -> void:
	var at: int = _index_of(uid)
	if at < 0:
		return
	show_fighter(at)
	say("Hello, %s!" % party.fighters[at].title())
	_hush_after(SAID)
	TeamLook.sound(self, "named")
	TeamLook.sparkle(stage)
	stage.hello()


func _on_give_item() -> void:
	_stop_moving()
	say("")
	# By who it is, not by its place: writing may read another copy's changes, and the team may stand in another order.
	var uid: String = party.fighters[selected].uid
	var list: Callable = func() -> Array[Array]:
		var choices: Array[Array] = []
		for item: String in GameItems.bag_items():
			choices.append([item, "%s  x%d" % [GameItems.title(item), party.item_count(item)], party.item_problem(item, _index_of(uid)), GameItems.says(item)])
		return choices
	var act: Callable = func(item: String) -> String:
		var at: int = _index_of(uid)
		return menu.use_item(item, at) if at >= 0 else "That titan is not here any more."
	menu.push(PauseChoice.make(menu, list, act, "Pick an item for %s." % party.fighters[selected].title()), "Give item")
