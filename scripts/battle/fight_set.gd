class_name FightSet
extends Node3D
## The fight stage's live parts (FightStage.add_to makes it, named "FightSet"): the glowing fight
## ring on the ground, the place's particles (FightPlaces: petals, bubbles, embers, leaves or
## stars), the spotlights on a gym arena's posts, the villain's lightning, and the backdrop that floods
## with a move's colour behind a titan for a power move's cutscene (on BACKDROP_LAYER, which the
## fight's own camera leaves out: BattleScreen). The entrance (FightShows) flares the ring at VERSUS
## (pulse_ring) and sweeps a gym's spotlights while the leader is named (sweep_spots). show_backdrop()
## is not used: the fight has one camera, which leaves BACKDROP_LAYER out, and a power move's
## cutscene floods its own backdrop (FightFx.show_backdrop).

## Render layers: the place (every camera), the cutscene backdrop (the cutscene camera only: the
## fight's camera takes it out of its cull mask, as Camera3D's default mask has every layer; the
## backdrop is also hidden until show_backdrop()).
const PLACE_LAYER: int = 1
const BACKDROP_LAYER: int = 4
## The ring: an oval round the middle of the two titans, half its length (from one to the other) and width (m).
const RING_HALF: Vector2 = Vector2(3.85, 2.75)
## How long the ring's flare takes to settle (s of the fight's clock).
const PULSE_TIME: float = 0.6
## Particles: how many, for how long each lives (s), and the box they start in round the middle.
const WEATHER_AMOUNT: int = 90
const WEATHER_LIFE: float = 6.0
const WEATHER_BOX: Vector3 = Vector3(10.0, 3.0, 7.0)
## Per kind: [direction, speed min, speed max, gravity y, size (m), glows].
const WEATHER: Dictionary[String, Array] = {
	"petals": [Vector3(1.0, -0.3, 0.2), 0.6, 1.4, -0.15, 0.13, false],
	"bubbles": [Vector3(0.3, 1.0, 0.0), 0.25, 0.6, 0.05, 0.13, false],
	"embers": [Vector3(0.2, 1.0, 0.1), 0.4, 1.1, 0.12, 0.11, true],
	"leaves": [Vector3(1.0, -0.1, 0.3), 2.2, 3.6, -0.2, 0.17, false],
	"stars": [Vector3(0.0, 1.0, 0.0), 0.05, 0.25, 0.0, 0.2, true],
	"sparks": [Vector3(0.0, 1.0, 0.0), 0.3, 0.9, 0.0, 0.16, true],
}
## The villain's lightning: seconds between strikes (from, to), how long a flash lasts, how far off
## the bolt strikes (m) and the flash's strength.
const STRIKE_EVERY: Vector2 = Vector2(2.5, 5.5)
const FLASH_TIME: float = 0.35
const BOLT_FAR: Vector2 = Vector2(70.0, 95.0)
## The bolt: how high its cloud is (m), how wide it is up there (m), and the glow it lights the cloud with (m).
const BOLT_TALL: float = 40.0
const BOLT_WIDE: float = 0.36
const BOLT_GLOW: float = 26.0
## How far to a side it strikes at most (radians): over the hills between a town's two houses.
const BOLT_SIDE: float = 0.27
const FLASH_ENERGY: float = 1.0

const RING_SHADER: String = "res://assets/battle/arena/fight_ring.gdshader"
const WEATHER_SHADER: String = "res://assets/battle/arena/fight_weather.gdshader"
## Which shape a kind of particle has (fight_weather.gdshader).
const WEATHER_SHAPES: Dictionary[String, int] = {"petals": 0, "leaves": 1, "bubbles": 2, "embers": 3, "stars": 4, "sparks": 4}

const BACKDROP_SHADER: String = """
shader_type spatial;
render_mode unshaded, cull_disabled;
uniform vec4 colour : source_color = vec4(1.0, 0.4, 0.2, 1.0);
uniform vec4 deep : source_color = vec4(0.4, 0.05, 0.05, 1.0);
uniform float kick = 0.0;
float hash(float n) { return fract(sin(n) * 43758.5453); }
void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	p.x *= 1.8;
	float r = length(p);
	float a = atan(p.y, p.x);
	float lane = floor((a / 6.28318 + 0.5) * 90.0);
	float speed = 1.5 + hash(lane) * 2.0;
	float streak = fract(r * 0.6 - TIME * speed + hash(lane + 7.0));
	float line = step(0.82, hash(lane * 3.1)) * smoothstep(0.55, 1.0, streak) * smoothstep(0.15, 0.5, r);
	vec3 base = mix(colour.rgb * 1.4, deep.rgb, smoothstep(0.0, 1.6, r));
	vec3 c = base + vec3(1.0) * line * 0.8 + vec3(1.0, 1.0, 0.9) * smoothstep(0.45, 0.0, r) * 0.9;
	ALBEDO = c * (1.0 + kick * 1.5);
}
"""

## A spotlight's pool of light on the ground (radius, m).
const SPOT_POOL: float = 1.6
## The beam: brightest at the lamp, fading toward the ground, soft at its sides.
const BEAM_SHADER: String = """
shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled;
uniform vec4 colour : source_color = vec4(1.0, 0.95, 0.8, 1.0);
void fragment() {
	float side = abs(dot(normalize(NORMAL), normalize(VIEW)));
	// Gone near the camera and where it is looked along: a beam is a hint of light, never a fog over the fight.
	float near = smoothstep(2.0, 6.5, -VERTEX.z);
	// A cylinder's side runs over the upper half of its UV: gone where it meets the ground, so its foot draws no edge.
	float a = pow(clamp(1.0 - UV.y * 2.0, 0.0, 1.0), 1.3) * pow(side, 2.2) * 0.5 * near;
	ALBEDO = colour.rgb * a;
}
"""
## The pool: a soft bright disc.
const POOL_SHADER: String = """
shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
uniform vec4 colour : source_color = vec4(1.0, 0.95, 0.8, 1.0);
uniform float strength = 0.32;
void fragment() {
	float r = length(UV * 2.0 - 1.0);
	ALBEDO = colour.rgb * smoothstep(1.0, 0.1, r) * strength;
}
"""

static var _dot: GradientTexture2D

var ring: MeshInstance3D
var weather: CPUParticles3D
var backdrop: MeshInstance3D
var spotlights: Array[Node3D] = []
## The villain's lightning (null elsewhere): the far bolt and the flash light.
var bolt: MeshInstance3D
var _cloud_glow: MeshInstance3D
var flash: DirectionalLight3D
## The two titans' spots (the ring's middle is between them).
var mine_at: Vector3
var foe_at: Vector3
var _ring_material: ShaderMaterial
var _backdrop_material: ShaderMaterial
var _rng := RandomNumberGenerator.new()
## The spotlights' sweep and the ring's flare: seconds in (below 0 when not playing).
var _sweep_t: float = -1.0
var _sweep_len: float = 1.0
var _pulse_t: float = -1.0
var _pulse_from: float = 0.0
var _next_strike: float = -1.0
var _strike_t: float = -1.0


## The set round titans at `mine` and `foe`: a ring in `ring_colour` lifted `ring_y` over the ground,
## the particles of `weather_look` ([kind, colour, colour], FightPlaces' "weather").
static func make(mine: Vector3, foe: Vector3, ring_colour: Color, ring_y: float, weather_look: Array) -> FightSet:
	var set_node := FightSet.new()
	set_node.name = "FightSet"
	set_node.mine_at = mine
	set_node.foe_at = foe
	set_node._rng.seed = 1215
	set_node._build_ring(ring_colour, ring_y)
	set_node._build_weather(str(weather_look[0]), weather_look[1], weather_look[2])
	set_node._build_backdrop()
	return set_node


## Soft round dots for the particles.
static func dot() -> GradientTexture2D:
	if _dot == null:
		var ramp := Gradient.new()
		ramp.set_color(0, Color(1.0, 1.0, 1.0, 1.0))
		ramp.set_color(1, Color(1.0, 1.0, 1.0, 0.0))
		ramp.add_point(0.45, Color(1.0, 1.0, 1.0, 0.85))
		_dot = GradientTexture2D.new()
		_dot.gradient = ramp
		_dot.fill = GradientTexture2D.FILL_RADIAL
		_dot.fill_from = Vector2(0.5, 0.5)
		_dot.fill_to = Vector2(1.0, 0.5)
		_dot.width = 64
		_dot.height = 64
	return _dot


func _build_ring(colour: Color, y: float) -> void:
	ring = MeshInstance3D.new()
	ring.name = "FightRing"
	var quad := PlaneMesh.new()
	# A little past the line, for its halo (the shader reads the same share).
	quad.size = Vector2.ONE * RING_HALF.x * 2.16
	ring.mesh = quad
	var middle: Vector3 = (mine_at + foe_at) / 2.0
	ring.position = Vector3(middle.x, y, middle.z)
	ring.rotation.y = atan2(foe_at.x - mine_at.x, foe_at.z - mine_at.z)
	_ring_material = ShaderMaterial.new()
	_ring_material.shader = load(RING_SHADER) as Shader
	_ring_material.set_shader_parameter(&"land_noise_map", LookLand.noise_map())
	_ring_material.set_shader_parameter(&"half_size", RING_HALF)
	_ring_material.set_shader_parameter(&"sign_turn", ring.rotation.y)
	_ring_material.set_shader_parameter(&"colour", colour)
	ring.material_override = _ring_material
	ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(ring)


## How much of the ring's line the ground has worn away (0 fresh to 1).
func wear_ring(share: float) -> void:
	_ring_material.set_shader_parameter(&"worn", share)


## Paints gym sign `kind` (arena_signs.gdshaderinc; below 0 none) in the ring's middle.
func sign_ring(kind: int) -> void:
	_ring_material.set_shader_parameter(&"sign_kind", kind)


func ring_colour() -> Color:
	return _ring_material.get_shader_parameter(&"colour")


func _build_weather(kind: String, from: Color, to: Color) -> void:
	var how: Array = WEATHER.get(kind, WEATHER["petals"])
	weather = CPUParticles3D.new()
	weather.name = "Weather"
	weather.amount = WEATHER_AMOUNT
	weather.lifetime = WEATHER_LIFE
	weather.preprocess = WEATHER_LIFE
	weather.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	weather.emission_box_extents = WEATHER_BOX
	weather.position = (mine_at + foe_at) / 2.0 + Vector3(0.0, 2.2, -1.0)
	weather.direction = how[0]
	weather.spread = 25.0
	weather.gravity = Vector3(0.0, float(how[3]), 0.0)
	weather.initial_velocity_min = float(how[1])
	weather.initial_velocity_max = float(how[2])
	weather.angular_velocity_min = -180.0
	weather.angular_velocity_max = 180.0
	weather.scale_amount_min = 0.5
	weather.scale_amount_max = 1.2
	weather.fixed_fps = 30
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE * float(how[4])
	var m := ShaderMaterial.new()
	m.shader = load(WEATHER_SHADER) as Shader
	m.set_shader_parameter(&"kind", WEATHER_SHAPES.get(kind, 0))
	# The glowing ones bright enough to bloom.
	m.set_shader_parameter(&"bright", 2.2 if bool(how[5]) else 1.0)
	quad.material = m
	weather.mesh = quad
	var ramp := Gradient.new()
	ramp.colors = PackedColorArray([from, to])
	weather.color_initial_ramp = ramp
	# Fades in and out over each one's life (no popping).
	var fade := Gradient.new()
	fade.colors = PackedColorArray([Color(1, 1, 1, 0), Color(1, 1, 1, 1), Color(1, 1, 1, 1), Color(1, 1, 1, 0)])
	fade.offsets = PackedFloat32Array([0.0, 0.12, 0.8, 1.0])
	weather.color_ramp = fade
	weather.layers = PLACE_LAYER
	weather.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(weather)


func weather_kind_colour() -> Color:
	return weather.color_initial_ramp.colors[0]


func _build_backdrop() -> void:
	backdrop = MeshInstance3D.new()
	backdrop.name = "CutsceneBackdrop"
	var quad := QuadMesh.new()
	quad.size = Vector2(60.0, 34.0)
	backdrop.mesh = quad
	_backdrop_material = ShaderMaterial.new()
	var shader := Shader.new()
	shader.code = BACKDROP_SHADER
	_backdrop_material.shader = shader
	backdrop.material_override = _backdrop_material
	backdrop.layers = BACKDROP_LAYER
	backdrop.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	backdrop.visible = false
	add_child(backdrop)


## A soft pool of light on the ground at `at`, `reach` m out, in `colour`: drawn, not lit (a lamp each would shade the
## whole ground on every pixel).
static func light_pool(at: Vector3, colour: Color, reach: float, strength: float = 0.42) -> MeshInstance3D:
	var pool := MeshInstance3D.new()
	pool.name = "LightPool"
	var quad := PlaneMesh.new()
	quad.size = Vector2.ONE * reach * 2.0
	pool.mesh = quad
	pool.position = at
	var m: ShaderMaterial = _glow_material(POOL_SHADER, colour)
	m.set_shader_parameter(&"strength", strength)
	pool.material_override = m
	pool.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return pool


## Two stage spotlights from the gym arena's lamps at `lamps` (stage space), tinted `colour`, resting
## on the two titans; sweep_spots() criss-crosses them over the ring. Each is drawn, not lit: a soft
## glowing beam and a pool of light where it lands (a real light would shade the whole ground on
## every pixel: 3 ms a frame more on a GTX 1060).
func add_spotlights(lamps: Array[Vector3], colour: Color) -> void:
	var tint: Color = Color(1.0, 0.96, 0.85).lerp(colour, 0.35)
	for side: int in lamps.size():
		var spot := Node3D.new()
		spot.name = "Spot%d" % side
		spot.position = lamps[side]
		var beam := MeshInstance3D.new()
		beam.name = "Beam"
		var cone := CylinderMesh.new()
		cone.top_radius = 0.12
		cone.bottom_radius = SPOT_POOL * 0.8
		cone.height = 1.0
		cone.radial_segments = 24
		cone.rings = 1
		cone.cap_top = false
		cone.cap_bottom = false
		beam.mesh = cone
		beam.rotation.x = PI / 2.0
		beam.material_override = _glow_material(BEAM_SHADER, tint)
		beam.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		spot.add_child(beam)
		var pool: MeshInstance3D = light_pool(Vector3.ZERO, tint, SPOT_POOL, 0.12)
		# Beside the spot, not under it: the pool lies flat on the ground however the spot turns.
		pool.name = "Pool%d" % side
		add_child(spot)
		add_child(pool)
		spot.set_meta(&"pool", pool)
		spotlights.append(spot)
	aim_spots()


static func _glow_material(code: String, colour: Color) -> ShaderMaterial:
	var shader := Shader.new()
	shader.code = code
	var m := ShaderMaterial.new()
	m.shader = shader
	m.set_shader_parameter(&"colour", colour)
	return m


## The spotlights rest on the two titans.
func aim_spots() -> void:
	for i: int in spotlights.size():
		_aim(spotlights[i], mine_at if i == 0 else foe_at)


## Points spotlight `spot` at `target` on the ground: its beam reaches there, its pool lies there.
func _aim(spot: Node3D, target: Vector3) -> void:
	var ground := Vector3(target.x, ring.position.y, target.z)
	spot.transform = Transform3D(Basis(), spot.position).looking_at(ground, Vector3.UP)
	var reach: float = spot.position.distance_to(ground)
	var beam: MeshInstance3D = spot.get_node("Beam") as MeshInstance3D
	beam.scale = Vector3(1.0, reach, 1.0)
	beam.position = Vector3(0.0, 0.0, -reach / 2.0)
	var pool: MeshInstance3D = spot.get_meta(&"pool") as MeshInstance3D
	# Under the soles, not over the toes: the ring lies 3 cm over the spots (FightStage._add_set).
	pool.position = ground - Vector3(0.0, 0.022, 0.0)


## The spotlights criss-cross the ring for `time` seconds, then land on the two titans. Played on
## the fight's clock (advance), as the scene that asks for it.
func sweep_spots(time: float) -> void:
	if spotlights.is_empty():
		return
	_sweep_t = 0.0
	_sweep_len = maxf(time, 0.01)


## The ring flares by `amount` (a hit, an entrance) and settles over PULSE_TIME of the fight's clock.
func pulse_ring(amount: float = 1.0) -> void:
	_pulse_from = amount
	_pulse_t = 0.0
	_ring_material.set_shader_parameter(&"pulse", amount)


## Moves the sweep and the flare on by `step` seconds of the fight's clock (BattleScreen calls it).
func advance(step: float) -> void:
	if _sweep_t >= 0.0:
		_sweep_t += step
		var u: float = _sweep_t / _sweep_len
		if u >= 1.0:
			_sweep_t = -1.0
			aim_spots()
		else:
			var middle: Vector3 = (mine_at + foe_at) / 2.0
			for i: int in spotlights.size():
				var side: float = -1.0 if i == 0 else 1.0
				_aim(spotlights[i], middle + Vector3(sin(u * 7.0 + i * 2.0) * 4.0 * side, 0.0, cos(u * 5.0 + i) * 3.0))
	if _pulse_t >= 0.0:
		_pulse_t += step
		var k: float = _pulse_t / PULSE_TIME
		_ring_material.set_shader_parameter(&"pulse", lerpf(_pulse_from, 0.0, minf(k, 1.0)))
		if k >= 1.0:
			_pulse_t = -1.0


## Ends a sweep and a flare at once (a skipped entrance): the spots on the titans, the ring calm.
func finish_all() -> void:
	_sweep_t = -1.0
	_pulse_t = -1.0
	aim_spots()
	_ring_material.set_shader_parameter(&"pulse", 0.0)


## Puts the flooded backdrop `far` metres behind `subject` as seen from `eye`, facing the eye, in
## `colour` (a move's type colour).
func show_backdrop(eye: Vector3, subject: Vector3, colour: Color, far: float = 9.0) -> void:
	_backdrop_material.set_shader_parameter(&"colour", colour)
	_backdrop_material.set_shader_parameter(&"deep", colour.darkened(0.75))
	var dir: Vector3 = (subject - eye).normalized()
	backdrop.position = subject + dir * far
	backdrop.transform = backdrop.transform.looking_at(eye, Vector3.UP)
	backdrop.rotate_object_local(Vector3.UP, PI)
	backdrop.visible = true


func kick_backdrop(amount: float) -> void:
	_backdrop_material.set_shader_parameter(&"kick", amount)


func hide_backdrop() -> void:
	backdrop.visible = false


## The villain's storm: a far lightning bolt every few seconds and a purple-white flash over the
## stage. `sun` is the stage's moon light (it carries the flash's direction).
func add_lightning(sun: DirectionalLight3D) -> void:
	flash = DirectionalLight3D.new()
	flash.name = "Flash"
	flash.light_color = FightPlaces.LIGHTNING
	flash.light_energy = 0.0
	flash.shadow_enabled = false
	# A light at no strength still costs every pixel: it is only on during a flash.
	flash.visible = false
	flash.rotation_degrees = Vector3(-50.0, 160.0, 0.0) if sun == null else sun.rotation_degrees + Vector3(-15.0, 180.0, 0.0)
	add_child(flash)
	bolt = MeshInstance3D.new()
	bolt.name = "Bolt"
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color = Color(FightPlaces.LIGHTNING, 1.0) * 3.0
	m.disable_fog = true
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	bolt.material_override = m
	bolt.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	bolt.visible = false
	add_child(bolt)
	# The cloud it comes from lights up with it.
	_cloud_glow = light_pool(Vector3.ZERO, FightPlaces.LIGHTNING, BOLT_GLOW)
	_cloud_glow.name = "CloudGlow"
	(_cloud_glow.mesh as PlaneMesh).orientation = PlaneMesh.FACE_Z
	_cloud_glow.visible = false
	add_child(_cloud_glow)
	# The first strike comes soon, so the storm is seen at once.
	_next_strike = 0.8


## Strikes now (tests and pictures call it; the storm calls it on its own clock).
func strike() -> void:
	if bolt == null:
		return
	var middle: Vector3 = (mine_at + foe_at) / 2.0
	var side: float = _rng.randf_range(-BOLT_SIDE, BOLT_SIDE)
	var far: float = _rng.randf_range(BOLT_FAR.x, BOLT_FAR.y)
	# Behind the foe, as the camera looks (north, -z), off to one side.
	var foot := middle + Vector3(sin(side) * far, 0.0, -cos(side) * far)
	bolt.mesh = _bolt_mesh(foot)
	_cloud_glow.position = foot + Vector3(0.0, BOLT_TALL * 0.42, 0.0)
	_cloud_glow.rotation.y = -side
	_cloud_glow.visible = true
	bolt.visible = true
	_strike_t = 0.0
	_next_strike = _rng.randf_range(STRIKE_EVERY.x, STRIKE_EVERY.y)


## A bolt from the clouds down behind the hills at `foot`, facing the fight's middle: thin, jagged, tapering to nothing,
## with branches that run off it to a side.
func _bolt_mesh(foot: Vector3) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var across: Vector3 = Vector3(foot.z, 0.0, -foot.x).normalized()
	var points: Array[Vector3] = [foot + Vector3(0.0, BOLT_TALL, 0.0)]
	var steps: int = 13
	var drift: float = 0.0
	for i: int in steps:
		drift += _rng.randf_range(-2.2, 2.2)
		points.append(foot + Vector3(0.0, BOLT_TALL * (1.0 - float(i + 1) / steps), 0.0) + across * drift)
	_bolt_strip(st, points, across, BOLT_WIDE)
	for from: int in [3, 6, 8]:
		var side: float = -1.0 if _rng.randf() < 0.5 else 1.0
		var branch: Array[Vector3] = [points[from]]
		for i: int in _rng.randi_range(3, 5):
			branch.append(branch.back() + across * side * (2.4 if i % 2 == 0 else 0.5) * _rng.randf_range(0.7, 1.3) - Vector3(0.0, _rng.randf_range(0.9, 2.2), 0.0))
		_bolt_strip(st, branch, across, BOLT_WIDE * 0.5)
	return st.commit()


## A strip along `points`, `wide` at its start and nothing at its end.
static func _bolt_strip(st: SurfaceTool, points: Array[Vector3], across: Vector3, wide: float) -> void:
	var last: int = points.size() - 1
	for i: int in last:
		var from: Vector3 = across * wide * (1.0 - float(i) / last)
		var to: Vector3 = across * wide * (1.0 - float(i + 1) / last)
		for p: Vector3 in [points[i] - from, points[i] + from, points[i + 1] - to, points[i] + from, points[i + 1] + to, points[i + 1] - to]:
			st.add_vertex(p)


func _process(delta: float) -> void:
	if bolt == null:
		return
	if _strike_t >= 0.0:
		_strike_t += delta
		# Two quick flashes, then dark.
		var k: float = _strike_t / FLASH_TIME
		var light: float = 0.0
		if k < 1.0:
			light = maxf(0.0, 1.0 - absf(k * 3.0 - 0.4)) + 0.6 * maxf(0.0, 1.0 - absf(k * 3.0 - 2.0))
		# On the ground it is gone sooner than in the sky: it washes out the titans' own shadows.
		flash.light_energy = light * light * FLASH_ENERGY
		flash.visible = k < 1.0
		bolt.visible = k < 0.7
		_cloud_glow.visible = k < 1.0
		(_cloud_glow.material_override as ShaderMaterial).set_shader_parameter(&"strength", light * 0.7)
		if k >= 1.0:
			_strike_t = -1.0
			flash.light_energy = 0.0
			flash.visible = false
	if _next_strike >= 0.0:
		_next_strike -= delta
		if _next_strike < 0.0:
			strike()
