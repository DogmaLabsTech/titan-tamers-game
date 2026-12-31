class_name StoryLines
extends RefCounted
## Everything the people of the story say aloud, asked of the game itself: what make_voices.py speaks (list_lines.gd writes it
## down for it) and what tests/story/test_story_voice.gd wants a recording of. Nobody but tools and tests needs it.

## Who has no voice: the narrator (""), the tips and the professor.
const SILENT: Array[String] = ["", "Tip"]


## [[who (the name in the talking box), the words as they are written]], each once.
static func all() -> Array[Array]:
	var book: StoryBook = StoryBook.open()
	var opening: OpeningBook = OpeningBook.open()
	var out: Array[Array] = []
	var add := func(said: Array[Dictionary]) -> void:
		for line: Dictionary in said:
			var one: Array = [str(line["who"]), str(line["text"])]
			if not SILENT.has(one[0]) and has_words(one[1]) and one[0] != str(opening.professor.get("name", "")) and not out.has(one):
				out.append(one)
	# The gyms first: the leaders, their members, and what is said at the counter and in the ring.
	for gym: String in GameGyms.ORDER:
		var leader: String = str(GameGyms.of(gym)["leader"])
		add.call(GymLife.welcome_lines(gym))
		for passed: int in GameGyms.members_of(gym).size():
			add.call(GymLife.members_first(gym, passed))
		for asked: String in [BattleLife.gym_question(gym, false), BattleLife.gym_question(gym, true), FightShows.LEADER_LINE % leader]:
			add.call([{"who": leader, "text": asked}] as Array[Dictionary])
	for hurt: bool in [true, false]:
		for given: int in [0, BattleRules.HEALER_GIFT]:
			add.call([{"who": BattleLife.HEALER, "text": BattleLife.healer_says(hurt, given)}] as Array[Dictionary])
	for kind: String in ["people", "trainers", "events"]:
		for id: String in book.get(kind):
			add.call(_said_by(book, kind, id))
	add.call(book.lines(opening.wake.get("say", []), str(opening.wake.get("who", ""))))
	return out


## Whether there is something to say aloud: "..." is a silence, and stays one.
static func has_words(text: String) -> bool:
	return text.to_lower() != text.to_upper()


## The lines of the secret quests' own people and events ("who: words"), which may wait for their voices: a new quest can be
## played before anybody has spoken it.
static func of_quests() -> Array[String]:
	var book: StoryBook = StoryBook.open()
	var out: Array[String] = []
	for one: String in book.quests.from_file:
		for line: Dictionary in _said_by(book, one.get_slice("/", 0), one.get_slice("/", 1)):
			if not SILENT.has(str(line["who"])) and has_words(str(line["text"])):
				out.append("%s: %s" % [line["who"], line["text"]])
	return out


## Everything person, trainer or event `id` of `book` says.
static func _said_by(book: StoryBook, kind: String, id: String) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	match kind:
		"people":
			for entry: Dictionary in book.people[id].get("lines", []):
				out.append_array(book.lines(entry.get("say", []), id))
		"trainers":
			var t: Dictionary = book.trainers[id]
			for when: String in ["before", "won", "chat"]:
				out.append_array(book.lines(t.get(when, []), id))
			out.append_array(book.lines(t.get("lost", [StoryLife.LOST_LINE]), id))
			if FightPlaces.is_villain(book.name_of(id)):
				out.append({"who": book.name_of(id), "text": FightShows.VILLAIN_LINE})
		"events":
			var e: Dictionary = book.events[id]
			out.append_array(book.lines(e.get("say", []), str(e.get("who", e.get("come", "")))))
	return out
