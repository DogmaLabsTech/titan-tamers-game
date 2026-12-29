extends DexTest
## What Glim says of every titan is true in the game as it is now: its kind, its moves, where it lives, what it grows into, and
## "no titan is faster". After a change of data/titans.json or of the places, this names the lines to write and speak anew
## (scripts/dex/voice/lines.json, make_voice.py). And no titan the player has not caught is named.

const BADGES: Array[String] = ["first", "tide", "ember", "gale", "star"]
## The most letters a tab says at once: more is too long to sit through.
const LONG: int = 235
## Words that hold only for the titans with the most (or the least, -1) of a stat.
const BEST: Dictionary[String, Array] = {
	"No titan is faster": ["spd", 1], "No titan hits harder": ["atk", 1], "No titan is harder to hurt": ["def", 1],
	"No titan has more health": ["hp", 1], "No titan is slower": ["spd", -1],
}
## Words that hold only for the ones near the top: at most this many have more.
const NEARLY: Dictionary[String, Array] = {
	"one of the fastest titans": ["spd", 6], "Only a few titans hit this hard": ["atk", 4], "lots and lots of health": ["hp", 6],
}

## Those that live only behind a star gate: once it is open Glim says so in words without a voice.
const WITHOUT_VOICE: Array[String] = ["rooktan", "grovecolossus", "boulderback", "tsunamaw", "stormzilla", "emberclaw"]


func run() -> void:
	titans = GameTitans.of(root)
	for t: GameTitans.Titan in titans.all():
		check(DexTalk.is_spoken(t.id), "%s has its own lines" % t.id)
		for what: String in ["loves", "fun"]:
			check(not DexTalk.fact(t.id, what).is_empty(), "%s: its page says what it %s" % [t.id, what])
	# What a player with only this titan hears at the start, one with everything, and one after the ending.
	for t: GameTitans.Titan in titans.all():
		check_titan(t, [t.id], [], [], "alone")
		check_titan(t, all_ids(), BADGES, [], "all")
		check_titan(t, all_ids(), BADGES, [StoryLife.GAME_COMPLETE], "the end")
		check_plain(t)
	check(not DexTalk.is_true("flag:x", [], [], []) and DexTalk.is_true("flag:x", [], [], ["x"]) and DexTalk.is_true("!flag:x", [], [], []), "a flag of the save decides too")


func told(t: GameTitans.Titan, tab: String, caught: Dictionary[String, bool]) -> String:
	var says: PackedStringArray = []
	for line: DexTalk.Line in DexTalk.lines(root, t, tab, caught):
		says.append(line.say)
		var waits: bool = tab == "home" and t.id in WITHOUT_VOICE and says[-1].contains("star gate")
		check(waits or not line.voice.is_empty(), "%s %s: '%s' has a voice" % [t.id, tab, line.say])
	return " ".join(says)


func check_titan(t: GameTitans.Titan, ids: PackedStringArray, badges: Array[String], flags: Array[String], who: String) -> void:
	var save: GameSave = GameSave.of(root)
	save.use_file("user://tests/dex-lines-never-written.json")
	save.set_field("badges", badges)
	save.set_field("flags", flags)
	var caught: Dictionary[String, bool] = {}
	for id: String in ids:
		caught[id] = true
	var what: String = "%s (%s)" % [t.id, who]
	var all: String = ""
	for tab: String in DexTalk.TABS:
		var says: String = told(t, tab, caught)
		check(says.contains(t.name) and says.length() <= LONG, "%s %s: names it, and is not long (%d: %s)" % [what, tab, says.length(), says])
		all += says + " "
		match tab:
			"power":
				check_power(t, says, what)
			"home":
				check_home(t, says, what)
			"grows":
				check_grows(t, says, caught, what)
	for other: GameTitans.Titan in titans.all():
		if not caught.has(other.id):
			check(not all.contains(other.name), "%s: does not name %s, which is not caught" % [what, other.name])


func check_power(t: GameTitans.Titan, says: String, what: String) -> void:
	check(says.contains("%s is a %s titan." % [t.name, t.type]), "%s: its kind (%s)" % [what, says])
	var strong: String = BattleRules.BEATS.get(t.type, "")
	if strong.is_empty():
		check(says.contains("fair match"), "%s: a fair match" % what)
	else:
		check(says.contains("strong against %s, but watch out for %s!" % [strong, BattleRules.beats(t.type)]), "%s: strong and weak (%s)" % [what, says])
	var best: int = 0
	for id: String in t.moves:
		best = maxi(best, titans.get_move(id).power)
	for id: String in t.moves:
		var move: GameTitans.Move = titans.get_move(id)
		if move.power == best:
			check(says.contains(move.name), "%s: its strongest move %s (%s)" % [what, move.name, says])
		if says.contains(move.name + " helps it feel better"):
			check(move.kind == "heal", "%s: %s heals" % [what, move.name])
		if says.contains(move.name + " makes the next hit hurt less"):
			check(move.kind == "guard", "%s: %s guards" % [what, move.name])
		if says.contains(move.name + " is its strongest move"):
			check(move.power == best, "%s: %s is the strongest" % [what, move.name])
	for words: String in BEST:
		if says.contains(words):
			var way: int = BEST[words][1]
			check(more_than(t, BEST[words][0], way) == 0, "%s: '%s'" % [what, words])
	for words: String in NEARLY:
		if says.contains(words):
			check(more_than(t, NEARLY[words][0], 1) <= int(NEARLY[words][1]), "%s: '%s'" % [what, words])


## How many titans have more of a stat than `t` (way -1: less).
func more_than(t: GameTitans.Titan, stat: String, way: int) -> int:
	return titans.all().filter(func(one: GameTitans.Titan) -> bool: return way * DexBook.stat(one, stat) > way * DexBook.stat(t, stat)).size()


func check_home(t: GameTitans.Titan, says: String, what: String) -> void:
	var spots: Array[DexWhere.Spot] = DexWhere.spots(root, t)
	for place: String in GamePlaces.ORDER:
		var here: Array[DexWhere.Spot] = spots.filter(func(spot: DexWhere.Spot) -> bool: return spot.place == place)
		var wild: String = str(GamePlaces.PLACES[place]["wild"])
		check(says.contains(wild) == not here.is_empty(), "%s: %s, only if it lives there (%s)" % [what, wild, says])
	var beyond: bool = not spots.is_empty() and GamePlaces.BEYOND.has(spots[0].place)
	check(says.contains("star gate") == beyond and (not beyond or says.contains(GamePlaces.title(spots[0].place))), "%s: behind a star gate, only if it lives there alone (%s)" % [what, says])
	check(says.contains("not open yet") == spots.any(func(spot: DexWhere.Spot) -> bool: return not spot.open), "%s: a closed road is told (%s)" % [what, says])
	check(says.contains("card pack") == t.in_packs, "%s: card packs, only if it comes in them (%s)" % [what, says])


func check_grows(t: GameTitans.Titan, says: String, caught: Dictionary[String, bool], what: String) -> void:
	var line: Array[GameTitans.Titan] = DexBook.evolution_line(titans, t.id)
	if not t.evolves_to.is_empty():
		check(says.contains("At level %s, " % DexTalk.number(t.evolves_at_level)), "%s: the level it grows at (%s)" % [what, says])
		check(says.contains(titans.get_titan(t.evolves_to).name) == caught.has(t.evolves_to), "%s: into what, once it is caught (%s)" % [what, says])
	else:
		check(not says.contains("At level"), "%s: it does not grow into another (%s)" % [what, says])
	if line.find(t) > 0:
		var before: GameTitans.Titan = line[line.find(t) - 1]
		check(says.contains("grew from " + (before.name if caught.has(before.id) else "a smaller titan")), "%s: where it came from (%s)" % [what, says])


## The plain words for a titan nobody has written lines for (a new one).
func check_plain(t: GameTitans.Titan) -> void:
	for tab: String in DexTalk.TABS:
		var says: String = DexTalk.plain(root, t, tab, {t.id: true} as Dictionary[String, bool])
		check(says.contains(t.name) and not says.contains("%"), "%s %s: plain words too (%s)" % [t.id, tab, says])
