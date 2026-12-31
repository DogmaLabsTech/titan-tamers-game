class_name QuestCrates
extends QuestThing
## Crates to push over a floor of squares until there is a way across. "map": rows of letters, north first: "#" something that
## stands there, "." floor, "c" a crate, "o" a hole (nobody steps into it; a crate pushed in fills it, and is floor from then on).
## "at" is the middle of the top left square, "step" a square's width. The button by a crate pushes it away from the tamer. The
## lever ("lever": [x, z]) puts them all back, so nobody is ever stuck. Solved once the tamer stands on "goal" ([x, z]).

const CRATE: String = "crate"
const HOLE: String = "hole"
const PLUG: String = "crate-top"
const LEVER: String = "lever"
const PUSH: String = "Push"
const AGAIN: String = "Start over"
const PUSH_TIME: float = 0.32
const NEAR_CRATE: float = 1.35

## Square -> crate node.
var crates: Dictionary[Vector2i, Node3D] = {}
var holes: Dictionary[Vector2i, Node3D] = {}
var pushes: int = 0
var _walls: Array[Vector2i] = []
var _lever: Node3D
var _moving: float = 0.0


static func problems(thing_id: String, thing: Dictionary) -> Array[String]:
	var all: String = "".join(thing.get("map", []))
	if all.count("c") < all.count("o") or all.count("o") == 0 or not thing.has("lever") or not thing.has("goal") or not thing.has("sets"):
		return ["the crates '%s' cannot be solved: too few crates, no hole, no lever, no goal or no flag" % thing_id]
	return []


static func files(_thing: Dictionary) -> Array[String]:
	return [MODELS % CRATE, MODELS % HOLE, MODELS % PLUG, MODELS % LEVER]


func build() -> void:
	super()
	_lever = model_of(LEVER)
	add_child(_lever)
	_lever.global_position = here(data["lever"])
	_lever.add_child(post(0.25, 1.2))
	_set_out()


func _wide() -> float:
	return float(data.get("step", 1.2))


func spot_of(square: Vector2i) -> Vector3:
	return here([float(data["at"][0]) + square.x * _wide(), float(data["at"][1]) + square.y * _wide()])


## Everything where it began.
func _set_out() -> void:
	for node: Node3D in crates.values() + holes.values():
		node.queue_free()
	crates.clear()
	holes.clear()
	_walls.clear()
	var map: Array = data["map"]
	for row: int in map.size():
		for column: int in str(map[row]).length():
			var square := Vector2i(column, row)
			match str(map[row])[column]:
				"#":
					_walls.append(square)
				"c":
					crates[square] = _put(CRATE, square)
					crates[square].add_child(_block())
				"o":
					var hole: Node3D = _put(HOLE, square)
					holes[square] = hole
					if is_solved():
						_fill(square)
					else:
						hole.add_child(_block())


func _put(model: String, square: Vector2i) -> Node3D:
	var out: Node3D = model_of(model)
	add_child(out)
	out.global_position = spot_of(square)
	return out


func _block() -> StaticBody3D:
	var out := StaticBody3D.new()
	out.name = "Body"
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(_wide() * 0.94, 1.1, _wide() * 0.94)
	shape.shape = box
	shape.position.y = 0.55
	out.add_child(shape)
	return out


func _fill(square: Vector2i) -> void:
	var hole: Node3D = holes[square]
	holes.erase(square)
	hole.queue_free()
	_put(PLUG, square).name = "Plug_%d_%d" % [square.x, square.y]


func playing() -> bool:
	return not is_solved() and meets(data.get("plays", []))


func calm() -> float:
	return 0.0


func gap(feet: Vector2) -> float:
	var best: float = feet.distance_to(Vector2(_lever.global_position.x, _lever.global_position.z))
	for square: Vector2i in crates:
		best = minf(best, feet.distance_to(_flat(spot_of(square))))
	return best


static func _flat(at: Vector3) -> Vector2:
	return Vector2(at.x, at.z)


## [the crate the tamer can push now, the way it would go] ([] for none).
func push_from(feet: Vector2) -> Array:
	var best: Array = []
	var near_by: float = NEAR_CRATE
	for square: Vector2i in crates:
		var off: Vector2 = _flat(spot_of(square)) - feet
		var way := Vector2i(signi(roundi(off.x * 100.0)), 0) if absf(off.x) > absf(off.y) else Vector2i(0, signi(roundi(off.y * 100.0)))
		var aside: float = absf(off.y) if way.x != 0 else absf(off.x)
		if off.length() < near_by and aside < _wide() * 0.42 and _free(square + way):
			near_by = off.length()
			best = [square, way]
	return best


func _free(square: Vector2i) -> bool:
	var map: Array = data["map"]
	return square.y >= 0 and square.y < map.size() and square.x >= 0 and square.x < str(map[square.y]).length() \
			and not crates.has(square) and not _walls.has(square)


func prompt(feet: Vector2) -> String:
	if not playing() or _moving > 0.0:
		return ""
	if feet.distance_to(_flat(_lever.global_position)) < REACH and push_from(feet).is_empty():
		return AGAIN
	return PUSH if not push_from(feet).is_empty() else ""


func use(feet: Vector2) -> void:
	var push: Array = push_from(feet)
	if push.is_empty():
		GameAudio.of(self).sfx("ball_rock", 0.7)
		_lever.rotation.z = -_lever.rotation.z
		for plug: Node in get_children():
			if plug.name.begins_with("Plug"):
				plug.queue_free()
		_set_out()
		return
	var from: Vector2i = push[0]
	var to: Vector2i = from + (push[1] as Vector2i)
	var crate: Node3D = crates[from]
	crates.erase(from)
	crates[to] = crate
	pushes += 1
	_moving = PUSH_TIME
	quests.story.tamer.turn_to(crate.global_position)
	GameAudio.of(self).sfx("ball_rock", 0.55)
	var tween: Tween = crate.create_tween()
	tween.tween_property(crate, "global_position", spot_of(to), PUSH_TIME).set_trans(Tween.TRANS_SINE)
	if holes.has(to):
		tween.tween_property(crate, "position:y", -1.0, 0.18).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
		tween.tween_callback(func() -> void:
			crates.erase(to)
			crate.queue_free()
			_fill(to)
			GameAudio.of(self).sfx("beat_good", 0.9))


func step(delta: float, feet: Vector2, free: bool) -> void:
	_moving = maxf(0.0, _moving - delta)
	if playing() and free and feet.distance_to(_flat(here(data["goal"]))) < 1.1:
		solved()
