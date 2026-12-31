class_name QuestGrid
extends QuestThing
## Pieces that each turn a quarter with a press, and something that has to get from one end to the other through them:
## - "theme": "pipes": water. Pieces "line" and "bend"; it flows from piece to piece where their ends meet.
## - "theme": "wind": a kite. Each "wheel" blows it straight on to the next one that stands that way.
## - "theme": "mirrors": a beam of light. It goes straight until a "mirror" throws it round a corner; a "wall" stops it.
## "cells": [{"c": [column, row], "piece", "turn": quarters now, "right": quarters that solve it (left out: it does not matter)}];
## "step": metres from one column to the next (or [x, z]); "start": {"c", "dir"} (0 north, 1 east, 2 south, 3 west) outside of
## the pieces, "goal": {"c"}. Its "at" is the middle of column 0, row 0. What is right shows at once, by the water, the kite or
## the light; after a while the button by a piece that is still wrong has a star over it.

const DIRS: Array[Vector2i] = [Vector2i(0, -1), Vector2i(1, 0), Vector2i(0, 1), Vector2i(-1, 0)]
const PIECES: Dictionary[String, Dictionary] = {
	"pipes": {"line": "tile-line", "bend": "tile-bend"},
	"wind": {"wheel": "wind-wheel"},
	"mirrors": {"mirror": "mirror", "wall": "dark-post"},
}
## What stands at the start and the goal, and what travels.
const ENDS: Dictionary[String, Array] = {"pipes": ["spring", "drain"], "wind": ["", "kite-stand"], "mirrors": ["sun-lamp", "sun-eye"]}
const KITE: String = "kite"
const WATER: Color = Color(0.3, 0.75, 1.0)
const DRY: Color = Color(0.36, 0.33, 0.36)
const BEAM: Color = Color(1.0, 0.86, 0.4)
const PIECE_REACH: float = 1.15
const TURN_TIME: float = 0.22
const KITE_SPEED: float = 5.0
const KITE_UP: float = 2.3
const TURN: Dictionary[String, String] = {"pipes": "Turn the pipe", "wind": "Turn the wheel", "mirrors": "Turn the mirror"}
## After this many presses a star shows a piece that is wrong.
const HELP_AFTER: int = 16

var turns: Array[int] = []
var presses: int = 0
var kite: Node3D
## The kite's way still to fly.
var flight: Array[Vector3] = []
var _nodes: Array[Node3D] = []
var _shown: Array[float] = []
var _looks: Array[StandardMaterial3D] = []
var _beam: Node3D
var _goal: Node3D
var _goal_look: StandardMaterial3D
var _star: Label3D
var _lands: bool = false
var _rest: float = 0.0


static func problems(thing_id: String, thing: Dictionary) -> Array[String]:
	var theme: String = str(thing.get("theme", ""))
	if not PIECES.has(theme) or not thing.has("sets") or not thing.has("start") or not thing.has("goal"):
		return ["the pieces '%s' have no theme this version knows, no start, no goal or no flag" % thing_id]
	var out: Array[String] = []
	var right: Array[int] = []
	var now: Array[int] = []
	for cell: Dictionary in thing.get("cells", []):
		if not PIECES[theme].has(str(cell.get("piece", ""))):
			out.append("the pieces '%s' have one of a kind that is not there: %s" % [thing_id, cell.get("piece", "")])
		now.append(int(cell.get("turn", 0)))
		right.append(int(cell.get("right", cell.get("turn", 0))))
	if not trace(thing, right)["there"]:
		out.append("the pieces '%s' do not lead to their goal, even turned right" % thing_id)
	if trace(thing, now)["there"]:
		out.append("the pieces '%s' are solved before anybody touches them" % thing_id)
	return out


static func files(thing: Dictionary) -> Array[String]:
	var theme: String = str(thing["theme"])
	var out: Array[String] = []
	for piece: String in PIECES[theme]:
		out.append(MODELS % PIECES[theme][piece])
	for end: String in ENDS[theme]:
		if not end.is_empty():
			out.append(MODELS % end)
	if theme == "wind":
		out.append(MODELS % KITE)
	return out


## Where it goes with the pieces turned as in `turned`: {"cells": the pieces on its way, "spots": [Vector2i], "there": at the goal}.
static func trace(thing: Dictionary, turned: Array[int]) -> Dictionary:
	var theme: String = str(thing["theme"])
	var at := Vector2i(int(thing["start"]["c"][0]), int(thing["start"]["c"][1]))
	var dir: int = int(thing["start"]["dir"])
	var goal := Vector2i(int(thing["goal"]["c"][0]), int(thing["goal"]["c"][1]))
	var by_spot: Dictionary[Vector2i, int] = {}
	var cells: Array = thing.get("cells", [])
	for i: int in cells.size():
		by_spot[Vector2i(int(cells[i]["c"][0]), int(cells[i]["c"][1]))] = i
	var on: Array[int] = []
	var spots: Array[Vector2i] = [at]
	for k: int in 60:
		at += DIRS[dir]
		if at == goal:
			spots.append(at)
			return {"cells": on, "spots": spots, "there": true}
		if absi(at.x) > 12 or absi(at.y) > 12:
			break
		if not by_spot.has(at):
			if theme == "pipes":
				break
			continue
		var i: int = by_spot[at]
		var out_dir: int = _through(theme, str(cells[i]["piece"]), turned[i], dir)
		if out_dir < 0:
			if theme != "pipes":
				spots.append(at)
			break
		if theme == "wind" and on.has(i):
			break  # Round and round.
		on.append(i)
		spots.append(at)
		dir = out_dir
	if theme != "pipes" and spots[-1] != at:
		spots.append(at)
	return {"cells": on, "spots": spots, "there": false}


## The way it goes on from a piece turned `turned`, coming along `dir` (-1: it does not).
static func _through(theme: String, piece: String, turned: int, dir: int) -> int:
	if theme == "wind":
		return posmod(turned, 4)
	if theme == "mirrors":
		if piece != "mirror":
			return -1
		return ([1, 0, 3, 2] if posmod(turned, 2) == 0 else [3, 2, 1, 0])[dir]
	var ends: Array[int] = [posmod(turned, 4), posmod(turned + (2 if piece == "line" else 1), 4)]
	var came: int = posmod(dir + 2, 4)
	if not ends.has(came):
		return -1
	return ends[1] if ends[0] == came else ends[0]


func _step() -> Vector2:
	var wide: Variant = data.get("step", 1.3)
	return Vector2(float(wide[0]), float(wide[1])) if wide is Array else Vector2(float(wide), float(wide))


## Column and row in the world.
func spot_of(cell: Vector2) -> Vector3:
	return here([float(data["at"][0]) + cell.x * _step().x, float(data["at"][1]) + cell.y * _step().y])


func theme() -> String:
	return str(data["theme"])


func build() -> void:
	super()
	rotation = Vector3.ZERO
	var cells: Array = data["cells"]
	for cell: Dictionary in cells:
		var node: Node3D = model_of(PIECES[theme()][str(cell["piece"])])
		add_child(node)
		node.global_position = spot_of(Vector2(cell["c"][0], cell["c"][1]))
		if theme() != "pipes":
			node.add_child(post(0.3, 1.5))
		turns.append(int(cell.get("right", cell.get("turn", 0))) if is_solved() else int(cell.get("turn", 0)))
		_shown.append(float(turns[-1]))
		_nodes.append(node)
		_looks.append(glowing(node, WATER if theme() == "pipes" else BEAM))
	for i: int in 2:
		var model: String = ENDS[theme()][i]
		if model.is_empty():
			continue
		var end: Node3D = model_of(model)
		add_child(end)
		end.global_position = spot_of(Vector2(data[["start", "goal"][i]]["c"][0], data[["start", "goal"][i]]["c"][1]))
		end.rotation.y = -PI / 2.0 * int(data[["start", "goal"][i]].get("dir", 0))
		if i == 1:
			_goal = end
			_goal_look = glowing(end, WATER if theme() == "pipes" else BEAM)
	if theme() == "wind":
		kite = model_of(KITE)
		add_child(kite)
		kite.global_position = (_goal.global_position + Vector3(0.0, 1.5, 0.0)) if is_solved() else _kite_home()
	_star = Label3D.new()
	_star.text = "★"
	_star.font_size = 96
	_star.outline_size = 22
	_star.pixel_size = 0.005
	_star.modulate = GameTheme.SUN
	_star.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	_star.no_depth_test = true
	_star.visible = false
	add_child(_star)
	_turned()
	_show(1.0)


func _kite_home() -> Vector3:
	return spot_of(Vector2(data["start"]["c"][0], data["start"]["c"][1])) + Vector3(0.0, KITE_UP, 0.0)


func playing() -> bool:
	return not is_solved() and meets(data.get("plays", []))


func calm() -> float:
	return 7.0 if playing() else 0.0


func piece_at(feet: Vector2) -> int:
	var best: int = -1
	var near_by: float = float(data.get("piece_reach", PIECE_REACH))
	for i: int in _nodes.size():
		var far: float = feet.distance_to(Vector2(_nodes[i].global_position.x, _nodes[i].global_position.z))
		if str(data["cells"][i]["piece"]) != "wall" and far < near_by:
			near_by = far
			best = i
	return best


func gap(feet: Vector2) -> float:
	var best: float = super(feet) if data.has("looks") else INF
	for node: Node3D in _nodes:
		best = minf(best, feet.distance_to(Vector2(node.global_position.x, node.global_position.z)))
	return best


func prompt(feet: Vector2) -> String:
	if not playing():
		return super(feet)
	return TURN[theme()] if piece_at(feet) >= 0 and not _lands else ""


func use(feet: Vector2) -> void:
	if not playing():
		super(feet)
		return
	var i: int = piece_at(feet)
	if i >= 0 and not _lands:
		turn_piece(i)


func turn_piece(i: int) -> void:
	turns[i] += 1
	presses += 1
	GameAudio.of(self).sfx("ball_rock", 1.1)
	_turned()


## The pieces stand anew: what travels goes its new way.
func _turned() -> void:
	var went: Dictionary = trace(data, turns)
	var there: bool = went["there"]
	match theme():
		"pipes":
			for i: int in _looks.size():
				set_glow(_looks[i], WATER if went["cells"].has(i) else DRY, 0.75 if went["cells"].has(i) else 0.0)
			set_glow(_goal_look, WATER if there else DRY, 1.0 if there else 0.0)
		"mirrors":
			if _beam != null:
				_beam.queue_free()
			_beam = Node3D.new()
			add_child(_beam)
			var spots: Array[Vector2i] = went["spots"]
			for k: int in spots.size() - 1:
				var from: Vector3 = spot_of(Vector2(spots[k])) + Vector3(0.0, 1.0, 0.0)
				var to: Vector3 = spot_of(Vector2(spots[k + 1]).clamp(_low(), _high())) + Vector3(0.0, 1.0, 0.0)
				_beam.add_child(line_of_light(to_local(from), to_local(to), BEAM, 0.045))
			set_glow(_goal_look, BEAM, 1.0 if there else 0.0)
		"wind":
			if kite != null and not is_solved():
				_fly(went)
				return
	if there and not is_solved():
		GameAudio.of(self).sfx("ball_open", 0.8)
		solved()


## The beam ends at the walls ("bounds": [low column, low row, high column, high row]).
func _low() -> Vector2:
	var b: Array = data.get("bounds", [-12, -12, 12, 12])
	return Vector2(float(b[0]), float(b[1]))


func _high() -> Vector2:
	var b: Array = data.get("bounds", [-12, -12, 12, 12])
	return Vector2(float(b[2]), float(b[3]))


## The kite goes home first when it is on its way already.
func _fly(went: Dictionary) -> void:
	flight.clear()
	if kite.global_position.distance_to(_kite_home()) > 0.2:
		flight.append(_kite_home())
	var spots: Array[Vector2i] = went["spots"]
	_lands = went["there"]
	for k: int in range(1, spots.size()):
		var spot: Vector2 = Vector2(spots[k])
		if k == spots.size() - 1 and not _lands:
			spot = spot.clamp(Vector2(spots[k - 1]) - Vector2.ONE * 1.2, Vector2(spots[k - 1]) + Vector2.ONE * 1.2)
		flight.append(spot_of(spot) + Vector3(0.0, KITE_UP, 0.0))
	if _lands:
		flight[-1] = _goal.global_position + Vector3(0.0, 1.5, 0.0)
	else:
		flight.append(_kite_home())


func step(delta: float, feet: Vector2, _free: bool) -> void:
	_show(delta)
	if kite != null:
		_kite_flies(delta)
	var wrong: int = -1
	if playing() and presses >= HELP_AFTER:
		for i: int in _nodes.size():
			var cell: Dictionary = data["cells"][i]
			var round_: int = 2 if theme() == "mirrors" or str(cell["piece"]) == "line" else 4
			if cell.has("right") and posmod(turns[i] - int(cell["right"]), round_) != 0:
				wrong = i
				break
	_star.visible = wrong >= 0 and gap(feet) < 9.0
	if wrong >= 0:
		_star.global_position = _nodes[wrong].global_position + Vector3(0.0, 1.9 + 0.12 * sin(Time.get_ticks_msec() / 200.0), 0.0)


func _show(delta: float) -> void:
	for i: int in _nodes.size():
		_shown[i] = move_toward(_shown[i], float(turns[i]), delta / TURN_TIME)
		_nodes[i].rotation.y = -(PI / 2.0) * _shown[i]
		var blades: Node3D = _nodes[i].get_node_or_null("Blades") as Node3D
		if blades != null:
			blades.rotation.z += delta * 5.0


func _kite_flies(delta: float) -> void:
	var time: float = Time.get_ticks_msec() / 1000.0
	kite.rotation.z = 0.18 * sin(time * 2.3)
	if flight.is_empty():
		_rest += delta
		if not is_solved():
			kite.global_position.y = _kite_home().y + 0.12 * sin(time * 1.6)
		return
	var way: Vector3 = flight[0] - kite.global_position
	if way.length() > 0.05:
		kite.rotation.y = rotate_toward(kite.rotation.y, atan2(way.x, way.z), 4.0 * delta)
	kite.global_position = kite.global_position.move_toward(flight[0], KITE_SPEED * delta)
	if way.length() > 0.05:
		return
	flight.pop_front()
	if flight.is_empty() and _lands:
		GameAudio.of(self).sfx("ball_open", 0.8)
		_lands = false
		solved()
