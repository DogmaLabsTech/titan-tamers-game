class_name QuestPipes
extends QuestThing
## A lock that listens: an old stump with a little door and no handle, and four horn pipes that come up out of the ground before
## it, each with a colour, a shape and a note of its own. Somebody below whistles a tune, and the pipes it comes out of light up
## and puff in turn; the player blows into the same ones, one after another (the button by a pipe). Each tune ("tunes": lists of
## pipes, 0 to 3) that is right lights a lamp on the stump; the last opens the door.
## A wrong pipe only hoots, and the tune comes again. After TRIES mistakes in one tune the next pipe glows by itself, so nobody
## is ever stuck; it can be seen and heard, so it needs no sound. Tunes done are kept in the save.
## Before its quest wants it ("plays") and after it is open it is a stump to look at ("looks").

const STUMP: String = "stump"
const PIPE: String = "pipe-%d"
const TOOT: String = "res://assets/story/quests/pipe-toot.ogg"
## Each pipe's note, over the recording's.
const NOTES: Array[float] = [0.75, 1.0, 1.25, 1.5]
const COLOURS: Array[Color] = [Color(1.0, 0.36, 0.3), Color(1.0, 0.78, 0.2), Color(0.36, 0.86, 0.42), Color(0.35, 0.66, 1.0)]
const WRONG: Color = Color(0.5, 0.5, 0.56)
## Where the pipes stand (x across, z before the stump's door), and how far (m) one is reached from.
const PLACES: Array[Vector2] = [Vector2(-2.35, 2.3), Vector2(-0.85, 2.9), Vector2(0.85, 2.9), Vector2(2.35, 2.3)]
const PIPE_REACH: float = 1.25
const PIPE_ROUND: float = 0.24
const STUMP_ROUND: float = 1.05
const DOOR_REACH: float = 1.9
## The tune begins when the tamer comes this near the first time.
const HEARD_AT: float = 5.5
## Seconds between two notes of the tune, a note's glow, and the wait before a tune comes again.
const BEAT: float = 0.62
const GLOW: float = 0.56
const PAUSE: float = 0.95
const TRIES: int = 2
## A music note in the pipe's colour jumps out of it with each sound: so high (m), and its size.
const SIGN: String = "res://assets/story/quests/note.svg"
const SIGN_UP: float = 1.8
const SIGN_JUMP: float = 0.55
const SIGN_TALL: float = 0.9
const BLOW: String = "Whistle"
const LISTEN: String = "Listen again"

enum Now { QUIET, TUNE, TURN, WAIT }

var now: Now = Now.QUIET
## The tune the player is at, and how much of it they have right.
var tune: int = 0
var right: int = 0
var mistakes: int = 0
## Notes played, right or wrong, since it was built (tests read it).
var played: Array[int] = []
var open: float = 0.0
var _pipes: Array[Node3D] = []
var _models: Array[Node3D] = []
var _looks: Array[StandardMaterial3D] = []
var _lamps: Array[StandardMaterial3D] = []
var _voices: Array[AudioStreamPlayer3D] = []
var _puffs: Array[CPUParticles3D] = []
var _signs: Array[Sprite3D] = []
var _glow: Array[float] = [0.0, 0.0, 0.0, 0.0]
var _bad: Array[bool] = [false, false, false, false]
var _door: Node3D
var _clock: float = 0.0
var _next: int = 0
var _heard: bool = false


static func problems(thing_id: String, thing: Dictionary) -> Array[String]:
	var out: Array[String] = []
	var tunes: Array = thing.get("tunes", [])
	if tunes.is_empty() or tunes.size() > 3 or str(thing.get("sets", "")).is_empty() or not thing.has("plays"):
		out.append("the pipes '%s' need one to three tunes, a flag to set and when they play" % thing_id)
	for notes: Variant in tunes:
		if not notes is Array or (notes as Array).size() < 2 or not (notes as Array).all(func(n: Variant) -> bool: return int(n) >= 0 and int(n) < NOTES.size()):
			out.append("the pipes '%s' have a tune nobody can whistle: %s" % [thing_id, notes])
	return out


static func files(_thing: Dictionary) -> Array[String]:
	var out: Array[String] = [MODELS % STUMP]
	for i: int in NOTES.size():
		out.append(MODELS % (PIPE % i))
	return out


func build() -> void:
	var stump: Node3D = model_of(STUMP)
	add_child(stump)
	add_child(post(STUMP_ROUND, 2.0))
	_door = stump.find_child("Door", true, false) as Node3D
	for i: int in 3:
		var lamp: MeshInstance3D = stump.find_child("Lamp%d" % i, true, false) as MeshInstance3D
		var look := StandardMaterial3D.new()
		look.roughness = 0.3
		look.emission_enabled = true
		lamp.set_surface_override_material(0, look)
		lamp.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF  # Small, and in the shadow of what it sits on.
		lamp.visible = i < _tunes().size()
		_lamps.append(look)
	for i: int in NOTES.size():
		var pipe := Node3D.new()
		pipe.name = "Pipe%d" % i
		var at: Vector3 = to_global(Vector3(PLACES[i].x, 0.0, PLACES[i].y))
		add_child(pipe)
		pipe.global_position = Vector3(at.x, here_at(at).y, at.z)
		var model: Node3D = model_of(PIPE % i)
		pipe.add_child(model)
		_models.append(model)
		pipe.add_child(post(PIPE_ROUND, 1.2))
		var glow: MeshInstance3D = model.find_child("Glow", true, false) as MeshInstance3D
		var look: StandardMaterial3D = StandardMaterial3D.new()
		look.albedo_color = COLOURS[i]
		look.roughness = 0.45
		look.emission_enabled = true
		look.emission = COLOURS[i]
		glow.set_surface_override_material(0, look)
		glow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_looks.append(look)
		_pipes.append(pipe)
		var voice := AudioStreamPlayer3D.new()
		voice.bus = GameAudio.SFX_BUS
		voice.stream = load(TOOT) as AudioStream
		voice.unit_size = 7.0
		voice.position.y = 1.2
		pipe.add_child(voice)
		_voices.append(voice)
		var puff: CPUParticles3D = _puff(COLOURS[i])
		puff.position = Vector3(0.0, 1.32, 0.12)
		pipe.add_child(puff)
		_puffs.append(puff)
		var sign := Sprite3D.new()
		sign.name = "Sign"
		sign.texture = load(SIGN) as Texture2D
		sign.pixel_size = SIGN_TALL / sign.texture.get_height()
		sign.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		sign.modulate = COLOURS[i]
		sign.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		pipe.add_child(sign)
		_signs.append(sign)
	while tune < _tunes().size() and meets([_tune_flag(tune)]):
		tune += 1
	open = 1.0 if meets([data["sets"]]) else 0.0
	_show()


func here_at(world: Vector3) -> Vector3:
	return Vector3(world.x, WildLayout.floor_height(world.x, world.z) if str(data["area"]) == GamePlaces.HEARTHFIELD else 0.0, world.z)


static func _puff(colour: Color) -> CPUParticles3D:
	var out := CPUParticles3D.new()
	out.name = "Puff"
	out.one_shot = true
	out.emitting = false
	out.explosiveness = 0.85
	out.amount = 9
	out.lifetime = 0.8
	out.direction = Vector3(0.0, 1.0, 0.35)
	out.spread = 22.0
	out.initial_velocity_min = 0.8
	out.initial_velocity_max = 1.5
	out.gravity = Vector3(0.0, 0.5, 0.0)
	var swell := Curve.new()
	swell.add_point(Vector2(0.0, 0.35))
	swell.add_point(Vector2(0.4, 1.0))
	swell.add_point(Vector2(1.0, 0.0))
	out.scale_amount_curve = swell
	var ball := SphereMesh.new()
	ball.radius = 0.1
	ball.height = 0.2
	ball.radial_segments = 10
	ball.rings = 5
	var look := StandardMaterial3D.new()
	look.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	look.albedo_color = colour.lerp(Color.WHITE, 0.55)
	ball.material = look
	out.mesh = ball
	return out


func _tunes() -> Array:
	return data["tunes"]


func _tune_flag(index: int) -> String:
	return QuestLog.flag_of(str(data["quest"]), "%s-%d" % [id, index + 1])


## The quest wants it whistled at now.
func playing() -> bool:
	return tune < _tunes().size() and meets(data["plays"]) and not meets([data["sets"]])


func calm() -> float:
	return 9.0 if playing() else 0.0


## The pipe the feet are by (-1: none).
func pipe_at(feet: Vector2) -> int:
	var best: int = -1
	var near_by: float = PIPE_REACH
	for i: int in _pipes.size():
		var gap_to: float = feet.distance_to(Vector2(_pipes[i].global_position.x, _pipes[i].global_position.z))
		if gap_to < near_by:
			near_by = gap_to
			best = i
	return best


func prompt(feet: Vector2) -> String:
	if not playing():
		return str(look_now().get("prompt", LOOK)) if gap(feet) <= DOOR_REACH and not look_now().is_empty() else ""
	if now == Now.TURN:
		if pipe_at(feet) >= 0:
			return BLOW
		if gap(feet) <= DOOR_REACH:
			return LISTEN
	return ""


func use(feet: Vector2) -> void:
	if not playing():
		super(feet)
		return
	var pipe: int = pipe_at(feet)
	if now != Now.TURN:
		return
	if pipe < 0:
		_begin_tune()
		return
	quests.story.tamer.turn_to(_pipes[pipe].global_position)
	blow(pipe)


## The player blows into pipe `pipe`.
func blow(pipe: int) -> void:
	var notes: Array = _tunes()[tune]
	if int(notes[right]) != pipe:
		mistakes += 1
		_bad[pipe] = true
		_note(pipe, 0.52)
		_wait()
		return
	_note(pipe)
	right += 1
	if right < notes.size():
		return
	mistakes = 0
	quests.keep_flag(_tune_flag(tune))
	GameAudio.of(self).sfx("beat_good", 0.9 + 0.16 * tune)
	tune += 1
	if tune == _tunes().size():
		now = Now.QUIET
		GameAudio.of(self).sfx("ball_open", 0.6)
		solved()
	else:
		_wait()


func _wait() -> void:
	now = Now.WAIT
	_clock = 0.0


func _begin_tune() -> void:
	now = Now.TUNE
	_clock = 0.0
	_next = 0
	right = 0


func _note(pipe: int, pitch: float = 1.0) -> void:
	played.append(pipe)
	_glow[pipe] = 1.0
	_voices[pipe].pitch_scale = NOTES[pipe] * pitch
	_voices[pipe].play()
	_puffs[pipe].restart()


func step(delta: float, feet: Vector2, free: bool) -> void:
	open = move_toward(open, 1.0 if meets([data["sets"]]) else 0.0, delta / 0.7)
	for i: int in _glow.size():
		_glow[i] = move_toward(_glow[i], 0.0, delta / GLOW)
		if _glow[i] == 0.0:
			_bad[i] = false
	if playing() and free:
		_clock += delta
		match now:
			Now.QUIET:
				if gap(feet) < HEARD_AT:
					_begin_tune()
			Now.TUNE:
				if _clock >= BEAT * (_next + 1):
					_note(int(_tunes()[tune][_next]))
					_next += 1
					if _next == (_tunes()[tune] as Array).size():
						now = Now.TURN
			Now.WAIT:
				if _clock >= PAUSE:
					_begin_tune()
	_show()


func _show() -> void:
	var hint: int = int(_tunes()[tune][right]) if playing() and now == Now.TURN and mistakes >= TRIES else -1
	for i: int in _looks.size():
		var lit: float = _glow[i]
		if i == hint and lit < 0.35:
			lit = 0.35 + 0.2 * sin(Time.get_ticks_msec() / 160.0)
		var colour: Color = WRONG if _bad[i] else COLOURS[i]
		_looks[i].albedo_color = colour.darkened(0.25).lerp(colour, lit)
		_looks[i].emission = colour
		_looks[i].emission_energy_multiplier = 0.12 + 1.5 * lit
		_signs[i].visible = _glow[i] > 0.0 and not _bad[i]
		if _signs[i].visible:
			var gone: float = 1.0 - _glow[i]
			_signs[i].position.y = SIGN_UP + SIGN_JUMP * sin(gone * PI * 0.5)
			_signs[i].scale = Vector3.ONE * (0.55 + 0.45 * minf(1.0, gone * 5.0))
			_signs[i].modulate = Color(COLOURS[i], minf(1.0, _glow[i] * 4.0))
		var pop: float = sin(minf(_glow[i], 1.0) * PI) * 0.2
		_models[i].scale = Vector3(1.0 + pop * 0.6, 1.0 - pop * 0.5, 1.0 + pop * 0.6) if not _bad[i] else Vector3(1.0, 1.0 - pop, 1.0)
	for i: int in _lamps.size():
		var on: bool = i < tune
		_lamps[i].albedo_color = MenuLook.SUN if on else Color(0.25, 0.23, 0.22)
		_lamps[i].emission = MenuLook.SUN if on else Color.BLACK
		_lamps[i].emission_energy_multiplier = 1.4 if on else 0.0
	if _door != null:
		_door.rotation.y = -1.9 * smoothstep(0.0, 1.0, open)
