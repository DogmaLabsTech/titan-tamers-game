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
			if not SILENT.has(one[0]) and one[0] != str(opening.professor.get("name", "")) and not out.has(one):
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
	for id: String in book.people:
		for entry: Dictionary in book.people[id].get("lines", []):
			add.call(book.lines(entry.get("say", []), id))
	for id: String in book.trainers:
		var t: Dictionary = book.trainers[id]
		for when: String in ["before", "won", "chat"]:
			add.call(book.lines(t.get(when, []), id))
		add.call(book.lines(t.get("lost", [StoryLife.LOST_LINE]), id))
		if FightPlaces.is_villain(book.name_of(id)):
			add.call([{"who": book.name_of(id), "text": FightShows.VILLAIN_LINE}] as Array[Dictionary])
	for id: String in book.events:
		var e: Dictionary = book.events[id]
		add.call(book.lines(e.get("say", []), str(e.get("who", e.get("come", "")))))
	add.call(book.lines(opening.wake.get("say", []), str(opening.wake.get("who", ""))))
	return out
