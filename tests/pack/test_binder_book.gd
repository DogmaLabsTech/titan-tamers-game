extends PackTest
## What the card binder knows (BinderBook), on made-up saves: the slots (every pack titan in
## Titan-dex order, plus a card of a titan that never comes from packs), the counts with doubles,
## the versions, the pages, and the new list (added by a pack in its own write, taken off when seen;
## a save without the field gains nothing). A save file of its own, never the player's.


func run() -> void:
	var save: GameSave = GameSave.of(root)
	var titans: GameTitans = GameTitans.of(root)
	var file: String = save_file("binder-book")
	slots_and_counts(save, titans, file)
	the_new_list(save, file)
	a_pack_marks_its_cards_new(save, titans, file)
	clear_save(file)


func write(file: String, text: String) -> void:
	clear_save(file)
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var out: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	out.store_string(text)
	out.close()


func pack_ids(titans: GameTitans) -> PackedStringArray:
	var ids: PackedStringArray = []
	for t: GameTitans.Titan in titans.all():
		if t.in_packs:
			ids.append(t.id)
	return ids


func not_in_packs(titans: GameTitans) -> String:
	for t: GameTitans.Titan in titans.all():
		if not t.in_packs:
			return t.id
	return ""


func slots_and_counts(save: GameSave, titans: GameTitans, file: String) -> void:
	var packs: PackedStringArray = pack_ids(titans)
	var odd: String = not_in_packs(titans)
	check(not odd.is_empty(), "the data has a titan that never comes from packs")
	write(file, '{"version": 1, "titans": []}')
	save.use_file(file)
	var slots: Array[GameTitans.Titan] = BinderBook.slots(titans, save)
	var ids: PackedStringArray = []
	for t: GameTitans.Titan in slots:
		ids.append(t.id)
	check(ids == packs, "an empty binder has one slot per pack titan, in Titan-dex order")
	check(BinderBook.collected(slots, BinderBook.counts(save)) == 0, "and none collected")
	check(BinderBook.page_count(slots.size()) == ceili(packs.size() / 10.0), "%d slots fill %d pages" % [slots.size(), BinderBook.page_count(slots.size())])
	check(BinderBook.page_count(0) == 1, "no slots still makes one page")
	check(BinderBook.page_slots(slots, 1).size() == mini(10, packs.size() - 10), "the second page holds the rest")
	write(file, '{"version": 1, "titans": [{"id": "%s", "nickname": ""}, {"id": "%s", "nickname": "", "card_version": "gold"}, {"id": "%s", "nickname": "Zorb"}, {"id": "%s", "nickname": "", "card_version": "sparkle"}, {"id": "%s", "nickname": ""}, {"id": "nobodyknows", "nickname": ""}]}' % [packs[0], packs[0], packs[0], packs[1], odd])
	save.use_file(file)
	var counts: Dictionary[String, int] = BinderBook.counts(save)
	check(counts.get(packs[0]) == 3 and counts.get(packs[1]) == 1 and counts.get(odd) == 1, "doubles are counted (%s)" % [counts])
	slots = BinderBook.slots(titans, save)
	check(slots.size() == packs.size() + 1, "a card of a titan that never comes from packs gets a slot too")
	var places: Array[int] = []
	for t: GameTitans.Titan in slots:
		places.append(titans.all().find(t))
	var sorted_places: Array[int] = places.duplicate()
	sorted_places.sort()
	check(places == sorted_places and slots.has(titans.get_titan(odd)), "in its Titan-dex place")
	check(BinderBook.collected(slots, counts) == 3, "three titans collected")
	var looks: Dictionary[String, int] = BinderBook.versions_of(save, packs[0])
	check(looks.keys() == ["normal", "gold"] and looks["normal"] == 2, "the versions, plainest first (%s)" % [looks])
	check(BinderBook.best_version(save, packs[0]) == "gold" and BinderBook.best_version(save, packs[1]) == "sparkle", "the best version shows")
	check(BinderBook.best_version(save, "nothing") == "normal", "a titan with no card is Normal")


func the_new_list(save: GameSave, file: String) -> void:
	write(file, '{"version": 1, "titans": [{"id": "bubbo", "nickname": ""}], "badges": ["first"]}')
	save.use_file(file)
	check(BinderBook.new_ids(save).is_empty(), "an old save has nothing new")
	check(not BinderBook.mark_seen(save, ["bubbo"]), "seeing a card of an old save changes nothing")
	check(save.get_field(BinderBook.NEW_FIELD) == null, "and adds no field")
	BinderBook.add_new(save, ["bubbo", "zaplet", "bubbo"])
	check(save.get_field(BinderBook.NEW_FIELD) == ["bubbo", "zaplet"], "each new id once")
	check(BinderBook.mark_seen(save, ["bubbo"]), "seeing one takes it off")
	check(save.get_field(BinderBook.NEW_FIELD) == ["zaplet"], "the other stays new")
	check(not BinderBook.mark_seen(save, ["bubbo"]), "seeing it again changes nothing")
	save.set_field(BinderBook.NEW_FIELD, ["zaplet", 7, {"x": 1}])
	check(BinderBook.new_ids(save).keys() == ["zaplet"], "odd entries are not new cards")
	check(BinderBook.mark_seen(save, ["zaplet"]) and save.get_field(BinderBook.NEW_FIELD) == [7, {"x": 1}], "and are kept as they were")
	save.set_field(BinderBook.NEW_FIELD, "broken")
	check(BinderBook.new_ids(save).is_empty() and not BinderBook.mark_seen(save, ["zaplet"]), "a field that is not a list has nothing new and is left alone")


func a_pack_marks_its_cards_new(save: GameSave, titans: GameTitans, file: String) -> void:
	write(file, '{"version": 1, "titans": [{"id": "bubbo", "nickname": ""}], "coins": 100, "badges": ["first"], "mystery": {"keep": 1}}')
	save.use_file(file)
	check(PackOpening.buy(save, titans, COMMON_PULL) == OK, "a pack is bought")
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(file))
	check(data.get(BinderBook.NEW_FIELD) == Array(COMMON_PULL), "its cards are new in the same write (%s)" % [data.get(BinderBook.NEW_FIELD)])
	check(data.get("badges") == ["first"] and data.get("mystery") == {"keep": 1.0}, "the rest of the save is kept")
	check((data.get("titans") as Array).size() == 6, "the old card and the five new ones")
