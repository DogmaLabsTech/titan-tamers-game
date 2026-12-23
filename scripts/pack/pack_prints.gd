class_name PackPrints
extends RefCounted
## The six versions of a card: how special ONE CARD is, on top of how rare its titan is. Rolled per card
## slot (SLOT_WEIGHTS), with no pity rule. A version is only a look.
## Pure: every random number comes from `rng`, a Callable returning a float in [0, 1).
## The save keeps each card's version with its titan (GameSave.OwnedTitan.card_version).

## Plainest first.
const VERSIONS: PackedStringArray = ["normal", "sparkle", "shiny", "fullart", "rainbow", "gold"]
const NAMES: Dictionary[String, String] = {
	"normal": "Normal",
	"sparkle": "Sparkle",
	"shiny": "Shiny",
	"fullart": "Full Art",
	"rainbow": "Rainbow",
	"gold": "Gold",
}
## Odds in percent for each of the 5 cards, in the order they are uncovered; each row adds up to 100.
const SLOT_WEIGHTS: Array[Dictionary] = [
	{"normal": 85, "sparkle": 15},
	{"normal": 85, "sparkle": 15},
	{"normal": 85, "sparkle": 15},
	{"sparkle": 70, "shiny": 30},
	{"shiny": 70, "fullart": 20, "rainbow": 7, "gold": 3},
]


## 0 for Normal up to 5 for Gold (-1 for anything else).
static func rank(version: String) -> int:
	return VERSIONS.find(version)


## One version from a row of odds.
static func draw(weights: Dictionary, rng: Callable) -> String:
	var total: int = 0
	for version: String in VERSIONS:
		total += int(weights.get(version, 0))
	var roll: float = float(rng.call()) * total
	var last: String = "normal"
	for version: String in VERSIONS:
		var weight: int = int(weights.get(version, 0))
		if weight <= 0:
			continue
		last = version
		roll -= weight
		if roll < 0.0:
			return version
	# Only when the roll lands exactly on the total (a float edge).
	return last


## The versions of one pack, plainest first, so the best is the last card uncovered. The pack's
## titans come rarest last, so the rarest titan gets the last slot.
static func roll(rng: Callable, size: int = PackRules.PACK_SIZE) -> PackedStringArray:
	var ranks: Array[int] = []
	for i: int in size:
		ranks.append(rank(draw(SLOT_WEIGHTS[mini(i, SLOT_WEIGHTS.size() - 1)], rng)))
	ranks.sort()
	var versions: PackedStringArray = []
	for r: int in ranks:
		versions.append(VERSIONS[r])
	return versions
