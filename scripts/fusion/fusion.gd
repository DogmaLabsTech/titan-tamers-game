class_name FusionScreen
extends SectionScreen
## The Fusion Lab: two of the player's titans lend their light and a new one steps out of the machine; the two stay the
## player's. The room (FusionLab) fills the screen; along the bottom is a card for every mix (FusionTile) and the big button
## with the price. What may be mixed, and making it, is FusionRules'; the mixes are in data/fusions.json.
## Reached from the lab's house in Hearthfield (LabDoor). Works by touch, mouse, controller and keyboard: left and right
## choose a mix, up or right go to the button, B or Escape goes back; any button hurries the show along.

const EDGE: float = 36.0
## The cards' part of the screen (their own pixels of 1024).
const FOOT: float = 262.0
const HEAD_TOP: float = 30.0
const ASK: String = "%s and %s lend their light. Both stay with you!"
const MADE_TEAM: String = "%s joined your team at level %d!"
const MADE_HOME: String = "%s, level %d, is waiting for you in %s!"
const STILL_HERE: String = "%s and %s are still yours."
## The room the row leaves beside the chosen card, which swells a little.
const BESIDE: float = 8.0
const NOT_SAVED: String = "The machine only hiccuped: the game could not be saved. Nothing was paid."

var party: Party
var titans: GameTitans
var lab: FusionLab
var tiles: Array[FusionTile] = []
var chosen: GameTitans.Titan
## The show while it runs.
var show: FusionShow
## The one that was just made, until its card is closed.
var made: Fighter
var fuse: Button
var status: PanelContainer
var purse: Purse
var result: PanelContainer
var swap: TeamSwap
var _view: SubViewportContainer
var _viewport: SubViewport
var _panel: Control
var _price: Label
var _verb: Label
var _big: Label
var _scroll: ScrollContainer
var _lifted: float = 1.0
var _lift: Tween

@onready var _title: Label = $Title


func _ready() -> void:
	theme = MenuLook.theme()
	super()
	titans = GameTitans.of(self)
	party = Party.open(GameSave.of(self), titans)
	_build_view()
	_build_cards()
	_build_top()
	resized.connect(_fit)
	_fit()
	GameInput.of(self).kind_changed.connect(_on_kind)
	refresh()
	var first: GameTitans.Titan = _first_to_show()
	if first != null:
		choose(first)
		if GameInput.of(self).wants_highlight():
			ScreenKit.focus_soon(_tile(first.id))
	purse.show_counts(party.coins, 0, true)
	_take_faces()


## The cards' faces are photographed one after the other: the chosen mix's first, then from left to right.
func _take_faces() -> void:
	var order: Array[FusionTile] = tiles.duplicate()
	order.sort_custom(func(a: FusionTile, b: FusionTile) -> bool: return a.chosen and not b.chosen)
	order.reverse()
	for tile: FusionTile in order:
		for i: int in range(tile.faces.size() - 1, -1, -1):
			PortraitTaker.ask(self, tile.faces[i].species.id, PortraitTaker.Cut.HEAD, true)


# ---- what it is made of ----

func _build_view() -> void:
	_view = SubViewportContainer.new()
	_view.name = "View"
	_view.stretch = true
	_view.set_anchors_preset(Control.PRESET_FULL_RECT)
	_view.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_view)
	move_child(_view, 0)
	_viewport = SubViewport.new()
	_viewport.name = "Viewport"
	_viewport.own_world_3d = true
	_viewport.gui_disable_input = true
	_viewport.msaa_3d = Viewport.MSAA_2X
	_view.add_child(_viewport)
	lab = FusionLab.make()
	_viewport.add_child(lab)


func _build_cards() -> void:
	_panel = Control.new()
	_panel.name = "Cards"
	_panel.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	_panel.offset_top = -FOOT
	_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_panel)
	status = MenuLook.pill("Status", "", Color(MenuLook.NIGHT, 0.86), MenuLook.PAPER_BRIGHT, 27)
	var says: Label = status.get_node("Words") as Label
	says.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	status.set_anchors_preset(Control.PRESET_TOP_WIDE)
	status.offset_left = EDGE
	status.offset_right = -EDGE
	status.offset_bottom = 46.0
	_panel.add_child(status)
	var row := HBoxContainer.new()
	row.name = "Row"
	row.set_anchors_preset(Control.PRESET_FULL_RECT)
	row.offset_left = EDGE - 14.0
	row.offset_right = -EDGE
	row.offset_top = 54.0
	row.offset_bottom = -14.0
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_theme_constant_override("separation", 20)
	_panel.add_child(row)
	_scroll = ScrollContainer.new()
	_scroll.name = "Mixes"
	_scroll.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_scroll.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_SHOW_NEVER
	_scroll.follow_focus = true
	_scroll.scroll_deadzone = 16
	row.add_child(_scroll)
	var room := MarginContainer.new()
	room.name = "Room"
	room.size_flags_vertical = Control.SIZE_EXPAND_FILL
	for side: String in ["left", "right", "top", "bottom"]:
		room.add_theme_constant_override("margin_" + side, 8)
	_scroll.add_child(room)
	var line := HBoxContainer.new()
	line.name = "Line"
	line.mouse_filter = Control.MOUSE_FILTER_PASS
	line.add_theme_constant_override("separation", 18)
	room.add_child(line)
	for mix: GameTitans.Titan in titans.fusions():
		var tile: FusionTile = FusionTile.make(titans, mix)
		tile.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		tile.pressed.connect(_on_tile_pressed.bind(mix))
		tile.focus_entered.connect(_on_tile_focus.bind(mix))
		line.add_child(tile)
		tiles.append(tile)
	fuse = Button.new()
	fuse.name = "Fuse"
	fuse.theme_type_variation = &"SunButton"
	fuse.custom_minimum_size = Vector2(330.0, 168.0)
	fuse.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	fuse.pressed.connect(_on_fuse)
	row.add_child(fuse)
	var words := VBoxContainer.new()
	words.name = "Words"
	words.set_anchors_preset(Control.PRESET_FULL_RECT)
	words.offset_bottom = -MenuLook.LIP
	words.alignment = BoxContainer.ALIGNMENT_CENTER
	words.mouse_filter = Control.MOUSE_FILTER_IGNORE
	words.add_theme_constant_override("separation", -2)
	fuse.add_child(words)
	_verb = MenuLook.rounded(MenuLook.ink("Verb", "Fuse!", 56))
	_verb.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	words.add_child(_verb)
	var cost := HBoxContainer.new()
	cost.name = "Cost"
	cost.alignment = BoxContainer.ALIGNMENT_CENTER
	cost.mouse_filter = Control.MOUSE_FILTER_IGNORE
	cost.add_theme_constant_override("separation", 4)
	words.add_child(cost)
	var coin: ItemPicture = ItemPicture.make("coin", 48, 1.6, 0.9)
	coin.name = "Coin"
	cost.add_child(coin)
	_price = MenuLook.ink("Price", str(titans.fusion_cost), 34)
	cost.add_child(_price)
	for i: int in tiles.size():
		tiles[i].focus_neighbor_left = tiles[i].get_path_to(tiles[maxi(i - 1, 0)])
		tiles[i].focus_neighbor_right = tiles[i].get_path_to(tiles[i + 1] if i + 1 < tiles.size() else fuse)
		tiles[i].focus_neighbor_top = tiles[i].get_path_to($BackButton)
	if not tiles.is_empty():
		fuse.focus_neighbor_left = fuse.get_path_to(tiles[-1])
		($BackButton as Button).focus_neighbor_bottom = $BackButton.get_path_to(tiles[0])
	fuse.focus_neighbor_top = fuse.get_path_to($BackButton)


func _build_top() -> void:
	purse = Purse.make(false)
	purse.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	purse.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	purse.offset_right = -EDGE
	purse.offset_left = -EDGE
	purse.offset_top = HEAD_TOP + 8.0
	purse.wanted = true
	add_child(purse)
	_big = MenuLook.rounded(MenuLook.light("Big", "", 110, MenuLook.SUN))
	_big.set_anchors_preset(Control.PRESET_TOP_WIDE)
	_big.offset_top = 96.0
	_big.offset_bottom = 250.0
	_big.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_big.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_big.visible = false
	add_child(_big)


func _fit() -> void:
	lab.leave_room(FOOT / maxf(size.y, 1.0) * _lifted, size.x / maxf(size.y, 1.0))
	if chosen != null:
		_roll_to(_tile(chosen.id))


## The mix the lab opens on: one that can be made now, else the first that is not there yet, else the first.
func _first_to_show() -> GameTitans.Titan:
	var all: Array[GameTitans.Titan] = titans.fusions()
	for mix: GameTitans.Titan in all:
		if FusionRules.problem(party, mix).is_empty():
			return mix
	for mix: GameTitans.Titan in all:
		if not FusionRules.owns(party, mix.id):
			return mix
	return all[0] if not all.is_empty() else null


func _tile(id: String) -> FusionTile:
	for tile: FusionTile in tiles:
		if tile.mix.id == id:
			return tile
	return null


# ---- choosing ----

func _there(mix: GameTitans.Titan) -> Array[bool]:
	return [FusionRules.has(party, mix.fused_from[0]), FusionRules.has(party, mix.fused_from[1]), FusionRules.owns(party, mix.id)]


func refresh() -> void:
	for tile: FusionTile in tiles:
		tile.show_state(_there(tile.mix))
	if chosen != null:
		_say_state()


func choose(mix: GameTitans.Titan) -> void:
	if busy():
		return
	var new_one: bool = chosen == null or chosen.id != mix.id
	chosen = mix
	for tile: FusionTile in tiles:
		tile.chosen = tile.mix.id == mix.id
	_roll_to(_tile(mix.id))
	if new_one:
		lab.show_mix(titans, mix, _there(mix))
	_say_state()


## The row rolls until the whole card is in it (there are more mixes than fit).
func _roll_to(tile: FusionTile) -> void:
	# The row has its sizes two frames after the screen opens or turns.
	for i: int in 2:
		if not is_inside_tree():
			return
		await get_tree().process_frame
	if tile != null and is_inside_tree() and tile.mix == chosen:
		# By its place in the row, with a little beside it: the chosen card swells, and its size on the screen still changes.
		var left: float = tile.position.x + (tile.get_parent() as Control).position.x
		_scroll.scroll_horizontal = clampi(_scroll.scroll_horizontal, ceili(left + tile.size.x + BESIDE - _scroll.size.x), floori(left - BESIDE))


## The line over the cards, and whether the button is bright.
func _say_state() -> void:
	var problem: String = FusionRules.problem(party, chosen)
	var able: bool = problem.is_empty()
	MenuLook.say(status, problem if not able else ASK % [titans.get_titan(chosen.fused_from[0]).name, titans.get_titan(chosen.fused_from[1]).name])
	(status.get_node("Words") as Label).add_theme_color_override("font_color", MenuLook.PAPER_BRIGHT if able else MenuLook.SUN)
	fuse.theme_type_variation = &"SunButton" if able else &""
	fuse.modulate = Color.WHITE if able else Color(0.86, 0.86, 0.92)
	for l: Label in [_verb, _price]:
		l.modulate.a = 1.0 if able else 0.55


func _on_tile_pressed(mix: GameTitans.Titan) -> void:
	if busy():
		return
	choose(mix)
	# With a controller a press on the card means "this one": on to the button.
	if GameInput.of(self).wants_highlight():
		fuse.grab_focus()


func _on_tile_focus(mix: GameTitans.Titan) -> void:
	if GameInput.of(self).wants_highlight():
		choose(mix)


func _on_kind(_kind: String) -> void:
	if GameInput.of(self).wants_highlight() and get_viewport().gui_get_focus_owner() == null and not tiles.is_empty() and not busy():
		ScreenKit.focus_soon(_tile(chosen.id) if chosen != null else tiles[0])


# ---- fusing ----

## A show is on, or its result is up.
func busy() -> bool:
	return show != null or result != null or swap != null


func _on_fuse() -> void:
	if busy() or chosen == null:
		return
	var problem: String = FusionRules.problem(party, chosen)
	if not problem.is_empty():
		GameAudio.of(self).sfx("weak_hit", 1.3)
		_nudge()
		return
	made = FusionRules.make(party, chosen)
	if made == null:
		party = Party.open(GameSave.of(self), titans)
		refresh()
		MenuLook.say(status, NOT_SAVED)
		return
	purse.show_counts(party.coins, 0)
	_hide_cards(true)
	show = FusionShow.make(lab, chosen)
	show.popped.connect(_on_popped)
	lab.add_child(show)


## The line jumps a little: read me.
func _nudge() -> void:
	status.pivot_offset = status.size / 2.0
	var tween: Tween = status.create_tween()
	for x: float in [10.0, -8.0, 5.0, 0.0]:
		tween.tween_property(status, "position:x", EDGE + x, 0.05)


## The cards and Back make room for the show, and the lab comes down into the middle of the screen.
func _hide_cards(away: bool) -> void:
	for control: Control in [_panel, $BackButton, _title]:
		control.visible = not away
	if _lift != null:
		_lift.kill()
	_lift = create_tween()
	_lift.tween_method(func(v: float) -> void:
		_lifted = v
		_fit(), _lifted, 0.0 if away else 1.0, 0.6).set_trans(Tween.TRANS_SINE)


func _on_popped() -> void:
	_big.text = "%s!" % made.species.name
	_big.visible = true
	MenuLook.spring_in(_big, 0.55, 0.4)


func _process(_delta: float) -> void:
	if show != null and show.over():
		_finish()


func _finish() -> void:
	show.end()
	show.queue_free()
	show = null
	refresh()
	_show_result()


## The card with what happened to whom.
func _show_result() -> void:
	result = MenuLook.card("Result", 300.0)
	result.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	result.grow_horizontal = Control.GROW_DIRECTION_BOTH
	result.grow_vertical = Control.GROW_DIRECTION_BEGIN
	result.offset_bottom = -34.0
	result.offset_top = -34.0
	result.custom_minimum_size = Vector2(760.0, 0.0)
	var margin := MarginContainer.new()
	margin.name = "Margin"
	for side: String in ["left", "right", "top", "bottom"]:
		margin.add_theme_constant_override("margin_" + side, 18)
	result.add_child(margin)
	var column := VBoxContainer.new()
	column.name = "Column"
	column.add_theme_constant_override("separation", 6)
	margin.add_child(column)
	var on_team: bool = party.on_team(made.uid)
	var lines: Array = [[MADE_TEAM % [made.title(), made.level] if on_team else MADE_HOME % [made.title(), made.level, TeamSwap.LAND], 32, MenuLook.INK],
		[made.species.flavor, 26, MenuLook.INK_SOFT],
		[STILL_HERE % [titans.get_titan(chosen.fused_from[0]).name, titans.get_titan(chosen.fused_from[1]).name], 26, MenuLook.INK_SOFT]]
	for i: int in lines.size():
		var l: Label = MenuLook.ink("Line%d" % i, str(lines[i][0]), lines[i][1], lines[i][2])
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		column.add_child(l)
	var buttons := HBoxContainer.new()
	buttons.name = "Buttons"
	buttons.alignment = BoxContainer.ALIGNMENT_CENTER
	buttons.add_theme_constant_override("separation", 20)
	column.add_child(buttons)
	var good := Button.new()
	good.name = "Good"
	good.text = "Hooray!"
	good.pressed.connect(close_result)
	var all: Array[Button] = [good]
	if not on_team and TeamSwap.can_swap(party, made.uid):
		var join := Button.new()
		join.name = "Join"
		join.text = "Put on the team"
		join.pressed.connect(_open_swap)
		all.push_front(join)
	for b: Button in all:
		b.custom_minimum_size = Vector2(320.0, 88.0)
		b.add_theme_font_size_override("font_size", 32)
		MenuLook.rounded_button(b)
		buttons.add_child(b)
	good.theme_type_variation = &"SunButton"
	add_child(result)
	MenuLook.spring_in(result, 0.0, 0.8)
	if GameInput.of(self).wants_highlight():
		ScreenKit.focus_soon(good)


func close_result() -> void:
	if result == null:
		return
	result.queue_free()
	result = null
	made = null
	_big.visible = false
	_hide_cards(false)
	refresh()
	if GameInput.of(self).wants_highlight():
		ScreenKit.focus_soon(_tile(chosen.id))


func _open_swap() -> void:
	swap = TeamSwap.make(party, made.uid)
	add_child(swap)
	swap.done.connect(func(swapped: bool) -> void:
		swap = null
		if swapped:
			close_result()
		elif GameInput.of(self).wants_highlight() and result != null:
			ScreenKit.focus_soon(result.find_child("Good", true, false) as Control))


## While the show runs any press hurries it along (never in its first moment: that press started it). B or Escape closes the
## result before it leaves the lab.
func _input(event: InputEvent) -> void:
	if show != null:
		var pressed: bool = event.is_pressed() and not event.is_echo() and (event is InputEventKey or event is InputEventJoypadButton
			or event is InputEventMouseButton or event is InputEventScreenTouch)
		if pressed and show.time > 1.0:
			show.skip()
		if event is InputEventKey or event is InputEventJoypadButton or event is InputEventMouseButton or event is InputEventScreenTouch:
			get_viewport().set_input_as_handled()
	elif result != null and swap == null and event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		close_result()
