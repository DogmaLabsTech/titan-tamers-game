class_name DustCloud
extends Node3D
## The nightdust that comes off a dark titan (NightDust): dark smoke round its feet that stays behind as it walks, and
## purple motes that rise from it. Two small sets of painted cards (FxKit), about as many as a fight's one burst.
## TitanFigure gives every dark one its cloud. It stops while the figure is shrunk away or out of sight.

const SMOKE: int = 16
const MOTES: int = 22
## How much of a metre (the titan is `height` tall) the cards measure, and how fast the motes rise (m/s).
const SMOKE_SIZE: float = 0.5
const MOTE_SIZE: float = 0.05
const RISE: Array[float] = [0.10, 0.34]
## Under this share of its own size it gives off nothing.
const SMALLEST: float = 0.6
## A cloud that comes all at once (burst): how many cards of each, and how long it takes to be gone (s).
const BURST_SMOKE: int = 26
const BURST_MOTES: int = 34
const BURST_TIME: float = 1.6
## Under everything, so FxKit's cards are not cut off at a hill's foot (fx_card: ground).
const NO_GROUND: float = -1000.0

var smoke: CPUParticles3D
var motes: CPUParticles3D


## For a titan `tall` metres high whose body covers `spread` metres of ground.
static func make(tall: float, spread: Vector2) -> DustCloud:
	var cloud := DustCloud.new()
	cloud.name = "Dust"
	var wide: float = clampf(maxf(spread.x, spread.y) * 0.5, tall * 0.22, tall * 0.62)
	cloud.smoke = _smoke(tall, wide, SMOKE, 2.4)
	cloud.motes = _motes(tall, wide, MOTES, 2.2)
	for p: CPUParticles3D in [cloud.smoke, cloud.motes]:
		p.emitting = true
		cloud.add_child(p)
	return cloud


## The dust falls on a titan (or blows off it) at `at` in `parent`: one cloud, gone by itself.
static func burst(parent: Node3D, at: Vector3, tall: float) -> void:
	for p: CPUParticles3D in [_smoke(tall, tall * 0.42, BURST_SMOKE, BURST_TIME), _motes(tall, tall * 0.42, BURST_MOTES, BURST_TIME)]:
		p.name = "DustBurst"
		p.one_shot = true
		p.explosiveness = 0.85
		p.position += at
		p.initial_velocity_max *= 3.0
		parent.add_child(p)
		p.finished.connect(p.queue_free)
		p.emitting = true


static func _smoke(tall: float, wide: float, many: int, life: float) -> CPUParticles3D:
	var p: CPUParticles3D = FxKit.puffs("nightdust", {"name": "Smoke", "cell": "disc", "amount": many, "life": life, "size": SMOKE_SIZE * tall,
		"sizes": "grow", "dir": Vector3.UP, "spread": 70.0, "speed": [0.03, 0.16], "gravity": 0.05, "spin": 24.0, "once": false,
		"look": {"additive": 0.0, "gain": 0.0, "cool": 0.5, "melt": 1.0, "break_from": 0.1, "fade": 0.6, "ground": NO_GROUND}})
	_from_box(p, Vector3(wide * 0.8, tall * 0.10, wide * 0.8), tall * 0.12)
	return p


static func _motes(tall: float, wide: float, many: int, life: float) -> CPUParticles3D:
	var p: CPUParticles3D = FxKit.puffs("nightglow", {"name": "Motes", "cell": "disc", "amount": many, "life": life, "size": MOTE_SIZE * tall,
		"sizes": "hold", "dir": Vector3.UP, "spread": 35.0, "speed": RISE, "gravity": 0.04, "once": false,
		"look": {"additive": 0.75, "gain": 0.5, "cool": 0.35, "ground": NO_GROUND}})
	_from_box(p, Vector3(wide, tall * 0.42, wide), tall * 0.5)
	return p


static func _from_box(p: CPUParticles3D, half: Vector3, up: float) -> void:
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	p.emission_box_extents = half
	p.position.y = up
	p.fixed_fps = 30


func _process(_delta: float) -> void:
	var there: bool = is_visible_in_tree() and scale.y >= SMALLEST and (get_parent() as Node3D).scale.y >= SMALLEST
	if smoke.emitting != there:
		smoke.emitting = there
		motes.emitting = there
