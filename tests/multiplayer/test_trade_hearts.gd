extends "res://tests/multiplayer/test_trade.gd"
## The trade test's two saves and link, with hearts, a broken link and an older game.


func run() -> void:
	dir = "user://tests/%s/trade-hearts" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	start()
	desks[1].party.fighters[1].befriend(1537)
	desks[2].party.fighters[1].befriend(2500)
	await trade_until()
	await pump(func(m: Dictionary, _from: int) -> bool: return m["k"] == "commit")
	await meet_again()
	check(desks[1].party.fighters.back().friendship == 2500, "the starter's new titan has all five")
	check(desks[2].party.fighters.back().friendship == 1537, "the hold keeps even part of a heart")
	var f: Fighter = desks[1].party.fighters.back()
	for bad: Variant in [-1, 2501, 1.5, true, "3"]:
		var wire := TradeBook.wire_fighter(f)
		wire["friendship"] = bad
		check(TradeBook.clean_fighter(wire, desks[1].titans).is_empty(), "bad points refused")
	start()
	for peer: int in [1, 2]:
		desks[peer].party.fighters[1].befriend(1000)
	# A game from before hearts says nothing about them in its question or answer.
	check(desks[1].ask(2, DealDesk.TRADE) == "", "ask")
	await pump(func(m: Dictionary, _from: int) -> bool:
		m.erase("hearts")
		return false)
	desks[2].answer(true)
	await pump()
	desks[1].offer("a2")
	desks[2].offer("b2")
	await pump()
	for peer: int in [1, 2]:
		check(desks[peer].their_offer.size() == 4 and desks[peer].can_confirm(), "the old offer still works")
		desks[peer].confirm()
	await pump()
	expect_finished("old game")
	clear()
	for save: GameSave in saves:
		save.free()
