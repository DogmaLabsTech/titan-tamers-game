class_name QuestStones
extends QuestThing
## Stones in the ground that light up under the tamer's feet, each with a note. All of them have to be lit in one walk: a step
## on one that is lit already, or off the stones, and they all go dark. "tiles": [[column, row]] in an order that works (the way
## of the hint: after TRIES walks the next one of it glows), "step": metres from one to the next.

const STONE: String = "song-stone"
const CORE: float = 0.36
const OFF: float = 0.95
const TRIES: int = 3
const TOOT: String = "res://assets/story/quests/pipe-toot.ogg"
const COLOURS: Array[Color] = [Color(0.0, 0.62, 0.95), Color(0.2, 0.36, 1.0), Color(0.55, 0.2, 1.0), Color(1.0, 0.2, 0.62)]

var lit: Array[int] = []
var falls: int = 0
var _on: int = -1
var _nodes: Array[Node3D] = []
var _looks: Array[StandardMaterial3D] = []
var _glow: Array[float] = []
var _voice: AudioStreamPlayer3D
## After a mistake the tamer has to step off before the next walk begins.
var _wait_off: bool = false


static func problems(thing_id: String, thing: Dictionary) -> Array[String]:
	var tiles: Array = thing.get("tiles", [])
	if tiles.size() < 3 or not thing.has("sets"):
		return ["the stones '%s' are too few, or set no flag" % thing_id]
	var out: Array[String] = []
	for i: int in range(1, tiles.size()):
		if absi(int(tiles[i][0]) - int(tiles[i - 1][0])) + absi(int(tiles[i][1]) - int(tiles[i - 1][1])) != 1:
			out.append("the stones '%s' jump from %s to %s" % [thing_id, tiles[i - 1], tiles[i]])
		if tiles.count(tiles[i]) > 1:
			out.append("the stones '%s' come back to %s" % [thing_id, tiles[i]])
	return out


static func files(_thing: Dictionary) -> Array[String]:
	return [MODELS % STONE, TOOT]


func build() -> void:
	super()
	_voice = AudioStreamPlayer3D.new()
	_voice.bus = GameAudio.SFX_BUS
	_voice.stream = load(TOOT) as AudioStream
	_voice.unit_size = 7.0
	add_child(_voice)
	for tile: Array in data["tiles"]:
		var stone: Node3D = model_of(STONE)
		add_child(stone)
		stone.global_position = _spot(tile)
		_looks.append(glowing(stone, COLOURS[posmod(int(tile[0]) + int(tile[1]), COLOURS.size())]))
		_nodes.append(stone)
		_glow.append(0.0)
	if is_solved():
		lit.assign(range(_nodes.size()))
	_show(0.0)


func _spot(tile: Array) -> Vector3:
	var wide: float = float(data.get("step", 1.1))
	return here([float(data["at"][0]) + float(tile[0]) * wide, float(data["at"][1]) + float(tile[1]) * wide])


func playing() -> bool:
	return not is_solved() and meets(data.get("plays", []))


func calm() -> float:
	return 8.0 if playing() else 0.0


func gap(feet: Vector2) -> float:
	if not playing():
		return super(feet)
	var best: float = INF
	for node: Node3D in _nodes:
		best = minf(best, feet.distance_to(Vector2(node.global_position.x, node.global_position.z)))
	return best


func prompt(feet: Vector2) -> String:
	return "" if playing() else super(feet)


func step(delta: float, feet: Vector2, free: bool) -> void:
	_show(delta)
	if not playing() or not free:
		return
	var off: float = gap(feet)
	if off > OFF:
		_on = -1
		if not lit.is_empty() and not _wait_off:
			_fall()
		_wait_off = false
		return
	if _wait_off:
		return
	for i: int in _nodes.size():
		if feet.distance_to(Vector2(_nodes[i].global_position.x, _nodes[i].global_position.z)) > CORE or i == _on:
			continue
		if lit.has(i):
			if _on >= 0:
				_fall()
				_wait_off = true
			return
		_on = i
		lit.append(i)
		_glow[i] = 1.0
		_voice.global_position = _nodes[i].global_position
		_voice.pitch_scale = 0.75 + 0.07 * lit.size()
		_voice.play()
		if lit.size() == _nodes.size():
			GameAudio.of(self).sfx("ball_open", 0.9)
			solved()
		return


func _fall() -> void:
	lit.clear()
	falls += 1
	GameAudio.of(self).sfx("weak_hit", 0.7)
	if falls == 1 and data.has("wrong"):
		quests.tell_event(str(data["wrong"]))


func _show(delta: float) -> void:
	var hint: int = -1
	if playing() and falls >= TRIES and not _wait_off:
		hint = 0
		for k: int in lit.size():
			hint = k + 1 if lit[k] == k and hint == k else hint
	for i: int in _nodes.size():
		_glow[i] = move_toward(_glow[i], 0.62 if lit.has(i) else 0.0, delta / 0.4)
		var shine: float = _glow[i]
		if i == hint and not lit.has(i):
			shine = 0.35 + 0.25 * sin(Time.get_ticks_msec() / 160.0)
		set_glow(_looks[i], COLOURS[posmod(int(data["tiles"][i][0]) + int(data["tiles"][i][1]), COLOURS.size())], shine)
