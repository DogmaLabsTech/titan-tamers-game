class_name PauseMap
extends HBoxContainer
## The pause menu's Map page: the island painted as in a storybook (MapView), each place of GamePlaces under its name and
## its gym's badge (MapPin: the button spot(id)), and beside it a card about the chosen place (MapCard). Places that are
## not open yet are only a pencil drawing on bare paper; the paint washes over one the first time the map is seen after
## it opened. The tamer's face stands where the tamer is, a star where to go, and gold dots march along the road there.
##
## Touch and mouse: drag the map, pinch or turn the wheel to come nearer (or the + and - buttons), tap a place to read
## about it, tap it again to come near, tap Travel to go. Controller and keyboard: the d-pad or arrows go from place to
## place, A comes near and then stands on Travel, A again goes there, B steps back out; the right stick slides, the triggers (+ and -) grow.
##
## Travel takes the tamer to an open place as a signpost does (PlaceTravel.go); travel_problem() says when it cannot.
## Under the title: where the tamer is in words and the goal line, the story's (StoryBook.shared().goal, the same as
## Story Mode's top line) once the story has begun for this save (STORY_BEGUN), else the badges' (GamePlaces.goal: a
## save from before the story, whose welcome back has not played yet).

## The story flag set by its first scene (data/story/chapter1.json).
const STORY_BEGUN: String = "met_rowan"
## How near the map comes for a chosen place.
const CLOSE: float = 2.1
const WASH_TIME: float = 2.4
## Where the d-pad goes from each place.
const WAYS: Dictionary[String, Dictionary] = {
	"hearthfield": {SIDE_TOP: "shellport", SIDE_RIGHT: "cinder-hollow"},
	"shellport": {SIDE_BOTTOM: "hearthfield", SIDE_RIGHT: "cinder-hollow", SIDE_TOP: "starfall-summit"},
	"cinder-hollow": {SIDE_LEFT: "hearthfield", SIDE_RIGHT: "galecrest", SIDE_TOP: "starfall-summit", SIDE_BOTTOM: "hearthfield"},
	"galecrest": {SIDE_LEFT: "cinder-hollow", SIDE_TOP: "starfall-summit"},
	"starfall-summit": {SIDE_LEFT: "shellport", SIDE_BOTTOM: "galecrest"},
}

## The places the map has shown open, by save file: a place that is new since then is painted while the player looks.
static var _seen: Dictionary[String, Array] = {}

var menu: PauseMenu
var here_area: String = GamePlaces.HEARTHFIELD
## The place the card tells about.
var chosen: String = GamePlaces.HEARTHFIELD
var board: MapView
var life: MapLife
var pins: Control
var card: MapCard
var where_label: Label
var goal_label: Label
## A name at the board's edge is still on its way to its spot.
var _sliding: bool = false
var note: Label
var nearer: Button
var farther: Button
var find_me: Button
var words_sheet: Control
var buttons: Control
var _room: String = ""
## The tamer is behind a star gate: the map shows it in the wild area the gate stands in (GamePlaces.on_map).
var _beyond: bool = false
var _wash: Tween


static func make(of_menu: PauseMenu) -> PauseMap:
	var page := PauseMap.new()
	page.name = "Map"
	page.menu = of_menu
	page._build()
	return page


func _build() -> void:
	add_theme_constant_override("separation", 22)
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS  # The pictures are drawn smaller than they are.
	board = MapView.make()
	board.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	board.size_flags_vertical = Control.SIZE_EXPAND_FILL
	add_child(board)
	# What is on the board ends under the frame, whose round corners the board's own square ones would stick out of.
	var window := _plain("Window", 12.0)
	window.clip_contents = true
	board.add_child(window)
	var plane := _plain("Plane", -12.0)
	window.add_child(plane)
	life = MapLife.make(board)
	plane.add_child(life)
	pins = Control.new()
	pins.name = "Places"
	pins.mouse_filter = Control.MOUSE_FILTER_IGNORE
	pins.set_anchors_preset(Control.PRESET_FULL_RECT)
	plane.add_child(pins)
	for id: String in GamePlaces.ORDER:
		var pin: MapPin = MapPin.make(id)
		pin.pressed.connect(_on_pin.bind(id))
		pin.button_down.connect(board.hold)
		pin.focus_entered.connect(_on_highlight.bind(id))
		pins.add_child(pin)
	plane.add_child(life.over)
	board.add_child(_frame())
	words_sheet = _words()
	board.add_child(words_sheet)
	buttons = _buttons()
	board.add_child(buttons)
	board.moved.connect(_follow)
	card = MapCard.make()
	card.travel.pressed.connect(_travel)
	card.travel.focus_neighbor_right = NodePath(".")
	for change: Signal in [card.travel.focus_entered, card.travel.focus_exited]:
		change.connect(_tell_acts)
	card.travel.draw.connect(func() -> void:
		if _on_controller():
			MapLook.draw_a(card.travel, Vector2(card.travel.size.x - 50.0, card.travel.size.y / 2.0 - 4.0), 46.0))
	note = card.note
	add_child(card)
	resized.connect(_fit_card)
	refresh()
	chosen = here_area
	_choose(here_area)


func _fit_card() -> void:
	var wide: float = MapCard.WIDE if size.x > 1500.0 else MapCard.NARROW
	if card.custom_minimum_size.x != wide:
		card.custom_minimum_size.x = wide
		_tell(chosen)


## An empty layer as big as its parent, less `inside` on every side.
static func _plain(node_name: String, inside: float) -> Control:
	var layer := Control.new()
	layer.name = node_name
	layer.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, int(inside))
	return layer


func _frame() -> Panel:
	var frame := Panel.new()
	frame.name = "Frame"
	frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
	frame.add_theme_stylebox_override("panel", MapLook.paper("frame"))
	frame.set_anchors_preset(Control.PRESET_FULL_RECT)
	for side: Side in [SIDE_LEFT, SIDE_TOP]:
		frame.set_offset(side, 2.0)
	for side: Side in [SIDE_RIGHT, SIDE_BOTTOM]:
		frame.set_offset(side, -2.0)
	frame.z_index = 3
	return frame


## Where you are and what to do, on a night-blue sheet at the top of the board.
func _words() -> Control:
	var sheet := PanelContainer.new()
	sheet.name = "Words"
	sheet.mouse_filter = Control.MOUSE_FILTER_IGNORE
	sheet.z_index = 4
	sheet.add_theme_stylebox_override("panel", MapLook.paper("night", 14.0))
	sheet.position = Vector2(30.0, 28.0)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 0)
	column.mouse_filter = Control.MOUSE_FILTER_IGNORE
	sheet.add_child(column)
	where_label = MapLook.light("Where", 24)
	column.add_child(where_label)
	goal_label = MapLook.light("Goal", 26, MapLook.SUN)
	goal_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	column.add_child(goal_label)
	# The sheet is as wide as its longest line (up to what the board has room for) and only as tall as its words.
	sheet.minimum_size_changed.connect(func() -> void: sheet.reset_size.call_deferred())
	board.resized.connect(_fit_words)
	return sheet


func _fit_words() -> void:
	var font: Font = goal_label.get_theme_font("font")
	var wide: float = font.get_string_size(goal_label.text, HORIZONTAL_ALIGNMENT_LEFT, -1, goal_label.get_theme_font_size("font_size")).x + 4.0
	goal_label.custom_minimum_size.x = minf(wide, clampf(board.size.x - 96.0, 200.0, 720.0))


func _buttons() -> Control:
	var row := HBoxContainer.new()
	row.name = "Buttons"
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.z_index = 4
	row.add_theme_constant_override("separation", 14)
	find_me = _round_button("FindMe", "", "")
	var face := TextureRect.new()
	face.name = "Face"
	face.texture = MapLook.art("face")
	face.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	face.mouse_filter = Control.MOUSE_FILTER_IGNORE
	face.set_anchors_preset(Control.PRESET_FULL_RECT)
	for side: Side in [SIDE_LEFT, SIDE_TOP]:
		face.set_offset(side, 8.0)
	face.set_offset(SIDE_RIGHT, -8.0)
	face.set_offset(SIDE_BOTTOM, -14.0)
	find_me.add_child(face)
	find_me.pressed.connect(_find_me)
	farther = _round_button("Farther", "-", "LT")
	farther.pressed.connect(func() -> void: _grow(1.0 / 1.5))
	nearer = _round_button("Nearer", "+", "RT")
	nearer.pressed.connect(func() -> void: _grow(1.5))
	for b: Button in [find_me, farther, nearer]:
		row.add_child(b)
	row.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT, Control.PRESET_MODE_MINSIZE, 30)
	row.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	row.grow_vertical = Control.GROW_DIRECTION_BEGIN
	return row


## A big square button on the board; `trigger`: what does the same on a controller, shown on it then.
func _round_button(node_name: String, mark_of: String, trigger: String) -> Button:
	var b: Button = MapLook.button(node_name, "", "sheet", 60)
	b.custom_minimum_size = Vector2(88.0, 88.0)
	b.focus_mode = Control.FOCUS_NONE
	if mark_of.is_empty():
		return b
	var mark := Control.new()
	mark.name = "Mark"
	mark.mouse_filter = Control.MOUSE_FILTER_IGNORE
	mark.set_anchors_preset(Control.PRESET_FULL_RECT)
	mark.draw.connect(func() -> void:
		var at: Vector2 = mark.size / 2.0 - Vector2(0.0, 4.0)
		var show_trigger: bool = _on_controller()
		if show_trigger:
			at.y -= 12.0
		var long: float = 14.0 if show_trigger else 19.0
		mark.draw_line(at - Vector2(long, 0.0), at + Vector2(long, 0.0), MapLook.INK, 10.0, true)
		if mark_of == "+":
			mark.draw_line(at - Vector2(0.0, long), at + Vector2(0.0, long), MapLook.INK, 10.0, true)
		if show_trigger:
			var pill := Rect2(mark.size.x / 2.0 - 22.0, mark.size.y - 44.0, 44.0, 28.0)
			var box := StyleBoxFlat.new()
			box.bg_color = Color(0.36, 0.42, 0.56)
			box.set_corner_radius_all(12)
			mark.draw_style_box(box, pill)
			mark.draw_string(mark.get_theme_default_font(), pill.position + Vector2(0.0, 22.0), trigger, HORIZONTAL_ALIGNMENT_CENTER, 44.0, 21, Color.WHITE))
	b.add_child(mark)
	return b


func _ready() -> void:
	GameInput.of(self).kind_changed.connect(_on_kind_changed)
	board.whole(true)
	_paint_new_places()


func _on_kind_changed(_kind: String) -> void:
	for b: Button in [nearer, farther]:
		(b.get_node("Mark") as Control).queue_redraw()
	card.travel.queue_redraw()


func _on_controller() -> bool:
	return is_inside_tree() and GameInput.of(self).last_kind == GameInput.CONTROLLER


func refresh() -> void:
	var place: Dictionary = menu.keeper.here() if menu.keeper != null else {}
	var stands_in: String = str(place.get("area", GamePlaces.HEARTHFIELD))
	here_area = GamePlaces.on_map(stands_in)
	_beyond = here_area != stands_in
	_room = str(place.get("room", ""))
	var at := Vector3(place.get("x", 0.0), place.get("y", 0.0), place.get("z", 0.0))
	where_label.text = "You are here: %s" % GamePlaces.where(stands_in, _room, at)
	var party: Party = menu.party
	var area: String = stands_in
	var goal: String = GamePlaces.goal(party.badges)
	if party.has_flag(STORY_BEGUN):
		goal = StoryBook.shared().goal(func(c: String) -> bool: return StoryBook.holds(c, party, area))
	goal_label.text = "Goal: %s" % goal
	_fit_words()
	life.here = here_area
	life.in_wild = _room.is_empty() and GamePlaces.in_wild(stands_in, at)
	life.goal = place_named(goal)
	for i: int in GamePlaces.ORDER.size():
		var id: String = GamePlaces.ORDER[i]
		var open: bool = _open(id)
		spot(id).show_state(open, _won(id))
		spot(id).here = id == here_area
		life.open[id] = open
		board.paint[i] = 1.0 if open else 0.0
	_link_places()
	_tell(chosen)


## True when the player can go to place `id` (the save's badges and road flags).
func _open(id: String) -> bool:
	return GamePlaces.is_open(id, menu.party.badges, menu.party.flags)


func _won(id: String) -> bool:
	return menu.party.badges.has(str(GameGyms.of(GamePlaces.gym_of(id)).get("badge", "")))


## The place a goal line is about: one it names, or whose wild area, gym leader or badge it names; "" for none.
static func place_named(goal: String) -> String:
	for id: String in GamePlaces.ORDER:
		var gym: Dictionary = GameGyms.of(GamePlaces.gym_of(id))
		for words: String in [GamePlaces.title(id), str(GamePlaces.PLACES[id]["wild"]), str(gym["leader"]), str(gym["badge_name"])]:
			if goal.contains(words):
				return id
	for id: String in GamePlaces.BEYOND:
		if goal.contains(GamePlaces.title(id)):
			return GamePlaces.on_map(id)
	return ""


## The place on the card: where the tamer is when the map opens, and what a finger chose when the controller takes over.
func first_focus() -> Control:
	return spot(chosen)


## The map button of place `id`.
func spot(id: String) -> MapPin:
	return pins.get_node_or_null(id.to_pascal_case().replace("-", "")) as MapPin


## The places' neighbours for the d-pad and the arrows: the roads and what lies where; right of the last one is Travel.
func _link_places() -> void:
	for id: String in GamePlaces.ORDER:
		var pin: MapPin = spot(id)
		for side: Side in [SIDE_LEFT, SIDE_TOP, SIDE_RIGHT, SIDE_BOTTOM]:
			var to: String = WAYS[id].get(side, "")
			pin.set_focus_neighbor(side, NodePath("../" + String(spot(to).name)) if not to.is_empty() else NodePath("."))
		pin.focus_next = NodePath(".")
		pin.focus_previous = NodePath(".")


func _process(_delta: float) -> void:
	if _sliding and is_visible_in_tree():
		_follow()


func _follow() -> void:
	if not board.ready_to_show:
		return
	life.taken = [words_sheet.get_rect(), buttons.get_rect()]
	life.tags.clear()
	life.edge.clear()
	var away: Array[MapPin] = []
	for id: String in GamePlaces.ORDER:
		var pin: MapPin = spot(id)
		pin.follow(board, life.taken)
		if pin.away:
			away.append(pin)
			life.edge[id] = true
		else:
			life.tags.append(pin.tag_rect())
	_spread_out(away)
	for pin: MapPin in away:
		life.tags.append(pin.tag_rect())
	for id: String in GamePlaces.ORDER:
		var tag: Rect2 = spot(id).tag_rect()
		life.stars[id] = Vector2(tag.end.x - 4.0, tag.position.y + 4.0)
	nearer.disabled = board.goal_tall >= board.whole_tall() * MapView.NEAREST * 0.99
	farther.disabled = board.is_whole()
	for b: Button in [nearer, farther]:
		(b.get_node("Mark") as Control).modulate.a = 0.35 if b.disabled else 1.0


## A name at the board's edge takes the free spot nearest to its town: clear of the words, the buttons, the names on the
## board and the other names at the edge.
func _spread_out(away: Array[MapPin]) -> void:
	# In the order of the towns themselves, so no two names swap places while the map glides.
	away.sort_custom(func(a: MapPin, b: MapPin) -> bool: return a.town.y < b.town.y)
	_sliding = false
	var full: Array[Rect2] = life.taken + life.tags
	# The towns too, and the buttons of the places on the board, as long as there is room.
	var towns: Array[Rect2] = []
	var town := Vector2(0.17, 0.13) * board.tall
	for id: String in GamePlaces.ORDER:
		if _open(id):
			towns.append(Rect2(spot(id).town - town * Vector2(0.5, 0.6), town))
		if not spot(id).away:
			towns.append(spot(id).get_rect())
	for pin: MapPin in away:
		var y: float = _free_height(pin, full + towns)
		if y == INF:
			y = _free_height(pin, full)
		if y != INF:
			full.append(Rect2(Vector2(pin.position.x, y), pin.size))
			pin.slide(y, board.jumped)
			_sliding = _sliding or absf(pin.position.y - y) > 0.5
	board.jumped = false
	# A tap where a name lies over another place's town is meant for the name.
	var first: int = pins.get_child_count() - away.size()
	for pin: MapPin in away:
		if pin.get_index() < first:
			pin.move_to_front()


## The height nearest to where it stands that keeps this name off all of `full` (INF: there is none).
func _free_height(pin: MapPin, full: Array[Rect2]) -> float:
	var best: float = INF
	var tries: Array[float] = [pin.position.y]
	for other: Rect2 in full:
		tries.append(other.position.y - pin.size.y - 5.0)
		tries.append(other.end.y + 5.0)
	for y: float in tries:
		var at := Rect2(Vector2(pin.position.x, y), pin.size)
		if y < MapPin.EDGE - 14.0 or at.end.y > board.size.y - MapPin.EDGE + 14.0 or absf(y - pin.position.y) >= absf(best - pin.position.y):
			continue
		if not full.any(func(other: Rect2) -> bool: return other.grow(2.0).intersects(at)):
			best = y
	return best


## Puts place `id` on the card, its pin forward and the road to it in dots.
func _choose(id: String) -> void:
	var changed: bool = id != chosen
	chosen = id
	for other: String in GamePlaces.ORDER:
		spot(other).choose(other == id)
	_tell(id)
	if changed and is_inside_tree():
		GameAudio.of(self).sfx("text_blip", 1.2)
		_tell_acts()
		if not board.is_whole():
			board.look_at_spot(GamePlaces.map_spot(id), board.goal_near())


func _tell(id: String) -> void:
	card.show_place(id, _facts(id))
	var to: String = id if id != here_area else life.goal
	life.way = PlaceMaps.map_road(here_area, to)
	life.way_open = to.is_empty() or _open(to)
	var pin: MapPin = spot(id)
	pin.focus_neighbor_right = pin.get_path_to(card.travel) if card.travel.visible and is_inside_tree() and not WAYS[id].has(SIDE_RIGHT) \
			else pin.focus_neighbor_right
	if is_inside_tree():
		card.travel.focus_neighbor_left = card.travel.get_path_to(pin)
		card.travel.focus_neighbor_top = NodePath(".")
		card.travel.focus_neighbor_bottom = NodePath(".")


## What the card says about place `id`.
func _facts(id: String) -> Dictionary:
	var open: bool = _open(id)
	var here: bool = id == here_area
	var data: Dictionary = PlaceMaps.of(id)
	var pool: Array = data.get("pool", BattleRules.WILD_POOL)
	var problem: String = travel_problem(id)
	var far: int = GamePlaces.miles(here_area, id)
	return {
		"title": GamePlaces.title(id),
		"status": "You are here" if here else ("About %d miles away" % far if open else "Not open yet"),
		"colour": MapLook.GOOD if here else (MapLook.FAR if open else MapLook.SHUT),
		"open": open, "won": _won(id), "gym": GamePlaces.gym_of(id),
		"wild": str(GamePlaces.PLACES[id]["wild"]), "levels": data.get("levels", Vector2i.ZERO), "pool": pool, "caught": _caught(),
		"note": "" if here or problem.is_empty() else problem, "can_go": problem.is_empty(),
	}


## The titans the player has, as a set.
func _caught() -> Dictionary:
	var out: Dictionary = {}
	if menu.is_inside_tree():
		out.assign(DexBook.caught_ids(GameSave.of(menu)))
	for fighter: Fighter in menu.party.fighters:
		out[fighter.id] = true
	return out


## Why the tamer cannot travel from here to place `id` now, in words a child reads; "" when nothing is in the way.
func travel_problem(id: String) -> String:
	if id == here_area:
		return "Walk back through the star gate." if _beyond else "You are in %s." % GamePlaces.title(id)
	if not _open(id):
		return "%s is not open yet. %s" % [GamePlaces.title(id), GamePlaces.why_closed(id, menu.party.badges, menu.party.flags).trim_prefix("The road is closed. ")]
	if not _room.is_empty():
		return "Go outside first. Then you can travel."
	var travel: PlaceTravel = _traveller()
	if travel == null or travel.travelling() or menu.life == null or menu.life.fight != null or menu.life.meeting():
		return "Finish what you are doing first. Then you can travel."
	return ""


func _traveller() -> PlaceTravel:
	return menu.screen.get_node_or_null("PlaceTravel") as PlaceTravel if menu.screen != null else null


## The controller's or the keyboard's highlight reached a place (a finger's press also gives focus, but chooses when it
## lifts: _on_pin).
func _on_highlight(id: String) -> void:
	if GameInput.of(self).wants_highlight() and not Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT):
		_choose(id)


## A place was tapped, clicked or pressed with A or Enter: the first press chooses it, the next one comes near. With a
## controller or the keyboard (where moving there chose it) the highlight then goes on to Travel.
func _on_pin(id: String) -> void:
	var keys: bool = GameInput.of(self).wants_highlight()
	if board.dragged and not keys:
		return
	var again: bool = chosen == id
	_choose(id)
	if not _open(id):
		if spot(id).away:
			board.look_at_spot(GamePlaces.map_spot(id), board.goal_near())
		spot(id).shake()
		if again:
			GameAudio.of(self).sfx("weak_hit", 1.3)
		return
	if keys or again:
		board.look_at_spot(GamePlaces.map_spot(id), maxf(board.goal_near(), CLOSE))
	if keys and card.travel.visible:
		ScreenKit.focus_soon(card.travel)


func _grow(share: float) -> void:
	board.grow(share, board.size / 2.0)


func _find_me() -> void:
	_choose(here_area)
	board.look_at_spot(life.here_spot(), CLOSE)


## B or Escape: from Travel back to the place, from near back to the whole island; then the page closes. A finger or
## the mouse has a Back button that says what it does, so it always leaves.
func cancel_step() -> bool:
	if not GameInput.of(self).wants_highlight():
		return false
	if card.travel.has_focus():
		ScreenKit.focus_soon(spot(chosen))
		board.whole()
		return true
	if not board.is_whole():
		board.whole()
		return true
	return false


## The pause menu's bottom line (docs/menu-look.md).
func acts() -> Array:
	if not _open(chosen):
		return [["back", "Back"]]
	return [["pick", "Travel here" if card.travel.has_focus() else "Look closer"], ["back", "Back"]]


## Has the menu's bottom line ask again.
func _tell_acts() -> void:
	if is_inside_tree() and menu.has_method("show_hints"):
		menu.call_deferred("show_hints")


func tip() -> String:
	return "Tap a place. Drag or pinch to look around."


func _travel() -> void:
	var to: String = chosen
	if not travel_problem(to).is_empty():
		_tell(to)
		return
	var travel: PlaceTravel = _traveller()
	GameAudio.of(self).sfx("dodge", 0.95)
	menu.close()
	travel.go(to)


## A place that opened since the map was last seen (in this run of the game) is a drawing first, and the paint washes
## over it while the player looks.
func _paint_new_places() -> void:
	var file: String = GameSave.of(self).path
	var opened: Array[String] = GamePlaces.opened(menu.party.badges, menu.party.flags)
	var fresh: Array[String] = []
	if _seen.has(file):
		for id: String in opened:
			if not _seen[file].has(id):
				fresh.append(id)
	_seen[file] = opened
	if fresh.is_empty():
		return
	for id: String in fresh:
		board.paint[GamePlaces.ORDER.find(id)] = 0.0
	_wash = create_tween()
	_wash.tween_interval(0.6)
	_wash.tween_callback(func() -> void:
		GameAudio.of(self).sfx("beat_good")
		if chosen != here_area or card.travel.has_focus():
			return  # The player is already looking at something.
		_choose(fresh[-1])
		if GameInput.of(self).wants_highlight():
			ScreenKit.focus_soon(spot(fresh[-1]))
		card.wash_in(WASH_TIME * 0.6, WASH_TIME * 0.8))  # The map first, then its picture.
	_wash.tween_method(func(share: float) -> void:
		for id: String in fresh:
			board.paint[GamePlaces.ORDER.find(id)] = share, 0.0, 1.0, WASH_TIME).set_trans(Tween.TRANS_SINE)
	_wash.tween_callback(func() -> void: spot(fresh[-1]).pop(1.2))
