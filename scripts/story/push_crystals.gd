class_name PushCrystals
extends BeyondTask
## The great crystals of a cave behind a star gate (its "crystals" key: for each one the corners of the groove it stands in,
## its seat last) and the lava rivers across the cave (its "lava" key: [z, half as wide], one for each crystal). A crystal
## moves when the player walks against it along its groove, forward only, so it can never get stuck. In its seat it turns
## from ember to ice (BeyondTask: saved, counted), and the cold runs out over its river, which turns to stone they can
## walk on. One not yet home stands at its groove's start again when the place is next opened.

const DIR: String = "res://assets/story/places/ember-deep/"
const CRYSTAL: String = DIR + "push-crystal.glb"
const SEAT: String = DIR + "crystal-seat.glb"
const LAVA_SHADER: String = DIR + "lava.gdshader"
const FALLS: String = DIR + "lava-falls.glb"
const FALL_SHADER: String = DIR + "lava_fall.gdshader"
const GROOVE_SHADER: String = DIR + "groove.gdshader"
const GRINDS: String = "res://assets/story/audio/tyre-cobble.ogg"
const HISSES: String = "res://assets/story/audio/water.ogg"
const EMBER: Color = Color(1.0, 0.36, 0.1)
const ICE: Color = Color(0.3, 0.88, 1.0)
const GLOW: float = 0.95
const POOL: float = 0.6
const POOL_WIDE: float = 6.0
## How far round its middle a crystal blocks (m), and how far from it the tamer's middle is still against it.
const WIDE: float = 0.72
const TOUCH: float = 1.3
## How fast it goes (m/s), and how straight along the groove the tamer must stand behind it and walk (cosines).
const SPEED: float = 1.55
const BEHIND: float = 0.5
const STRAIGHT: float = 0.55
## How fast whoever pushes beside its middle is led behind it (m/s).
const SIDEWAYS: float = 2.4
## Seconds from ember to ice; the cold runs along the river this fast (m/s).
const TURN_TIME: float = 0.9
const COLD_SPEED: float = 11.0
const GROOVE_WIDE: float = 1.25
## Its soft patch (SoftPatches; m).
const PATCH := Vector2(2.3, 2.3)
## The river is drawn this far past its own half width (its crust), and past the place's sides (m).
const CRUST: float = 1.1
const PAST: float = 4.5

## The crystal being pushed now (-1: none; tests read it).
var pushing: int = -1
var _rivers: Array[Dictionary] = []
var _grind: AudioStreamPlayer3D
var _hiss: AudioStreamPlayer3D


static func make(of_area: PlaceArea) -> PushCrystals:
	var crystals := PushCrystals.new()
	crystals.name = "Crystals"
	crystals.area = of_area
	crystals.kind = "crystal"
	crystals.reach = -1.0  # Being near one does nothing: it has to be pushed home.
	crystals.show_time = TURN_TIME
	for i: int in (of_area.data["crystals"] as Array).size():
		crystals._add(i, of_area.data["crystals"][i])
		crystals._add_river(i, of_area.data["lava"][i][0], of_area.data["lava"][i][1])
	crystals._add_falls()
	crystals._grind = crystals._voice("Grind", GRINDS, 0.55)
	crystals._hiss = crystals._voice("Hiss", HISSES, 1.7)
	return crystals


func _voice(called: String, path: String, pitch: float) -> AudioStreamPlayer3D:
	var voice := AudioStreamPlayer3D.new()
	voice.name = called
	voice.stream = load(path) as AudioStream
	voice.pitch_scale = pitch
	voice.unit_size = 12.0
	voice.bus = GameAudio.SFX_BUS
	add_child(voice)
	return voice


func _add(index: int, way: Array) -> void:
	var body := AnimatableBody3D.new()
	body.name = "Crystal%d" % index
	body.sync_to_physics = false
	body.position = area.at(way[0])
	var shape := CollisionShape3D.new()
	shape.name = "Shape"
	var round_post := CylinderShape3D.new()
	round_post.radius = WIDE
	round_post.height = 2.0
	shape.shape = round_post
	shape.position.y = 1.0
	body.add_child(shape)
	var model: Node3D = (load(CRYSTAL) as PackedScene).instantiate() as Node3D
	model.name = "Model"
	body.add_child(model)
	var stone: MeshInstance3D = model.find_child("Crystal", true, false) as MeshInstance3D
	var look: StandardMaterial3D = (stone.mesh.surface_get_material(0) as StandardMaterial3D).duplicate() as StandardMaterial3D
	look.emission_enabled = true
	stone.set_surface_override_material(0, look)
	var pool: ShaderMaterial = StarGate.pool_material(EMBER, 0.0)
	body.add_child(StarGate.pool_mesh("Pool", pool, POOL_WIDE, Vector3(0.0, 0.07, 0.0)))
	var seat: Node3D = (load(SEAT) as PackedScene).instantiate() as Node3D
	seat.name = "Seat%d" % index
	seat.position = area.at(way[-1])
	add_child(seat)
	var long: float = 0.0
	for k: int in way.size() - 1:
		long += (way[k] as Vector2).distance_to(way[k + 1])
	var carved := ShaderMaterial.new()
	carved.shader = load(GROOVE_SHADER) as Shader
	carved.set_shader_parameter(&"long", long)
	var groove := MeshInstance3D.new()
	groove.name = "Groove%d" % index
	groove.mesh = _groove(way)
	carved.render_priority = SoftPatches.GROUND_PRIORITY  # It is the ground: a patch lies on it.
	groove.material_override = carved
	groove.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(groove)
	SoftPatches.put_under(body, PATCH, false)
	_take(body, 2.7, {"way": way, "long": long, "gone": 0.0, "look": look, "pool": pool, "groove": carved})


## The groove's floor: a flat strip for every straight, square at its corners (UV.x: metres along it, UV.y across).
func _groove(way: Array) -> ArrayMesh:
	var made := SurfaceTool.new()
	made.begin(Mesh.PRIMITIVE_TRIANGLES)
	var done: float = 0.0
	for k: int in way.size() - 1:
		var from: Vector2 = way[k]
		var to: Vector2 = way[k + 1]
		var ahead: Vector2 = (to - from).normalized()
		var side: Vector2 = Vector2(-ahead.y, ahead.x) * GROOVE_WIDE / 2.0
		var long: float = from.distance_to(to)
		# The first one starts behind the crystal; each later one starts past the corner before it.
		var back: float = GROOVE_WIDE / 2.0 if k == 0 else -GROOVE_WIDE / 2.0
		var on: float = GROOVE_WIDE / 2.0 if k < way.size() - 2 else 0.0
		var a: Vector2 = from - ahead * back
		var b: Vector2 = to + ahead * on
		for corner: Array in [[a - side, -back, 0.0], [a + side, -back, 1.0], [b + side, long + on, 1.0], [a - side, -back, 0.0], [b + side, long + on, 1.0], [b - side, long + on, 0.0]]:
			made.set_uv(Vector2(done + float(corner[1]), corner[2]))
			made.set_normal(Vector3.UP)
			made.add_vertex(area.at(corner[0]) + Vector3(0.0, 0.035, 0.0))
		done += long
	return made.commit()


func _add_river(index: int, z: float, half: float) -> void:
	var walk: Rect2 = area.data["walk"]
	var wide: float = walk.size.x + PAST * 2.0
	var look := ShaderMaterial.new()
	look.shader = load(LAVA_SHADER) as Shader
	look.render_priority = SoftPatches.GROUND_PRIORITY  # Cold, it is ground to walk on.
	GroundPaint.water(look)
	var seat: Vector3 = area.at((area.data["crystals"][index] as Array)[-1])
	look.set_shader_parameter(&"middle", area.at(Vector2(0.0, z)).z)
	look.set_shader_parameter(&"wide", half)
	look.set_shader_parameter(&"cold_from", seat.x)
	look.set_shader_parameter(&"side", 1.0 if index % 2 == 0 else -1.0)
	var plane := PlaneMesh.new()
	plane.size = Vector2(wide, (half + CRUST) * 2.0)
	plane.material = look
	var sheet := MeshInstance3D.new()
	sheet.name = "Lava%d" % index
	sheet.mesh = plane
	sheet.position = area.at(Vector2(walk.get_center().x, z)) + Vector3(0.0, 0.03, 0.0)
	sheet.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(sheet)
	var wall := StaticBody3D.new()
	wall.name = "PondLava%d" % index  # The view looks past it (ShoulderRig).
	wall.add_child(PlaceKit.box_shape(Vector3(wide, 3.0, half * 2.0), Vector3(0.0, 1.5, 0.0)))
	wall.position = area.at(Vector2(walk.get_center().x, z))
	add_child(wall)
	var warm := OmniLight3D.new()
	warm.name = "Warm%d" % index
	warm.light_color = EMBER
	warm.omni_range = 9.0
	warm.light_energy = 1.6
	warm.shadow_enabled = false
	warm.position = area.at(Vector2(0.0, z)) + Vector3(0.0, 1.6, 0.0)
	add_child(warm)
	_rivers.append({"look": look, "wall": wall, "cold": 0.0, "warm": warm, "far": wide})


## The lava that comes down the cave's walls into the rivers.
func _add_falls() -> void:
	var falls: Node3D = (load(FALLS) as PackedScene).instantiate() as Node3D
	falls.name = "Falls"
	falls.position = area.at(Vector2.ZERO)
	var look := ShaderMaterial.new()
	look.shader = load(FALL_SHADER) as Shader
	GroundPaint.water(look)
	for sheet: MeshInstance3D in falls.find_children("*", "MeshInstance3D", true, false):
		sheet.material_override = look
		sheet.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(falls)


## Where on the ground a crystal stands `gone` metres along its groove, and the way it goes there.
static func along(way: Array, gone: float) -> Array[Vector2]:
	var left: float = gone
	for k: int in way.size() - 1:
		var from: Vector2 = way[k]
		var to: Vector2 = way[k + 1]
		var long: float = from.distance_to(to)
		if left < long - 0.001 or k == way.size() - 2:
			return [from.lerp(to, clampf(left / long, 0.0, 1.0)), (to - from).normalized()]
		left -= long
	return [way[0], Vector2.ZERO]


func is_cold(index: int) -> bool:
	return bool(things[index]["on"]) and float(_rivers[index]["cold"]) >= float(_rivers[index]["far"])


func _settle() -> void:
	for i: int in things.size():
		if bool(things[i]["on"]):
			_stand(i, things[i]["long"])
			_rivers[i]["cold"] = _rivers[i]["far"]
		_chill(i)


func _stand(index: int, gone: float) -> void:
	things[index]["gone"] = gone
	(things[index]["node"] as Node3D).position = area.at(along(things[index]["way"], gone)[0])


func _physics_process(delta: float) -> void:
	super._physics_process(delta)
	var story: StoryLife = _screen.get_node_or_null("StoryLife") as StoryLife if _screen != null else null
	var before: int = pushing
	pushing = -1
	if story != null and not story.busy() and not area.tamer.held:
		for i: int in things.size():
			if not bool(things[i]["on"]) and _push(i, delta, story):
				pushing = i
				break
	if pushing != before:
		if pushing >= 0:
			_grind.play()
		else:
			_grind.stop()
	if pushing >= 0:
		_grind.position = (things[pushing]["node"] as Node3D).position
	for i: int in things.size():
		if bool(things[i]["on"]) and float(_rivers[i]["cold"]) < float(_rivers[i]["far"]):
			_rivers[i]["cold"] = float(_rivers[i]["cold"]) + COLD_SPEED * delta
			_chill(i)


## Moves crystal `index` on when the tamer walks against its back. True while it goes.
func _push(index: int, delta: float, story: StoryLife) -> bool:
	var t: Dictionary = things[index]
	var tamer: Tamer = area.tamer
	var node: Node3D = t["node"]
	var gap := Vector2(node.global_position.x - tamer.global_position.x, node.global_position.z - tamer.global_position.z)
	if gap.length() > TOUCH or tamer.asked.length() < 0.2:
		return false
	var ahead: Vector2 = along(t["way"], t["gone"])[1]
	if gap.normalized().dot(ahead) < BEHIND or tamer.asked.normalized().dot(ahead) < STRAIGHT:
		return false
	_stand(index, minf(float(t["gone"]) + SPEED * delta, t["long"]))
	# Whoever pushes a little beside its middle is led behind it, or it would slip off to the side.
	var beside: Vector2 = gap - ahead * gap.dot(ahead)
	tamer.global_position += Vector3(beside.x, 0.0, beside.y).limit_length(SIDEWAYS * delta)
	if float(t["gone"]) >= float(t["long"]):
		light(index, story)
	return true


func light(index: int, story: StoryLife) -> void:
	_hiss.position = (things[index]["node"] as Node3D).position
	_hiss.play()
	_steam(index)
	# The view goes over the river that is open now (the last one: to the guardian, BeyondTask).
	if count_lit() + 1 < things.size():
		_turn_view(area.at(Vector2((things[index]["way"][-1] as Vector2).x, float(area.data["lava"][index][0]) - 6.0)))
	super.light(index, story)


## The cold as far as it has run over river `index`: stone behind it, which no longer stops anybody.
func _chill(index: int) -> void:
	var river: Dictionary = _rivers[index]
	(river["look"] as ShaderMaterial).set_shader_parameter(&"cold", river["cold"])
	var share: float = clampf(float(river["cold"]) / (float(river["far"]) * 0.5), 0.0, 1.0)
	var warm: OmniLight3D = river["warm"]
	warm.light_energy = 1.6 * (1.0 - share)
	warm.visible = share < 1.0
	((river["wall"] as Node).get_child(0) as CollisionShape3D).disabled = share >= 1.0


## White steam over the river as it cools.
func _steam(index: int) -> void:
	var puffs := CPUParticles3D.new()
	puffs.name = "Steam"
	var ball := QuadMesh.new()
	ball.size = Vector2(1.5, 1.5)
	var look := StandardMaterial3D.new()
	look.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	look.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	look.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	look.vertex_color_use_as_albedo = true
	var soft := GradientTexture2D.new()
	soft.fill = GradientTexture2D.FILL_RADIAL
	soft.fill_from = Vector2(0.5, 0.5)
	soft.fill_to = Vector2(0.5, 0.0)
	soft.gradient = Gradient.new()
	soft.gradient.set_color(0, Color(1.0, 1.0, 1.0, 0.8))
	soft.gradient.set_color(1, Color(1.0, 1.0, 1.0, 0.0))
	look.albedo_texture = soft
	ball.material = look
	puffs.mesh = ball
	puffs.amount = 46
	puffs.lifetime = 2.6
	puffs.one_shot = true
	# All at once: a puff that still waits for its turn would show as a dark ball in the middle.
	puffs.explosiveness = 1.0
	puffs.lifetime_randomness = 0.5
	puffs.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	puffs.emission_box_extents = Vector3(13.0, 0.1, float(area.data["lava"][index][1]))
	puffs.direction = Vector3.UP
	puffs.spread = 18.0
	puffs.gravity = Vector3(0.0, 0.25, 0.0)
	puffs.initial_velocity_min = 0.7
	puffs.initial_velocity_max = 1.5
	puffs.scale_amount_min = 0.7
	puffs.scale_amount_max = 1.7
	var fade := Gradient.new()
	fade.set_color(0, Color(0.9, 0.97, 1.0, 0.0))
	fade.set_color(1, Color(0.85, 0.9, 1.0, 0.0))
	fade.add_point(0.2, Color(0.92, 0.97, 1.0, 0.75))
	fade.add_point(0.6, Color(0.88, 0.93, 1.0, 0.35))
	puffs.color_ramp = fade
	puffs.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	puffs.position = area.at(Vector2(0.0, area.data["lava"][index][0])) + Vector3(0.0, 0.3, 0.0)
	add_child(puffs)
	puffs.emitting = true
	puffs.finished.connect(puffs.queue_free)


## Draws crystal `index`: ember, breathing, its groove's arrows running to its seat; or ice, at home.
func _show(index: int) -> void:
	var t: Dictionary = things[index]
	var lit: float = smoothstep(0.0, 1.0, float(t["lit"]))
	var breath: float = 0.5 + 0.5 * sin(_clock * 2.0 + index)
	var tone: Color = EMBER.lerp(ICE, lit)
	var look: StandardMaterial3D = t["look"]
	look.albedo_color = tone.darkened(0.15)
	look.emission = tone
	look.emission_energy_multiplier = GLOW * lerpf(0.72 + 0.28 * breath, 1.0, lit)
	var pool: ShaderMaterial = t["pool"]
	pool.set_shader_parameter(&"colour", tone)
	pool.set_shader_parameter(&"strength", POOL * lerpf(0.7 + 0.3 * breath, 1.0, lit))
	var carved: ShaderMaterial = t["groove"]
	carved.set_shader_parameter(&"gone", t["gone"])
	carved.set_shader_parameter(&"home", lit)
