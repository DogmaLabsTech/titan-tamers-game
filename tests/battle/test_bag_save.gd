extends GameTest
## The bag and story flags in the save (Party: "bag", "flags"): saves from before load with an empty
## bag and no flags, keep everything they had after a write and only gain fields; the bag and flags
## read back; bad values do no harm; two copies of the game writing the save lose no item or flag.
## Made-up saves only, never the player's.

## Saves as today's game writes them: only cards; with a fight played; with the first badge and
## unknown fields; with fields of a newer game.
const OLD_SAVES: Dictionary[String, String] = {
	"cards only": '{\n\t"titans": [\n\t\t{\n\t\t\t"id": "bubbo",\n\t\t\t"nickname": "Blub"\n\t\t}\n\t],\n\t"version": 1\n}\n',
	"fighters and coins": '{"version": 1, "titans": [], "coins": 35, "balls": 2, "badges": [], "fighters": [{"uid": "starter", "id": "cinderpup", "nickname": "", "level": 5, "xp": 10, "hurt": 3}]}',
	"first badge and unknown fields": '{"version": 1, "mystery": {"keep": [1, 2]}, "titans": [{"id": "zaplet", "nickname": "", "card_version": "gold", "later": true}, "junk"], "coins": 410, "balls": 0, "badges": ["first"], "fighters": [{"uid": "a", "id": "blazehound", "level": 9, "hurt": 0, "aura": "red"}, {"uid": "b", "id": "from-a-newer-game"}]}',
	"no coins but badges": '{"version": 1, "titans": [], "badges": ["first"], "notes": "hi"}',
}

var file: String


func run() -> void:
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/bag-save.json" % checkout
	for label: String in OLD_SAVES:
		old_save_keeps_everything(label, OLD_SAVES[label])
	the_bag_and_flags_read_back()
	bad_values_do_no_harm()
	two_copies_lose_nothing()
	clear()


func clear() -> void:
	for suffix: String in ["", ".bak", ".tmp", ".damaged"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)


func write(text: String) -> void:
	clear()
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var out: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	out.store_string(text)
	out.close()


func open() -> Party:
	var save: GameSave = GameSave.of(root)
	save.use_file(file)
	return Party.open(save, GameTitans.of(root))


func on_disk() -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string(file))


func old_save_keeps_everything(label: String, text: String) -> void:
	write(text)
	var party: Party = open()
	check(party.bag.is_empty() and party.flags.is_empty(), "%s: an empty bag and no flags" % label)
	check(FileAccess.get_file_as_string(file) == text, "%s: opening writes nothing" % label)
	var before: Dictionary = JSON.parse_string(text)
	# A write with nothing new in the bag adds no bag or flags field.
	check(party.persist() == OK, "%s: writes" % label)
	var plain: Dictionary = on_disk()
	check(not plain.has("bag") and not plain.has("flags"), "%s: no empty bag or flags field" % label)
	party.add_item(GameItems.POTION, 2)
	party.set_flag("got-first-balls")
	check(party.persist() == OK, "%s: writes with an item and a flag" % label)
	var after: Dictionary = on_disk()
	for key: String in before:
		check(after.get(key) == before[key] or key in ["fighters", "coins", "balls", "badges"] and _same_meaning(key, before[key], after.get(key)),
				"%s: the old %s keeps its meaning (%s -> %s)" % [label, key, before[key], after.get(key)])
	var bag: Variant = after.get("bag")
	check(bag is Dictionary and (bag as Dictionary).size() == 1 and (bag as Dictionary).get("potion") == 2 and after.get("flags") == ["got-first-balls"], "%s: the bag and flag are added (%s %s)" % [label, after.get("bag"), after.get("flags")])
	var again: Party = open()
	check(again.item_count(GameItems.POTION) == 2 and again.has_flag("got-first-balls"), "%s: they read back" % label)
	check(again.badges == party.badges and again.coins == party.coins and again.balls == party.balls, "%s: badges, coins and balls read back" % label)


## Fighters come back with every field they had (the party writes all its fields); badges, coins and
## balls stay as they were.
func _same_meaning(key: String, was: Variant, now: Variant) -> bool:
	if key != "fighters":
		return was == now
	if not was is Array or not now is Array or (was as Array).size() != (now as Array).size():
		return false
	for i: int in (was as Array).size():
		var a: Variant = (was as Array)[i]
		var b: Variant = (now as Array)[i]
		if not a is Dictionary or not b is Dictionary:
			if a != b:
				return false
			continue
		for field: Variant in a:
			if (b as Dictionary).get(field) != (a as Dictionary)[field]:
				return false
	return true


func the_bag_and_flags_read_back() -> void:
	write('{"version": 1, "titans": []}')
	var party: Party = open()
	party.coins = 2000
	check(party.buy(GameItems.BIG_POTION, 2) and party.buy(GameItems.LUCKY_CHARM) and party.buy(GameItems.TAMER_BALL, 3), "buys")
	party.set_flag("beat-juno-1")
	check(party.persist() == OK, "writes")
	var again: Party = open()
	check(again.coins == 2000 - 600 - 300 - 300, "the coins paid (%d)" % again.coins)
	check(again.item_count(GameItems.BIG_POTION) == 2 and again.item_count(GameItems.LUCKY_CHARM) == 1, "the items")
	check(again.balls == BattleRules.START_BALLS + 3 and not on_disk()["bag"].has(GameItems.TAMER_BALL), "the balls in balls, not in the bag")
	check(again.has_flag("beat-juno-1") and not again.has_flag("beat-juno-2"), "the flag")


func bad_values_do_no_harm() -> void:
	write('{"version": 1, "titans": [], "bag": {"potion": "lots", "big-potion": -3, "wake-up-berry": 2, "from-later": 4}, "flags": ["a", 7, "a", null]}')
	var party: Party = open()
	check(party.item_count(GameItems.POTION) == 0 and party.item_count(GameItems.BIG_POTION) == 0, "counts that are not usable are none")
	check(party.item_count(GameItems.WAKE_UP_BERRY) == 2 and party.item_count("from-later") == 4, "good counts load, even of items this game does not know")
	check(party.flags == (["a"] as Array[String]), "flags that are text load once")
	party.add_item(GameItems.POTION)
	party.persist()
	var after: Dictionary = on_disk()
	check(after["bag"].get("from-later") == 4.0 and after["bag"].get("wake-up-berry") == 2.0, "the unknown item is kept (%s)" % [after["bag"]])
	check(after["bag"].get("potion") == 1.0, "an unusable count is replaced by what the player has now")
	check(after["bag"].get("big-potion") == -3.0, "a count below one is written back as it was (%s)" % [after["bag"]])
	check((after["flags"] as Array).has(7.0) and (after["flags"] as Array).has(null), "flag entries it cannot read are kept")
	write('{"version": 1, "titans": [], "bag": [1, 2], "flags": "oops"}')
	party = open()
	check(party.bag.is_empty() and party.flags.is_empty(), "a bag or flags of the wrong kind read as none")
	party.coins = 7
	party.persist()
	after = on_disk()
	check(after["bag"] == [1.0, 2.0] and after["flags"] == "oops", "and are written back as they were while there is nothing to put there (%s %s)" % [after["bag"], after["flags"]])
	party = open()
	party.add_item(GameItems.POTION)
	party.persist()
	after = on_disk()
	check(after["bag"] is Dictionary and int(after["bag"]["potion"]) == 1 and after["flags"] == "oops", "an item replaces the broken bag; the flags stay as they were")


func two_copies_lose_nothing() -> void:
	write('{"version": 1, "titans": []}')
	var party: Party = open()
	party.add_item(GameItems.POTION, 3)
	party.add_item(GameItems.WAKE_UP_BERRY, 1)
	party.set_flag("mine-before")
	check(party.persist() == OK, "this copy writes first")
	# The other copy, playing too: used a potion, bought a charm, and passed a story moment.
	var theirs := '{"version": 1, "titans": [], "coins": 50, "balls": 5, "badges": [], "fighters": [], "bag": {"potion": 2, "wake-up-berry": 1, "lucky-charm": 1}, "flags": ["mine-before", "theirs"]}'
	var out: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	out.store_string(theirs)
	out.close()
	# Meanwhile this copy used the berry, got two big potions and passed another moment.
	check(party.take_item(GameItems.WAKE_UP_BERRY), "this copy uses its berry")
	party.add_item(GameItems.BIG_POTION, 2)
	party.set_flag("mine-after")
	check(party.persist() == OK, "it writes after reading the other copy's file")
	var again: Party = open()
	check(again.item_count(GameItems.POTION) == 2, "their used potion stays used (%d)" % again.item_count(GameItems.POTION))
	check(again.item_count(GameItems.WAKE_UP_BERRY) == 0, "our used berry stays used (%d)" % again.item_count(GameItems.WAKE_UP_BERRY))
	check(again.item_count(GameItems.LUCKY_CHARM) == 1 and again.item_count(GameItems.BIG_POTION) == 2, "their charm and our big potions are both kept")
	check(again.has_flag("mine-before") and again.has_flag("mine-after") and again.has_flag("theirs"), "every flag from both copies (%s)" % [again.flags])
	for id: String in GameItems.ORDER:
		check(again.item_count(id) >= 0, "no %s count below zero" % id)
