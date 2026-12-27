class_name HollowLanterns
extends Node3D
## The lantern flowers of a place behind a star gate (its "lanterns" key: [[spot, turned], ...]): tall flowers whose
## bulbs hang closed and dark until the tamer walks up to one; then it opens, shines, and stays lit in the save (the
## flags "<place>_lantern_<i>"). With all of them lit the place's guardian wakes (its "guardian" key: a big wild titan
## that is there from then on) and the story hears its "flag" (data/story/chapter6.json).

const MODEL: String = "res://assets/story/places/lantern-hollow/lantern-flower.glb"
## Walking this close (m) lights one; the stem blocks this far round it.
const REACH: float = 1.9
const STEM: float = 0.28
const LIGHT_TIME: float = 1.1
const ASLEEP: Color = Color(0.3, 0.27, 0.34)
const AWAKE: Color = Color(1.0, 0.72, 0.32)
const GLOW: float = 1.25
const POOL: float = 0.85
const POOL_WIDE: float = 6.4
## How long the "2 of 5" over a flower just lit stays (s).
const COUNT_TIME: float = 2.6
## How long the guardian takes to grow out of the ground (s).
const RISE_TIME: float = 1.6

var area: PlaceArea
## Each flower: {node, bulb, look, pool, lit (0 to 1), on, words, wait}.
var flowers: Array[Dictionary] = []
var _screen: StoryScreen
var _clock: float = 0.0
var _woke: bool = false


static func make(of_area: PlaceArea) -> HollowLanterns:
	var lights := HollowLanterns.new()
	lights.name = "Lanterns"
	lights.area = of_area
	for i: int in (of_area.data["lanterns"] as Array).size():
		lights._add(i, of_area.data["lanterns"][i])
	return lights


## The save's flag for flower `index` of place `id`.
static func flag_of(id: String, index: int) -> String:
	return "%s_lantern_%d" % [id, index]


func _add(index: int, spot: Array) -> void:
	var body := StaticBody3D.new()
	body.name = "Flower%d" % index
	body.position = area.at(spot[0])
	body.rotation.y = deg_to_rad(float(spot[1]))
	var model: Node3D = (load(MODEL) as PackedScene).instantiate() as Node3D
	model.name = "Model"
	body.add_child(model)
	var shape := CollisionShape3D.new()
	shape.name = "Shape"
	var round_stem := CylinderShape3D.new()
	round_stem.radius = STEM
	round_stem.height = 2.0
	shape.shape = round_stem
	shape.position.y = 1.0
	body.add_child(shape)
	var bulb: MeshInstance3D = model.find_child("Bulb", true, false) as MeshInstance3D
	var look: StandardMaterial3D = (bulb.mesh.surface_get_material(0) as StandardMaterial3D).duplicate() as StandardMaterial3D
	look.emission_enabled = true
	bulb.set_surface_override_material(0, look)
	var pool: ShaderMaterial = StarGate.pool_material(AWAKE, 0.0)
	body.add_child(StarGate.pool_mesh("Pool", pool, POOL_WIDE, Vector3(bulb.position.x, 0.05, bulb.position.z)))
	var words := Label3D.new()
	words.name = "Count"
	words.font_size = 72
	words.pixel_size = 0.007
	words.outline_size = 20
	words.modulate = Color(1.0, 0.95, 0.75)
	words.outline_modulate = Color(0.16, 0.1, 0.2)
	words.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	words.position = Vector3(0.0, 3.3, 0.0)
	words.visible = false
	body.add_child(words)
	add_child(body)
	flowers.append({"node": body, "bulb": bulb, "look": look, "pool": pool, "lit": 0.0, "on": false, "words": words, "wait": 0.0})


func _ready() -> void:
	var node: Node = self
	while node != null and not node is StoryScreen:
		node = node.get_parent()
	_screen = node as StoryScreen
	for i: int in flowers.size():
		if _party() != null and _party().has_flag(flag_of(area.id, i)):
			flowers[i]["on"] = true
			flowers[i]["lit"] = 1.0
		_show(i)
	if all_lit():
		wake_guardian()


func _party() -> Party:
	var life: BattleLife = _screen.get_node_or_null("BattleLife") as BattleLife if _screen != null else null
	return life.party if life != null else null


func count_lit() -> int:
	return flowers.filter(func(f: Dictionary) -> bool: return f["on"]).size()


func all_lit() -> bool:
	return not flowers.is_empty() and count_lit() == flowers.size()


func _physics_process(delta: float) -> void:
	_clock += delta
	var feet: Vector3 = area.tamer.global_position
	var story: StoryLife = _screen.get_node_or_null("StoryLife") as StoryLife if _screen != null else null
	var free: bool = story != null and not story.busy() and not area.tamer.held
	for i: int in flowers.size():
		var f: Dictionary = flowers[i]
		var at: Vector3 = (f["node"] as Node3D).global_position
		if free and not bool(f["on"]) and Vector2(feet.x - at.x, feet.z - at.z).length() <= REACH:
			light(i, story)
			free = not story.busy()
		if bool(f["on"]) and float(f["lit"]) < 1.0:
			f["lit"] = move_toward(float(f["lit"]), 1.0, delta / LIGHT_TIME)
		if float(f["wait"]) > 0.0:
			f["wait"] = float(f["wait"]) - delta
			var words: Label3D = f["words"]
			words.visible = float(f["wait"]) > 0.0
			words.modulate.a = clampf(float(f["wait"]) / 0.5, 0.0, 1.0)
			words.outline_modulate.a = words.modulate.a
		_show(i)


## Lights flower `index` for good: saved, with a note that climbs with each one. The last wakes the guardian.
func light(index: int, story: StoryLife) -> void:
	var f: Dictionary = flowers[index]
	f["on"] = true
	f["wait"] = COUNT_TIME
	(f["words"] as Label3D).text = "%d of %d" % [count_lit(), flowers.size()]
	var party: Party = story.life.party
	party.set_flag(flag_of(area.id, index))
	GameAudio.of(self).sfx("beat_good", 0.8 + 0.12 * count_lit())
	if not all_lit():
		party.persist()
		return
	var flag: String = str((area.data.get("guardian", {}) as Dictionary).get("flag", ""))
	party.set_flag(flag)
	party.persist()
	wake_guardian(true)
	if not flag.is_empty():
		story.hook("flag:" + flag)


## The place's big titan comes out: a wild one like the others, met by walking up to it. `rising`: it grows out of the
## ground now (the last flower just lit); else it is simply there.
func wake_guardian(rising: bool = false) -> void:
	var who: Dictionary = area.data.get("guardian", {})
	if _woke or who.is_empty() or area.wild == null:
		return
	_woke = true
	var at: Vector3 = area.at(who["at"])
	var entry: Dictionary = area.wild.place_wanderer(str(who["titan"]), Vector2(at.x, at.z), int(who["level"]), float(who.get("tall", WildLife.TALL)))
	if not rising:
		return
	var figure: Node3D = entry["node"]
	entry["wait"] = RISE_TIME + 4.0  # It stands and looks before it strolls.
	figure.scale = Vector3(0.6, 0.05, 0.6)
	var rise: Tween = figure.create_tween()
	rise.tween_property(figure, "scale", Vector3.ONE, RISE_TIME).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT).set_delay(0.5)
	rise.parallel().tween_callback(GameAudio.of(self).cry.bind(str(who["titan"]))).set_delay(1.0)


## Draws flower `index`: closed and dark, or open, bright and swaying a little.
func _show(index: int) -> void:
	var f: Dictionary = flowers[index]
	var lit: float = smoothstep(0.0, 1.0, float(f["lit"]))
	var breath: float = 0.92 + 0.08 * sin(_clock * 1.6 + index * 1.9)
	var look: StandardMaterial3D = f["look"]
	look.albedo_color = ASLEEP.lerp(Color.WHITE, lit)
	look.emission = AWAKE
	look.emission_energy_multiplier = GLOW * lit * breath
	(f["pool"] as ShaderMaterial).set_shader_parameter(&"strength", POOL * lit * breath)
	var bulb: Node3D = f["bulb"]
	var pop: float = sin(clampf(float(f["lit"]), 0.0, 1.0) * PI) * 0.18
	bulb.scale = Vector3(lerpf(0.62, 1.0, lit) + pop, lerpf(0.85, 1.0, lit) + pop, lerpf(0.62, 1.0, lit) + pop)
	bulb.rotation.z = 0.06 * sin(_clock * 0.9 + index * 2.3)
