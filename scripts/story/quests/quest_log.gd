class_name QuestLog
extends RefCounted
## One player's secret quests, in a section of the save of their own (FIELD, "quests"): what is done in each, and the quest
## whose next step the goal line shows. Party reads, merges and writes it with everything else, so each player's save has its own.
##
## A quest's flags are written "quest.<quest id>.<what>" in the story's data ("quest.gray-egg.started") and asked for and set
## like any story flag (Party.has_flag, set_flag): Party sends those here. The save holds them by quest:
##   "quests": {"done": {"gray-egg": ["started", "nest"]}, "follow": "gray-egg"}
## A save without the section has no quests begun, and gets one only once there is something to keep. What this version
## cannot read (a newer game's) is kept and written back.

const FIELD: String = "quests"
const MARK: String = "quest."
const STARTED: String = "started"

## Quest id -> what is done in it, in order.
var done: Dictionary[String, Array] = {}
## The quest the goal line follows ("" for none: the story's own goal).
var follow: String = ""
var _extra: Dictionary = {}
var _extra_done: Dictionary = {}
var _base_follow: String = ""
## A section of the wrong kind stays in the file until there is something to put in its place.
var _raw: Variant = null


static func read(save: GameSave) -> QuestLog:
	var log := QuestLog.new()
	var raw: Variant = save.get_field(FIELD)
	if not raw is Dictionary:
		log._raw = raw
		return log
	for key: Variant in raw:
		if str(key) != "done" and str(key) != "follow":
			log._extra[key] = raw[key]
	if raw.get("follow") is String:
		log.follow = raw["follow"]
	log._base_follow = log.follow
	var by_quest: Variant = raw.get("done")
	if by_quest is Dictionary:
		for id: Variant in by_quest:
			if not id is String or not by_quest[id] is Array:
				log._extra_done[id] = by_quest[id]
				continue
			for what: Variant in by_quest[id]:
				if what is String:
					log._add(id, what)
	return log


## Is `flag` one of a quest's?
static func owns(flag: String) -> bool:
	return flag.begins_with(MARK) and flag.count(".") >= 2


## The flag for `what` of quest `id`.
static func flag_of(id: String, what: String) -> String:
	return "%s%s.%s" % [MARK, id, what]


func has(flag: String) -> bool:
	var parts: PackedStringArray = flag.split(".", true, 2)
	return parts.size() == 3 and done.get(parts[1], []).has(parts[2])


func set_flag(flag: String) -> void:
	var parts: PackedStringArray = flag.split(".", true, 2)
	if parts.size() == 3 and not parts[1].is_empty() and not parts[2].is_empty():
		_add(parts[1], parts[2])


func _add(id: String, what: String) -> void:
	if not done.has(id):
		done[id] = []
	if not done[id].has(what):
		done[id].append(what)


func started(id: String) -> bool:
	return done.get(id, []).has(STARTED)


## Takes in what another copy of the game wrote meanwhile: nothing done is ever undone.
func merge(theirs: QuestLog) -> void:
	for id: String in theirs.done:
		for what: String in theirs.done[id]:
			_add(id, what)
	if follow == _base_follow:
		follow = theirs.follow
	_extra = theirs._extra
	_extra_done = theirs._extra_done
	_raw = theirs._raw


func put(save: GameSave) -> void:
	if done.is_empty() and _extra.is_empty() and _extra_done.is_empty():
		return  # Nothing begun: an old save gains no empty section, and one of the wrong kind stays as it was.
	var section: Dictionary = _extra.duplicate()
	var by_quest: Dictionary = _extra_done.duplicate()
	for id: String in done:
		by_quest[id] = done[id].duplicate()
	section["done"] = by_quest
	section["follow"] = follow
	save.set_field(FIELD, section)


## What is written now is what the next merge starts from.
func remember() -> void:
	_base_follow = follow
