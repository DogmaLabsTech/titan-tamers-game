extends GameTest
## The card itself and its versions: the odds per card slot (without the pity rule),
## plainest first; every titan's card has its art, its words fit the box in every version, and the
## numbers and marks are right.

const SEED: int = 1213
const DRAWS: int = 20000


## How often each card of a pack is each version, in percent. The versions come sorted, and the last
## two slots' odds always beat the first three's, so cards 4 and 5 show their own rows. Cards 1 to 3
## are three draws of 85/15, sorted: card 1 sparkles only when all three did (0.15 cubed), card 2 when
## two or more did, card 3 when any did.
const PACK_SHARES: Array[Dictionary] = [
	{"normal": 99.6625, "sparkle": 0.3375},
	{"normal": 93.925, "sparkle": 6.075},
	{"normal": 61.4125, "sparkle": 38.5875},
	{"sparkle": 70.0, "shiny": 30.0},
	{"shiny": 70.0, "fullart": 20.0, "rainbow": 7.0, "gold": 3.0},
]


func run() -> void:
	odds_per_slot()
	each_card_of_a_pack_has_its_slot_odds()
	packs_come_plainest_first()
	every_card_is_complete()


func seeded() -> Callable:
	var rng := RandomNumberGenerator.new()
	rng.seed = SEED
	return func() -> float: return rng.randf()


## Each slot's row holds these odds and draws land on it.
func odds_per_slot() -> void:
	var expected: Array[Dictionary] = [
		{"normal": 85, "sparkle": 15}, {"normal": 85, "sparkle": 15}, {"normal": 85, "sparkle": 15},
		{"sparkle": 70, "shiny": 30}, {"shiny": 70, "fullart": 20, "rainbow": 7, "gold": 3},
	]
	check(PackPrints.SLOT_WEIGHTS == expected, "the odds per slot are as expected")
	var rng: Callable = seeded()
	for slot: int in expected.size():
		var counts: Dictionary[String, int] = {}
		for i: int in DRAWS:
			var version: String = PackPrints.draw(expected[slot], rng)
			counts[version] = counts.get(version, 0) + 1
		for version: String in PackPrints.VERSIONS:
			var percent: float = 100.0 * counts.get(version, 0) / DRAWS
			check(absf(percent - float(expected[slot].get(version, 0))) <= 1.0,
					"slot %d: %s is %d%% (got %.2f%%)" % [slot + 1, version, expected[slot].get(version, 0), percent])
	check(PackPrints.draw(expected[4], func() -> float: return 1.0) == "gold", "a roll on the very top gives the row's last version")


## roll() draws each card from its own slot's row.
func each_card_of_a_pack_has_its_slot_odds() -> void:
	var rng: Callable = seeded()
	var counts: Array[Dictionary] = [{}, {}, {}, {}, {}]
	for i: int in DRAWS:
		var versions: PackedStringArray = PackPrints.roll(rng)
		for k: int in versions.size():
			counts[k][versions[k]] = counts[k].get(versions[k], 0) + 1
	for k: int in PACK_SHARES.size():
		for version: String in PackPrints.VERSIONS:
			var percent: float = 100.0 * counts[k].get(version, 0) / DRAWS
			check(absf(percent - float(PACK_SHARES[k].get(version, 0.0))) <= 1.0,
					"card %d of a pack: %s %.2f%% (got %.2f%%)" % [k + 1, version, PACK_SHARES[k].get(version, 0.0), percent])


func packs_come_plainest_first() -> void:
	var rng: Callable = seeded()
	var unsorted: int = 0
	var no_shine: int = 0
	for i: int in 2000:
		var versions: PackedStringArray = PackPrints.roll(rng)
		for k: int in range(1, versions.size()):
			if PackPrints.rank(versions[k]) < PackPrints.rank(versions[k - 1]):
				unsorted += 1
		if versions.size() != PackRules.PACK_SIZE or PackPrints.rank(versions[4]) < PackPrints.rank("shiny"):
			no_shine += 1
	check(unsorted == 0, "a pack's versions come plainest first")
	check(no_shine == 0, "every pack of 5 ends in a Shiny or better (%d did not)" % no_shine)


func every_card_is_complete() -> void:
	var titans: GameTitans = GameTitans.of(root)
	var all: Array[GameTitans.Titan] = titans.all()
	var card := CardView.new()
	root.add_child(card)
	for n: int in all.size():
		var t: GameTitans.Titan = all[n]
		for version: String in PackPrints.VERSIONS:
			card.show_titan(t, version, n + 1, all.size())
			check(card.art != null and card.world != null, "%s has its cut-out and its world" % t.id)
			check(card.text_height() <= card.text_box().size.y - 4.0,
					"%s (%s): the words fit the box (%.0f in %.0f)" % [t.id, version, card.text_height(), card.text_box().size.y])
			check(card.text_sizes().y >= CardView.LORE_SIZE - 2, "%s (%s): the lore stays readable (size %d)" % [t.id, version, card.text_sizes().y])
			check(card.is_full_art() == (version == "fullart" or version == "rainbow"), "%s is full art only for Full Art and Rainbow" % version)
	card.show_titan(titans.get_titan("blazehound"), "gold", 2, 39)
	check(card.ribbon_left() == "Fire titan" and card.ribbon_right() == "No. 002", "the ribbon says the type and number")
	var lab := CardView.new()
	lab.show_titan(GameTitans.of(root).fusions()[0], "normal", 0, 39)
	check(lab.ribbon_right() == "Fusion" and lab.footer_left() == "Fusion Lab", "a fused titan's card has no number (%s, %s)" % [lab.ribbon_right(), lab.footer_left()])
	lab.free()
	check(card.footer_left() == "First Roar 002/039" and card.footer_right() == "Gold", "the footer says the set and the version")
	card.show_titan(titans.get_titan("bubbo"), "nonsense")
	check(card.version == "normal", "an unknown version is Normal")
	for type: String in GameTheme.TYPE_COLORS:
		check(ResourceLoader.exists("res://assets/pack/gem-%s.png" % type), "there is a gem for %s" % type)
	card.queue_free()
