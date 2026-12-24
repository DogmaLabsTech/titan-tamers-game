class_name PauseChoice
extends HBoxContainer
## A pause-menu page that is one list to pick from: the items to give a titan (Team), the titan to
## give an item to (Bag). `list` returns the rows, each [id, text, problem, says]: a row with a
## problem still takes the highlight and a press, and says the problem instead of acting. `act`
## does the pick and returns what happened in words; the rows are filled in again after it.
## A row may carry a fifth value, a Dictionary of what to show: "titan" (its species: head and shoulders),
## "level" (on the card's corner), "tint" (its scene's colour), "health" and "after" (shares: the health bar,
## and where it would get to), "hp" and "max" (the health itself: it counts up, and a "+24" rises).
## A row whose id is an item (GameItems) shows the item's model by itself. `subject` is the item the page
## is about: it stands big at the side, and the titans it can help come first, the others smaller under them.
## A pick is saved at once; what is seen of it (the numbers, the words, the sound) waits for the potion to land.

## Two cards side by side, three where the page is wide.
const COLUMNS: int = 2
const WIDE: float = 1500.0
const GAP: float = 20.0
## A card's height: the least, and the most one that can be picked and one that cannot may grow to fill ROOM (what
## the cards and the second heading have together). A single titan to pick has the whole width.
const ROW_HEIGHT: float = 128.0
const MOST_READY: float = 236.0
const MOST_LATER: float = 160.0
const ROOM: float = 712.0
const SECOND_HEADING: float = 58.0
## Seconds a berry flies to its titan.
const TOSS_TIME: float = 0.36
## Seconds in which the page takes no press yet (_input).
const TOO_SOON: float = 0.35
const GONE: String = "That titan is not here any more."
## Seconds the heading tells what happened.
const TELL_TIME: float = 2.6

var menu: PauseMenu
var list: Callable
var act: Callable
var subject: String = ""
var heading: Label
## The cards that can be picked, and under their own heading the ones with a problem (only with a subject).
var rows: GridContainer
var rest: GridContainer
var rest_title: Label
var note: Label
var stage: MenuStage
var left_pill: PanelContainer
var _tiles: Dictionary[String, MenuTile] = {}
var _ask: String = ""
var _telling: Tween
## Shows what the last pick did, while its potion is still on its way (else not valid).
var _landing: Callable
var _picks: int = 0
var _stream: MenuStream
## How long the page has been seen (seconds; -1: not yet).
var _seen: float = -1.0


static func make(of_menu: PauseMenu, rows_of: Callable, on_pick: Callable, ask: String, about: String = "") -> PauseChoice:
	var page := PauseChoice.new()
	page.name = "Choice"
	page.menu = of_menu
	page.list = rows_of
	page.act = on_pick
	page.subject = about
	page._build(ask)
	return page


func _build(ask: String) -> void:
	add_theme_constant_override("separation", 30)
	if GameItems.has(subject):
		_build_subject()
	var column := VBoxContainer.new()
	column.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	column.add_theme_constant_override("separation", 16)
	add_child(column)
	_ask = ask
	heading = MenuLook.light("Ask", ask, 38)
	heading.clip_text = true
	heading.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	if stage != null:
		# Over the middle of the cards: a bottle pouring over the first titan leaves the words free.
		heading.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	column.add_child(MenuLook.rounded(heading))
	var groups := VBoxContainer.new()
	groups.name = "Groups"
	groups.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	groups.add_theme_constant_override("separation", 20)
	column.add_child(MenuLook.roomy_scroll("List", groups))
	rows = _grid("Rows")
	groups.add_child(rows)
	rest_title = MenuLook.light("RestTitle", "Not for these right now" if stage != null else "", 27, Color(MenuLook.PAPER, 0.85))
	groups.add_child(rest_title)
	rest = _grid("Rest")
	groups.add_child(rest)
	resized.connect(_fit)
	note = MenuLook.light("Note", "", 30, MenuLook.SUN)
	note.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	note.custom_minimum_size = Vector2(0.0, 44.0)
	note.visible = stage == null  # With an item at the side the heading tells it, right over the cards.
	column.add_child(note)
	refresh()


func _grid(node_name: String) -> GridContainer:
	var grid := GridContainer.new()
	grid.name = node_name
	grid.columns = COLUMNS
	grid.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	grid.add_theme_constant_override("h_separation", int(GAP))
	grid.add_theme_constant_override("v_separation", int(GAP))
	return grid


## Lays the cards out for the page's width and gives them the height there is.
func _fit() -> void:
	var across: int = COLUMNS + 1 if size.x >= WIDE else COLUMNS
	rest.columns = across
	rows.columns = clampi(rows.get_child_count(), 1, across) if stage != null else across
	_link()
	if stage == null:
		return
	var ready: float = ceilf(rows.get_child_count() / float(rows.columns))
	var later: float = ceilf(rest.get_child_count() / float(across))
	var room: float = ROOM - (ready + later) * GAP - (SECOND_HEADING if later > 0.0 else 0.0)
	var tall: float = clampf((room - later * ROW_HEIGHT) / maxf(ready, 1.0), ROW_HEIGHT, MOST_READY)
	var low: float = clampf((room - ready * tall) / maxf(later, 1.0), ROW_HEIGHT, MOST_LATER)
	for grid: GridContainer in [rows, rest]:
		for tile: Node in grid.get_children():
			(tile as MenuTile).set_tall(floorf(tall if grid == rows else low), grid == rows)


## The highlight's way over the cards, told outright: the one it just left is still big, and two groups of different
## widths leave cards equally near, where Godot's versions guess differently. Up and down go to the card in the line
## before or after that lies over or under this one.
func _link() -> void:
	var lines: Array[Array] = []
	for grid: GridContainer in [rows, rest]:
		for i: int in grid.get_child_count():
			if i % grid.columns == 0:
				lines.append([])
			lines[-1].append(grid.get_child(i))
	for r: int in lines.size():
		for i: int in lines[r].size():
			var tile := lines[r][i] as MenuTile
			tile.focus_neighbor_left = tile.get_path_to(lines[r][maxi(i - 1, 0)])
			tile.focus_neighbor_right = tile.get_path_to(lines[r][mini(i + 1, lines[r].size() - 1)])
			for side: Side in [SIDE_TOP, SIDE_BOTTOM]:
				var other: int = r + (1 if side == SIDE_BOTTOM else -1)
				if other < 0 or other >= lines.size():
					tile.set_focus_neighbor(side, NodePath())
					continue
				var middle: float = (i + 0.5) / (tile.get_parent() as GridContainer).columns
				var near: int = ceili(middle * ((lines[other][0] as Node).get_parent() as GridContainer).columns - 0.01) - 1
				tile.set_focus_neighbor(side, tile.get_path_to(lines[other][clampi(near, 0, lines[other].size() - 1)]))


func _build_subject() -> void:
	var card: PanelContainer = MenuLook.card("Subject", 600.0)
	card.custom_minimum_size = Vector2(340.0, 0.0)
	add_child(card)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 10)
	card.add_child(column)
	stage = MenuStage.make(PauseBag.tint_of(subject))
	stage.size_flags_vertical = Control.SIZE_EXPAND_FILL
	column.add_child(stage)
	stage.show_item(subject, PauseBag.tint_of(subject))
	column.add_child(MenuLook.rounded(MenuLook.ink("Name", GameItems.title(subject), 36)))
	var says: Label = MenuLook.ink("Says", GameItems.says(subject), MenuLook.TEXT, MenuLook.INK_SOFT)
	says.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	column.add_child(says)
	left_pill = MenuLook.pill("Left", "", MenuLook.INK, MenuLook.PAPER_BRIGHT, 28)
	left_pill.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	column.add_child(left_pill)


## Fills the rows in. The same rows as before keep their cards and places (and the highlight), so a health bar
## moves to where it now is instead of jumping there.
func refresh() -> void:
	var entries: Array = list.call()
	var same: bool = _tiles.keys() == entries.map(func(e: Array) -> String: return str(e[0]))
	if not same:
		_make_rows(entries)
	for entry: Array in entries:
		_fill(_tiles[str(entry[0])], entry, same)
	if left_pill != null:
		var count: int = menu.party.item_count(subject)
		MenuLook.say(left_pill, "You have %d" % count if count > 0 else "None left")


func _make_rows(entries: Array) -> void:
	var focused: String = ""
	for id: String in _tiles:
		if _tiles[id].has_focus():
			focused = id
		_tiles[id].get_parent().remove_child(_tiles[id])
		_tiles[id].queue_free()
	_tiles.clear()
	for i: int in entries.size():
		var id: String = str(entries[i][0])
		var item: bool = GameItems.has(id)
		var later: bool = stage != null and not str(entries[i][2]).is_empty()
		var tile: MenuTile = MenuTile.make("Row%d" % i, id if item else "", PauseBag.tint_of(id) if item else MenuLook.CATCHING,
				"", " ", true, roundi(ROW_HEIGHT * 0.8))
		tile.set_tall(ROW_HEIGHT)
		tile.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		tile.pressed.connect(_pick.bind(id))
		tile.looked_at.connect(menu.show_hints)
		(rest if later else rows).add_child(tile)
		_tiles[id] = tile
	rows.visible = rows.get_child_count() > 0
	rest.visible = rest.get_child_count() > 0
	rest_title.visible = rest.visible
	_fit()
	if not focused.is_empty() and not _tiles.is_empty():
		ScreenKit.focus_soon(_tiles.get(focused, first_focus()) as Control)


func _fill(tile: MenuTile, entry: Array, moving: bool) -> void:
	var problem: String = str(entry[2])
	var show: Dictionary = entry[4] if entry.size() > 4 else {}
	tile.show_name(str(entry[1]))
	tile.say(problem if not problem.is_empty() else str(entry[3]))
	tile.set_meta("problem", problem)
	if show.has("titan"):
		tile.show_titan(show["titan"])
		tile.scene.paint(MenuScene.Kind.SKY)
	if show.has("level"):
		tile.show_level(int(show["level"]))
	if show.has("tint"):
		tile.scene.tint((show["tint"] as Color).lightened(0.3))
	if show.has("health"):
		var now: float = show["health"]
		var after: float = float(show.get("after", 0.0)) if problem.is_empty() else 0.0
		var filling: bool = moving and tile.meter != null and not is_equal_approx(tile.meter.value, now)
		if filling:
			tile.meter.visible = true  # A worn-out titan had none.
			tile.meter.fill_to(now)
		else:
			tile.show_meter(now, after)
		tile.show_heart(now >= 1.0 and not filling)  # That one gets its heart when the bar is full.
		tile.show_asleep(now <= 0.0)
	# A row that cannot be picked is a little paler: still a friend on the team, never switched off.
	tile.self_modulate = Color.WHITE if problem.is_empty() else Color(0.90, 0.90, 0.93)
	if not show.has("titan"):
		tile.scene.grey(not problem.is_empty())


func _ready() -> void:
	var dealt: int = 0
	for grid: GridContainer in [rows, rest]:
		for tile: Node in grid.get_children():
			(tile as MenuTile).arrive(0.016 * dealt)
			dealt += 1


## Quick taps that opened this page do not land on a titan as well: a potion is never given by accident. The
## Back button and the highlight work at once.
func _input(event: InputEvent) -> void:
	var at := Vector2.INF
	if event is InputEventMouseButton and event.is_pressed():
		at = (event as InputEventMouseButton).position
	elif event is InputEventScreenTouch and event.is_pressed():
		at = (event as InputEventScreenTouch).position
	var on_page: bool = at.is_finite() and Rect2(Vector2.ZERO, size).has_point(get_global_transform_with_canvas().affine_inverse() * at)
	if on_page or event.is_action_pressed(&"ui_accept"):
		get_viewport().set_input_as_handled()


## Counts from the first frame it is seen in, and a frame that took long does not count for more.
func _process(delta: float) -> void:
	_seen += minf(delta, 0.04) if _seen >= 0.0 else 1.0
	if _seen >= TOO_SOON:
		set_process(false)
		set_process_input(false)


func first_focus() -> Control:
	# The first row that can be picked, so one press does what the player came for.
	for id: String in _tiles:
		if str(_tiles[id].get_meta("problem", "")).is_empty():
			return _tiles[id]
	return _tiles.values()[0] as Control if not _tiles.is_empty() else null


## The row of choice `id`.
func choice(id: String) -> MenuTile:
	return _tiles.get(id) as MenuTile


func _pick(id: String) -> void:
	# The one before is shown first, however fast the presses come.
	_land_now()
	if choice(id) == null:  # Traded away by another copy of the game, while that one was on its way.
		_tell(GONE)
		MenuLook.sound(self, "no")
		return
	var problem: String = str(choice(id).get_meta("problem", ""))
	if not problem.is_empty():
		note.text = problem
		if stage != null:
			_tell(problem)
		MenuLook.sound(self, "no")
		return
	menu.item_used = false
	var had: int = _health_of(_entry(id))
	var said: String = act.call(id)
	note.text = "" if menu.item_used else said
	if not menu.item_used:
		if stage != null:
			_tell(said)
		refresh()
		return
	_landing = _land.bind(id, said, had)
	if stage == null or not is_inside_tree():
		_land_now()
		return
	if is_instance_valid(_stream):  # The bottle it ran from goes to the next one now.
		remove_child(_stream)
		_stream.queue_free()
	if choice(id).portrait != null:
		choice(id).portrait.get_ready_to_cheer()
	_picks += 1
	var mine: int = _picks
	stage.pour(menu.party.item_count(subject) > 0, choice(id).scene, func() -> void:
		if _picks != mine or not _landing.is_valid() or choice(id) == null:
			return  # The next pick has shown this one already.
		if GameItems.effect(subject) == "wake":
			MenuLook.toss(self, subject, stage.mouth(), choice(id).scene, TOSS_TIME)
		else:
			_stream = MenuStream.pour(self, stage.mouth, choice(id).scene, _juice()))
	var tween: Tween = create_tween()
	tween.tween_interval(stage.seconds_to_flow() + (TOSS_TIME if GameItems.effect(subject) == "wake" else MenuStream.FLIGHT))
	tween.tween_callback(func() -> void:
		if _picks == mine:
			_land_now())


## The potion on its way is there now (nothing when there is none).
func _land_now() -> void:
	var landing: Callable = _landing
	_landing = Callable()
	if landing.is_valid():
		landing.call()


## It has reached the titan: the words, the numbers, the bar and the sound.
func _land(id: String, said: String, had: int) -> void:
	refresh()
	_tell(said)
	menu.cheer()
	var tile: MenuTile = choice(id)
	# Another copy of the game may have changed the team while this was written: then the row is gone.
	if tile == null:
		return
	# It stays bright and shows the health it has now; the next pick greys it.
	var now: Array = _entry(id)
	tile.self_modulate = Color.WHITE
	tile.say(str(now[3]))
	tile.jump()
	menu.show_hints()
	# From the picture, behind the words.
	MenuLook.sparkle(tile.scene, 9, Color.WHITE, MenuLook.heart_sticker(), 0.9, true, true)
	if tile.portrait != null:
		tile.portrait.cheer()
	MenuLook.sparkle(tile.scene, 12, MenuLook.SUN, null, 1.0, false)
	var got: int = _health_of(now) - had
	if got <= 0:
		return
	var most: int = int((now[4] as Dictionary).get("max", 0))
	# Right after the line that counts up (at its end where the card is narrow).
	var line: Label = tile.line_label
	var words: float = line.get_theme_font("font").get_string_size(line.text, HORIZONTAL_ALIGNMENT_LEFT, -1, line.get_theme_font_size("font_size")).x
	MenuLook.float_words(tile, "+%d" % got, tile.get_global_transform().affine_inverse() \
			* (line.get_global_transform() * Vector2(minf(words + 56.0, line.size.x - 34.0), line.size.y / 2.0 + 4.0)))
	var tween: Tween = tile.create_tween()
	tween.tween_method(func(hp: int) -> void: tile.say("Health %d / %d" % [hp, most]), had, had + got, 0.5)
	tween.tween_callback(func() -> void: tile.show_heart(had + got >= most))


## The colour of what is in the bottle.
func _juice() -> Color:
	return {"potion": Color(0.97, 0.45, 0.50), "big-potion": Color(0.38, 0.62, 0.98)}.get(subject, Color(0.68, 0.45, 0.92))


## What happened, where the question stood, for a moment.
func _tell(said: String) -> void:
	if _telling != null:
		_telling.kill()
	_ask_in(said, MenuLook.SUN)
	_telling = create_tween()
	_telling.tween_interval(TELL_TIME)
	_telling.tween_callback(_ask_again)


## The question again; when none are left, or nobody is left to pick, it says so.
func _ask_again() -> void:
	var anybody: bool = list.call().any(func(e: Array) -> bool: return str(e[2]).is_empty())
	# (On the Team page's list the cards are the items, and there is no one item to run out of.)
	var some_left: bool = subject.is_empty() or menu.party.item_count(subject) > 0
	var why_not: String = "Nobody needs it right now." if some_left else "None left."
	_ask_in(_ask if anybody else why_not, MenuLook.PAPER_BRIGHT)


func _ask_in(words: String, colour: Color) -> void:
	heading.text = words
	heading.add_theme_color_override("font_color", colour)
	MenuLook.rounded(heading)


## The row `id` as `list` gives it now (empty when there is none).
func _entry(id: String) -> Array:
	for entry: Array in list.call():
		if str(entry[0]) == id:
			return entry
	return ["", "", "", ""]


## The health of a row's titan (its "hp"), -1 for a row without one.
func _health_of(entry: Array) -> int:
	return int((entry[4] as Dictionary).get("hp", -1)) if entry.size() > 4 else -1


func tip() -> String:
	return "Pick one of the cards."


func acts() -> Array:
	# On a card that cannot be picked there is nothing to press but Back.
	for id: String in _tiles:
		if _tiles[id].has_focus() and not str(_tiles[id].get_meta("problem", "")).is_empty():
			return [["back", "Back"]]
	return [["pick", "Pick"], ["back", "Back"]]
