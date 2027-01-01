class_name StoryBook
extends RefCounted
## The story as data: every chapter file in data/story/ (chapter1.json, chapter2.json, ...) read
## into one book. People, trainers, steps (the goal line), triggers, events and tips; the format is
## data/story/README.md. No scene and no save here: StoryLife plays the book, and asks it what to
## say and do with `has` (Callable(condition: String) -> bool), so tests can ask it with made-up flags.

const FOLDER: String = "res://data/story"
## Hooks a trigger or tip may listen for (data/story/README.md); a name past the colon is free.
const HOOKS: Array[String] = ["open", "flag:", "enter:", "area:", "arrive:", "near_grass", "walk", "wild_walk", "fight:",
	"talk:"]
## A person's model: one of these, or "titan:<id>" (that titan's own 3D model, StoryFigure.TITAN).
const MODELS: Array[String] = ["tamer", "healer", "leader"]
## Hooks that fire by distance: their triggers and tips need "meters".
const DISTANCE_HOOKS: Array[String] = ["walk", "wild_walk"]
## The longest line (letters) the talking box takes in easy reading.
const MAX_LINE: int = 80
## What an event's "show" may put on screen (StoryLife plays it).
const SHOWS: Array[String] = ["crests"]

var chapters: Array[int] = []
var people: Dictionary = {}
var trainers: Dictionary = {}
var steps: Array = []
var done_goal: String = ""
var triggers: Array = []
var events: Dictionary = {}
var tips: Array = []
## The secret quests (data/story/quests/), whose people, trainers and events are in this book too.
var quests := QuestBook.new()
## Problems found while reading (a broken file, a missing field): validate() adds the rest.
var problems: Array[String] = []
## One book read from FOLDER for screens that only ask it (the pause menu's map): see shared().
static var _shared: StoryBook


## Reads every chapter file in `folder`, in chapter order.
static func open(folder: String = FOLDER) -> StoryBook:
	var book := StoryBook.new()
	var names: Array[String] = []
	for file_name: String in ResourceLoader.list_directory(folder):
		if file_name.begins_with("chapter") and file_name.ends_with(".json"):
			names.append(file_name)
	names.sort_custom(func(a: String, b: String) -> bool: return _number_in(a) < _number_in(b))
	for file_name: String in names:
		book.add_chapter(folder.path_join(file_name))
	if folder == FOLDER:
		book.add_gym_members()
		book.quests = QuestBook.open_into(book)
	return book


## The book of FOLDER, read once and kept (for screens that only ask it, such as the map's goal).
static func shared() -> StoryBook:
	if _shared == null:
		_shared = open()
	return _shared


## Does the player have `condition` (without its "!"): "badge:<id>" (a badge), "team:<n>" (at least
## n titans), "place:<id>" (the tamer is in that place now, `area`), or else a story flag.
static func holds(condition: String, party: Party, area: String) -> bool:
	if condition.begins_with("badge:"):
		return party.badges.has(condition.trim_prefix("badge:"))
	if condition.begins_with("team:"):
		return party.fighters.size() + party.daycare.guests.size() >= condition.trim_prefix("team:").to_int()
	if condition.begins_with("place:"):
		return area == condition.trim_prefix("place:")
	return party.has_flag(condition)


static func _number_in(file_name: String) -> int:
	return file_name.trim_prefix("chapter").trim_suffix(".json").to_int()


## Adds one chapter file to the book.
func add_chapter(path: String) -> void:
	var text: String = FileAccess.get_file_as_string(path)
	var json := JSON.new()
	if json.parse(text) != OK or not json.data is Dictionary:
		problems.append("%s: not a chapter file (%s)" % [path, json.get_error_message()])
		return
	var data: Dictionary = json.data
	chapters.append(int(data.get("chapter", 0)))
	take(data, path)
	if data.has("done_goal"):
		done_goal = str(data["done_goal"])


## Takes in the people, trainers, events, steps, triggers and tips of a chapter or a quest (`data`, read from `path`).
func take(data: Dictionary, path: String) -> void:
	for key: String in ["people", "trainers", "events"]:
		var part: Variant = data.get(key, {})
		if not part is Dictionary:
			problems.append("%s: '%s' is not a list of names" % [path, key])
			continue
		var into: Dictionary = get(key)
		for id: Variant in part:
			if into.has(id):
				problems.append("%s: '%s' is already in %s" % [path, id, key])
			into[str(id)] = part[id]
	for key: String in ["steps", "triggers", "tips"]:
		var part: Variant = data.get(key, [])
		if not part is Array:
			problems.append("%s: '%s' is not a list" % [path, key])
			continue
		(get(key) as Array).append_array(part)


## Adds each gym's members (GameGyms.MEMBERS) to the trainers, in their gym's place.
func add_gym_members() -> void:
	for place: String in GamePlaces.ORDER:
		for member: Dictionary in GameGyms.members_of(GamePlaces.gym_of(place)):
			var id: String = member["id"]
			if trainers.has(id) or people.has(id):
				problems.append("gym member '%s' is already in the story" % id)
			var trainer: Dictionary = member.duplicate(true)
			trainer.merge({"where": GameGyms.IN_GYM, "area": place})
			trainers[id] = trainer


## True when every condition holds: "flag", "!flag", "badge:id", "team:n" (at least n titans), each
## with "!" for not (asked through `has`).
static func meets(conditions: Variant, has: Callable) -> bool:
	if not conditions is Array:
		return true
	for c: Variant in conditions:
		var text: String = str(c)
		var wanted: bool = not text.begins_with("!")
		if has.call(text.trim_prefix("!")) != wanted:
			return false
	return true


## The goal line: the first step whose `until` does not hold yet, or the done goal. `until` is a
## condition, or a list of them of which any one will do.
func goal(has: Callable) -> String:
	for step: Variant in steps:
		var until: Variant = (step as Dictionary).get("until", "")
		var done: bool = false
		for c: Variant in (until if until is Array else [until]):
			if meets([c], has):
				done = true
		if not done:
			return str((step as Dictionary).get("goal", ""))
	return done_goal


## Who: a person's or trainer's data ({} when there is none).
func who(id: String) -> Dictionary:
	if people.has(id):
		return people[id]
	return trainers.get(id, {})


## The name shown in the talking box for `id` (the id itself when it is not a person).
func name_of(id: String) -> String:
	return str(who(id).get("name", id))


## Whether `said` ([{who, text}], see lines()) is a message: someone who is never there but writes ("where": "called" among
## the people, "Grandpa Rowan (message)") says one of them. The "Ding!" before it has no speaker.
func is_message(said: Array[Dictionary]) -> bool:
	for id: String in people:
		if str(people[id].get("where", "")) == "called" and said.any(func(line: Dictionary) -> bool: return str(line.get("who", "")) == name_of(id)):
			return true
	return false


## What a person says now: the first of their line sets whose conditions hold
## ({"say": [...], "then": event id or ""}; {} when none does).
func talk_of(id: String, has: Callable) -> Dictionary:
	for entry: Variant in who(id).get("lines", []):
		if meets((entry as Dictionary).get("if", []), has):
			return entry
	return {}


## The triggers listening for `hook` whose conditions hold.
func triggers_for(hook: String, has: Callable) -> Array:
	return triggers.filter(func(t: Dictionary) -> bool: return str(t.get("on", "")) == hook and meets(t.get("if", []), has))


## The tips listening for `hook` not yet shown (their flag "tip_<id>") whose conditions hold.
func tips_for(hook: String, has: Callable) -> Array:
	return tips.filter(func(t: Dictionary) -> bool:
		return str(t.get("on", "")) == hook and not has.call(tip_flag(t)) and meets(t.get("if", []), has))


static func tip_flag(tip: Dictionary) -> String:
	return "tip_" + str(tip.get("id", ""))


## The bike's tip names the button this player uses, in the story and in the handbook.
static func tip_words(tip: Dictionary) -> String:
	return str(tip.get("text", "")).replace("or Y on a controller", "or %s on a controller" % PadLayout.name_of("y"))


## Lines as [{who, text}]: a line is a string (said by `speaker`) or {"who": id, "text": ...}.
func lines(said: Variant, speaker: String) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	if not said is Array:
		return out
	for line: Variant in said:
		if line is Dictionary:
			out.append({"who": name_of(str(line.get("who", speaker))), "text": str(line.get("text", ""))})
		else:
			out.append({"who": name_of(speaker), "text": str(line)})
	return out


## Flags the game's code reads (the after-game, rematches, the map's goal line): an event must set each.
const CODE_FLAGS: Array[String] = [StoryLife.GAME_COMPLETE, PauseMap.STORY_BEGUN]


## Every mistake in the book: unknown events, people, models, titans, hooks; empty lines; a flag
## the code reads (CODE_FLAGS) that no event sets.
## `titans` (optional) checks the trainers' species.
func validate(titans: GameTitans = null) -> Array[String]:
	var out: Array[String] = problems.duplicate()
	for id: String in people:
		var p: Dictionary = people[id]
		_check_person(id, p, out)
		for entry: Variant in p.get("lines", []):
			if not entry is Dictionary or (entry.get("say", []) as Array).is_empty():
				out.append("person '%s' has a line set with nothing to say" % id)
			elif entry.has("then") and not events.has(str(entry["then"])):
				out.append("person '%s' leads to an event that is not there: %s" % [id, entry["then"]])
	for id: String in trainers:
		var t: Dictionary = trainers[id]
		_check_person(id, t, out)
		if (t.get("team", []) as Array).is_empty():
			out.append("trainer '%s' has no team" % id)
		for entry: Variant in t.get("team", []):
			if not entry is Array or (entry as Array).size() != 2:
				out.append("trainer '%s' has a team entry that is not [species, level]: %s" % [id, entry])
			elif titans != null and titans.get_titan(str(entry[0])) == null:
				out.append("trainer '%s' has a titan the data does not know: %s" % [id, entry[0]])
		for key: String in ["before", "won", "chat"]:
			if (t.get(key, []) as Array).is_empty():
				out.append("trainer '%s' has nothing to say for '%s'" % [id, key])
	var set_flags: Array = []
	for id: String in events:
		set_flags.append_array(events[id].get("set", []))
	for flag: String in CODE_FLAGS:
		if not set_flags.has(flag):
			out.append("no event sets the flag the game reads: %s" % flag)
	for id: String in events:
		var e: Dictionary = events[id]
		for key: String in ["come", "who", "fight"]:
			if e.has(key) and who(str(e[key])).is_empty():
				out.append("event '%s' names someone who is not there: %s" % [id, e[key]])
		if e.has("fight") and not trainers.has(str(e["fight"])):
			out.append("event '%s' fights someone who is not a trainer: %s" % [id, e["fight"]])
		if e.has("then") and not events.has(str(e["then"])):
			out.append("event '%s' leads to an event that is not there: %s" % [id, e["then"]])
		for item: Variant in (e.get("give", {}) as Dictionary):
			if str(item) != "balls" and str(item) != "coins" and not GameItems.ITEMS.has(str(item)):
				out.append("event '%s' gives something that is not an item: %s" % [id, item])
		for entry: Variant in e.get("titans", []):
			if not entry is Array or (entry as Array).size() != 2:
				out.append("event '%s' gives a titan that is not [species, level]: %s" % [id, entry])
			elif titans != null and titans.get_titan(str(entry[0])) == null:
				out.append("event '%s' gives a titan the data does not know: %s" % [id, entry[0]])
		if e.has("music") and not GameAudio.LOOPS.has(str(e["music"])):
			out.append("event '%s' plays music that is not there: %s" % [id, e["music"]])
		if e.has("show") and not SHOWS.has(str(e["show"])) and not str(e["show"]).begins_with(QuestBook.SHOW):
			out.append("event '%s' shows something this version does not know: %s" % [id, e["show"]])
		if e.has("travel") and not GamePlaces.has(str(e["travel"])):
			out.append("event '%s' travels to a place this version does not know: %s" % [id, e["travel"]])
	for t: Variant in triggers:
		if not events.has(str((t as Dictionary).get("do", ""))):
			out.append("a trigger leads to an event that is not there: %s" % t.get("do", ""))
		_check_hook(t, out)
	for t: Variant in tips:
		if str((t as Dictionary).get("id", "")).is_empty() or str(t.get("text", "")).is_empty():
			out.append("a tip has no id or no text: %s" % t)
		_check_hook(t, out)
	for speaker: String in speakers():
		if not speaker.is_empty() and who(speaker).is_empty():
			out.append("a line is said by someone who is not there: %s" % speaker)
	for line: String in all_lines():
		# With the longest name in it.
		if line.replace(HeroName.HERO, "M".repeat(HeroName.LONGEST)).length() > MAX_LINE:
			out.append("a line is longer than %d letters: %s" % [MAX_LINE, line])
	for step: Variant in steps:
		var until: Variant = (step as Dictionary).get("until", "")
		if (until is Array and (until as Array).is_empty()) or str(until).is_empty() or str(step.get("goal", "")).is_empty():
			out.append("a step has no 'until' or no goal: %s" % step)
		_check_places(until, out)
	out.append_array(quests.validate(self))
	return out


## A "place:<id>" condition (one, or in a list) names a place this version knows.
func _check_places(conditions: Variant, out: Array[String]) -> void:
	for condition: Variant in (conditions if conditions is Array else [conditions]):
		var id: String = str(condition).trim_prefix("!")
		if id.begins_with("place:") and not GamePlaces.has(id.trim_prefix("place:")):
			out.append("a condition names a place this version does not know: %s" % condition)


func _check_person(id: String, p: Dictionary, out: Array[String]) -> void:
	if str(p.get("name", "")).is_empty():
		out.append("'%s' has no name" % id)
	var where: String = str(p.get("where", ""))
	if where in ["town", "wild"]:
		if not p.get("at") is Array or (p["at"] as Array).size() != 2:
			out.append("'%s' stands in the %s but has no 'at' [x, z]" % [id, where])
	elif where == QuestBook.PASSER_BY:
		if TownFolk.look(str(p.get("as", ""))).is_empty():
			out.append("'%s' is a passer-by, but there is none called '%s'" % [id, p.get("as", "")])
	elif not (where in ["called", GameGyms.IN_GYM] or where.begins_with("room:") or where.begins_with("counter:")):
		out.append("'%s' has a 'where' this version does not know: %s" % [id, where])
	if p.has("area") and not GamePlaces.has(str(p["area"])):
		out.append("'%s' stands in a place this version does not know: %s" % [id, p["area"]])
	var model: String = str(p.get("model", "tamer"))
	if model.begins_with(StoryFigure.TITAN):
		if not TitanModel.has_model(model.trim_prefix(StoryFigure.TITAN)):
			out.append("'%s' is a titan with no 3D model: %s" % [id, model])
	elif not MODELS.has(model):
		out.append("'%s' has a model this version does not know: %s" % [id, p["model"]])
	if p.has("tint") and not Color.html_is_valid(str(p["tint"])):
		out.append("'%s' has a tint that is not a colour: %s" % [id, p["tint"]])


## Every line of the book: people's, trainers', events' and tips'.
func all_lines() -> Array[String]:
	var said: Array = []
	for id: String in people:
		for entry: Variant in people[id].get("lines", []):
			if entry is Dictionary:
				said.append_array(entry.get("say", []))
	for id: String in trainers:
		for key: String in ["before", "won", "lost", "chat"]:
			said.append_array(trainers[id].get(key, []))
	for id: String in events:
		said.append_array(events[id].get("say", []))
	for tip: Variant in tips:
		said.append((tip as Dictionary).get("text", ""))
	var out: Array[String] = []
	for line: Variant in said:
		out.append(str(line.get("text", "")) if line is Dictionary else str(line))
	return out


## Every "who" named in a line of the book ({"who": id, "text": ...}); "" is a narrator.
func speakers() -> Array[String]:
	var said: Array = []
	for id: String in people:
		for entry: Variant in people[id].get("lines", []):
			if entry is Dictionary:
				said.append_array(entry.get("say", []))
	for id: String in trainers:
		for key: String in ["before", "won", "lost", "chat"]:
			said.append_array(trainers[id].get(key, []))
	for id: String in events:
		said.append_array(events[id].get("say", []))
	var out: Array[String] = []
	for line: Variant in said:
		if line is Dictionary and not out.has(str(line.get("who", ""))):
			out.append(str(line.get("who", "")))
	return out


func _check_hook(entry: Dictionary, out: Array[String]) -> void:
	var hook: String = str(entry.get("on", ""))
	_check_places(entry.get("if", []), out)
	if hook.begins_with("arrive:") and not GamePlaces.has(hook.trim_prefix("arrive:")):
		out.append("a trigger or tip listens for arriving in a place this version does not know: '%s'" % hook)
	if DISTANCE_HOOKS.has(hook) and float(entry.get("meters", 0.0)) <= 0.0:
		out.append("'%s' needs \"meters\" above 0: %s" % [hook, entry])
	for known: String in HOOKS:
		if hook == known or (known.ends_with(":") and hook.begins_with(known) and hook.length() > known.length()):
			return
	out.append("a trigger or tip listens for a hook this version does not know: '%s'" % hook)
