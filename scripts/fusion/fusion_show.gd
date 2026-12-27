class_name FusionShow
extends Node3D
## What happens when two titans are mixed (FusionLab's room, played by scripts/fusion/fusion.gd). The lever goes down, light in
## each one's own colour rises in its pod, streams of it wind to the plate and become one ball there, faster and faster, until it
## breaks open and the new titan stands in it. The two in the pods are fine the whole time: they cheer it on, and once more when
## it is there.
## Like every fight picture a function of time: pose(t) from 0 to LENGTH (particles and moves apart).

signal popped  ## The ball broke open: time for its name.

const LENGTH: float = 8.6
const LEVER: float = 0.45
## The light rises in the pods, then leaves them.
const FILL: Vector2 = Vector2(0.75, 2.2)
const STREAM: Vector2 = Vector2(1.9, 3.3)
const DRAIN: Vector2 = Vector2(3.3, 4.6)
const POP: float = 4.8
const REVEALED: float = 6.1
const CHEER: float = 6.3
## The camera, [when, where it stands, what it looks at]: with the lever, close to the ball, back a little for the new one, and
## out again for all three.
const SHOTS: Array[Array] = [
	[0.0, FusionLab.EYE, FusionLab.LOOK],
	[0.9, Vector3(0.0, 2.25, 8.9), Vector3(0.0, 1.35, 0.0)],
	[2.6, Vector3(-0.7, 2.05, 8.0), Vector3(0.0, 1.45, -0.2)],
	[4.7, Vector3(0.55, 1.75, 5.5), Vector3(0.0, 1.50, -0.5)],
	[5.05, Vector3(0.6, 1.85, 6.5), Vector3(0.0, 1.45, -0.5)],
	[6.3, Vector3(0.95, 1.65, 5.9), Vector3(0.0, 1.32, -0.5)],
	[7.8, Vector3(0.0, 2.3, 9.0), Vector3(0.0, 1.30, 0.0)],
	[8.6, FusionLab.EYE, FusionLab.LOOK],
]
const BALL_AT: Vector3 = Vector3(0.0, 1.50, -0.35)
const BALL: float = 0.82
## When the ball's heart is heard.
const BEATS: Array[float] = [3.0, 3.5, 3.9, 4.25, 4.55]
const STRANDS: int = 3

var lab: FusionLab
var mix_species: GameTitans.Titan
var born: TitanFigure
var time: float = 0.0
var _done: Dictionary[String, bool] = {}
var _strands: Array[Array] = [[], []]
var _ball: MeshInstance3D
var _ball_paint: ShaderMaterial
var _flare: MeshInstance3D
var _halo: MeshInstance3D
var _rays: MeshInstance3D
var _wave: MeshInstance3D
var _rising: Array[CPUParticles3D] = [null, null]
var _sucked: Array[CPUParticles3D] = [null, null]
var _bursts: Array[CPUParticles3D] = []
var _arcs: Array[MeshInstance3D] = []
var _arc_step: int = -1


static func make(of_lab: FusionLab, mix: GameTitans.Titan) -> FusionShow:
	var show := FusionShow.new()
	show.name = "Show"
	show.lab = of_lab
	show.mix_species = mix
	return show


func _ready() -> void:
	lab.busy = true
	_build_streams()
	_build_ball()
	_build_bursts()
	for k: int in 2:
		var arc: MeshInstance3D = FxKit.piece(null, FxKit.material("fx_flow", "storm", {"taper": true, "additive": 0.8, "body": 1.0, "soft": 0.2, "gain": 1.5}))
		arc.name = "Arc%d" % k
		arc.visible = false
		add_child(arc)
		_arcs.append(arc)


func _build_streams() -> void:
	for side: int in 2:
		var s: float = -1.0 if side == FusionLab.LEFT else 1.0
		for k: int in STRANDS:
			var points := PackedVector3Array()
			var radii := PackedFloat32Array()
			for i: int in 57:
				var v: float = i / 56.0
				# Out of the glass, over the pipes in a bow, and round into the ball.
				var a: Vector3 = FusionLab.SPOTS[side] + Vector3(0.0, 1.05, 0.0)
				var along: Vector3 = a.bezier_interpolate(a + Vector3(-s * 0.9, 1.5, 0.9), BALL_AT + Vector3(s * 1.7, 0.9, 0.9), BALL_AT, v)
				var turn: float = TAU * (k / float(STRANDS) + v * 1.6)
				var wide: float = 0.34 * sin(PI * clampf(v * 1.02, 0.0, 1.0)) + 0.03
				points.append(along + Vector3(0.0, cos(turn), sin(turn)) * wide)
				radii.append(0.030 + 0.075 * sin(PI * clampf(v * 0.86 + 0.10, 0.0, 1.0)))
			var strand: MeshInstance3D = FxKit.piece(FxKit.tube(points, radii), FxKit.material("fx_flow", lab.kinds[side],
				{"taper": true, "head": 0.0, "additive": 0.45, "body": 1.0, "soft": 0.25, "gain": 1.2, "flow": Vector2(0.0, 3.0)}))
			strand.name = "Strand%d%d" % [side, k]
			add_child(strand)
			_strands[side].append(strand)
		var up: CPUParticles3D = FxKit.puffs(lab.kinds[side], {"cell": "glint", "amount": 34, "life": 1.0, "size": 0.26, "ring": 0.8, "dir": Vector3.UP, "spread": 5.0,
			"speed": [1.2, 2.4], "once": false, "look": {"additive": 0.8, "gain": 1.3}})
		up.position = FusionLab.SPOTS[side] + Vector3(0.0, 0.1, 0.0)
		add_child(up)
		_rising[side] = up
		var into: CPUParticles3D = FxKit.puffs(lab.kinds[side], {"cell": "streak", "amount": 26, "life": 0.55, "size": 0.09, "long": 5.0, "along": true, "speed": [0.0, 0.0], "reach": 2.0,
			"sizes": "shrink", "once": false, "look": {"additive": 0.8, "gain": 1.2}})
		into.radial_accel_min = -18.0
		into.radial_accel_max = -10.0
		into.position = BALL_AT
		add_child(into)
		_sucked[side] = into


func _build_ball() -> void:
	var round := SphereMesh.new()
	round.radius = 0.5
	round.height = 1.0
	round.radial_segments = 48
	round.rings = 24
	_ball_paint = ShaderMaterial.new()
	_ball_paint.shader = load("res://assets/fusion/lab_ball.gdshader") as Shader
	_ball_paint.set_shader_parameter(&"noise", FxKit.picture("fx_noise"))
	_ball_paint.set_shader_parameter(&"left", lab.colour_of(FusionLab.LEFT))
	_ball_paint.set_shader_parameter(&"right", lab.colour_of(FusionLab.RIGHT))
	_ball_paint.render_priority = 4
	_ball = FxKit.piece(round, _ball_paint)
	_ball.name = "Ball"
	_ball.position = BALL_AT
	_ball.visible = false
	add_child(_ball)
	_halo = FxKit.card("light", "disc", 1.0, {"additive": 1.0, "gain": 0.35, "cool": 0.3, "fade": 0.0, "ground_soft": 0.8})
	_halo.name = "Halo"
	_halo.position = BALL_AT + Vector3(0.0, 0.0, -0.8)
	add_child(_halo)
	_rays = FxKit.piece(QuadMesh.new(), FxKit.material("fx_rays", "gold", {"additive": 0.75, "gain": 0.8, "fade": 0.0}))
	_rays.name = "Rays"
	_rays.position = BALL_AT + Vector3(0.0, 0.0, -0.6)
	add_child(_rays)
	_flare = FxKit.card("light", "disc", 1.0, {"additive": 1.0, "gain": 0.6, "cool": 0.2, "fade": 0.0, "ground_soft": 0.4})
	_flare.name = "Flare"
	(_flare.material_override as ShaderMaterial).render_priority = 6
	_flare.position = BALL_AT + Vector3(0.0, 0.0, 1.3)
	add_child(_flare)
	var flat := PlaneMesh.new()
	flat.size = Vector2.ONE * 7.0
	_wave = FxKit.piece(flat, FxKit.material("fx_ground", "gold", {"petals": 8.0, "patch": 0.6, "ring": 0.8, "width": 0.14, "additive": 0.6, "gain": 1.0, "fade": 0.0}))
	_wave.name = "Wave"
	_wave.position = Vector3(0.0, 0.34, -0.5)
	add_child(_wave)


func _build_bursts() -> void:
	var left: String = lab.kinds[FusionLab.LEFT]
	var right: String = lab.kinds[FusionLab.RIGHT]
	for o: Dictionary in [
		{"kind": "gold", "shape": "star", "amount": 18, "life": 1.6, "size": 0.26, "dir": Vector3.UP, "spread": 80.0, "speed": [2.2, 4.8], "damp": 1.6, "gravity": -2.6, "sizes": "hold", "look": {"gain": 0.6}},
		{"kind": left, "cell": "glint", "amount": 34, "life": 1.5, "size": 0.36, "reach": 0.5, "spread": 180.0, "speed": [1.0, 5.0], "damp": 2.4, "burst": 0.9, "look": {"additive": 0.8, "gain": 1.4}},
		{"kind": right, "cell": "glint", "amount": 34, "life": 1.5, "size": 0.36, "reach": 0.5, "spread": 180.0, "speed": [1.0, 5.0], "damp": 2.4, "burst": 0.9, "look": {"additive": 0.8, "gain": 1.4}},
		{"kind": "light", "cell": "streak", "amount": 28, "life": 0.5, "size": 0.12, "long": 6.0, "along": true, "speed": [5.0, 9.5], "damp": 5.0, "sizes": "shrink", "look": {"additive": 0.7, "gain": 1.4}},
		{"kind": "mist", "cell": "puff", "amount": 16, "life": 1.3, "size": 0.9, "ring": 1.1, "dir": Vector3.UP, "spread": 70.0, "speed": [0.6, 1.8], "damp": 1.6, "sizes": "grow", "look": {"additive": 0.1, "gain": 0.9, "melt": 1.0}},
	]:
		var bits: CPUParticles3D = FxKit.puffs(str(o["kind"]), o)
		bits.name = "Burst%d" % _bursts.size()
		bits.position = BALL_AT if o.get("cell", "") != "puff" else Vector3(0.0, 0.45, -0.5)
		add_child(bits)
		_bursts.append(bits)


func _process(delta: float) -> void:
	if time < LENGTH:
		time = minf(time + delta, LENGTH)
		pose(time)


func over() -> bool:
	return time >= LENGTH


## Straight to the end: the new titan is there and the light is gone.
func skip() -> void:
	if time < POP:
		_once("pop")
	time = LENGTH
	pose(time)
	for bits: CPUParticles3D in _rising + _sucked:
		bits.emitting = false


## True the first time it is asked for `what`.
func _once(what: String) -> bool:
	if _done.has(what):
		return false
	_done[what] = true
	return true


func _paint(node: MeshInstance3D, what: StringName, value: Variant) -> void:
	(node.material_override as ShaderMaterial).set_shader_parameter(what, value)


func pose(t: float) -> void:
	time = t
	var held: bool = t < POP
	var after: float = clampf((t - POP) / (REVEALED - POP), 0.0, 1.0)
	var rise: float = smoothstep(FILL.x, FILL.y, t)
	var drain: float = smoothstep(DRAIN.x, DRAIN.y, t)
	var power: float = rise * (1.0 if held else 1.0 - after)
	_pose_camera(t)
	lab.dim(lerpf(1.0, 0.34, smoothstep(0.5, 2.4, t)) if held else lerpf(0.5, 1.0, smoothstep(0.0, 0.7, after)))
	if lab.lever != null:
		lab.lever.rotation.x = lerpf(-0.5, 0.62, smoothstep(LEVER - 0.18, LEVER, t)) if t < 7.0 else lerpf(0.62, -0.5, smoothstep(7.0, 7.6, t))
	if t >= LEVER and _once("lever"):
		_sound("ball_shut", 0.8)
	if t >= FILL.x and _once("power"):
		_sound("power_move", 0.9)
	for i: int in BEATS.size():
		if held and t >= BEATS[i] and _once("beat%d" % i):
			_sound("heartbeat", 1.0 + 0.12 * i)
	_pose_pods(t, rise, drain, power)
	_pose_streams(t)
	_pose_ball(t, held, after)
	_pose_arcs(t, held and t > 2.0)
	if held:
		lab.fade_shape(FusionLab.CORE, 1.0 - smoothstep(0.6, 1.5, t))
	elif _once("pop") or born == null:
		_arrive()
	if born != null:
		_pose_born(t, after)


func _pose_camera(t: float) -> void:
	var last: int = 0
	while last < SHOTS.size() - 2 and t > float(SHOTS[last + 1][0]):
		last += 1
	var a: Array = SHOTS[last]
	var b: Array = SHOTS[last + 1]
	var u: float = clampf((t - float(a[0])) / (float(b[0]) - float(a[0])), 0.0, 1.0)
	u = u * u * (3.0 - 2.0 * u)
	var eye: Vector3 = (a[1] as Vector3).lerp(b[1], u)
	var look: Vector3 = (a[2] as Vector3).lerp(b[2], u)
	# A growing rumble, and a thump when it breaks open.
	var shake: float = 0.012 * smoothstep(2.4, POP, t) * float(t < POP) + 0.06 * exp(-maxf(t - POP, 0.0) * 6.0) * float(t >= POP)
	eye += Vector3(sin(t * 57.0), cos(t * 43.0), 0.0) * shake
	lab.camera.transform = Transform3D(Basis(), eye).looking_at(look, Vector3.UP)


func _pose_pods(t: float, rise: float, drain: float, power: float) -> void:
	for side: int in 2:
		var colour: Color = lab.colour_of(side)
		lab.fill(side, rise * (1.0 - drain) * 1.02)
		lab.glow(side, colour.lerp(Color.WHITE, 0.15), 1.0 + 2.2 * rise * (1.0 - drain) + 0.4 * sin(t * 9.0 + side) * power)
		_rising[side].emitting = t > FILL.x and t < DRAIN.y - 0.8
		var figure: TitanFigure = lab.figures[side]
		if figure == null:
			continue
		if t >= 0.75 and _once("ready%d" % side):
			figure.act("attack")
		if t >= CHEER + 0.18 * side and _once("cheer%d" % side):
			figure.act("attack")
		if t < DRAIN.y + 0.1:
			_shine(figure, t, colour, 0.42 * smoothstep(FILL.x, FILL.x + 0.2, t) * (1.0 - drain), lerpf(-0.1, 1.3, rise), sin(clampf((t - FILL.x) / (DRAIN.y - FILL.x), 0.0, 1.0) * PI))
		else:
			FxKit.unshine(figure)
	lab.glow(FusionLab.CORE, FusionLab.IDLE.lerp(Color.WHITE, 0.3 + 0.5 * power), 0.9 + 3.0 * power)
	lab.whirl.set_shader_parameter(&"strength", 0.32 + 1.1 * power)


func _pose_streams(t: float) -> void:
	for side: int in 2:
		for k: int in STRANDS:
			var strand: MeshInstance3D = _strands[side][k]
			var late: float = 0.12 * k
			var head: float = clampf((t - STREAM.x - late) / (STREAM.y - STREAM.x), 0.0, 1.0)
			var tail: float = clampf((t - DRAIN.x - 0.4 - late) / 0.95, 0.0, 1.0)
			strand.visible = head > 0.0 and tail < 1.0
			_paint(strand, &"head", head * 1.05)
			_paint(strand, &"tail", tail * 1.1)
			_paint(strand, &"clock", t)
		_sucked[side].emitting = t > STREAM.y - 0.2 and t < POP - 0.35


func _pose_ball(t: float, held: bool, after: float) -> void:
	var grown: float = clampf((t - STREAM.y + 0.35) / (POP - STREAM.y + 0.35), 0.0, 1.0)
	var beat: float = 0.05 * sin(t * (9.0 + 9.0 * grown)) * grown
	# It draws together for a moment, then breaks open.
	var squeeze: float = smoothstep(POP - 0.32, POP - 0.06, t)
	_ball.visible = held and grown > 0.0
	_ball.scale = Vector3.ONE * maxf(BALL * 2.0 * (1.0 - pow(1.0 - grown, 2.2)) * (1.0 + beat) * (1.0 - 0.45 * squeeze), 0.001)
	_ball_paint.set_shader_parameter(&"mixed", clampf(grown * 1.05 - 0.05, 0.0, 1.0))
	_ball_paint.set_shader_parameter(&"clock", t * 1.4)
	_halo.scale = Vector3.ONE * (BALL * 5.0 * grown if held else lerpf(9.0, 5.0, after))
	_paint(_halo, &"fade", 0.55 * grown if held else 0.8 * pow(1.0 - after, 1.5))
	var flash: float = smoothstep(POP - 0.10, POP, t) * (1.0 - smoothstep(POP + 0.05, POP + 0.42, t))
	_flare.scale = Vector3.ONE * lerpf(2.4, 5.4, smoothstep(POP - 0.1, POP + 0.3, t))
	_paint(_flare, &"fade", 0.9 * flash)
	_rays.scale = Vector3.ONE * lerpf(3.0, 8.4, 1.0 - pow(1.0 - minf(after * 1.6, 1.0), 3.0))
	_paint(_rays, &"own_turn", 0.4 * after)
	_paint(_rays, &"fade", 0.0 if held else minf(after * 14.0, 1.0) * (1.0 - smoothstep(0.3, 0.85, after)))
	_paint(_wave, &"clock", t)
	_paint(_wave, &"radius", 0.30 + 0.04 * sin(t * 9.0) if held else lerpf(0.3, 0.97, 1.0 - pow(1.0 - after, 3.0)))
	_paint(_wave, &"fade", grown * 0.9 if held else pow(1.0 - after, 1.4))


## Sparks from the two coils to the great ring: a new crooked line ten times a second.
func _pose_arcs(t: float, on: bool) -> void:
	var step: int = floori(t * 10.0)
	for k: int in 2:
		var s: float = -1.0 if k == 0 else 1.0
		_arcs[k].visible = on and (step + k * 2) % 5 < 3
		if not _arcs[k].visible or step == _arc_step:
			continue
		var from := Vector3(s * 2.55, 2.62, -2.75)
		var to: Vector3 = FusionLab.RING_AT + Vector3(s * 1.32, 1.02, 0.1)
		var points := PackedVector3Array()
		var radii := PackedFloat32Array()
		for i: int in 9:
			var v: float = i / 8.0
			var off := Vector3(0.0, sin(step * 12.9 + i * 78.2 + k), cos(step * 37.7 + i * 11.3 + k)) * 0.17 * float(i > 0 and i < 8)
			points.append(from.lerp(to, v) + off + Vector3(0.0, 0.22 * sin(PI * v), 0.0))
			radii.append(0.030)
		_arcs[k].mesh = FxKit.tube(points, radii, 5)
	_arc_step = step


func _shine(figure: TitanFigure, t: float, colour: Color, level: float, climb: float, rim: float) -> void:
	var m: ShaderMaterial = FxKit.shine(figure)
	if m == null:
		return
	m.set_shader_parameter(&"colour", colour)
	m.set_shader_parameter(&"heart", colour.lerp(Color.WHITE, 0.85))
	m.set_shader_parameter(&"foot", figure.position.y)
	m.set_shader_parameter(&"middle", Vector2(figure.position.x, figure.position.z))
	m.set_shader_parameter(&"tall", figure.height)
	m.set_shader_parameter(&"clock", t)
	m.set_shader_parameter(&"level", level)
	m.set_shader_parameter(&"climb", climb)
	m.set_shader_parameter(&"rim", rim)


## The new titan stands on the plate.
func _arrive() -> void:
	if born != null:
		return
	born = lab.stand(FusionLab.CORE, mix_species, false)
	for bits: CPUParticles3D in _bursts:
		bits.restart()
		bits.emitting = true
	_sound("ball_open", 0.9)
	if is_inside_tree():
		GameAudio.of(self).jingle("evolve")
	popped.emit()


func _pose_born(t: float, after: float) -> void:
	var pop: float = 1.0 + 0.16 * exp(-after * 4.5) * cos(after * 13.0)
	var arrive: float = smoothstep(0.0, 0.10, after)
	FightFx.grow(born, Vector3(1.0, 1.0, 1.0) * lerpf(0.55, pop, arrive))
	if after < 1.0:
		_shine(born, t, Color(1.0, 0.86, 0.45), 1.0, lerpf(1.35, -0.4, smoothstep(0.04, 0.8, after)), 1.0 - after)
	else:
		FxKit.unshine(born)
	if t >= POP + 0.75 and _once("hello"):
		born.act("attack")
		if is_inside_tree():
			GameAudio.of(self).cry(mix_species.id)


func _sound(what: String, pitch: float) -> void:
	if is_inside_tree():
		GameAudio.of(self).sfx(what, pitch)


## The lab as it was, with the new titan in it.
func end() -> void:
	for figure: TitanFigure in lab.figures:
		FxKit.unshine(figure)
	lab.dim(1.0)
	lab.busy = false
	lab.rest_camera()
	lab.pose_rest()
