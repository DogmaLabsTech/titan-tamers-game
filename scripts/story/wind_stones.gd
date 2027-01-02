class_name WindStones
extends BeyondTask
## The wind stones of a place whose ground is rocks in the air (its "winds" key: for each stone where its ring lies, at the
## edge of one rock, and where it sets the tamer down on the next). Walking into a stone's ring wakes it for good (BeyondTask:
## saved, counted): its wheel turns, a road of wind blows over the gap, and the wind picks the tamer up and carries them
## over. From then on both rings carry, there and back, whoever steps into one. With the last stone the guardian comes.

const STONE: String = "res://assets/story/places/thunder-shelf/wind-stone.glb"
const RING: String = "res://assets/story/places/thunder-shelf/wind-ring.glb"
const ROAD_SHADER: String = "res://assets/story/places/thunder-shelf/wind_road.gdshader"
const BLOWS: String = "res://assets/story/audio/wind.ogg"
## Being this close to a ring's middle (m) wakes its stone; this close, the wind takes the tamer.
const REACH: float = 1.35
const CATCH: float = 0.95
const WAKE_TIME: float = 1.0
## The stone beside its ring (the model's place for it: shelf_models.py STONE_AT) blocks this far round it.
const STONE_AT: Vector3 = Vector3(1.75, 0.0, -0.55)
const STONE_WIDE: float = 0.52
const ASLEEP: Color = Color(0.4, 0.42, 0.52)
const AWAKE: Color = Color(0.36, 1.0, 0.86)
const GLOW: float = 1.1
const POOL: float = 0.7
const POOL_WIDE: float = 5.4
## The wheel's turns a second once awake.
const SPIN: float = 0.55
## The way through the air: how high (m) and how long (s) for a gap, and more for each metre of it.
const HIGH: Vector2 = Vector2(1.5, 0.14)
const LASTS: Vector2 = Vector2(0.85, 0.075)
## Ribbons of wind along each road, and corners along one.
const RIBBONS: int = 3
const ROAD_STEPS: int = 18
const ROAD_WIDE: float = 0.42

## The way under way: {from, to, time, lasts, high, yaw, ring}; empty when nobody flies.
var flight: Dictionary = {}
## Flights so far (tests read it).
var flights: int = 0
## The ring the tamer was set down on ("2a", "2b"): it carries again only once they have left it.
var _rest_on: String = ""
## Whether the rings have been looked at yet: a game opened on one leaves the tamer standing there.
var _looked: bool = false
var _sound: AudioStreamPlayer3D


static func make(of_area: PlaceArea) -> WindStones:
	var winds := WindStones.new()
	winds.name = "Winds"
	winds.area = of_area
	winds.kind = "wind"
	winds.reach = REACH
	winds.show_time = WAKE_TIME
	for i: int in (of_area.data["winds"] as Array).size():
		winds._add(i, of_area.data["winds"][i][0], of_area.data["winds"][i][1])
	winds._sound = AudioStreamPlayer3D.new()
	winds._sound.name = "Gust"
	winds._sound.stream = load(BLOWS) as AudioStream
	winds._sound.pitch_scale = 1.5
	winds._sound.unit_size = 12.0
	winds._sound.bus = GameAudio.SFX_BUS
	winds.add_child(winds._sound)
	return winds


func _add(index: int, from: Vector2, to: Vector2) -> void:
	var body := StaticBody3D.new()
	body.name = "Stone%d" % index
	body.position = area.at(from)
	# The model's north is the way it blows.
	var way: Vector2 = to - from
	body.rotation.y = atan2(-way.x, -way.y)
	var model: Node3D = (load(STONE) as PackedScene).instantiate() as Node3D
	model.name = "Model"
	body.add_child(model)
	var shape := CollisionShape3D.new()
	shape.name = "Shape"
	var post := CylinderShape3D.new()
	post.radius = STONE_WIDE
	post.height = 2.6
	shape.shape = post
	shape.position = STONE_AT + Vector3(0.0, 1.3, 0.0)
	body.add_child(shape)
	var pool: ShaderMaterial = StarGate.pool_material(AWAKE, 0.0)
	body.add_child(StarGate.pool_mesh("Pool", pool, POOL_WIDE, Vector3(0.0, 0.06, 0.0)))
	var far := Node3D.new()
	far.name = "Landing%d" % index
	far.position = area.at(to)
	far.rotation.y = body.rotation.y + PI
	var ring: Node3D = (load(RING) as PackedScene).instantiate() as Node3D
	ring.name = "Model"
	far.add_child(ring)
	far.add_child(StarGate.pool_mesh("Pool", pool, POOL_WIDE, Vector3(0.0, 0.06, 0.0)))
	add_child(far)
	var look: StandardMaterial3D = null
	for holder: Node3D in [model, ring]:
		var sign: MeshInstance3D = holder.find_child("Swirl", true, false) as MeshInstance3D
		if look == null:
			look = (sign.mesh.surface_get_material(0) as StandardMaterial3D).duplicate() as StandardMaterial3D
			look.vertex_color_use_as_albedo = false
			look.emission_enabled = true
		sign.set_surface_override_material(0, look)
		sign.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var blows := ShaderMaterial.new()
	blows.shader = load(ROAD_SHADER) as Shader
	blows.set_shader_parameter(&"colour", AWAKE)
	blows.set_shader_parameter(&"long", way.length())
	var road := MeshInstance3D.new()
	road.name = "Road%d" % index
	road.mesh = _road(area.at(from), area.at(to))
	road.material_override = blows
	road.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(road)
	_take(body, 3.5, {"far": far, "look": look, "pool": pool, "rotor": model.find_child("Rotor", true, false), "blows": blows, "road": road, "turns": 0.0,
			"signs": [model.find_child("Swirl", true, false), ring.find_child("Swirl", true, false)]})


## Where the feet are at `share` of the way from `from` to `to`, `high` m up in its middle.
static func on_the_way(from: Vector3, to: Vector3, high: float, share: float) -> Vector3:
	return from.lerp(to, share) + Vector3.UP * high * 4.0 * share * (1.0 - share)


static func height_of(from: Vector3, to: Vector3) -> float:
	return HIGH.x + HIGH.y * from.distance_to(to)


## The ribbons of wind from ring to ring, twisting round the way the tamer flies.
func _road(from: Vector3, to: Vector3) -> ArrayMesh:
	var made := SurfaceTool.new()
	made.begin(Mesh.PRIMITIVE_TRIANGLES)
	var high: float = height_of(from, to)
	var side: Vector3 = (to - from).cross(Vector3.UP).normalized()
	for r: int in RIBBONS:
		var rows: Array[Array] = []
		for k: int in ROAD_STEPS + 1:
			var share: float = float(k) / ROAD_STEPS
			var turn: float = TAU * (float(r) / RIBBONS + share * 0.5)
			var wide: float = 0.45 + 0.4 * sin(share * PI)
			var middle: Vector3 = on_the_way(from, to, high, share) + Vector3.UP * 0.55 + (side * cos(turn) + Vector3.UP * sin(turn)) * wide
			var across: Vector3 = (side * -sin(turn) + Vector3.UP * cos(turn)) * ROAD_WIDE * 0.5
			rows.append([middle - across, middle + across, share])
		for k: int in ROAD_STEPS:
			var a: Array = rows[k]
			var b: Array = rows[k + 1]
			for corner: Array in [[a[0], a[2], 0.0], [a[1], a[2], 1.0], [b[1], b[2], 1.0], [a[0], a[2], 0.0], [b[1], b[2], 1.0], [b[0], b[2], 0.0]]:
				made.set_uv(Vector2(corner[1], corner[2]))
				made.add_vertex(corner[0])
	return made.commit()


func light(index: int, story: StoryLife) -> void:
	_sound.position = (things[index]["node"] as Node3D).position + Vector3.UP * 2.0
	_sound.play()
	# The view goes the way the wind will blow (the last one: to the guardian, BeyondTask).
	if count_lit() + 1 < things.size():
		_turn_view((things[index]["far"] as Node3D).position)
	super.light(index, story)


func _physics_process(delta: float) -> void:
	super._physics_process(delta)
	if not flight.is_empty():
		_fly(delta)
		return
	var story: StoryLife = _screen.get_node_or_null("StoryLife") as StoryLife if _screen != null else null
	if story == null or story.busy() or area.tamer.held or not area.tamer.is_on_floor():
		return
	var feet: Vector3 = area.tamer.global_position
	var on: String = ""
	for i: int in things.size():
		if not bool(things[i]["on"]) or float(things[i]["lit"]) < 1.0:
			continue
		var ends: Array[Vector3] = [(things[i]["node"] as Node3D).global_position, (things[i]["far"] as Node3D).global_position]
		for end: int in 2:
			var ring: String = "%d%s" % [i, "ab"[end]]
			var off: float = Vector2(feet.x - ends[end].x, feet.z - ends[end].z).length()
			if off <= REACH and (ring == _rest_on or not _looked):
				on = ring
			elif off <= CATCH:
				_take_off(i, ends[1 - end], "%d%s" % [i, "ab"[1 - end]])
				return
	_rest_on = on
	_looked = true


func _take_off(index: int, to: Vector3, ring: String) -> void:
	var tamer: Tamer = area.tamer
	var from: Vector3 = tamer.global_position
	var way: Vector3 = to - from
	flights += 1
	flight = {"from": from, "to": to + Vector3(0.0, 0.02, 0.0), "time": 0.0, "lasts": LASTS.x + LASTS.y * way.length(), "high": height_of(from, to),
		"yaw": atan2(-way.x, -way.z), "ring": ring, "thing": index}
	tamer.held = true
	tamer.held_push = Vector2.ZERO
	_turn_view(to)
	GameAudio.of(self).sfx("dodge", 0.7)
	_sound.play()


func _fly(delta: float) -> void:
	var tamer: Tamer = area.tamer
	flight["time"] = float(flight["time"]) + delta
	var share: float = clampf(float(flight["time"]) / float(flight["lasts"]), 0.0, 1.0)
	# Off with a gust, down softly.
	var eased: float = lerpf(share, smoothstep(0.0, 1.0, share), 0.6)
	_sound.position = tamer.global_position
	tamer.rotation.y = lerp_angle(tamer.rotation.y, float(flight["yaw"]), 1.0 - exp(-10.0 * delta))
	if share < 1.0:
		tamer.carried_to = on_the_way(flight["from"], flight["to"], flight["high"], eased)
		return
	_rest_on = str(flight["ring"])
	set_down()


## Ends a flight: the tamer stands where it leads.
func set_down() -> void:
	if flight.is_empty():
		return
	var tamer: Tamer = area.tamer
	tamer.carried_to = null
	tamer.global_position = flight["to"]
	# A talk that opened in the air still holds the tamer.
	var story: StoryLife = _screen.get_node_or_null("StoryLife") as StoryLife if _screen != null else null
	tamer.held = story != null and story.holds() > 0
	flight = {}


func _exit_tree() -> void:
	if not flight.is_empty() and is_instance_valid(area.tamer):
		area.tamer.carried_to = null
		area.tamer.held = false
		flight = {}


## Draws stone `index`: grey and still, its ring breathing a little; or its wheel turning, both rings shining, the wind
## blowing from one to the other.
func _show(index: int) -> void:
	var t: Dictionary = things[index]
	var lit: float = smoothstep(0.0, 1.0, float(t["lit"]))
	var breath: float = 0.5 + 0.5 * sin(_clock * 2.0 + index)
	var look: StandardMaterial3D = t["look"]
	look.albedo_color = ASLEEP.lerp(AWAKE, lit)
	look.emission = AWAKE
	look.emission_energy_multiplier = GLOW * maxf(lit * (0.85 + 0.15 * breath), 0.16 * breath)
	(t["pool"] as ShaderMaterial).set_shader_parameter(&"strength", POOL * maxf(lit, 0.14 * breath))
	(t["blows"] as ShaderMaterial).set_shader_parameter(&"strength", lit)
	(t["road"] as Node3D).visible = lit > 0.0
	t["turns"] = float(t["turns"]) + SPIN * lit * lit * get_physics_process_delta_time()
	(t["rotor"] as Node3D).rotation.z = -TAU * float(t["turns"])
	for sign: Node3D in t["signs"]:
		sign.rotation.y = -TAU * 0.35 * float(t["turns"])
