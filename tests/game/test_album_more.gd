extends GameTest
## What the second sheet can tell from the file, and the very change that earns each sticker.

var kit := PlayersKit.new("album-more")
var save: GameSave
var titans: GameTitans


func run() -> void:
	kit.start()
	save = GameSave.of(root)
	titans = GameTitans.of(root)
	earlier()
	the_quests()
	at_the_counter()
	the_lab()
	two_copies()
	kit.finish()


func fresh() -> Party:
	kit.clear()
	save.use_file(kit.first())
	return Party.open(save, titans)


func again() -> Party:
	save.load_game()
	return Party.open(save, titans)


func earlier() -> void:
	var p: Party = fresh()
	check(p.album.stickers.is_empty() and p.persist() == OK, "a blank book")
	var data: Dictionary = save.get_field("album")
	check(not data.has("buddy_steps") and not data.has("rematches"), "no counts for things never done")
	save.set_field("flags", TamerAlbum.GUARDIANS + ["rematch_first_1", "rematch_tide_1"])
	save.set_field("quests", {"done": {"gray-egg": ["started", "nest", "den", "open", "egg", "back", "hatched", "done"]}})
	save.set_field("daycare", {"titans": [{"fighter": {"uid": "guest", "id": "driplet", "dark": true}, "xp": BattleRules.XP_PER_LEVEL}]})
	for mix: GameTitans.Titan in titans.fusions():
		save.add_titan(mix.id)
	check(save.save_game() == OK, "a save from before the second sheet")
	p = again()
	for id: String in TamerAlbum.GUARDIANS + ["guardians", "quests1", "daycare", "daycare_level", "night", "night_catch", "mix4", "mix8", "rematch1"]:
		check(p.album.stickers.get(id) == TamerAlbum.EARLIER, "the file already had " + id)
	check(p.album.counts["rematches"] == 2 and p.persist() == OK and again().album.counts["rematches"] == 2, "the prizes count once")
	save.set_field("album", {"stickers": {"trade": "Earlier"}, "rematches": -1, "buddy_steps": "lots"})
	p = Party.open(save, titans)
	check(not p.album.stickers.has("night_catch") and not p.album.stickers.has("buddy"), "no guess for a trade or bad counts")


func the_quests() -> void:
	var p: Party = fresh()
	var book: QuestBook = StoryBook.shared().quests
	p.set_flag("quest.gray-egg.started")
	p.set_flag("quest.later.done")
	check(p.persist() == OK and not p.album.stickers.has("quests1"), "neither started nor unknown is solved")
	var solved: int = 0
	for id: String in book.quests:
		p.set_flag(QuestLog.flag_of(id, QuestLog.STARTED))
		for part: Dictionary in book.quests[id]["parts"]:
			for step: Dictionary in part["steps"]:
				p.set_flag(step["until"])
		solved += 1
		check(p.persist() == OK and p.album.stickers.has("quests1"), "first quest")
		check(p.album.stickers.has("quests5") == (solved >= 5), "five quests")
		check(p.album.stickers.has("quests_all") == (solved == book.quests.size()), "all quests")
		check(p.album.stickers.has("hush") == book.is_done("last-egg", p.quests), "only the last egg ends the Hush")


func at_the_counter() -> void:
	var p: Party = fresh()
	p.coins = 5000
	p.fighters[0].level = 10
	var guest: Fighter = Fighter.make(titans, "vinelet", 1)
	p.fighters.append(guest)
	check(p.persist() == OK, "ready to shop")
	var real: Callable = save.copy_file
	save.copy_file = func(_from: String, _to: String) -> Error: return ERR_FILE_CANT_WRITE
	check(Wardrobe.buy(p, "trail-cap") == Wardrobe.NOT_SAVED, "a hat that could not be bought")
	check(Daycare.bring(p, guest.uid) == Daycare.NOT_SAVED, "a stay that could not be written")
	save.copy_file = real
	check(p.persist() == OK and again().album.stickers.is_empty(), "neither gave a sticker")
	p = again()
	for id: String in ["shirt-sea", "trail-cap", "trousers-sand", "pack-sky", "shoes-red", "jacket-blue"]:
		check(Wardrobe.buy(p, id).is_empty() and p.album.stickers.has("clothes"), "bought " + id)
		check(p.album.stickers.has("hat") == (id != "shirt-sea"), "only a hat")
		check(p.album.stickers.has("outfit") == (id == "jacket-blue"), "all six pieces on")
	check(Wardrobe.wear(p, "hat", "") and again().album.stickers.has("outfit"), "the hat can come off")
	check(Daycare.bring(p, guest.uid).is_empty() and p.album.stickers.has("daycare"), "a first stay")
	p.daycare.walked(p, Daycare.METRES_AN_XP * (BattleRules.XP_PER_LEVEL - 1))
	check(p.persist() == OK and not p.album.stickers.has("daycare_level"), "one XP short")
	p.daycare.won_fight(p)
	check(Daycare.pick_up(p, guest.uid).levels == 1 and again().album.stickers.has("daycare_level"), "a level even if picked up at once")


func the_lab() -> void:
	var p: Party = fresh()
	p.badges.append("first")
	p.coins = 5000
	var made: int = 0
	for mix: GameTitans.Titan in titans.fusions():
		for id: String in mix.fused_from:
			if not FusionRules.has(p, id):
				p.fighters.append(Fighter.make(titans, id, 10))
		check(FusionRules.make(p, mix) != null, "made " + mix.id)
		made += 1
		check(p.album.stickers.has("mix4") == (made >= 4) and p.album.stickers.has("mix8") == (made >= 8), "one card for each mix")


func two_copies() -> void:
	var p: Party = fresh()
	var other := GameSave.new()
	other.use_file(kit.first())
	var q: Party = Party.open(other, titans)
	p.album.counts["rematches"] = 9
	p.album.counts["buddy_steps"] = 499
	q.album.counts["rematches"] = 1
	q.album.counts["buddy_steps"] = 1
	check(p.persist() == OK and not p.album.stickers.has("rematch10") and not p.album.stickers.has("buddy"), "one of each short")
	check(q.persist() == OK, "the second copy writes")
	var book: TamerAlbum = again().album
	check(book.stickers.has("rematch10") and book.stickers.has("buddy"), "the last win and the last step")
	other.free()
