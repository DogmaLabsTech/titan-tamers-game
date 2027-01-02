class_name QuestMix
extends QuestThing
## A big pot and three jars of colour round it ("jars": where red, yellow and blue stand). Two colours make a third; the lamps
## over the pot show which are wanted, one after another ("wants": "orange", "green", "purple"). The wrong mix goes puff and is
## gray; after TRIES of them the jars that are needed glow.

const POT: String = "big-pot"
const JAR: String = "jar"
const COLOURS: Array[Color] = [Color(0.95, 0.26, 0.24), Color(1.0, 0.82, 0.16), Color(0.2, 0.5, 1.0)]
const NAMES: Array[String] = ["red", "yellow", "blue"]
const MIXES: Dictionary[String, Array] = {"orange": [0, 1], "green": [1, 2], "purple": [0, 2]}
const MIXED: Dictionary[String, Color] = {"orange": Color(1.0, 0.55, 0.12), "green": Color(0.3, 0.82, 0.34), "purple": Color(0.68, 0.36, 0.92)}
const GRAY: Color = Color(0.5, 0.5, 0.54)
const EMPTY: Color = Color(0.32, 0.3, 0.36)
const JAR_REACH: float = 1.3
const TRIES: int = 2

var poured: Array[int] = []
var done: int = 0
var mistakes: int = 0
var _jars: Array[Node3D] = []
var _looks: Array[StandardMaterial3D] = []
var _soup: StandardMaterial3D
var _lamps: Array[StandardMaterial3D] = []
var _shows: float = 0.0
var _after: Color = EMPTY


static func problems(thing_id: String, thing: Dictionary) -> Array[String]:
	var wants: Array = thing.get("wants", [])
	if wants.is_empty() or wants.size() > 3 or (thing.get("jars", []) as Array).size() != 3 or not thing.has("sets") \
			or not wants.all(func(w: Variant) -> bool: return MIXES.has(str(w))):
		return ["the pot '%s' wants colours nobody can mix, or has not three jars, or no flag" % thing_id]
	return []


static func files(_thing: Dictionary) -> Array[String]:
	return [MODELS % POT, MODELS % JAR]


func build() -> void:
	super()
	var pot: Node3D = model_of(POT)
	add_child(pot)
	add_child(post(0.95, 1.4))
	_soup = glowing(pot, EMPTY)
	for i: int in 3:
		var lamp: MeshInstance3D = pot.find_child("Lamp%d" % i, true, false) as MeshInstance3D
		var look := StandardMaterial3D.new()
		look.emission_enabled = true
		lamp.set_surface_override_material(0, look)
		lamp.visible = i < (data["wants"] as Array).size()
		_lamps.append(look)
		var jar: Node3D = model_of(JAR)
		add_child(jar)
		jar.global_position = here(data["jars"][i])
		jar.add_child(post(0.34, 1.1))
		_jars.append(jar)
		_looks.append(glowing(jar, COLOURS[i]))
	while done < (data["wants"] as Array).size() and meets([_flag(done)]):
		done += 1
	if is_solved():
		done = (data["wants"] as Array).size()
	_show(0.0)


func _flag(index: int) -> String:
	return QuestLog.flag_of(str(data["quest"]), "%s-%d" % [id, index + 1])


func playing() -> bool:
	return not is_solved() and meets(data.get("plays", []))


func jar_at(feet: Vector2) -> int:
	for i: int in _jars.size():
		if feet.distance_to(Vector2(_jars[i].global_position.x, _jars[i].global_position.z)) < JAR_REACH:
			return i
	return -1


func gap(feet: Vector2) -> float:
	var best: float = super(feet)
	for jar: Node3D in _jars:
		best = minf(best, feet.distance_to(Vector2(jar.global_position.x, jar.global_position.z)))
	return best


func prompt(feet: Vector2) -> String:
	if not playing():
		return super(feet)
	var i: int = jar_at(feet)
	return "Pour in %s" % NAMES[i] if i >= 0 and _shows == 0.0 and not poured.has(i) else ""


func use(feet: Vector2) -> void:
	if not playing():
		super(feet)
		return
	var i: int = jar_at(feet)
	if i < 0 or _shows > 0.0:
		return
	quests.story.tamer.turn_to(global_position)
	poured.append(i)
	_after = COLOURS[i]
	GameAudio.of(self).sfx("beat_good", 0.8 + 0.1 * i)
	if poured.size() < 2:
		return
	var wanted: String = str(data["wants"][done])
	_shows = 1.3
	if (MIXES[wanted] as Array).has(poured[0]) and (MIXES[wanted] as Array).has(poured[1]):
		_after = MIXED[wanted]
		mistakes = 0
		quests.keep_flag(_flag(done))
		done += 1
		GameAudio.of(self).sfx("heal", 0.9 + 0.1 * done)
		if done == (data["wants"] as Array).size():
			solved()
	else:
		_after = GRAY
		mistakes += 1
		GameAudio.of(self).sfx("weak_hit", 0.6)
		if mistakes == 1 and data.has("wrong"):
			quests.tell_event(str(data["wrong"]))
	poured.clear()


func step(delta: float, _feet: Vector2, _free: bool) -> void:
	_show(delta)


func _show(delta: float) -> void:
	if _shows > 0.0:
		_shows = maxf(0.0, _shows - delta)
		if _shows == 0.0 and not is_solved():
			_after = EMPTY
	set_glow(_soup, _after, 0.15 if _after == EMPTY else 0.7)
	var needed: Array = MIXES[str(data["wants"][done])] if playing() and mistakes >= TRIES and done < (data["wants"] as Array).size() else []
	var beat: float = sin(Time.get_ticks_msec() / 200.0)
	for i: int in _jars.size():
		set_glow(_looks[i], COLOURS[i], 0.55 + 0.35 * beat if needed.has(i) and not poured.has(i) else 0.3)
	for i: int in (data["wants"] as Array).size():
		var colour: Color = MIXED[str(data["wants"][i])]
		set_glow(_lamps[i], colour, 1.0 if i < done else (0.35 + 0.25 * beat if i == done else 0.0))
