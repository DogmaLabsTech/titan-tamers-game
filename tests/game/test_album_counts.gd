extends PackTest
## Things that change the Album. The pack test's file and swipe, the same turns as a
## fight, a mix at the lab and a trade that does or does not finish.

var save: GameSave
var titans: GameTitans
var file: String


func run() -> void:
	file = save_file("album-counts")
	save = GameSave.of(root)
	titans = GameTitans.of(root)
	fights()
	a_trade_and_a_mix()
	the_island()
	the_star_gates()
	more_kinds()
	two_copies()
	bad_fields()
	await the_packs()
	clear_save(file)


func fresh() -> Party:
	use_save_with_coins(file)
	return Party.open(save, titans)


func again() -> TamerAlbum:
	save.load_game()
	return Party.open(save, titans).album


func wild(p: Party) -> Battle:
	return Battle.start(p, [Fighter.make(titans, "vinelet", 2)], false, 3)


func fights() -> void:
	var p: Party = fresh()
	var b: Battle = wild(p)
	b.run_away()
	check(p.persist() == OK and p.album.stickers.is_empty(), "a starter and running away give no stickers")
	b = wild(p)
	b.phase = Battle.Phase.ENEMY
	b.foe_turn()
	b.foe_answers = 0.0
	b.dodge(0.05)
	check(p.album.stickers.has("counter"), "a late press counters")
	b = wild(p)
	b.foe().take(b.foe().max_hp() - 1)
	check(b.throw_ball(), "throw at the tired titan")
	b.rng.seed = 1
	check(b.land_calm(1.0), "catch it")
	check(p.persist() == OK and p.persist() == OK, "both the catch and the end card write")
	var book: TamerAlbum = again()
	check(book.counts["catches"] == 1 and book.counts["wins"] == 0, "one catch, no extra win")
	check(book.stickers.has("catch1") and not book.stickers.has("catch10"), "first catch only")
	p.album.counts["wins"] = 9
	p.fighters[0].xp = BattleRules.XP_PER_LEVEL - 1
	p.fighters[0].level = p.fighters[0].species.evolves_at_level - 1
	b = Battle.start(p, [Fighter.make(titans, "vinelet", 1)], true)
	b.foe().take(b.foe().max_hp() - 1)
	b.play(0)
	check(b.outcome == "badge" and p.persist() == OK, "win the gym and grow")
	book = again()
	check(book.counts["wins"] == 10 and book.stickers.has("wins10") and not book.stickers.has("wins50"), "the gym is one win")
	check(book.stickers.has("grow") and book.stickers.has("first"), "the evolution and the badge")
	var coins: int = p.coins
	b = Battle.start(p, [Fighter.make(titans, "vinelet", 1)], true)
	b.foe().take(b.foe().max_hp() - 1)
	b.play(0)
	check(b.had_badge and p.coins == coins + BattleRules.REMATCH_COINS, "the rematch pays its smaller prize")
	check(p.persist() == OK and again().counts["wins"] == 11, "one more win for the rematch")
	p.album.counts["wins"] = 49
	p.balls = 0
	b = wild(p)
	b.foe().take(b.foe().max_hp() - 1)
	b.play(0)
	p.persist()
	check(again().stickers.has("wins50"), "fifty wins")


func a_trade_and_a_mix() -> void:
	var p: Party = fresh()
	p.badges.append("first")
	for id: String in ["driplet", "magmite"]:
		p.fighters.append(Fighter.make(titans, id, 5))
	check(FusionRules.make(p, titans.get_titan("sizzlet")) != null, "a mix at the lab")
	var book: TamerAlbum = again()
	check(book.stickers.has("fusion") and book.counts["packs"] == 0 and book.counts["catches"] == 0,
			"the mix and its card are neither a catch nor a pack")
	var trade: TradeBook = TradeBook.open(p)
	var get_one: Dictionary = TradeBook.wire_fighter(Fighter.make(titans, "sparkit", 5))
	var uid: String = p.fighters[1].uid
	var id: String = trade.new_trade_id()
	check(trade.hold(id, "Friend", "a".repeat(64), "b".repeat(64), uid, get_one) == OK, "one on hold")
	check(trade.end_hold(id, false) == OK and not again().stickers.has("trade"), "a cancelled trade gives nothing")
	check(trade.swap(trade.new_trade_id(), uid, get_one) == OK and again().stickers.has("trade"), "a finished trade")
	check(again().counts["catches"] == 0, "a trade is not a catch")


func the_island() -> void:
	var p: Party = fresh()
	for t: GameTitans.Titan in titans.all().slice(0, 30):
		p.kinds_had[t.id] = true
	for id: String in GameGyms.ORDER:
		p.badges.append(id)
	p.set_flag("game_complete")
	p.persist()
	var book: TamerAlbum = again()
	for id: String in ["kinds5", "kinds15", "kinds30", "first", "tide", "ember", "gale", "star", "towns", "ending"]:
		check(book.stickers.has(id), "in the file: " + id)
	check(not book.stickers.has("gate"), "opening the gate is not going through it")
	p.set_flag("hollow_found")
	p.persist()
	check(again().stickers.has("gate"), "the hollow was found")


func the_star_gates() -> void:
	for flag: String in ["hollow_found", "cove_found", "deep_found", "shelf_found", "garden_found"]:
		var p: Party = fresh()
		p.set_flag(flag)
		check(p.persist() == OK and again().stickers.get("gate") == Time.get_date_string_from_system(),
				"Star traveller on the first visit: " + flag)
		fresh()
		save.set_field("flags", ["game_complete", flag])
		check(Party.open(save, titans).album.stickers.get("gate") == TamerAlbum.EARLIER,
				"back home on a save from before the Album: " + flag)


func more_kinds() -> void:
	var p: Party = fresh()
	p.badges.append("first")
	for id: String in ["chugbug", "skarn", "obsidraan"]:
		p.fighters.append(Fighter.make(titans, id, 5))
	check(p.persist() == OK and not again().stickers.has("kinds5"), "four kinds with the starter")
	check(FusionRules.make(p, titans.get_titan("voidgryph")) != null, "make Voidgryph")
	var book: TamerAlbum = again()
	check(book.stickers.has("fusion") and book.stickers.has("legend") and book.stickers.has("kinds5"),
			"the fifth kind is a mix with a legendary card")
	check(book.counts["catches"] == 0 and book.counts["packs"] == 0, "no extra catch or pack")
	fresh()
	for mix: GameTitans.Titan in titans.fusions():
		save.add_titan(mix.id)
	book = Party.open(save, titans).album
	check(book.stickers.get("fusion") == TamerAlbum.EARLIER and book.counts["packs"] == 0,
			"an old binder full of mixes proves a fusion even without the fighters")


func two_copies() -> void:
	var p: Party = fresh()
	var second := GameSave.new()
	second.use_file(file)
	var q: Party = Party.open(second, titans)
	p.album.counts["wins"] = 7
	q.album.counts["wins"] = 3
	q.album.counts["steps"] = 15
	p.album.earn("counter")
	check(p.persist() == OK and q.persist() == OK, "both copies write")
	var book: TamerAlbum = again()
	check(book.counts["wins"] == 10 and book.counts["steps"] == 15 and book.stickers.has("wins10")
			and book.stickers.has("counter"), "the two parts add up to ten and both stickers stay")
	second.free()


func bad_fields() -> void:
	fresh()
	save.set_field("album", {"wins": "lots", "packs": -5, "steps": [], "stickers": {"first": 3, "grow": "2026-99-99"}, "later": 4})
	var p: Party = Party.open(save, titans)
	check(p.album.counts["wins"] == 0 and p.album.counts["packs"] == 0 and p.album.stickers.is_empty(), "bad fields do no harm")
	p.persist()
	check(save.get_field("album").get("later") == 4, "an unknown field stays")


func the_packs() -> void:
	var p: Party = fresh()
	p.album.counts["packs"] = 9
	p.persist()
	var copy: Callable = save.copy_file
	save.copy_file = func(_from: String, _to: String) -> Error: return ERR_FILE_CANT_WRITE
	check(PackOpening.buy(save, titans, LEGENDARY_PULL) != OK, "a failed write")
	save.copy_file = copy
	check(again().counts["packs"] == 9 and not again().stickers.has("legend"), "no pack or legendary sticker for it")
	var screen: PackScreen = await open_pack_screen(LEGENDARY_PULL)
	await rip_by_swipe(screen)
	var book: TamerAlbum = again()
	check(book.counts["packs"] == 10 and book.stickers.has("packs10") and not book.stickers.has("packs50"), "one swipe is one pack")
	check(book.stickers.has("legend") and book.stickers.has("kinds5"), "the legendary card and five kinds in the same write")
	check(book.counts["catches"] == 0, "cards do not count as catches")
	screen.skip_build_up()
	for i: int in 6:
		await uncover(screen)
	await wait_frames(3)
	check(screen.stage == PackScreen.Stage.DONE and screen.has_node("StickerNote"), "the note waits for the cards")
	await GameRouter.of(root).go(GameRouter.MENU)
	await settle()
	p = Party.open(save, titans)
	p.album.counts["packs"] = 49
	p.persist()
	check(PackOpening.buy(save, titans, COMMON_PULL) == OK and again().stickers.has("packs50"), "fifty packs")
