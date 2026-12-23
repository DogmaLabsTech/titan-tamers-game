class_name GameTitans
extends Node
## Autoload "Titans": every titan species and move, read from data/titans.json.
## Read only: the player's own titans live in the save (autoload "Save"), which points here by id.

const DATA_PATH: String = "res://data/titans.json"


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


## The running "Titans" autoload. Use this rather than the bare name Titans: scene builders and
## tests run as scripts where autoload names do not compile.
static func of(node: Node) -> GameTitans:
	return node.get_node("/root/Titans") as GameTitans


func _ready() -> void:
	if not load_from(DATA_PATH):
		push_error("Titans: could not load " + DATA_PATH)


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
	return not _titans.is_empty()


## Every species, in Titan-dex order (the data file's).
func all() -> Array[Titan]:
	return _titans.duplicate()


func count() -> int:
	return _titans.size()


## The species with this id, or null.
func get_titan(id: String) -> Titan:
	return _by_id.get(id, null)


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
