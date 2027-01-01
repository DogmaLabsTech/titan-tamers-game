class_name PauseMenu
extends CanvasLayer
## Story Mode's pause menu: the Pause button (top left, only while a finger was used last), Escape or the controller's Start
## open it. The world stands still while it is open (the tree is paused; this layer keeps running) and
## is not drawn behind it (MenuBackdrop).
## Its first page (PauseHome): Camera and Photo book above Team, Bag, Map, Titan-dex, Card binder (CardBinder), Album, Settings and
## Quit to menu (the main menu; the only way there by keys or controller, B never leaves Story Mode).
## Each opens a page over it; cancel (B, Escape, Backspace) or a page's Back button steps back one page (or
## out of a page's own step, such as picking where a titan moves), and closes the menu from the first page.
## Start closes it from any page. The tabs along the top, the controller's shoulder buttons and Q and E
## go straight from one page to the next (TABS). Every page is buttons, sliders and one text field, so touch, mouse,
## keyboard and controller all work; the highlight shows only for keyboard and controller players.
## A page may have: first_focus() or a "first" meta (the control to highlight), refresh(), cancel_step()
## (a step of its own to undo first), acts() (MenuHints: the buttons that work here) and tip() (the same for
## touch and mouse, one sentence). How pages look: MenuLook, docs/menu-look.md.
## Added by StoryScreen (PauseMenu.attach) after BattleLife, whose party it changes and writes.

## Opens and closes the menu: Escape, the controller's Start (Escape is also cancel: open, it steps
## back one page).
const PAUSE_ACTION: StringName = &"story_pause"
## To the page before and after (TABS), while the menu is open.
const PAGE_BEFORE: StringName = &"menu_page_before"
const PAGE_AFTER: StringName = &"menu_page_after"
## A controller's other buttons while the menu is open: straight to the map, the Titan-dex or the Controls page, the
## highlight on the page's first card, and on the map where the player is.
const QUICK: Dictionary[StringName, Array] = {
	&"menu_map": ["view"], &"menu_dex": ["x", "touch"], &"menu_buttons": ["y"], &"menu_first": ["ls"], &"menu_find_me": ["rs"],
}
const SIDE_MARGIN: float = 40.0
const TOP_MARGIN: float = 26.0
const LOW_MARGIN: float = 16.0
const BAR_HEIGHT: float = 92.0
const TAB_SIZE: Vector2 = Vector2(72.0, 72.0)
## How far a page slides in from the side.
const SLIDE: float = 90.0
## Seconds until the world is covered (the backdrop takes its picture first): then the cards come.
const COVERED: float = MenuBackdrop.COVER_TIME + 0.03
## Seconds a page's picture flies from its card to its tab, or back.
const TRAVEL_TIME: float = 0.28
const MAIN_PAGES: Array[Array] = [
	["Team", "Team"], ["Bag", "Bag"], ["Map", "Map"], ["Dex", "Titan-dex"], ["Binder", "Card binder"],
	["Album", "Album"], ["MainMenu", "Quit to menu"], ["Settings", "Settings"],
]
## The pages with a tab: the ones inside the menu.
const TABS: Array[String] = ["Team", "Bag", "Map", "Binder", "Album", "Settings"]
## All the tabs, in the first page's order. The Titan-dex is a screen of its own: its tab leaves the menu, and the
## buttons that turn the pages go past it.
const SHOWN_TABS: Array[String] = ["Team", "Bag", "Map", "Dex", "Binder", "Album", "Settings"]
const DEFAULT_ACTS: Array[Array] = [["pick", "Pick"], ["back", "Back"]]

## The menu opened or closed (tests listen).
signal opened
signal closed

var screen: StoryScreen
var life: BattleLife
var keeper: StoryPlace
var party: Party
var button: Button
var backdrop: MenuBackdrop
## Holds everything while the menu is open, and takes every touch.
var sheet: Control
var frame: PanelContainer
var title: Label
## The coins: a turning coin and the number, which counts to where it goes when it changes.
var coin: MenuIcon
var coins_label: Label
var back_button: Button
var camera_button: Button
var book_button: Button
var finder: PhotoCamera
var tab_bar: HBoxContainer
var tabs: Dictionary[String, Button] = {}
## Where the buttons that turn the page are shown, on either side of the tabs.
var before_button: MarginContainer
var after_button: MarginContainer
## False when the game could not be written as the menu opened, or its save is from a newer game.
var saved: bool = true
var hints: MenuHints
var holder: Control
## The pages open, the first page first; the focus each one had when the next opened over it.
var stack: Array[Control] = []
## The tab page open (TABS), "" on the first page.
var current: String = ""
## True when the last use_item() worked, and what cheer() is then to sound like: [item, the titan's species id].
var item_used: bool = false
var _to_cheer: Array[String] = []
var _focus_before: Array[Control] = []
## Opened straight at a page (open_at): Back from that page goes back to the game.
var _straight: bool = false
## True from asking the router for another screen until it is done.
var _leaving: bool = false
var _coins_shown: int = -1
var _count: Tween
## The sheet's way in (it fades in) or out (the pages are seen as they drop away; the menu itself is closed by then).
var _going: Tween
## A page's picture on its way from its card to its tab or back, and the one it will be when it is there.
var _traveller: Control
var _arrival: Control
var _travelling: Tween
var shelf: MenuShelf
## How many titans the portraits were asked for (_prepare_portraits).
var _prepared: int = 0


static func attach(story: StoryScreen) -> PauseMenu:
	var menu := PauseMenu.new()
	menu.name = "PauseMenu"
	menu.screen = story
	story.add_child(menu)
	return menu


static func ensure_actions() -> void:
	if InputMap.has_action(PAUSE_ACTION):
		return
	InputMap.add_action(PAUSE_ACTION)
	var key := InputEventKey.new()
	key.physical_keycode = KEY_ESCAPE
	InputMap.action_add_event(PAUSE_ACTION, key)
	var start := InputEventJoypadButton.new()
	start.button_index = JOY_BUTTON_START
	start.device = -1
	InputMap.action_add_event(PAUSE_ACTION, start)
	for way: Array in [[PAGE_BEFORE, KEY_Q, JOY_BUTTON_LEFT_SHOULDER], [PAGE_AFTER, KEY_E, JOY_BUTTON_RIGHT_SHOULDER]]:
		InputMap.add_action(way[0])
		var letter := InputEventKey.new()
		letter.physical_keycode = way[1]
		InputMap.action_add_event(way[0], letter)
		var shoulder := InputEventJoypadButton.new()
		shoulder.button_index = way[2]
		shoulder.device = -1
		InputMap.action_add_event(way[0], shoulder)
	for action: StringName in QUICK:
		InputMap.add_action(action)
		for button: String in QUICK[action]:
			var press := InputEventJoypadButton.new()
			press.button_index = PadLayout.CODES[button]
			press.device = -1
			InputMap.action_add_event(action, press)
	PadLayout.fit()


func _ready() -> void:
	ensure_actions()
	layer = 30
	process_mode = Node.PROCESS_MODE_ALWAYS
	life = screen.get_node("BattleLife") as BattleLife
	keeper = screen.get_node_or_null("StoryPlace") as StoryPlace
	party = life.party
	_build()
	GameInput.of(self).kind_changed.connect(_on_kind_changed)
	GameInput.of(self).buttons_changed.connect(show_hints)


func _build() -> void:
	shelf = MenuShelf.new()
	shelf.name = "Shelf"
	shelf.process_mode = Node.PROCESS_MODE_ALWAYS  # The other pages' paintings come while the menu is open.
	add_child(shelf)
	button = Button.new()
	button.name = "PauseButton"
	button.text = "Pause"
	button.focus_mode = Control.FOCUS_NONE
	button.custom_minimum_size = Vector2(170.0, float(GameTheme.BUTTON_MIN_HEIGHT))
	button.add_theme_font_size_override("font_size", 30)
	button.position = Vector2(ScreenKit.MARGIN, ScreenKit.MARGIN)
	button.pressed.connect(open)
	button.visible = _by_touch()
	add_child(button)
	backdrop = MenuBackdrop.make()
	add_child(backdrop)
	sheet = Control.new()
	sheet.name = "Sheet"
	sheet.theme = MenuLook.theme()
	sheet.set_anchors_preset(Control.PRESET_FULL_RECT)
	sheet.mouse_filter = Control.MOUSE_FILTER_STOP
	sheet.visible = false
	add_child(sheet)
	frame = PanelContainer.new()
	frame.name = "Frame"
	frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var room := StyleBoxEmpty.new()
	room.content_margin_left = SIDE_MARGIN
	room.content_margin_right = SIDE_MARGIN
	room.content_margin_top = TOP_MARGIN
	room.content_margin_bottom = LOW_MARGIN
	frame.add_theme_stylebox_override("panel", room)
	frame.set_anchors_preset(Control.PRESET_FULL_RECT)
	sheet.add_child(frame)
	var column := VBoxContainer.new()
	column.mouse_filter = Control.MOUSE_FILTER_IGNORE
	column.add_theme_constant_override("separation", 16)
	frame.add_child(column)
	column.add_child(_top_bar())
	holder = Control.new()
	holder.name = "Pages"
	holder.mouse_filter = Control.MOUSE_FILTER_IGNORE
	holder.size_flags_vertical = Control.SIZE_EXPAND_FILL
	column.add_child(holder)
	hints = MenuHints.make()
	column.add_child(hints)


## Back, the page's name, the tabs and the coins.
func _top_bar() -> HBoxContainer:
	var top := HBoxContainer.new()
	top.name = "Top"
	top.mouse_filter = Control.MOUSE_FILTER_IGNORE
	top.custom_minimum_size = Vector2(0.0, BAR_HEIGHT)
	top.add_theme_constant_override("separation", 20)
	back_button = Button.new()
	back_button.name = "Back"
	back_button.custom_minimum_size = Vector2(176.0, 84.0)
	back_button.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	back_button.material = MenuLook.painted(84.0)
	back_button.add_theme_font_size_override("font_size", 32)
	MenuLook.rounded_button(back_button)
	back_button.pressed.connect(step_back)
	top.add_child(back_button)
	title = Label.new()
	title.name = "Title"
	title.theme_type_variation = "HeadingLabel"
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	title.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	title.size_flags_vertical = Control.SIZE_FILL
	title.clip_text = true
	title.resized.connect(_fit_title)
	top.add_child(title)
	camera_button = _photo_button("Camera", 200.0)
	book_button = _photo_button("Photo book", 252.0)
	top.add_child(camera_button)
	top.add_child(book_button)
	camera_button.pressed.connect(open_camera)
	book_button.pressed.connect(_open_page.bind("Photos"))
	tab_bar = HBoxContainer.new()
	tab_bar.name = "Tabs"
	tab_bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tab_bar.add_theme_constant_override("separation", 6)
	top.add_child(tab_bar)
	before_button = MarginContainer.new()
	before_button.name = "Before"
	before_button.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tab_bar.add_child(before_button)
	for id: String in SHOWN_TABS:
		var tab := Button.new()
		tab.name = id
		# The shoulder buttons, Q and E reach them; the highlight stays on the page.
		tab.focus_mode = Control.FOCUS_NONE
		tab.toggle_mode = true
		tab.custom_minimum_size = TAB_SIZE
		tab.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		tab.tooltip_text = _title_of(id)
		tab.add_theme_stylebox_override("normal", MenuLook.plate(0.42, 20))
		tab.add_theme_stylebox_override("hover", MenuLook.plate(0.7, 20))
		for state: String in ["pressed", "hover_pressed"]:
			tab.add_theme_stylebox_override(state, MenuLook.paper("bright"))
		var icon: Control = PauseAlbum.cover() if id == "Album" else MenuIcon.make(PauseHome.PICTURES[id], 60, 0.0)
		icon.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 6)
		tab.add_child(icon)
		tab.pressed.connect(go_to_tab.bind(id) if TABS.has(id) else _open_page.bind(id))
		tab_bar.add_child(tab)
		tabs[id] = tab
	after_button = MarginContainer.new()
	after_button.name = "After"
	after_button.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tab_bar.add_child(after_button)
	var plate := PanelContainer.new()
	plate.name = "Coins"
	plate.mouse_filter = Control.MOUSE_FILTER_IGNORE
	plate.add_theme_stylebox_override("panel", MenuLook.plate(0.5))
	plate.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	top.add_child(plate)
	var row := HBoxContainer.new()
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_theme_constant_override("separation", 10)
	plate.add_child(row)
	coin = MenuIcon.make("coin", 52, 0.0)
	coin.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(coin)
	coins_label = MenuLook.light("Count", "", 36, MenuLook.SUN)
	row.add_child(coins_label)
	return top


func _photo_button(words: String, width: float) -> Button:
	var b := Button.new()
	b.text = words
	b.name = words.replace(" ", "")
	b.custom_minimum_size = Vector2(width, 84.0)
	b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	b.add_theme_font_size_override("font_size", 30)
	return MenuLook.rounded_button(b)


## Keep the walk paused. Back from the camera brings the same cards back.
func open_camera() -> void:
	if finder != null or not is_open():
		return
	if PhotoBook.list_of(party.save).size() >= PhotoBook.MOST:
		_open_page("Photos")
		return
	finder = PhotoCamera.new()
	finder.menu = self
	add_child(finder)


static func _title_of(id: String) -> String:
	for entry: Array in MAIN_PAGES:
		if entry[0] == id:
			return entry[1]
	return id


func _process(_delta: float) -> void:
	if finder != null:
		return
	if _leaving and not GameRouter.of(self).is_busy():
		_leaving = false
		screen.tamer().held = false  # Still here with the router done: the screen did not change.
	button.visible = _by_touch() and not is_open() and life.fight == null and not life.shop.visible
	button.disabled = not is_open() and not can_open()
	if party.fighters.size() != _prepared and life.fight == null:
		_prepare_portraits()


## The Pause button is for fingers: it stands there from the start on a touch screen, comes with
## the first touch otherwise (as the on-screen stick does), and goes at the next button, stick, key or mouse move.
## Those players have Start and Escape.
func _by_touch() -> bool:
	return GameInput.of(self).last_kind == GameInput.TOUCH


func is_open() -> bool:
	return not stack.is_empty()


## The pictures of every titan the player has (the team's first) are taken while the world plays, and the menu's
## models are read, so it opens at once and whole.
func _prepare_portraits() -> void:
	_prepared = party.fighters.size()
	var team: Array[GameTitans.Titan] = []
	for f: Fighter in party.fighters:
		team.append(f.species)
	MenuPortrait.prepare(self, team.slice(0, 3), true)
	MenuPortrait.prepare(self, team)
	shelf.keep(_files())


## The models and paintings its pages show: the pages' pictures, the items, the badges, the titan in front. While the
## menu is open also the paintings of the Team and Map pages (big ones, so only then), so turning to them never waits.
func _files(with_pages: bool = is_open()) -> Array[String]:
	var files: Array[String] = []
	var icons: Array = PauseHome.PICTURES.values() + GameItems.ORDER + [MenuStage.KNOLL] + GameGyms.ORDER.map(PauseBag.badge_model)
	for id: String in icons:
		files.append(MenuIcon.path_for(id))
	for painting: String in MenuScene.NAMES.values():
		files.append(MenuScene.PAINTING % painting)
	if not party.fighters.is_empty() and TitanModel.has_model(party.fighters[0].species.id):
		files.append(TitanModel.path_for(party.fighters[0].species.id))
	if with_pages:
		var travel: PlaceTravel = screen.get_node_or_null("PlaceTravel") as PlaceTravel
		files.append_array(TeamLook.files(party.fighters))
		files.append_array(MapLook.files(GamePlaces.on_map(travel.area) if travel != null else GamePlaces.HEARTHFIELD))
	return files


## The world's own buttons, which the menu covers.
func _world_buttons() -> Array[CanvasItem]:
	return [button, life.purse]


## True when the menu may open now: not in a fight, a counter or a talk, not walking through a door.
func can_open() -> bool:
	if _leaving or is_open() or life.fight != null or life.panel.visible or life.shop.visible:
		return false
	var doors: BuildingDoors = screen.get_node("Doors") as BuildingDoors
	if doors.trip != BuildingDoors.Trip.OUTSIDE and doors.trip != BuildingDoors.Trip.INSIDE:
		return false
	return not screen.tamer().held and not GameRouter.of(self).is_busy()


func open() -> void:
	if not can_open():
		return
	saved = (keeper == null or keeper.keep() == OK) and not party.save.read_only
	_gone()
	get_tree().paused = true
	backdrop.cover(_world_buttons())
	sheet.visible = true
	sheet.mouse_filter = Control.MOUSE_FILTER_STOP
	sheet.mouse_behavior_recursive = Control.MOUSE_BEHAVIOR_INHERITED
	# The world goes soft first; then the cards come, solid, never see-through over the bright world.
	sheet.modulate.a = 0.0
	_going = create_tween()
	_going.tween_interval(COVERED)
	_going.tween_callback(func() -> void: sheet.modulate.a = 1.0)
	_coins_shown = -1
	MenuLook.sound(self, "open")
	push(PauseHome.make(self), "Paused")
	shelf.keep(_files())
	opened.emit()


## Opens it straight at a page (TABS), for a button of its own: Back then goes on playing.
func open_at(id: String) -> void:
	open()
	if is_open():
		current = id  # No card's picture flies to its tab: the first page is never seen.
		go_to_tab(id)
		_straight = true


## Closes every page and lets the world move again. The page is seen a moment longer, dropping away, but
## takes no more touches or keys.
func close() -> void:
	if not is_open():
		return
	if finder != null:
		finder.finish()
	stack.clear()
	_focus_before.clear()
	_straight = false
	current = ""
	sheet.mouse_filter = Control.MOUSE_FILTER_IGNORE
	sheet.mouse_behavior_recursive = Control.MOUSE_BEHAVIOR_DISABLED
	get_viewport().gui_release_focus()
	_lose_focus.call_deferred()  # A page just opened may still be about to take it.
	sheet.pivot_offset = sheet.size * Vector2(0.5, 1.0)
	_going.kill()
	_going = create_tween().set_parallel()
	# It drops out of the picture whole: paper, never see-through.
	_going.tween_property(sheet, "scale", Vector2.ONE * 0.9, MenuLook.CLOSE_TIME * 0.6).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	_going.tween_property(sheet, "position:y", sheet.size.y * 1.12, MenuLook.CLOSE_TIME).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_IN)
	_going.chain().tween_callback(_gone)
	backdrop.uncover()
	get_tree().paused = false
	MenuLook.sound(self, "close")
	shelf.keep(_files())
	closed.emit()


func _lose_focus() -> void:
	var on: Control = get_viewport().gui_get_focus_owner() if is_inside_tree() else null
	if not is_open() and on != null and sheet.is_ancestor_of(on):
		on.release_focus()


## The pages that dropped away are gone, and the sheet is back in its place for the next time.
func _gone() -> void:
	if _going != null:
		_going.kill()
		_going = null
	if is_open():
		return
	_end_travel()
	for page: Node in holder.get_children():
		holder.remove_child(page)
		page.queue_free()
	sheet.visible = false
	sheet.scale = Vector2.ONE
	sheet.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)


func _exit_tree() -> void:
	# Leaving Story Mode with the menu open must never leave the next screen paused, or its big paintings in memory.
	if is_open():
		get_tree().paused = false
		shelf.keep(_files(false))


## Opens `page` over the one showing. `page_title` goes on top. `from`: the side it slides in from
## (1 right, -1 left).
func push(page: Control, page_title: String, from: float = 1.0) -> void:
	var focused: Control = get_viewport().gui_get_focus_owner()
	if not stack.is_empty():
		stack[-1].visible = false
		_focus_before.append(focused)
	page.set_meta("title", page_title)
	holder.add_child(page)
	page.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	stack.append(page)
	_show_top()
	_slide_in(page, from)
	if GameInput.of(self).wants_highlight():
		highlight()


## A page arrives: it slides into its place and a little past it, whole from the start. Its sides move, not its position:
## setting that would freeze the size it has before its words are wrapped, far too tall.
func _slide_in(page: Control, from: float) -> void:
	var slide: Callable = func(x: float) -> void:
		page.offset_left = x
		page.offset_right = x
	slide.call(SLIDE * from)
	var tween: Tween = page.create_tween()
	tween.tween_method(slide, SLIDE * from, 0.0, MenuLook.ARRIVE_TIME).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


## The picture on a page's card flies to that page's tab as the page opens, and back to the card (to_tab false).
func _travel(id: String, to_tab: bool) -> void:
	_end_travel()
	var card := main_button(id) as MenuTile
	if card == null or not TABS.has(id):
		return
	var small: Control = tabs[id].get_node("Icon") as Control
	var big: Control = card.pinned if card.pinned != null else card.model
	if id == "Album":
		big = card.window.get_node("Icon") as Control
	if big == null:
		return
	_arrival = small if to_tab else big
	_arrival.self_modulate.a = 0.28  # Its pale outline keeps the place.
	var flyer: Control
	if id == "Album":
		flyer = PauseAlbum.cover()
	else:
		var picture := TextureRect.new()
		picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		picture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		picture.texture = (big as MenuIcon).texture
		picture.material = MenuIcon.picture_look(0.0)
		flyer = picture
	flyer.name = "Traveller"
	flyer.mouse_filter = Control.MOUSE_FILTER_IGNORE
	flyer.z_index = 9
	sheet.add_child(flyer)
	_traveller = flyer
	var ride: Callable = func(t: float) -> void:
		var on_card: Rect2 = big.get_global_rect()
		var on_tab: Rect2 = small.get_global_rect()
		flyer.global_position = on_card.position.lerp(on_tab.position, t) + Vector2(0.0, 60.0 * sin(PI * t))
		flyer.size = on_card.size.lerp(on_tab.size, t)
	ride.call(0.0 if to_tab else 1.0)
	_travelling = flyer.create_tween()
	var tween: Tween = _travelling
	tween.tween_method(ride, 0.0 if to_tab else 1.0, 1.0 if to_tab else 0.0, TRAVEL_TIME).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	tween.tween_callback(_end_travel)


func _end_travel() -> void:
	if _traveller == null:
		return
	_travelling.kill()
	_traveller.queue_free()
	_traveller = null
	if is_instance_valid(_arrival):
		_arrival.self_modulate.a = 1.0
		if is_open() and _arrival is MenuIcon:
			(_arrival as MenuIcon).pop(1.25)
	_arrival = null


## One level back: a page's own step first (its cancel_step() returns true), then the page, then the
## menu itself from the first page.
func step_back() -> void:
	if stack.is_empty():
		return
	var top: Control = stack[-1]
	if top.has_method("cancel_step") and top.call("cancel_step"):
		return
	if stack.size() == 1 or (_straight and stack.size() == 2):
		close()
		return
	_drop_top()
	var came_from: String = current
	if stack.size() == 1:
		current = ""
	var focused: Control = _focus_before.pop_back() if not _focus_before.is_empty() else null
	stack[-1].visible = true
	_show_top()
	_slide_in(stack[-1], -1.0)
	if stack.size() == 1:
		_end_travel()
		_travel(came_from, false)
	if stack[-1].has_method("refresh"):
		stack[-1].call("refresh")
	if GameInput.of(self).wants_highlight():
		if focused != null and is_instance_valid(focused) and focused.is_visible_in_tree():
			ScreenKit.focus_soon(focused)
		else:
			highlight()


## Straight to another page of the menu (its tab, the shoulder buttons, Q and E). Back then goes to the
## first page, with the highlight on that page's card.
func go_to_tab(id: String) -> void:
	if stack.is_empty() or not TABS.has(id):
		return
	if id == current and stack.size() == 2:
		_mark_tab()  # A press on the open page's tab changes nothing.
		return
	var from: float = 1.0 if TABS.find(id) >= TABS.find(current) else -1.0
	_end_travel()
	while stack.size() > 1:
		_drop_top()
	_focus_before.clear()
	MenuLook.sound(self, "page")
	_open_page(id, from)
	_focus_before[0] = main_button(id)


func _turn_page(step: int) -> void:
	var at: int = TABS.find(current)
	if at >= 0:
		go_to_tab(TABS[wrapi(at + step, 0, TABS.size())])
	elif stack[-1] is PausePhotos:
		go_to_tab(TABS[0] if step > 0 else TABS[-1])


func _drop_top() -> void:
	var top: Control = stack.pop_back()
	holder.remove_child(top)
	top.queue_free()


func _show_top() -> void:
	title.text = str(stack[-1].get_meta("title", ""))
	_fit_title()
	back_button.text = "Close" if stack.size() == 1 else "Back"
	_mark_tab()
	show_hints()
	refresh_purse()


## A long page name (Wake-Up Berry beside the tabs) is a little smaller.
func _fit_title() -> void:
	MenuLook.fit(title, MenuLook.TITLE)


func _mark_tab() -> void:
	tab_bar.visible = stack.size() > 1
	camera_button.visible = not tab_bar.visible
	book_button.visible = not tab_bar.visible
	for id: String in tabs:
		tabs[id].set_pressed_no_signal(id == current)


## The bottom line: the page's own acts() and tip(); and beside the tabs the buttons that turn the page.
func show_hints() -> void:
	if stack.is_empty() or not is_inside_tree():
		return
	var top: Control = stack[-1]
	var acts: Array = (top.call("acts") if top.has_method("acts") else DEFAULT_ACTS).duplicate()
	var kind: String = GameInput.of(self).last_kind
	if kind == GameInput.CONTROLLER and not _typing() and not top is PauseControls:
		acts.append(["buttons", "Buttons"])
	for way: Array in [[before_button, "before"], [after_button, "after"]]:
		var holds: MarginContainer = way[0]
		for old: Node in holds.get_children():
			holds.remove_child(old)
			old.queue_free()
		var glyph: Control = MenuHints.glyph_for(kind, way[1]) if not _typing() else null
		if glyph != null:
			holds.add_child(glyph)
	var tip: String = str(top.call("tip")) if top.has_method("tip") else ""
	hints.show_for(kind, acts, tip)


func refresh_purse() -> void:
	if _coins_shown == party.coins:
		return
	var from: int = _coins_shown
	_coins_shown = party.coins
	if _count != null:
		_count.kill()
	if from < 0:
		coins_label.text = str(party.coins)
		return
	coin.pop()
	_count = create_tween()
	_count.tween_method(func(now: float) -> void: coins_label.text = str(roundi(now)), float(from), float(party.coins), 0.6)


## What to do next: the story's line once it has begun for this save, else the badges' (as the map says).
func goal() -> String:
	if not party.has_flag(PauseMap.STORY_BEGUN):
		return GamePlaces.goal(party.badges)
	var area: String = str(keeper.here().get("area", GamePlaces.HEARTHFIELD)) if keeper != null else GamePlaces.HEARTHFIELD
	var secret: String = StoryBook.shared().quests.goal(party.quests)
	return secret if not secret.is_empty() else StoryBook.shared().goal(func(condition: String) -> bool: return StoryBook.holds(condition, party, area))


## Gives the top page's first button the highlight.
func highlight() -> void:
	if stack.is_empty():
		return
	var top: Control = stack[-1]
	var first: Control = back_button
	if top.has_method("first_focus"):
		first = top.call("first_focus") as Control
	elif top.has_meta("first"):
		first = top.get_meta("first") as Control
	ScreenKit.focus_soon(first if first != null else back_button)


func _on_kind_changed(_kind: String) -> void:
	if not is_open() or finder != null:
		return
	show_hints()
	if GameInput.of(self).wants_highlight() and get_viewport().gui_get_focus_owner() == null:
		highlight()


## True while the signpost's travel panel is up (it takes Escape and Start to close itself).
func _travel_panel_open() -> bool:
	var travel: PlaceTravel = screen.get_node_or_null("PlaceTravel") as PlaceTravel
	return travel != null and travel.panel.visible


func _unhandled_input(event: InputEvent) -> void:
	if finder != null:
		return
	if not is_open():
		# A fight, a talk panel, the shop's counter (BattleLife) or the travel panel (PlaceTravel) takes
		# Escape for itself. Anywhere else in Story Mode Escape is the pause key: when the menu cannot
		# open just now (a door's fade, a wild titan stopping the tamer) it does nothing rather than
		# leave Story Mode.
		if event.is_action_pressed(PAUSE_ACTION) and not event.is_echo() and life.fight == null \
				and not life.panel.visible and not life.shop.visible and not _travel_panel_open():
			get_viewport().set_input_as_handled()
			open()
		return
	if _is_backspace(event) and _typing():
		return  # Backspace deletes in the name field; Escape and B still step back.
	if event.is_action_pressed("ui_cancel") and not event.is_echo():
		get_viewport().set_input_as_handled()
		step_back()
	elif event.is_action_pressed(PAUSE_ACTION) and not event.is_echo():
		get_viewport().set_input_as_handled()
		close()
	elif not _typing() and not event.is_echo() and stack.size() > 1 \
			and (event.is_action_pressed(PAGE_BEFORE) or event.is_action_pressed(PAGE_AFTER)):
		get_viewport().set_input_as_handled()
		_turn_page(-1 if event.is_action_pressed(PAGE_BEFORE) else 1)
	elif not _typing() and event is InputEventJoypadButton:
		for action: StringName in QUICK:
			if event.is_action_pressed(action):
				get_viewport().set_input_as_handled()
				_quick(action)
				return


func _quick(action: StringName) -> void:
	match action:
		&"menu_map":
			if current == "Map" and _straight:
				close()
			elif current == "Map":
				step_back()
			else:
				go_to_tab("Map")
		&"menu_dex":
			leave_for("dex")
		&"menu_buttons":
			if not stack[-1] is PauseControls:
				push(PauseControls.make(self), "Controls")
		&"menu_first":
			highlight()
		&"menu_find_me":
			if stack[-1] is PauseMap:
				(stack[-1] as PauseMap)._find_me()


static func _is_backspace(event: InputEvent) -> bool:
	return event is InputEventKey and (event as InputEventKey).physical_keycode == KEY_BACKSPACE


## True when the open page has a text field (the name page).
func _typing() -> bool:
	return not stack.is_empty() and not stack[-1].find_children("*", "LineEdit", true, false).is_empty()


## Writes the party; false (and the page says so) when the save could not be written.
func persist() -> bool:
	var ok: bool = party.persist() == OK
	saved = ok
	_prepared = -1  # Others may stand in front now.
	refresh_purse()
	return ok


## Uses an item on fighter `index` and writes it; returns what happened in words. When the save cannot
## be written the item and the titan's health go back as they were.
func use_item(item: String, index: int) -> String:
	item_used = false
	_to_cheer.clear()
	var problem: String = party.item_problem(item, index)
	if not problem.is_empty():
		return problem
	# Held by itself: writing may read the save again, and another copy of the game may have changed the team.
	var fighter: Fighter = party.fighters[index]
	var hurt_before: int = fighter.hurt
	var said: String = party.use_item(item, index)
	if persist():
		item_used = true
		_to_cheer = [item, fighter.species.id]
		return said
	fighter.hurt = hurt_before
	party.add_item(item, 1)
	refresh_purse()
	return "This could not be saved."


## The sound of the item last used, when it has reached its titan (a worn-out one that wakes says hello).
func cheer() -> void:
	if _to_cheer.is_empty():
		return
	var wake: bool = GameItems.effect(_to_cheer[0]) == "wake"
	MenuLook.sound(self, "wake" if wake else "heal")
	if wake:
		GameAudio.of(self).cry(_to_cheer[1])
	_to_cheer.clear()


func main_button(id: String) -> Button:
	return (stack[0] as PauseHome).tiles.get(id) as Button if not stack.is_empty() else null


func _open_page(id: String, from: float = 1.0) -> void:
	var from_card: bool = current.is_empty()
	if TABS.has(id):
		current = id
	match id:
		"Team":
			push(PauseTeam.make(self), "Team", from)
		"Bag":
			push(PauseBag.make(self), "Bag", from)
		"Map":
			push(PauseMap.make(self), "Map", from)
		"Binder":
			push(CardBinder.make(GameSave.of(self), GameTitans.of(self), back_button), "Card binder", from)
		"Album":
			push(PauseAlbum.make(self), "Album", from)
		"Photos":
			push(PausePhotos.make(self), "Photo book", from)
		"Settings":
			push(PauseSettings.make(self), "Settings", from)
		"Quests":
			push(PauseQuests.make(self), "Secret quests", from)
		"Dex":
			leave_for("dex")
		"MainMenu":
			leave_for(GameRouter.MENU)
	if from_card and is_open():
		_travel(id, true)


## Leaves Story Mode for another screen (the Titan-dex, whose Back comes back here, or the main menu):
## where the tamer stands is kept first.
func leave_for(section: String) -> void:
	if keeper != null:
		keeper.keep()
	close()
	screen.tamer().held = true
	_leaving = true
	# Not awaited: this node is freed with Story Mode when the screen changes. If the router does not
	# change it, _process gives the tamer back.
	GameRouter.of(self).go(section)
