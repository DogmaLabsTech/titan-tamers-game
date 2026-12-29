class_name StarTrail
extends BeyondTask
## The falling star of a garden of islands under the stars (its "stars" key: where it lands on each isle, in order). The
## player walks up to it; it springs into the air, flies on to the next isle and lays a road of starlight behind it
## (PlaceIsles.road), which stays for good (BeyondTask: saved, counted). From the last isle it flies up into the sky, a
## constellation lights (StarSky) and the guardian comes. No road can be missed: there is one star, and it waits.

const DIR: String = "res://assets/story/places/star-garden/"
const STAR: String = DIR + "falling-star.glb"
const ROAD_SHADER: String = DIR + "star_road.gdshader"
const REACH: float = 1.3
const GOLD: Color = Color(1.0, 0.78, 0.3)
const GLOW: float = 1.1
const POOL: float = 0.8
const POOL_WIDE: float = 5.6
## Seconds its flight lasts, how high it goes on the way (m), how high it hangs over the ground, and how far up the last
## one flies.
const FLIES: float = 2.1
const HIGH: float = 4.2
const HANGS: float = 1.05
const SKY: Vector3 = Vector3(0.0, 46.0, -60.0)
const SPIN: float = 0.35
## The road lies a little over the rims at both its ends (m).
const OVER: float = 0.55
## The view looks this far up, and this far west of north (degrees), while the constellation lights, this long (s).
const LOOKS_UP: float = 14.0
const LOOKS_WEST: float = 17.0
const LOOK_TIME: float = 5.2

## The one star: it is always at one place only.
var star: Node3D
var _look: StandardMaterial3D
var _pool: ShaderMaterial
var _pool_mesh: MeshInstance3D
var _tail: CPUParticles3D
var _chime: AudioStreamPlayer3D
var _looking: float = 0.0


static func make(of_area: PlaceArea) -> StarTrail:
	var trail := StarTrail.new()
	trail.name = "Stars"
	trail.area = of_area
	trail.kind = "star"
	trail.reach = REACH
	trail.show_time = FLIES
	trail._add_star()
	var spots: Array = of_area.data["stars"]
	for i: int in spots.size():
		trail._add(i, spots[i])
	return trail


func _add_star() -> void:
	star = (load(STAR) as PackedScene).instantiate() as Node3D
	star.name = "Star"
	var body: MeshInstance3D = star.find_child("*Star*", true, false) as MeshInstance3D
	_look = (body.mesh.surface_get_material(0) as StandardMaterial3D).duplicate() as StandardMaterial3D
	_look.emission_enabled = true
	_look.emission = GOLD
	_look.emission_energy_multiplier = GLOW
	body.set_surface_override_material(0, _look)
	body.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(star)
	_pool = StarGate.pool_material(GOLD, 0.0)
	_pool_mesh = StarGate.pool_mesh("Pool", _pool, POOL_WIDE, Vector3.ZERO)
	add_child(_pool_mesh)
	_tail = CPUParticles3D.new()
	_tail.name = "Tail"
	var spark := QuadMesh.new()
	spark.size = Vector2(0.34, 0.34)
	var soft := StandardMaterial3D.new()
	soft.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	soft.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	soft.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	soft.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	soft.vertex_color_use_as_albedo = true
	var round_dot := GradientTexture2D.new()
	round_dot.fill = GradientTexture2D.FILL_RADIAL
	round_dot.fill_from = Vector2(0.5, 0.5)
	round_dot.fill_to = Vector2(0.5, 0.0)
	round_dot.gradient = Gradient.new()
	round_dot.gradient.set_color(0, Color(1.0, 0.95, 0.8, 1.0))
	round_dot.gradient.set_color(1, Color(1.0, 0.7, 0.3, 0.0))
	soft.albedo_texture = round_dot
	spark.material = soft
	_tail.mesh = spark
	_tail.amount = 60
	_tail.lifetime = 1.1
	_tail.local_coords = false
	_tail.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	_tail.emission_sphere_radius = 0.22
	_tail.gravity = Vector3(0.0, -0.6, 0.0)
	_tail.spread = 180.0
	_tail.initial_velocity_min = 0.1
	_tail.initial_velocity_max = 0.5
	_tail.scale_amount_min = 0.4
	_tail.scale_amount_max = 1.2
	var fade := Gradient.new()
	fade.set_color(0, Color(1.0, 0.95, 0.75, 1.0))
	fade.set_color(1, Color(0.7, 0.55, 1.0, 0.0))
	_tail.color_ramp = fade
	_tail.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_tail.emitting = false
	star.add_child(_tail)
	_chime = AudioStreamPlayer3D.new()
	_chime.name = "Chime"
	_chime.stream = load("res://assets/story/audio/bell.ogg") as AudioStream
	_chime.pitch_scale = 1.8
	_chime.unit_size = 14.0
	_chime.bus = GameAudio.SFX_BUS
	add_child(_chime)


func _add(index: int, spot: Vector2) -> void:
	var node := Node3D.new()
	node.name = "Lands%d" % index
	node.position = area.at(spot)
	var more: Dictionary = {}
	var isles: Array = area.data["isles"]
	if index < isles.size() - 1:
		var ends: Array[Vector2] = PlaceIsles.road(isles, index)
		var from: Vector3 = area.at(ends[0])
		var to: Vector3 = area.at(ends[1])
		var way: Vector3 = to - from
		var long: float = way.length() + OVER * 2.0
		var plane := PlaneMesh.new()
		plane.size = Vector2(PlaceIsles.ROAD_HALF * 2.0 + 0.5, long)
		var look := ShaderMaterial.new()
		look.shader = load(ROAD_SHADER) as Shader
		look.render_priority = SoftPatches.GROUND_PRIORITY  # The ground of whoever walks it.
		look.set_shader_parameter(&"long", long)
		look.set_shader_parameter(&"wide", plane.size.x)
		plane.material = look
		var road := MeshInstance3D.new()
		road.name = "Road%d" % index
		road.mesh = plane
		road.position = (from + to) / 2.0 + Vector3.UP * 0.045
		road.rotation.y = atan2(-way.x, -way.z)
		road.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(road)
		# Unseen rails along both its sides (the view looks past them: ShoulderRig).
		var rails := StaticBody3D.new()
		rails.name = "PondRoad%d" % index
		rails.position = (from + to) / 2.0
		rails.rotation.y = road.rotation.y
		for side: float in [-1.0, 1.0]:
			rails.add_child(PlaceKit.box_shape(Vector3(0.4, 3.0, way.length() + 0.5), Vector3(side * (PlaceIsles.ROAD_HALF + 0.2), 1.5, 0.0)))
		add_child(rails)
		more = {"road": road, "look": look}
	_take(node, 2.5, more)


func _doors(index: int) -> Array[CollisionShape3D]:
	var out: Array[CollisionShape3D] = []
	for end: int in 2:
		out.append(area.find_child(PlaceIsles.DOOR % [index, end], true, false) as CollisionShape3D)
	return out


func _settle() -> void:
	for i: int in things.size():
		if things[i].has("road"):
			_open(i, bool(things[i]["on"]))
	if all_lit() and area.cosmos != null:
		area.cosmos.wake(true)


func _open(index: int, open: bool) -> void:
	for door: CollisionShape3D in _doors(index):
		door.disabled = open


## Where the star waits: the first isle whose star has not been met (-1: it is in the sky).
func waits_on() -> int:
	return count_lit() if not all_lit() else -1


## The star is met in its order only, and only once it has landed.
func light(index: int, story: StoryLife) -> void:
	if index != waits_on() or is_flying():
		return
	_chime.position = (things[index]["node"] as Node3D).position
	_chime.play()
	super.light(index, story)
	if index + 1 < things.size():
		_turn_view((things[index + 1]["node"] as Node3D).global_position)
	elif area.cosmos != null:
		area.cosmos.wake()
		_rig().turn_to(deg_to_rad(LOOKS_WEST), -LOOKS_UP)
		_looking = LOOK_TIME


func _rig() -> ShoulderRig:
	return _screen.camera().rig


## The sky has been seen: down again to the guardian, unless the player looks elsewhere by now.
func _look_down() -> void:
	if _rig().pitch > -LOOKS_UP / 2.0:
		return
	_turn_view(area.at((area.data["guardian"] as Dictionary)["at"]))
	_rig().look_level()


func is_flying() -> bool:
	return things.any(func(t: Dictionary) -> bool: return bool(t["on"]) and float(t["lit"]) < 1.0)


func _physics_process(delta: float) -> void:
	super._physics_process(delta)
	if _looking > 0.0:
		_looking -= delta
		if _looking <= 0.0:
			_look_down()
	for i: int in things.size():
		if things[i].has("road") and bool(things[i]["on"]) and float(things[i]["lit"]) >= 1.0 and not _doors(i)[0].disabled:
			_open(i, true)
	_draw_star()


func _show(index: int) -> void:
	var t: Dictionary = things[index]
	if t.has("road"):
		(t["look"] as ShaderMaterial).set_shader_parameter(&"shown", float(t["lit"]))
		(t["road"] as Node3D).visible = float(t["lit"]) > 0.0


## The star, where it is now: hanging over its spot, or on its way to the next.
func _draw_star() -> void:
	var from: int = -1
	for i: int in things.size():
		if bool(things[i]["on"]) and float(things[i]["lit"]) < 1.0:
			from = i
	star.rotation.y = TAU * SPIN * _clock
	if from >= 0:
		var share: float = float(things[from]["lit"])
		var a: Vector3 = (things[from]["node"] as Node3D).position + Vector3.UP * HANGS
		var last: bool = from == things.size() - 1
		var b: Vector3 = a + SKY if last else (things[from + 1]["node"] as Node3D).position + Vector3.UP * HANGS
		var eased: float = share * share if last else smoothstep(0.0, 1.0, share)
		star.visible = true
		star.position = a.lerp(b, eased) + Vector3.UP * (0.0 if last else HIGH * 4.0 * eased * (1.0 - eased))
		star.scale = Vector3.ONE * (1.0 + 0.4 * sin(share * PI))
		star.rotation.y *= 5.0
		_tail.emitting = true
		_pool_mesh.position = Vector3(star.position.x, 0.06, star.position.z)
		_pool.set_shader_parameter(&"strength", POOL * (1.0 - sin(share * PI)) * (1.0 - share if last else 1.0))
		return
	_tail.emitting = false
	var at: int = waits_on()
	star.visible = at >= 0
	_pool_mesh.visible = at >= 0
	if at < 0:
		return
	var breath: float = 0.5 + 0.5 * sin(_clock * 2.4)
	var spot: Vector3 = (things[at]["node"] as Node3D).position
	star.position = spot + Vector3.UP * (HANGS + 0.12 * sin(_clock * 1.7))
	star.scale = Vector3.ONE
	_look.emission_energy_multiplier = GLOW * (0.85 + 0.3 * breath)
	_pool_mesh.position = spot + Vector3.UP * 0.06
	_pool.set_shader_parameter(&"strength", POOL * (0.75 + 0.25 * breath))
