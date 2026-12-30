extends GameTest
## The Album belongs to a player (GamePlayers): a new game starts with an empty one, what the second player earns never
## shows in the first one's, and both are whole after changing back and forth. Made-up files only.


func run() -> void:
	var kit := PlayersKit.new("album")
	var save: GameSave = GameSave.of(root)
	var titans: GameTitans = GameTitans.of(root)
	kit.start()
	kit.write("save.json", PlayersKit.save_text("Zorb", ["first", "tide"], 50))
	save.use_file(kit.first())
	var one: Party = Party.open(save, titans)
	one.album.counts["packs"] = 12
	check(one.persist() == OK and one.album.stickers.has("tide") and one.album.stickers.has("packs10"), "the first player has stickers")
	var before: String = kit.text("save.json")
	check(GamePlayers.start_new(save) == OK, "a new game")
	var two: Party = Party.open(save, titans)
	check(two.album.stickers.is_empty() and two.album.counts["packs"] == 0, "its Album is empty")
	two.album.counts["wins"] = 1
	check(two.persist() == OK and two.album.stickers.keys() == ["wins1"], "the second player's first sticker")
	check(kit.text("save.json") == before, "the first player's file is untouched")
	check(GamePlayers.change_to(save, 1) == OK, "back to the first player")
	one = Party.open(save, titans)
	check(one.album.counts["packs"] == 12 and one.album.counts["wins"] == 2 and one.album.stickers.has("tide"), "whose Album is whole")
	check(GamePlayers.change_to(save, 2) == OK, "and to the second again")
	check(Party.open(save, titans).album.stickers.keys() == ["wins1"], "whose Album is whole too")
	kit.finish()
