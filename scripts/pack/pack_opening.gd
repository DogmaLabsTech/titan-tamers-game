class_name PackOpening
extends RefCounted
## Buys a pulled pack: takes its price (GameItems.PACK_PRICE) off the player's coins and puts its
## cards into the collection in ONE save write, before any animation, so quitting mid-show
## never loses a card and a pack is never paid for without its cards, nor kept without being paid
## for. Each card becomes one titan in the save.
## The coins are the party's (Party, the save's "coins" field; a new player starts with enough for a pack).

## The result when the coins do not cover the pack (nothing is written). GameSave.save_game never
## gives ERR_UNAUTHORIZED, so it cannot be mistaken for a save error.
const TOO_FEW_COINS: Error = ERR_UNAUTHORIZED


## The player's coins as the loaded save has them.
static func coins(save: GameSave, titans: GameTitans) -> int:
	return Party.open(save, titans).coins


## Pays for the pack and keeps its cards in one write. When another copy of the game changed the
## file since it was read, it reads the file again and buys on top of that (the coins checked again).
## Returns OK, TOO_FEW_COINS, or the save's error. On anything but OK nothing is paid or kept: the
## save in memory is read again from the file, so no unpaid card or unbacked payment is left in it.
static func buy(save: GameSave, titans: GameTitans, ids: PackedStringArray, versions: PackedStringArray = [],
		price: int = GameItems.PACK_PRICE) -> Error:
	var looks: PackedStringArray = []
	for i: int in ids.size():
		looks.append(versions[i] if i < versions.size() else "normal")
	var result: Error = _pay_and_add(save, titans, ids, looks, price)
	if result == ERR_FILE_ALREADY_IN_USE:
		push_warning("PackOpening: the save changed on disk; reading it again and buying the pack on top of it")
		var reloaded: Error = save.load_game()
		if reloaded != OK:
			push_warning("PackOpening: reading the save again gave %s; buying on what loaded" % error_string(reloaded))
		result = _pay_and_add(save, titans, ids, looks, price)
	if result != OK:
		if result != TOO_FEW_COINS:
			push_warning("PackOpening: the pack could not be saved (%s); nothing was paid" % error_string(result))
			# Back to what the file holds: the payment and the cards were only in memory. The pack
			# screen is the only screen open then (the router replaces screens), so no other change
			# waits unsaved in the save; one an earlier write failed to keep was not on disk either.
			save.load_game()
	return result


static func _pay_and_add(save: GameSave, titans: GameTitans, ids: PackedStringArray, looks: PackedStringArray,
		price: int) -> Error:
	var party: Party = Party.open(save, titans)
	if party.coins < price:
		return TOO_FEW_COINS
	party.coins -= price
	party.put()
	for i: int in ids.size():
		save.add_titan(ids[i], "", looks[i])
		party.kinds_had[ids[i]] = true
	# One rip may open several packs.
	party.album.counts["packs"] += maxi(1, floori(float(ids.size()) / PackRules.PACK_SIZE))
	# The binder shows them as new until their page is seen.
	BinderBook.add_new(save, ids)
	return party.write()
