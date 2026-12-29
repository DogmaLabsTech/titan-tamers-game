class_name FightFx
extends Node3D
## The fight's moves and reactions in 3D, on the fight's stage (BattleScreen): a move gathers at the
## attacker, flies its type's own way (a breath of flame, a jet of water, vines out of the ground,
## lightning, a spiral of stars) and lands in its type's own burst, which lights the grass and the
## titans round it; the target flashes, is thrown back and squashed, and a number rises off it. A heal
## rises in green light, a guard shows a shield, a dodge hops aside; a titan stepping in is a shape of
## light that takes on its colours, one called back goes the other way, a worn-out one sits down and
## goes home as light, and a dizzy one has stars going round its head. The Tamer Ball's own moments
## (BallThrow, which it stands beside) get their light, dust and stars here too.
## All of it is painted with FxKit's cards, pieces and shaders.
## Every effect is a job driven by advance(step) with the fight's own clock (time_scale), so a test
## that runs the fight faster sees the same pictures, and finish_all() can end them at once.

const NUMBER_TIME: float = 1.1
## How high numbers rise (m) and how big their words are.
const NUMBER_RISE: float = 0.7
const NUMBER_SIZE: int = 84
## A number's size on the screen (its letters' height is about NUMBER_SIZE * NUMBER_PIXEL of the
## view's height at a 40-degree lens).
const NUMBER_PIXEL: float = 0.0008
## A titan stepping in, being called back, sinking when worn out (seconds).
const IN_TIME: float = 0.55
const BACK_TIME: float = 0.4
## (A leader sends the next one BattleScreen.NEXT_WAIT after the hit: the worn-out one is gone by then.)
const FAINT_TIME: float = 0.7
const RUN_TIME: float = 0.8
## How long a move takes from the attacker to the hit (s; it gathers for the first GATHER of it), and
## a plain strike's crouch and lunge to the hit, its CROUCH share, and its hop back.
const MOVE_TIME: float = 0.30
const GATHER: float = 0.22
const DASH_TIME: float = 0.28
const CROUCH: float = 0.4
const DASH_BACK: float = 0.36
## Every hit holds the effects this long (s; a super hit's longer freeze of it all is BattleScreen's).
const HIT_HOLD: float = 0.06
## A dodge, and when in it the hop home starts.
const HOP_TIME: float = 0.95
const HOP_BACK: float = 0.66
## How high over a dizzy titan its stars go round (its heights).
const DIZZY_HIGH: float = 1.12
## The kinds whose light is nearly white: they shine softer on a face, so it can still be read.
const PALE: Array[String] = ["storm", "cosmic", "water"]
const HOLD_SPEED: float = 0.1
## A guard: how long it stands (s), the share of that when it bursts, and how many shields.
const GUARD_TIME: float = 1.1
const GUARD_BURST: float = 0.80
const GUARD_PLATES: int = 6
## How long a cosmic hit's ball of night stays whole against what it hit, before it breaks open (s).
const COSMIC_TOUCH: float = 0.07
## The ball of night's own paint: deep violet with a light edge, on its way and as it touches.
const NIGHT: Dictionary = {"body": 1.0, "soft": 0.30, "additive": 0.0, "gain": 0.15, "ball": true, "rim": 0.60, "net": 0.12, "heart": 0.80, "pulse": 1.0,
	"core": Color("d9bcff"), "mid": Color("7440e0"), "edge": Color("24106a")}
## Embers: amber hearts in an orange halo, never white dots.
const EMBER: Dictionary = {"additive": 0.5, "gain": 0.9, "cool": 0.45, "core": Color("ffc75a"), "mid": Color("ff8a22"), "edge": Color("f04a14")}
## A dark titan's dust in the air (DustCloud's, blown along).
const NIGHT_SMOKE: Dictionary = {"additive": 0.0, "gain": 0.0, "cool": 0.5, "melt": 1.0, "break_from": 0.2, "fade": 0.62}
## The ground the rings race over (just above the pads' tops).
const PAD_GROUND: float = 0.08
## The most lights the effects may have burning at once (an iPad's budget).
## How the camera follows a throw (FightCamera.lean: degrees of lens, share of the turn): a little with the flight,
## then close on the ball and the titan it takes in, so that a child sees it happen. The rocking goes closer still.
const THROW_LEAN: Array[float] = [6.0, 0.55]
const TAKE_IN_LEAN: Array[float] = [15.0, 0.85]
const LIGHTS: int = 2
const WARM_FRAMES: int = 6
## Colours for the words that rise.
const HURT: Color = Color(1.0, 0.98, 0.93)
const SUPER: Color = Color(1.0, 0.82, 0.18)
const WEAK: Color = Color(0.75, 0.78, 0.85)
const HEAL: Color = Color(0.45, 1.0, 0.5)
const DODGE: Color = Color(0.55, 0.9, 1.0)

## Each running job: {t, wait, length, step: Callable(u), done: Callable}.
var _jobs: Array[Dictionary] = []
## Figures made dizzy, and their stars.
var _dizzy: Dictionary = {}
## Shots on their way.
var _flying: int = 0
var _clock: float = 0.0
## Seconds of a hit's hold left.
var _hold: float = 0.0
## The move that is landing now ("-": none), so its impact knows its type, and where it came from.
var _landing: String = "-"
var _landing_from: Vector3 = Vector3.ZERO
## Materials whose paint flows on the fight's clock.
var _flowing: Array[WeakRef] = []
var _lights: Array[OmniLight3D] = []
## One of each look, drawn for the first WARM_FRAMES frames.
var _warm: Node3D
var _warm_frames: int = 0
## The ball's stage last seen (_follow_ball), and the titan it took in.
var _ball_stage: String = ""
var _ball_titan: WeakRef
var _ball_landed: bool = false
var _ball_trail: CPUParticles3D
## The soft light the ball carries, and when (_clock) its stage began.
var _ball_halo: MeshInstance3D
var _ball_since: float = 0.0
## The paints that ride along with the next move besides its own: a dark titan's night, a fused one's two halves (charge).
var _riders: Array[String] = []
static var _plate: ArrayMesh


func _init() -> void:
	name = "FightFx"


## Draws one of each look, tiny, for the first frames of a fight, so no shader is first met (and
## compiled) in the middle of a hit. Not a job: an entrance starts with finish_all().
func _ready() -> void:
	_warm = Node3D.new()
	_warm.name = "Warm"
	_warm.position = Vector3(0.0, 0.3, 0.0)
	add_child(_warm)
	for look: String in ["fx_card", "fx_flow", "fx_ground", "fx_shape", "fx_vine", "fx_bolt", "fx_rays"]:
		_warm.add_child(FxKit.piece(_dot(), FxKit.material(look, "")))
	for code: String in [BACKDROP_SHADER, GrowthScene.DIM_SHADER]:
		var m := ShaderMaterial.new()
		m.shader = Shader.new()
		m.shader.code = code
		_warm.add_child(FxKit.piece(_dot(), m))
	var lit: MeshInstance3D = FxKit.piece(_dot(), null)
	lit.material_overlay = ShaderMaterial.new()
	(lit.material_overlay as ShaderMaterial).shader = FxKit.shader("fx_shine")
	_warm.add_child(lit)
	for kind: Dictionary in [{"cell": "sparks"}, {"shape": "leaf"}]:
		kind.merge({"size": 0.01, "amount": 1, "once": false, "speed": [0.0, 0.0]})
		var bits: CPUParticles3D = FxKit.puffs("", kind)
		_warm.add_child(bits)
		bits.emitting = true


static func _dot() -> QuadMesh:
	var dot := QuadMesh.new()
	dot.size = Vector2.ONE * 0.01
	return dot


func _process(_delta: float) -> void:
	_warm_frames += 1
	if _warm_frames >= WARM_FRAMES:
		_warm.queue_free()
		set_process(false)


## True while any job (not the dizzy stars) still runs.
func busy() -> bool:
	return not _jobs.is_empty()


## Whether a shot or a titan's move (flinch, hop, step-in, call-back, sink, run-off) still plays:
## the end card waits for these, not for words, sparkles or bursts.
func acting() -> bool:
	for job: Dictionary in _jobs:
		if job["acts"]:
			return true
	return false


## Whether a move's shot is still on its way (what it hits has not been hit yet).
func shot_flying() -> bool:
	return _flying > 0


func advance(step: float) -> void:
	if _hold > 0.0:
		var held: float = minf(step, _hold)
		_hold -= held
		step = step - held + held * HOLD_SPEED
	_clock += step
	var w: int = _flowing.size() - 1
	while w >= 0:
		var m: ShaderMaterial = _flowing[w].get_ref() as ShaderMaterial
		if m == null:
			_flowing.remove_at(w)
		else:
			m.set_shader_parameter(&"clock", _clock)
		w -= 1
	_follow_ball()
	if backdrop_shown():
		_backdrop_material.set_shader_parameter(&"clock", _clock)
	var i: int = 0
	while i < _jobs.size():
		var job: Dictionary = _jobs[i]
		job["t"] += step
		var t: float = job["t"] - job["wait"]
		if t < 0.0:
			i += 1
			continue
		var u: float = clampf(t / maxf(job["length"], 0.0001), 0.0, 1.0)
		(job["step"] as Callable).call(u)
		if u >= 1.0:
			_jobs.remove_at(i)
			if (job["done"] as Callable).is_valid():
				(job["done"] as Callable).call()
			continue
		i += 1
	for figure: Variant in _dizzy.keys():
		var stars: Node3D = _dizzy[figure]
		if not is_instance_valid(figure) or not is_instance_valid(stars):
			if is_instance_valid(stars):
				stars.queue_free()  # its titan went without a dizzy(false): no stars left hanging
			_dizzy.erase(figure)
			continue
		stars.position = (figure as TitanFigure).position + Vector3(0.0, (figure as TitanFigure).height * DIZZY_HIGH, 0.0)
		stars.basis = _halo_turn()


## Ends every job at its last pose now (and runs what each does when it ends).
func finish_all() -> void:
	while not _jobs.is_empty():
		var job: Dictionary = _jobs.pop_front()
		(job["step"] as Callable).call(1.0)
		if (job["done"] as Callable).is_valid():
			(job["done"] as Callable).call()


## A job: `step` gets 0..1 over `length` s after `wait`, then `done` runs. Jobs step in the order
## they were made, so a later one (a run-off after a flinch) has the last word on a figure.
func _job(length: float, step: Callable, wait: float = 0.0, done: Callable = Callable()) -> void:
	_jobs.append({"t": 0.0, "wait": wait, "length": length, "step": step, "done": done, "acts": false})


## A job that is a shot or moves a titan (acting()).
func _act(length: float, step: Callable, wait: float = 0.0, done: Callable = Callable()) -> void:
	_job(length, step, wait, done)
	_jobs.back()["acts"] = true


## An _act on a titan: `step` gets the titan and 0..1. The job holds it weakly, so a titan freed
## mid-effect is skipped (a lambda that captures a freed node logs an error).
func _act_on(figure: TitanFigure, length: float, step: Callable, wait: float = 0.0, done: Callable = Callable()) -> void:
	var held: WeakRef = weakref(figure)
	_act(length, func(u: float) -> void:
		var f: TitanFigure = held.get_ref() as TitanFigure
		if f != null:
			step.call(f, u)
	, wait, done)


## Where a figure's chest is, in the stage.
static func chest(figure: TitanFigure) -> Vector3:
	return figure.position + Vector3(0.0, figure.height * 0.5, 0.0)


## Where a titan stands when nothing moves it: a worn-out one sits down there, not where the hit
## has just thrown it.
static func rest_of(figure: TitanFigure) -> Vector3:
	return figure.get_meta(&"fx_rest")[0] if figure.has_meta(&"fx_rest") else figure.position


## An _act_on that throws a titan about and brings it back to where it stands (rest_of).
func _act_away(figure: TitanFigure, length: float, step: Callable, wait: float = 0.0) -> void:
	figure.set_meta(&"fx_rest", [rest_of(figure), (figure.get_meta(&"fx_rest")[1] if figure.has_meta(&"fx_rest") else 0) + 1])
	_act_on(figure, length, func(f: TitanFigure, u: float) -> void:
		step.call(f, u)
		if u >= 1.0 and f.has_meta(&"fx_rest"):
			var rest: Array = f.get_meta(&"fx_rest")
			if rest[1] <= 1:
				f.remove_meta(&"fx_rest")
			else:
				f.set_meta(&"fx_rest", [rest[0], rest[1] - 1])
	, wait)


# --- the pieces every effect is made of ----------------------------------------------------------

## `m`'s paint flows with the fight's clock from now on.
func _flows(m: ShaderMaterial) -> ShaderMaterial:
	m.set_shader_parameter(&"clock", _clock)
	_flowing.append(weakref(m))
	return m


## A burst (or, for `time` s, a stream) of FxKit.puffs at `at`, gone once its last bits are.
func _puff(kind: String, at: Vector3, o: Dictionary, wait: float = 0.0, time: float = 0.0) -> CPUParticles3D:
	if time > 0.0:
		o["once"] = false
	var bits: CPUParticles3D = FxKit.puffs(kind, o)
	bits.position = at
	add_child(bits)
	if wait <= 0.0:
		bits.emitting = true
	_job(maxf(time, 0.01), func(u: float) -> void:
		if is_instance_valid(bits):
			bits.emitting = u < 1.0 or time <= 0.0
	, wait, func() -> void: _later_free(bits, FxKit.lasting(bits)))
	return bits


## A real light at `at` that flares and dies over `time` s, so a move lights the grass and both
## titans. At most LIGHTS burn at once: the oldest goes out first.
func _light(at: Vector3, kind: String, energy: float, reach: float, time: float, wait: float = 0.0) -> OmniLight3D:
	while _lights.size() >= LIGHTS:
		var old: OmniLight3D = _lights.pop_front()
		if is_instance_valid(old):
			old.queue_free()
	var light := OmniLight3D.new()
	light.name = "FxLight"
	light.light_color = (FxKit.paint(kind)[1] as Color).lerp(FxKit.paint(kind)[0], 0.25)
	light.omni_range = reach
	light.omni_attenuation = 1.2
	light.light_specular = 0.2
	light.light_energy = 0.0
	light.position = at
	add_child(light)
	_lights.append(light)
	# Held weakly: a newer light may have put it out already.
	var held: WeakRef = weakref(light)
	_job(time, func(u: float) -> void:
		var lit: OmniLight3D = held.get_ref() as OmniLight3D
		if lit != null:
			lit.light_energy = energy * smoothstep(0.0, 0.08, u) * pow(1.0 - u, 1.6)
	, wait, func() -> void:
		var lit: OmniLight3D = held.get_ref() as OmniLight3D
		if lit != null:
			_lights.erase(lit)
			lit.queue_free())
	return light


## A mark on the ground: `pose` moves its material (radius, ring, patch, fade...) over `time` s.
func _mark(at: Vector3, kind: String, size: float, time: float, pose: Callable, look: Dictionary = {}, wait: float = 0.0) -> MeshInstance3D:
	var flat := PlaneMesh.new()
	flat.size = Vector2.ONE * size * 2.0
	var m: ShaderMaterial = _flows(FxKit.material("fx_ground", kind, look))
	var mark: MeshInstance3D = FxKit.piece(flat, m)
	mark.position = Vector3(at.x, maxf(at.y, PAD_GROUND) + 0.004 * (get_child_count() % 5), at.z)
	mark.visible = false
	add_child(mark)
	_job(time, func(u: float) -> void:
		mark.visible = u < 1.0
		pose.call(m, u)
	, wait, func() -> void: mark.queue_free())
	return mark


## One painted card that ages over `time` s, growing from `from` to `to` times its size.
func _card(at: Vector3, kind: String, cell: String, from: float, to: float, time: float, look: Dictionary = {}, turn: float = 0.0, wait: float = 0.0) -> MeshInstance3D:
	var one: MeshInstance3D = FxKit.card(kind, cell, 1.0, look)
	var m: ShaderMaterial = one.material_override
	m.set_shader_parameter(&"own_turn", turn)
	one.position = at
	one.visible = false
	add_child(one)
	_job(time, func(u: float) -> void:
		one.visible = u < 1.0
		one.scale = Vector3.ONE * maxf(lerpf(from, to, 1.0 - pow(1.0 - u, 3.0)), 0.001)
		m.set_shader_parameter(&"own_age", u)
	, wait, func() -> void: one.queue_free())
	return one


## A solid tube of flowing paint along `points`; the caller moves its material's head and tail.
func _tube(name_of: String, points: PackedVector3Array, radii: PackedFloat32Array, kind: String, look: Dictionary = {}) -> MeshInstance3D:
	var all: Dictionary = {"taper": true, "head": 0.0}
	all.merge(look, true)
	var one: MeshInstance3D = FxKit.piece(FxKit.tube(points, radii), _flows(FxKit.material("fx_flow", kind, all)))
	one.name = name_of
	add_child(one)
	return one


## The soft light round a jet or a vine: the same way in a wider tube that has no edge. Its caller moves its head and
## tail as it moves the rope's. Mixed as much as added: light alone hardly shows on a sunny meadow.
func _tube_glow(points: PackedVector3Array, radii: PackedFloat32Array, kind: String, wide: float, fade: float) -> MeshInstance3D:
	var fat := PackedFloat32Array()
	for r: float in radii:
		fat.append(r * wide)
	var paint: Array = FxKit.paint(kind)
	return _tube("Glow", points, fat, kind, {"body": 1.0, "strands_show": 0.0, "soft": 1.0, "haze": true, "additive": 0.6, "gain": 0.5, "fade": fade, "pulse": 1.0, "runs": 0.6,
		"core": (paint[1] as Color).lerp(paint[0], 0.35), "mid": paint[1], "edge": paint[1]})


## The soft light round a ball of `kind`, for `on` to carry: `wide` m across. Deep in its colour, so it reads by day.
func _halo(on: Node3D, kind: String, wide: float, fade: float) -> MeshInstance3D:
	var paint: Array = FxKit.paint(kind)
	var halo: MeshInstance3D = FxKit.card(kind, "disc", 1.0, {"additive": 0.3, "gain": 0.3, "cool": 0.0, "break_from": 1.0, "fade": fade,
		"ground_soft": 0.5, "core": (paint[1] as Color).lerp(paint[0], 0.3), "mid": paint[1], "edge": (paint[1] as Color).lerp(paint[2], 0.35)})
	halo.name = "Halo"
	halo.sorting_offset = -1.5  # drawn first: it never lies over what it shines round
	halo.scale = Vector3.ONE * wide
	on.add_child(halo)
	return halo


## The swell every light of a move shares (fx_ramp's fx_beat): 0.9 to 1.3, about two a second.
func _beat() -> float:
	return 1.1 + 0.2 * sin(_clock * 12.6)


static func _tune(one: MeshInstance3D, key: StringName, value: Variant) -> void:
	(one.material_override as ShaderMaterial).set_shader_parameter(key, value)


## Light on a titan for `time` s: `pose` gets its material (FxKit.shine) and 0..1. The last one
## started has it; it is taken off again when that one ends.
func _shine(figure: TitanFigure, colour: Color, time: float, pose: Callable, wait: float = 0.0) -> void:
	var held: WeakRef = weakref(figure)
	var turn: int = int(figure.get_meta(&"fx_shine_turn", 0)) + 1
	figure.set_meta(&"fx_shine_turn", turn)
	_job(time, func(u: float) -> void:
		var f: TitanFigure = held.get_ref() as TitanFigure
		if f == null or int(f.get_meta(&"fx_shine_turn", 0)) != turn:
			return
		var m: ShaderMaterial = FxKit.shine(f)
		if m == null:
			return
		m.set_shader_parameter(&"colour", colour)
		m.set_shader_parameter(&"heart", colour.lerp(Color.WHITE, 0.82))
		m.set_shader_parameter(&"foot", f.global_position.y if f.is_inside_tree() else f.position.y)
		m.set_shader_parameter(&"tall", f.height)
		var stands: Vector3 = f.global_position if f.is_inside_tree() else f.position
		m.set_shader_parameter(&"middle", Vector2(stands.x, stands.z))
		m.set_shader_parameter(&"clock", _clock)
		m.set_shader_parameter(&"climb", 2.0)
		m.set_shader_parameter(&"rim", 0.0)
		m.set_shader_parameter(&"level", 0.0)
		pose.call(m, u)
	, wait, func() -> void:
		var f: TitanFigure = held.get_ref() as TitanFigure
		if f != null and int(f.get_meta(&"fx_shine_turn", 0)) == turn:
			FxKit.unshine(f))


## The titan standing nearest to `at`, within a stride (null: none).
func _figure_near(at: Vector3) -> TitanFigure:
	var best: TitanFigure = null
	var near: float = 1.2
	if get_parent() == null:
		return null
	for node: Node in get_parent().get_children():
		var figure: TitanFigure = node as TitanFigure
		if figure != null and figure.visible and not figure.is_queued_for_deletion():
			var off: float = Vector2(figure.position.x - at.x, figure.position.z - at.z).length()
			if off < near:
				near = off
				best = figure
	return best


# --- a titan's own reactions ---------------------------------------------------------------------

## The words still rising go at once: the next move has begun, and its shot may have somebody's face there.
func hush() -> void:
	for label: Node in find_children("*", "Label3D", false, false):
		if label.has_meta(&"rises") and (label as Label3D).visible:
			label.set_meta(&"hushed", true)
			(label as Label3D).visible = false


## Words that rise off `at` and fade (a number, "Dodged!").
func rise(at: Vector3, text: String, colour: Color, wait: float = 0.0) -> Label3D:
	var label := Label3D.new()
	label.name = "Rise"
	# Its name changes when there is one already.
	label.set_meta(&"rises", true)
	label.text = text
	label.font = GameTheme.font()
	label.font_size = NUMBER_SIZE
	label.outline_size = 22
	label.outline_modulate = GameTheme.NIGHT
	label.modulate = colour
	# The same size on the screen from every shot (a close-up would make it huge).
	label.fixed_size = true
	label.pixel_size = NUMBER_PIXEL
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.no_depth_test = true
	label.render_priority = 10
	label.outline_render_priority = 9
	label.visible = false
	# It starts at the shoulder, clear of the word that slams in over the head.
	label.offset.x = 165.0 if text.begins_with("-") or text.begins_with("+") else 270.0
	var shoulder: float = label.offset.x
	var half: float = label.font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, NUMBER_SIZE).x * 0.55 + 22.0
	at.y -= 0.75
	label.position = at
	add_child(label)
	_job(NUMBER_TIME, func(u: float) -> void:
		label.visible = u < 1.0 and not label.has_meta(&"hushed")
		# The same size on the screen however close the lens is.
		label.pixel_size = NUMBER_PIXEL * _lens_size()
		label.offset.x = _on_screen_offset(label.global_position, shoulder, half)
		# Slams in big, overshoots, hangs, then drifts up and fades in its last third.
		var pop: float = lerpf(1.9, 0.92, minf(u / 0.08, 1.0)) if u < 0.08 else 1.0 + 0.10 * sin(minf((u - 0.08) / 0.16, 1.0) * PI) - 0.08 * (1.0 - minf((u - 0.08) / 0.08, 1.0))
		label.scale = Vector3.ONE * pop
		label.position = at + Vector3(0.0, NUMBER_RISE * (0.25 * minf(u / 0.1, 1.0) + 0.75 * smoothstep(0.25, 1.0, u)), 0.0)
		label.modulate.a = 1.0 - smoothstep(0.66, 1.0, u)
		label.outline_modulate.a = label.modulate.a
	, wait, func() -> void: label.queue_free())
	return label


## How far beside `at` (in a label's own pixels) a word that is `half` wide to each side stands: `wanted`,
## or less where the screen would cut it off (the camera may be leaning in).
func _on_screen_offset(at: Vector3, wanted: float, half: float) -> float:
	var camera: Camera3D = get_viewport().get_camera_3d() if is_inside_tree() else null
	if camera == null or camera.is_position_behind(at):
		return wanted
	var screen: Vector2 = get_viewport().get_visible_rect().size
	var pixel: float = NUMBER_PIXEL * _lens_size() * screen.y / (2.0 * tan(deg_to_rad(camera.fov) / 2.0))
	var x: float = camera.unproject_position(at).x
	if half * 2.0 * pixel >= screen.x:
		return wanted
	return clampf(wanted, half - x / pixel, (screen.x - x) / pixel - half)


## How much smaller things must be to look the same as through the wide view's lens.
func _lens_size() -> float:
	var camera: Camera3D = get_viewport().get_camera_3d() if is_inside_tree() else null
	return tan(deg_to_rad(camera.fov) / 2.0) / tan(deg_to_rad(FightCamera.WIDE_FOV) / 2.0) if camera != null else 1.0


## A hit's flinch: a flash of light on it, thrown back and squashed, a skid with dust at its feet,
## then it springs up and home.
func flinch(figure: TitanFigure, away: Vector3) -> void:
	var home: Vector3 = rest_of(figure)
	var push: Vector3 = Vector3(away.x, 0.0, away.z).normalized() * 0.42
	var kind: String = _landing if _landing != "-" else ""
	_act_away(figure, 0.62, func(f: TitanFigure, u: float) -> void:
		# Back in a snap, held there a moment, then home with a small settle.
		var out: float = 1.0 - pow(1.0 - minf(u / 0.16, 1.0), 3.0) if u < 0.34 else 1.0 - smoothstep(0.34, 0.86, u)
		var hop_up: float = sin(clampf((u - 0.36) / 0.4, 0.0, 1.0) * PI) * 0.10
		var shake: float = sin(u * TAU * 6.0) * 0.035 * pow(1.0 - u, 2.0)
		f.position = home + push * out + Vector3(shake, hop_up, 0.0)
		press(f, 1.1 * sin(u / 0.30 * PI) if u < 0.30 else -0.4 * sin(clampf((u - 0.30) / 0.45, 0.0, 1.0) * PI))
		var player: AnimationPlayer = f.model.animation_player() if f.model != null else null
		if player != null:
			player.speed_scale = 0.15 if u < 0.08 else 1.0
		if u >= 1.0:
			f.position = home
			press(f, 0.0))
	land(figure, 0.5, 0.62 * 0.76)
	_shine(figure, FxKit.paint(kind)[1], 0.34, func(m: ShaderMaterial, u: float) -> void:
		m.set_shader_parameter(&"level", (0.18 if kind in PALE else 0.36) * (1.0 - smoothstep(0.05, 0.5, u)))
		m.set_shader_parameter(&"rim", 1.0 - u))
	_puff("dust", home + push * 0.8 + Vector3(0.0, 0.06, 0.0), {"cell": "puff", "amount": 9, "life": 0.6, "size": 0.42, "sizes": "grow",
		"dir": push.normalized() + Vector3(0.0, 0.35, 0.0), "spread": 38.0, "speed": [0.7, 1.7], "damp": 2.2, "gravity": 0.25, "spin": 50.0,
		"look": {"melt": 1.0, "fade": 0.72, "shade": 0.7, "additive": 0.0, "gain": 0.0, "cool": 0.15, "break_from": 0.15}}, 0.05)


## A dodge: the figure dips, springs aside in an arc leaving a gust behind, and hops back.
func hop(figure: TitanFigure, side: Vector3) -> void:
	var home: Vector3 = rest_of(figure)
	var way: Vector3 = Vector3(side.x, 0.0, side.z).normalized()
	# A body's width and more: anyone can see that it missed.
	var reach: float = clampf(figure.height * 1.15, 1.0, 1.35)
	# It waits aside until what missed it is gone (a vine draws back last), then hops home.
	_act_away(figure, HOP_TIME, func(f: TitanFigure, u: float) -> void:
		var t: float = u * HOP_TIME
		var out: float = 1.0 - pow(1.0 - clampf((t - 0.04) / 0.21, 0.0, 1.0), 3.0) if t < HOP_BACK else 1.0 - smoothstep(HOP_BACK, HOP_TIME - 0.03, t)
		var up: float = 0.55 * sin(clampf((t - 0.04) / 0.25, 0.0, 1.0) * PI) + 0.16 * sin(clampf((t - HOP_BACK - 0.01) / 0.24, 0.0, 1.0) * PI)
		f.position = home + way * reach * out + Vector3(0.0, up, 0.0)
		var dip: float = 0.16 * sin(clampf(t / 0.07, 0.0, 1.0) * PI) + 0.12 * sin(clampf((t - 0.29) / 0.12, 0.0, 1.0) * PI) - 0.08 * sin(clampf((t - 0.07) / 0.20, 0.0, 1.0) * PI)
		grow(f, Vector3(1.0 + dip * 0.5, 1.0 - dip, 1.0 + dip * 0.5))
		if u >= 1.0:
			f.position = home
			grow(f, Vector3.ONE))
	_shine(figure, DODGE, 0.6, func(m: ShaderMaterial, u: float) -> void: m.set_shader_parameter(&"rim", 1.0 - u))
	_kick_dust(home, -way, 10)
	# What it dodged strikes the empty spot.
	_ring(Vector3(home.x, PAD_GROUND, home.z), "dust", 1.3, 0.35, MOVE_TIME * 0.8)
	_kick_dust(home, Vector3.ZERO, 12, MOVE_TIME * 0.8)
	_puff("dust", Vector3(home.x, PAD_GROUND, home.z), {"shape": "rock_b", "amount": 5, "life": 0.55, "size": 0.10, "dir": Vector3.UP, "spread": 60.0, "speed": [1.4, 2.6], "gravity": -9.0, "sizes": "hold"}, MOVE_TIME * 0.8)
	_kick_dust(home + way * reach, way, 7, 0.28)
	var camera: FightCamera = get_viewport().get_camera_3d() as FightCamera if is_inside_tree() else null
	if camera != null and camera.shot_name == "wide":
		camera.lean(home + way * reach * 0.5 + Vector3(0.0, 0.5, 0.0), 8.0, 1.0, 0.16)
	elif camera != null:
		# Close by (the fight's own dodge) it turns along and opens up, so the whole leap is in the picture.
		camera.lean(home + way * reach + Vector3(0.0, figure.height * 0.5 + 0.42, 0.0), -13.0, HOP_TIME + 0.25, 0.12, 0.7, 0.5)
	_puff("mist", chest(figure), {"cell": "streak", "amount": 14, "life": 0.35, "size": 0.16, "long": 5.0, "along": true, "dir": way, "spread": 8.0,
		"speed": [3.0, 5.5], "reach": figure.height * 0.35, "sizes": "shrink", "look": {"additive": 0.4}}, 0.04)


## A heal: light climbs the figure, a ring of petals opens under it, and leaves and motes spiral up.
func sparkle(figure: TitanFigure, colour: Color = HEAL) -> void:
	var tall: float = figure.height
	var feet: Vector3 = figure.position
	_shine(figure, colour, 1.3, func(m: ShaderMaterial, u: float) -> void:
		m.set_shader_parameter(&"level", 0.55 * (1.0 - smoothstep(0.55, 1.0, u)))
		m.set_shader_parameter(&"climb", lerpf(-0.1, 1.5, u) if u < 0.62 else 1.5)
		m.set_shader_parameter(&"rim", 0.9 * (1.0 - u)))
	_mark(feet, "heal", tall * 0.95, 1.5, func(m: ShaderMaterial, u: float) -> void:
		m.set_shader_parameter(&"radius", lerpf(0.3, 0.92, 1.0 - pow(1.0 - minf(u * 2.2, 1.0), 3.0)))
		m.set_shader_parameter(&"fade", smoothstep(0.0, 0.12, u) * (1.0 - smoothstep(0.65, 1.0, u)))
	, {"petals": 6.0, "patch": 1.0, "ring": 0.5, "width": 0.25, "additive": 0.55, "pulse": 1.0})
	_puff("heal", feet + Vector3(0.0, 0.05, 0.0), {"cell": "sparks", "amount": 26, "life": 1.1, "size": 0.30, "dir": Vector3.UP, "spread": 12.0,
		"speed": [0.7, 1.7], "ring": tall * 0.42, "burst": 0.1, "look": {"additive": 0.75, "gain": 1.2}})
	_puff("heal", feet + Vector3(0.0, 0.05, 0.0), {"shape": "leaf", "amount": 12, "life": 0.95, "size": 0.32, "dir": Vector3.UP, "spread": 20.0,
		"speed": [0.9, 1.7], "ring": tall * 0.62, "burst": 0.2, "sizes": "hold"})
	for k: int in 2:
		_spiral(feet, tall, "heal", 0.95, PI * k)
	_light(feet + Vector3(0.0, tall * 0.5, 0.0), "heal", 3.0, 4.0, 1.2)


## A ribbon of light winding up round a titan `tall` high at `feet`.
func _spiral(feet: Vector3, tall: float, kind: String, time: float, start: float, wide: float = 0.5, wait: float = 0.0) -> void:
	var points := PackedVector3Array()
	var radii := PackedFloat32Array()
	for i: int in 41:
		var v: float = i / 40.0
		var a: float = start + v * TAU * 1.5
		var r: float = tall * wide * (1.0 - 0.35 * v)
		points.append(feet + Vector3(cos(a) * r, 0.05 + tall * 1.15 * v, sin(a) * r))
		radii.append(0.050 * sin(PI * clampf(v * 0.9 + 0.08, 0.0, 1.0)) + 0.008)
	var ribbon: MeshInstance3D = _tube("Spiral", points, radii, kind, {"additive": 0.5, "gain": 1.4, "soft": 0.2, "body": 1.0})
	_job(time, func(u: float) -> void:
		_tune(ribbon, &"head", minf(u * 1.5, 1.05))
		_tune(ribbon, &"tail", maxf(u * 1.5 - 0.5, 0.0))
	, wait, func() -> void: ribbon.queue_free())


## Dust under feet at `feet` that brake along `way`.
func skid(feet: Vector3, way: Vector3) -> void:
	_kick_dust(feet, way, 16)


## Dust kicked up from a titan's feet along `way`.
func _kick_dust(feet: Vector3, way: Vector3, amount: int = 8, wait: float = 0.0) -> void:
	_puff("dust", feet + Vector3(0.0, 0.08, 0.0), {"cell": "puff", "amount": maxi(amount * 2 / 3, 3), "life": 0.65, "size": 0.55, "sizes": "grow",
		"dir": way + Vector3(0.0, 0.5, 0.0), "spread": 40.0, "speed": [0.6, 1.8], "damp": 2.0, "gravity": 0.3, "spin": 60.0,
		"look": {"melt": 1.0, "fade": 0.72, "shade": 0.7, "additive": 0.0, "gain": 0.0, "cool": 0.15, "break_from": 0.12}}, wait)


## A guard: tall shields of light slam up out of the ground all round the figure, turn round it while it
## holds, flaring twice as if struck, and at the end burst outward. (The Tamer Ball is the one that is round and glassy.)
func shield(figure: TitanFigure) -> void:
	var tall: float = figure.height
	var feet: Vector3 = Vector3(figure.position.x, PAD_GROUND, figure.position.z)
	var round_it := Node3D.new()
	round_it.name = "Shield"
	round_it.position = feet
	add_child(round_it)
	var look: StandardMaterial3D = _shield_look()
	var plates: Array[MeshInstance3D] = []
	for k: int in GUARD_PLATES:
		var plate: MeshInstance3D = FxKit.piece(_shield_plate(), look)
		plate.rotation.y = TAU * k / GUARD_PLATES
		round_it.add_child(plate)
		plates.append(plate)
	var wide: float = tall * 0.80
	_job(GUARD_TIME, func(u: float) -> void:
		round_it.visible = u < 1.0
		# It holds, turning; at the end it leaps outward.
		var out: float = pow(smoothstep(GUARD_BURST, 1.0, u), 0.6)
		round_it.rotation.y = 0.35 + u * 1.5
		var flare: float = maxf(_flare(u, 0.36), _flare(u, 0.60))
		for k: int in plates.size():
			# Up one after the other, each with a little too much and back.
			var up: float = FightScreenFx._back_out(clampf((u - 0.018 * k) / 0.13, 0.0, 1.0))
			var grown: float = maxf(up * (1.0 + 0.05 * flare + 0.18 * out), 0.001)
			plates[k].scale = Vector3(wide * (1.0 + 0.06 * flare + 0.75 * out), tall * 1.12 * grown, wide * (1.0 + 0.06 * flare + 0.75 * out))
			plates[k].position.y = 0.10 * tall * out
		var lit: float = _beat() + 0.05  # its bright edges swell softly while it holds
		look.albedo_color = Color(lit + 0.7 * flare, lit + 0.4 * flare, lit + 0.1 * flare, (0.80 + 0.20 * flare) * (1.0 - smoothstep(0.45, 1.0, out)))
	, 0.0, func() -> void: round_it.queue_free())
	_ring(feet, "guard", tall * 1.05, 0.35, 0.04)
	_puff("guard", feet, {"cell": "mote", "amount": 16, "life": 0.8, "size": 0.20, "ring": wide, "dir": Vector3.UP, "spread": 8.0, "speed": [0.4, 1.2],
		"look": {"additive": 0.6, "gain": 1.2}}, 0.05, GUARD_TIME * GUARD_BURST)
	_kick_dust(feet, Vector3.ZERO, 9, 0.03)
	# The burst: a flash behind it, a ring over the ground and bits of the shields flying.
	var burst: float = GUARD_TIME * GUARD_BURST
	_ring(feet, "guard", tall * 1.75, 0.40, burst)
	_card(_behind(chest(figure), 0.8), "guard", "flash", 1.2 * tall, 3.0 * tall, 0.24, {"additive": 0.4, "gain": 0.9, "cool": 0.3, "break_from": 0.3}, 0.2, burst)
	_puff("guard", chest(figure), {"shape": "shard", "amount": 16, "life": 0.6, "size": 0.26, "along": true, "ring": tall * 0.85, "dir": Vector3.UP, "spread": 75.0, "speed": [1.8, 3.8], "gravity": -6.0,
		"spin": 360.0, "sizes": "hold", "look": {"gain": 0.5}}, burst)
	_shine(figure, FxKit.PAINT["guard"][1], GUARD_TIME * GUARD_BURST, func(shine: ShaderMaterial, u: float) -> void:
		shine.set_shader_parameter(&"rim", 0.35 + 0.5 * maxf(_flare(u * GUARD_BURST, 0.36), _flare(u * GUARD_BURST, 0.60))))
	_light(chest(figure), "guard", 2.5, 3.5, 0.7)


## 1 at `at`, gone a tenth later (a share of the guard).
static func _flare(u: float, at: float) -> float:
	return 0.0 if u < at else exp(-(u - at) * 16.0)


## One look for all of a guard's shields: their own painted colours, seen through.
static func _shield_look() -> StandardMaterial3D:
	var look := StandardMaterial3D.new()
	look.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	look.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	look.cull_mode = BaseMaterial3D.CULL_DISABLED
	look.vertex_color_use_as_albedo = true
	look.vertex_color_is_srgb = true
	look.disable_receive_shadows = true
	return look


## A shield standing at 1 m from the middle, 1 m tall, curved round it: a crowned top, a pointed foot, a bright edge
## and a bright kite on its face. Drawn once.
static func _shield_plate() -> ArrayMesh:
	if _plate != null:
		return _plate
	var outline: Array[Vector2] = []
	for i: int in 13:
		var s: float = lerpf(-1.0, 1.0, i / 12.0)
		outline.append(Vector2(s, 1.0 - 0.10 * s * s))
	for i: int in 13:
		var s: float = lerpf(1.0, -1.0, i / 12.0)
		outline.append(Vector2(s, 0.42 * pow(absf(s), 1.5)))
	var middle := Vector2(0.0, 0.56)
	var kite: Array[Vector2] = [Vector2(0.0, 0.84), Vector2(0.36, 0.60), Vector2(0.0, 0.26), Vector2(-0.36, 0.60)]
	var points := PackedVector3Array()
	var colours := PackedColorArray()
	var put := func(p: Vector2, c: Color) -> void:
		var a: float = p.x * PI / GUARD_PLATES * 0.86
		points.append(Vector3(sin(a), p.y, cos(a)))
		colours.append(c)
	# A band between a shape and the same drawn in to `keep` of itself.
	var band := func(ring: Array[Vector2], keep: float, outer: Color, inner: Color) -> void:
		for i: int in ring.size():
			var a: Vector2 = ring[i]
			var b: Vector2 = ring[(i + 1) % ring.size()]
			var c: Vector2 = middle.lerp(a, keep)
			var d: Vector2 = middle.lerp(b, keep)
			for corner: Array in [[a, outer], [b, outer], [c, inner], [b, outer], [d, inner], [c, inner]]:
				put.call(corner[0], corner[1])
	var edge := Color(0.93, 0.99, 1.0, 1.0)
	var deep := Color(0.20, 0.50, 1.0, 0.62)
	band.call(outline, 0.88, edge, Color(0.50, 0.82, 1.0, 0.95))
	var inner: Array[Vector2] = _drawn_in(outline, middle, 0.88)
	band.call(inner, 0.45, deep, Color(0.45, 0.78, 1.0, 0.16))
	band.call(_drawn_in(inner, middle, 0.45), 0.0, Color(0.45, 0.78, 1.0, 0.16), Color(0.45, 0.78, 1.0, 0.16))
	band.call(kite, 0.62, edge, Color(0.62, 0.88, 1.0, 0.85))
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_COLOR] = colours
	_plate = ArrayMesh.new()
	_plate.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return _plate


static func _drawn_in(ring: Array[Vector2], to: Vector2, keep: float) -> Array[Vector2]:
	var out: Array[Vector2] = []
	for p: Vector2 in ring:
		out.append(to.lerp(p, keep))
	return out


## Sizes what a figure holds (its model or stand-in) by `k` round its feet. The figure itself keeps
## its scale (the Tamer Ball takes in the figure and gives it back at the size it had).
static func grow(figure: TitanFigure, k: Vector3) -> void:
	for child: Node in figure.get_children():
		var part: Node3D = child as Node3D
		if part == null:
			continue
		if not part.has_meta(&"fx_scale"):
			part.set_meta(&"fx_scale", part.scale)
			part.set_meta(&"fx_at", part.position)
		part.scale = (part.get_meta(&"fx_scale") as Vector3) * k
		part.position = (part.get_meta(&"fx_at") as Vector3) * k


## Crouches a titan by `k` (0 to 1; below 0: stretched in the air), as much as its body gives (TitanBounce). `long`: how much
## longer it gets along its nose as it flies.
static func press(figure: TitanFigure, k: float, long: float = 0.0) -> void:
	var gives: float = minf(figure.bounce, 1.0)
	var flying := Vector3(1.0 - long * 0.35 * gives, 1.0, 1.0 + long * gives)
	if figure.lives():
		figure.press = k
		grow(figure, flying)
	else:
		grow(figure, TitanBounce.size(k * TitanBounce.PRESS * figure.bounce) * flying)


## A titan touches the ground `wait` s from now, `hard` (1: from a leap): it is pressed down, springs up a little too tall and
## stands still. Only a look: it holds nothing up (acting()).
func land(figure: TitanFigure, hard: float, wait: float = 0.0) -> void:
	var held: WeakRef = weakref(figure)
	_job(TitanBounce.LAND_TIME, func(u: float) -> void:
		var f: TitanFigure = held.get_ref() as TitanFigure
		if f != null:
			f.landed = hard * TitanBounce.landing(u)
	, wait)


## A titan steps in: a shape of light grows at its pad and takes on its colours from the feet up.
func step_in(figure: TitanFigure, wait: float = 0.0) -> void:
	grow(figure, Vector3.ONE * 0.001)
	figure.visible = wait <= 0.0
	_act_on(figure, IN_TIME, func(f: TitanFigure, u: float) -> void:
		f.visible = true
		# With a little overshoot, then it settles.
		var k: float = 1.0 + 0.12 * sin((u - 0.5) * 2.0 * PI) if u > 0.5 else ease(u * 2.0, 0.4)
		grow(f, Vector3.ONE * (1.0 if u >= 1.0 else maxf(k, 0.001)))
	, wait)
	_from_light(figure, Color(0.62, 0.86, 1.0), wait)
	_puff("light", chest(figure), {"cell": "sparks", "amount": 18, "life": 0.7, "size": 0.32, "reach": figure.height * 0.3, "speed": [0.8, 2.6],
		"damp": 1.5, "look": {"additive": 0.8, "gain": 1.2}}, wait + 0.08)


## The light a titan is made of as it comes, giving way to its own colours.
func _from_light(figure: TitanFigure, colour: Color, wait: float = 0.0, time: float = 0.75) -> void:
	_shine(figure, colour, time, func(m: ShaderMaterial, u: float) -> void:
		m.set_shader_parameter(&"level", 1.0)
		m.set_shader_parameter(&"climb", 1.4 if u < 0.35 else lerpf(1.3, -0.4, (u - 0.35) / 0.65))
		m.set_shader_parameter(&"rim", 1.0 - u)
	, wait)


## A titan is called back: it turns to light and is drawn up and away (then freed), or into the ball that `into` tells
## the place of.
func call_back(figure: TitanFigure, into: Callable = Callable()) -> void:
	var held: WeakRef = weakref(figure)
	var home: Vector3 = rest_of(figure)
	var tall: float = figure.height
	_act_on(figure, BACK_TIME, func(f: TitanFigure, u: float) -> void:
		var go: float = smoothstep(0.35, 1.0, u)
		grow(f, Vector3(1.0 - go, 1.0 + 0.25 * sin(go * PI) - go * 0.999, 1.0 - go).max(Vector3.ONE * 0.001))
		f.position = home + Vector3(0.0, tall * 0.6 * go, 0.0)
		if into.is_valid():
			f.position = home.lerp(into.call() as Vector3, go * go) + Vector3(0.0, tall * 0.35 * sin(go * PI), 0.0)
	, 0.0, func() -> void:
		if held.get_ref() != null:
			(held.get_ref() as TitanFigure).queue_free())
	_shine(figure, Color(0.62, 0.86, 1.0), BACK_TIME, func(m: ShaderMaterial, u: float) -> void:
		m.set_shader_parameter(&"level", 1.0)
		m.set_shader_parameter(&"climb", lerpf(-0.1, 1.4, minf(u / 0.45, 1.0))))
	_puff("light", chest(figure), {"cell": "sparks", "amount": 16, "life": 0.6, "size": 0.28, "reach": tall * 0.35, "dir": Vector3.UP, "spread": 40.0,
		"speed": [0.8, 2.2], "look": {"additive": 0.8, "gain": 1.2}}, BACK_TIME * 0.4)


## A worn-out titan sways, sits down in a puff of dust and goes home as soft light, never flattened.
## Thrown by its last hit (a flinch still running), it comes back to its place as it sits down.
func faint(figure: TitanFigure) -> void:
	dizzy(figure, false)
	var home: Vector3 = rest_of(figure)
	var tall: float = figure.height
	var turn: float = figure.rotation.z
	_act_on(figure, FAINT_TIME, func(f: TitanFigure, u: float) -> void:
		var sway: float = sin(minf(u / 0.26, 1.0) * TAU) * 0.10 * (1.0 - smoothstep(0.14, 0.28, u))
		var sit: float = smoothstep(0.14, 0.32, u)
		var bump: float = 0.07 * sin(clampf((u - 0.32) / 0.14, 0.0, 1.0) * PI)
		var go: float = smoothstep(0.66, 1.0, u)
		f.rotation.z = turn + sway
		grow(f, Vector3(1.0 + 0.10 * sit + bump, 1.0 - 0.20 * sit - bump, 1.0 + 0.10 * sit + bump) * maxf(1.0 - go, 0.001))
		# The flinch has just set where it is this frame (jobs step in the order they were made).
		var thrown: Vector3 = f.position - home if f.has_meta(&"fx_rest") else Vector3.ZERO
		f.position = home + Vector3(thrown.x, tall * 0.35 * go, thrown.z)
		f.visible = u < 1.0
		if u >= 1.0:
			f.rotation.z = turn
			f.position = home)
	_shine(figure, Color(1.0, 0.9, 0.62), FAINT_TIME, func(m: ShaderMaterial, u: float) -> void:
		m.set_shader_parameter(&"rim", smoothstep(0.02, 0.14, u))
		m.set_shader_parameter(&"level", smoothstep(0.10, 0.2, u))
		m.set_shader_parameter(&"climb", lerpf(-0.1, 1.4, smoothstep(0.12, 0.62, u))))
	var camera: FightCamera = get_viewport().get_camera_3d() as FightCamera if is_inside_tree() else null
	if camera != null and camera.shot_name == "wide":
		camera.lean(home + Vector3(0.0, tall * 0.5, 0.0), 11.0, 1.6, 0.35, 0.60, 0.6)
	_kick_dust(home, Vector3.ZERO, 12, FAINT_TIME * 0.40)
	# Its light winds up round it and goes as it does.
	for k: int in 3:
		_spiral(home, tall * 0.95, "gold", 0.62, TAU * k / 3.0, 0.56, FAINT_TIME * 0.18)
	# A flower of light opens where it stood, and closes: a kind goodbye.
	_mark(Vector3(home.x, PAD_GROUND, home.z), "gold", tall * 1.0, 0.70, func(m: ShaderMaterial, u: float) -> void:
		m.set_shader_parameter(&"radius", lerpf(0.35, 0.92, 1.0 - pow(1.0 - u, 3.0)))
		m.set_shader_parameter(&"fade", smoothstep(0.0, 0.15, u) * (1.0 - smoothstep(0.5, 1.0, u)))
	, {"petals": 6.0, "patch": 0.8, "ring": 0.0, "additive": 0.6, "gain": 0.4}, FAINT_TIME * 0.62)
	_card(home + Vector3(0.0, tall * 0.5, 0.0), "gold", "disc", tall * 0.8, tall * 2.0, 0.9, {"additive": 1.0, "gain": 0.4, "cool": 0.2, "break_from": 0.0, "melt": 1.0, "fade": 0.55}, 0.0, FAINT_TIME * 0.45)
	_light(home + Vector3(0.0, tall * 0.6, 0.5), "gold", 2.6, 4.0, 1.0, FAINT_TIME * 0.45)
	_puff("gold", home + Vector3(0.0, tall * 0.35, 0.0), {"shape": "star", "amount": 5, "life": 1.0, "size": 0.36, "ring": tall * 0.42, "dir": Vector3.UP, "spread": 38.0,
		"speed": [0.8, 1.9], "burst": 0.7, "sizes": "hold"}, FAINT_TIME * 0.62)
	_puff("gold", home + Vector3(0.0, tall * 0.4, 0.0), {"cell": "sparks", "amount": 14, "life": 1.0, "size": 0.30, "reach": tall * 0.55, "dir": Vector3.UP,
		"spread": 35.0, "speed": [0.5, 1.6], "burst": 0.6, "look": {"additive": 0.8, "gain": 1.2}}, FAINT_TIME * 0.66)


## A titan let go: it turns away and runs off along `away`, getting smaller, and is gone.
func run_off(figure: TitanFigure, away: Vector3) -> void:
	dizzy(figure, false)
	var from: Vector3 = rest_of(figure)
	figure.rotation.y = atan2(away.x, away.z)
	for k: int in 3:
		_kick_dust(from + away * 0.6 * k, -away, 6, RUN_TIME * 0.24 * k)
	_act_on(figure, RUN_TIME, func(f: TitanFigure, u: float) -> void:
		var go: float = ease(u, 1.8)
		f.position = from + away * 3.0 * go + Vector3(0.0, absf(sin(u * TAU * 2.0)) * 0.15, 0.0)
		grow(f, Vector3.ONE * maxf(1.0 - go, 0.001))
		f.visible = u < 1.0
	)


## Dizzy stars going round a figure's head (on), or gone (off).
func dizzy(figure: TitanFigure, on: bool) -> void:
	if not on:
		if _dizzy.has(figure):
			var old: Node3D = _dizzy[figure]
			if is_instance_valid(old):
				old.queue_free()
			_dizzy.erase(figure)
		return
	if _dizzy.has(figure) or not is_instance_valid(figure):
		return
	var stars := Node3D.new()
	stars.name = "DizzyStars"
	# Chubby gold stars and a wisp of their path, tilted like a crooked halo.
	var gold: ShaderMaterial = FxKit.shared("fx_shape", "gold", {"gain": 0.5})
	var wide: float = figure.height * 0.42
	for k: int in 4:
		var one: MeshInstance3D = FxKit.piece(FxKit.shape("star"), gold)
		var a: float = TAU * k / 4.0
		one.position = Vector3(cos(a) * wide, 0.07 * sin(a * 2.0), sin(a) * wide)
		one.scale = Vector3.ONE * (0.46 if k % 2 == 0 else 0.34)
		one.rotation = Vector3(-0.35, 0.35 * sin(a), 0.4 * cos(a))  # to the camera, each a little askew
		stars.add_child(one)
	var points := PackedVector3Array()
	var radii := PackedFloat32Array()
	for i: int in 33:
		var a: float = TAU * i / 32.0
		points.append(Vector3(cos(a) * wide, 0.07 * sin(a * 2.0), sin(a) * wide))
		radii.append(0.014)
	stars.add_child(FxKit.piece(FxKit.tube(points, radii, 5), FxKit.shared("fx_flow", "gold", {"additive": 0.5, "body": 0.2, "soft": 0.2, "tile": Vector2(1.0, 3.0)})))
	# Over its head, in the figure's own space (its scale is the model's: undo it).
	stars.position = figure.position + Vector3(0.0, figure.height * DIZZY_HIGH, 0.0)
	stars.basis = _halo_turn()
	add_child(stars)
	_dizzy[figure] = stars


## A crooked halo, tipped to the camera and rocking: a ring of stars, never a flat row.
func _halo_turn() -> Basis:
	return Basis(Vector3.RIGHT, 0.42) * Basis(Vector3.BACK, 0.20 * sin(_clock * 2.6)) * Basis(Vector3.UP, _clock * 3.4)


func is_dizzy(figure: TitanFigure) -> bool:
	return _dizzy.has(figure)


## Frees `node` after `seconds` of the fight's clock (its particles finish first).
func _later_free(node: Node, seconds: float) -> void:
	_job(seconds, func(_u: float) -> void: pass, 0.0, func() -> void:
		if is_instance_valid(node):
			node.queue_free())


# --- the anime moves -------------------------------------------------

## A move of `move_type` from `from` to `to` that lands after `time` s: it gathers at the attacker,
## then goes its type's own way: a breath of fire, a water jet, vines out of the ground, lightning, a
## spiral of stars. `then` runs as it lands (where the impact goes, which bursts in the same type).
## Counts as a shot on its way (shot_flying) until then.
func move(move_type: String, from: Vector3, to: Vector3, time: float = MOVE_TIME, then: Callable = Callable()) -> void:
	var kind: String = move_type if FxKit.PAINT.has(move_type) else ""
	var way: Vector3 = (to - from).normalized()
	# It leaves in front of the attacker's face, and lands on the target's near side.
	var start: Vector3 = from + way * 0.62 - Vector3(0.0, 0.02, 0.0)
	var end: Vector3 = to - way * 0.30
	var gather: float = time * GATHER
	_card(start, kind, "flash", 0.3, 1.3, gather + 0.10, {"additive": 0.55, "gain": 1.6}, 0.4)
	_card(start, kind, "disc", 1.6, 0.5, gather + 0.05, {"additive": 1.0, "gain": 0.8, "cool": 0.0})
	_light(start.lerp(end, 0.35) + Vector3(0.0, 0.5, 0.4), kind, 2.8, 5.0, time + 0.15, gather * 0.6)
	match kind:
		"fire":
			_fire_way(start, end, gather, time)
		"water":
			_water_way(start, end, gather, time)
		"nature":
			_vine_way(from, end, gather, time)
		"storm":
			_storm_way(start, end, gather, time)
		"cosmic":
			_star_way(start, end, gather, time)
		_:
			_orb(start, end, gather, time, kind, 0.24)
	# They fly with it and burst off the target with it.
	var riders: Array[String] = _riders.duplicate()
	var pace: float = start.distance_to(end) / (time - gather)
	for rider: String in riders:
		_puff(rider, start, {"name": "Rider", "cell": "mote", "amount": 24, "life": 0.55, "size": 0.32, "reach": 0.30, "dir": way, "spread": 9.0,
			"speed": [pace * 0.55, pace], "look": _rider_look(rider)}, gather, time - gather)
		if rider == "nightglow":
			_puff("nightdust", start, {"name": "Rider", "cell": "disc", "amount": 16, "life": 0.5, "size": 1.0, "reach": 0.25, "dir": way, "spread": 7.0, "sizes": "grow",
				"speed": [pace * 0.5, pace * 0.95], "look": NIGHT_SMOKE}, gather, time - gather)
	_riders.clear()
	_flying += 1
	_act(time, func(_u: float) -> void: pass, 0.0, func() -> void:
		_flying -= 1
		for rider: String in riders:
			_puff(rider, end, {"name": "Rider", "cell": "mote", "amount": 22, "life": 1.0, "size": 0.30, "reach": 0.4, "dir": Vector3.UP, "spread": 100.0, "speed": [1.0, 3.4], "damp": 2.2,
				"look": _rider_look(rider)})
			if rider == "nightglow":
				_puff("nightdust", _behind(end, 0.6), {"name": "Rider", "cell": "disc", "amount": 9, "life": 0.9, "size": 1.3, "reach": 0.4, "spread": 180.0, "speed": [0.5, 1.6], "damp": 1.5, "sizes": "grow",
					"look": NIGHT_SMOKE})
		_lands(kind, from, then))


## Runs `then` as a move of `kind` lands: the flinch and the impact it asks for know the type.
func _lands(kind: String, from: Vector3, then: Callable) -> void:
	_landing = kind
	_landing_from = from
	if then.is_valid():
		then.call()
	_landing = "-"


## A plain strike: `figure` crouches back, lunges most of the way to `to`, `then` runs as it hits,
## and it hops back home.
func dash(figure: TitanFigure, to: Vector3, then: Callable = Callable()) -> void:
	var home: Vector3 = rest_of(figure)
	var flat: Vector3 = Vector3(to.x - home.x, 0.0, to.z - home.z)
	var reach: Vector3 = home + flat * 0.62
	var back: Vector3 = home - flat.normalized() * 0.22
	_flying += 1
	_act_away(figure, DASH_TIME, func(f: TitanFigure, u: float) -> void:
		if u < CROUCH:
			var c: float = sin(u / CROUCH * PI * 0.5)
			f.position = home.lerp(back, c)
			press(f, c)
		else:
			var g: float = (u - CROUCH) / (1.0 - CROUCH)
			f.position = back.lerp(reach, g * g) + Vector3(0.0, sin(g * PI) * 0.22, 0.0)
			# Out of the crouch, long and with its legs drawn up, and whole again as it hits.
			press(f, 1.0 - smoothstep(0.0, 0.45, g) - 0.55 * sin(smoothstep(0.1, 1.0, g) * PI), 0.20 * sin(g * PI)))
	land(figure, 0.45, DASH_TIME)
	var from: Vector3 = chest(figure)
	_job(DASH_TIME, func(_u: float) -> void: pass, 0.0, func() -> void:
		_flying -= 1
		_lands("", from, then))
	_act_away(figure, DASH_BACK, func(f: TitanFigure, u: float) -> void:
		var g: float = 1.0 - pow(1.0 - u, 2.0)
		f.position = reach.lerp(home, g) + Vector3(0.0, sin(minf(u / 0.8, 1.0) * PI) * 0.34, 0.0)
		press(f, -0.5 * sin(smoothstep(0.0, 0.8, u) * PI))
	, DASH_TIME + HIT_HOLD + 0.03)
	var down: float = DASH_TIME + HIT_HOLD + 0.03 + DASH_BACK * 0.8
	land(figure, 1.0, down)
	_kick_dust(home, Vector3.ZERO, 7, down)
	var camera: FightCamera = get_viewport().get_camera_3d() as FightCamera if is_inside_tree() else null
	if camera != null and camera.shot_name == "wide":
		camera.lean(to + Vector3(0.0, 0.6, 0.0), 10.0, 1.0, DASH_TIME)
	_kick_dust(home, -flat.normalized(), 9, DASH_TIME * CROUCH)
	_puff("", from, {"name": "Streak", "cell": "streak", "amount": 16, "life": 0.28, "size": 0.15, "long": 6.0, "along": true, "dir": flat.normalized(),
		"spread": 5.0, "speed": [5.0, 9.0], "reach": figure.height * 0.36, "sizes": "shrink", "look": {"additive": 0.5}}, DASH_TIME * CROUCH)


# --- how each type flies ------------------------------------------------------------------------

## A breath of flame: licks that swell and cool as they go, a rolling heart of fire at their head,
## embers and a little smoke left behind, and its glow along the ground.
func _fire_way(from: Vector3, to: Vector3, gather: float, time: float) -> void:
	var way: Vector3 = to - from
	var fly: float = time - gather
	var life: float = fly * 1.15
	var speed: float = way.length() / fly
	# A warm glowing body under the licks: they are drawn on light, not on the meadow.
	_puff("fire", from, {"name": "Heat", "cell": "disc", "amount": 9, "life": life, "size": 1.15, "dir": way.normalized(), "spread": 4.0,
		"speed": [speed * 0.75, speed * 1.0], "sizes": "grow", "look": {"additive": 0.6, "gain": 0.5, "cool": 0.35, "melt": 1.0, "break_from": 0.3, "fade": 0.34, "pulse": 1.0,
		"core": Color("ffd070"), "mid": Color("ff8a1e"), "edge": Color("f0501a")}}, gather * 0.7, fly * 0.95)
	_puff("fire", from, {"name": "Stream", "cell": "flame", "amount": 46, "life": life, "size": 0.66, "long": 1.35, "along": true, "dir": way.normalized(),
		"spread": 7.0, "speed": [speed * 0.75, speed * 1.02], "reach": 0.08, "sizes": "grow",
		"look": {"additive": 0.25, "gain": 1.3, "cool": 0.55, "break_from": 0.35, "pulse": 1.0}}, gather * 0.7, fly * 0.95)
	_puff("fire", from + way * 0.4, {"cell": "mote", "amount": 20, "life": 0.9, "size": 0.17, "reach": 0.7, "dir": way.normalized() + Vector3.UP, "spread": 50.0,
		"speed": [0.8, 2.4], "gravity": 0.8, "burst": 0.4, "look": EMBER}, gather + fly * 0.3)
	_orb(from, to, gather, time, "fire", 0.20)
	_mark(from.lerp(to, 0.5), "fire", way.length() * 0.62, time + 0.35, func(m: ShaderMaterial, u: float) -> void:
		m.set_shader_parameter(&"fade", 0.40 * sin(u * PI))
	, {"ring": 0.0, "patch": 1.0, "radius": 1.0, "additive": 0.9, "gain": 0.0})


## A jet of water: a thick rope of it with a bright net of light running along, two strands winding
## round it, and beads and spray thrown off.
func _water_way(from: Vector3, to: Vector3, gather: float, time: float) -> void:
	var way: Vector3 = to - from
	var fly: float = time - gather
	var across: Vector3 = way.cross(Vector3.UP).normalized()
	var up: Vector3 = across.cross(way).normalized()
	var points := PackedVector3Array()
	var radii := PackedFloat32Array()
	var strands: Array[PackedVector3Array] = [PackedVector3Array(), PackedVector3Array()]
	var thin := PackedFloat32Array()
	for i: int in 29:
		var v: float = i / 28.0
		var p: Vector3 = from + way * v + Vector3(0.0, sin(v * PI) * 0.16, 0.0)
		points.append(p)
		radii.append(lerpf(0.10, 0.21, v) * (1.0 + 0.12 * sin(v * 19.0)))
		for k: int in 2:
			var a: float = v * TAU * 1.25 + PI * k
			strands[k].append(p + (across * cos(a) + up * sin(a)) * lerpf(0.14, 0.34, v))
		thin.append(0.045 + 0.03 * v)
	var ropes: Array[MeshInstance3D] = [_tube("Beam", points, radii, "water", {"net": 0.45, "body": 0.94, "soft": 0.25, "additive": 0.12, "gain": 0.9,
		"tile": Vector2(2.0, 3.0), "flow": Vector2(0.3, 5.0), "wobble": 0.018, "rim": 0.55, "runs": 0.8, "pulse": 1.0, "mid": Color("3fb0ff"), "edge": Color("1450d0")}),
		_tube_glow(points, radii, "water", 2.3, 0.6)]
	for k: int in 2:
		ropes.append(_tube("Strand", strands[k], thin, "water", {"body": 1.0, "soft": 0.2, "additive": 0.2, "gain": 0.9, "tile": Vector2(1.0, 4.0), "flow": Vector2(0.0, 5.0), "runs": 0.8}))
	_job(time + 0.32, func(u: float) -> void:
		var t: float = u * (time + 0.32) - gather
		for rope: MeshInstance3D in ropes:
			_tune(rope, &"head", clampf(t / fly, 0.0, 1.0) * 1.05)
			_tune(rope, &"tail", clampf((t - fly * 0.85) / 0.42, 0.0, 1.1))
	, 0.0, func() -> void:
		for rope: MeshInstance3D in ropes:
			rope.queue_free())
	var speed: float = way.length() / fly
	_puff("water", from, {"name": "Stream", "shape": "droplet", "amount": 26, "life": fly * 1.2, "size": 0.13, "along": true, "dir": way.normalized(), "spread": 10.0,
		"speed": [speed * 0.7, speed], "gravity": -2.0, "sizes": "hold"}, gather, fly * 0.9)
	_puff("mist", from + way * 0.2, {"cell": "puff", "amount": 14, "life": 0.5, "size": 0.34, "dir": way.normalized(), "spread": 14.0, "speed": [speed * 0.3, speed * 0.8],
		"sizes": "grow", "spin": 40.0, "look": {"melt": 1.0, "shade": 0.4, "additive": 0.55, "gain": 0.0, "break_from": 0.0, "fade": 0.55}}, gather, fly * 0.8)


## Vines burst from the ground in front of the attacker, arc over and whip down on the target,
## leaves opening along them; then they draw back into the earth.
func _vine_way(from: Vector3, to: Vector3, gather: float, time: float) -> void:
	var flat: Vector3 = Vector3(to.x - from.x, 0.0, to.z - from.z)
	var ahead: Vector3 = flat.normalized()
	var across: Vector3 = ahead.cross(Vector3.UP)
	var high: float = maxf(from.y - to.y, 0.0)
	var strike: float = time - gather * 0.4
	for v: int in 3:
		var root: Vector3 = Vector3(from.x, PAD_GROUND - 0.12, from.z) + ahead * (0.95 + 0.12 * v) + across * (v - 1) * 0.42
		var points := PackedVector3Array()
		var radii := PackedFloat32Array()
		var lift: float = [1.35, 1.95, 1.55][v] + high
		var land: Vector3 = to + Vector3(0.0, [-0.10, 0.18, -0.02][v], 0.0) + across * (v - 1) * 0.16
		for i: int in 41:
			var t: float = i / 40.0
			var p: Vector3 = root.lerp(land, t * t * (3.0 - 2.0 * t) * 0.65 + t * 0.35)
			p.y = lerpf(root.y, land.y, t) + sin(pow(t, 0.8) * PI) * lift * 0.72
			p += across * (sin(t * PI) * (v - 1) * 0.55 + sin(t * 9.0 + v * 2.0) * 0.17 * (0.3 + t) * (1.0 - t * t))
			points.append(p)
			radii.append(lerpf(0.090, 0.006, pow(t, 1.35)) * (1.0 + 0.10 * sin(t * 40.0)))
		var m: ShaderMaterial = FxKit.material("fx_vine", "nature", {"bark": 0.30, "head": 0.0, "gain": 0.0, "runs": 0.95, "core": Color("c4e858"), "mid": Color("6db52e"), "edge": Color("1f5c22")})
		var vine: MeshInstance3D = FxKit.piece(FxKit.tube(points, radii), m)
		vine.name = "Vine"
		add_child(vine)
		var sprigs: Array[MeshInstance3D] = []
		for k: int in 6:
			var sprig: MeshInstance3D = FxKit.piece(FxKit.shape("vine_leafpair"), FxKit.shared("fx_shape", "nature", {"gain": 0.2}))
			var at: int = 5 + k * 6
			sprig.position = points[at]
			sprig.basis = Basis.looking_at((points[at + 1] - points[at - 1]).normalized(), Vector3.UP).rotated((points[at + 1] - points[at - 1]).normalized(), k * 2.1 + v)
			sprig.scale = Vector3.ONE * 0.001
			vine.add_child(sprig)
			sprigs.append(sprig)
		var delay: float = 0.03 * v
		var away: float = 0.42
		_job(time + away, func(u: float) -> void:
			var t: float = u * (time + away)
			# Out of the ground fast, a hang at the top, then the whip.
			var g: float = clampf((t - gather * 0.4 - delay) / (strike - delay), 0.0, 1.0)
			var head: float = 0.50 * (1.0 - pow(1.0 - minf(g / 0.55, 1.0), 2.0)) + 0.50 * pow(clampf((g - 0.40) / 0.60, 0.0, 1.0), 1.35)
			var gone: float = smoothstep(time + 0.10, time + away, t)
			m.set_shader_parameter(&"head", head * (1.0 - gone))
			for k: int in sprigs.size():
				var here: float = (5 + k * 6) / 40.0
				var open: float = FightScreenFx._back_out(clampf((head * (1.0 - gone) - here) / 0.10, 0.0, 1.0))
				sprigs[k].scale = Vector3.ONE * maxf(open * (0.46 - 0.035 * k), 0.001)
		, 0.0, func() -> void: vine.queue_free())
		_puff("earth", root + Vector3(0.0, 0.15, 0.0), {"shape": ["rock_a", "rock_b", "rock_c"][v], "amount": 6, "life": 0.6, "size": 0.13, "dir": Vector3.UP, "spread": 42.0,
			"speed": [1.4, 3.0], "gravity": -7.0, "sizes": "hold"}, gather * 0.3 + delay)
		_kick_dust(root + Vector3(0.0, 0.1, 0.0), Vector3.ZERO, 5, gather * 0.3 + delay)
	_leaves(from.lerp(to, 0.72) + Vector3(0.0, 0.6, 0.0), "nature", 20, 2.6, ahead, time * 0.45)


## Leaves (and a few petals) thrown out from `at`, tumbling down.
func _leaves(at: Vector3, kind: String, amount: int, speed: float, way: Vector3 = Vector3.UP, wait: float = 0.0) -> void:
	_puff(kind, at, {"name": "Leaves", "shape": "leaf", "amount": amount, "life": 1.1, "size": 0.24, "dir": way + Vector3.UP * 0.4, "spread": 70.0, "reach": 0.25,
		"speed": [speed * 0.4, speed], "damp": 1.6, "gravity": -2.2, "spin": 420.0, "sizes": "hold"}, wait)


## Lightning: charge crackles round the attacker, a bolt leaps across, jumping from shape to shape
## with forks off it, and the sky answers it on the target.
func _storm_way(from: Vector3, to: Vector3, gather: float, time: float) -> void:
	_crackle(from - (to - from).normalized() * 0.5, 0.55, gather + 0.12, 4)
	_bolt(from, to, gather, time + 0.16, (time - gather) * 0.55, 0.105, 4)
	# From the ground up it is one leap; from the sky it is the strike itself.
	if from.y < to.y + 2.0:
		_bolt(to + Vector3(0.5, 6.5, -0.3), to + Vector3(0.0, -0.3, 0.0), time - 0.05, 0.28, 0.05, 0.125, 4)


## One bolt from `from` to `to`, after `wait` for `last` s, all the way there `arrive` s after it starts,
## `thick` m wide at its root and drawn to a point, with `forks` off it. A new shape every few frames,
## thinning as it dies: it never blinks.
func _bolt(from: Vector3, to: Vector3, wait: float, last: float, arrive: float, thick: float, forks: int) -> void:
	var look: ShaderMaterial = _flows(FxKit.material("fx_bolt", "storm", {"gain": 0.9, "pulse": 1.0}))
	var bolt: MeshInstance3D = FxKit.piece(null, look)
	bolt.name = "Bolt"
	bolt.visible = false
	add_child(bolt)
	var shape_now: Array[int] = [-1]
	_job(last, func(u: float) -> void:
		var t: float = u * last
		bolt.visible = u < 1.0
		var die: float = 1.0 - smoothstep(0.5, 1.0, u)
		look.set_shader_parameter(&"fade", 0.35 + 0.65 * die)
		# It runs out fast (a frame at a time), then jumps now and then.
		var shape: int = int(t / 0.08) if t > arrive else -2 - int(t / 0.02)
		if shape == shape_now[0]:
			return
		shape_now[0] = shape
		var line: PackedVector3Array = _jagged(from, to, 17, 0.15, maxi(shape, 0) * 31 + 7)
		var reach: float = clampf((t + 0.02) / maxf(arrive, 0.01), 0.15, 1.0)
		line = _part(line, reach)
		var strips: Array = [[line, thick * (0.45 + 0.55 * die)]]
		for k: int in forks:
			var at: int = 3 + (k * 3 + maxi(shape, 0)) % 12
			if at >= line.size() - 1:
				continue
			var seed_at: int = maxi(shape, 0) * 5 + k * 2
			var off := Vector3(_rand(seed_at) - 0.5, _rand(seed_at + 1) * 0.9 - 0.55, _rand(seed_at + 2) - 0.5).normalized()
			var arm: PackedVector3Array = _jagged(line[at], line[at] + (off + (to - from).normalized() * 0.7) * (0.6 + 0.5 * _rand(seed_at + 3)), 6, 0.10, seed_at + 40)
			strips.append([arm, thick * 0.42 * die, true])
		bolt.mesh = _ribbon(strips)
	, wait, func() -> void: bolt.queue_free())


## The first `share` of a line.
static func _part(line: PackedVector3Array, share: float) -> PackedVector3Array:
	var end: float = share * (line.size() - 1)
	var out: PackedVector3Array = line.slice(0, floori(end) + 1)
	if end > floorf(end):
		out.append(line[floori(end)].lerp(line[ceili(end)], end - floorf(end)))
	return out


## Painted ribbons along lines, turned to the camera, all one mesh: `strips` are [points, width]. Each
## swells just after its root and draws to a point, a little uneven from kink to kink.
func _ribbon(strips: Array) -> ArrayMesh:
	var camera: Camera3D = get_viewport().get_camera_3d() if is_inside_tree() else null
	var eye: Vector3 = to_local(camera.global_position) if camera != null else Vector3(0.0, 3.0, 9.0)
	var verts := PackedVector3Array()
	var uvs := PackedVector2Array()
	var index := PackedInt32Array()
	for strip: Array in strips:
		var line: PackedVector3Array = strip[0]
		var last: int = line.size() - 1
		if last < 1:
			continue
		var along := PackedFloat32Array([0.0])
		for i: int in last:
			along.append(along[i] + line[i].distance_to(line[i + 1]))
		if along[last] < 0.01:
			continue
		# Which way each stretch runs across the screen, as a side to widen to; one that runs straight at
		# the eye takes its neighbour's.
		var sides := PackedVector3Array()
		for i: int in last:
			var seen: Vector3 = (eye - line[i]).normalized()
			var side: Vector3 = (line[i + 1] - line[i]).cross(seen)
			if side.length() < 0.2 * line[i].distance_to(line[i + 1]) and i > 0:
				side = sides[i - 1]
			sides.append(side.normalized())
		var first: int = verts.size()
		for i: int in line.size():
			var v: float = along[i] / along[last]
			var into: Vector3 = sides[maxi(i - 1, 0)]
			var out: Vector3 = sides[mini(i, last - 1)]
			# Close to the eye it stays a bolt, not a wall of light.
			var near: float = minf(eye.distance_to(line[i]) / 4.5, 1.0)
			# A branch (the strips after a bolt, all of a star) draws out to a needle point.
			var taper: float = pow(1.0 - v, 1.15 if strip.size() > 2 else 0.65)
			var wide: float = float(strip[1]) * 6.0 * near * minf(0.35 + v * 12.0, 1.0) * taper * (0.72 + 0.56 * _rand(i * 13 + int(line[0].x * 50.0)))
			if into.dot(out) > -0.25:
				# A kink shares one edge, reaching further out so the width holds.
				var mid: Vector3 = (into + out).normalized()
				mid /= maxf(mid.dot(into), 0.62)
				into = mid
				out = mid
			else:
				wide *= 0.4  # a sharp turn pinches to a point: no square ends stick out
			for side: Vector3 in [into, out]:  # a sharp one turns on the spot
				verts.append(line[i] - side * wide * 0.5)
				verts.append(line[i] + side * wide * 0.5)
				uvs.append(Vector2(0.0, v))
				uvs.append(Vector2(1.0, v))
		for n: int in range(first, verts.size() - 2, 2):
			index.append_array([n, n + 1, n + 2, n + 2, n + 1, n + 3])
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_INDEX] = index
	var mesh := ArrayMesh.new()
	if not index.is_empty():
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


## Small arcs that crawl round a body `reach` m wide at `at` for `time` s.
func _crackle(at: Vector3, reach: float, time: float, count: int, wait: float = 0.0) -> void:
	_arcs("Crackle", time, 0.10, wait, func(shape: int, u: float) -> Array:
		var strips: Array = []
		for k: int in count:
			var a: float = shape * 1.9 + k * TAU / count
			var b: float = a + 1.1
			var y: float = sin(shape * 2.7 + k * 1.9) * reach * 0.8
			strips.append([_jagged(at + Vector3(cos(a) * reach, y, sin(a) * reach), at + Vector3(cos(b) * reach * 1.15, y + 0.35 * sin(k * 3.0 + shape), sin(b) * reach * 1.15), 6, 0.12, shape * 13 + k),
				0.040 * (1.0 - u * 0.85), true])
		return strips)


## A star of forked lightning bursting from `at`: storm's own hit.
func _fork_star(at: Vector3, reach: float) -> void:
	_arcs("ForkStar", 0.30, 0.10, 0.0, func(shape: int, u: float) -> Array:
		var strips: Array = []
		for k: int in 6:
			var a: float = TAU * (k + 0.45 * _rand(shape * 7 + k)) / 6.0
			var far: float = reach * (0.65 + 0.5 * _rand(k * 3 + shape))
			var end: Vector3 = at + Vector3(cos(a) * far, sin(a) * far, 0.45 * (_rand(k + 9) - 0.3))
			end.y = maxf(end.y, PAD_GROUND + 0.05)
			strips.append([_jagged(at, end, 6, 0.10, shape * 11 + k * 5), 0.085 * (1.0 - u * 0.85), true])
		return strips)


## Lightning drawn by `strips_of` (shape number, 0..1) for `time` s, a new shape every `every` s.
func _arcs(name_of: String, time: float, every: float, wait: float, strips_of: Callable) -> void:
	var look: ShaderMaterial = _flows(FxKit.material("fx_bolt", "storm", {"gain": 0.7}))
	var arcs: MeshInstance3D = FxKit.piece(null, look)
	arcs.name = name_of
	add_child(arcs)
	var shape_now: Array[int] = [-1]
	_job(time, func(u: float) -> void:
		var shape: int = int(u * time / every)
		arcs.visible = u < 1.0
		look.set_shader_parameter(&"fade", 1.0 - smoothstep(0.5, 0.95, u))
		if shape != shape_now[0]:
			shape_now[0] = shape
			arcs.mesh = _ribbon(strips_of.call(shape, u))
	, wait, func() -> void: arcs.queue_free())


static func _jagged(from: Vector3, to: Vector3, steps: int, wild: float, shape: int) -> PackedVector3Array:
	var line := PackedVector3Array()
	var way: Vector3 = (to - from).normalized()
	var across: Vector3 = way.cross(Vector3.UP if absf(way.y) < 0.9 else Vector3.RIGHT).normalized()
	var over: Vector3 = way.cross(across)
	for i: int in steps + 1:
		var t: float = float(i) / steps
		var off: float = 0.0
		if i > 0 and i < steps:
			# Kinks of all sizes, unevenly spaced.
			t += (_rand(shape + i * 11 + 5) - 0.5) * 0.7 / steps
			off = wild * (0.35 + 1.1 * _rand(shape + i * 5 + 2))
		line.append(from.lerp(to, t) + across * off * (_rand(shape + i * 3) * 2.0 - 1.0) + over * off * (_rand(shape + i * 7 + 1) * 2.0 - 1.0))
	return line


static func _rand(n: int) -> float:
	return fposmod(sin(n * 12.9898) * 43758.5453, 1.0)


static func _thin(count: int, thick: float, end: float) -> PackedFloat32Array:
	var radii := PackedFloat32Array()
	for i: int in count:
		radii.append(thick * lerpf(1.0, end, float(i) / maxi(count - 1, 1)))
	return radii


## A cosmic move: a little night sky rolled into a ball, with chubby stars winding round its path,
## each drawing a ribbon of light.
func _star_way(from: Vector3, to: Vector3, gather: float, time: float) -> void:
	_orb(from, to, gather, time, "cosmic", 0.30)
	var dir: Vector3 = (to - from).normalized()
	var across: Vector3 = dir.cross(Vector3.UP).normalized()
	var up: Vector3 = across.cross(dir).normalized()
	var look: ShaderMaterial = FxKit.shared("fx_shape", "gold", {"gain": 0.6})
	var stars: Array[MeshInstance3D] = []
	var ribbons: Array[MeshInstance3D] = []
	var count: int = 5
	var path := func(v: float, k: int) -> Vector3:
		var a: float = v * TAU * 1.6 + TAU * k / count
		var r: float = 0.62 * pow(sin(clampf(v, 0.0, 1.0) * PI), 0.7)
		return from.lerp(to, v) + (across * cos(a) + up * sin(a)) * r + Vector3(0.0, sin(v * PI) * 0.3, 0.0)
	for k: int in count:
		var star: MeshInstance3D = FxKit.piece(FxKit.shape("star"), look)
		star.name = "Star"
		star.visible = false
		add_child(star)
		stars.append(star)
		var points := PackedVector3Array()
		for i: int in 65:
			points.append(path.call(i / 64.0, k))
		ribbons.append(_tube("Ribbon", points, _thin(65, 0.050, 0.8), "cosmic", {"additive": 0.45, "body": 0.9, "soft": 0.35, "gain": 1.0, "tile": Vector2(1.0, 2.0)}))
	_job(time + 0.2, func(u: float) -> void:
		var t: float = u * (time + 0.2) - gather * 0.5
		for k: int in count:
			var v: float = clampf(t / (time - gather * 0.5) * 1.10 - k * 0.025, 0.0, 1.0)
			stars[k].visible = v > 0.0 and v < 1.0
			stars[k].position = path.call(v, k)
			stars[k].rotation = Vector3(0.3, t * 9.0 + k, t * 5.0)
			stars[k].scale = Vector3.ONE * lerpf(0.16, 0.30, sin(v * PI))
			_tune(ribbons[k], &"head", v * 1.02)
			_tune(ribbons[k], &"tail", clampf(t / (time - gather * 0.5) * 1.35 - 0.42, 0.0, 1.1))
	, 0.0, func() -> void:
		for k: int in count:
			stars[k].queue_free()
			ribbons[k].queue_free())
	_puff("cosmic", from.lerp(to, 0.5), {"cell": "sparks", "amount": 22, "life": 0.8, "size": 0.20, "reach": 1.2, "dir": dir, "spread": 40.0, "speed": [0.3, 1.2],
		"burst": 0.3, "look": {"additive": 0.8, "gain": 1.4}}, gather)


## A rolling ball of `kind`'s paint flying the path in a low arc, swelling, with sparks behind it.
func _orb(from: Vector3, to: Vector3, gather: float, time: float, kind: String, radius: float) -> void:
	var m: ShaderMaterial = _flows(FxKit.material("fx_flow", kind, NIGHT if kind == "cosmic" else {"body": 1.0, "soft": 0.55, "additive": 0.15, "gain": 0.9, "ball": true, "rim": 0.35, "heart": 0.7, "pulse": 1.0}))
	var orb: MeshInstance3D = FxKit.piece(_sphere(radius, 20, 12), m)
	orb.name = "Shot"
	var halo: MeshInstance3D = _halo(orb, kind, radius * 6.4, 0.95)
	orb.visible = false
	add_child(orb)
	var way: Vector3 = (to - from).normalized()
	var trail: CPUParticles3D = FxKit.puffs(kind, {"cell": "sparks", "amount": 22, "life": 0.45, "size": 0.20, "reach": radius * 0.7, "speed": [0.2, 1.0], "once": false,
		"look": {"additive": 0.8, "gain": 1.2}})
	add_child(trail)
	var wrap: CPUParticles3D = null
	if kind == "fire":
		wrap = FxKit.puffs(kind, {"cell": "flame", "amount": 18, "life": 0.20, "size": 0.62, "long": 1.3, "along": true, "reach": radius * 0.6, "dir": -way, "spread": 32.0,
			"speed": [1.0, 3.0], "once": false, "look": {"additive": 0.15, "gain": 0.9, "cool": 0.35, "break_from": 0.4}})
		add_child(wrap)
	var fly: float = time - gather
	_job(fly, func(u: float) -> void:
		orb.visible = u < 1.0
		var v: float = lerpf(u, u * u, 0.4)
		orb.position = from.lerp(to, v) + Vector3(0.0, sin(v * PI) * 0.22, 0.0)
		# Stretched along its way; its v (top to bottom) runs from its front to its back.
		orb.basis = Basis.looking_at(way, Vector3.UP) * Basis(Vector3.RIGHT, -PI / 2.0)
		orb.scale = Vector3(1.0, 1.18, 1.0) * lerpf(0.55, 1.15, u)
		halo.scale = Vector3.ONE * radius * 5.8 * _beat()
		trail.position = orb.position
		trail.emitting = u < 0.95
		if wrap != null:
			wrap.position = orb.position
			wrap.emitting = u < 0.95
	, gather, func() -> void:
		orb.queue_free()
		if wrap != null:
			_later_free(wrap, 0.4)
		_later_free(trail, 0.7))


# --- how a hit lands ----------------------------------------------------------------------------

## The impact at `at`: the picture holds, a burst of light, a ring racing over the ground, a real
## light on everything near, and the type's own burst (of the move that is landing, or the one nearest
## `colour`). A big one (a super hit) is larger and has more of it.
func impact(at: Vector3, colour: Color, big: bool = false) -> void:
	var kind: String = _landing if _landing != "-" else FxKit.kind_of(colour)
	var slam: bool = _landing == "-"
	var size: float = 1.35 if big else 1.0
	_hold = maxf(_hold, HIT_HOLD)
	var way: Vector3 = Vector3(at.x - _landing_from.x, 0.0, at.z - _landing_from.z).normalized() if not slam else Vector3.UP
	var camera: FightCamera = get_viewport().get_camera_3d() as FightCamera if is_inside_tree() else null
	# On the side it was hit from and in front of the body, where the knock-back has it a moment later.
	var near: Vector3 = at - way * 0.12 if not slam else at
	if camera != null and not slam:
		near += (camera.global_position - at).normalized() * 0.38
	var feet := Vector3(at.x, PAD_GROUND, at.z)
	# Each type's own burst: rays for fire and a strike, a fan of leaves, a splash, forked light, a twinkle.
	match kind:
		"nature":
			_leaf_fan(near, size)
		"water":
			pass
		"storm":
			_fork_star(near, 1.05 * size)
			_card(near, kind, "disc", 0.42 * size, 0.70 * size, 0.18, {"additive": 0.7, "gain": 0.7, "cool": 0.0, "break_from": 0.5, "melt": 0.8})
			_card(near, kind, "glint", 1.0 * size, 1.6 * size, 0.15, {"additive": 0.8, "gain": 0.9, "cool": 0.0, "break_from": 0.0, "melt": 1.0}, 0.5)
		"cosmic":
			# Rays of violet light break out round it, from behind: its face stays clear.
			_night_touches(near - way * 0.30, way, size)
			_card(_behind(near, 0.75), kind, "flash", 1.3 * size, 3.4 * size, 0.24, {"additive": 0.25, "gain": 0.5, "cool": 0.35, "break_from": 0.2, "melt": 0.8, "core": Color("d9c2ff"), "mid": Color("9a66f5"), "edge": Color("5a30c8")}, 0.3, COSMIC_TOUCH)
		"":
			# A strike's flash bursts behind the body, on the side it was hit from: the titan itself is seen taking it.
			_card(_behind(at, 0.9) - way * 0.35, kind, "flash", 1.2 * size, 3.0 * size, 0.20, {"additive": 0.2, "gain": 1.0, "cool": 0.55, "break_from": 0.35}, _rand(int(_clock * 60.0)) * TAU)
		_:
			_card(near, kind, "flash", 0.6 * size, 1.3 * size, 0.20, {"additive": 0.2, "gain": 1.2, "cool": 0.55, "break_from": 0.35}, _rand(int(_clock * 60.0)) * TAU)
	if camera != null and camera.shot_name == "wide" and not slam:
		# A strike has no cutscene of its own: the camera comes closer for it.
		camera.lean(at, 14.0 if kind == "" else 11.0 if big else 9.0, 0.95, 0.10)
	_card(near if kind != "" else _behind(at, 0.8), kind, "disc", 1.0 * size, 2.4 * size, 0.30, {"additive": 1.0, "gain": 0.4, "cool": 0.3, "break_from": 0.0, "melt": 1.0, "fade": 0.12 if kind in PALE else 0.3})
	_light(near + Vector3(0.0, 0.9, 0.5), kind, (1.7 if kind in PALE else 3.6) * size, 5.5 * size, 0.55)
	_ring(feet, kind, 1.9 * size, 0.5)
	_puff(kind, near, {"cell": "streak", "amount": 8 if kind == "cosmic" else 26 if big else 16, "life": 0.38, "size": 0.12, "long": 5.5, "along": true, "speed": [3.0, 7.5 * size], "damp": 6.0,
		"dir": way + Vector3.UP * 0.4, "spread": 85.0, "sizes": "shrink", "look": {"additive": 0.55, "gain": 1.6}})
	match kind:
		"fire":
			_fire_lands(near, feet, size)
		"water":
			_water_lands(near, feet, size)
		"nature":
			_vine_lands(near, feet, size)
		"storm":
			_storm_lands(at, feet, size)
		"cosmic":
			_star_lands(near, feet, size)
		_:
			_strike_lands(near, feet, way, size)
	if slam and at.y < 0.6:
		_stones(feet, 14, size)


## A cosmic hit's contact: the ball of night sky, whole, pressed against the body at `at`; then it breaks open and a deep
## violet core is left hanging there for a moment, a star's glint in it.
func _night_touches(at: Vector3, way: Vector3, size: float) -> void:
	var m: ShaderMaterial = _flows(FxKit.material("fx_flow", "cosmic", NIGHT))
	var orb: MeshInstance3D = FxKit.piece(_sphere(0.34, 24, 14), m)
	orb.name = "Night"
	orb.position = at
	add_child(orb)
	# Behind the one it hit, too: its face stays clear.
	var halo: MeshInstance3D = _halo(self, "cosmic", 2.2, 0.95)
	halo.position = _behind(at, 1.1)
	var length: float = COSMIC_TOUCH + 0.30
	_job(length, func(u: float) -> void:
		var t: float = u * length
		orb.visible = u < 1.0
		halo.visible = orb.visible
		halo.scale = Vector3.ONE * 2.5 * _beat() * (1.0 if t < COSMIC_TOUCH else maxf(1.0 - pow((t - COSMIC_TOUCH) / 0.30, 2.2), 0.001))
		if t < COSMIC_TOUCH:
			# Pressed flat against what it hit.
			var press: float = sin(t / COSMIC_TOUCH * PI * 0.5)
			orb.basis = Basis.looking_at(way if way.length_squared() > 0.01 and absf(way.y) < 0.9 else Vector3.RIGHT, Vector3.UP)
			orb.scale = Vector3(1.0 + 0.08 * press, 1.0 + 0.08 * press, 1.0 - 0.16 * press)
			return
		# Its light is gone out of it: the core, shrinking to nothing.
		var k: float = (t - COSMIC_TOUCH) / 0.30
		m.set_shader_parameter(&"core", Color("a878ff"))
		m.set_shader_parameter(&"mid", Color("4a1fb0"))
		m.set_shader_parameter(&"edge", Color("1c0a55"))
		orb.scale = Vector3.ONE * maxf(lerpf(0.95, 0.0, pow(k, 2.2)), 0.001)
	, 0.0, func() -> void:
		orb.queue_free()
		halo.queue_free())
	_card(at + (_behind(at, -0.45) - at), "cosmic", "glint", 0.5 * size, 1.1 * size, 0.22, {"melt": 1.0, "fade": 0.9, "additive": 0.6, "gain": 0.8, "cool": 0.0, "break_from": 0.6}, 0.2, COSMIC_TOUCH)


## `deep` m behind `at` as the camera sees it.
func _behind(at: Vector3, deep: float) -> Vector3:
	var camera: Camera3D = get_viewport().get_camera_3d() if is_inside_tree() else null
	return at - (camera.global_position - at).normalized() * deep if camera != null else at


## Leaves and petals flung out in a fan round `at`, then gone on the wind: nature's own hit.
func _leaf_fan(at: Vector3, size: float) -> void:
	var fan := Node3D.new()
	fan.name = "LeafFan"
	fan.position = at
	add_child(fan)
	var leaves: Array[MeshInstance3D] = []
	for k: int in 14:
		var petal: bool = k % 2 == 1
		var leaf: MeshInstance3D = FxKit.piece(FxKit.shape("petal" if petal else "leaf"),
			FxKit.shared("fx_shape", "nature", {"mid": Color("ff9ac4"), "edge": Color("d85a94"), "core": Color("fff0f4")} if petal else {"gain": 0.3}))
		leaf.rotation = Vector3(0.0, 0.0, TAU * k / 14.0)
		fan.add_child(leaf)
		leaves.append(leaf)
	_job(0.42, func(u: float) -> void:
		fan.visible = u < 1.0
		var go: float = 1.0 - pow(1.0 - u, 3.0)
		fan.rotation.z = go * 0.7
		for k: int in leaves.size():
			var wide: float = (0.36 if k % 2 == 0 else 0.26) * size
			leaves[k].position = leaves[k].basis.y.normalized() * lerpf(0.10, 0.85 if k % 2 == 0 else 0.62, go) * size
			leaves[k].scale = Vector3.ONE * maxf(wide * minf(u * 7.0, 1.0) * (1.0 - smoothstep(0.55, 1.0, u)), 0.001)
	, 0.0, func() -> void: fan.queue_free())
	_card(at, "nature", "disc", 0.8 * size, 2.4 * size, 0.30, {"additive": 0.7, "gain": 0.5, "cool": 0.4, "break_from": 0.0, "melt": 1.0, "core": Color("e6ff9a"), "mid": Color("9be83c"), "edge": Color("4fb52a")})


func _stones(feet: Vector3, amount: int, size: float) -> void:
	for k: int in 3:
		_puff("earth", feet + Vector3(0.0, 0.1, 0.0), {"shape": ["rock_a", "rock_b", "rock_c"][k], "amount": maxi(amount / 3, 1), "life": 0.6, "size": 0.12 * size, "dir": Vector3.UP,
			"spread": 78.0, "speed": [1.4, 2.8 * size], "gravity": -9.0, "sizes": "hold", "ring": 0.8})
	_kick_dust(feet, Vector3.ZERO, 14)


## Fire blooms: licks leap up all round, embers rise, smoke rolls off, a scorch glows out.
func _fire_lands(at: Vector3, feet: Vector3, size: float) -> void:
	var tongue: Dictionary = {"cell": "flame", "long": 1.45, "upright": true, "rooted": true, "dir": Vector3.UP, "spread": 5.0, "speed": [0.0, 0.12], "sizes": "pop", "burst": 0.75,
		"look": {"additive": 0.15, "gain": 0.9, "cool": 0.45, "break_from": 0.45, "melt": 0.6, "ground": 0.02, "ground_soft": 0.30}}
	# Tall ones behind it and at its sides, a few low ones in front: it is always seen.
	for ring: Array in [[Vector3(0.0, 0.0, -0.75), 9, 0.85, 0.75], [Vector3(0.0, 0.0, 0.45), 4, 0.28, 0.85]]:
		var some: Dictionary = tongue.duplicate(true)
		some.merge({"amount": int(ring[1] * size), "size": ring[2] * size, "ring": ring[3] * size, "life": 0.66})
		_puff("fire", Vector3(feet.x, 0.02, feet.z) + ring[0], some)
	_puff("fire", at + Vector3(0.0, 0.1, -0.35), {"cell": "flame", "amount": 7, "life": 0.36, "size": 0.38 * size, "long": 1.3, "along": true, "speed": [1.6, 3.2], "damp": 4.0, "sizes": "pop",
		"look": {"additive": 0.2, "gain": 0.9, "cool": 0.7, "break_from": 0.3}})
	_puff("smoke", at + Vector3(0.0, 0.35, -0.7), {"cell": "puff", "amount": 6, "life": 1.2, "size": 0.95 * size, "reach": 0.45, "dir": Vector3.UP, "spread": 25.0, "speed": [0.5, 1.2], "damp": 0.6,
		"sizes": "grow", "spin": 25.0, "look": {"melt": 1.0, "fade": 0.62, "shade": 0.8, "additive": 0.0, "gain": 0.0, "break_from": 0.08}}, 0.12)
	_puff("fire", at, {"cell": "mote", "amount": int(26 * size), "life": 1.2, "size": 0.17, "reach": 0.5, "dir": Vector3.UP, "spread": 60.0, "speed": [0.8, 3.0], "damp": 1.0, "gravity": 0.9,
		"burst": 0.8, "look": EMBER})
	_mark(feet, "fire", 1.25 * size, 1.5, func(m: ShaderMaterial, u: float) -> void:
		m.set_shader_parameter(&"fade", minf(u * 12.0, 1.0) * pow(1.0 - u, 1.4))
	, {"ring": 0.0, "patch": 1.0, "radius": 0.95, "additive": 0.6, "gain": 0.4, "pulse": 1.0})


## Water breaks on it: a crown of it leaps up off the ground, beads rain down, ripples run out.
func _water_lands(at: Vector3, feet: Vector3, size: float) -> void:
	var m: ShaderMaterial = _flows(FxKit.material("fx_flow", "water", {"net": 0.10, "body": 0.70, "soft": 0.35, "rim": 0.25, "additive": 0.12, "gain": 0.45, "tile": Vector2(7.0, 0.7), "flow": Vector2(0.0, 1.5), "tear": 0.22}))
	var crown: MeshInstance3D = FxKit.piece(FxKit.shape("crown"), m)
	crown.name = "Crown"
	crown.position = feet
	crown.rotation.y = _rand(int(_clock * 60.0) + 3) * TAU
	add_child(crown)
	_job(0.6, func(u: float) -> void:
		var up: float = pow(sin(clampf(u / 0.9, 0.0, 1.0) * PI), 0.7)
		# Low round its feet: the painted splashes stand up behind it.
		crown.scale = Vector3(lerpf(0.55, 1.25, sqrt(u)), maxf(up * 0.40, 0.001), lerpf(0.55, 1.25, sqrt(u))) * size
		m.set_shader_parameter(&"tail", (u - 0.45) * 1.9 if u > 0.45 else -0.4)
		m.set_shader_parameter(&"head", 1.1)
	, 0.0, func() -> void: crown.queue_free())
	_card(at, "water", "splat", 0.6 * size, 1.55 * size, 0.30, {"additive": 0.25, "gain": 0.4, "shade": 0.3, "cool": 0.1, "break_from": 0.2, "melt": 0.7, "fade": 0.75}, 0.7)
	# Painted sheets of water leaping up behind it and at its sides, a few low ones before it.
	for ring: Array in [[Vector3(0.0, 0.0, -0.7), 6, 1.10, 0.75], [Vector3(0.0, 0.0, 0.5), 3, 0.34, 0.90]]:
		_puff("water", Vector3(feet.x, 0.02, feet.z) + ring[0], {"cell": "splash", "long": 1.25, "upright": true, "rooted": true, "amount": int(ring[1] * size), "life": 0.62, "size": ring[2] * size,
			"ring": ring[3] * size, "dir": Vector3.UP, "spread": 5.0, "speed": [0.0, 0.15], "sizes": "pop", "burst": 0.85,
			"look": {"additive": 0.2, "gain": 0.4, "shade": 0.3, "cool": 0.1, "melt": 0.7, "break_from": 0.35, "ground": 0.02, "ground_soft": 0.3}})
	var back: Vector3 = _behind(at, 1.0)
	_puff("water", back, {"shape": "droplet", "amount": int(26 * size), "life": 0.85, "size": 0.17, "along": true, "dir": Vector3.UP, "spread": 70.0, "speed": [2.0, 4.6], "gravity": -8.5, "sizes": "hold"})
	_puff("mist", back, {"cell": "puff", "amount": 12, "life": 0.8, "size": 0.65 * size, "reach": 0.3, "speed": [0.6, 1.8], "damp": 1.8, "sizes": "grow", "spin": 30.0,
		"look": {"melt": 1.0, "shade": 0.4, "additive": 0.15, "gain": 0.0, "break_from": 0.0, "fade": 0.8}})
	_puff("water", at + Vector3(0.0, 0.2, 0.0), {"cell": "bubble", "amount": 9, "life": 1.1, "size": 0.20, "reach": 0.5, "dir": Vector3.UP, "spread": 40.0, "speed": [0.5, 1.4], "damp": 0.8, "gravity": 0.4,
		"sizes": "hold", "look": {"additive": 0.3, "cool": 0.0, "break_from": 0.9}}, 0.08)
	_mark(feet, "water", 1.7 * size, 1.1, func(mark: ShaderMaterial, u: float) -> void:
		mark.set_shader_parameter(&"radius", lerpf(0.3, 1.0, sqrt(u)))
		mark.set_shader_parameter(&"fade", minf(u * 10.0, 1.0) * (1.0 - u))
	, {"ring": 0.5, "patch": 0.8, "ripples": 1.0, "width": 0.2, "additive": 0.25, "gain": 0.3})


## The vines' whip: two green cuts, leaves and petals thrown everywhere, earth jumping up.
func _vine_lands(at: Vector3, feet: Vector3, size: float) -> void:
	_cut(at, "nature", 1.15 * size, 0.6, 0.0)
	_leaves(at, "nature", int(20 * size), 4.2)
	_puff("cosmic", at, {"shape": "petal", "amount": 9, "life": 1.3, "size": 0.17, "speed": [1.2, 3.2], "damp": 1.8, "gravity": -1.6, "spin": 360.0, "dir": Vector3.UP, "spread": 80.0, "sizes": "hold",
		"look": {"mid": Color("ff9ac4"), "edge": Color("d85a94"), "core": Color("fff0f4")}})
	_kick_dust(feet, Vector3.ZERO, 10)
	_mark(feet, "nature", 1.6 * size, 1.0, func(m: ShaderMaterial, u: float) -> void:
		m.set_shader_parameter(&"radius", lerpf(0.4, 0.95, 1.0 - pow(1.0 - u, 3.0)))
		m.set_shader_parameter(&"fade", minf(u * 12.0, 1.0) * (1.0 - smoothstep(0.4, 1.0, u)))
	, {"petals": 7.0, "patch": 1.0, "ring": 0.0, "additive": 0.5, "gain": 0.6, "pulse": 1.0})


## Lightning grounds itself: arcs crawl over it, sparks skitter, the ground glows where it struck.
func _storm_lands(at: Vector3, feet: Vector3, size: float) -> void:
	_crackle(at, 0.56 * size, 0.42, 4)
	_puff("storm", feet + Vector3(0.0, 0.15, 0.0), {"cell": "streak", "amount": int(22 * size), "life": 0.55, "size": 0.09, "long": 4.0, "along": true, "dir": Vector3.UP, "spread": 75.0,
		"speed": [2.4, 5.0], "gravity": -9.0, "ring": 0.3, "sizes": "shrink", "look": {"additive": 0.6, "gain": 2.0}})
	_puff("storm", at, {"cell": "sparks", "amount": 14, "life": 0.7, "size": 0.32, "reach": 0.6, "speed": [0.2, 1.0], "burst": 0.4, "look": {"additive": 0.8, "gain": 1.6}})
	_kick_dust(feet, Vector3.ZERO, 8, 0.04)
	_mark(feet, "storm", 1.5 * size, 0.9, func(m: ShaderMaterial, u: float) -> void:
		m.set_shader_parameter(&"fade", minf(u * 14.0, 1.0) * pow(1.0 - u, 1.5))
	, {"ring": 0.0, "patch": 1.0, "radius": 0.95, "additive": 0.6, "gain": 0.6, "pulse": 1.0})


## Stars burst out of it and hang, twinkling, over a mark of light like a flower.
func _star_lands(at: Vector3, feet: Vector3, size: float) -> void:
	# From behind it and away: they fly out past its sides, few cross its face.
	var back: Vector3 = _behind(at, 1.1)
	var off: Vector3 = (back - at).normalized() if back != at else Vector3.UP
	_puff("gold", back, {"shape": "star", "amount": int(11 * size), "life": 1.1, "size": 0.29, "dir": off + Vector3.UP * 0.7, "spread": 88.0, "speed": [3.0, 5.2], "damp": 3.4, "gravity": -0.8, "spin": 300.0, "sizes": "hold", "look": {"gain": 0.6}})
	_puff("cosmic", back, {"cell": "sparks", "amount": int(18 * size), "life": 1.1, "size": 0.30, "reach": 0.5, "speed": [1.4, 3.8], "damp": 2.6, "burst": 0.8, "look": {"additive": 0.8, "gain": 1.0}})
	# A round, soft violet glow of night behind it, wider than it is: the pale stars and ring read against it.
	_card(back, "cosmic", "disc", 2.4 * size, 4.4 * size, 0.55, {"additive": 0.0, "gain": 0.0, "cool": 0.0, "break_from": 0.0, "melt": 1.0, "fade": 0.62, "ground_soft": 1.0,
		"core": Color("8d63ee"), "mid": Color("8d63ee"), "edge": Color("7a52e0")})
	_card(at, "cosmic", "bubble", 0.6 * size, 2.7 * size, 0.42, {"additive": 0.7, "gain": 0.6, "cool": 0.0, "break_from": 0.0, "melt": 1.0, "fade": 0.8, "core": Color("e4d2ff"), "mid": Color("a878ff"), "edge": Color("7a4fe0")}, 0.0, COSMIC_TOUCH)
	_mark(feet, "cosmic", 1.8 * size, 1.2, func(m: ShaderMaterial, u: float) -> void:
		m.set_shader_parameter(&"radius", lerpf(0.35, 0.95, 1.0 - pow(1.0 - u, 3.0)))
		m.set_shader_parameter(&"fade", minf(u * 10.0, 1.0) * (1.0 - smoothstep(0.45, 1.0, u)))
	, {"petals": 0.0, "patch": 0.7, "ring": 1.0, "ripples": 1.0, "width": 0.12, "additive": 0.6, "gain": 0.8, "pulse": 1.0})


## A plain strike: one bold painted sweep, a few stars knocked loose, dust and chips of earth.
func _strike_lands(at: Vector3, feet: Vector3, way: Vector3, size: float) -> void:
	# Beside the body, on the side it was hit from, never across its face.
	_cut(at - way * 0.62, "", 2.5 * size, -0.35 if way.x >= 0.0 else PI + 0.35, 0.0, {"mid": Color("ffcf4a"), "edge": Color("ff9a2c")})
	_puff("gold", at - way * 0.3, {"cell": "mote", "amount": 14, "life": 0.7, "size": 0.24, "dir": way + Vector3.UP * 0.5, "spread": 70.0, "speed": [1.4, 3.6], "damp": 2.5, "gravity": -1.5,
		"look": {"additive": 0.6, "gain": 1.3}})
	_puff("gold", _behind(at, 0.8), {"shape": "star", "amount": 8, "life": 0.9, "size": 0.30, "dir": way + Vector3.UP, "spread": 55.0, "speed": [1.8, 3.6], "gravity": -5.0, "sizes": "hold"})
	_puff("dust", at + Vector3(0.0, -0.3, -0.3), {"cell": "puff", "amount": 5, "life": 0.6, "size": 0.7 * size, "speed": [1.0, 2.6], "damp": 3.0, "sizes": "grow", "spin": 70.0,
		"look": {"melt": 1.0, "fade": 0.6, "shade": 0.7, "additive": 0.0, "gain": 0.0, "cool": 0.1, "break_from": 0.05}})
	_stones(feet, 4, 0.7 * size)


## A crescent swept through `at`, turned by `turn`.
func _cut(at: Vector3, kind: String, size: float, turn: float, wait: float, more: Dictionary = {}) -> void:
	var look: Dictionary = {"additive": 0.15, "gain": 1.6, "cool": 0.2, "break_from": 0.25}
	look.merge(more, true)
	_card(at, kind, "slash", size * 0.8, size * 1.1, 0.30, look, turn, wait)


## A flat ring that races out over the ground from `at` to `reach` m.
func shock_ring(at: Vector3, colour: Color, reach: float = 2.5, time: float = 0.4) -> void:
	_ring(at, FxKit.kind_of(colour), reach, time)


func _ring(at: Vector3, kind: String, reach: float, time: float, wait: float = 0.0) -> void:
	var ring: MeshInstance3D = _mark(at, kind, reach, time * 1.25, func(m: ShaderMaterial, u: float) -> void:
		m.set_shader_parameter(&"radius", lerpf(0.12, 0.97, 1.0 - pow(1.0 - u, 3.0)))
		m.set_shader_parameter(&"width", lerpf(0.22, 0.42, u))
		m.set_shader_parameter(&"fade", 1.0 - smoothstep(0.35, 1.0, u))
	, {"additive": 0.35, "gain": 0.8}, wait)
	ring.name = "ShockRing"


## Bits of a move's own kind bursting out from `at` (leaves for a green one, beads for water, flames
## for fire, stars for the night's), with sparks.
func spray(at: Vector3, colour: Color, amount: int = 40, speed: float = 5.0) -> void:
	var kind: String = FxKit.kind_of(colour)
	var some: int = maxi(amount / 3, 3)
	match kind:
		"nature":
			_leaves(at, kind, some, speed * 0.8)
		"water":
			_puff(kind, at, {"shape": "droplet", "amount": some, "life": 0.9, "size": 0.16, "along": true, "dir": Vector3.UP, "spread": 60.0, "speed": [speed * 0.4, speed * 0.8], "gravity": -8.0, "sizes": "hold"})
		"fire":
			_puff(kind, at, {"cell": "flame", "amount": some, "life": 0.5, "size": 0.6, "long": 1.35, "along": true, "speed": [speed * 0.25, speed * 0.6], "damp": 3.0,
				"look": {"additive": 0.2, "gain": 0.9, "cool": 0.7, "break_from": 0.3}})
		"cosmic":
			_puff("gold", at, {"shape": "star", "amount": some, "life": 1.0, "size": 0.22, "speed": [speed * 0.3, speed * 0.7], "damp": 2.5, "gravity": -1.0, "sizes": "hold"})
		"storm":
			_crackle(at, 0.6, 0.45, 5)
	var sparks: CPUParticles3D = _puff(kind, at, {"cell": "sparks", "amount": some * 2, "life": 0.8, "size": 0.24, "speed": [speed * 0.3, speed * 0.8], "damp": 2.0, "gravity": -2.0,
		"look": {"additive": 0.75, "gain": 1.4}})
	sparks.name = "Spray"


## A power move's charge: its own paint streams in to `at` for `time` s while a mark of light turns on
## the ground, the titan's outline takes on the colour, and its light grows on the grass. `who` it is, if told, adds
## its own: a dark titan's purple dust, the colours of both titans a fused one is made of (they ride along with its move).
func charge(at: Vector3, colour: Color, time: float, who: GameTitans.Titan = null) -> void:
	var kind: String = FxKit.kind_of(colour)
	var feet := Vector3(at.x, PAD_GROUND, at.z)
	_riders = _riders_of(who, kind)
	var body: TitanFigure = _figure_near(at)
	var wide: float = maxf(1.0, body.height * 0.75) if body != null else 1.0  # clear of a big one's sides
	for rider: String in _riders:
		_puff(rider, feet, {"name": "Rider", "cell": "mote", "amount": 26, "life": 1.0, "size": 0.32, "ring": wide, "dir": Vector3.UP, "spread": 12.0, "speed": [0.8, 2.6],
			"look": _rider_look(rider)}, 0.0, time * 0.9)
	_puff(kind, at, {"name": "Charge", "cell": "streak", "amount": 34, "life": 0.45, "size": 0.09, "long": 5.0, "along": true, "speed": [0.0, 0.0], "reach": 1.7, "sizes": "shrink",
		"look": {"additive": 0.6, "gain": 1.3}}, 0.0, time * 0.85).radial_accel_min = -26.0
	_puff(kind, feet, {"cell": "sparks", "amount": 24, "life": 0.8, "size": 0.24, "ring": 0.95, "dir": Vector3.UP, "spread": 10.0, "speed": [0.8, 2.4], "look": {"additive": 0.8, "gain": 1.4}}, 0.0, time * 0.9)
	match kind:
		"fire":
			_puff(kind, feet, {"cell": "flame", "amount": 14, "life": 0.5, "size": 0.42, "long": 1.4, "upright": true, "ring": 0.95, "dir": Vector3.UP, "spread": 8.0, "speed": [0.4, 1.2],
				"look": {"additive": 0.2, "gain": 0.8, "cool": 0.6, "break_from": 0.35}}, 0.0, time * 0.9)
		"water":
			_puff(kind, feet, {"shape": "droplet", "amount": 16, "life": 0.9, "size": 0.13, "ring": 1.0, "dir": Vector3.UP, "spread": 6.0, "speed": [0.7, 1.9], "sizes": "hold"}, 0.0, time * 0.9)
		"nature", "heal":
			_puff("nature", feet, {"shape": "leaf", "amount": 14, "life": 1.0, "size": 0.19, "ring": 1.0, "dir": Vector3.UP, "spread": 14.0, "speed": [0.7, 1.8], "spin": 360.0, "sizes": "hold"}, 0.0, time * 0.9)
		"storm":
			_crackle(at, 0.75, time, 5)
		"cosmic":
			_puff("gold", feet, {"shape": "star", "amount": 10, "life": 1.0, "size": 0.18, "ring": 1.0, "dir": Vector3.UP, "spread": 8.0, "speed": [0.6, 1.5], "sizes": "hold"}, 0.0, time * 0.9)
	_mark(feet, kind, 1.5, time + 0.25, func(m: ShaderMaterial, u: float) -> void:
		m.set_shader_parameter(&"radius", lerpf(0.98, 0.72, u))
		m.set_shader_parameter(&"fade", smoothstep(0.0, 0.2, u) * (1.0 - smoothstep(0.85, 1.0, u)))
	, {"petals": 6.0, "patch": 1.0, "ring": 0.8, "width": 0.12, "additive": 0.55, "gain": 1.0, "pulse": 1.0})
	if body != null:
		_shine(body, FxKit.paint(kind)[1], time + 0.2, func(m: ShaderMaterial, u: float) -> void:
			m.set_shader_parameter(&"rim", 0.62 * (0.75 + 0.25 * sin(u * time * 16.0)) * smoothstep(0.0, 0.5, u) * (1.0 - smoothstep(0.85, 1.0, u))))
	var light: WeakRef = weakref(_light(at + Vector3(0.0, 0.2, 0.8), kind, 0.0, 4.0, time + 0.1))
	_job(time, func(u: float) -> void:
		var lit: OmniLight3D = light.get_ref() as OmniLight3D
		if lit != null:
			lit.light_energy = 1.7 * u * u * (0.9 + 0.1 * sin(u * 50.0)))


## A rider's motes keep their own colour to the heart: beside the move's own light, white ones would say nothing.
static func _rider_look(rider: String) -> Dictionary:
	var paint: Array = FxKit.paint(rider)
	return {"additive": 0.4, "gain": 0.5, "cool": 0.3, "core": (paint[1] as Color).lerp(paint[0], 0.35)}


## The paints besides `kind` that `who` puts into its moves.
func _riders_of(who: GameTitans.Titan, kind: String) -> Array[String]:
	var out: Array[String] = []
	if who == null:
		return out
	if who.dark:
		out.append("nightglow")
	for id: String in who.fused_from:
		var half: GameTitans.Titan = GameTitans.of(self).get_titan(id)
		if half != null and half.type != kind and not half.type.is_empty() and not half.type in out:
			out.append(half.type)
	return out


## The light a titan comes out of its ball in: a column of it with ribbons winding up, a ring over
## the grass and a shower of sparks.
func arrival(at: Vector3, colour: Color) -> void:
	var kind: String = FxKit.kind_of(colour)
	var tube := CylinderMesh.new()
	tube.top_radius = 0.80
	tube.bottom_radius = 0.80
	tube.height = 5.0
	tube.radial_segments = 28
	tube.rings = 1
	tube.cap_top = false
	tube.cap_bottom = false
	var m: ShaderMaterial = _flows(FxKit.material("fx_flow", kind, {"body": 0.55, "soft": 1.0, "additive": 0.75, "gain": 0.8, "tile": Vector2(2.0, 0.35), "flow": Vector2(0.0, -1.6), "tear": 0.5}))
	m.set_shader_parameter(&"mid", (FxKit.paint(kind)[1] as Color).lerp(Color.WHITE, 0.35))
	var column: MeshInstance3D = FxKit.piece(tube, m)
	column.name = "Arrival"
	column.position = at + Vector3(0.0, 2.5, 0.0)
	add_child(column)
	_job(0.75, func(u: float) -> void:
		var w: float = 1.0 - pow(1.0 - u / 0.22, 3.0) if u < 0.22 else 1.0 - smoothstep(0.22, 1.0, u) * 0.75
		column.scale = Vector3(maxf(w, 0.01), 1.0, maxf(w, 0.01))
		# The cylinder's v runs from its top down: it fills from the ground and lifts away.
		m.set_shader_parameter(&"tail", lerpf(0.75, 0.10, minf(u * 5.0, 1.0)))
		m.set_shader_parameter(&"head", 1.05 - smoothstep(0.45, 1.0, u))
		m.set_shader_parameter(&"fade", 1.0 - smoothstep(0.6, 1.0, u))
	, 0.0, func() -> void: column.queue_free())
	for k: int in 2:
		_spiral(at, 1.7, kind, 0.7, PI * k, 0.55)
	shock_ring(at + Vector3(0.0, PAD_GROUND, 0.0), colour, 2.6, 0.5)
	_card(at + Vector3(0.0, 0.8, 0.0), "light", "disc", 1.0, 3.4, 0.4, {"additive": 1.0, "gain": 0.6, "cool": 0.2, "break_from": 0.0})
	_light(at + Vector3(0.0, 1.2, 0.6), kind, 7.0, 5.5, 0.8)
	_puff(kind, at + Vector3(0.0, 0.5, 0.0), {"cell": "sparks", "amount": 34, "life": 1.0, "size": 0.28, "reach": 0.4, "dir": Vector3.UP, "spread": 70.0, "speed": [1.2, 3.8], "damp": 1.6,
		"look": {"additive": 0.8, "gain": 1.4}})
	_kick_dust(at, Vector3.ZERO, 10)


# --- the Tamer Ball's moments --------------------------------------------------------------------

## Light, dust and stars for the ball beside us (BallThrow): it says what it is doing in `stage`. Only
## its own plain round flash is taken out of the picture: the painted light here is instead of it.
func _follow_ball() -> void:
	var throw: BallThrow = get_parent().get_node_or_null("BallThrow") as BallThrow if get_parent() != null else null
	if throw == null:
		return
	var now: String = throw.stage
	_light_ball(throw, now)
	if now == "flying" and is_instance_valid(_ball_trail):
		_ball_trail.position = throw.ball.position
	if now == "dropping" and not _ball_landed and throw.ball.position.y < throw.land_at.y + throw._half * 1.05:
		_ball_landed = true
		_kick_dust(throw.land_at, Vector3.ZERO, 9)
		_ring(throw.land_at + Vector3(0.0, PAD_GROUND, 0.0), "dust", 0.9, 0.35)
	if now == _ball_stage:
		return
	_ball_stage = now
	_ball_since = _clock
	var plain_flash: VisualInstance3D = throw.get_node_or_null("Flash") as VisualInstance3D
	if plain_flash != null:
		plain_flash.layers = 0
	var titan: TitanFigure = _figure_near(throw.land_at)
	match now:
		"flying":
			_ball_landed = false
			# A perfect catch game sends it off in gold. Not while the kid still winds up with it in its hand.
			var held: float = BallThrow.FLY * BallThrow.WIND_UP if throw.in_hand else 0.0
			_ball_trail = _puff("gold" if throw.golden else "water", throw.ball.position, {"cell": "sparks", "amount": 52 if throw.golden else 34, "life": 0.55, "size": 0.24, "reach": 0.16, "speed": [0.1, 0.6], "gravity": -0.6,
				"look": {"additive": 0.75, "gain": 1.3}}, held, BallThrow.FLY - held)
			# The camera closes in once the ball is on its way: the kid's hand is near the picture's edge.
			_job(held, func(_u: float) -> void: pass, 0.0, func() -> void:
				if is_instance_valid(throw) and _ball_stage == "flying":
					_look_at_throw(throw._hit_at(), THROW_LEAN, BallThrow.FLY * 0.9 - held))
		"taking in":
			_ball_titan = weakref(titan) if titan != null else null
			_ball_takes_in(throw, titan)
			_look_at_throw(throw._over().lerp(throw.land_at, 0.4), TAKE_IN_LEAN, 0.28)
		"rocking":
			var camera: FightCamera = get_viewport().get_camera_3d() as FightCamera
			if camera != null:
				# Closer and closer while everyone holds their breath.
				camera.lean(throw.land_at + Vector3(0.0, throw._half, 0.0), 19.0, BallThrow.ROCKS * BallThrow.ROCK_EVERY + BallThrow.OUTCOME_TIME, BallThrow.ROCKS * BallThrow.ROCK_EVERY, 0.82, 0.3)
			for k: int in BallThrow.ROCKS:
				_kick_dust(throw.land_at + Vector3(0.18 * (1 if k % 2 == 0 else -1), 0.0, 0.0), Vector3.ZERO, 5, k * BallThrow.ROCK_EVERY + 0.05)
				_card(throw.land_at + Vector3(0.0, throw._half, 0.05), "gold", "disc", 0.7, 1.7, 0.45, {"additive": 1.0, "gain": 0.3, "cool": 0.2, "break_from": 0.0, "melt": 1.0, "fade": 0.6 + 0.15 * k}, 0.0, k * BallThrow.ROCK_EVERY)
				_mark(throw.land_at, "light", 0.85, 0.42, func(m: ShaderMaterial, u: float) -> void:
					m.set_shader_parameter(&"radius", lerpf(0.35, 0.9, sqrt(u)))
					m.set_shader_parameter(&"fade", 0.8 * (1.0 - u))
				, {"width": 0.15, "additive": 0.6}, k * BallThrow.ROCK_EVERY)
		"caught":
			_ball_caught(throw)
		"breaking out":
			_job(0.0, func(_u: float) -> void: pass, BallThrow.OUTCOME_TIME * 0.3, func() -> void:
				if is_instance_valid(throw):
					_ball_opens(throw.land_at, throw._half))  # the open ball tumbles aside by itself (BallThrow)


## The light round the ball, behind it: it swells softly as it flies and falls, beats brighter and more golden with each
## rock (as its clasp does), and stands gold round a caught one.
func _light_ball(throw: BallThrow, now: String) -> void:
	var on: bool = now != "" and now != "waiting" and throw.ball.visible
	if not is_instance_valid(_ball_halo):
		if not on:
			return
		_ball_halo = _halo(self, "guard", 1.0, 0.0)
		_ball_halo.name = "BallHalo"
	_ball_halo.visible = on
	if not on:
		return
	var t: float = _clock - _ball_since if now == _ball_stage else 0.0
	var power: float = 0.5
	var gold: float = 1.0 if throw.golden or now == "caught" else 0.0
	match now:
		"rocking":
			var k: int = clampi(int(t / BallThrow.ROCK_EVERY), 0, BallThrow.ROCKS - 1)
			power = 0.34 + (0.28 + 0.08 * k) * exp(-4.0 * (t - k * BallThrow.ROCK_EVERY))
			gold = maxf(gold, 0.35 * k)
		"caught":
			power = 0.75 - 0.25 * minf(t / BallThrow.OUTCOME_TIME, 1.0)
		"breaking out":
			power = 0.35 + 0.35 * minf(t / (BallThrow.OUTCOME_TIME * BallThrow.STRAIN), 1.0)
	var blue: Array = FxKit.paint("water")
	var yellow: Array = FxKit.paint("gold")
	var mid: Color = (blue[1] as Color).lerp(yellow[1], gold)
	_tune(_ball_halo, &"mid", mid)
	_tune(_ball_halo, &"edge", mid.lerp((blue[2] as Color).lerp(yellow[2], gold), 0.6))
	_tune(_ball_halo, &"core", mid.lerp((blue[0] as Color).lerp(yellow[0], gold), 0.35))
	_tune(_ball_halo, &"fade", minf(power, 1.0))
	_ball_halo.position = _behind(throw.ball.position, 0.3)
	_ball_halo.scale = Vector3.ONE * BallThrow.SIZE * throw.ball.scale.y * (1.6 + 0.8 * power) * _beat()


## Turns the camera to `at` and closer (`how`: THROW_LEAN, TAKE_IN_LEAN) over `quick` s. It holds until the ball's next
## stage leans on from there.
func _look_at_throw(at: Vector3, how: Array[float], quick: float) -> void:
	var camera: FightCamera = get_viewport().get_camera_3d() as FightCamera
	if camera != null:
		camera.lean(at, how[0], BallThrow.THROW_TIME, quick, how[1], 0.3)


## The light gathers round the ball, where it hangs beside the titan: the titan stays in sight as it streams
## over (the stream itself is the ball's own, BallThrow). Nothing lies over the ball: its lid is seen to open and
## shut, and it is not taken for a guard's dome.
func _ball_takes_in(throw: BallThrow, titan: TitanFigure) -> void:
	var over: Vector3 = throw._over()
	var kind: String = "gold" if throw.golden else "guard"
	_card(throw._hit_at(), kind, "flash", 0.4, 1.7, 0.22, {"additive": 0.5, "gain": 1.2}, 0.3)
	_ring(throw.land_at, kind, 1.5, 0.35)
	if titan != null:
		# Glints fly off it to the ball for as long as it is drawn in.
		var way: Vector3 = over - chest(titan)
		_puff("guard", chest(titan), {"cell": "sparks", "amount": 40, "life": 0.34, "size": 0.24, "reach": titan.height * 0.32, "dir": way.normalized(), "spread": 10.0,
			"speed": [way.length() * 2.2, way.length() * 3.2], "look": {"additive": 0.8, "gain": 1.4}}, BallThrow.TAKE_IN * BallThrow.OPENS, BallThrow.TAKE_IN * (BallThrow.SHUTS - BallThrow.OPENS))
	for k: int in 2:
		_spiral(throw.land_at, 1.5, "guard", 0.5, PI * k, 0.5)
	_light(over + Vector3(0.0, 0.0, 0.5), "guard", 5.0, 4.0, BallThrow.TAKE_IN + 0.15)
	if titan == null:
		return
	_shine(titan, Color(0.62, 0.86, 1.0), BallThrow.TAKE_IN, func(m: ShaderMaterial, u: float) -> void:
		m.set_shader_parameter(&"level", minf(u * 6.0, 1.0)))


func _ball_caught(throw: BallThrow) -> void:
	var at: Vector3 = throw.land_at + Vector3(0.0, throw._half, 0.0)
	_card(at, "gold", "flash", 0.5, 2.6, 0.32, {"additive": 0.5, "gain": 2.0}, 0.2)
	_card(at, "gold", "disc", 1.0, 3.2, 0.5, {"additive": 1.0, "gain": 0.8, "cool": 0.2, "break_from": 0.0, "fade": 0.8})
	_puff("gold", at, {"shape": "star", "amount": 14, "life": 1.3, "size": 0.26, "dir": Vector3.UP, "spread": 48.0, "speed": [2.4, 4.4], "damp": 0.8, "gravity": -4.6, "sizes": "hold", "look": {"gain": 0.6}})
	_puff("gold", at, {"cell": "sparks", "amount": 34, "life": 1.3, "size": 0.30, "reach": 0.3, "dir": Vector3.UP, "spread": 70.0, "speed": [0.8, 3.0], "damp": 1.6, "burst": 0.8, "look": {"additive": 0.8, "gain": 1.5}})
	_light(at + Vector3(0.0, 0.6, 0.3), "gold", 6.0, 5.0, 0.9)
	_ring(throw.land_at, "gold", 2.2, 0.5)
	_mark(throw.land_at, "gold", 1.4, 1.5, func(m: ShaderMaterial, u: float) -> void:
		m.set_shader_parameter(&"radius", lerpf(0.4, 0.95, 1.0 - pow(1.0 - minf(u * 2.5, 1.0), 3.0)))
		m.set_shader_parameter(&"fade", minf(u * 10.0, 1.0) * (1.0 - smoothstep(0.55, 1.0, u)))
	, {"petals": 0.0, "patch": 1.0, "ring": 1.0, "ripples": 1.0, "width": 0.16, "additive": 0.6, "gain": 1.0, "pulse": 1.0})


func _ball_opens(land_at: Vector3, half: float) -> void:
	var titan: TitanFigure = _ball_titan.get_ref() as TitanFigure if _ball_titan != null else null
	var at: Vector3 = land_at + Vector3(0.0, half, 0.0)
	_card(at, "guard", "flash", 0.6, 2.4, 0.26, {"additive": 0.5, "gain": 1.2, "melt": 0.7}, 0.9)
	_light(at + Vector3(0.0, 0.5, 0.4), "guard", 7.0, 5.0, 0.5)
	_ring(land_at, "guard", 2.0, 0.4)
	var throw: BallThrow = get_parent().get_node_or_null("BallThrow") as BallThrow if get_parent() != null else null
	var camera: FightCamera = get_viewport().get_camera_3d() as FightCamera
	if titan != null and throw != null and throw.is_big() > 0.0 and camera != null:
		# A big one needs more room than the ball did: the camera gives way as it springs out.
		camera.lean(chest(titan), lerpf(19.0, 5.0, throw.is_big()), BallThrow.OUTCOME_TIME * (1.0 - BallThrow.STRAIN), 0.25, 0.55, 0.3)
	# Light spills out and bright pieces fly (no dome round it: that is a guard's).
	_puff("guard", at + Vector3(0.0, 0.3, 0.0), {"shape": "shard", "amount": 14, "life": 0.75, "size": 0.34, "along": true, "reach": 0.55, "spread": 180.0, "speed": [2.2, 4.0], "damp": 1.5, "gravity": -5.0, "spin": 420.0, "sizes": "hold",
		"look": {"gain": 0.6}}, 0.13)
	_card(at + Vector3(0.0, 0.3, 0.3), "guard", "disc", 0.9, 2.0, 0.28, {"additive": 0.8, "gain": 0.6, "cool": 0.3, "break_from": 0.0, "melt": 1.0, "fade": 0.7}, 0.0, 0.10)
	_puff("guard", at, {"shape": "shard", "amount": 10, "life": 0.7, "size": 0.20, "dir": Vector3.UP, "spread": 70.0, "speed": [2.2, 4.4], "gravity": -7.0, "sizes": "hold"})
	_puff("guard", at, {"cell": "sparks", "amount": 22, "life": 0.8, "size": 0.28, "speed": [0.8, 3.2], "damp": 2.0, "look": {"additive": 0.8, "gain": 1.4}})
	if titan != null:
		_from_light(titan, Color(0.62, 0.86, 1.0), 0.0, 0.6)
		# Out it springs: drawn up tall, down with a squash and a ring of dust.
		_act_on(titan, 0.5, func(f: TitanFigure, u: float) -> void:
			var tall: float = 0.22 * sin(clampf(u / 0.5, 0.0, 1.0) * PI) - 0.20 * sin(clampf((u - 0.5) / 0.3, 0.0, 1.0) * PI) + 0.06 * sin(clampf((u - 0.8) / 0.2, 0.0, 1.0) * PI)
			grow(f, Vector3(1.0 - tall * 0.5, 1.0 + tall, 1.0 - tall * 0.5) if u < 1.0 else Vector3.ONE))
	_kick_dust(land_at, Vector3.ZERO, 14, 0.28)
	_ring(land_at, "dust", 1.4, 0.4, 0.28)


## A titan springs out at its own size with a little overshoot, and lands on its feet (an entrance: no flash of its own).
func pop_in(figure: TitanFigure, time: float = 0.3, wait: float = 0.0) -> void:
	grow(figure, Vector3.ONE * 0.001)
	figure.visible = wait <= 0.0
	_act_on(figure, time, func(f: TitanFigure, u: float) -> void:
		f.visible = true
		var k: float = FightScreenFx._back_out(u)
		# Up in the air as it grows, tall and thin, and down again as it is whole.
		var air: float = sin(clampf((u - 0.2) / 0.8, 0.0, 1.0) * PI)
		f.sprung = air * TitanBounce.SPRING * lerpf(0.35, 1.0, minf(f.bounce, 1.0)) * f.height / 1.75
		f.press = -0.8 * air
		grow(f, Vector3.ONE * (1.0 if u >= 1.0 else maxf(k, 0.001)))
	, wait)
	land(figure, 1.0, wait + time)
	# (A dark titan comes out of the night, not out of a warm light.)
	_from_light(figure, NightDust.LIGHT if figure.has_node(^"Dust") else Color(1.0, 0.94, 0.72), wait, time + 0.35)


## A titan falls from `high` m above its spot onto it (a villain's drop-in).
func drop_in(figure: TitanFigure, high: float, time: float = 0.45, wait: float = 0.0) -> void:
	var spot: Vector3 = figure.position
	figure.visible = wait <= 0.0
	figure.position = spot + Vector3(0.0, high, 0.0)
	_act_on(figure, time, func(f: TitanFigure, u: float) -> void:
		f.visible = true
		f.position = spot + Vector3(0.0, high * (1.0 - u * u), 0.0)
	, wait)
	# Its legs are drawn up as it falls and reach for the ground before it is there; its body is drawn out until it lands.
	var held: WeakRef = weakref(figure)
	var whole: float = time + TitanBounce.LAND_TIME * TitanBounce.DOWN_AT
	_job(whole, func(u: float) -> void:
		var f: TitanFigure = held.get_ref() as TitanFigure
		if f != null:
			var t: float = u * whole
			press(f, -0.6 * smoothstep(0.0, time * 0.4, t) * (1.0 - smoothstep(time * 0.55, time * 0.95, t)))
			grow(f, TitanBounce.size(-0.10 * f.bounce * smoothstep(time * 0.3, time * 0.8, t) * (1.0 - smoothstep(time, whole, t))))
	, wait)
	land(figure, 1.1, wait + time)


## Something shaking where it hides (the grass round a wild titan): leaves and dust, `count` times.
func rustle(at: Vector3, _colour: Color, count: int = 3, every: float = 0.22) -> void:
	for k: int in count:
		_job(0.0, func(_u: float) -> void:
			_leaves(at, "nature", 9, 2.6)
			_kick_dust(at - Vector3(0.0, 0.2, 0.0), Vector3.ZERO, 4), k * every)


## The cutscene's backdrop: the move's own paint rushing past in brushed bands, deep at the edges and
## pale behind the titan (so it reads against its own colour), put behind `subject` as seen from `eye`
## so the place drops away round it; `kick` brightens it (the move's name).
const BACKDROP_SHADER: String = """
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, fog_disabled;
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform vec3 core : source_color = vec3(1.0, 0.95, 0.8);
uniform vec3 mid : source_color = vec3(1.0, 0.6, 0.2);
uniform vec3 edge : source_color = vec3(0.8, 0.2, 0.1);
uniform float kick = 0.0;
// Under 1 at night, so the cut back to the dark field is no jolt.
uniform float bright = 1.0;
uniform float clock = 0.0;
void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	p.x *= 1.8;
	float r = length(p);
	float turn = atan(p.y, p.x) / 6.28318 + r * 0.05;
	float broad = texture(noise, vec2(turn * 2.0, r * 0.16 - clock * 0.55)).b;
	float fine = texture(noise, vec2(turn * 7.0 + 0.3, r * 0.10 - clock * 1.1)).b;
	float cloud = texture(noise, p * 0.22 + vec2(clock * 0.05, 0.0)).r;
	float tone = 0.86 - smoothstep(0.10, 1.45, r) + (broad - 0.5) * 0.80 + (cloud - 0.5) * 0.35;
	// Three painted tones with soft brushed borders.
	vec3 c = mix(edge * 0.30, edge * 0.95, smoothstep(0.10, 0.24, tone));
	c = mix(c, mid, smoothstep(0.46, 0.60, tone));
	c = mix(c, mix(mid, core, 0.55), smoothstep(0.84, 0.98, tone));
	float dash = smoothstep(0.84, 0.97, fine) * smoothstep(0.35, 0.95, r);
	c = mix(c, core, dash * 0.65);
	c = mix(c, mix(mid, core, 0.7), (1.0 - smoothstep(0.20, 0.58, r + (broad - 0.5) * 0.30)) * 0.75);
	ALBEDO = c * (0.92 + kick * 0.30) * bright;
}
"""

var _backdrop: MeshInstance3D
var _backdrop_material: ShaderMaterial


## Shows the backdrop behind `subject` from a camera at `eye` with lens `fov`, in `colour`,
## `bright` strong.
func show_backdrop(eye: Vector3, subject: Vector3, colour: Color, fov_degrees: float, bright: float = 1.0) -> void:
	if _backdrop == null:
		_backdrop = MeshInstance3D.new()
		_backdrop.name = "Backdrop"
		_backdrop.mesh = QuadMesh.new()
		_backdrop_material = ShaderMaterial.new()
		_backdrop_material.shader = Shader.new()
		_backdrop_material.shader.code = BACKDROP_SHADER
		_backdrop.material_override = _backdrop_material
		_backdrop.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(_backdrop)
	var paint: Array = FxKit.paint(FxKit.kind_of(colour))
	_backdrop_material.set_shader_parameter(&"noise", FxKit.picture("fx_noise"))
	_backdrop_material.set_shader_parameter(&"core", paint[0])
	_backdrop_material.set_shader_parameter(&"mid", paint[1])
	_backdrop_material.set_shader_parameter(&"edge", paint[2])
	_backdrop_material.set_shader_parameter(&"kick", 0.0)
	_backdrop_material.set_shader_parameter(&"bright", bright)
	var dir: Vector3 = (subject - eye).normalized()
	var far: float = eye.distance_to(subject) + 2.2
	var tall: float = 2.0 * far * tan(deg_to_rad(fov_degrees) * 0.5) * 1.6
	(_backdrop.mesh as QuadMesh).size = Vector2(tall * 2.4, tall)
	_backdrop.position = eye + dir * far
	_backdrop.look_at(eye, Vector3.UP)
	_backdrop.visible = true


func kick_backdrop(amount: float) -> void:
	if _backdrop_material != null:
		_backdrop_material.set_shader_parameter(&"kick", amount)


func hide_backdrop() -> void:
	if _backdrop != null:
		_backdrop.visible = false


func backdrop_shown() -> bool:
	return _backdrop != null and _backdrop.visible


static func _sphere(radius: float, sides: int = 16, rings: int = 8) -> SphereMesh:
	var orb := SphereMesh.new()
	orb.radius = radius
	orb.height = radius * 2.0
	orb.radial_segments = sides
	orb.rings = rings
	return orb
