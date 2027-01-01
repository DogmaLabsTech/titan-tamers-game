class_name PauseAlbum
extends VBoxContainer
## One whole sheet at a time. Even with notes off, the stickers go in the book.

## Save name, sticker name, hint, picture. The gyms use their own names and colours.
const STICKERS: Array[Array] = [
	["catch1", "First catch", "Catch a titan", "tamer-ball"],
	["catch10", "Ten friends", "Catch 10 titans", "team"],
	["kinds5", "Five kinds", "Find 5 kinds", "driplet"],
	["kinds15", "Fifteen kinds", "Find 15 kinds", "thornbeast"],
	["kinds30", "Thirty kinds", "Find 30 kinds", "stormzilla"],
	["grow", "All grown up", "Evolve a titan", "blazehound"],

	["first"], ["tide"], ["ember"], ["gale"], ["star"],
	["towns", "Explorer", "Visit all 5 towns", "flag"],

	["wins1", "First win", "Win a fight", "strike"],
	["wins10", "Ten wins", "Win 10 fights", "gnashor"],
	["wins50", "Fifty wins", "Win 50 fights", "emberclaw"],
	["counter", "Quick paws", "Try a counter", "guard"],
	["trade", "Good pals", "Trade a titan", "swap"],
	["fusion", "Made a mix", "Fuse two titans", "sizzlet"],

	["packs1", "First pack", "Rip a pack", "bubbo"],
	["packs10", "Ten packs", "Rip 10 packs", "sparkit"],
	["packs50", "Fifty packs", "Rip 50 packs", "crownadon"],
	["legend", "Legend", "Get a Legendary", "obsidraan"],
	["ending", "Champion", "See the ending", "diamondknite"],
	["gate", "Star traveller", "Try the star gate", "rooktan"],
]
const MORE: Array[Array] = [
	["quests1", "First secret", "Solve a quest", "secret"],
	["quests5", "Five secrets", "Solve 5 quests", "pebblump"],
	["quests_all", "Super sleuth", "Solve all quests", "tick"],
	["hush", "The last egg", "Help the eggs", "hush"],
	["daycare", "A little stay", "Try daycare", "vinelet"],
	["daycare_level", "Growing up", "Daycare level up", "boulderback"],

	["clothes", "New clothes", "Buy clothes", "shoes-red"],
	["hat", "Hats on!", "Buy a hat", "trail-cap--berry"],
	["outfit", "All dressed", "Wear 6 pieces", "jacket-blue"],
	["buddy", "Side by side", "Walk with a pal", "cinderpup"],
	["rain", "Raindrops", "Catch in rain", "splashfin"],
	["snow", "Snowflakes", "Catch in snow", "frostnip"],

	["hollow_lit", "Lantern Hollow", "Light 5 flowers", "grovecolossus"],
	["cove_dry", "Moonlit cove", "Find 5 shells", "tsunamaw"],
	["shelf_awake", "Storm rider", "Find 5 stones", "stormzilla"],
	["deep_calm", "Ember Deep", "Cool the lava", "emberclaw"],
	["garden_lit", "Star Garden", "Follow the star", "crownadon"],
	["guardians", "Five guardians", "Wake all five", "cosmic"],

	["night", "Night eyes", "Meet Nightdust", "zaplet*"],
	["night_catch", "Night friend", "Catch Nightdust", "frostfang*"],
	["rematch1", "Won again!", "Win a rematch", "voltjaw"],
	["rematch10", "Ten more wins", "10 rematch wins", "galeforce"],
	["mix4", "Four mixes", "Make 4 mixes", "lilybob"],
	["mix8", "Eight mixes", "Make 8 mixes", "galeshark"],
]
const MONTHS: Array[String] = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
const NUMBERS: Array[String] = ["Fights won", "Titans caught", "Packs ripped", "Steps"]

var notes: Button
var turn: Button
var second: bool = false
var grid: GridContainer
var settings: GameSettings


static func make(menu: PauseMenu) -> PauseAlbum:
	var page := PauseAlbum.new()
	page.name = "Album"
	page.settings = GameAudio.of(menu).settings
	page._build(menu.party)
	page.notes.focus_entered.connect(menu.show_hints)
	page.turn.focus_entered.connect(menu.show_hints)
	return page


## The same sticker on the card and its tab. Neither needs a 3D view.
static func cover() -> Sticker:
	var icon := Sticker.new()
	icon.name = "Icon"
	icon.picture = TeamLook.icon("cosmic")
	icon.tint = MenuLook.HEART
	icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return icon


func _build(party: Party) -> void:
	add_theme_constant_override("separation", 18)
	var sheet: PanelContainer = MenuLook.card("Sheet", 690.0)
	sheet.size_flags_vertical = Control.SIZE_EXPAND_FILL
	add_child(sheet)
	grid = GridContainer.new()
	grid.name = "Stickers"
	grid.columns = 6
	grid.add_theme_constant_override("h_separation", 0)
	grid.add_theme_constant_override("v_separation", 6)
	sheet.add_child(grid)
	for entry: Array in STICKERS:
		_slot(party, entry)
	var bottom := HBoxContainer.new()
	bottom.add_theme_constant_override("separation", 20)
	add_child(bottom)
	var strip := PanelContainer.new()
	strip.add_theme_stylebox_override("panel", MenuLook.plate(0.65))
	strip.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	bottom.add_child(strip)
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	strip.add_child(row)
	for i: int in NUMBERS.size():
		var column := VBoxContainer.new()
		column.add_theme_constant_override("separation", 0)
		column.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(column)
		var key: String = TamerAlbum.COUNTS[i]
		var number: Label = MenuLook.rounded(MenuLook.light(key, str(party.album.counts[key]), 32, MenuLook.SUN))
		number.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		column.add_child(number)
		var words: Label = MenuLook.light("What", NUMBERS[i], MenuLook.SMALL)
		words.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		column.add_child(words)
	notes = Button.new()
	notes.name = "Notes"
	notes.custom_minimum_size.x = 252.0
	notes.add_theme_font_size_override("font_size", 25)
	MenuLook.rounded_button(notes)
	notes.pressed.connect(_toggle)
	bottom.add_child(notes)
	turn = Button.new()
	turn.name = "Turn"
	turn.custom_minimum_size.x = 180.0
	turn.add_theme_font_size_override("font_size", 27)
	MenuLook.rounded_button(turn)
	turn.pressed.connect(_turn.bind(party))
	bottom.add_child(turn)
	_say()


func _turn(party: Party) -> void:
	second = not second
	for slot: Node in grid.get_children():
		slot.free()
	for entry: Array in MORE if second else STICKERS:
		_slot(party, entry)
	_say()
	MenuLook.sound(self, "page")


func _slot(party: Party, entry: Array) -> void:
	var id: String = entry[0]
	var day: String = party.album.stickers.get(id, "")
	var won: bool = not day.is_empty()
	var slot := VBoxContainer.new()
	slot.name = id
	slot.add_theme_constant_override("separation", 0)
	slot.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	slot.size_flags_vertical = Control.SIZE_EXPAND_FILL
	grid.add_child(slot)
	var badge := Sticker.new()
	badge.z_index = 1
	badge.size_flags_vertical = Control.SIZE_EXPAND_FILL
	badge.won = won
	slot.add_child(badge)
	var title: String
	var hint: String
	if GameGyms.ORDER.has(id):
		var gym: Dictionary = GameGyms.of(id)
		title = gym["badge_name"]
		hint = "Beat " + str(gym["leader"])
		badge.picture = TeamLook.icon(gym["type"])
		badge.tint = PauseBag.tint_of_gym(id)
	else:
		title = entry[1]
		hint = entry[2]
		var art: String = entry[3]
		var t: GameTitans.Titan = party.titans.get_titan(art)
		if t != null:
			badge.picture = HudArt.face(t)
			badge.tint = GameTheme.TYPE_COLORS.get(t.type, MenuLook.CATCHING)
		elif art == "tamer-ball":
			badge.picture = HudArt.item(art)
		elif ClothesList.has(art):
			badge.picture = ClothesTile.picture_of(ClothesList.slot(art), art)
			badge.tint = MenuLook.BADGES
		elif art in ["secret", "hush"]:
			badge.picture = load(PauseQuests.HUSH_MARK if art == "hush" else "res://assets/story/quests/secret.svg") as Texture2D
			badge.tint = PauseQuests.UNDER_WAY
		elif art in ["flag", "swap", "tick", "cosmic"]:
			badge.picture = TeamLook.icon(art)
			badge.tint = MenuLook.HEALING
		else:
			badge.picture = HudArt.icon(art)
			badge.tint = MenuLook.HEART
	var label: Label = MenuLook.ink("Name", title if won else hint, 24, MenuLook.INK if won else MenuLook.INK_SOFT)
	if won:
		MenuLook.rounded(label)
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.clip_text = true
	label.resized.connect(MenuLook.fit.bind(label, 24))
	slot.add_child(label)
	var date: Label = MenuLook.ink("Day", _day(day) if won else "", MenuLook.SMALLEST, MenuLook.INK_SOFT)
	date.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	slot.add_child(date)


static func _day(day: String) -> String:
	var month: int = day.substr(5, 2).to_int()
	if month < 1 or month > 12:
		return TamerAlbum.EARLIER
	return "%s %d, %s" % [MONTHS[month - 1], day.right(2).to_int(), day.left(4)]


func _say() -> void:
	notes.text = "Sticker notes " + ("on" if settings.sticker_notes else "off")
	turn.text = "To page 1" if second else "To page 2"


func _toggle() -> void:
	settings.sticker_notes = not settings.sticker_notes
	if settings.write() != OK:
		settings.sticker_notes = not settings.sticker_notes
		notes.text = "Could not save"
		return
	_say()
	MenuLook.sound(self, "tap")


func first_focus() -> Control:
	return notes


func acts() -> Array:
	return [["pick", "Turn page" if turn.has_focus() else "Change notes"], ["back", "Back"]]


func tip() -> String:
	return "Tap the page button to see more stickers."


class Sticker:
	extends Control

	var won: bool = true
	var tint: Color = MenuLook.CATCHING
	var picture: Texture2D

	## The same soft edge on every disc, drawn once.
	static var disc: Texture2D
	static var rim: Texture2D

	func _circle(at: Vector2, r: float, colour: Color) -> void:
		var half := Vector2.ONE * r
		draw_texture_rect(disc, Rect2(at - half, half * 2.0), false, colour)

	func _draw() -> void:
		if disc == null:
			disc = MenuLook._drawn(144, func(p: Vector2) -> float: return p.length() - 0.99)
			rim = MenuLook._drawn(144, func(p: Vector2) -> float: return absf(p.length() - 0.94) - 0.03)
		var at: Vector2 = size * 0.5
		var r: float = minf(at.x, at.y) - 3.0
		if r < 4.0:
			return
		var grey: Color = MenuLook.INK_SOFT
		if won:
			_circle(at + Vector2(0, 3), r + 1, Color(MenuLook.INK, 0.25))
			_circle(at, r, Color.WHITE)
			_circle(at, r * 0.91, tint.darkened(0.17))
			_circle(at, r * 0.86, tint)
			_circle(at, r * 0.72, tint.lerp(MenuLook.PAPER_BRIGHT, 0.62))
		else:
			_circle(at, r * 0.94, Color(grey, 0.07))
			var half := Vector2.ONE * r
			draw_texture_rect(rim, Rect2(at - half, half * 2.0), false, Color(grey, 0.42))
		if picture != null:
			var side: float = r * (1.6 if won else 1.35)
			draw_texture_rect(picture, Rect2(at - Vector2.ONE * side * 0.5, Vector2.ONE * side), false,
					Color.WHITE if won else Color(grey, 0.22))
		if won:
			for offset: Vector2 in [Vector2(0.73, -0.66), Vector2(-0.77, 0.51)]:
				var spot: Vector2 = at + offset * r
				var extent := Vector2.ONE * r * 0.28
				draw_texture_rect(MenuLook._star(), Rect2(spot - extent, extent * 2.0), false, Color.WHITE)
