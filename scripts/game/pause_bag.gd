class_name PauseBag
extends HBoxContainer
## The pause menu's Bag page: every item (GameItems.ORDER) as a card with its own 3D model and how many there are,
## sorted into pockets by what it is for (POCKETS), and the five badges (GameGyms.ORDER: the ones won in
## colour, the others carved in stone). Beside them the picked one stands big (MenuStage: it moves, and turns
## under a finger or the mouse) with what it does, how much a potion helps, and a button to use it.
## The highlight picks as it moves and a press uses it; a finger's or the mouse's first press picks and its
## second, or the big button, uses. A Potion, Big Potion or Wake-Up Berry then asks which titan gets
## it (PauseChoice); the Tamer Ball and the Lucky Charm say when they are used.

## Each pocket: its name, its words, its colour and the item effects (GameItems) it holds. An item with
## another effect goes into the last one.
const POCKETS: Array[Array] = [
	["Catching", "For catching", MenuLook.CATCHING, ["ball", "luck"]],
	["Healing", "For healing", MenuLook.HEALING, ["heal", "wake"]],
]
const COLUMNS: int = 3
const DETAIL_WIDTH: float = 424.0
## Each gym's badge (assets/game/menu): one family, an outline and an emblem each.
const BADGE_MODEL: String = "badge-%s"

var menu: PauseMenu
var party: Party
var tiles: Dictionary[String, MenuTile] = {}
var badges: HBoxContainer
var stage: MenuStage
var name_label: Label
var count_pill: PanelContainer
var says_label: Label
var help_row: HBoxContainer
var help_meter: MenuMeter
var help_words: Label
var use_button: Button
var note: Label
## What the big picture shows: an item id, or "badge:<gym id>".
var selected: String = ""


static func make(of_menu: PauseMenu) -> PauseBag:
	var page := PauseBag.new()
	page.name = "Bag"
	page.menu = of_menu
	page.party = of_menu.party
	page._build()
	return page


## The pocket (POCKETS) item `id` belongs in.
static func pocket_of(id: String) -> Array:
	for pocket: Array in POCKETS:
		if (pocket[3] as Array).has(GameItems.effect(id)):
			return pocket
	return POCKETS[-1]


static func tint_of(id: String) -> Color:
	return pocket_of(id)[2]


static func tint_of_gym(gym: String) -> Color:
	return GameTheme.TYPE_COLORS.get(str(GameGyms.of(gym).get("type", "")), MenuLook.BADGES)


## The curtain behind a gym's badge: plum, or a deep sea blue where the badge itself is purple.
static func curtain_of(gym: String) -> Color:
	var own: Color = tint_of_gym(gym)
	return Color(0.20, 0.46, 0.62) if own.h > 0.66 and own.h < 0.95 and own.s > 0.2 else Color(0.56, 0.30, 0.62)


## The model that shows gym `gym`'s badge.
static func badge_model(gym: String) -> String:
	return BADGE_MODEL % gym


static func has_badge(of_party: Party, gym: String) -> bool:
	return of_party.badges.has(str(GameGyms.of(gym).get("badge", gym)))


func _build() -> void:
	add_theme_constant_override("separation", 30)
	var column := VBoxContainer.new()
	column.name = "Pockets"
	column.add_theme_constant_override("separation", 15)
	var scroll: ScrollContainer = MenuLook.roomy_scroll("List", column)
	scroll.size_flags_stretch_ratio = 1.7
	add_child(scroll)
	for pocket: Array in POCKETS:
		_build_pocket(column, pocket)
	column.add_child(MenuLook.section("BadgesTitle", "Badges", MenuLook.BADGES))
	badges = HBoxContainer.new()
	badges.name = "Badges"
	badges.size_flags_vertical = Control.SIZE_EXPAND_FILL
	badges.size_flags_stretch_ratio = 0.72
	badges.add_theme_constant_override("separation", 18)
	column.add_child(badges)
	for gym: String in GameGyms.ORDER:
		badges.add_child(_badge(gym))
	_build_detail()
	refresh()


func _ready() -> void:
	_link()
	var dealt: int = 0
	for id: String in tiles:
		tiles[id].arrive(0.025 * dealt)
		dealt += 1
	for slot: Node in badges.get_children():
		(slot as MenuTile).arrive(0.025 * dealt)
		dealt += 1


## The highlight's way, row by row: fixed, so a press while the cards still spring in goes the right way too.
## Right of a row's last card is the big picture's button (when there is one; hidden, the highlight stays).
func _link() -> void:
	var lines: Array[Array] = []
	for grid: Node in badges.get_parent().get_children():
		if grid is GridContainer:
			for i: int in grid.get_child_count():
				if i % (grid as GridContainer).columns == 0:
					lines.append([])
				lines[-1].append(grid.get_child(i))
	lines.append(badges.get_children())
	use_button.focus_neighbor_right = ^"."
	for r: int in lines.size():
		for i: int in lines[r].size():
			var tile := lines[r][i] as MenuTile
			tile.focus_neighbor_left = tile.get_path_to(lines[r][maxi(i - 1, 0)])
			tile.focus_neighbor_right = tile.get_path_to(lines[r][i + 1] if i + 1 < lines[r].size() else use_button)
			for side: Side in [SIDE_TOP, SIDE_BOTTOM]:
				var other: int = r + (1 if side == SIDE_BOTTOM else -1)
				if other >= 0 and other < lines.size():
					var across: float = (i + 0.5) / lines[r].size() * lines[other].size()
					tile.set_focus_neighbor(side, tile.get_path_to(lines[other][mini(floori(across), lines[other].size() - 1)]))


func _build_pocket(column: VBoxContainer, pocket: Array) -> void:
	var items: Array[String] = GameItems.ORDER.filter(func(id: String) -> bool: return pocket_of(id) == pocket)
	if items.is_empty():
		return
	column.add_child(MenuLook.section(str(pocket[0]) + "Title", pocket[1], pocket[2]))
	# Three or more stand upright; one or two lie across the row, picture beside words.
	var across: bool = items.size() < COLUMNS
	var grid := GridContainer.new()
	grid.name = pocket[0]
	grid.columns = mini(items.size(), COLUMNS)
	grid.size_flags_vertical = Control.SIZE_EXPAND_FILL
	grid.size_flags_stretch_ratio = 0.72 if across else 1.1
	grid.add_theme_constant_override("h_separation", 18)
	grid.add_theme_constant_override("v_separation", 18)
	column.add_child(grid)
	for id: String in items:
		var tile: MenuTile = MenuTile.make(id.to_pascal_case().replace("-", ""), id, pocket[2], GameItems.title(id),
				GameItems.says(id) if across else "", across, 124 if across else 150)
		tile.scene.paint(MenuScene.Kind.SKY if pocket[0] == "Catching" else MenuScene.Kind.MEADOW)
		tile.custom_minimum_size = Vector2(0.0, 146.0 if across else 196.0)
		tile.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		tile.size_flags_vertical = Control.SIZE_EXPAND_FILL
		if across:
			tile.show_name(tile.name_label.text, 29)
			tile.line_label.add_theme_font_size_override("font_size", 23)
		tile.looked_at.connect(select.bind(id))
		tile.pressed.connect(_on_pressed.bind(id))
		grid.add_child(tile)
		tiles[id] = tile


func _badge(gym: String) -> MenuTile:
	var data: Dictionary = GameGyms.of(gym)
	var won: bool = has_badge(party, gym)
	var tile: MenuTile = MenuTile.make(str(data.get("badge", gym)).capitalize(), badge_model(gym), curtain_of(gym),
			str(data.get("badge_name", "")).trim_suffix(" Badge") if won else "", "", false, 110)
	tile.scene.paint(MenuScene.Kind.STAGE)
	tile.custom_minimum_size = Vector2(0.0, 142.0)
	tile.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	tile.show_name(tile.name_label.text, 25)
	tile.set_meta("won", won)
	tile.name_row.visible = won
	tile.lock(not won, tint_of_gym(gym))
	tile.looked_at.connect(select.bind("badge:" + gym))
	tile.pressed.connect(_on_pressed.bind("badge:" + gym))
	return tile


func _build_detail() -> void:
	var card: PanelContainer = MenuLook.card("Detail", 780.0)
	card.custom_minimum_size = Vector2(DETAIL_WIDTH, 0.0)
	card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	add_child(card)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 10)
	card.add_child(column)
	stage = MenuStage.make(MenuLook.CATCHING)
	stage.size_flags_vertical = Control.SIZE_EXPAND_FILL
	column.add_child(stage)
	var top := HBoxContainer.new()
	top.add_theme_constant_override("separation", 10)
	column.add_child(top)
	name_label = MenuLook.rounded(MenuLook.ink("Name", "", 40))
	name_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	name_label.clip_text = true
	top.add_child(name_label)
	count_pill = MenuLook.pill("Count", "", MenuLook.INK, MenuLook.PAPER_BRIGHT, 30)
	count_pill.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	top.add_child(count_pill)
	says_label = MenuLook.ink("Says", "", 29, MenuLook.INK_SOFT)
	says_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	column.add_child(says_label)
	help_row = HBoxContainer.new()
	help_row.name = "Help"
	help_row.add_theme_constant_override("separation", 14)
	column.add_child(help_row)
	help_meter = MenuMeter.make("HelpMeter", 24.0)
	help_meter.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	help_row.add_child(help_meter)
	help_words = MenuLook.ink("HelpWords", "", 26)
	help_row.add_child(help_words)
	note = MenuLook.ink("Note", "", 27)
	note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	column.add_child(note)
	use_button = Button.new()
	use_button.name = "Use"
	use_button.theme_type_variation = &"SunButton"
	use_button.material = MenuLook.painted(92.0)
	use_button.custom_minimum_size = Vector2(0.0, 92.0)
	use_button.add_theme_font_size_override("font_size", 32)
	MenuLook.rounded_button(use_button)
	use_button.pressed.connect(_on_use)
	column.add_child(use_button)


## Brings the counts and the picked one up to date.
func refresh() -> void:
	for id: String in tiles:
		tiles[id].show_count(party.item_count(id))
	var at: String = selected if not selected.is_empty() else GameItems.ORDER[0]
	selected = ""
	select(at)


## Shows `what` (an item id, or "badge:<gym id>") big, with what it does.
func select(what: String) -> void:
	if what == selected:
		return
	selected = what
	for id: String in tiles:
		tiles[id].chosen = id == what
	for i: int in GameGyms.ORDER.size():
		(badges.get_child(i) as MenuTile).chosen = what == "badge:" + GameGyms.ORDER[i]
	if what.begins_with("badge:"):
		_show_badge(what.trim_prefix("badge:"))
	else:
		_show_item(what)
	if is_inside_tree():
		menu.show_hints()
		# From the big button every way goes back to the thing it gives, never to another one.
		for side: Side in [SIDE_LEFT, SIDE_TOP, SIDE_BOTTOM]:
			use_button.set_focus_neighbor(side, use_button.get_path_to(first_focus()))


func _show_item(id: String) -> void:
	var count: int = party.item_count(id)
	stage.scene.paint(MenuScene.Kind.SKY if pocket_of(id)[0] == "Catching" else MenuScene.Kind.MEADOW)
	stage.show_item(id, tint_of(id), MenuStage.State.HERE if count > 0 else MenuStage.State.NONE_LEFT)
	name_label.text = GameItems.title(id)
	count_pill.visible = true
	MenuLook.say(count_pill, "x%d" % count)
	says_label.text = GameItems.says(id)
	var effect: String = GameItems.effect(id)
	help_row.visible = effect == "heal" or effect == "wake"
	if help_row.visible:
		# A tired titan's health, and in pale how far this brings it.
		var from: float = 0.2 if effect == "heal" else 0.0
		help_meter.show_share(from, from + GameItems.amount(id))
		help_words.text = "+%d%% health" % roundi(GameItems.amount(id) * 100.0)
	use_button.visible = help_row.visible and count > 0
	if count <= 0:
		note.text = "None left. Benny's shop sells them for %d coins." % GameItems.price(id)
	else:
		note.text = {"ball": "Throw it in a fight with a wild titan.", "luck": "Use it in a fight, just before you throw a ball."}.get(effect, "")
	note.visible = not note.text.is_empty()
	use_button.text = "Wake up a titan" if effect == "wake" else "Give to a titan"


func _show_badge(gym: String) -> void:
	var data: Dictionary = GameGyms.of(gym)
	var won: bool = has_badge(party, gym)
	var place: String = GamePlaces.place_of_gym(gym)
	stage.scene.paint(MenuScene.Kind.STAGE)
	stage.show_item(badge_model(gym), tint_of_gym(gym), MenuStage.State.HERE if won else MenuStage.State.LOCKED)
	stage.scene.tint(curtain_of(gym))
	name_label.text = str(data.get("badge_name", "")) if won else "Not won yet"
	count_pill.visible = false
	help_row.visible = false
	use_button.visible = false
	if won:
		says_label.text = "%s gave it to you at the gym in %s." % [data.get("leader", ""), GamePlaces.title(place)]
	elif GamePlaces.is_open(place, party.badges, party.flags):
		says_label.text = "Win it at the gym in %s." % GamePlaces.title(place)
	else:
		says_label.text = "A gym further down the road has it."
	note.text = "%d of %d badges won" % [GameGyms.ORDER.filter(func(g: String) -> bool: return has_badge(party, g)).size(), GameGyms.ORDER.size()]
	note.visible = true


func first_focus() -> Control:
	if selected.begins_with("badge:"):
		return badges.get_child(GameGyms.ORDER.find(selected.trim_prefix("badge:"))) as Control
	return tiles.get(selected, tiles.get(GameItems.ORDER[0])) as Control


## The card of item `id`.
func item_row(id: String) -> MenuTile:
	return tiles.get(id) as MenuTile


## A finger's or the mouse's first press only shows the thing; the highlight has shown it already.
func _on_pressed(what: String) -> void:
	if what != selected:
		select(what)
		if not GameInput.of(self).wants_highlight():
			stage.jump()
			return
	if what.begins_with("badge:"):
		if has_badge(party, what.trim_prefix("badge:")):
			stage.celebrate()
			MenuLook.sound(self, "badge")
		return
	_use(what)


func _on_use() -> void:
	if GameItems.has(selected):
		_use(selected)


func _use(item: String) -> void:
	if party.item_count(item) <= 0:
		tiles[item].jump()
		MenuLook.sound(self, "no")
		return
	if not _can_give(item):
		tiles[item].jump()
		stage.celebrate()
		return
	var list: Callable = func() -> Array[Array]:
		var choices: Array[Array] = []
		for i: int in party.fighters.size():
			choices.append(_titan_row(item, i))
		return choices
	# By the titan's own id, not its place: another copy of the game may change the team meanwhile.
	var act: Callable = func(id: String) -> String:
		for i: int in party.fighters.size():
			if party.fighters[i].uid == id:
				return menu.use_item(item, i)
		return PauseChoice.GONE
	menu.push(PauseChoice.make(menu, list, act, "Who gets the %s?" % GameItems.title(item), item), GameItems.title(item))


## True for an item that is given to a titan here (a potion, the berry), not used in a fight.
static func _can_give(item: String) -> bool:
	return GameItems.effect(item) in ["heal", "wake"]


## One titan to give `item` to, as PauseChoice shows it (its id: the titan's own).
func _titan_row(item: String, index: int) -> Array:
	var f: Fighter = party.fighters[index]
	var health: String = "Health %d / %d" % [f.hp(), f.max_hp()] if f.is_up() \
			else "Worn out. It wakes up with %d health." % roundi(f.max_hp() * GameItems.amount(item))
	return [f.uid, f.title(), party.item_problem(item, index), health, {
		"titan": f.species, "level": f.level, "tint": GameTheme.TYPE_COLORS.get(f.species.type, MenuLook.CATCHING),
		"health": f.health_share(), "after": f.health_share() + GameItems.amount(item), "hp": f.hp(), "max": f.max_hp(),
	}]


func tip() -> String:
	return "Tap a thing to see what it does. Drag the big picture to turn it."


## What A does with the picked one: nothing for a badge not won or an item with none left.
func acts() -> Array:
	var back: Array = ["back", "Back"]
	if selected.begins_with("badge:"):
		return [["pick", "Make it shine"], back] if has_badge(party, selected.trim_prefix("badge:")) else [back]
	if not GameItems.has(selected) or not _can_give(selected) or party.item_count(selected) <= 0:
		return [back]
	return [["pick", "Wake up a titan" if GameItems.effect(selected) == "wake" else "Give to a titan"], back]
