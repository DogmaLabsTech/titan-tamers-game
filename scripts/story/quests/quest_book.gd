class_name QuestBook
extends RefCounted
## The secret quests as data: one file per quest in data/story/quests/ (README.md there has the format). A file holds people,
## trainers, triggers, events and tips exactly as a chapter's does, and StoryBook takes those in beside the chapters' own, so
## StoryLife plays them like any other part of the story. What is the quest's own is here: its name, its parts (what the goal
## line and the Quests page show), and its things (what stands in the world only for it: a nest, a trail of prints, a lock to
## whistle at; QuestLife places them, QuestThing.KINDS says which there are). A new quest is a new file and no new code.

const FOLDER: String = "res://data/story/quests"
## A quest has two to four parts, a part one or more steps.
const PARTS: Vector2i = Vector2i(2, 4)
## An event's "show" with this before it plays the show of that thing ("quest:nest").
const SHOW: String = "quest:"
## A passer-by of a town (TownFolk) who has lines: "where" in the data, and "as" says which.
const PASSER_BY: String = "passer-by"

## Quest id -> {"title", "about", "clue", "parts": [{"name", "steps": [{"goal", "until"}]}], "prize", "hush" (true: the
## underground group is behind it), "order"}.
var quests: Dictionary[String, Dictionary] = {}
## Thing id -> its data, with "quest" (the quest it belongs to) put in.
var things: Dictionary[String, Dictionary] = {}
## "people/poppy" -> the quest file it came from: what is a quest's and not a chapter's (StoryLines, tests).
var from_file: Dictionary[String, String] = {}
var problems: Array[String] = []


## Every quest file of `folder`, by name, put into `book` too.
static func open_into(book: StoryBook, folder: String = FOLDER) -> QuestBook:
	var out := QuestBook.new()
	var names: Array[String] = []
	for file_name: String in ResourceLoader.list_directory(folder):
		if file_name.ends_with(".json"):
			names.append(file_name)
	names.sort()
	for file_name: String in names:
		out._add(book, folder.path_join(file_name))
	return out


func _add(book: StoryBook, path: String) -> void:
	var json := JSON.new()
	if json.parse(FileAccess.get_file_as_string(path)) != OK or not json.data is Dictionary:
		problems.append("%s: not a quest file (%s)" % [path, json.get_error_message()])
		return
	var data: Dictionary = json.data
	var id: String = path.get_file().trim_suffix(".json")
	for key: String in ["people", "trainers", "events"]:
		for one: Variant in data.get(key, {}):
			from_file["%s/%s" % [key, one]] = id
	book.take(data, path)
	# What somebody of the chapters says while a quest wants them to: before their own lines.
	var asks: Dictionary = data.get("asks", {})
	for person: Variant in asks:
		if not book.people.has(person):
			problems.append("%s: 'asks' names someone who is not there: %s" % [path, person])
			continue
		var lines: Array = (asks[person] as Array).duplicate(true)
		if lines.any(func(l: Dictionary) -> bool: return not (l.get("if", []) as Array).any(func(c: Variant) -> bool: return QuestLog.owns(str(c).trim_prefix("!")))):
			problems.append("%s: '%s' would say a quest's line for ever (no quest flag in its \"if\")" % [path, person])
		if (book.people[person].get("lines", []) as Array).any(func(l: Dictionary) -> bool: return l.has("then")):
			problems.append("%s: '%s' has the story's own events to give and cannot carry a quest" % [path, person])
		lines.append_array(book.people[person].get("lines", []))
		book.people[person]["lines"] = lines
	if not data.has("quest"):
		return  # Only people with something to say (passers-by.json).
	quests[id] = data["quest"]
	for thing: Variant in data.get("things", {}):
		if things.has(thing):
			problems.append("%s: the thing '%s' is already in another quest" % [path, thing])
		var own: Dictionary = (data["things"][thing] as Dictionary).duplicate(true)
		own["quest"] = id
		things[str(thing)] = own


## The quests begun, the ones under way first, each in the order of its "order".
func begun(log: QuestLog) -> Array[String]:
	var out: Array[String] = []
	for id: String in quests:
		if log.started(id):
			out.append(id)
	out.sort_custom(func(a: String, b: String) -> bool:
		var done_a: bool = is_done(a, log)
		var done_b: bool = is_done(b, log)
		if done_a != done_b:
			return done_b
		return float(quests[a].get("order", 0.0)) < float(quests[b].get("order", 0.0)))
	return out


static func _step_done(step: Dictionary, log: QuestLog) -> bool:
	return log.has(str(step.get("until", "")))


## How many of quest `id`'s parts are done.
func parts_done(id: String, log: QuestLog) -> int:
	var count: int = 0
	for part: Dictionary in quests[id].get("parts", []):
		if not (part.get("steps", []) as Array).all(func(s: Dictionary) -> bool: return _step_done(s, log)):
			break
		count += 1
	return count


func is_done(id: String, log: QuestLog) -> bool:
	return log.started(id) and parts_done(id, log) == (quests[id].get("parts", []) as Array).size()


## What to do now in quest `id` ("" when it is not begun, or done).
func goal_of(id: String, log: QuestLog) -> String:
	if not quests.has(id) or not log.started(id):
		return ""
	for part: Dictionary in quests[id].get("parts", []):
		for step: Dictionary in part.get("steps", []):
			if not _step_done(step, log):
				return str(step.get("goal", ""))
	return ""


## The goal line of the quest the player follows ("" for none: the story's own goal).
func goal(log: QuestLog) -> String:
	return goal_of(log.follow, log)


## Every mistake in the quests' own part (StoryBook.validate() reads their people and events with the chapters').
func validate(book: StoryBook) -> Array[String]:
	var out: Array[String] = problems.duplicate()
	var set_flags: Array[String] = []
	for id: String in book.events:
		for flag: Variant in book.events[id].get("set", []):
			set_flags.append(str(flag))
	for id: String in things:
		set_flags.append(str(things[id].get("sets", "")))
		set_flags.append(str(things[id].get("met", "")))
	for id: String in quests:
		var q: Dictionary = quests[id]
		for key: String in ["title", "about", "prize"]:
			if str(q.get(key, "")).is_empty():
				out.append("quest '%s' has no %s" % [id, key])
		var parts: Array = q.get("parts", [])
		if parts.size() < PARTS.x or parts.size() > PARTS.y:
			out.append("quest '%s' has %d parts, not %d to %d" % [id, parts.size(), PARTS.x, PARTS.y])
		if not set_flags.has(QuestLog.flag_of(id, QuestLog.STARTED)):
			out.append("nothing begins quest '%s'" % id)
		for part: Dictionary in parts:
			if str(part.get("name", "")).is_empty() or (part.get("steps", []) as Array).is_empty():
				out.append("quest '%s' has a part with no name or no steps" % id)
			for step: Dictionary in part.get("steps", []):
				var until: String = str(step.get("until", ""))
				if not until.begins_with(QuestLog.flag_of(id, "")) or not set_flags.has(until):
					out.append("quest '%s' waits for a flag of its own that nothing sets: '%s'" % [id, until])
				if str(step.get("goal", "")).is_empty():
					out.append("quest '%s' has a step with no goal" % id)
	for id: String in things:
		var t: Dictionary = things[id]
		if not QuestThing.KINDS.has(str(t.get("kind", ""))):
			out.append("the thing '%s' is of a kind this version does not know: %s" % [id, t.get("kind", "")])
			continue
		if not GamePlaces.has(str(t.get("area", ""))):
			out.append("the thing '%s' is in a place this version does not know: %s" % [id, t.get("area", "")])
		if not t.get("at") is Array or (t["at"] as Array).size() != 2:
			out.append("the thing '%s' has no 'at' [x, z]" % id)
		for event: String in QuestThing.events_in(t):
			if not book.events.has(event):
				out.append("the thing '%s' leads to an event that is not there: %s" % [id, event])
		out.append_array(QuestThing.problems_of(id, t))
	for id: String in book.events:
		var show: String = str(book.events[id].get("show", ""))
		if show.begins_with(SHOW) and not things.has(show.trim_prefix(SHOW)):
			out.append("event '%s' shows a thing that is not there: %s" % [id, show])
		if book.events[id].has("look") and not things.has(str(book.events[id]["look"])):
			out.append("event '%s' looks at a thing that is not there: %s" % [id, book.events[id]["look"]])
		if book.events[id].get("from") is String and not things.has(str(book.events[id]["from"]).trim_prefix(SHOW)):
			out.append("event '%s' has somebody come out of a thing that is not there: %s" % [id, book.events[id]["from"]])
	return out
