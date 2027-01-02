class_name QuestPrints
extends QuestThing
## A trail to follow over the ground. It comes in legs ("legs"), each a fork: a few trails of prints from one spot, each with a
## mark of its own (MARKS), and only one of them is the one the quest is about ("true"). The prints come up out of the ground as
## the tamer walks along them. At the end of the true one the next leg begins; at the end of another there is something else (its
## "end" event), those prints fade, and the fork is still there to try again. The last true trail's end solves it, however the
## player came there.

## What a trail's prints look like: a cell of the picture (scripts/story/quests/paint_quest_art.py).
const MARKS: Dictionary[String, int] = {"eye": 0, "star": 1, "paw": 2, "duck": 3}
const PICTURE: String = "res://assets/story/quests/prints.png"
const SHADER: String = "res://assets/story/quests/prints.gdshader"
## A print's size and the way between two (m), and how far they stand off the trail's middle on either side.
const SIZE: Vector2 = Vector2(0.34, 0.58)
const STRIDE: float = 0.72
const ASIDE: float = 0.17
## The tamer this near a print brings it up; the first FIRST of each trail are there at once.
const SHOWS_AT: float = 5.0
const FIRST: int = 3
const RISE: float = 2.2
## This near a trail's end is there.
const END: float = 1.5
## A wrong trail's prints once the player has been to its end.
const TIRED: float = 0.3
const UP: float = 0.035

## The leg the player is on.
var leg: int = 0
## Each trail of the legs so far: {leg, right, prints (MultiMeshInstance3D), at: [Vector3], seen: [float], end: Vector2, told}.
var trails: Array[Dictionary] = []


static func problems(thing_id: String, thing: Dictionary) -> Array[String]:
	var out: Array[String] = []
	var legs: Array = thing.get("legs", [])
	if legs.is_empty() or str(thing.get("sets", "")).is_empty():
		out.append("the prints '%s' lead nowhere (no legs, or no flag to set)" % thing_id)
	for i: int in legs.size():
		var right: int = 0
		var marks: Array[String] = []
		for trail: Dictionary in legs[i].get("trails", []):
			var mark: String = str(trail.get("mark", ""))
			if not MARKS.has(mark) or marks.has(mark):
				out.append("leg %d of the prints '%s' has a mark nobody can tell apart: '%s'" % [i, thing_id, mark])
			marks.append(mark)
			right += 1 if trail.get("true", false) else 0
			if (trail.get("line", []) as Array).size() < 2:
				out.append("leg %d of the prints '%s' has a trail with no length" % [i, thing_id])
			if not trail.get("true", false) and not trail.has("end"):
				out.append("leg %d of the prints '%s' has a wrong trail with nothing at its end" % [i, thing_id])
		if right != 1:
			out.append("leg %d of the prints '%s' has %d right trails, not one" % [i, thing_id, right])
	return out


static func files(_thing: Dictionary) -> Array[String]:
	return [PICTURE, SHADER]


func build() -> void:
	# The prints lie in the world, not round its own spot.
	position = Vector3.ZERO
	rotation = Vector3.ZERO
	while leg < _legs().size() - 1 and meets([_leg_flag(leg)]):
		_lay(leg, true)
		leg += 1
	_lay(leg, false)


func _legs() -> Array:
	return data["legs"]


## The flag that keeps leg `index` done.
func _leg_flag(index: int) -> String:
	return QuestLog.flag_of(str(data["quest"]), "%s-%d" % [id, index + 1])


## Where the quest's trail starts from: near its fork (for the calm round it, and the tests).
func gap(feet: Vector2) -> float:
	var best: float = INF
	for trail: Dictionary in trails:
		for at: Vector3 in trail["at"]:
			best = minf(best, feet.distance_to(Vector2(at.x, at.z)))
	return best


func prompt(_feet: Vector2) -> String:
	return ""


## Lays leg `index`'s trails; `whole`: all their prints are up (walked before).
func _lay(index: int, whole: bool) -> void:
	for trail: Dictionary in _legs()[index]["trails"]:
		var right: bool = trail.get("true", false)
		if whole and not right:
			continue
		var line: Array[Vector2] = []
		for at: Array in trail["line"]:
			line.append(Vector2(float(at[0]), float(at[1])))
		_add_trail(index, right, str(trail["mark"]), line, whole, str(trail.get("end", "")))


func _add_trail(index: int, right: bool, mark: String, line: Array[Vector2], whole: bool, end: String) -> void:
	var spots: Array[Transform3D] = []
	var at: Array[Vector3] = []
	var side: float = 1.0
	var left_over: float = STRIDE * 0.5
	for i: int in line.size() - 1:
		var way: Vector2 = line[i + 1] - line[i]
		var on: Vector2 = way.normalized()
		var gone: float = left_over
		while gone < way.length():
			var middle: Vector2 = line[i] + on * gone + Vector2(-on.y, on.x) * ASIDE * side
			spots.append(_flat(middle, on))
			at.append(spots[-1].origin)
			side = -side
			gone += STRIDE
		left_over = gone - way.length()
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.use_colors = true
	var quad := PlaneMesh.new()
	quad.size = SIZE
	var look := ShaderMaterial.new()
	look.shader = load(SHADER) as Shader
	look.set_shader_parameter(&"picture", load(PICTURE))
	look.set_shader_parameter(&"cell", MARKS[mark])
	quad.material = look
	many.mesh = quad
	many.instance_count = spots.size()
	var seen: Array[float] = []
	for k: int in spots.size():
		many.set_instance_transform(k, spots[k])
		seen.append(1.0 if whole else 0.0)
		many.set_instance_color(k, Color(1.0, 1.0, 1.0, seen[k]))
	var prints := MultiMeshInstance3D.new()
	prints.name = "Trail%d_%s" % [index, mark]
	prints.multimesh = many
	prints.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(prints)
	trails.append({"leg": index, "right": right, "prints": prints, "at": at, "seen": seen, "end": line[-1], "told": end if not whole else "",
			"tired": false})


## A print's place on the ground at `at`, pointing `on`'s way and leaning with the slope.
func _flat(at: Vector2, on: Vector2) -> Transform3D:
	var e: float = 0.25
	var area: String = str(data["area"])
	var slope := Vector3(spot(area, [at.x - e, at.y]).y - spot(area, [at.x + e, at.y]).y, 2.0 * e,
			spot(area, [at.x, at.y - e]).y - spot(area, [at.x, at.y + e]).y).normalized()
	var ground: Vector3 = here([at.x, at.y])
	# The picture's top is the toes: along -z of the quad.
	var from: Vector3 = here([at.x - on.x, at.y - on.y])
	var ahead: Vector3 = Vector3(on.x, 0.0, on.y) if area == GamePlaces.HEARTHFIELD else (ground - from) * Vector3(1.0, 0.0, 1.0)
	var back: Vector3 = -(ahead - slope * ahead.dot(slope)).normalized()
	return Transform3D(Basis(slope.cross(back), slope, back), ground + slope * UP)


func step(delta: float, feet: Vector2, free: bool) -> void:
	for trail: Dictionary in trails:
		_bring_up(trail, delta, feet)
	if not free or is_solved():
		return
	var last: Dictionary = {}
	for trail: Dictionary in _legs()[-1]["trails"]:
		if trail.get("true", false):
			last = trail
	if feet.distance_to(_world(last["line"][-1])) <= END:
		solved()
		return
	for trail: Dictionary in trails:
		if int(trail["leg"]) != leg or feet.distance_to(_world([trail["end"].x, trail["end"].y])) > END:
			continue
		if trail["right"]:
			quests.keep_flag(_leg_flag(leg))
			GameAudio.of(self).sfx("beat_good", 0.9 + 0.15 * leg)
			leg += 1
			_lay(leg, false)
			return
		if not str(trail["told"]).is_empty():
			quests.tell_event(str(trail["told"]))
			trail["told"] = ""
			trail["tired"] = true
			return


## [x, z] of the data in the world.
func _world(at: Array) -> Vector2:
	var there: Vector3 = here(at)
	return Vector2(there.x, there.z)


func _bring_up(trail: Dictionary, delta: float, feet: Vector2) -> void:
	var many: MultiMesh = (trail["prints"] as MultiMeshInstance3D).multimesh
	var seen: Array[float] = trail["seen"]
	var at: Array[Vector3] = trail["at"]
	for k: int in at.size():
		var wanted: float = seen[k]
		if trail["tired"]:
			wanted = minf(seen[k], TIRED)
		elif k < FIRST or feet.distance_to(Vector2(at[k].x, at[k].z)) < SHOWS_AT:
			wanted = 1.0
		if wanted != seen[k]:
			seen[k] = move_toward(seen[k], wanted, delta * RISE)
			many.set_instance_color(k, Color(1.0, 1.0, 1.0, seen[k]))
