class_name QuestNest
extends QuestThing
## A titan's nest with eggs in it, as many as the quest says there are now ("eggs": [{"if", "model", "at": [x, z] from its
## middle}]), and the show of one hatching ("hatches": {"egg": which, "titan"}): it rocks, cracks, its top flies off, and a
## little titan is there, which stays until the quest is over.
## An egg that is cold can be kept warm first ("warm": {"if", "egg", "times", "prompt", "then"}): each press warms it a little,
## it glows more and more, and never cools again; after so many its event comes.

const NEST: String = "nest"
## The little titan's height (m), and how long the egg rocks before it opens (s).
const TALL: float = 0.62
const ROCKS: float = 2.0
const CRACK_SOUND: String = "res://assets/story/quests/egg-crack.ogg"
var eggs: Dictionary[int, Node3D] = {}
var baby: TitanFigure
## How often the cold egg was warmed.
var warmed: int = 0
var _warmth: OmniLight3D
var _beats: float = 0.0


static func problems(thing_id: String, thing: Dictionary) -> Array[String]:
	var out: Array[String] = []
	for egg: Dictionary in thing.get("eggs", []):
		if not ResourceLoader.exists(MODELS % str(egg.get("model", ""))):
			out.append("the nest '%s' has an egg with no model: %s" % [thing_id, egg.get("model", "")])
	if thing.has("hatches") and int(thing["hatches"].get("egg", -1)) >= (thing.get("eggs", []) as Array).size():
		out.append("the nest '%s' hatches an egg it does not have" % thing_id)
	return out


static func files(thing: Dictionary) -> Array[String]:
	var out: Array[String] = [MODELS % NEST]
	for egg: Dictionary in thing.get("eggs", []):
		if not out.has(MODELS % str(egg["model"])):
			out.append(MODELS % str(egg["model"]))
	return out


func build() -> void:
	add_child(model_of(NEST))
	flags_changed()


func get_ready() -> void:
	for egg: Dictionary in data.get("eggs", []):
		add_child(model_of(str(egg["model"])))
	_burst(Vector3.ZERO)


func _warming() -> bool:
	return data.has("warm") and meets(data["warm"].get("if", [])) and warmed < int(data["warm"]["times"])


func prompt(feet: Vector2) -> String:
	if _warming() and gap(feet) <= float(data.get("reach", REACH)):
		return str(data["warm"]["prompt"])
	return super(feet)


func use(feet: Vector2) -> void:
	if not _warming():
		super(feet)
		return
	warmed += 1
	_beats = 1.0
	GameAudio.of(self).sfx("beat_good", 0.7 + 0.07 * warmed)
	if _warmth == null:
		_warmth = OmniLight3D.new()
		_warmth.light_color = Color(1.0, 0.75, 0.35)
		_warmth.omni_range = 2.6
		_warmth.position.y = 0.7
		add_child(_warmth)
	if warmed == int(data["warm"]["times"]):
		quests.tell_event(str(data["warm"]["then"]), self)


func step(delta: float, _feet: Vector2, _free: bool) -> void:
	_beats = maxf(0.0, _beats - delta * 2.0)
	if _warmth == null:
		return
	_warmth.light_energy = 2.2 * warmed / float(data["warm"]["times"]) + 1.2 * _beats
	var egg: Node3D = eggs.get(int(data["warm"]["egg"]))
	if egg != null and baby == null:
		egg.scale = Vector3.ONE * float(data["eggs"][int(data["warm"]["egg"])].get("size", 1.0)) * (1.0 + 0.12 * _beats)


func flags_changed() -> void:
	var all: Array = data.get("eggs", [])
	for i: int in all.size():
		var there: bool = meets(all[i].get("if", []))
		if there and not eggs.has(i):
			var egg: Node3D = model_of(str(all[i]["model"]))
			var at: Array = all[i].get("at", [0.0, 0.0])
			egg.position = Vector3(float(at[0]), 0.1, float(at[1]))
			egg.scale = Vector3.ONE * float(all[i].get("size", 1.0))
			egg.rotation = Vector3(0.12 * sin(i * 2.1 + 1.0), i * 1.9, 0.16 * cos(i * 1.7))
			add_child(egg)
			eggs[i] = egg
			_light(egg)
		elif not there and eggs.has(i):
			eggs[i].queue_free()
			eggs.erase(i)
	if baby != null and quests.book().is_done(str(data["quest"]), quests.log_of()):
		baby.queue_free()
		baby = null


func _light(what: Node3D) -> void:
	if is_inside_tree():
		quests.story._light(what, quests.story.screen.get_node("World") as Node3D)


func play_show() -> void:
	var hatches: Dictionary = data.get("hatches", {})
	var egg: Node3D = eggs.get(int(hatches.get("egg", -1)))
	if egg == null:
		return
	var sound := AudioStreamPlayer3D.new()
	sound.bus = GameAudio.SFX_BUS
	sound.stream = load(CRACK_SOUND) as AudioStream
	add_child(sound)
	var rest: Vector3 = egg.rotation
	var time: float = 0.0
	var cracks: int = 0
	while time < ROCKS:
		var delta: float = get_physics_process_delta_time()
		time += delta
		var share: float = time / ROCKS
		# Three bursts of rocking, each wilder than the last, with a crack at the top of each.
		var burst: float = maxf(0.0, sin(share * 3.0 * TAU - PI / 2.0))
		egg.rotation = rest + Vector3(0.0, 0.0, sin(time * 34.0) * 0.22 * burst * (0.4 + share))
		egg.position.y = 0.1 + 0.05 * burst * share
		if cracks < 3 and share > (cracks + 0.45) / 3.0:
			cracks += 1
			sound.pitch_scale = 0.9 + 0.14 * cracks
			sound.play()
		await get_tree().physics_frame
	egg.rotation = rest
	egg.position.y = 0.1
	GameAudio.of(self).sfx("ball_open", 1.25)
	_burst(egg.position + Vector3(0.0, 0.3, 0.0))
	var top: Node3D = egg.find_child("Top", true, false) as Node3D
	if top != null:
		var fly: Tween = top.create_tween().set_parallel()
		fly.tween_property(top, "position", top.position + Vector3(0.34, 0.0, 0.42), 0.5).set_trans(Tween.TRANS_QUAD)
		fly.tween_property(top, "rotation", Vector3(2.4, 0.7, 0.4), 0.5)
		fly.tween_method(func(u: float) -> void: top.position.y = 0.9 * u * (1.0 - u) * 1.6 + 0.02, 0.0, 1.0, 0.5)
	baby = TitanFigure.make(GameTitans.of(self).get_titan(str(hatches["titan"])), TALL)
	baby.name = "Baby"
	baby.face_camera()
	baby.stand_on_ground(false)
	add_child(baby)
	_light(baby)
	baby.position = egg.position + Vector3(0.0, 0.04, 0.0)
	var way: Vector3 = to_local(quests.story.tamer.global_position)
	way = Vector3(way.x, 0.0, way.z).normalized()
	var seen_from: Vector3 = to_local(quests.shot.global_position) if quests.shot != null else way
	seen_from = Vector3(seen_from.x, 0.0, seen_from.z).normalized()
	# It hops out between the tamer and the view, and looks from one to the other.
	var land: Vector3 = way * 0.62 + seen_from * 0.34
	baby.rotation.y = atan2(way.x + seen_from.x * 1.6, way.z + seen_from.z * 1.6)
	baby.scale = Vector3.ONE * 0.3
	var from: Vector3 = baby.position
	var grow: Tween = baby.create_tween()
	grow.tween_property(baby, "scale", Vector3.ONE, 0.35).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	grow.tween_interval(0.35)
	grow.tween_method(func(u: float) -> void: baby.position = from.lerp(land, u) + Vector3(0.0, 1.1 * u * (1.0 - u) * 1.4, 0.0), 0.0, 1.0, 0.45)
	await grow.finished
	GameAudio.of(self).cry(str(hatches["titan"]))
	quests.story.tamer.act(Tamer.HOORAY)
	await get_tree().create_timer(1.3, false).timeout


func _burst(at: Vector3) -> void:
	var sparks := CPUParticles3D.new()
	sparks.name = "Sparks"
	sparks.one_shot = true
	sparks.explosiveness = 0.95
	sparks.amount = 26
	sparks.lifetime = 0.9
	sparks.direction = Vector3.UP
	sparks.spread = 70.0
	sparks.initial_velocity_min = 1.4
	sparks.initial_velocity_max = 3.0
	sparks.gravity = Vector3(0.0, -4.0, 0.0)
	sparks.scale_amount_min = 0.5
	var fade := Curve.new()
	fade.add_point(Vector2(0.0, 1.0))
	fade.add_point(Vector2(1.0, 0.0))
	sparks.scale_amount_curve = fade
	var ball := SphereMesh.new()
	ball.radius = 0.035
	ball.height = 0.07
	ball.radial_segments = 8
	ball.rings = 4
	var glow := StandardMaterial3D.new()
	glow.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	glow.albedo_color = Color(1.0, 0.92, 0.55)
	ball.material = glow
	sparks.mesh = ball
	sparks.position = at
	add_child(sparks)
	sparks.emitting = true
	sparks.finished.connect(sparks.queue_free)
