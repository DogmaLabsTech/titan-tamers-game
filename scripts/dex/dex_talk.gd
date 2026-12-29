class_name DexTalk
extends RefCounted
## What Glim, the Titan-dex's guide, says about a titan, for each tab of its page. The spoken sentences are written in
## scripts/dex/voice/lines.json and spoken by scripts/dex/voice/make_voice.py, which makes assets/dex/guide/talks.json (the
## words, when each starts, how open the mouth is) and a sound file a sentence. A titan with no spoken lines yet gets plain
## ones, made here from the game's own data: Glim's mouth moves and the words light up all the same, without a voice.

const FILE: String = "res://assets/dex/guide/talks.json"
const VOICE: String = "res://assets/dex/guide/voice/%s.ogg"
const TABS: Array[String] = ["about", "power", "home", "grows"]
## Reading aloud without a voice: seconds a word, a letter, and the end of a sentence take.
const WORD: float = 0.15
const LETTER: float = 0.045
const STOP: float = 0.30
const NUMBERS: Array[String] = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve"]
const TENS: Dictionary[int, String] = {20: "twenty", 30: "thirty", 40: "forty", 50: "fifty"}


## One sentence (or, without a voice, a few).
class Line:
	extends RefCounted
	var say: String
	## Its sound file ("" when it is not spoken).
	var voice: String = ""
	var seconds: float = 0.0
	## When each word starts.
	var starts: PackedFloat32Array = []
	## 0 shut, 1 a little open, 2 wide, 3 round: mouths_a_second.
	var mouth: String = ""


static var _book: Dictionary = {}


static func book() -> Dictionary:
	if _book.is_empty():
		var json := JSON.new()
		if json.parse(FileAccess.get_file_as_string(FILE)) != OK or not json.data is Dictionary:
			push_warning("DexTalk: cannot read " + FILE)
			_book = {"titans": {}, "lines": {}, "hello": []}
		else:
			_book = json.data
	return _book


## How many mouths a second a Line's `mouth` has.
static func mouths_a_second() -> float:
	return float(book().get("mouths_a_second", 20.0))


## True when Glim has a voice for this titan.
static func is_spoken(id: String) -> bool:
	return (book()["titans"] as Dictionary).has(id)


## A few words about it for its page ("loves", "fun"); "" when nobody wrote them yet.
static func fact(id: String, what: String) -> String:
	return str((book()["titans"].get(id, {}) as Dictionary).get(what, ""))


## What Glim says first of all.
static func hello() -> Array[Line]:
	return _lines_of(book().get("hello", []), [], [], [])


## What Glim says about `t` on a tab, with what the player knows now.
static func lines(node: Node, t: GameTitans.Titan, tab: String, caught: Dictionary[String, bool]) -> Array[Line]:
	if tab == "home":
		# One that lives only behind an open star gate: its spoken lines say nobody has seen it.
		var spots: Array[DexWhere.Spot] = DexWhere.spots(node, t)
		if not spots.is_empty() and GamePlaces.BEYOND.has(spots[0].place):
			return [unspoken(plain(node, t, tab, caught))] as Array[Line]
	var known: Array[String] = []
	for id: String in caught:
		known.append(id)
	var flags: Array[String] = DexWhere.words(GameSave.of(node).get_field("flags"))
	var open: Array[String] = GamePlaces.opened(DexWhere.words(GameSave.of(node).get_field("badges")), flags)
	var found: Array[Line] = _lines_of((book()["titans"].get(t.id, {}) as Dictionary).get(tab, []), known, open, flags)
	return found if not found.is_empty() else ([unspoken(plain(node, t, tab, caught))] as Array[Line])


static func _lines_of(entries: Array, caught: Array[String], open: Array[String], flags: Array[String]) -> Array[Line]:
	var found: Array[Line] = []
	for entry: Dictionary in entries:
		if not (entry.get("when", []) as Array).all(func(what: String) -> bool: return is_true(what, caught, open, flags)):
			continue
		var made: Dictionary = (book()["lines"] as Dictionary).get(entry["line"], {})
		if made.is_empty():
			push_warning("DexTalk: %s is not spoken yet" % entry["line"])
			continue
		var line := Line.new()
		line.say = made["say"]
		line.voice = VOICE % entry["line"]
		line.seconds = float(made["seconds"])
		line.starts = PackedFloat32Array(made["words"] as Array)
		line.mouth = made["mouth"]
		found.append(line)
	return found


## "caught:<titan>", "open:<place>" or "flag:<flag of the save>", with a ! in front for not.
static func is_true(what: String, caught: Array[String], open: Array[String], flags: Array[String]) -> bool:
	var no: bool = what.begins_with("!")
	var parts: PackedStringArray = what.trim_prefix("!").split(":")
	var so: bool = false
	match parts[0]:
		"caught":
			so = caught.has(parts[1])
		"open":
			so = open.has(parts[1])
		"flag":
			so = flags.has(parts[1])
		_:
			push_warning("DexTalk: what is '%s'?" % what)
	return so != no


## Words with no voice, timed as a child reads along.
static func unspoken(text: String) -> Line:
	var line := Line.new()
	line.say = text
	var at: float = 0.0
	for word: String in text.split(" ", false):
		line.starts.append(at)
		var long: float = WORD + LETTER * word.length()
		var beats: int = maxi(1, roundi(long * mouths_a_second()))
		for k: int in beats:
			line.mouth += "0" if k == beats - 1 else ["1", "2", "1", "3"][(k / 2 + word.length()) % 4]
		at += beats / mouths_a_second()
		if word.right(1) in [".", "!", "?"]:
			var still: int = roundi(STOP * mouths_a_second())
			line.mouth += "0".repeat(still)
			at += still / mouths_a_second()
	line.seconds = at
	return line


## What there is to say about it from the game's own data.
static func plain(node: Node, t: GameTitans.Titan, tab: String, caught: Dictionary[String, bool]) -> String:
	match tab:
		"about":
			return "This is %s! %s" % [t.name, t.lore]
		"power":
			var strong: String = BattleRules.BEATS.get(t.type, "")
			var weak: String = BattleRules.beats(t.type)
			var says: String = "%s is a %s titan." % [t.name, t.type]
			if strong.is_empty():
				return says + " It is a fair match for every other kind."
			return says + " %s is strong against %s, but watch out for %s!" % [t.type.capitalize(), strong, weak]
		"home":
			var spots: Array[DexWhere.Spot] = DexWhere.spots(node, t)
			if not spots.is_empty():
				var says: String = "Wild %s live in %s, near %s." % [_many(t.name), spots[0].wild(), GamePlaces.title(GamePlaces.on_map(spots[0].place))]
				if GamePlaces.BEYOND.has(spots[0].place):
					return says + " Go through the star gate!" + (" You may find one in a card pack too!" if t.in_packs else "")
				return says + (" Look in the tall grass!" if spots[0].open else " The road there is not open yet.")
			for before: GameTitans.Titan in GameTitans.of(node).all():
				if before.evolves_to == t.id:
					return "You will not find %s in the wild. It grows from %s!" % [t.name, before.name if caught.has(before.id) else "another titan"]
			if not t.fused_from.is_empty():
				var from: Array[String] = []
				for id: String in t.fused_from:
					from.append(GameTitans.of(node).get_titan(id).name)
				return "You will not find %s in the wild. You made it in the Fusion Lab, from %s and %s!" % [t.name, from[0], from[1]]
			return "Nobody has seen %s in the wild. You found a rare one!" % t.name
	if t.evolves_to.is_empty():
		var line: Array[GameTitans.Titan] = DexBook.evolution_line(GameTitans.of(node), t.id)
		return "%s is all grown up!" % t.name if line.size() > 1 else "%s is one of a kind. It stays just as it is!" % t.name
	var next: GameTitans.Titan = GameTitans.of(node).get_titan(t.evolves_to)
	var into: String = next.name if next != null and caught.has(next.id) else "a new titan"
	return "At level %s, %s can grow into %s! Win fights to get there." % [number(t.evolves_at_level), t.name, into]


static func _many(name: String) -> String:
	return name if name.ends_with("s") else name + "s"


static func number(n: int) -> String:
	if n >= 0 and n < NUMBERS.size():
		return NUMBERS[n]
	var tens: int = n - n % 10
	return (TENS[tens] + (" " + NUMBERS[n % 10] if n % 10 > 0 else "")) if TENS.has(tens) else str(n)
