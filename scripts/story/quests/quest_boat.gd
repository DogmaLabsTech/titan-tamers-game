class_name QuestBoat
extends QuestThing
## A boat to guide home in the dark. It waits at each of its "stops"; from one to the next there are two ways, marked with
## buoys: "ways": [{"yellow": [spots], "blue": [spots], "rock": "yellow"}] and a rock lies in one of them. The player sees the
## rock and shines the lamp ("lamps": {"yellow", "blue"}: where each stands) of the other way. Into a rock it only goes bonk, and
## comes back to the stop. Each stretch done is kept in the save; the last stop is home.

const BOAT: String = "boat"
const LAMP: String = "shore-lamp"
const BUOY: String = "buoy"
const ROCK: String = "water-rock"
const WAYS: Array[String] = ["yellow", "blue"]
const COLOURS: Dictionary[String, Color] = {"yellow": Color(1.0, 0.68, 0.02), "blue": Color(0.05, 0.35, 1.0)}
const SHINE: Dictionary[String, String] = {"yellow": "Shine the yellow lamp", "blue": "Shine the blue lamp"}
const LAMP_REACH: float = 1.5
const SPEED: float = 1.9
const BACK_SPEED: float = 1.4

var at_stop: int = 0
## Where it still has to go now ([]: it waits).
var course: Array[Vector3] = []
var bumped: bool = false
var boat: Node3D
var _lamps: Dictionary[String, Node3D] = {}
var _looks: Dictionary[String, StandardMaterial3D] = {}
var _lit: String = ""
var _rock_now: Vector3 = Vector3.INF
var _wobble: float = 0.0


static func problems(thing_id: String, thing: Dictionary) -> Array[String]:
	var out: Array[String] = []
	if (thing.get("stops", []) as Array).size() != (thing.get("ways", []) as Array).size() + 1 or not thing.has("sets"):
		out.append("the boat '%s' needs one stop more than it has ways, and a flag to set" % thing_id)
	for way: Dictionary in thing.get("ways", []):
		if not WAYS.has(str(way.get("rock", ""))) or not way.has("yellow") or not way.has("blue"):
			out.append("the boat '%s' has a stretch without two ways, or a rock in neither" % thing_id)
	return out


static func files(_thing: Dictionary) -> Array[String]:
	return [MODELS % BOAT, MODELS % LAMP, MODELS % BUOY, MODELS % ROCK]


func build() -> void:
	super()
	var up := Vector3(0.0, float(data.get("water", 0.0)), 0.0)
	for way: String in WAYS:
		var lamp: Node3D = model_of(LAMP)
		add_child(lamp)
		lamp.global_position = here(data["lamps"][way])
		lamp.global_rotation.y = deg_to_rad(float(data.get("lamps_face", 0.0)))
		lamp.add_child(post(0.3, 1.6))
		_lamps[way] = lamp
		_looks[way] = glowing(lamp, COLOURS[way])
	for i: int in (data["ways"] as Array).size():
		var stretch: Dictionary = data["ways"][i]
		for way: String in WAYS:
			for spot: Variant in stretch[way]:
				var buoy: Node3D = model_of(BUOY)
				add_child(buoy)
				buoy.global_position = here(spot) + up
				buoy.scale = Vector3.ONE * 1.5
				var look: StandardMaterial3D = glowing(buoy, COLOURS[way])
				set_glow(look, COLOURS[way], 0.6)
		var rock: Node3D = model_of(ROCK)
		add_child(rock)
		rock.global_position = here(_middle(i, str(stretch["rock"]))) + up
		rock.rotation.y = i * 1.3
		rock.scale = Vector3.ONE * 1.15
	while at_stop < (data["ways"] as Array).size() and meets([_flag(at_stop)]):
		at_stop += 1
	if is_solved():
		at_stop = (data["ways"] as Array).size()
	boat = model_of(BOAT)
	add_child(boat)
	boat.global_position = here(data["stops"][at_stop]) + up


func _middle(stretch: int, way: String) -> Variant:
	var spots: Array = data["ways"][stretch][way]
	return data["ways"][stretch].get("rock_at", spots[spots.size() / 2])


func _flag(stretch: int) -> String:
	return QuestLog.flag_of(str(data["quest"]), "%s-%d" % [id, stretch + 1])


func playing() -> bool:
	return not is_solved() and meets(data.get("plays", []))


func calm() -> float:
	return 8.0 if playing() else 0.0


func gap(feet: Vector2) -> float:
	var best: float = INF
	for way: String in _lamps:
		best = minf(best, feet.distance_to(Vector2(_lamps[way].global_position.x, _lamps[way].global_position.z)))
	return best


func lamp_at(feet: Vector2) -> String:
	for way: String in _lamps:
		var there := Vector2(_lamps[way].global_position.x, _lamps[way].global_position.z)
		if feet.distance_to(there) < LAMP_REACH and feet.distance_to(there) <= gap(feet) + 0.001:
			return way
	return ""


func prompt(feet: Vector2) -> String:
	if not playing():
		return super(feet)
	var way: String = lamp_at(feet)
	return SHINE[way] if not way.is_empty() and course.is_empty() else ""


func use(feet: Vector2) -> void:
	if not playing():
		super(feet)
		return
	var way: String = lamp_at(feet)
	if way.is_empty() or not course.is_empty():
		return
	quests.story.tamer.turn_to(boat.global_position)
	_lit = way
	bumped = false
	var up := Vector3(0.0, float(data.get("water", 0.0)), 0.0)
	var stretch: Dictionary = data["ways"][at_stop]
	GameAudio.of(self).sfx("beat_good", 1.0)
	for spot: Variant in stretch[way]:
		if str(stretch["rock"]) == way and spot == _middle(at_stop, way):
			_rock_now = here(spot) + up
			break
		course.append(here(spot) + up)
	if str(stretch["rock"]) == way:
		course.append(_rock_now)
	else:
		course.append(here(data["stops"][at_stop + 1]) + up)


func step(delta: float, _feet: Vector2, _free: bool) -> void:
	_wobble = maxf(0.0, _wobble - delta)
	var time: float = Time.get_ticks_msec() / 1000.0
	boat.rotation.z = 0.03 * sin(time * 1.7) + 0.35 * _wobble * sin(time * 22.0)
	for way: String in WAYS:
		set_glow(_looks[way], COLOURS[way], 1.0 if way == _lit else (0.35 if playing() else 0.1))
	if course.is_empty():
		return
	var to: Vector3 = course[0]
	var way_there: Vector3 = to - boat.global_position
	if not bumped and _rock_now != Vector3.INF and boat.global_position.distance_to(_rock_now) < 0.85:
		_bump()
		return
	boat.global_position = boat.global_position.move_toward(to, (BACK_SPEED if bumped else SPEED) * delta)
	if way_there.length() > 0.02:
		boat.rotation.y = rotate_toward(boat.rotation.y, atan2(way_there.x, way_there.z) + (PI if bumped else 0.0), 3.0 * delta)
	if boat.global_position.distance_to(to) > 0.03:
		return
	course.pop_front()
	if not course.is_empty():
		return
	_lit = ""
	if bumped:
		return
	quests.keep_flag(_flag(at_stop))
	at_stop += 1
	GameAudio.of(self).sfx("heal", 0.9 + 0.12 * at_stop)
	if at_stop == (data["ways"] as Array).size():
		solved()


## Bonk: nothing breaks, and it goes back to where it was.
func _bump() -> void:
	bumped = true
	_wobble = 0.8
	_rock_now = Vector3.INF
	GameAudio.of(self).sfx("weak_hit", 0.6)
	var up := Vector3(0.0, float(data.get("water", 0.0)), 0.0)
	course = [here(data["stops"][at_stop]) + up]
	if data.has("wrong"):
		quests.tell_event(str(data["wrong"]))
