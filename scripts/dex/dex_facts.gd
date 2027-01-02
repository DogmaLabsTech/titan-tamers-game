class_name DexFacts
extends VBoxContainer
## What a tab of a titan's page shows on the paper, tidy: one kind of thing a page, big words, an icon before each.
## About: what it is like. Power: its numbers and its moves. Home: where it lives on the map. Grows: what it turns into.
## And, for a titan not caught yet, the one page there is: a clue where to look for it. DexDetail fills them in.

const TEXT: int = 27
const SMALL: int = 23
const CHIP: float = 48.0
const PIPS: int = 5
const PIP: Vector2 = Vector2(38.0, 22.0)
## What a move does, in words a child reads.
const HIT_TYPED: String = "A %s hit"
const HIT_PLAIN: String = "A plain hit"
const HIT_BIG: String = "A giant %s hit"
const GUARD: String = "The next hit hurts only half"
const HEAL: String = "Gets some health back"
const POWER: String = "power %d"
const RARE: Dictionary[String, String] = {"common": "Common", "rare": "Rare", "epic": "Epic", "legendary": "Legendary"}


static func make(node_name: String) -> DexFacts:
	var page := DexFacts.new()
	page.name = node_name
	page.mouse_filter = Control.MOUSE_FILTER_IGNORE
	page.set_anchors_preset(Control.PRESET_FULL_RECT)
	page.add_theme_constant_override("separation", 12)
	page.visible = false
	return page


func clear() -> void:
	for child: Node in get_children():
		remove_child(child)
		child.queue_free()


# About ---------------------------------------------------------------------------------------------------------------

func fill_about(t: GameTitans.Titan) -> void:
	clear()
	# (A drawn one has a tag more: all of it a little closer together.)
	add_theme_constant_override("separation", 8 if t.from_drawing else 12)
	add_child(_words("Flavor", t.flavor, 30))
	add_child(_rule())
	add_child(_air())
	var two := HBoxContainer.new()
	two.name = "What"
	two.mouse_filter = Control.MOUSE_FILTER_IGNORE
	two.add_theme_constant_override("separation", 16)
	add_child(two)
	var kind: HBoxContainer = _row("Type", _chip(HudArt.type_icon(t.type), DexLook.colour_of(t.type)), "Kind", "%s titan" % DexBook.type_name(t.type))
	(kind.find_child("Words", true, false)).name = "TypeName"
	two.add_child(kind)
	var stars := DexStars.new()
	stars.many = PackRules.rank(t.rarity) + 1
	two.add_child(_row("Rare", stars, "How rare", str(RARE.get(t.rarity, t.rarity.capitalize()))))
	add_child(_air())
	var more := HBoxContainer.new()
	more.name = "More"
	more.mouse_filter = Control.MOUSE_FILTER_IGNORE
	more.add_theme_constant_override("separation", 16)
	add_child(more)
	var spots: Array[DexWhere.Spot] = DexWhere.spots(self, t)
	more.add_child(_row("Lives", _chip("nature", MenuLook.GOOD), "Lives near", GamePlaces.title(spots[0].place) if not spots.is_empty() else "Nobody knows"))
	var line: Array[GameTitans.Titan] = DexBook.evolution_line(GameTitans.of(self), t.id)
	more.add_child(_row("Steps", _chip("up", MenuLook.PAGE_COLOURS["Dex"]), "Grows", "Step %d of %d" % [line.find(t) + 1, line.size()] if line.size() > 1 else "Stays as it is"))
	add_child(_air())
	var loves: String = DexTalk.fact(t.id, "loves")
	var fun: String = DexTalk.fact(t.id, "fun")
	if loves.is_empty() and fun.is_empty():
		add_child(_rule())
		add_child(_words("Lore", t.lore, TEXT))
	if not loves.is_empty():
		add_child(_row("Loves", _picture(MenuLook.heart(), MenuLook.HEART), "Loves", loves))
	if not fun.is_empty():
		add_child(_air())
		add_child(_row("Fun", _chip("next", MenuLook.WARN), "Did you know?", fun))
	if t.from_drawing:
		var drawn: PanelContainer = MenuLook.pill("DrawnTag", DexDetail.DRAWN_BY, MenuLook.SUN, MenuLook.INK, 26)
		drawn.get_node("Words").name = "DrawnBy"
		drawn.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
		add_child(_air())
		add_child(drawn)
	add_child(_air())


# Power ---------------------------------------------------------------------------------------------------------------

## maxes: each stat's highest value of all titans, so a full row of pips is the best there is.
func fill_power(t: GameTitans.Titan, maxes: Dictionary[String, int]) -> void:
	clear()
	add_theme_constant_override("separation", 7)
	var stats := GridContainer.new()
	stats.name = "Stats"
	stats.columns = 4
	stats.mouse_filter = Control.MOUSE_FILTER_IGNORE
	stats.add_theme_constant_override("h_separation", 14)
	stats.add_theme_constant_override("v_separation", 5)
	add_child(stats)
	for key: String in DexBook.STAT_NAMES:
		var icon: TextureRect = HudArt.icon_view(DexBook.STAT_ICONS[key], 34.0)
		if key == "spd":
			icon.self_modulate = MenuLook.WARN
		stats.add_child(icon)
		var label: Label = MenuLook.ink("StatName_" + key, DexBook.STAT_NAMES[key], TEXT)
		label.custom_minimum_size = Vector2(124.0, 0.0)
		stats.add_child(label)
		var pips := DexPips.new()
		pips.name = "StatPips_" + key
		pips.colour = DexLook.colour_of(t.type)
		pips.full = pips_of(DexBook.stat(t, key), maxes.get(key, 1))
		stats.add_child(pips)
		var value: Label = MenuLook.ink("StatValue_" + key, str(DexBook.stat(t, key)), TEXT, MenuLook.INK_SOFT)
		value.custom_minimum_size = Vector2(56.0, 0.0)
		value.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		stats.add_child(value)
	add_child(_air())
	add_child(_rule())
	add_child(_air())
	var strong: String = BattleRules.BEATS.get(t.type, "")
	var weak: String = BattleRules.beats(t.type)
	var fair := HBoxContainer.new()
	fair.name = "Match"
	fair.mouse_filter = Control.MOUSE_FILTER_IGNORE
	fair.add_theme_constant_override("separation", 16)
	add_child(fair)
	if strong.is_empty():
		fair.add_child(MenuLook.ink("Even", "A fair match for every other kind", TEXT))
	else:
		fair.add_child(_row("Strong", _chip(HudArt.type_icon(strong), DexLook.colour_of(strong)), "Strong against", DexBook.type_name(strong)))
		fair.add_child(_row("Weak", _chip(HudArt.type_icon(weak), DexLook.colour_of(weak)), "Watch out for", DexBook.type_name(weak)))
	add_child(_air())
	add_child(_rule())
	add_child(_air())
	var moves := VBoxContainer.new()
	moves.name = "Moves"
	moves.mouse_filter = Control.MOUSE_FILTER_IGNORE
	moves.add_theme_constant_override("separation", 9)
	add_child(moves)
	var titans: GameTitans = GameTitans.of(self)
	for move_id: String in t.moves:
		var move: GameTitans.Move = titans.get_move(move_id)
		if move == null:
			push_warning("DexFacts: %s has an unknown move %s" % [t.id, move_id])
			continue
		moves.add_child(_move(move))


## A move: its icon, its name, and what it does at the end of the line.
func _move(move: GameTitans.Move) -> HBoxContainer:
	var row := HBoxContainer.new()
	row.name = "Move_" + move.id
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_theme_constant_override("separation", 14)
	row.add_child(_chip(HudArt.move_icon(move), HudArt.move_paint(move)))
	var words: Label = MenuLook.ink("Words", move.name, TEXT)
	words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(words)
	row.add_child(MenuLook.ink("Does", what_it_does(move), SMALL, MenuLook.INK_SOFT))
	return row


## How many of PIPS a stat fills: one at least, all for the highest any titan has.
static func pips_of(value: int, highest: int) -> int:
	return clampi(ceili(PIPS * float(value) / maxf(1.0, highest)), 1, PIPS)


static func what_it_does(move: GameTitans.Move) -> String:
	match move.kind:
		"guard":
			return GUARD
		"heal":
			return HEAL
	var hit: String = HIT_PLAIN if move.type.is_empty() else (HIT_BIG if move.kind == "special" else HIT_TYPED) % move.type
	return "%s, %s" % [hit, POWER % move.power]


# Home ----------------------------------------------------------------------------------------------------------------

func fill_home(t: GameTitans.Titan, caught: Dictionary[String, bool]) -> void:
	clear()
	var spots: Array[DexWhere.Spot] = DexWhere.spots(self, t)
	_add_map(spots, t.id)
	for spot: DexWhere.Spot in spots.slice(0, 2):
		var where: String = "%s, %s" % [spot.wild(), DexWhere.NEAR % GamePlaces.title(GamePlaces.on_map(spot.place))]
		var small: String = DexWhere.LEVELS % [spot.levels.x, spot.levels.y] if spot.open else DexWhere.why_closed(self, spot.place)
		add_child(_row("Spot_" + spot.place, _chip("nature", MenuLook.GOOD), small, where, true))
	var ways: PackedStringArray = DexWhere.other_ways(self, t, caught)
	if spots.is_empty() and ways.is_empty():
		add_child(_words("Nowhere", DexWhere.NOWHERE, TEXT))
	if not ways.is_empty():
		var pills := HBoxContainer.new()
		pills.name = "Ways"
		pills.mouse_filter = Control.MOUSE_FILTER_IGNORE
		pills.add_theme_constant_override("separation", 12)
		for way: String in ways:
			pills.add_child(MenuLook.pill("Way", way, MenuLook.INK, MenuLook.PAPER_BRIGHT, SMALL))
		add_child(pills)


func _add_map(spots: Array[DexWhere.Spot], face: String) -> void:
	var map := DexMap.new()
	map.name = "Map"
	map.size_flags_vertical = Control.SIZE_EXPAND_FILL
	map.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	map.custom_minimum_size = Vector2(0.0, 240.0)
	add_child(map)
	var save: GameSave = GameSave.of(self)
	map.show_spots(spots, GamePlaces.opened(DexWhere.words(save.get_field("badges")), DexWhere.words(save.get_field("flags"))), face)


# Grows ---------------------------------------------------------------------------------------------------------------

## The whole line, first stage first, with the level each step happens at. The shown titan has a bright border; titans not
## caught yet stay dark and nameless. pressed: called with the id of a titan pressed in the line.
func fill_grows(t: GameTitans.Titan, caught: Dictionary[String, bool], pressed: Callable) -> void:
	clear()
	var line: Array[GameTitans.Titan] = DexBook.evolution_line(GameTitans.of(self), t.id)
	alignment = BoxContainer.ALIGNMENT_CENTER
	if line.size() <= 1:
		var only := _words("NoEvolution", DexDetail.ONE_OF_A_KIND, 32)
		only.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		add_child(only)
		return
	var step: int = line.find(t)
	var says: Label = MenuLook.rounded(_words("Step", "Step %d of %d" % [step + 1, line.size()], 34))
	says.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	add_child(says)
	add_child(_line_of(line, t, caught, pressed))
	var how: Label = _words("How", "Win fights to level up." if step < line.size() - 1 else "All grown up!", TEXT)
	how.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	add_child(how)


func _line_of(line: Array[GameTitans.Titan], t: GameTitans.Titan, caught: Dictionary[String, bool], pressed: Callable) -> HBoxContainer:
	var row := HBoxContainer.new()
	row.name = "Evolution"
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 4)
	var room := Vector2(240.0, 252.0) if get_viewport_rect().size.x > DexDetail.WIDE_SCREEN else Vector2(162.0, 206.0)
	for i: int in line.size():
		if i > 0:
			var arrow := VBoxContainer.new()
			arrow.alignment = BoxContainer.ALIGNMENT_CENTER
			arrow.mouse_filter = Control.MOUSE_FILTER_IGNORE
			var icon: TextureRect = HudArt.icon_view("next", 36.0)
			icon.self_modulate = MenuLook.PAGE_COLOURS["Dex"].darkened(0.12)
			arrow.add_child(icon)
			if line[i - 1].evolves_at_level > 0:
				var level: Label = MenuLook.ink("Level", "Lv %d" % line[i - 1].evolves_at_level, SMALL, MenuLook.INK_SOFT)
				level.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
				arrow.add_child(level)
			row.add_child(arrow)
		var stage: DexCard = DexCard.make(line[i], caught.has(line[i].id), room, 0, 26, line[i].id == t.id)
		stage.name = "Stage_" + line[i].id
		stage.pressed.connect(pressed.bind(line[i].id))
		row.add_child(stage)
		stage.wake()
	return row


# A titan not caught yet ----------------------------------------------------------------------------------------------

func fill_unknown(t: GameTitans.Titan, clue: DexClue, caught: Dictionary[String, bool], pressed: Callable) -> void:
	clear()
	add_child(_words("Locked", DexDetail.LOCKED_TEXT, 30))
	add_child(_rule())
	add_child(_row("ClueRow", _chip("next", MenuLook.PAGE_COLOURS["Dex"]), "Where to look", clue.words))
	(find_child("ClueRow", true, false).find_child("Words", true, false)).name = "Clue"
	var line: Array[GameTitans.Titan] = DexBook.evolution_line(GameTitans.of(self), t.id)
	# The line of a titan of theirs is known already: it is on that titan's page too.
	if line.any(func(one: GameTitans.Titan) -> bool: return caught.has(one.id)):
		add_child(_air())
		add_child(_line_of(line, t, caught, pressed))
		add_child(_air())
		return
	var known: Array[DexWhere.Spot] = DexWhere.spots(self, t).filter(func(spot: DexWhere.Spot) -> bool: return spot.open)
	_add_map(known.slice(0, 1), "")


## Below the line on Grows, or under the clue for one the player has met but not caught.
func add_journal(lines: PackedStringArray) -> void:
	if lines.is_empty():
		return
	# Give a long name in the line the spare width, so it reads as big as the note.
	var row: Node = get_node_or_null("Evolution")
	if row != null:
		for child: Node in row.get_children():
			if child is DexCard and child.caught:
				var wide: float = MenuLook.font().get_string_size(child.species.name, HORIZONTAL_ALIGNMENT_LEFT, -1, SMALL).x + 2.0 * DexCard.EDGE + 2.0
				if wide > child.custom_minimum_size.x:
					child.take_room(Vector2(wide, child.custom_minimum_size.y))
	add_child(_rule())
	var journal := VBoxContainer.new()
	journal.name = "Journal"
	journal.mouse_filter = Control.MOUSE_FILTER_IGNORE
	journal.add_theme_constant_override("separation", 2)
	add_child(journal)
	var title: Label = MenuLook.rounded(MenuLook.ink("Title", "My journal", TEXT, MenuLook.PAGE_COLOURS["Dex"].darkened(0.35)))
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	journal.add_child(title)
	for i: int in lines.size():
		var words: Label = _words("Note", lines[i], 25 if i == 0 else SMALL, MenuLook.INK if i == 0 else MenuLook.INK_SOFT)
		words.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		journal.add_child(words)


# The pieces ----------------------------------------------------------------------------------------------------------

func _words(node_name: String, text: String, pixels: int, colour: Color = MenuLook.INK) -> Label:
	var l: Label = MenuLook.ink(node_name, text, pixels, colour)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	return l


## A thin line between two kinds of things.
func _rule() -> ColorRect:
	var line := ColorRect.new()
	line.color = Color(MenuLook.INK, 0.13)
	line.custom_minimum_size = Vector2(0.0, 3.0)
	line.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return line


## Room between two things: they share what the sheet has left.
func _air() -> Control:
	var air := Control.new()
	air.size_flags_vertical = Control.SIZE_EXPAND_FILL
	air.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return air


## An icon, a small word over a big one (or under it).
func _row(node_name: String, icon: Control, small: String, big: String, big_first: bool = false) -> HBoxContainer:
	var row := HBoxContainer.new()
	row.name = node_name
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_theme_constant_override("separation", 14)
	icon.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(icon)
	var both := VBoxContainer.new()
	both.name = "Both"
	both.mouse_filter = Control.MOUSE_FILTER_IGNORE
	both.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	both.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	both.add_theme_constant_override("separation", -3)
	row.add_child(both)
	var little: Label = _words("Small", small, SMALL, MenuLook.INK_SOFT)
	var words: Label = _words("Words", big, TEXT)
	for l: Label in ([words, little] if big_first else [little, words]):
		both.add_child(l)
	return row


## A round button of colour with an icon.
func _chip(icon: String, colour: Color) -> Control:
	return DexLook.icon_chip(HudArt.icon(icon), colour, CHIP)


func _picture(texture: Texture2D, colour: Color) -> Control:
	return DexLook.icon_chip(texture, colour, CHIP)


## How many of five a stat has.
class DexPips:
	extends Control
	var full: int = 0
	var colour: Color = Color.WHITE

	func _init() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		custom_minimum_size = Vector2(DexFacts.PIP.x * DexFacts.PIPS + 6.0 * (DexFacts.PIPS - 1), DexFacts.PIP.y)
		size_flags_horizontal = Control.SIZE_EXPAND_FILL
		size_flags_vertical = Control.SIZE_SHRINK_CENTER

	func _draw() -> void:
		var wide: float = minf((size.x - 6.0 * (DexFacts.PIPS - 1)) / DexFacts.PIPS, 84.0)
		for i: int in DexFacts.PIPS:
			var box := StyleBoxFlat.new()
			box.set_corner_radius_all(8)
			box.bg_color = colour if i < full else Color(MenuLook.INK, 0.12)
			if i < full:
				box.border_color = colour.darkened(0.25)
				box.border_width_bottom = 4
			draw_style_box(box, Rect2(Vector2(i * (wide + 6.0), 0.0), Vector2(wide, size.y)))


## A titan's stars, as on its card: one for a common one, four for a legendary.
class DexStars:
	extends Control
	var many: int = 1

	func _init() -> void:
		name = "Stars"
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		custom_minimum_size = Vector2(DexFacts.CHIP, DexFacts.CHIP)

	func _draw() -> void:
		var middle: Vector2 = size / 2.0
		draw_circle(middle, size.x / 2.0, MenuLook.INK, true, -1.0, true)
		var spots: Array = [[Vector2.ZERO], [Vector2(-9.5, 0.0), Vector2(9.5, 0.0)], [Vector2(0.0, -9.0), Vector2(-10.0, 8.0), Vector2(10.0, 8.0)],
				[Vector2(0.0, -12.0), Vector2(-12.0, 0.0), Vector2(12.0, 0.0), Vector2(0.0, 12.0)]][clampi(many, 1, 4) - 1]
		var r: float = [15.0, 10.5, 9.5, 8.5][clampi(many, 1, 4) - 1]
		for spot: Vector2 in spots:
			var points := PackedVector2Array()
			for k: int in 10:
				points.append(middle + spot + Vector2.from_angle(-PI / 2.0 + PI / 5.0 * k) * (r if k % 2 == 0 else r * 0.46))
			draw_colored_polygon(points, MenuLook.SUN)
