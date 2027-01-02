extends GameTest
## The pack rules: 5 cards, 70/22/7/1 odds per card, the pity rule (an
## all-common pack turns its last card rare or better) and only the titans that belong in
## packs. Every random number comes from a seeded source, so a run is the same every time.

## The titans that come in packs: those with in_packs in data/titans.json and data/new_titans.json.
const IN_PACKS: int = 21
const SEED: int = 1128
const DRAWS: int = 10000
## The titans that never come from packs.
const NEVER_IN_PACKS: PackedStringArray = [
	"blazehound", "emberclaw", "magmaw", "splashfin", "tsunamaw", "frostfang", "thornbeast",
	"grovecolossus", "boulderback", "voltjaw", "stormzilla", "galeforce", "crownadon", "rockcor",
	"diamondhead", "diamondknite", "rockceen", "cristallord", "darklord", "hackerlord", "drageen",
	"hackeen",
]

var pool: Dictionary[String, PackedStringArray] = {}


func run() -> void:
	pool = PackRules.pool_from(GameTitans.of(root).all())
	pool_holds_only_pack_titans()
	odds_per_card()
	packs_over_many_pulls()
	pity_turns_the_last_card()
	no_pity_when_a_rare_came()
	rarest_of_a_pull()
	incomplete_pool_gives_no_pack()


## A random source that hands out the given numbers in turn (then 0.5).
func scripted(numbers: Array[float]) -> Callable:
	var state: Dictionary = {"i": 0}
	return func() -> float:
		var i: int = state["i"]
		state["i"] = i + 1
		return numbers[i] if i < numbers.size() else 0.5


func seeded() -> Callable:
	var rng := RandomNumberGenerator.new()
	rng.seed = SEED
	# A lambda keeps the generator alive; a bare rng.randf Callable would not.
	return func() -> float: return rng.randf()


func pool_holds_only_pack_titans() -> void:
	var titans: GameTitans = GameTitans.of(root)
	var total: int = 0
	for rarity: String in PackRules.RARITIES:
		check(pool.has(rarity) and not pool[rarity].is_empty(), "the pool has %s titans" % rarity)
		for id: String in pool.get(rarity, PackedStringArray()):
			total += 1
			var t: GameTitans.Titan = titans.get_titan(id)
			check(t != null and t.in_packs and t.rarity == rarity, "%s belongs in the %s pool" % [id, rarity])
			check(not id in NEVER_IN_PACKS, "%s is never in packs" % id)
	check(total == IN_PACKS, "%d titans can be pulled (got %d)" % [IN_PACKS, total])


## 10,000 single card draws land within 1 point of 70/22/7/1.
func odds_per_card() -> void:
	var weight_sum: int = 0
	for rarity: String in PackRules.RARITIES:
		weight_sum += PackRules.WEIGHTS[rarity]
	check(weight_sum == 100, "the odds add up to 100 (got %d)" % weight_sum)
	var rng: Callable = seeded()
	var counts: Dictionary[String, int] = {"common": 0, "rare": 0, "epic": 0, "legendary": 0}
	for i: int in DRAWS:
		counts[PackRules.draw_rarity(rng)] += 1
	for rarity: String in PackRules.RARITIES:
		var pct: float = 100.0 * counts[rarity] / DRAWS
		check(absf(pct - PackRules.WEIGHTS[rarity]) <= 1.0, "%s is %d%% of draws (got %.2f%%)" % [rarity, PackRules.WEIGHTS[rarity], pct])


## 10,000 whole packs: 5 cards each, never all common, only pack titans, every pack titan shows up,
## and the mix matches the odds with the pity rule worked in.
func packs_over_many_pulls() -> void:
	var rng: Callable = seeded()
	var titans: GameTitans = GameTitans.of(root)
	var counts: Dictionary[String, int] = {"common": 0, "rare": 0, "epic": 0, "legendary": 0}
	var seen: Dictionary[String, bool] = {}
	var bad_size: int = 0
	var all_common: int = 0
	var outsiders: PackedStringArray = []
	for i: int in DRAWS:
		var ids: PackedStringArray = PackRules.open(pool, rng)
		if ids.size() != PackRules.PACK_SIZE:
			bad_size += 1
			continue
		var commons: int = 0
		for id: String in ids:
			var t: GameTitans.Titan = titans.get_titan(id)
			if t == null or not t.in_packs or id in NEVER_IN_PACKS:
				outsiders.append(id)
				continue
			counts[t.rarity] += 1
			seen[id] = true
			if t.rarity == "common":
				commons += 1
		if commons == PackRules.PACK_SIZE:
			all_common += 1
	check(bad_size == 0, "every pack has 5 cards (%d did not)" % bad_size)
	check(all_common == 0, "no pack is all common (got %d)" % all_common)
	check(outsiders.is_empty(), "no titan outside the pack list is pulled (got %s)" % [outsiders])
	check(seen.size() == IN_PACKS, "every pack titan is pulled at least once (got %d of %d)" % [seen.size(), IN_PACKS])
	# One pack in 0.7^5 is all common; its last card then rolls rare/epic/legendary at 22:7:1.
	var pity: float = pow(0.7, 5.0) / PackRules.PACK_SIZE
	var expected: Dictionary[String, float] = {
		"common": 70.0 - 100.0 * pity,
		"rare": 22.0 + 100.0 * pity * 22.0 / 30.0,
		"epic": 7.0 + 100.0 * pity * 7.0 / 30.0,
		"legendary": 1.0 + 100.0 * pity * 1.0 / 30.0,
	}
	var cards: int = DRAWS * PackRules.PACK_SIZE
	for rarity: String in PackRules.RARITIES:
		var pct: float = 100.0 * counts[rarity] / cards
		check(absf(pct - expected[rarity]) <= 1.0, "%s is %.1f%% of pack cards (got %.2f%%)" % [rarity, expected[rarity], pct])


## Five commons in a row: the last card is drawn again from rare, epic and legendary only.
func pity_turns_the_last_card() -> void:
	# 5 rarity draws of 0.0 (all common), the pity draw 0.99 (the top of 22:7:1 is legendary),
	# then 0.0 for each titan pick.
	var ids: PackedStringArray = PackRules.open(pool, scripted([0.0, 0.0, 0.0, 0.0, 0.0, 0.99]))
	check(ids.size() == 5, "the pity pack has 5 cards")
	if ids.size() == 5:
		for i: int in 4:
			check(ids[i] in pool["common"], "card %d of the pity pack stays common (got %s)" % [i + 1, ids[i]])
		check(ids[4] in pool["legendary"], "the pity card rolled legendary (got %s)" % ids[4])
	var low: PackedStringArray = PackRules.open(pool, scripted([0.0, 0.0, 0.0, 0.0, 0.0, 0.0]))
	check(low.size() == 5 and low[4] in pool["rare"], "the lowest pity roll is rare, never common (got %s)" % [low])


## One rare among the first cards: no pity, the last card stays as drawn.
func no_pity_when_a_rare_came() -> void:
	# 0.75 lands in rare (70..92), the rest common.
	var ids: PackedStringArray = PackRules.open(pool, scripted([0.75, 0.0, 0.0, 0.0, 0.0]))
	check(ids.size() == 5 and ids[0] in pool["rare"] and ids[4] in pool["common"], "with a rare in the pack the last card stays common (got %s)" % [ids])


func rarest_of_a_pull() -> void:
	check(PackRules.rarest(["common", "epic", "rare"]) == "epic", "the rarest of common, epic, rare is epic")
	check(PackRules.rarest(["common"]) == "common", "the rarest of commons is common")
	check(PackRules.rarest([]) == "common", "an empty pull counts as common")
	check(PackRules.rank("legendary") > PackRules.rank("epic") and PackRules.rank("epic") > PackRules.rank("rare") \
			and PackRules.rank("rare") > PackRules.rank("common"), "legendary > epic > rare > common")


## A pool with a rarity missing gives no pack at all (and says why) rather than a short one.
func incomplete_pool_gives_no_pack() -> void:
	var broken: Dictionary[String, PackedStringArray] = pool.duplicate()
	broken["legendary"] = PackedStringArray()
	check(not PackRules.pool_problem(broken).is_empty(), "a pool with no legendary is reported")
	check(PackRules.open(broken, seeded()).is_empty(), "a pool with no legendary gives no pack")
	check(PackRules.pool_problem(pool).is_empty(), "the real pool has no problem")
