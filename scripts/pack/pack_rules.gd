class_name PackRules
extends RefCounted
## What is inside a pack: 5 cards, each common 70%, rare 22%, epic 7%, legendary 1%,
## picked evenly among the titans of that rarity that may come from packs (`in_packs` in
## data/titans.json). The pity rule: when all five come up common, the last card is drawn again from
## rare, epic and legendary (22:7:1), so the last card of a bad pack is always the good one.
## Pure: every random number comes from `rng`, a Callable returning a float in [0, 1), so tests
## can seed it or script it.

const PACK_SIZE: int = 5
const RARITIES: PackedStringArray = ["common", "rare", "epic", "legendary"]
## Per-card odds in percent; they add up to 100.
const WEIGHTS: Dictionary[String, int] = {"common": 70, "rare": 22, "epic": 7, "legendary": 1}


## The titans packs may hold, by rarity, in Titan-dex order.
static func pool_from(titans: Array[GameTitans.Titan]) -> Dictionary[String, PackedStringArray]:
	var pool: Dictionary[String, PackedStringArray] = {}
	for rarity: String in RARITIES:
		pool[rarity] = PackedStringArray()
	for t: GameTitans.Titan in titans:
		if t.in_packs and pool.has(t.rarity):
			# A PackedStringArray is copied on read, so append to the copy and put it back.
			var ids: PackedStringArray = pool[t.rarity]
			ids.append(t.id)
			pool[t.rarity] = ids
	return pool


## Why this pool cannot fill a pack (a rarity with no titans), or "" when it can.
static func pool_problem(pool: Dictionary[String, PackedStringArray]) -> String:
	for rarity: String in RARITIES:
		if pool.get(rarity, PackedStringArray()).is_empty():
			return "no %s titans can come from packs" % rarity
	return ""


## One card's rarity with the given odds (the standard ones unless told otherwise).
static func draw_rarity(rng: Callable, weights: Dictionary[String, int] = WEIGHTS) -> String:
	var total: int = 0
	for rarity: String in RARITIES:
		total += weights[rarity]
	var roll: float = float(rng.call()) * total
	for rarity: String in RARITIES:
		roll -= weights[rarity]
		if roll < 0.0:
			return rarity
	# Only when the roll lands exactly on the total (a float edge).
	return RARITIES[RARITIES.size() - 1]


## One titan of this rarity, each equally likely.
static func draw_titan(rarity: String, pool: Dictionary[String, PackedStringArray], rng: Callable) -> String:
	var ids: PackedStringArray = pool[rarity]
	return ids[mini(int(float(rng.call()) * ids.size()), ids.size() - 1)]


## A pack: 5 titan ids. Empty (with a warning) when the pool lacks a rarity, never a short pack.
static func open(pool: Dictionary[String, PackedStringArray], rng: Callable) -> PackedStringArray:
	var problem: String = pool_problem(pool)
	if not problem.is_empty():
		push_warning("PackRules: " + problem)
		return PackedStringArray()
	var rarities: PackedStringArray = []
	for i: int in PACK_SIZE:
		rarities.append(draw_rarity(rng))
	if rarest(rarities) == "common":
		var no_common: Dictionary[String, int] = WEIGHTS.duplicate()
		no_common["common"] = 0
		rarities[PACK_SIZE - 1] = draw_rarity(rng, no_common)
	var ids: PackedStringArray = []
	for rarity: String in rarities:
		ids.append(draw_titan(rarity, pool, rng))
	return ids


## 0 for common up to 3 for legendary (-1 for anything else).
static func rank(rarity: String) -> int:
	return RARITIES.find(rarity)


## The rarest of these rarities; common for none.
static func rarest(rarities: PackedStringArray) -> String:
	var best: int = 0
	for rarity: String in rarities:
		best = maxi(best, rank(rarity))
	return RARITIES[best]
