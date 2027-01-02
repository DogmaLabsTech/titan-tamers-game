class_name DexDetail
extends Control
## The page of one titan in the Titan-dex, over the grid: the place to learn about it. On the left it stands as a hologram on
## Glim's lamp plate, turning (DexModelView); on the right one tab at a time says what it is like, how strong it is, where it
## lives on the map and what it grows into (DexFacts); along the foot Glim, the guide, tells it aloud (DexGuide, DexTalk).
## A titan not caught yet shows only its shape, "???" and one page with a clue where to look (DexClue). Tapping a titan in
## the evolution line shows that one instead; Before and After (the shoulder buttons, Q and E) go to the next titan.
## The screen (scripts/dex/dex.gd) opens it with show_titan() and closes it with close(). Its nodes: scripts/dex/dex_page_parts.gd.
##
## From any other screen, over it, for one titan the player owns (two of a kind are two fighters, each with its name and level):
##   var page: DexDetail = DexDetail.open_over(self, fighter)            # or open_over(self, fighter, all_my_fighters)
##   page.team_slot.add_child(my_button)                                 # the spot for "onto the team"; then page.relink()
##   page.page_turned.connect(func(_id: String) -> void: ...)            # page.fighter is another one now (null: none of theirs)
##   page.closed.connect(...)                                            # B, Escape or Back: the page is gone, the screen as it was

signal closed
## Another titan was shown by turning the page.
signal page_turned(id: String)
## Any titan is shown, however it was opened (the screen fills team_slot for it).
signal shown(id: String)

const DRAWN_BY: String = "Began as a drawing"
const LOCKED_TEXT: String = "Not caught yet! Can you find it?"
const ONE_OF_A_KIND: String = "One of a kind! It does not evolve."
const UNKNOWN: String = "???"
const WIDE_SCREEN: float = 1600.0
## What Glim says of a titan not caught yet, before the clue.
const WHO: String = "Who is this? "
const TABS: Dictionary[String, String] = {"about": "About", "power": "Power", "home": "Home", "grows": "Grows"}
## Seconds from the page's opening until Glim starts: the hologram is built first.
const TALK_AFTER: float = 0.75
const NAME_FONT: int = 54
## The shimmer of a hologram being drawn.
const SHIMMER: String = "res://assets/dex/guide/light.ogg"
## The colour a titan not caught yet is drawn in: only its outline shows. (The grid's too: DexCard.)
const SILHOUETTE: Color = Color(0.03, 0.05, 0.13)

## Which one of the player's own it is (null in the Titan-dex, which is about the kind).
var fighter: Fighter = null
## Only in the book. A page over another screen is about one fighter.
var journal: DexJournal
## A row over the hologram for a button about `fighter`; it shows only while there is one.
@onready var team_slot: HBoxContainer = $Panel/Stage/TeamSlot
## The titan showing now (empty while closed), and the tab it is at (one of TABS).
var titan_id: String = ""
var tab: String = "about"
var _caught: Dictionary[String, bool] = {}
var _maxes: Dictionary[String, int] = {}
var _pages: Dictionary[String, DexFacts] = {}
var _tab_buttons: Dictionary[String, Button] = {}
var _stage_look: ShaderMaterial
var _light: Tween
var _shimmer: AudioStreamPlayer
## The kinds the book is showing (empty for All). Each keeps its number in the whole book.
var matches: Array[GameTitans.Titan] = []
## The fighters Before and After go through over another screen.
var _among: Array[Fighter] = []
## Which of them is shown, or was before a look at another kind (in its line, under Grows): Before and After go on from there.
var _at: int = 0
## Over another screen (open_over): it closes itself, and gives the highlight back to `_highlighted`.
var _over: bool = false
var _highlighted: Control
var _hints: MenuHints
## Glim says who it is the first time a page opens, once a game (each of the player's own has a page made anew: open_over).
static var _met: bool = false


## Glim says who it is again (another player's game: PlayerPicker).
static func forget_meeting() -> void:
	_met = false


@onready var _close: Button = $CloseButton
@onready var _before: Button = $Pager/Before
@onready var _after: Button = $Pager/After
@onready var _where: Label = $Pager/WherePlate/Where
@onready var _name: Label = $Head/Name
@onready var _number: Label = $Head/NumberPlate/Number
@onready var _stage: ColorRect = $Panel/Stage/Look
@onready var _shape: TextureRect = $Panel/Stage/CardFrame/Card
@onready var _model: DexModelView = $Panel/Stage/CardFrame/Model
@onready var _hello: Button = $Panel/Stage/Hello
@onready var _tabs: HBoxContainer = $Panel/Info/Tabs
@onready var _holder: Control = $Panel/Info/Sheet/Pages
@onready var _guide: DexGuide = $Guide


func _ready() -> void:
	PauseMenu.ensure_actions()
	DexLook.wear($Dim as Control, DexLook.cover_look())
	_stage_look = DexLook.stage_look()
	_stage_look.set_shader_parameter(&"plate", DexModelView.FEET)
	DexLook.wear(_stage, _stage_look)
	_model.stage = _stage_look
	for id: String in TABS:
		var b: Button = _tabs.get_node(id.capitalize()) as Button
		_tab_buttons[id] = b
		b.pressed.connect(open_tab.bind(id))
	for id: String in TABS.keys() + ["unknown"]:
		var page: DexFacts = DexFacts.make(id.capitalize())
		_holder.add_child(page)
		_pages[id] = page
	_add_arrow(_before, true)
	_add_arrow(_after, false)
	for b: Button in [_close, _hello]:
		MenuLook.rounded_button(b)
	_hello.add_theme_stylebox_override("focus", DexLook.dark_ring())
	_close.pressed.connect(close)
	_before.pressed.connect(turn_page.bind(-1))
	_after.pressed.connect(turn_page.bind(1))
	_hello.pressed.connect(_model.hello)
	_name.resized.connect(func() -> void: MenuLook.fit(_name, NAME_FONT))
	_shimmer = AudioStreamPlayer.new()
	_shimmer.name = "Shimmer"
	_shimmer.bus = GameAudio.SFX_BUS
	_shimmer.stream = load(SHIMMER) as AudioStream
	_shimmer.volume_db = -4.0
	add_child(_shimmer)
	_link()
	# A tap on the cover around the page closes it too.
	($Dim as Control).gui_input.connect(_on_dim_input)


## Opens the page of one of the player's titans over the screen `on` is part of, and gives it back when it closes: nothing
## under it moves. among: the ones Before and After go through (none: only this one).
static func open_over(on: CanvasItem, which: Fighter, among: Array[Fighter] = []) -> DexDetail:
	var page: DexDetail = DexPageParts.make() as DexDetail
	page.name = "TitanPage"
	page.theme = MenuLook.theme()
	page._over = true
	page._highlighted = on.get_viewport().gui_get_focus_owner()
	page._among = among
	# On a layer of its own, over whatever the screen draws.
	var layer := CanvasLayer.new()
	layer.name = "TitanPageLayer"
	layer.layer = 60
	on.add_child(layer)
	layer.add_child(page)
	page.setup(DexBook.caught_ids(GameSave.of(on)), DexBook.stat_maxes(GameTitans.of(on)))
	page._hints = MenuHints.make()
	page._hints.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	page._hints.offset_top = -56.0
	page._hints.offset_bottom = -10.0
	page.add_child(page._hints)
	GameInput.of(on).kind_changed.connect(page._on_kind_changed)
	page.show_fighter(which)
	page._on_kind_changed(GameInput.of(on).last_kind)
	return page


## The page of this very titan, with its own name and level.
func show_fighter(which: Fighter) -> void:
	fighter = which
	show_titan(which.species)


func _on_kind_changed(kind: String) -> void:
	var acts: Array = [["pick", "Pick"], ["back", "Close"]]
	if _among.size() > 1:
		acts.append_array([["before", "Before"], ["after", "Next"]])
	_hints.show_for(kind, acts, "Tap a tab to learn more.")
	if GameInput.of(self).wants_highlight():
		var on: Control = get_viewport().gui_get_focus_owner()
		if on == null or not is_ancestor_of(on):
			ScreenKit.focus_soon(first_wanted())


func _add_arrow(b: Button, back: bool) -> void:
	var icon: TextureRect = HudArt.icon_view("next", 40.0)
	icon.self_modulate = MenuLook.INK
	icon.flip_h = back
	icon.set_anchors_and_offsets_preset(Control.PRESET_CENTER, Control.PRESET_MODE_KEEP_SIZE)
	icon.offset_top -= 4.0
	icon.offset_bottom -= 4.0
	b.add_child(icon)


## Which species the player caught, and each stat's highest value (for the pips).
func setup(caught: Dictionary[String, bool], maxes: Dictionary[String, int]) -> void:
	_caught = caught
	_maxes = maxes


## Shows one titan: all of it when caught, else only "???" and a clue. It starts at About, and Glim starts talking.
func show_titan(t: GameTitans.Titan) -> void:
	var before: int = _place_of(titan_id)
	var now: int = _place_of(t.id)
	titan_id = t.id
	if before != now:
		MenuLook.sound(self, "page")
	if fighter != null and fighter.id != t.id:
		fighter = null
	_show_number(t, now)
	team_slot.visible = fighter != null
	visible = true
	if _caught.has(t.id):
		_fill_caught(t)
	else:
		_fill_locked(t)
	if journal != null:
		_pages["grows" if _caught.has(t.id) else "unknown"].add_journal(journal.lines(t.id))
	_light_up()
	shown.emit(t.id)
	_link()
	_keep_highlight()
	_model.load_ahead(_neighbours(now))


## "No. 1" for a kind; for one of the player's own its level, with its kind when it has a name of its own. And how far on.
func _show_number(t: GameTitans.Titan, place: int) -> void:
	_number.text = "No. %d" % (place + 1) if t.fused_from.is_empty() else "Fusion"
	if fighter != null:
		_number.text = "Lv %d" % fighter.level if fighter.nickname.is_empty() else "%s, Lv %d" % [t.name, fighter.level]
	var at: int = place
	var all: int = GameTitans.of(self).all_with(_caught).size()
	if _over:
		if _among.has(fighter):
			_at = _among.find(fighter)
		at = _at
		all = _among.size()
	elif not matches.is_empty():
		if matches.has(t):
			_at = matches.find(t)
		at = _at
		all = matches.size()
	$Pager.visible = all > 1
	_where.text = "%d / %d" % [at + 1, all]


## The lamp goes on.
func _light_up() -> void:
	if _light != null:
		_light.kill()
	_stage_look.set_shader_parameter(&"lit", 0.0)
	_shimmer.play()
	_light = create_tween()
	_light.tween_method(func(to: float) -> void: _stage_look.set_shader_parameter(&"lit", to), 0.0, 1.0, 0.5).set_trans(Tween.TRANS_SINE)


func _fill_caught(t: GameTitans.Titan) -> void:
	_stage_look.set_shader_parameter(&"own", DexLook.colour_of(t.type))
	_set_name(t.name if fighter == null else fighter.title())
	_model.show_type(t.type)
	# A titan with no model shows its card in the light instead.
	_shape.visible = not _model.show_titan(t.look_id())
	_shape.texture = load(t.cutout) as Texture2D if _shape.visible else null
	_shape.material = null
	_shape.self_modulate = Color.WHITE
	_hello.visible = not _shape.visible
	_tabs.visible = true
	(_pages["about"]).fill_about(t)
	(_pages["power"]).fill_power(t, _maxes)
	(_pages["home"]).fill_home(t, _caught)
	(_pages["grows"]).fill_grows(t, _caught, _on_stage_pressed)
	(_pages["unknown"]).clear()
	open_tab("about", TALK_AFTER)


func _fill_locked(t: GameTitans.Titan) -> void:
	_stage_look.set_shader_parameter(&"own", DexLook.PENCIL)
	_set_name(UNKNOWN)
	_shape.texture = DexLook.outline_of(t)
	_shape.self_modulate = SILHOUETTE
	_shape.material = DexLook.holo_shape_look()
	_shape.visible = true
	_hello.visible = false
	_model.clear()
	_stage_look.set_shader_parameter(&"wide", 0.31)
	_tabs.visible = false
	for id: String in TABS:
		(_pages[id]).clear()
	var clue: DexClue = DexClue.of(self, t, _caught)
	(_pages["unknown"]).fill_unknown(t, clue, _caught, _on_stage_pressed)
	_turn_to("unknown")
	_guide.say([DexTalk.unspoken(WHO + clue.words)] as Array[DexTalk.Line], TALK_AFTER)


func _set_name(to: String) -> void:
	_name.text = to
	MenuLook.fit(_name, NAME_FONT)


## Turns to a tab (one of TABS), and Glim tells about it, `after` seconds from now.
func open_tab(id: String, after: float = 0.1) -> void:
	if not visible or is_locked():
		return
	tab = id
	_turn_to(id)
	for one: String in _tab_buttons:
		DexPageParts.dress_tab(_tab_buttons[one], one == id)
	var says: Array[DexTalk.Line] = []
	if not _met:
		_met = true
		says.append_array(DexTalk.hello())
	says.append_array(DexTalk.lines(self, GameTitans.of(self).get_titan(titan_id), id, _caught))
	_guide.say(says, after)
	_link()


func _turn_to(id: String) -> void:
	for one: String in _pages:
		(_pages[one]).visible = one == id


## The page changed under a controller's highlight and took its button away: it goes to the shown titan in the line, else
## to first_wanted(). (Opened from the grid, the highlight is still on the card: the screen moves it.)
func _keep_highlight() -> void:
	var on: Control = get_viewport().gui_get_focus_owner()
	if not GameInput.of(self).wants_highlight() or (on != null and on.is_visible_in_tree()):
		return
	for stage: Button in evolution_buttons():
		if (stage as DexCard).chosen:
			ScreenKit.focus_soon(stage)
			return
	ScreenKit.focus_soon(first_wanted())


## The caught titans on the pages before and after this one.
func _neighbours(place: int) -> PackedStringArray:
	var all: Array[GameTitans.Titan] = GameTitans.of(self).all_with(_caught)
	if not matches.is_empty():
		all = matches
		place = _at
	var found: PackedStringArray = []
	for way: int in [1, -1]:
		var id: String = all[posmod(place + way, all.size())].id
		if _caught.has(id):
			found.append(id)
	return found


## Where a titan is in the book (-1: nowhere).
func _place_of(id: String) -> int:
	var all: Array[GameTitans.Titan] = GameTitans.of(self).all_with(_caught)
	for i: int in all.size():
		if all[i].id == id:
			return i
	return -1


## On to the next titan (1) or back to the one before (-1), round from the last to the first.
func turn_page(way: int) -> void:
	if _over:
		if visible and _among.size() > 1:
			show_fighter(_among[posmod(_at + way, _among.size())])
			page_turned.emit(titan_id)
		return
	var all: Array[GameTitans.Titan] = matches if not matches.is_empty() else GameTitans.of(self).all_with(_caught)
	if not visible or all.size() < 2:
		return
	var next: int = posmod((_at if not matches.is_empty() else _place_of(titan_id)) + way, all.size())
	show_titan(all[next])
	page_turned.emit(titan_id)


func _unhandled_input(event: InputEvent) -> void:
	if not visible or event.is_echo():
		return
	if _over and event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		close()
		return
	for way: int in [-1, 1]:
		if event.is_action_pressed(PauseMenu.PAGE_BEFORE if way < 0 else PauseMenu.PAGE_AFTER):
			get_viewport().set_input_as_handled()
			turn_page(way)
			return


## Hides the page and tells the screen.
func close() -> void:
	if not visible:
		return
	visible = false
	titan_id = ""
	_guide.hush()
	_shimmer.stop()
	_model.clear()
	_model.load_ahead([])
	closed.emit()
	if _over:
		if _highlighted != null and is_instance_valid(_highlighted) and GameInput.of(self).wants_highlight():
			ScreenKit.focus_soon(_highlighted)
		get_parent().queue_free()


## True when the open titan is one the player has not caught.
func is_locked() -> bool:
	return visible and not _caught.has(titan_id)


## The hologram (shown for caught titans that have a model).
func model_view() -> DexModelView:
	return _model


## Glim and what it says.
func guide() -> DexGuide:
	return _guide


## The button that closes the page.
func first_button() -> Button:
	return _close


## The button a controller highlights when the page opens: what a child wants first, not the way out.
func first_wanted() -> Button:
	return _hello if _hello.visible else _guide.button


func tab_button(id: String) -> Button:
	return _tab_buttons[id]


## The buttons of the evolution line that shows, first stage first (none on the other tabs).
func evolution_buttons() -> Array[Button]:
	var found: Array[Button] = []
	for id: String in ["grows", "unknown"]:
		var line: Node = (_pages[id]).get_node_or_null("Evolution")
		if line != null and (_pages[id]).visible:
			for child: Node in line.get_children():
				if child is Button and not child.is_queued_for_deletion():
					found.append(child as Button)
	return found


## The d-pad's and Tab's ways round the page, so the highlight never leaves it for the grid under it. From top to bottom:
## Back, Before and After; "Say hi!" on the left and the tabs on the right; the evolution line; Glim's button.
func _link() -> void:
	# (The one in the slot, when somebody put one there.)
	var team: Button = null
	for one: Node in team_slot.get_children():
		if team == null and one is Button and team_slot.visible and (one as Button).visible:
			team = one as Button
	var stages: Array[Button] = evolution_buttons()
	var hello: Button = _hello if _hello.visible else null
	var talk: Button = _guide.button
	var tabs: Array[Button] = []
	if _tabs.visible:
		for id: String in TABS:
			tabs.append(_tab_buttons[id])
	var chosen: Button = _tab_buttons[tab] if not tabs.is_empty() else null
	var line: Button = stages[0] if not stages.is_empty() else null
	# (First of these that is there.)
	var first: Callable = func(ways: Array) -> Button:
		for b: Button in ways:
			if b != null:
				return b
		return null
	_ways(_close, null, _before if $Pager.visible else null, null, first.call([team, hello, chosen, line, talk]))
	_ways(_before, _close, _after, null, first.call([chosen, line, talk]))
	_ways(_after, _before, null, null, first.call([chosen, line, talk]))
	if hello != null:
		_ways(hello, null, first.call([line, chosen]), first.call([team, _close]), talk)
	if team != null:
		_ways(team, null, first.call([chosen, line]), _close, first.call([hello, talk]))
	for i: int in tabs.size():
		_ways(tabs[i], tabs[i - 1] if i > 0 else hello, tabs[i + 1] if i + 1 < tabs.size() else null, _close if i < 2 or not $Pager.visible else _before, first.call([line, talk]))
	for i: int in stages.size():
		_ways(stages[i], stages[i - 1] if i > 0 else hello, stages[i + 1] if i + 1 < stages.size() else null, first.call([chosen, _close]), talk)
	_ways(talk, first.call([hello, _close]), null, first.call([line, chosen, _close]), null)
	var ring: Array[Button] = [_close]
	if $Pager.visible:
		ring.append_array([_before, _after] as Array[Button])
	if team != null:
		ring.append(team)
	if hello != null:
		ring.append(hello)
	ring.append_array(tabs)
	ring.append_array(stages)
	ring.append(talk)
	for i: int in ring.size():
		ring[i].focus_next = ring[i].get_path_to(ring[(i + 1) % ring.size()])
		ring[i].focus_previous = ring[i].get_path_to(ring[posmod(i - 1, ring.size())])


## After a button came into team_slot, or left it: the d-pad finds it.
func relink() -> void:
	_link()


## Where each way from `b` leads; nowhere (null) stays on it.
func _ways(b: Button, left: Button, right: Button, up: Button, down: Button) -> void:
	b.focus_neighbor_left = b.get_path_to(left if left != null else b)
	b.focus_neighbor_right = b.get_path_to(right if right != null else b)
	b.focus_neighbor_top = b.get_path_to(up if up != null else b)
	b.focus_neighbor_bottom = b.get_path_to(down if down != null else b)


func _on_stage_pressed(id: String) -> void:
	var stage: GameTitans.Titan = GameTitans.of(self).get_titan(id)
	if stage == null or id == titan_id:
		return
	# Over another screen the pages are the player's own: of a kind they have, that very one's (the strongest).
	var own: Array[Fighter] = _among.filter(func(f: Fighter) -> bool: return f.id == id)
	own.sort_custom(func(a: Fighter, b: Fighter) -> bool: return a.level > b.level)
	if not own.is_empty():
		show_fighter(own[0])
	else:
		show_titan(stage)


func _on_dim_input(event: InputEvent) -> void:
	if (event is InputEventMouseButton and (event as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT) \
			and not event.is_pressed():
		close()
