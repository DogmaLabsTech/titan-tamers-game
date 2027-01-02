class_name ClothesShop
extends SectionScreen
## The clothing shop: the hero stands on a round stand before a mirror (ClothesStage) and tries on whatever is picked from the
## shelves on the right; what he likes is bought with coins and worn everywhere. The wares and prices are ClothesList's, paying
## and wearing Wardrobe's. Reached from the shop's wagon in Hearthfield (ClothesDoor).
## Works by touch, mouse, controller and keyboard. The highlight on a card tries it on at once, a press puts on what is his
## already or goes on to the button; the shoulder buttons (Q, E) change the shelf; the right stick, A and D or a finger turn him;
## B or Escape goes back to the cards, then out. What was only tried on stays in the shop.

const EDGE: float = 36.0
const HEAD_TOP: float = 30.0
## The shelves' part of the screen, from this share of its width on.
const PANEL_FROM: float = 0.538
const COLUMNS: int = 3
const FOOT: float = 196.0
const TAB: float = 84.0
## shelf -> the picture on its tab.
const TAB_PICTURES: Dictionary[String, String] = {
	"hat": "trail-cap", "top": "hoodie-mustard", "shirt": "shirt-sea", "trousers": "trousers-moss", "shoes": "shoes-red", "pack": "pack-sky",
}
const TURN_LEFT: StringName = &"clothes_turn_left"
const TURN_RIGHT: StringName = &"clothes_turn_right"
const BOUGHT: String = "It's yours, and it's on!"
const BOUGHT_HAT: String = "It's yours, in every color!"
const YOURS: String = "Yours to wear."
const YOURS_ON: String = "You're wearing it."
const NICE: String = "Trying it on"
const COLOURS_TOO: String = "Trying it on. All colors come with it."
## How long a word about something that just happened stays (s).
const SAID: float = 3.0

var party: Party
var stage: ClothesStage
var shelf: String = ""
## The card picked on each shelf ("" his own), in the colour picked.
var picked: Dictionary[String, String] = {}
var tiles: Array[ClothesTile] = []
var tabs: Dictionary[String, Button] = {}
var outfits: OutfitPage
var outfit_button: Button
var swatches: Array[Button] = []
var deal: Button
var status: Label
var purse: Purse
var hints: MenuHints
var _view: SubViewportContainer
var _viewport: SubViewport
var _panel: PanelContainer
var _heading: Label
var _count: Label
var _scroll: ScrollContainer
var _grid: GridContainer
var _name: Label
var _colours: HBoxContainer
var _verb: Label
var _cost: HBoxContainer
var _price: Label
var _before: Control
var _after: Control
var _turn_hint: HBoxContainer
var _dragging: bool = false
var _said: float = 0.0
## The colour each hat was last looked at in.
var _colour_of: Dictionary[String, String] = {}


func _ready() -> void:
	theme = MenuLook.theme()
	super()
	party = Party.open(GameSave.of(self), GameTitans.of(self))
	for slot: String in ClothesList.SLOTS:
		picked[slot] = party.clothes.worn.get(slot, "")
	PauseMenu.ensure_actions()  # (The shoulder buttons, for a shop opened without the town.)
	for way: Array in [[TURN_LEFT, KEY_A], [TURN_RIGHT, KEY_D]]:
		if not InputMap.has_action(way[0]):
			InputMap.add_action(way[0])
			var key := InputEventKey.new()
			key.physical_keycode = way[1]
			InputMap.action_add_event(way[0], key)
	_build_view()
	_build_panel()
	_build_top()
	_build_outfits()
	stage.wear(party.clothes.worn)
	GameInput.of(self).kind_changed.connect(_on_kind)
	purse.show_counts(party.coins, 0, true)
	open_shelf(ClothesList.SLOTS[0], true)
	_show_hints()


## Behind the router's veil: every hat is on him once.
func get_ready_to_show() -> void:
	await stage.get_ready_to_show()


func _exit_tree() -> void:
	# What he only tried on stays here.
	HeroClothes.outfit = party.clothes.worn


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
	stage = ClothesStage.make()
	_viewport.add_child(stage)
	var floor_area := Control.new()
	floor_area.name = "Turn"
	floor_area.set_anchors_preset(Control.PRESET_FULL_RECT)
	floor_area.gui_input.connect(_on_drag)
	add_child(floor_area)
	move_child(floor_area, 1)


func _build_panel() -> void:
	_panel = PanelContainer.new()
	_panel.name = "Shelves"
	_panel.set_anchors_preset(Control.PRESET_FULL_RECT)
	_panel.anchor_left = PANEL_FROM
	_panel.offset_right = -EDGE + 12.0
	_panel.offset_top = 118.0
	_panel.offset_bottom = -EDGE + 12.0
	var back := MenuLook.plate(0.62, 34)
	back.set_content_margin_all(16.0)
	_panel.add_theme_stylebox_override("panel", back)
	add_child(_panel)
	var column := VBoxContainer.new()
	column.name = "Column"
	column.add_theme_constant_override("separation", 12)
	_panel.add_child(column)
	column.add_child(_build_tabs())
	var head := HBoxContainer.new()
	head.name = "Head"
	head.mouse_filter = Control.MOUSE_FILTER_IGNORE
	column.add_child(head)
	_heading = MenuLook.rounded(MenuLook.light("ShelfName", "", 36))
	_heading.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(_heading)
	_count = MenuLook.light("Count", "", 25, Color(MenuLook.PAPER, 0.9))
	head.add_child(_count)
	_scroll = ScrollContainer.new()
	_scroll.name = "Scroll"
	_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_scroll.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_SHOW_NEVER
	_scroll.follow_focus = true
	_scroll.scroll_deadzone = 16
	column.add_child(_scroll)
	var room := MarginContainer.new()
	room.name = "Room"
	room.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	for side: String in ["left", "right", "top", "bottom"]:
		room.add_theme_constant_override("margin_" + side, 11)
	_scroll.add_child(room)
	_grid = GridContainer.new()
	_grid.name = "Grid"
	_grid.columns = COLUMNS
	_grid.mouse_filter = Control.MOUSE_FILTER_PASS
	_grid.add_theme_constant_override("h_separation", 12)
	_grid.add_theme_constant_override("v_separation", 14)
	room.add_child(_grid)
	column.add_child(_build_foot())


func _build_tabs() -> Control:
	var row := HBoxContainer.new()
	row.name = "Tabs"
	row.add_theme_constant_override("separation", 10)
	_before = _glyph_place("Before")
	row.add_child(_before)
	for slot: String in ClothesList.SLOTS:
		var tab := Button.new()
		tab.name = "Tab_" + slot
		tab.custom_minimum_size = Vector2(0.0, TAB)
		tab.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		tab.focus_mode = Control.FOCUS_NONE  # The shoulder buttons do it, so the highlight has fewer stops.
		tab.material = MenuLook.painted(TAB)
		tab.pressed.connect(open_shelf.bind(slot))
		var picture := TextureRect.new()
		picture.name = "Picture"
		picture.texture = ClothesTile.picture_of(slot, TAB_PICTURES[slot])
		picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		picture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
		picture.set_anchors_preset(Control.PRESET_FULL_RECT)
		picture.offset_top = 5.0
		picture.offset_bottom = -5.0 - MenuLook.LIP
		tab.add_child(picture)
		row.add_child(tab)
		tabs[slot] = tab
	_after = _glyph_place("After")
	row.add_child(_after)
	return row


func _glyph_place(node_name: String) -> Control:
	var place := CenterContainer.new()
	place.name = node_name
	place.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return place


func _build_foot() -> Control:
	var foot := PanelContainer.new()
	foot.name = "Foot"
	foot.custom_minimum_size = Vector2(0.0, FOOT)
	foot.add_theme_stylebox_override("panel", MenuLook.paper())
	foot.material = MenuLook.painted(FOOT)
	var row := HBoxContainer.new()
	row.name = "Row"
	row.add_theme_constant_override("separation", 16)
	foot.add_child(row)
	var words := VBoxContainer.new()
	words.name = "Words"
	words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	words.alignment = BoxContainer.ALIGNMENT_CENTER
	words.add_theme_constant_override("separation", 6)
	row.add_child(words)
	_name = MenuLook.rounded(MenuLook.ink("Chosen", "", 36))
	_name.clip_text = true
	_name.resized.connect(func() -> void: MenuLook.fit(_name, 36))
	words.add_child(_name)
	status = MenuLook.ink("Status", "", MenuLook.SMALL, MenuLook.INK_SOFT)
	status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	words.add_child(status)
	_colours = HBoxContainer.new()
	_colours.name = "Colours"
	_colours.add_theme_constant_override("separation", 10)
	words.add_child(_colours)
	deal = Button.new()
	deal.name = "Deal"
	deal.theme_type_variation = &"SunButton"
	deal.custom_minimum_size = Vector2(220.0, 136.0)
	deal.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	deal.pressed.connect(_on_deal)
	row.add_child(deal)
	var inside := VBoxContainer.new()
	inside.name = "Words"
	inside.set_anchors_preset(Control.PRESET_FULL_RECT)
	inside.offset_bottom = -MenuLook.LIP
	inside.alignment = BoxContainer.ALIGNMENT_CENTER
	inside.mouse_filter = Control.MOUSE_FILTER_IGNORE
	inside.add_theme_constant_override("separation", -2)
	deal.add_child(inside)
	_verb = MenuLook.rounded(MenuLook.ink("Verb", "", 46))
	_verb.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	inside.add_child(_verb)
	_cost = HBoxContainer.new()
	_cost.name = "Cost"
	_cost.alignment = BoxContainer.ALIGNMENT_CENTER
	_cost.mouse_filter = Control.MOUSE_FILTER_IGNORE
	inside.add_child(_cost)
	var coin: ItemPicture = ItemPicture.make("coin", 44, 1.6, 0.9)
	coin.name = "Coin"
	_cost.add_child(coin)
	_price = MenuLook.ink("Price", "", 32)
	_cost.add_child(_price)
	return foot


func _build_top() -> void:
	purse = Purse.make(false)
	purse.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	purse.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	purse.offset_right = -EDGE
	purse.offset_left = -EDGE
	purse.offset_top = HEAD_TOP + 8.0
	purse.wanted = true
	add_child(purse)
	_turn_hint = HBoxContainer.new()
	_turn_hint.name = "TurnHint"
	_turn_hint.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_turn_hint.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	_turn_hint.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_turn_hint.offset_left = EDGE
	_turn_hint.offset_bottom = -EDGE
	_turn_hint.offset_top = -EDGE
	_turn_hint.add_theme_constant_override("separation", 10)
	add_child(_turn_hint)


# ---- outfits ----

func _build_outfits() -> void:
	outfit_button = Button.new()
	outfit_button.name = "Outfits"
	outfit_button.text = "Outfits"
	outfit_button.anchor_left = PANEL_FROM
	outfit_button.anchor_right = PANEL_FROM
	outfit_button.offset_top = HEAD_TOP
	outfit_button.offset_bottom = HEAD_TOP + TAB
	outfit_button.offset_right = 224.0
	outfit_button.pressed.connect(_toggle_outfits)
	add_child(outfit_button)
	outfit_button.focus_neighbor_left = outfit_button.get_path_to($BackButton)
	$BackButton.focus_neighbor_right = $BackButton.get_path_to(outfit_button)
	outfits = OutfitPage.new()
	outfits.name = "OutfitPage"
	outfits.hide()
	_panel.add_child(outfits)
	outfits.build(party, outfit_button, $BackButton)
	outfits.changed.connect(_show_outfit)


func _toggle_outfits() -> void:
	MenuLook.sound(self, "page")
	_said = 0.0
	if outfits.visible:
		outfits.hide()
		_panel.get_node("Column").show()
		_link()
		stage.look_at_shelf(shelf)
		_show_pick()
		var tile: ClothesTile = tile_of(picked[shelf])
		_scroll.ensure_control_visible.call_deferred(tile)
		if GameInput.of(self).wants_highlight():
			ScreenKit.focus_soon(tile)
		outfit_button.text = "Outfits"
	else:
		_panel.get_node("Column").hide()
		outfits.open()
		stage.look_at_shelf("")
		_show_outfit()
		outfit_button.text = "Clothes"


func _show_outfit() -> void:
	if stage.wearing != party.clothes.worn:
		stage.wear(party.clothes.worn)
	for slot: String in ClothesList.SLOTS:
		picked[slot] = party.clothes.worn.get(slot, "")
	if not picked.hat.is_empty():
		_colour_of[ClothesList.base(picked.hat)] = picked.hat


func _on_back_pressed() -> void:
	if not outfits.visible:
		super()
	elif not outfits.cancel():
		_toggle_outfits()


# ---- the shelves ----

## Shows the shelf `slot`: its cards, the one he has on (or tried on) picked.
func open_shelf(slot: String, quiet: bool = false) -> void:
	if slot == shelf:
		return
	shelf = slot
	_said = 0.0
	for one: String in tabs:
		tabs[one].add_theme_stylebox_override("normal", MenuLook.paper("sun" if one == slot else "paper"))
		tabs[one].add_theme_stylebox_override("hover", MenuLook.paper("sun_bright" if one == slot else "bright"))
	for tile: ClothesTile in tiles:
		_grid.remove_child(tile)
		tile.queue_free()
	tiles.clear()
	var ids: Array[String] = [""]
	ids.append_array(ClothesList.on_shelf(slot))
	for id: String in ids:
		var tile: ClothesTile = ClothesTile.make(slot, id)
		tile.pressed.connect(_on_tile_pressed.bind(id))
		tile.focus_entered.connect(_on_tile_focus.bind(id))
		_grid.add_child(tile)
		tiles.append(tile)
	_link()
	_heading.text = ClothesList.TITLES[slot]
	_scroll.scroll_vertical = 0
	stage.look_at_shelf(slot, quiet)
	_show_pick()
	if not quiet:
		MenuLook.sound(self, "page")
	if GameInput.of(self).wants_highlight():
		ScreenKit.focus_soon(tile_of(picked[slot]))


func turn_shelf(way: int) -> void:
	open_shelf(ClothesList.SLOTS[posmod(ClothesList.SLOTS.find(shelf) + way, ClothesList.SLOTS.size())])


## Where the highlight goes from each card: along the rows, up to Outfits, down to the button.
func _link() -> void:
	var back: Button = $BackButton
	for i: int in tiles.size():
		var tile: ClothesTile = tiles[i]
		var last_row: bool = i / COLUMNS == (tiles.size() - 1) / COLUMNS
		tile.focus_neighbor_left = tile.get_path_to(tiles[i - 1] if i % COLUMNS > 0 else back)
		tile.focus_neighbor_right = tile.get_path_to(tiles[i + 1] if i % COLUMNS < COLUMNS - 1 and i + 1 < tiles.size() else tile)
		tile.focus_neighbor_top = tile.get_path_to(tiles[i - COLUMNS] if i >= COLUMNS else outfit_button)
		tile.focus_neighbor_bottom = tile.get_path_to(deal if last_row else tiles[mini(i + COLUMNS, tiles.size() - 1)])
	outfit_button.focus_neighbor_bottom = outfit_button.get_path_to(tiles[0])
	back.focus_neighbor_bottom = back.get_path_to(tiles[0])


func tile_of(id: String) -> ClothesTile:
	var ware: String = ClothesList.base(id)
	for tile: ClothesTile in tiles:
		if tile.id == ware:
			return tile
	return tiles[0]


## He tries on `id` ("": his own), in its colour.
func try_on(id: String) -> void:
	if picked[shelf] == id and stage.wearing.get(shelf, "") == id:
		return
	picked[shelf] = id
	if shelf == "hat" and not id.is_empty():
		_colour_of[ClothesList.base(id)] = id
	_said = 0.0
	_show_pick()


## The hat in the colour it was last looked at in, or that he wears.
func _in_colour(id: String) -> String:
	if shelf != "hat" or id.is_empty():
		return id
	var on: String = party.clothes.worn.get("hat", "")
	return _colour_of.get(id, on if not on.is_empty() and ClothesList.base(on) == id else id)


func _on_tile_focus(id: String) -> void:
	if GameInput.of(self).wants_highlight():
		var tile: ClothesTile = tile_of(id)
		if ClothesList.base(picked[shelf]) != id:
			MenuLook.sound(self, "move")
			try_on(_in_colour(id))
		_scroll.ensure_control_visible.call_deferred(tile)


func _on_tile_pressed(id: String) -> void:
	try_on(_in_colour(id))
	if _theirs(picked[shelf]):
		put_on()
	else:
		MenuLook.sound(self, "tap")
		if GameInput.of(self).wants_highlight():
			deal.grab_focus()


func _on_swatch(id: String) -> void:
	try_on(id)
	if _theirs(id):
		put_on()
	else:
		MenuLook.sound(self, "tap")


func _theirs(id: String) -> bool:
	return id.is_empty() or party.clothes.has(id)


# ---- buying and wearing ----

func _on_deal() -> void:
	if _theirs(picked[shelf]):
		put_on()
	else:
		buy()


func buy() -> void:
	var id: String = picked[shelf]
	var why: String = Wardrobe.buy(party, id)
	if not why.is_empty():
		MenuLook.sound(self, "no")
		stage.act(&"no")
		_say(why)
		_nudge(deal)
		return
	purse.show_counts(party.coins, 0)
	GameAudio.of(self).sfx("beat_good")
	stage.act(&"cheer")
	_burst()
	_show_pick()
	_say(BOUGHT_HAT if shelf == "hat" else BOUGHT)


## Puts on what is his and picked.
func put_on() -> void:
	var id: String = picked[shelf]
	if party.clothes.wears(shelf, id):
		MenuLook.sound(self, "tap")
		return
	if not Wardrobe.wear(party, shelf, id):
		MenuLook.sound(self, "no")
		_say(Wardrobe.NOT_SAVED)
		return
	MenuLook.sound(self, "badge")
	stage.act(&"nod")
	_show_pick()


## Everything that depends on what is picked: him, the cards, the line and the button.
func _show_pick() -> void:
	var on: Dictionary[String, String] = {}
	for slot: String in picked:
		if not picked[slot].is_empty() and not (slot == "top" and shelf == "shirt"):  # (at the shirts he has nothing over his)
			on[slot] = picked[slot]
	if on != stage.wearing:
		stage.wear(on)
	var id: String = picked[shelf]
	var mine: int = 0
	for tile: ClothesTile in tiles:
		var theirs: bool = _theirs(tile.id)
		mine += 1 if theirs and not tile.id.is_empty() else 0
		var worn: String = party.clothes.worn.get(shelf, "")
		tile.show_state(theirs, ClothesList.base(worn) == tile.id, tile.id.is_empty() or party.coins >= ClothesList.price(tile.id))
		tile.chosen = tile.id == ClothesList.base(id)
		if shelf == "hat" and not tile.id.is_empty():
			tile.show_colour(_in_colour(tile.id))
	_count.text = "%d of %d yours" % [mine, tiles.size() - 1]
	_name.text = ClothesList.title(id) if not id.is_empty() else ClothesList.OWN[shelf]
	MenuLook.fit(_name, 36)
	_show_colours(id)
	_show_deal(id)


func _show_colours(id: String) -> void:
	var all: Array[String] = []
	if shelf == "hat" and not id.is_empty():
		all = ClothesList.colours(ClothesList.base(id))
	var same: bool = swatches.size() == all.size()
	for i: int in swatches.size():
		same = same and swatches[i].get_meta(&"id") == all[i]
	if not same:
		for old: Button in swatches:
			_colours.remove_child(old)
			old.queue_free()
		swatches.clear()
		for one: String in all:
			swatches.append(_swatch(one))
			_colours.add_child(swatches[-1])
		for i: int in swatches.size():
			swatches[i].focus_neighbor_left = swatches[i].get_path_to(swatches[maxi(i - 1, 0)])
			swatches[i].focus_neighbor_right = swatches[i].get_path_to(swatches[i + 1] if i + 1 < swatches.size() else deal)
	_colours.visible = not swatches.is_empty()
	var tile: ClothesTile = tile_of(id)
	for one: Button in swatches:
		one.focus_neighbor_top = one.get_path_to(tile)
		one.focus_neighbor_bottom = one.get_path_to(one)
		(one.get_node("Ring") as Control).visible = one.get_meta(&"id") == id
	deal.focus_neighbor_top = deal.get_path_to(tile)
	deal.focus_neighbor_left = deal.get_path_to(swatches[-1] if not swatches.is_empty() else tile)
	deal.focus_neighbor_bottom = deal.get_path_to(deal)
	deal.focus_neighbor_right = deal.get_path_to(deal)


## A round button in a hat's main colour.
func _swatch(id: String) -> Button:
	var b := Button.new()
	b.name = "Colour_" + id
	b.set_meta(&"id", id)
	b.custom_minimum_size = Vector2(56.0, 56.0)
	var colour: Color = ClothesList.dot(id)
	for state: String in ["normal", "hover", "pressed"]:
		var s := StyleBoxFlat.new()
		s.bg_color = colour.lightened(0.12) if state == "hover" else colour
		s.set_corner_radius_all(28)
		s.corner_detail = 14
		s.border_color = MenuLook.PAPER_BRIGHT
		s.set_border_width_all(4)
		s.shadow_color = Color(MenuLook.INK, 0.35)
		s.shadow_size = 3
		b.add_theme_stylebox_override(state, s)
	b.add_theme_stylebox_override("focus", MenuLook.ring(24))
	var ring := Panel.new()
	ring.name = "Ring"
	ring.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ring.set_anchors_preset(Control.PRESET_FULL_RECT)
	var line := StyleBoxFlat.new()
	line.draw_center = false
	line.border_color = MenuLook.INK
	line.set_border_width_all(4)
	line.set_corner_radius_all(31)
	line.corner_detail = 14
	line.set_expand_margin_all(3.0)
	ring.add_theme_stylebox_override("panel", line)
	b.add_child(ring)
	b.pressed.connect(_on_swatch.bind(id))
	b.focus_entered.connect(func() -> void:
		if GameInput.of(self).wants_highlight():
			try_on(id))
	return b


func _show_deal(id: String) -> void:
	var theirs: bool = _theirs(id)
	var on: bool = party.clothes.wears(shelf, id)
	var able: bool = theirs or party.coins >= ClothesList.price(id)
	_verb.text = "Wearing" if on else ("Wear" if theirs else "Buy")
	_verb.add_theme_font_size_override("font_size", 38 if on else 46)
	_cost.visible = not theirs
	if not theirs:
		_price.text = str(ClothesList.price(id))
	deal.theme_type_variation = &"SunButton" if able and not on else &""
	deal.modulate = Color.WHITE if able else Color(0.86, 0.86, 0.92)
	for l: Label in [_verb, _price]:
		l.modulate.a = 1.0 if able and not on else 0.6
	if _said > 0.0:
		return
	if on:
		status.text = YOURS_ON if not id.is_empty() else ""
	elif theirs:
		status.text = YOURS if not id.is_empty() else "Always free."
	elif not able:
		status.text = Wardrobe.problem(party, id)
	else:
		status.text = COLOURS_TOO if shelf == "hat" else NICE
	status.visible = not status.text.is_empty()


func _say(words: String) -> void:
	_said = SAID
	status.text = words
	status.visible = true


func _nudge(control: Control) -> void:
	var t: Tween = create_tween()
	var x: float = control.position.x
	for way: float in [-9.0, 9.0, -5.0, 0.0]:
		t.tween_property(control, "position:x", x + way, 0.05)


## Sparkles round him.
func _burst() -> void:
	var spot := Control.new()
	spot.name = "Burst"
	spot.mouse_filter = Control.MOUSE_FILTER_IGNORE
	spot.size = Vector2(size.x * 0.24, size.y * 0.5)
	var middle: Vector2 = stage.camera.unproject_position(stage.hero.global_position + Vector3(0.0, 0.95, 0.0)) * (size / Vector2(_viewport.size))
	spot.position = middle - spot.size / 2.0
	add_child(spot)
	MenuLook.sparkle(spot, 44, MenuLook.SUN, null, 1.5)
	get_tree().create_timer(2.0).timeout.connect(spot.queue_free)


# ---- the ways to work it ----

func _process(delta: float) -> void:
	if _said > 0.0:
		_said -= delta
		if _said <= 0.0:
			_show_deal(picked[shelf])
	var way: float = Input.get_axis(TURN_LEFT, TURN_RIGHT)
	if way != 0.0:
		stage.turn_by(way * ClothesStage.STICK_TURN * delta)


func _unhandled_input(event: InputEvent) -> void:
	if GameRouter.of(self).is_busy() or event.is_echo():
		return
	if outfits.visible:
		if event.is_action_pressed("ui_cancel"):
			get_viewport().set_input_as_handled()
			_on_back_pressed()
		return
	if event.is_action_pressed(PauseMenu.PAGE_BEFORE) or event.is_action_pressed(PauseMenu.PAGE_AFTER):
		get_viewport().set_input_as_handled()
		turn_shelf(-1 if event.is_action_pressed(PauseMenu.PAGE_BEFORE) else 1)
	elif event.is_action_pressed("ui_cancel"):
		var held: Control = get_viewport().gui_get_focus_owner()
		if held != null and GameInput.of(self).wants_highlight() and (held == deal or swatches.has(held)):
			get_viewport().set_input_as_handled()
			tile_of(picked[shelf]).grab_focus()


func _on_drag(event: InputEvent) -> void:
	if event is InputEventMouseButton and (event as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
		_dragging = event.is_pressed()
	elif event is InputEventMouseMotion and _dragging:
		stage.turn_by((event as InputEventMouseMotion).relative.x / maxf(size.x, 1.0) * ClothesStage.DRAG_TURN)


func _on_kind(_kind: String) -> void:
	_show_hints()
	if GameInput.of(self).wants_highlight() and get_viewport().gui_get_focus_owner() == null:
		ScreenKit.focus_soon(outfits.cards[0] if outfits.visible else tile_of(picked[shelf]))


func _show_hints() -> void:
	var kind: String = GameInput.of(self).last_kind
	for place: Array in [[_before, "before"], [_after, "after"]]:
		for old: Node in (place[0] as Node).get_children():
			(place[0] as Node).remove_child(old)
			old.queue_free()
		var glyph: Control = MenuHints.glyph_for(kind, place[1])
		if glyph != null:
			(place[0] as Control).add_child(glyph)
		(place[0] as Control).visible = glyph != null
	for old: Node in _turn_hint.get_children():
		_turn_hint.remove_child(old)
		old.queue_free()
	if kind == GameInput.CONTROLLER:
		_turn_hint.add_child(PadGlyph.of_button("right_stick", 44.0))
	elif kind == GameInput.KEYBOARD:
		_turn_hint.add_child(MenuHints.glyph("A", MenuLook.PAPER))
		_turn_hint.add_child(MenuHints.glyph("D", MenuLook.PAPER))
	_turn_hint.add_child(MenuLook.light("Words", "Turn around" if _turn_hint.get_child_count() > 0 else "Drag to turn around", 25))
