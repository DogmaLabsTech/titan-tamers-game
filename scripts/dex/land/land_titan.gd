class_name LandTitan
extends Node3D
## One of the player's titans at home in Glimmerland: it strolls round its own spot, stands and looks about, hops for joy
## when it is picked, and sleeps when it is worn out. LandCorner puts it down; TitanLand puts its name over it.

## How tall one of each stage is (m): near enough to each other that a pup is not lost beside a giant.
const TALL: Array[float] = [1.15, 1.6, 2.1]
## How far from its spot it strolls (m): with a few in the place, with some, with many; and how near it goes to another.
const ROAM: Array[float] = [2.2, 1.5, 1.0]
const FEW: int = 3
const SOME: int = 6
const APART: float = 1.5
const TURN_RATE: float = 2.6
const TRIES: int = 10
const REST: Vector2 = Vector2(0.6, 2.8)
## Standing, it looks towards the player, this much to a side at most (radians).
const ASIDE: float = 0.75
const HOP: float = 0.34
const HOP_TIME: float = 0.42
const SLEEPY: float = 0.55

var fighter: Fighter
var figure: TitanFigure
var tall: float = 1.5
## Its spot (x, z).
var home: Vector2
var asleep: bool = false
var _corner: LandCorner
var _goal: Vector2
var _wait: float = 0.0
var _yaw: float = 0.0
var _aim: float = 0.0
var _speed: float = -1.0
var _rate: float = 1.0
var _hop: float = -1.0
var _rng := RandomNumberGenerator.new()


static func make(of_fighter: Fighter, in_corner: LandCorner, at: Vector2) -> LandTitan:
	var one := LandTitan.new()
	one.name = "Titan_" + of_fighter.uid.validate_node_name()
	one.fighter = of_fighter
	one._corner = in_corner
	one.home = at
	one._goal = at
	one.tall = height_of(of_fighter.species)
	one.asleep = not of_fighter.is_up()
	one._rng.seed = hash(of_fighter.uid)
	one.figure = TitanFigure.make(of_fighter.species, one.tall)
	one.figure.face_camera()
	one.figure.stand_on_ground(false)
	one.add_child(one.figure)
	if one.asleep:
		one._sleep()
	return one


static func height_of(species: GameTitans.Titan) -> float:
	return TALL[clampi(species.stage - 1, 0, TALL.size() - 1)]


func _ready() -> void:
	_wait = _rng.randf_range(0.3, REST.y)
	_aim = _towards_player() + _rng.randf_range(-ASIDE, ASIDE)
	_yaw = _aim
	_stand(home)
	var player: AnimationPlayer = figure.model.animation_player() if figure.model != null else null
	if player != null and player.current_animation == TitanModel.IDLE:
		# Two of a kind do not sway as one.
		player.seek(_rng.randf() * player.current_animation_length, true)
		player.speed_scale = SLEEPY if asleep else 1.0


## Its eyes shut and its head down (the Team page's own sleep, put on under the toon look again).
func _sleep() -> void:
	if figure.model == null:
		return
	TeamSleep.put(figure.model, fighter.species.id)
	for found: Node in figure.model.find_children("*", "MeshInstance3D", true, false):
		for s: int in (found as MeshInstance3D).get_surface_override_material_count():
			(found as MeshInstance3D).set_surface_override_material(s, null)
	LookToon.apply(figure.model)
	if fighter.species.dark:
		NightDust.put_on(figure.model)


func at() -> Vector2:
	return Vector2(position.x, position.z)


## It is picked: it turns to the player and jumps for joy.
func greet() -> void:
	if asleep:
		return
	_goal = at()
	figure.walk(false)
	_wait = 3.0
	_aim = _towards_player()
	if _hop < 0.0:
		_hop = 0.0


func _towards_player() -> float:
	var eye: Vector3 = _corner.eye
	return atan2(eye.x - home.x, eye.z - home.y)


func _process(delta: float) -> void:
	var up: float = 0.0
	if _hop >= 0.0:
		_hop += delta
		up = HOP * tall * maxf(0.0, sin(clampf(_hop / HOP_TIME, 0.0, 1.0) * PI))
		if _hop >= HOP_TIME:
			_hop = -1.0
	var here: Vector2 = at()
	if not asleep:
		here = _stroll(here, delta)
	_stand(here, up)


func _stroll(here: Vector2, delta: float) -> Vector2:
	if here.distance_to(_goal) < 0.04:
		if figure.walking:
			figure.walk(false)
			_wait = _rng.randf_range(REST.x, REST.y)
			_aim = _towards_player() + _rng.randf_range(-ASIDE, ASIDE)
		_yaw = rotate_toward(_yaw, _aim, TURN_RATE * delta)
		_wait -= delta
		if _wait <= 0.0:
			_goal = _next_goal(here)
			if _goal == here:
				_wait = 1.0
		return here
	var way: Vector2 = _goal - here
	var facing: float = atan2(way.x, way.y)
	_yaw = rotate_toward(_yaw, facing, TURN_RATE * delta)
	if absf(angle_difference(_yaw, facing)) > WildLife.TURN_ON_SPOT:
		return here
	if not figure.walking:
		_set_pace()
		figure.walk(true, _rate)
	return here.move_toward(_goal, _speed * delta)


## The walk's own pace, near WildLife's: its feet do not slide.
func _set_pace() -> void:
	if _speed >= 0.0:
		return
	var pace: float = figure.walk_pace()
	_rate = clampf(WildLife.WALK / pace, WildLife.WALK_RATES.x, WildLife.WALK_RATES.y) if pace > 0.01 else 1.0
	_speed = pace * _rate if pace > 0.01 else WildLife.WALK


## Somewhere clear round its spot, or where it is.
func _next_goal(here: Vector2) -> Vector2:
	var many: int = _corner.titans.size()
	var roam: float = ROAM[0 if many <= FEW else (1 if many <= SOME else 2)]
	for i: int in TRIES:
		var to: Vector2 = home + Vector2.from_angle(_rng.randf() * TAU) * _rng.randf_range(0.35, 1.0) * roam
		# (Never further out than its own spot: there the picture ends.)
		if absf(to.x) > maxf(absf(home.x), 2.0):
			continue
		if here.distance_to(to) > 0.5 and _corner.is_clear(here, to, tall * 0.32) and _is_free(to):
			return to
	return here


## Nobody else stands there or is on the way there.
func _is_free(to: Vector2) -> bool:
	for other: LandTitan in _corner.titans:
		if other != self and minf(other.at().distance_to(to), other._goal.distance_to(to)) < APART:
			return false
	return true


func _stand(on: Vector2, up: float = 0.0) -> void:
	var ground: float = _corner.ground(on)
	position = Vector3(on.x, ground + up, on.y)
	rotation.y = _yaw
	figure.ground_y = ground if up > 0.0 else NAN
