class_name GrowthScene
extends Node3D
## A titan levelling up or evolving after a fight, in 3D on the fight's stage (BattleScreen plays one
## for each of Battle.growth_events): the camera comes close to it on our pad and the other titans
## step out of the picture.
## Level-up: gold light climbs it, two ribbons wind up round it over a flower of light on the ground, it
## does its happy move and "Lv N!" pops up at its shoulder as stars burst over it.
## Evolution: the place dims, light climbs the titan until it is a shape of pure light, the shape swells
## and beats from the old one to the new one faster and faster while light streams in, then it breaks
## open: a flash, a ring over the grass, stars, and the new titan's colours come up through the light.
## Never a card: the titans are their 3D models (TitanFigure; a stand-in only for one with no model yet).
## Like every fight picture, a function of time: pose(t) from 0 to length().

const LEVEL_TIME: float = 2.4
const EVOLVE_TIME: float = 6.4
## Parts of an evolution (seconds): the camera comes in, the glow and the swaps, the flash, the
## reveal and the hold.
const GLOW_FROM: float = 0.7
const FLASH_AT: float = 3.9
const REVEAL_TO: float = 5.0
## The light draws in for this long before the flash; the new titan stands still this long after it (s).
const DRAW_IN: float = 0.40
const SETTLED: float = 1.25
## The light has climbed all of it by here, and the shapes start to take turns.
const SHAPE_FROM: float = 1.75
## How dark the place goes round an evolution.
const DIM: float = 0.62
## Where the camera looks from, as an offset from the titan's feet, and how far its look aims up
## (a share of the titan's height): low, so the titan stands in the picture's upper part, clear of
## the box of lines at the bottom.
const CAMERA_FROM: Vector3 = Vector3(0.9, 1.3, 4.6)
const LOOK_UP: float = 0.18

## A veil over the whole picture (its corners are the screen's), darkest at the edges.
const DIM_SHADER: String = """
shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, shadows_disabled, fog_disabled, depth_draw_never, depth_test_disabled;
uniform float dim = 0.0;
void vertex() {
	POSITION = vec4(VERTEX.xy, 1.0, 1.0);
}
void fragment() {
	float r = length((SCREEN_UV - vec2(0.5, 0.42)) * vec2(1.5, 1.2));
	ALBEDO = mix(vec3(0.05, 0.06, 0.22), vec3(0.01, 0.01, 0.06), smoothstep(0.1, 0.9, r));
	ALPHA = dim * mix(0.72, 1.0, smoothstep(0.1, 0.8, r));
}
"""

var event: Dictionary
var evolving: bool = false
var gentle: bool = false
var old_figure: TitanFigure
var new_figure: TitanFigure
var title: String = ""
## What an evolution is told as until it is seen.
var before: String = ""
## What it is called now, after an evolution.
var new_name: String = ""
var _camera: Camera3D
var _camera_home: Transform3D
var _feet: Vector3
var _ring: MeshInstance3D
var _ring_paint: ShaderMaterial
var _dim: MeshInstance3D
var _dim_paint: ShaderMaterial
var _halo: MeshInstance3D
var _halo_paint: ShaderMaterial
## The rays that break out from behind it, and the flare that covers each change of shape.
var _rays: MeshInstance3D
var _rays_paint: ShaderMaterial
var _flare: MeshInstance3D
var _flare_paint: ShaderMaterial
var _label: Label3D
var _light: OmniLight3D
var _ribbons: Array[MeshInstance3D] = []
var _rising: CPUParticles3D
var _streams: CPUParticles3D
## What bursts out at the big moment.
var _bursts: Array[CPUParticles3D] = []
var _sparkled: bool = false
var _moved: bool = false


## A scene for `growth` ({fighter, from, to, from_level, level}) at `feet`, filmed by `camera`.
static func make(growth: Dictionary, titans: GameTitans, feet: Vector3, camera: Camera3D) -> GrowthScene:
	var scene := GrowthScene.new()
	scene.name = "GrowthScene"
	scene.event = growth
	scene._feet = feet
	scene._camera = camera
	scene._camera_home = camera.transform
	var from: GameTitans.Titan = titans.get_titan(str(growth["from"]))
	var to: GameTitans.Titan = titans.get_titan(str(growth["to"]))
	scene.evolving = from != null and to != null and from.id != to.id
	var fighter: Fighter = growth["fighter"]
	if fighter.species.dark:
		from = titans.dark_of(from.id) if from != null else null
		to = titans.dark_of(to.id) if to != null else null
	var who: String = fighter.nickname if not fighter.nickname.is_empty() else (from.name if from != null else fighter.title())
	if scene.evolving:
		scene.title = "%s evolved into %s!" % [who, to.name]
		scene.before = "%s is evolving!" % who
		scene.new_name = to.name
	else:
		scene.title = "%s grew to level %d!" % [who, int(growth["level"])]
	scene.old_figure = TitanFigure.make(from if from != null else fighter.species, BattleScreen.tall_of(from if from != null else fighter.species))
	scene.add_child(scene.old_figure)
	if scene.evolving:
		scene.new_figure = TitanFigure.make(to, BattleScreen.tall_of(to))
		scene.new_figure.visible = false
		scene.add_child(scene.new_figure)
	scene._build()
	return scene


## Where the camera stands, close to a titan `tall` metres high standing at `feet`.
static func close_up(feet: Vector3, tall: float) -> Transform3D:
	var near := Transform3D(Basis(), feet + CAMERA_FROM * (0.75 + tall * 0.17))
	return near.looking_at(feet + Vector3(0.0, tall * LOOK_UP, 0.0), Vector3.UP)


func length() -> float:
	return EVOLVE_TIME if evolving else LEVEL_TIME


func _build() -> void:
	for figure: TitanFigure in [old_figure, new_figure]:
		if figure == null:
			continue
		figure.position = _feet
		# Faces the camera, turned a little to show its side.
		figure.rotation.y = atan2(CAMERA_FROM.x, CAMERA_FROM.z) + 0.35
	var h: float = maxf(_height_of(old_figure), _height_of(new_figure) if new_figure != null else 0.0)
	if evolving:
		_build_dim(h)
	var flat := PlaneMesh.new()
	flat.size = Vector2.ONE * (3.0 + h)
	_ring_paint = FxKit.material("fx_ground", "gold", {"petals": 8.0, "patch": 1.0, "ring": 0.7, "width": 0.16, "additive": 0.6, "gain": 1.0, "fade": 0.0})
	_ring = FxKit.piece(flat, _ring_paint)
	_ring.name = "Ring"
	_ring.position = _feet + Vector3(0.0, 0.05, 0.0)
	add_child(_ring)
	for k: int in 2:
		var points := PackedVector3Array()
		var radii := PackedFloat32Array()
		for i: int in 49:
			var v: float = i / 48.0
			var a: float = PI * k + v * TAU * (2.0 if evolving else 1.5)
			var r: float = h * 0.62 * (1.0 - 0.45 * v) + 0.12
			points.append(_feet + Vector3(cos(a) * r, 0.05 + h * 1.2 * v, sin(a) * r))
			radii.append(0.010 + 0.034 * sin(PI * clampf(v * 0.9 + 0.08, 0.0, 1.0)))
		var ribbon: MeshInstance3D = FxKit.piece(FxKit.tube(points, radii), FxKit.material("fx_flow", "gold",
			{"taper": true, "head": 0.0, "additive": 0.45, "body": 1.0, "soft": 0.25, "gain": 1.3}))
		add_child(ribbon)
		_ribbons.append(ribbon)
	_light = OmniLight3D.new()
	_light.light_color = Color(1.0, 0.88, 0.6)
	_light.omni_range = 5.5
	_light.light_energy = 0.0
	_light.position = _feet + Vector3(0.3, h * 0.6, 1.0)
	add_child(_light)
	_rising = FxKit.puffs("gold", {"cell": "glint", "amount": 40 if evolving else 28, "life": 1.1, "size": 0.24, "ring": h * 0.60, "dir": Vector3.UP, "spread": 6.0,
		"speed": [0.8, 2.2], "once": false, "look": {"additive": 0.8, "gain": 1.4}})
	_rising.position = _feet
	add_child(_rising)
	_streams = FxKit.puffs("light", {"cell": "streak", "amount": 46, "life": 0.6, "size": 0.08, "long": 6.0, "along": true, "speed": [0.0, 0.0], "reach": h * 1.35, "sizes": "shrink",
		"once": false, "look": {"additive": 0.8, "gain": 1.2}})
	_streams.radial_accel_min = -16.0
	_streams.radial_accel_max = -9.0
	_streams.position = _feet + Vector3(0.0, h * 0.5, 0.0)
	add_child(_streams)
	var middle: Vector3 = _feet + Vector3(0.0, h * (0.5 if evolving else 0.85), 0.0)
	for o: Dictionary in [
		{"kind": "gold", "shape": "star", "amount": 18 if evolving else 9, "life": 1.5, "size": 0.26, "dir": Vector3.UP, "spread": 80.0, "speed": [2.0, 4.6 if evolving else 3.2], "damp": 1.6,
			"gravity": -2.4, "sizes": "hold", "look": {"gain": 0.6}},
		{"kind": "light", "cell": "glint", "amount": 60 if evolving else 24, "life": 1.6, "size": 0.32, "reach": h * 0.35, "spread": 180.0, "speed": [0.6, 4.2 if evolving else 2.0], "damp": 2.2,
			"burst": 0.85, "look": {"additive": 0.8, "gain": 1.5}},
		{"kind": "light", "cell": "streak", "amount": 26 if evolving else 1, "life": 0.5, "size": 0.12, "long": 6.0, "along": true, "speed": [5.0, 9.0], "damp": 5.0, "sizes": "shrink",
			"look": {"additive": 0.7, "gain": 1.4}},
	]:
		var bits: CPUParticles3D = FxKit.puffs(o["kind"], o)
		bits.position = middle
		add_child(bits)
		_bursts.append(bits)
	_label = Label3D.new()
	_label.name = "Words"
	# Beside a grown titan its new name; the big word over its head is the fight's.
	_label.text = "%s!" % new_name if evolving else "Lv %d!" % int(event["level"])
	_label.font = GameTheme.font()
	_label.font_size = 140
	_label.outline_size = 30
	_label.outline_modulate = GameTheme.NIGHT
	_label.modulate = GameTheme.SUN
	_label.pixel_size = 0.0028
	_label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	_label.no_depth_test = true
	_label.render_priority = 10
	_label.outline_render_priority = 9
	_label.visible = false
	add_child(_label)


## The place dims round an evolution: a dark, starry-blue veil over all but the titan's own light, and a
## soft halo behind it.
func _build_dim(h: float) -> void:
	_dim_paint = ShaderMaterial.new()
	_dim_paint.shader = Shader.new()
	_dim_paint.shader.code = DIM_SHADER
	_dim_paint.render_priority = -10
	var quad := QuadMesh.new()
	quad.size = Vector2(2.0, 2.0)
	_dim = FxKit.piece(quad, _dim_paint)
	_dim.name = "Dim"
	_dim.extra_cull_margin = 1000.0
	_dim.position = _feet
	add_child(_dim)
	_halo = FxKit.card("gold", "disc", 1.0, {"additive": 1.0, "gain": 0.3, "cool": 0.35, "fade": 0.0, "ground_soft": 1.5})
	_halo.name = "Halo"
	_halo_paint = _halo.material_override
	_halo_paint.render_priority = -5
	_halo.position = _feet + Vector3(0.0, h * 0.5, -0.9)
	add_child(_halo)
	quad = QuadMesh.new()
	_rays = FxKit.piece(quad, FxKit.material("fx_rays", "gold", {"additive": 0.75, "gain": 0.8, "fade": 0.0}))
	_rays.name = "Rays"
	_rays_paint = _rays.material_override
	_rays_paint.render_priority = -4
	_rays.position = _feet + Vector3(0.0, h * 0.55, -0.7)
	add_child(_rays)
	_flare = FxKit.card("gold", "disc", 1.0, {"additive": 1.0, "gain": 0.5, "cool": 0.2, "fade": 0.0, "ground_soft": 0.6})
	_flare.name = "Flare"
	_flare_paint = _flare.material_override
	_flare.position = _feet + Vector3(0.0, h * 0.5, 0.9)
	add_child(_flare)


func _height_of(figure: TitanFigure) -> float:
	return figure.height if figure != null else 1.7


func pose(t: float) -> void:
	var end: float = length()
	# The camera: in over the first 0.6 s, out over the last 0.5 s.
	var near: Transform3D = close_up(_feet, maxf(_height_of(old_figure), _height_of(new_figure) if new_figure != null else 0.0))
	var w: float = smoothstep(0.0, 0.6, t) * (1.0 - smoothstep(end - 0.5, end, t))
	if evolving:
		# A slow push in and round as the light grows, a kick back as it breaks open, then a calm look.
		var push: float = smoothstep(GLOW_FROM, FLASH_AT, t) * (1.0 - smoothstep(FLASH_AT, FLASH_AT + 0.22, t))
		var turn: float = deg_to_rad(9.0) * push - deg_to_rad(5.0) * smoothstep(FLASH_AT, end - 0.5, t)
		# Further off than for a level-up: the grown titan stands whole under the big word over it.
		var middle: Vector3 = _feet + Vector3(0.0, _height_of(new_figure) * 0.30, 0.0)
		near.origin = middle + (near.origin - middle).rotated(Vector3.UP, turn) * (1.24 - 0.10 * push)
		near = near.looking_at(middle, Vector3.UP)
		var rumble: float = 0.012 * push * push + 0.07 * exp(-maxf(t - FLASH_AT, 0.0) * 6.0) * float(t >= FLASH_AT)
		if gentle:
			rumble *= FightCamera.GENTLE_SHAKE
		near.origin += near.basis * Vector3(sin(t * 57.0), cos(t * 43.0), 0.0) * rumble
	_camera.transform = _camera_home.interpolate_with(near, w)
	for m: ShaderMaterial in [_ring_paint, _ribbons[0].material_override, _ribbons[1].material_override]:
		m.set_shader_parameter(&"clock", t)
	if evolving:
		_evolve_pose(t)
	else:
		_level_pose(t)


## The light on a figure: how strong, how far it has climbed, how its outline glows.
func _shine(figure: TitanFigure, t: float, colour: Color, level: float, climb: float, rim: float) -> void:
	var m: ShaderMaterial = FxKit.shine(figure)
	if m == null:
		return
	m.set_shader_parameter(&"colour", colour)
	m.set_shader_parameter(&"heart", colour.lerp(Color.WHITE, 0.88))
	m.set_shader_parameter(&"foot", _feet.y)
	m.set_shader_parameter(&"middle", Vector2(_feet.x, _feet.z))
	m.set_shader_parameter(&"tall", figure.height)
	m.set_shader_parameter(&"clock", t)
	m.set_shader_parameter(&"level", level)
	m.set_shader_parameter(&"climb", climb)
	m.set_shader_parameter(&"rim", rim)


func _burst() -> void:
	if _sparkled:
		return
	_sparkled = true
	for bits: CPUParticles3D in _bursts:
		bits.restart()
		bits.emitting = true


func _level_pose(t: float) -> void:
	var h: float = _height_of(old_figure)
	var u: float = clampf((t - 0.45) / 1.0, 0.0, 1.0)
	_ring_paint.set_shader_parameter(&"radius", lerpf(0.35, 0.9, 1.0 - pow(1.0 - u, 3.0)))
	_ring_paint.set_shader_parameter(&"fade", smoothstep(0.4, 0.6, t) * (1.0 - smoothstep(1.7, 2.2, t)))
	for ribbon: MeshInstance3D in _ribbons:
		(ribbon.material_override as ShaderMaterial).set_shader_parameter(&"head", u * 1.05)
		(ribbon.material_override as ShaderMaterial).set_shader_parameter(&"tail", clampf((t - 1.05) / 0.7, 0.0, 1.1))
	_rising.emitting = t > 0.4 and t < 1.5
	_shine(old_figure, t, Color(1.0, 0.84, 0.36), 0.55 * smoothstep(0.45, 0.6, t) * (1.0 - smoothstep(1.2, 1.7, t)), lerpf(-0.1, 1.3, u), sin(clampf((t - 0.45) / 1.6, 0.0, 1.0) * PI))
	_light.light_energy = 3.2 * sin(clampf((t - 0.45) / 1.5, 0.0, 1.0) * PI)
	if t >= 0.6 and not _moved:
		_moved = true
		old_figure.act("attack")
	if t >= 1.2:
		_burst()
	_words(t, 1.2, h)


func _evolve_pose(t: float) -> void:
	var h0: float = _height_of(old_figure)
	var h1: float = _height_of(new_figure)
	var gather: float = smoothstep(GLOW_FROM, SHAPE_FROM, t)
	var held: bool = t < FLASH_AT
	var after: float = clampf((t - FLASH_AT) / (REVEAL_TO - FLASH_AT), 0.0, 1.0)
	# Dark until it breaks open, then the day is back quickly: the ending is the brightest of it.
	_dim_paint.set_shader_parameter(&"dim", DIM * gather * (1.0 - smoothstep(0.0, 0.35, after)))
	# The shapes take turns inside the light, faster and faster, each beat a little swell; the light
	# grows from the old one's size to the new one's all the while.
	var showing_new: bool = not held
	var swell: float = 0.0
	var change: float = 0.0
	var grown: float = smoothstep(SHAPE_FROM, FLASH_AT, t)
	if t >= SHAPE_FROM and held:
		var p: float = (t - SHAPE_FROM) / (FLASH_AT - SHAPE_FROM)
		# Four turns, the last ones under four a second (kind to the eyes); a flare covers each change
		# and the shape stretches through it.
		var phase: float = 2.0 * (p + p * p * p)
		showing_new = int(phase) % 2 == 1
		swell = 0.07 * sin(fposmod(phase, 1.0) * PI)
		var from_change: float = absf(phase - roundf(phase)) / (2.0 * (1.0 + 3.0 * p * p)) * (FLASH_AT - SHAPE_FROM)
		change = (1.0 - smoothstep(0.0, 0.11, from_change)) * float(roundf(phase) >= 1.0)
	elif not held:
		change = 1.0 - smoothstep(0.0, 0.10, after)
	var stretch := Vector3(1.0 - 0.08 * change, 1.0 + 0.12 * change, 1.0 - 0.08 * change)
	old_figure.visible = not showing_new
	new_figure.visible = showing_new
	var tall_now: float = lerpf(h0, h1, grown) * (1.0 + swell)
	# The light draws itself together just before it breaks open, and what comes out shoots up too tall, sinks back a
	# little too low and stands: a soft titan more, one of stone hardly at all, but every one comes out a touch too big.
	var drawn_in: float = smoothstep(FLASH_AT - DRAW_IN, FLASH_AT - 0.04, t) * (1.0 - smoothstep(FLASH_AT, FLASH_AT + 0.07, t))
	var shot_up: float = TitanBounce.overshoot((t - FLASH_AT) / SETTLED)
	stretch *= TitanBounce.size(0.18 * drawn_in - lerpf(0.06, 0.26, clampf(new_figure.bounce, 0.0, 1.0)) * shot_up)
	var pop: float = 1.0 + 0.07 * (1.0 - after) * exp(-after * 4.0) * cos(after * 12.0) if not held else 1.0
	FightFx.grow(old_figure, stretch * tall_now / h0)
	FightFx.grow(new_figure, stretch * (tall_now / h1 if held else pop))
	# Before all of the body, its nose too, wherever the camera is.
	var heart_at: Vector3 = _feet + Vector3(0.0, tall_now * 0.5, 0.0)
	_flare.position = heart_at + (_camera.position - heart_at).normalized() * maxf(h0, h1) * 1.15
	_flare.scale = Vector3.ONE * tall_now * (1.15 + 0.4 * change)
	_flare_paint.set_shader_parameter(&"fade", (0.14 if gentle else 0.62) * change)
	_rays.scale = Vector3.ONE * h1 * lerpf(1.6, 4.8, 1.0 - pow(1.0 - minf(after * 1.6, 1.0), 3.0))
	_rays_paint.set_shader_parameter(&"own_turn", 0.35 * after)
	_rays_paint.set_shader_parameter(&"fade", 0.0 if held else minf(after * 14.0, 1.0) * (1.0 - smoothstep(0.25, 0.75, after)))
	var warm := Color(1.0, 0.80, 0.32)
	if held:
		var figure: TitanFigure = new_figure if showing_new else old_figure
		_shine(figure, t, warm, smoothstep(GLOW_FROM, GLOW_FROM + 0.1, t), lerpf(-0.15, 1.35, gather), smoothstep(0.3, GLOW_FROM, t))
	elif after < 1.0:
		_shine(new_figure, t, warm, 1.0, lerpf(1.35, -0.4, smoothstep(0.02, 0.75, after)), 1.0 - after)
	else:
		FxKit.unshine(new_figure)
	_halo.scale = Vector3.ONE * (tall_now * (1.9 + 0.25 * sin(t * 7.0)) if held else lerpf(h1 * 5.0, h1 * 2.2, minf(after * 2.0, 1.0)))
	_halo_paint.set_shader_parameter(&"fade", 0.34 * gather if held else 0.75 * pow(1.0 - after, 1.5))
	_light.light_energy = 4.5 * gather * (1.0 + 0.2 * sin(t * 9.0)) if held else 5.0 * smoothstep(0.0, 0.12, after) * pow(1.0 - after, 2.0) + 4.5 * pow(1.0 - minf(after * 5.0, 1.0), 2.0)
	_rising.emitting = t > GLOW_FROM and t < FLASH_AT
	_streams.emitting = t > SHAPE_FROM - 0.4 and t < FLASH_AT - 0.35
	var spin: float = clampf((t - GLOW_FROM) / 1.3, 0.0, 1.05)
	for ribbon: MeshInstance3D in _ribbons:
		ribbon.position = Vector3.ZERO
		(ribbon.material_override as ShaderMaterial).set_shader_parameter(&"head", spin)
		(ribbon.material_override as ShaderMaterial).set_shader_parameter(&"tail", clampf(after / 0.55, 0.0, 1.1))
		# They wind round it to the end, then burst open.
		ribbon.scale = Vector3(1.0, 1.0, 1.0) if held else Vector3(1.0 + 1.6 * after, 1.0 + 0.4 * after, 1.0 + 1.6 * after)
	# The flower of light opens under it, then races away as a ring when it breaks open.
	if held:
		_ring_paint.set_shader_parameter(&"radius", lerpf(0.30, 0.72, gather) + 0.03 * sin(t * 9.0))
		_ring_paint.set_shader_parameter(&"fade", gather)
	else:
		_ring.scale = Vector3.ONE * lerpf(1.0, 1.7, 1.0 - pow(1.0 - after, 3.0))
		_ring_paint.set_shader_parameter(&"radius", lerpf(0.72, 0.97, 1.0 - pow(1.0 - after, 3.0)))
		_ring_paint.set_shader_parameter(&"fade", pow(1.0 - after, 1.5))
	if t >= FLASH_AT + 0.35 and not _moved:
		_moved = true
		new_figure.act("attack")
	if t >= FLASH_AT:
		_burst()
	_words(t, FLASH_AT + 0.3, h1)


## The words beside it: pop in at `from`, stay, fade at the end.
func _words(t: float, from: float, h: float) -> void:
	_label.visible = t >= from and t < length() - 0.2
	var u: float = clampf((t - from) / 0.25, 0.0, 1.0)
	# At its shoulder, clear of the big word over its head and of the plates.
	var high := Vector3(0.0, h * (0.50 if evolving else 0.62), 0.0)
	var pop: float = lerpf(1.7, 1.0, 1.0 - pow(1.0 - u, 3.0)) + 0.06 * sin(u * PI)
	var fit: Vector2 = fit_words(high, 0.75 + h * (0.62 if evolving else 0.42), pop, get_viewport().get_visible_rect().size.aspect() if is_inside_tree() else 1.78)
	_label.scale = Vector3.ONE * fit.y
	_label.position = _feet + _camera.basis.x * fit.x + high
	_label.modulate.a = 1.0 - smoothstep(length() - 0.6, length() - 0.2, t)
	_label.outline_modulate.a = _label.modulate.a


## How far beside the titan (x) and how large (y) the words stand, wanted at `beside` and `large`, so
## that the longest name ends inside a picture of this `aspect`: it comes nearer first, then shrinks.
func fit_words(high: Vector3, beside: float, large: float, aspect: float) -> Vector2:
	var half: float = _label.font.get_string_size(_label.text, HORIZONTAL_ALIGNMENT_LEFT, -1, _label.font_size).x * 0.5 + _label.outline_size * 0.5
	half *= _label.pixel_size
	var seen: Vector3 = _camera.transform.affine_inverse() * (_feet + high)
	var edge: float = tan(deg_to_rad(_camera.fov) / 2.0) * -seen.z * aspect * 0.97 - seen.x
	var size_now: float = minf(large, maxf(edge - beside * 0.6, 0.1) / half)
	return Vector2(minf(beside, edge - half * size_now), size_now)


## Puts the camera back where it was.
func end() -> void:
	for figure: TitanFigure in [old_figure, new_figure]:
		FxKit.unshine(figure)
	_camera.transform = _camera_home
