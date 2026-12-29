class_name TitanDex
extends SectionScreen
## The Titan-dex, a field book: every titan in the game, in the titan data's order. Titans in the player's save
## show a photo of them in their home (DexCard); the others a shape in ink and "???". Opening a card shows the detail
## view (scripts/dex/dex_detail.gd).
## Once the player has titans of their own it opens on Glimmerland (TitanLand), where they all live; "All titans" there turns
## to the book, and "Glimmerland" in the book back again. A titan's page has the button that puts it on the team (TeamSwap).
## Works by touch (drag the grid to scroll, tap a card), mouse (wheel, click) and controller or keys
## (move the highlight, A or Enter opens, B or Escape closes the detail view, then goes back).

const CELL_SIZE: Vector2 = Vector2(248.0, 224.0)
const FILTER_ROOM: float = 76.0
## Six in a row on a narrower page (the 11-inch iPad and the mini): the cards come down in size, to this at the least.
const SNUG: float = 196.0
const SNUG_COLUMNS: int = 6
## The room kept over and under the highlighted card.
const ROOM_ROUND: float = 24.0
## How deep the soft edge is the cards go under.
const FADE: float = 18.0
## How far a finger moves before a press becomes a scroll (and no longer opens a card).
const DRAG_START: float = 24.0

## A card per titan, in grid order.
var cells: Array[DexCard] = []
var filters: CollectionFilters
var _shown: Array[DexCard] = []
var _empty: Label
## How big the cards are now (CELL_SIZE, or down to SNUG).
var cell_size: Vector2 = CELL_SIZE
var _caught: Dictionary[String, bool] = {}
## The finger scrolling the grid: its index (-1 when none), where it went down, the scroll then,
## and whether it moved far enough to count as a scroll.
var _touch_index: int = -1
var _touch_start: Vector2 = Vector2.ZERO
var _scroll_start: int = 0
var _dragging: bool = false
var _last_opened: Button = null
var _glide: Tween
## The card the page is to show again once a run of resizes is over, and how many resizes there have been.
var _keep: DexCard = null
var _resizes: int = 0
## Frames until the cards that came into sight get their pictures (the page moves them a frame after it scrolled).
var _wake_in: int = 0
var _hints: MenuHints
var _meter: MenuMeter
var _rim: ColorRect
## The player's titans, coins and all (the same save fields Story Mode reads when it comes back).
var party: Party
## Where they live (null while they have none), over the grid.
var land: TitanLand
## The page of one of theirs, open over Glimmerland, and what stands over its hologram; the same in the book.
var own_page: DexDetail
var own_spot: DexTeamSpot
var _book_spot: DexTeamSpot
## The question who trades places, while it is open.
var swap: TeamSwap
var _to_land: Button

@onready var scroll: ScrollContainer = $Scroll
@onready var grid: DexGrid = $Scroll/Margin/Grid
@onready var detail: DexDetail = $Detail


func _ready() -> void:
	theme = MenuLook.theme()
	super()
	_dress()
	var titans: GameTitans = GameTitans.of(self)
	_caught = DexBook.caught_ids(GameSave.of(self))
	detail.setup(_caught, DexBook.stat_maxes(titans))
	detail.closed.connect(_on_detail_closed)
	var caught_count: int = 0
	for t: GameTitans.Titan in titans.all_with(_caught):
		var cell: DexCard = DexCard.make(t, _caught.has(t.id), CELL_SIZE, cells.size() + 1)
		cell.name = "Cell_" + t.id
		cell.pressed.connect(_on_cell_pressed.bind(cell))
		cell.focus_entered.connect(_on_cell_focus.bind(cell))
		grid.add_child(cell)
		cells.append(cell)
		_shown.append(cell)
		if _caught.has(t.id) and t.fused_from.is_empty():  # nobody catches a fusion
			caught_count += 1
	(find_child("Count", true, false) as Label).text = "Caught %d / %d" % [caught_count, titans.count()]
	_meter.fill_to(float(caught_count) / float(maxi(1, titans.count())), 0.05, 0.7)
	scroll.resized.connect(_refit)
	_fit_columns()
	grid.sort_children.connect(_regrow_cards)
	scroll.get_v_scroll_bar().value_changed.connect(func(_at: float) -> void: _wake_in = 2)
	detail.page_turned.connect(_on_page_turned)
	detail.visibility_changed.connect(_show_hints)
	detail.visibility_changed.connect(_rest_grid)
	GameInput.of(self).kind_changed.connect(_show_hints)
	_show_hints()
	_settle.call_deferred()
	# Connected after SectionScreen's highlight for Back, so the card wins (see _on_input_kind_changed).
	GameInput.of(self).kind_changed.connect(_on_input_kind_changed)
	_move_in()
	if land == null and GameInput.of(self).wants_highlight() and not cells.is_empty():
		ScreenKit.focus_soon(cells[0])


# ---- the player's own titans ----

## Opens on Glimmerland once there is somebody living there: the save has fighters (a game that never began has only
## the starter it will be given).
func _move_in() -> void:
	party = Party.open(GameSave.of(self), GameTitans.of(self))
	var saved: Variant = GameSave.of(self).get_field("fighters")
	if not saved is Array or (saved as Array).is_empty():
		return
	land = TitanLand.make(party, titans_caught(), GameTitans.of(self).count())
	detail.add_sibling(land)
	move_child(land, detail.get_index())
	land.picked.connect(open_own)
	land.left.connect(func() -> void: GameRouter.of(self).back())
	land.book_wanted.connect(show_book)
	_to_land = Button.new()
	_to_land.name = "ToLand"
	_to_land.text = TeamSwap.LAND
	_to_land.theme_type_variation = &"SunButton"
	_to_land.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	_to_land.offset_left = -40.0 - 306.0 - 20.0 - 280.0
	_to_land.offset_right = -40.0 - 306.0 - 20.0
	_to_land.offset_top = 30.0
	_to_land.offset_bottom = 114.0
	_to_land.add_theme_font_size_override("font_size", 30)
	_to_land.add_theme_stylebox_override("focus", DexLook.dark_ring())
	_to_land.pressed.connect(show_land)
	$BackButton.add_sibling(_to_land)
	($BackButton as Button).focus_neighbor_right = $BackButton.get_path_to(_to_land)
	_to_land.focus_neighbor_left = _to_land.get_path_to($BackButton)
	_to_land.focus_neighbor_bottom = _to_land.get_path_to(cells[0])
	_book_spot = DexTeamSpot.put(detail, party, Callable(), _find_in_land)
	detail.shown.connect(func(id: String) -> void: _book_spot.show_kind(id, _caught.has(id)))
	show_land()


func titans_caught() -> int:
	var count: int = 0
	for cell: DexCard in cells:
		count += 1 if _caught.has(cell.species.id) and cell.species.fused_from.is_empty() else 0
	return count


func in_land() -> bool:
	return land != null and land.visible


func show_land() -> void:
	if land == null:
		return
	land.visible = true
	_rest_grid()
	land.come_back()
	_show_hints()


## The book: every titan there is.
func show_book() -> void:
	if land != null:
		land.visible = false
	filters.reset()
	_rest_grid()
	_wake_cards()
	_deal()
	_show_hints()
	if GameInput.of(self).wants_highlight():
		ScreenKit.focus_soon(_last_opened if _last_opened != null else cells[0])


## Opens the page of one of the player's own over Glimmerland, with its hologram and the button for the team. Before and After go
## on through all of theirs, corner by corner.
func open_own(uid: String) -> void:
	var at: int = party.index_of(uid)
	if at < 0 or own_page != null:
		return
	own_page = DexDetail.open_over(self, party.fighters[at], land.all_in_order())
	DexLook.reach(own_page.first_button())
	own_spot = DexTeamSpot.put(own_page, party, ask_swap)
	own_spot.show_fighter(own_page.fighter)
	own_page.shown.connect(func(_id: String) -> void:
		if own_page.fighter != null:
			own_spot.show_fighter(own_page.fighter))
	own_page.closed.connect(_on_own_closed)
	land.rest(true)
	# What one came for.
	if GameInput.of(self).wants_highlight() and own_spot.button.visible:
		ScreenKit.focus_soon(own_spot.button)


## Back in Glimmerland, at the titan shown last.
func _on_own_closed() -> void:
	var uid: String = own_spot.uid
	# (The highlight goes to the one shown last, not back to where it was.)
	own_page._highlighted = null
	own_page = null
	own_spot = null
	land.rest(false)
	land.go_to_titan(uid)


## Asks who trades places with titan `uid`, over everything else.
func ask_swap(uid: String) -> void:
	if swap != null or not TeamSwap.can_swap(party, uid):
		return
	swap = TeamSwap.make(party, uid)
	swap.done.connect(_on_swapped)
	# Over the page, on its layer.
	(own_page if own_page != null else self as Control).add_child(swap)


func _on_swapped(swapped: bool) -> void:
	var said: String = swap.said
	swap = null
	if swapped:
		land.refresh()
	if own_page == null:
		return
	if own_page.fighter != null:
		own_spot.show_fighter(own_page.fighter)
	if swapped:
		TeamLook.sparkle(own_spot)
		own_page.guide().say([DexTalk.unspoken(said)] as Array[DexTalk.Line], 0.1)
	if GameInput.of(self).wants_highlight():
		ScreenKit.focus_soon(own_spot.button)


## From a kind's page in the book to the player's own one of it.
func _find_in_land(uid: String) -> void:
	detail.close()
	show_land()
	land.go_to_titan(uid)


## The book's look: cover, page, the bar under the count and the line at the bottom.
func _dress() -> void:
	filters = CollectionFilters.make(["caught", "not_yet"])
	filters.add_theme_constant_override("separation", 18)
	filters.set_anchors_preset(Control.PRESET_TOP_WIDE)
	filters.offset_top = DexPageParts.TOP
	filters.offset_bottom = DexPageParts.TOP + FILTER_ROOM - DexPageParts.GAP
	filters.picked.connect(_filter)
	for chip: Button in filters.get_children():
		chip.focus_entered.connect(_show_hints)
		chip.focus_exited.connect(_show_hints)
	scroll.add_sibling(filters)
	$Page.offset_top += FILTER_ROOM
	scroll.offset_top += FILTER_ROOM
	_empty = MenuLook.ink("Empty", "", 30)
	_empty.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_empty.set_anchors_preset(Control.PRESET_FULL_RECT)
	_empty.anchor_right = 0.5
	_empty.offset_top = scroll.offset_top
	_empty.offset_bottom = scroll.offset_bottom
	_empty.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_empty.visible = false
	scroll.add_sibling(_empty)
	DexLook.wear($Backdrop as Control, DexLook.cover_look())
	DexLook.wear($Page as Control, DexLook.page_look(0.5))
	MenuLook.rounded_button($BackButton as Button)
	# Here for both: before its first frame the open page does not know the book's theme.
	for back: Button in [$BackButton, detail.get_node("CloseButton")]:
		DexLook.reach(back)
	_meter = DexLook.brushed(MenuMeter.make("Meter", 14.0, false), 0.6)
	_meter.colour = MenuLook.SUN
	# The bar's own empty part is made for paper; on the blue it lies in a pale groove.
	var groove := PanelContainer.new()
	groove.name = "Groove"
	groove.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var pale := StyleBoxFlat.new()
	pale.bg_color = Color(MenuLook.PAPER, 0.30)
	pale.set_corner_radius_all(8)
	groove.add_theme_stylebox_override("panel", pale)
	groove.add_child(_meter)
	$CountPlate/Column.add_child(groove)
	_hints = MenuHints.make()
	_hints.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	_hints.offset_top = -56.0
	_hints.offset_bottom = -10.0
	add_child(_hints)
	DexLook.bookmark(scroll.get_v_scroll_bar())
	# The cards go under the page's edge softly.
	_rim = ColorRect.new()
	_rim.name = "Rim"
	_rim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_rim.set_anchors_preset(Control.PRESET_FULL_RECT)
	for side: String in ["left", "top", "right", "bottom"]:
		_rim.set("offset_" + side, $Page.get("offset_" + side))
	scroll.add_sibling(_rim)
	DexLook.wear(_rim, DexLook.page_look(0.5, FADE))


## Once the grid has its places.
func _settle() -> void:
	await get_tree().process_frame
	if is_inside_tree():
		_wake_cards()
		_deal()


## True when the titan with this id is in the player's save.
func is_caught(id: String) -> bool:
	return _caught.has(id)


## Opens the detail view for the titan with this id.
func open_titan(id: String) -> void:
	var t: GameTitans.Titan = GameTitans.of(self).get_titan(id)
	if t == null:
		push_warning("TitanDex: no titan " + id)
		return
	# Closing the view puts the highlight back on this titan's card, however it was opened.
	for cell: Button in cells:
		if str(cell.get_meta("titan")) == id:
			_last_opened = cell
	detail.show_titan(t)
	if GameInput.of(self).wants_highlight():
		ScreenKit.focus_soon(detail.first_wanted())


func _process(_delta: float) -> void:
	if _wake_in > 0:
		_wake_in -= 1
		if _wake_in == 0:
			_wake_cards()


## Under an open page the grid is still there (its highlight, its place) but not drawn: that is most of the drawing.
func _rest_grid() -> void:
	var covered: bool = detail.visible or in_land()
	filters.visible = not covered
	_empty.visible = not covered and _shown.is_empty()
	for part: CanvasItem in [$Backdrop, $Page, $Title, $CountPlate, $BackButton, scroll, _rim]:
		part.modulate.a = 0.0 if covered else 1.0
	if land == null:
		return
	_to_land.modulate.a = 0.0 if covered else 1.0
	# Under Glimmerland the highlight cannot go to the book's cards.
	for part: Control in [$BackButton, _to_land, scroll]:
		part.focus_behavior_recursive = Control.FOCUS_BEHAVIOR_DISABLED if in_land() else Control.FOCUS_BEHAVIOR_INHERITED


## Makes the pictures of the cards that are on the page, or nearly.
func _wake_cards() -> void:
	var seen: Rect2 = scroll.get_global_rect().grow_individual(0.0, cell_size.y, 0.0, cell_size.y)
	for cell: DexCard in _shown:
		if cell.picture == null and seen.intersects(cell.get_global_rect()):
			cell.wake()


## The cards of the first page spring into their places, one after another.
func _deal() -> void:
	var seen: Rect2 = scroll.get_global_rect()
	for i: int in cells.size():
		if seen.intersects(cells[i].get_global_rect()):
			cells[i].arrive(0.022 * i)


func _show_hints(_kind: String = "") -> void:
	var acts: Array = [["pick", "Open"], ["back", "Back"]]
	var tip: String = "Tap a titan to read about it."
	if detail.visible:
		acts = [["pick", "Pick"], ["back", "Close"]]
		tip = "Tap Back to see the book."
		if _shown.size() > 1:
			acts.append_array([["before", "Before"], ["after", "Next"]])
			tip = "Tap a tab to learn more, or an arrow for the next titan."
	elif in_land():
		acts = [["pick", "See it"], ["back", "Back"], ["before", "Before"], ["after", "Next place"]]
		tip = "Tap a titan to see it. Swipe to go to the next place."
	elif _shown.is_empty() or filters.get_children().has(get_viewport().gui_get_focus_owner()):
		acts = [["pick", "Pick"], ["back", "Back"]]
		if _shown.is_empty():
			tip = ""
	_hints.show_for(GameInput.of(self).last_kind, acts, tip)


## As many columns as fit the two pages (4 on the 13-inch iPad, 6 on the other iPads and on 16:9). The d-pad follows them (_link_cards).
func _fit_columns() -> void:
	var margin: Control = grid.get_parent() as Control
	var room: float = scroll.size.x - margin.get_theme_constant("margin_left") - margin.get_theme_constant("margin_right") \
			- scroll.get_v_scroll_bar().size.x
	var wide: float = CELL_SIZE.x
	if DexGrid.most_columns(room, wide) < SNUG_COLUMNS and DexGrid.most_columns(room, SNUG) >= SNUG_COLUMNS:
		wide = DexGrid.widest_card(room, SNUG_COLUMNS)
	if wide != cell_size.x:
		cell_size = Vector2(wide, minf(wide, CELL_SIZE.y))
		for card: DexCard in cells:
			card.take_room(cell_size)
	grid.columns = DexGrid.most_columns(room, wide)
	_link_cards()
	_wake_cards.call_deferred()


## The window got another size: the cards are laid out again, and the page still shows the card it showed.
func _refit() -> void:
	# Picked once for a run of resizes (a window edge being dragged): until the page has settled, the cards are not yet
	# where the new columns put them.
	if _keep == null:
		_keep = _card_to_keep()
	_resizes += 1
	var mine: int = _resizes
	_fit_columns()
	# A window tells its size before the frame lays the page out: only two frames on do the cards have their new places.
	await get_tree().process_frame
	await get_tree().process_frame
	if not is_inside_tree() or _keep == null:
		return
	_bring_into_sight(_keep, 0.0)
	if mine == _resizes:
		_keep = null


## With a page open, its titan's card. Else the highlighted card (also one the page is still gliding to), else the
## first card the page shows from its top.
func _card_to_keep() -> DexCard:
	if detail.visible and _last_opened != null:
		return _last_opened as DexCard
	var focused: DexCard = get_viewport().gui_get_focus_owner() as DexCard
	# (Also after the mouse only moved. A click, a wheel or a finger takes the highlight off: GameInput.)
	if focused != null and cells.has(focused):
		return focused
	for card: DexCard in _shown:
		if card.position.y + grid.position.y >= scroll.scroll_vertical - 1.0:
			return card
	return null


func _regrow_cards() -> void:
	for card: DexCard in _shown:
		card.regrow()
	# A filter can bring a card from the last row straight to the first.
	_wake_cards()


## Keep the cards and their numbers. DexGrid closes the gaps between those still showing.
func _filter(key: String) -> void:
	_shown.clear()
	detail.matches.clear()
	for card: DexCard in cells:
		card.visible = key == "all" or card.species.type == key or (key == "caught" and card.caught) \
				or (key == "not_yet" and not card.caught)
		if card.visible:
			_shown.append(card)
			if key != "all":
				detail.matches.append(card.species)
	_empty.text = "You caught them all!" if key == "not_yet" else "Catch a titan to see it here."
	_empty.visible = _shown.is_empty()
	_show_hints()
	_keep = null
	_last_opened = null
	if _glide != null:
		_glide.kill()
	scroll.scroll_vertical = 0
	_link_cards()


## Up from the first row to the picked filter, then Back.
func _link_cards() -> void:
	var wide: int = grid.columns
	var back: Button = $BackButton
	for i: int in _shown.size():
		var on: DexCard = _shown[i]
		var column: int = i % wide
		on.focus_neighbor_left = on.get_path_to(_shown[i - 1] if column > 0 else on)
		on.focus_neighbor_right = on.get_path_to(_shown[i + 1] if column < wide - 1 and i + 1 < _shown.size() else on)
		on.focus_neighbor_top = on.get_path_to(_shown[i - wide] if i >= wide else filters.active)
		# From the row before a short last one to its last card.
		var last_row: bool = i / wide == (_shown.size() - 1) / wide
		on.focus_neighbor_bottom = on.get_path_to(on if last_row else _shown[mini(i + wide, _shown.size() - 1)])
	var first: Button = _shown[0] if not _shown.is_empty() else filters.active
	filters.link(back, first)
	back.focus_neighbor_bottom = back.get_path_to(first)
	if _to_land != null:
		_to_land.focus_neighbor_bottom = _to_land.get_path_to(first)


## Brings a card into sight, with room for its ring. seconds: how long the page takes to get there.
func _bring_into_sight(cell: DexCard, seconds: float) -> void:
	var top: float = cell.position.y + grid.position.y
	var least: int = ceili(top + cell_size.y + ROOM_ROUND - scroll.size.y)
	var most: int = floori(top - ROOM_ROUND)
	var to: int = clampi(scroll.scroll_vertical, least, maxi(least, most))
	if _glide != null:
		_glide.kill()
	if seconds <= 0.0:
		scroll.scroll_vertical = to
	elif to != scroll.scroll_vertical:
		_glide = create_tween()
		_glide.tween_property(scroll, "scroll_vertical", to, seconds).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)


## The highlight moved to a card (a press by finger or mouse gives it the focus too: the page stays where it is then).
func _on_cell_focus(cell: DexCard) -> void:
	if GameInput.of(self).wants_highlight():
		_bring_into_sight(cell, 0.16)


func _on_cell_pressed(cell: Button) -> void:
	if _dragging or detail.visible or in_land():
		# The finger was scrolling the grid, not choosing a card.
		return
	open_titan(str(cell.get_meta("titan")))


## Closing the view after turning pages leads to the card of the titan shown last, and that card is on the page.
func _on_page_turned(id: String) -> void:
	for cell: DexCard in cells:
		if cell.species.id == id:
			_last_opened = cell
			_bring_into_sight(cell, 0.0)


func _on_detail_closed() -> void:
	if in_land():
		return
	if GameInput.of(self).wants_highlight() and _last_opened != null:
		ScreenKit.focus_soon(_last_opened)


## A controller or keyboard was picked up with nothing highlighted (after touch or a mouse): give
## the open view's first button the highlight, or in the grid the card opened last (else the
## first). This press only shows the highlight. (ScreenKit.highlight_when_wanted, used for Back,
## covers only the first pick-up, and only when the screen opened under touch or a mouse.)
func _on_input_kind_changed(_kind: String) -> void:
	if not GameInput.of(self).wants_highlight() or get_viewport().gui_get_focus_owner() != null or swap != null or own_page != null:
		return
	if in_land():
		land.take_highlight()
	elif detail.visible:
		ScreenKit.focus_soon(detail.first_wanted())
	elif _last_opened != null:
		ScreenKit.focus_soon(_last_opened)
	else:
		ScreenKit.focus_soon(_shown[0] if not _shown.is_empty() else filters.active)


## Back under the open detail view (reached by Tab, say) closes the view instead of leaving.
func _on_back_pressed() -> void:
	if detail.visible:
		detail.close()
		return
	super()


## B or Escape closes the detail view first (the router would leave the screen).
func _unhandled_input(event: InputEvent) -> void:
	if detail.visible and event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		detail.close()


## Scrolling by finger: the grid follows a finger that moved past DRAG_START. Godot sends the
## mouse copy of a touch (which presses the card) before the touch itself, so a card let go of
## during a scroll sees _dragging still set and does not open. The finger's release is always
## seen, even when the tap it ends opened the detail view, so no stale finger is kept.
func _input(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		var touch: InputEventScreenTouch = event as InputEventScreenTouch
		if touch.pressed and _touch_index < 0 and not detail.visible and not in_land() and scroll.get_global_rect().has_point(touch.position):
			_touch_index = touch.index
			_touch_start = touch.position
			_scroll_start = scroll.scroll_vertical
			_dragging = false
		elif not touch.pressed and touch.index == _touch_index:
			_touch_index = -1
			_dragging = false
	elif event is InputEventScreenDrag:
		var drag: InputEventScreenDrag = event as InputEventScreenDrag
		if drag.index != _touch_index or detail.visible:
			return
		if not _dragging and absf(drag.position.y - _touch_start.y) > DRAG_START:
			_dragging = true
			if _glide != null:
				_glide.kill()
		if _dragging:
			scroll.scroll_vertical = _scroll_start - int(drag.position.y - _touch_start.y)
			get_viewport().set_input_as_handled()
