class_name GameTitans
extends Node
## Autoload "Titans": every titan species and move, read from data/titans.json and
## data/new_titans.json.
## Read only: the player's own titans live in the save (autoload "Save"), which points here by id.

const DATA_PATH: String = "res://data/titans.json"
## Behind a dark titan's id in look_id(). No id holds it.
const DARK_MARK: String = "*"
## The titans that only come out of the Fusion Lab (scripts/fusion/), in the same shape plus "from": the two they are made of. They
## have a file of their own, so titans.json holds only the titans there are to catch.
const FUSIONS_PATH: String = "res://data/fusions.json"
## More titans and their moves, in titans.json's shape. They are caught and counted like the others and come after them, so no card
## changes its number.
const NEW_PATH: String = "res://data/new_titans.json"


## One titan species.
class Titan:
	extends RefCounted
	var id: String
	var name: String
	var type: String  # fire, water, nature, storm or cosmic
	var stage: int  # 1 cute, 2 tougher, 3 kaiju
	var rarity: String  # common, rare, epic or legendary
	var hp: int
	var atk: int
	var def: int
	var spd: int
	var moves: PackedStringArray
	var evolves_to: String  # empty when this is the last stage
	var evolves_at_level: int  # 0 when it does not evolve
	var card: String
	var card_back: String
	var cutout: String
	var cutout_back: String
	var icon: String
	var flavor: String
	var lore: String
	var from_drawing: bool
	var in_packs: bool
	var is_new: bool = false  # from data/new_titans.json: an older version of the game does not know it
	var fused_from: PackedStringArray  # the two titans it is made of in the Fusion Lab; empty for every other titan
	## The dark one of its kind that the night brings out (dark_of): the same titan in black and purple dust (NightDust).
	var dark: bool = false

	## What a picture or a look of this titan is kept by: its id, and a mark behind it for the dark one.
	func look_id() -> String:
		return id + DARK_MARK if dark else id


## One battle move.
class Move:
	extends RefCounted
	var id: String
	var name: String
	var icon: String
	var kind: String  # attack, guard, heal or special
	var type: String  # empty for moves with no type
	var power: int


var starter_id: String = ""
var _titans: Array[Titan] = []
var _by_id: Dictionary[String, Titan] = {}
var _moves: Dictionary[String, Move] = {}
## The dark ones asked for so far: one of each kind, so two of a kind are the same species object.
var _dark: Dictionary[String, Titan] = {}
var _fusions: Array[Titan] = []
## Coins a fusion costs, and the badge that opens the lab (data/fusions.json).
var fusion_cost: int = 150
var fusion_badge: String = "first"


## The running "Titans" autoload. Use this rather than the bare name Titans: scene builders and
## tests run as scripts where autoload names do not compile.
static func of(node: Node) -> GameTitans:
	return node.get_node("/root/Titans") as GameTitans


func _ready() -> void:
	if not load_from(DATA_PATH):
		push_error("Titans: could not load " + DATA_PATH)
	if not load_new(NEW_PATH):
		push_error("Titans: could not load " + NEW_PATH)
	if not load_fusions(FUSIONS_PATH):
		push_error("Titans: could not load " + FUSIONS_PATH)


## Reads the titan file. Returns false (and warns why) when it is missing or malformed; parts of
## the wrong shape are skipped or read as empty, never a crash.
func load_from(path: String) -> bool:
	var text: String = FileAccess.get_file_as_string(path)
	if text.is_empty():
		push_warning("Titans: empty or missing file " + path)
		return false
	var json := JSON.new()
	if json.parse(text) != OK or not json.data is Dictionary:
		push_warning("Titans: not a JSON object: " + path)
		return false
	var data: Dictionary = json.data
	_titans.clear()
	_by_id.clear()
	_moves.clear()
	_dark.clear()
	starter_id = str(data.get("starter", ""))
	for raw: Variant in _list(data, "titans"):
		if raw is Dictionary:
			var t: Titan = _titan_from(raw)
			_titans.append(t)
			_by_id[t.id] = t
	for raw: Variant in _list(data, "moves"):
		if raw is Dictionary:
			var m: Move = _move_from(raw)
			_moves[m.id] = m
	for t: Titan in _fusions:
		_by_id[t.id] = t
	return not _titans.is_empty()


## Adds the titans and moves of a file like titans.json to the ones there are. One with an id another has is left out.
func load_new(path: String) -> bool:
	var json := JSON.new()
	if json.parse(FileAccess.get_file_as_string(path)) != OK or not json.data is Dictionary:
		push_warning("Titans: not a JSON object: " + path)
		return false
	var found: int = 0
	for raw: Variant in _list(json.data, "moves"):
		if raw is Dictionary and not _moves.has(str(raw.get("id", ""))):
			var m: Move = _move_from(raw)
			_moves[m.id] = m
	for raw: Variant in _list(json.data, "titans"):
		if not raw is Dictionary:
			continue
		var t: Titan = _titan_from(raw)
		if t.id.is_empty() or _by_id.has(t.id):
			push_warning("Titans: '%s' in %s is there already; left out" % [t.id, path])
			continue
		t.is_new = true
		_titans.append(t)
		_by_id[t.id] = t
		found += 1
	return found > 0


## Reads the fused titans. Same rules as load_from(); one with an id another titan has, or not made of two known titans, is left out.
func load_fusions(path: String) -> bool:
	var json := JSON.new()
	if json.parse(FileAccess.get_file_as_string(path)) != OK or not json.data is Dictionary:
		push_warning("Titans: not a JSON object: " + path)
		return false
	var data: Dictionary = json.data
	for t: Titan in _fusions:
		_by_id.erase(t.id)
	_fusions.clear()
	fusion_cost = maxi(0, int(data.get("cost", fusion_cost)))
	fusion_badge = str(data.get("badge", fusion_badge))
	for raw: Variant in _list(data, "titans"):
		if not raw is Dictionary:
			continue
		var t: Titan = _titan_from(raw)
		t.fused_from = PackedStringArray(_list(raw, "from"))
		if t.id.is_empty() or _by_id.has(t.id) or t.fused_from.size() != 2 or not _by_id.has(t.fused_from[0]) or not _by_id.has(t.fused_from[1]):
			push_warning("Titans: %s in %s cannot be made; left out" % [t.id, path])
			continue
		_fusions.append(t)
		_by_id[t.id] = t
	return not _fusions.is_empty()


## The titans the Fusion Lab can make. They are in no other list: all() and count() are the titans to catch.
func fusions() -> Array[Titan]:
	return _fusions.duplicate()


## Every species in Titan-dex order, and after them the fusions that are in `had` (a set of ids): nobody misses one they never made.
func all_with(had: Dictionary) -> Array[Titan]:
	var found: Array[Titan] = all()
	for t: Titan in _fusions:
		if had.has(t.id):
			found.append(t)
	return found


## Every species there is to catch, in Titan-dex order (data/titans.json's, then data/new_titans.json's), without the fusions.
func all() -> Array[Titan]:
	return _titans.duplicate()


func count() -> int:
	return _titans.size()


## The species with this id, or null. With DARK_MARK behind it (Titan.look_id) the dark one of its kind (dark_of).
func get_titan(id: String) -> Titan:
	if id.ends_with(DARK_MARK):
		return dark_of(id.trim_suffix(DARK_MARK))
	return _by_id.get(id, null)


## The dark one of this kind (NightDust): the same id, type, numbers and moves, with a name and a look of its own. Null for
## an id there is no titan of. all() does not list them: a dark titan is no new kind for the Titan-dex or the packs.
func dark_of(id: String) -> Titan:
	var plain: Titan = _by_id.get(id, null)
	if plain == null or _dark.has(id):
		return _dark.get(id, null)
	var made := Titan.new()
	for field: Dictionary in plain.get_property_list():
		if int(field["usage"]) & PROPERTY_USAGE_SCRIPT_VARIABLE:
			made.set(field["name"], plain.get(field["name"]))
	made.dark = true
	made.name = NightDust.NAME % plain.name
	_dark[id] = made
	return made


## The move with this id, or null.
func get_move(id: String) -> Move:
	return _moves.get(id, null)


func _titan_from(d: Dictionary) -> Titan:
	var t := Titan.new()
	t.id = str(d.get("id", ""))
	t.name = str(d.get("name", ""))
	t.type = str(d.get("type", ""))
	t.stage = int(d.get("stage", 1))
	t.rarity = str(d.get("rarity", ""))
	var stats: Dictionary = _object(d, "stats")
	t.hp = int(stats.get("hp", 0))
	t.atk = int(stats.get("atk", 0))
	t.def = int(stats.get("def", 0))
	t.spd = int(stats.get("spd", 0))
	t.moves = PackedStringArray(_list(d, "moves"))
	t.evolves_to = str(d.get("evolves_to", ""))
	t.evolves_at_level = int(d.get("evolves_at_level", 0))
	var art: Dictionary = _object(d, "art")
	t.card = str(art.get("card", ""))
	t.card_back = str(art.get("card_back", ""))
	t.cutout = str(art.get("cutout", ""))
	t.cutout_back = str(art.get("cutout_back", ""))
	t.icon = str(d.get("icon", ""))
	t.flavor = str(d.get("flavor", ""))
	t.lore = str(d.get("lore", ""))
	t.from_drawing = bool(d.get("from_drawing", false))
	t.in_packs = bool(d.get("in_packs", false))
	return t


## d[key] when it is a list, else an empty one.
func _list(d: Dictionary, key: String) -> Array:
	var value: Variant = d.get(key)
	return value if value is Array else []


## d[key] when it is an object, else an empty one.
func _object(d: Dictionary, key: String) -> Dictionary:
	var value: Variant = d.get(key)
	return value if value is Dictionary else {}


func _move_from(d: Dictionary) -> Move:
	var m := Move.new()
	m.id = str(d.get("id", ""))
	m.name = str(d.get("name", ""))
	m.icon = str(d.get("icon", ""))
	m.kind = str(d.get("kind", ""))
	m.type = str(d.get("type", ""))
	m.power = int(d.get("power", 0))
	return m
