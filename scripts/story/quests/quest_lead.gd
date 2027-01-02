class_name QuestLead
extends QuestThing
## Somebody lost, to find and bring where they belong ("flock"): baby titans who peep, or people. Each waits at its "at"; close
## by, the button asks it along, and it walks behind the tamer, one after another. A baby is home once it comes near "home" (or
## its own); a person ("plate": which of "plates") is told where to stand, and says so when it is not their place ("wrong").
## Some things scare the little ones ("scares": a goose in the middle of its ring): the tamer who leads them into the ring sees
## them run back a little way and wait there. Nothing is lost by it. Who is home is kept in the save.

enum Is { WAITS, COMES, HOME }

const TALL: float = 0.55
## The first walks this far (m) behind the tamer, each other so much behind the one before; the player's own titan walks nearer.
const FIRST: float = 2.0
const NEXT: float = 0.85
const FASTEST: float = 7.5
const CALL_REACH: float = 1.7
const HOME_ROUND: float = 2.4
## A little one waiting calls this often (s) while the tamer is this near (m).
const PEEP: float = 2.4
const HEARD_AT: float = 20.0
const FLEES: float = 3.2
const HONK: String = "HONK!"
const CALL: String = "Come along!"
const STAND: String = "Stand here, %s!"
const CRY: String = "res://assets/story/quests/pipe-toot.ogg"
const GOOSE: String = "goose"

## {node, figure, is, spot, line (its place behind the tamer), label, peep, home}
var ones: Array[Dictionary] = []
var geese: Array[Dictionary] = []
var _trail: Array[Vector3] = []
var _voice: AudioStreamPlayer3D
var _scared: float = 0.0
var _told: bool = false
var _plates: Array[Node3D] = []


static func problems(thing_id: String, thing: Dictionary) -> Array[String]:
	var out: Array[String] = []
	if (thing.get("flock", []) as Array).is_empty() or not thing.has("sets"):
		out.append("'%s' has nobody to lead, or no flag to set" % thing_id)
	for one: Dictionary in thing.get("flock", []):
		if not one.has("titan") and not one.has("person"):
			out.append("'%s' leads somebody who is neither a titan nor a person" % thing_id)
		if not thing.has("home") and int(one.get("plate", -1)) >= (thing.get("plates", []) as Array).size():
			out.append("'%s' leads somebody to a place it does not have" % thing_id)
	return out


static func files(thing: Dictionary) -> Array[String]:
	var out: Array[String] = [CRY]
	if thing.has("scares"):
		out.append(MODELS % GOOSE)
	return out


func build() -> void:
	super()
	_voice = AudioStreamPlayer3D.new()
	_voice.bus = GameAudio.SFX_BUS
	_voice.stream = load(CRY) as AudioStream
	_voice.unit_size = 6.0
	add_child(_voice)
	for plate: Dictionary in data.get("plates", []):
		var stone: Node3D = model_of(str(plate["model"]))
		add_child(stone)
		stone.global_position = here(plate["at"])
		stone.global_rotation.y = deg_to_rad(float(plate.get("face", 0.0)))
		_plates.append(stone)
	var all: Array = data["flock"]
	for i: int in all.size():
		_add_one(i, all[i])
	for scare: Dictionary in data.get("scares", []):
		var goose: Node3D = model_of(GOOSE)
		add_child(goose)
		goose.global_position = here(scare["at"])
		goose.rotation.y = float(geese.size()) * 2.1
		var ring := MeshInstance3D.new()
		var torus := TorusMesh.new()
		torus.outer_radius = float(scare["round"])
		torus.inner_radius = torus.outer_radius - 0.12
		torus.rings = 40
		torus.ring_segments = 4
		var look := StandardMaterial3D.new()
		look.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		look.albedo_color = Color(1.0, 0.86, 0.5, 0.75)
		look.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		torus.material = look
		ring.mesh = torus
		ring.scale.y = 0.15
		ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(ring)
		ring.global_position = goose.global_position + Vector3(0.0, 0.05, 0.0)
		geese.append({"node": goose, "ring": ring, "round": float(scare["round"]), "label": _label(goose, HONK, 1.15), "hop": 0.0})


func _add_one(i: int, one: Dictionary) -> void:
	var node := Node3D.new()
	node.name = "One%d" % i
	add_child(node)
	var figure: Node3D
	var tall: float = TALL
	if one.has("titan"):
		var titan: TitanFigure = TitanFigure.make(GameTitans.of(self).get_titan(str(one["titan"])), float(one.get("tall", TALL)))
		titan.face_camera()
		titan.stand_on_ground(false)
		figure = titan
	else:
		var person: StoryFigure = quests.story.make_figure(str(one["person"]), quests.story.book.who(str(one["person"])))
		person.collision_layer = 0
		person.rotation.y = PI
		figure = person
		tall = 1.6
	node.add_child(figure)
	var home: Vector3 = _home_of(i)
	var is_home: bool = meets([_flag(i, "home")])
	var spot: Vector3 = home if is_home else here(one["at"])
	node.global_position = spot
	node.rotation.y = float(i) * 1.7 if one.has("titan") else deg_to_rad(float(one.get("face", 0.0)))
	ones.append({"node": node, "figure": figure, "is": Is.HOME if is_home else Is.WAITS, "spot": spot, "line": -1, "tall": tall,
			"label": _label(node, str(one.get("says", "")), tall + 0.45), "peep": 0.6 * i, "home": home})


func _label(of: Node3D, words: String, up: float) -> Label3D:
	var out := Label3D.new()
	out.name = "Says"
	out.text = words
	out.font_size = 72
	out.outline_size = 20
	out.pixel_size = 0.0045
	out.modulate = GameTheme.SUN
	out.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	out.no_depth_test = true
	out.position.y = up
	out.visible = false
	of.add_child(out)
	return out


func _flag(i: int, what: String) -> String:
	return QuestLog.flag_of(str(data["quest"]), "%s-%d-%s" % [id, i + 1, what])


## Where one belongs: its plate, or a seat of its own round "home".
func _home_of(i: int) -> Vector3:
	var one: Dictionary = data["flock"][i]
	if one.has("plate"):
		return here(data["plates"][int(one["plate"])]["at"]) + Vector3(0.0, 0.1, 0.0)
	var turn: float = TAU * i / maxf(1.0, (data["flock"] as Array).size()) + 0.5
	return here([float(data["home"][0]) + cos(turn) * 0.75, float(data["home"][1]) + sin(turn) * 0.75])


func playing() -> bool:
	return not is_solved() and meets(data.get("plays", []))


func leading() -> int:
	return ones.filter(func(o: Dictionary) -> bool: return o["is"] == Is.COMES).size()


func gap(feet: Vector2) -> float:
	var best: float = INF
	for one: Dictionary in ones:
		if one["is"] == Is.WAITS:
			best = minf(best, feet.distance_to(_flat_of(one["node"])))
	if leading() > 0:
		for i: int in _plates.size():
			best = minf(best, feet.distance_to(_flat_of(_plates[i])) if not _taken(i) else INF)
	return best


static func _flat_of(node: Node3D) -> Vector2:
	return Vector2(node.global_position.x, node.global_position.z)


func _taken(plate: int) -> bool:
	for i: int in ones.size():
		if ones[i]["is"] == Is.HOME and int(data["flock"][i].get("plate", -1)) == plate:
			return true
	return false


func wants_calm(feet: Vector2) -> bool:
	return leading() > 0 or gap(feet) < 7.0


func _plate_at(feet: Vector2) -> int:
	var best: int = -1
	var near_by: float = CALL_REACH
	for i: int in _plates.size() if leading() > 0 else 0:
		if not _taken(i) and feet.distance_to(_flat_of(_plates[i])) < near_by:
			near_by = feet.distance_to(_flat_of(_plates[i]))
			best = i
	return best


func _waiting_at(feet: Vector2) -> int:
	var best: int = -1
	var near_by: float = CALL_REACH
	for i: int in ones.size():
		var far: float = feet.distance_to(_flat_of(ones[i]["node"]))
		if ones[i]["is"] == Is.WAITS and far < near_by:
			near_by = far
			best = i
	return best


func _name_of(i: int) -> String:
	return quests.story.book.name_of(str(data["flock"][i].get("person", "")))


func prompt(feet: Vector2) -> String:
	if not playing():
		return ""
	if _plate_at(feet) >= 0:
		return STAND % _name_of(_with())
	return str(data.get("call", CALL)) if _waiting_at(feet) >= 0 and (_plates.is_empty() or leading() == 0) else ""


## Who walks behind the tamer now (-1: nobody).
func _with() -> int:
	for i: int in ones.size():
		if ones[i]["is"] == Is.COMES:
			return i
	return -1


func use(feet: Vector2) -> void:
	var plate: int = _plate_at(feet)
	if plate >= 0:
		var who: int = _with()
		if int(data["flock"][who]["plate"]) == plate:
			_is_home(who)
		else:
			quests.tell_event(str(data["flock"][who]["wrong"]), self)
		return
	var i: int = _waiting_at(feet)
	if i < 0:
		return
	ones[i]["line"] = leading()
	ones[i]["is"] = Is.COMES
	(ones[i]["label"] as Label3D).visible = false
	GameAudio.of(self).sfx("beat_good", 1.0 + 0.12 * i)
	quests.keep_flag(_flag(i, "met"))
	if data.has("met") and ones.size() == range(ones.size()).filter(func(k: int) -> bool: return meets([_flag(k, "met")])).size():
		quests.keep_flag(str(data["met"]))
	if data["flock"][i].has("then"):
		quests.tell_event(str(data["flock"][i]["then"]), self)


func _is_home(i: int) -> void:
	ones[i]["is"] = Is.HOME
	ones[i]["line"] = -1
	var line: int = 0
	for one: Dictionary in ones:
		if one["is"] == Is.COMES:
			one["line"] = line
			line += 1
	GameAudio.of(self).sfx("heal", 1.1 + 0.1 * i)
	quests.keep_flag(_flag(i, "home"))
	if ones.all(func(o: Dictionary) -> bool: return o["is"] == Is.HOME):
		solved()


func step(delta: float, feet: Vector2, free: bool) -> void:
	var tamer: Vector3 = quests.story.tamer.global_position
	if not _trail.is_empty() and _trail[-1].distance_to(tamer) > 3.0:
		_stay()  # Through a door, or somewhere else at once: they wait where they are.
	if _trail.is_empty() or _trail[-1].distance_to(tamer) > 0.12:
		_trail.append(tamer)
		if _trail.size() > 400:
			_trail = _trail.slice(100)
	_scared = maxf(0.0, _scared - delta)
	for i: int in ones.size():
		_move(i, delta, feet, free)
	for goose: Dictionary in geese:
		_watch(goose, delta, feet, free)


func _stay() -> void:
	_trail.clear()
	for one: Dictionary in ones:
		if one["is"] == Is.COMES:
			one["is"] = Is.WAITS
			one["spot"] = (one["node"] as Node3D).global_position


## The spot `far` metres back along the way the tamer came.
func _back(far: float) -> Vector3:
	for k: int in range(_trail.size() - 1, 0, -1):
		var way: float = _trail[k].distance_to(_trail[k - 1])
		if way >= far:
			return _trail[k].lerp(_trail[k - 1], far / way)
		far -= way
	return _trail[0] if not _trail.is_empty() else quests.story.tamer.global_position


func _move(i: int, delta: float, feet: Vector2, free: bool) -> void:
	var one: Dictionary = ones[i]
	var node: Node3D = one["node"]
	var to: Vector3 = one["spot"]
	if one["is"] == Is.COMES:
		var far: float = FIRST + NEXT * int(one["line"])
		to = _back(far) if _trail.size() > 1 else node.global_position
		# Not nearer than its place in the line, on the way there from where it stood.
		if node.global_position.distance_to(quests.story.tamer.global_position) < far * 0.8:
			to = node.global_position
		if data.has("home") and free and _flat_of(node).distance_to(Vector2(here(data["home"]).x, here(data["home"]).z)) < float(data.get("home_round", HOME_ROUND)):
			_is_home(i)
	elif one["is"] == Is.HOME:
		to = one["home"]
	var way: Vector3 = to - node.global_position
	var far_off: float = way.length()
	var speed: float = clampf(far_off * 4.0, 1.0, FASTEST)
	var going: bool = far_off > 0.06
	if going:
		node.global_position = node.global_position.move_toward(to, speed * delta)
		node.rotation.y = rotate_toward(node.rotation.y, atan2(way.x, way.z), 10.0 * delta)
	elif one["is"] == Is.HOME and one["figure"] is StoryFigure:
		var plate: float = float(data["plates"][int(data["flock"][i]["plate"])].get("face", 0.0))
		node.rotation.y = rotate_toward(node.rotation.y, deg_to_rad(plate), 6.0 * delta)
	if one["figure"] is TitanFigure:
		var figure: TitanFigure = one["figure"]
		figure.walk(going and far_off > 0.15, clampf(speed / maxf(0.4, figure.walk_pace()), 0.7, 2.6))
		# A baby hops along, the more the faster.
		figure.position.y = absf(sin(Time.get_ticks_msec() / 90.0 + i)) * 0.12 if going and far_off > 0.15 else 0.0
	else:
		(one["figure"] as StoryFigure).play(StoryFigure.WALK if going and far_off > 0.15 else StoryFigure.IDLE)
	var label: Label3D = one["label"]
	if one["is"] == Is.WAITS and not label.text.is_empty() and meets(data.get("plays", [])):
		one["peep"] = float(one["peep"]) + delta
		if float(one["peep"]) > PEEP:
			one["peep"] = 0.0
			if free and feet.distance_to(_flat_of(node)) < HEARD_AT:
				_say(node.global_position, 1.9 + 0.2 * i)
		label.visible = float(one["peep"]) < 1.1 and feet.distance_to(_flat_of(node)) < HEARD_AT
		label.position.y = float(one["tall"]) + 0.45 + 0.12 * sin(float(one["peep"]) * 6.0)
	else:
		label.visible = false


func _say(at: Vector3, pitch: float) -> void:
	_voice.global_position = at + Vector3(0.0, 0.5, 0.0)
	_voice.pitch_scale = pitch
	_voice.play()


func _watch(goose: Dictionary, delta: float, feet: Vector2, free: bool) -> void:
	var node: Node3D = goose["node"]
	goose["hop"] = maxf(0.0, float(goose["hop"]) - delta)
	(goose["label"] as Label3D).visible = float(goose["hop"]) > 0.0
	node.scale = Vector3.ONE * (1.0 + 0.12 * absf(sin(float(goose["hop"]) * 12.0)))
	(goose["ring"] as Node3D).visible = leading() > 0
	if leading() == 0 or not free or _scared > 0.0:
		return
	var close: bool = feet.distance_to(_flat_of(node)) < float(goose["round"])
	for one: Dictionary in ones:
		close = close or one["is"] == Is.COMES and _flat_of(one["node"]).distance_to(_flat_of(node)) < float(goose["round"])
	if not close:
		return
	_scared = 1.5
	goose["hop"] = 1.3
	var way: Vector3 = quests.story.tamer.global_position - node.global_position
	node.rotation.y = atan2(way.x, way.z)
	_say(node.global_position, 0.55)
	quests.story.tamer.act(Tamer.STARTLE)
	for one: Dictionary in ones:
		if one["is"] == Is.COMES:
			one["is"] = Is.WAITS
			one["spot"] = _back(FIRST + NEXT * int(one["line"]) + FLEES)
			one["peep"] = 0.0
	if data.has("scared") and not _told:
		_told = true
		quests.tell_event(str(data["scared"]))
