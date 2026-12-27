class_name GameItems
extends RefCounted
## The things a tamer can buy and carry, as data: change a price or an effect here and the shop, the
## bag in fights and the tests follow. The bag itself (how many of each the player has) is on Party:
## party.item_count(id), party.add_item(id, n), party.take_item(id, n). The Tamer Ball is one of
## these to buy, but its count stays in the save's own "balls" field (Party.balls).
##
## Each item: name, price (coins), what it does in words, its model (ItemModel id), and its effect:
##   "heal"  share: heals that share of a team titan's max health (not a worn-out one)
##   "wake"  share: a worn-out team titan gets up with that share of its health
##   "luck"  bonus: the next ball thrown this fight gets this much more catch chance (not in gyms)
##   "ball"  a Tamer Ball, for catching (thrown with the Ball button, never from the bag)

## A card pack's price, from the menu or from the shop (PackOpening.buy).
const PACK_PRICE: int = 20

const TAMER_BALL: String = "tamer-ball"
const POTION: String = "potion"
const BIG_POTION: String = "big-potion"
const WAKE_UP_BERRY: String = "wake-up-berry"
const LUCKY_CHARM: String = "lucky-charm"

## In the order the shop and the bag show them.
const ORDER: Array[String] = [TAMER_BALL, POTION, BIG_POTION, WAKE_UP_BERRY, LUCKY_CHARM]

const ITEMS: Dictionary[String, Dictionary] = {
	TAMER_BALL: {"name": "Tamer Ball", "price": 100, "effect": "ball", "says": "Catch a tired wild titan."},
	POTION: {"name": "Potion", "price": 150, "effect": "heal", "share": 0.3, "says": "Heals a titan a bit."},
	BIG_POTION: {"name": "Big Potion", "price": 300, "effect": "heal", "share": 0.7, "says": "Heals a titan a lot."},
	WAKE_UP_BERRY: {"name": "Wake-Up Berry", "price": 50, "effect": "wake", "share": 0.5, "says": "A worn-out titan gets up."},
	LUCKY_CHARM: {"name": "Lucky Charm", "price": 300, "effect": "luck", "bonus": 0.2, "says": "Your next throw catches better."},
}


static func has(id: String) -> bool:
	return ITEMS.has(id)


static func title(id: String) -> String:
	return str(ITEMS[id]["name"]) if ITEMS.has(id) else id


static func price(id: String) -> int:
	return int(ITEMS[id]["price"]) if ITEMS.has(id) else 0


static func effect(id: String) -> String:
	return str(ITEMS[id]["effect"]) if ITEMS.has(id) else ""


## The share (heal, wake) or bonus (luck) of the item's effect.
static func amount(id: String) -> float:
	if not ITEMS.has(id):
		return 0.0
	var item: Dictionary = ITEMS[id]
	return float(item.get("share", item.get("bonus", 0.0)))


static func says(id: String) -> String:
	return str(ITEMS[id]["says"]) if ITEMS.has(id) else ""


## The items that can be used from the bag in a fight (all but the ball), in shop order.
static func bag_items() -> Array[String]:
	return ORDER.filter(func(id: String) -> bool: return effect(id) != "ball")
