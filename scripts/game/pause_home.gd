class_name PauseHome
extends HBoxContainer
## The pause menu's first page: the pages as cards with their pictures (two across, PauseMenu.MAIN_PAGES
## in reading order, Quit to menu and Settings below) and, beside them, the titan in front of the team in 3D
## on a patch of grass, where the tamer is, what to do next, and the five badges.

const LINES: Dictionary[String, String] = {
	"Dex": "Where your titans live", "Binder": "The cards you own", "Settings": "Sound and buttons",
	"MainMenu": "Game saved", "Album": "Your stickers",
}
const PICTURES: Dictionary[String, String] = {
	"Team": "team", "Bag": "pack", "Map": "map", "Dex": "dex", "Binder": "binder",
	"Settings": "gear", "MainMenu": "home",
}
const LOW: float = 104.0
## What stands small beside a page's picture (left, right).
const BESIDE: Dictionary[String, Array] = {"Bag": ["potion", "wake-up-berry"]}
const SCENES: Dictionary[String, MenuScene.Kind] = {
	"Team": MenuScene.Kind.MEADOW, "Bag": MenuScene.Kind.MEADOW, "Map": MenuScene.Kind.STUDY, "Dex": MenuScene.Kind.LIBRARY,
	"Binder": MenuScene.Kind.HOBBY, "Album": MenuScene.Kind.SKY, "Settings": MenuScene.Kind.WORKSHOP, "MainMenu": MenuScene.Kind.MEADOW,
}
## The cards are this wide together at most: on a wide screen the titan's picture gets the rest.
const CARDS_WIDE: float = 760.0
const CARDS_SHARE: float = 0.525
const NAME_SIZE: int = 38

var menu: PauseMenu
var party: Party
var tiles: Dictionary[String, MenuTile] = {}
var stage: MenuStage
var front_name: Label
var level_pill: PanelContainer
var type_pill: PanelContainer
var health: MenuMeter
var health_words: Label
var where_label: Label
var goal_label: Label
## To the secret quests (PauseQuests): not there until this player has found one.
var quests_button: Button
var badge_row: HBoxContainer
var cards: VBoxContainer
## The first three of the team on the Team card (where: shares of its window, the middle one in front).
var heads: Array[MenuPortrait]:
	get:
		return tiles["Team"].friends


static func make(of_menu: PauseMenu) -> PauseHome:
	var page := PauseHome.new()
	page.name = "Main"
	page.menu = of_menu
	page.party = of_menu.party
	page._build()
	return page


func _build() -> void:
	add_theme_constant_override("separation", 28)
	var left := VBoxContainer.new()
	left.name = "Pages"
	cards = left
	resized.connect(func() -> void: cards.custom_minimum_size.x = minf(size.x * CARDS_SHARE, CARDS_WIDE))
	left.add_theme_constant_override("separation", 18)
	add_child(left)
	var grid := GridContainer.new()
	grid.name = "Grid"
	grid.columns = 2
	grid.size_flags_vertical = Control.SIZE_EXPAND_FILL
	grid.add_theme_constant_override("h_separation", 18)
	grid.add_theme_constant_override("v_separation", 18)
	left.add_child(grid)
	var bottom := HBoxContainer.new()
	bottom.add_theme_constant_override("separation", 18)
	left.add_child(bottom)
	for entry: Array in PauseMenu.MAIN_PAGES:
		var id: String = entry[0]
		var low: bool = id in ["Settings", "MainMenu"]
		var tile: MenuTile = MenuTile.make(id, PICTURES.get(id, ""), MenuLook.PAGE_COLOURS.get(id, MenuLook.CATCHING), entry[1],
				LINES.get(id, " "), low, 64 if low else 180)
		tile.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		MenuLook.rounded(tile.name_label)
		tile.show_name(tile.name_label.text, 28 if low else 32)
		tile.pressed.connect(menu._open_page.bind(id))
		tile.scene.paint(SCENES.get(id, MenuScene.Kind.MEADOW))
		_add_beside(tile, BESIDE.get(id, []))
		if low:
			tile.custom_minimum_size = Vector2(0.0, LOW)
			tile.line_label.add_theme_font_size_override("font_size", MenuLook.SMALLEST)
			bottom.add_child(tile)
		else:
			tile.size_flags_vertical = Control.SIZE_EXPAND_FILL
			tile.stand_out(34.0)
			if id == "Team":
				tile.pin(PICTURES[id])
			if id == "Album":
				var sticker := PauseAlbum.cover()
				sticker.set_anchors_preset(Control.PRESET_FULL_RECT)
				sticker.offset_top = -18.0
				tile.window.add_child(sticker)
			grid.add_child(tile)
		tiles[id] = tile
	_link()
	_build_front()
	refresh()


## Smaller things left and right of a card's picture, standing a little further back.
static func _add_beside(tile: MenuTile, ids: Array) -> void:
	for i: int in ids.size():
		var icon: MenuIcon = MenuIcon.make(ids[i], 92)
		icon.custom_minimum_size = Vector2.ZERO
		var middle: float = 0.2 if i == 0 else 0.8
		icon.anchor_left = middle - 0.18
		icon.anchor_right = middle + 0.18
		icon.anchor_top = 0.16
		icon.anchor_bottom = 1.0
		tile.scene.add_sibling(icon)


## The team's first three on the Team card, standing side by side.
func _show_heads() -> void:
	var tile: MenuTile = tiles["Team"]
	var front: Array[GameTitans.Titan] = []
	for i: int in mini(3, party.fighters.size()):
		front.append(party.fighters[i].species)
	if heads.map(func(h: MenuPortrait) -> GameTitans.Titan: return h.species) == front:
		return
	for old: MenuPortrait in heads:
		old.queue_free()
	heads.clear()
	tile.model.visible = front.is_empty()  # The paw stands there until there is a titan.
	var middles: Array = [[0.5], [0.34, 0.66], [0.5, 0.2, 0.8]][maxi(0, front.size() - 1)]
	# The first one last, so it stands in front.
	for i: int in range(front.size() - 1, -1, -1):
		var head: MenuPortrait = MenuPortrait.make(front[i], true)
		var first: bool = i == 0
		head.anchor_left = middles[i] - 0.25
		head.anchor_right = middles[i] + 0.25
		head.anchor_bottom = 1.0
		head.offset_top = -22.0 if first else 6.0
		head.offset_bottom = 2.0 if first else -6.0
		tile.scene.get_parent().add_child(head)
		heads.push_front(head)


func _ready() -> void:
	var bag: MenuTile = tiles["Bag"]
	bag.focus_neighbor_top = bag.get_path_to(menu.camera_button)
	menu.camera_button.focus_neighbor_bottom = menu.camera_button.get_path_to(bag)
	menu.book_button.focus_neighbor_bottom = menu.book_button.get_path_to(bag)
	var dealt: int = 0
	for id: String in tiles:
		tiles[id].arrive(PauseMenu.COVERED + 0.02 * dealt)
		dealt += 1
	for part: Node in get_node("Front").get_children():
		MenuLook.spring_in(part as Control, PauseMenu.COVERED + 0.02 * dealt, 0.86)
		dealt += 2


## The highlight's way: two across, even in the bottom row.
func _link() -> void:
	var ids: Array = PauseMenu.MAIN_PAGES.map(func(e: Array) -> String: return e[0])
	for i: int in ids.size():
		var tile: MenuTile = tiles[ids[i]]
		var ways: Dictionary[Side, int] = {
			SIDE_LEFT: i - 1 if i % 2 == 1 else i, SIDE_RIGHT: i + 1 if i % 2 == 0 else i,
			SIDE_TOP: i - 2, SIDE_BOTTOM: i + 2 if i + 2 < ids.size() else i,
		}
		for side: Side in ways:
			if ways[side] >= 0:
				tile.set_focus_neighbor(side, tile.get_path_to(tiles[ids[ways[side]]]))


func _build_front() -> void:
	var right := VBoxContainer.new()
	right.name = "Front"
	right.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	right.add_theme_constant_override("separation", 18)
	add_child(right)
	var card: PanelContainer = MenuLook.card("Titan", 480.0)
	card.size_flags_vertical = Control.SIZE_EXPAND_FILL
	right.add_child(card)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 8)
	card.add_child(column)
	stage = MenuStage.make(MenuLook.CATCHING, 0.62)
	stage.size_flags_vertical = Control.SIZE_EXPAND_FILL
	column.add_child(stage)
	var top := HBoxContainer.new()
	top.add_theme_constant_override("separation", 10)
	column.add_child(top)
	front_name = MenuLook.rounded(MenuLook.ink("Name", "", NAME_SIZE))
	front_name.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	front_name.clip_text = true
	front_name.resized.connect(_fit_name)
	top.add_child(front_name)
	type_pill = MenuLook.pill("Type", "")
	level_pill = MenuLook.pill("Level", "")
	for p: PanelContainer in [type_pill, level_pill]:
		p.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		top.add_child(p)
	var life := HBoxContainer.new()
	life.add_theme_constant_override("separation", 14)
	column.add_child(life)
	health = MenuMeter.make("Health", 22.0)
	health.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	life.add_child(health)
	health_words = MenuLook.ink("HealthWords", "", MenuLook.SMALL, MenuLook.INK_SOFT)
	life.add_child(health_words)
	var now := PanelContainer.new()
	now.name = "Now"
	now.add_theme_stylebox_override("panel", MenuLook.plate(0.55))
	right.add_child(now)
	var lines := VBoxContainer.new()
	lines.add_theme_constant_override("separation", 6)
	now.add_child(lines)
	where_label = MenuLook.light("Where", "", 30)
	lines.add_child(where_label)
	goal_label = MenuLook.light("Goal", "", 25, MenuLook.SUN)
	goal_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	lines.add_child(goal_label)
	quests_button = Button.new()
	quests_button.name = "Quests"
	quests_button.text = "Secret quests"
	quests_button.custom_minimum_size = Vector2(0.0, 68.0)
	quests_button.add_theme_font_size_override("font_size", 28)
	quests_button.pressed.connect(menu._open_page.bind("Quests"))
	quests_button.visible = false
	lines.add_child(quests_button)
	badge_row = HBoxContainer.new()
	badge_row.name = "Badges"
	badge_row.add_theme_constant_override("separation", 10)
	badge_row.alignment = BoxContainer.ALIGNMENT_CENTER
	lines.add_child(badge_row)
	for gym: String in GameGyms.ORDER:
		var slot := VBoxContainer.new()
		slot.name = gym.capitalize()
		slot.add_theme_constant_override("separation", -4)
		slot.add_child(MenuIcon.make(PauseBag.badge_model(gym), 72, 0.0))
		var mark: Label = MenuLook.light("Question", "?", 23, Color(MenuLook.PAPER, 0.85))
		mark.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		slot.add_child(mark)
		badge_row.add_child(slot)
	stage.scene.paint(MenuScene.Kind.MEADOW)


func refresh() -> void:
	var in_bag: int = 0
	for item: String in GameItems.ORDER:
		in_bag += party.item_count(item)
	tiles["Team"].say("%d titan%s" % [party.fighters.size(), "" if party.fighters.size() == 1 else "s"])
	_show_heads()
	tiles["MainMenu"].say(LINES["MainMenu"] if menu.saved else "I could not save")
	tiles["Bag"].say("%d thing%s inside" % [in_bag, "" if in_bag == 1 else "s"])
	var earned: int = 0
	for entry: Array in PauseAlbum.STICKERS:
		if party.album.stickers.has(entry[0]):
			earned += 1
	tiles["Album"].say("%d of %d stickers" % [earned, PauseAlbum.STICKERS.size()])
	var place: Dictionary = menu.keeper.here() if menu.keeper != null else {}
	var area: String = str(place.get("area", GamePlaces.HEARTHFIELD))
	tiles["Map"].say(GamePlaces.title(area))
	where_label.text = GamePlaces.where(area, str(place.get("room", "")),
			Vector3(place.get("x", 0.0), place.get("y", 0.0), place.get("z", 0.0)))
	goal_label.text = menu.goal()
	_show_quests_button()
	for i: int in GameGyms.ORDER.size():
		var won: bool = PauseBag.has_badge(party, GameGyms.ORDER[i])
		(badge_row.get_child(i).get_child(0) as MenuIcon).lock(not won, PauseBag.tint_of_gym(GameGyms.ORDER[i]))
		(badge_row.get_child(i).get_node("Question") as Label).self_modulate.a = 0.0 if won else 1.0
	var front: Fighter = party.fighters[0] if not party.fighters.is_empty() else null
	for c: Control in [type_pill, level_pill, health, health_words]:
		c.visible = front != null
	if front == null:
		stage.show_item("pack", MenuLook.PAGE_COLOURS["Bag"])
		front_name.text = "No titan yet"
		return
	var tint: Color = GameTheme.TYPE_COLORS.get(front.species.type, MenuLook.CATCHING)
	stage.show_titan(front.species)
	front_name.text = front.title()
	_fit_name()
	MenuLook.say(type_pill, front.species.type.capitalize())
	MenuLook.dye(type_pill, tint.darkened(0.38))
	MenuLook.say(level_pill, "Lv %d" % front.level)
	health.show_share(front.health_share())
	health_words.text = "%d / %d" % [front.hp(), front.max_hp()] if front.is_up() else "Worn out"


## The highlight reaches it from the cards on the right, and goes back to the one it lies beside.
func _show_quests_button() -> void:
	if quests_button.visible or not PauseQuests.any_found(party):
		return
	quests_button.visible = true
	for id: String in ["Bag", "Dex", "Album", "Settings"]:
		tiles[id].set_focus_neighbor(SIDE_RIGHT, tiles[id].get_path_to(quests_button))
	for side: Side in [SIDE_LEFT, SIDE_TOP]:
		quests_button.set_focus_neighbor(side, quests_button.get_path_to(tiles["Album"]))
	for side: Side in [SIDE_RIGHT, SIDE_BOTTOM]:
		quests_button.set_focus_neighbor(side, quests_button.get_path_to(quests_button))


## A long name is a little smaller, never cut off.
func _fit_name() -> void:
	MenuLook.fit(front_name, NAME_SIZE)


func first_focus() -> Control:
	return tiles["Team"]


func tip() -> String:
	return "Pick a card to open it."


func acts() -> Array:
	return [["pick", "Open"], ["back", "Go on playing"]]
