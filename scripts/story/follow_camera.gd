class_name FollowCamera
extends Camera3D
## Follows the tamer from behind and above, easing after it so starts and stops feel soft.
## It follows where the tamer is drawn each frame (Tamer.drawn_position), not its physics steps, so
## it moves a little every frame and never in jumps. It never turns: only its position changes.
## It looks a little ahead the way the tamer goes (LEAD_TIME, at most LEAD_MAX), and pulls back a
## little when the tamer runs and more on the bike (PULL); both ease in and out slowly, so starting,
## stopping and turning round never jerk the view. It never shows past the edge of the world's
## ground (WORLD: it slides back inside) and the tamer always stays on screen
## (tests/story/test_camera_feel.gd).

## Where the camera sits, from the tamer's feet: steep (about 60 degrees down), so houses and trees
## seldom stand in the way. When one does (the tamer right north of it), SeeThrough fades it.
## Far enough back that a house never fills more than about a third of the screen, near enough
## that the tamer stays easy to see (tests/story/test_town_world.gd measures both along the walk).
const OFFSET: Vector3 = Vector3(0.0, 14.0, 8.0)
## The point it looks at, from the tamer's feet (about chest height).
const LOOK_AT: Vector3 = Vector3(0.0, 1.0, 0.0)
## How stiffly it follows (per second; higher is stiffer). It follows like a soft spring with no
## bounce (critically damped), so its speed never jumps: it eases out when the tamer starts, eases
## in when it stops, and swings round smoothly when it turns back.
const FOLLOW_RATE: float = 4.0
## How far ahead it looks: where the tamer will be this many seconds on, at most LEAD_MAX metres
## ahead of its resting place once it has caught up. (The spring trails a moving goal by
## 2 / FOLLOW_RATE seconds of travel, so it aims that much further: on the bike at 8 m/s it aims 7 m
## ahead and settles 3 m ahead.)
const LEAD_TIME: float = 0.4
const LEAD_MAX: float = 3.0
## How quickly the look-ahead grows, shrinks and swings round (per second): slow, so it never jerks.
const LEAD_RATE: float = 2.5
## How far it pulls back along its line of sight (1 is OFFSET): standing or walking, running, riding.
const PULL_WALK: float = 1.0
const PULL_RUN: float = 1.1
const PULL_BIKE: float = 1.25
## How quickly it pulls back and comes in again (per second).
const PULL_RATE: float = 2.0
## The world's ground on the map (x and z, metres): the town's grass and the wild area's ground
## north of it. The camera's view of the ground never goes past it.
const WORLD: Rect2 = Rect2(
	-minf(TownLayout.GROUND_SIZE / 2.0, WildLayout.GROUND_HALF_WIDTH), WildLayout.GROUND_NORTH,
	2.0 * minf(TownLayout.GROUND_SIZE / 2.0, WildLayout.GROUND_HALF_WIDTH), TownLayout.GROUND_SIZE / 2.0 - WildLayout.GROUND_NORTH)

## Inside a building (BuildingDoors sets `room` to the middle of its floor) the camera keeps the
## same angle but comes in closer (ROOM_PULL of OFFSET), aims mostly at
## the room's middle and only follows ROOM_FOLLOW of the tamer's way from there, with no look-ahead,
## so the whole room stays in view; the world's edge does not apply there. In a deeper room (the gym's
## hall) it follows more of the way up and down it (room_follow), so either end is framed as a usual
## room's (ROOM_DEPTH) ends are.
const ROOM_PULL: float = 0.69
const ROOM_FOLLOW: float = 0.3
const ROOM_DEPTH: float = 7.0
## Where it aims in a room with the tamer in the middle, from the floor's middle: a little north, so
## the back wall's top and the floor's front edge sit evenly on screen.
const ROOM_AIM: Vector3 = Vector3(0.0, 0.0, -0.8)

var target: Tamer
## The ground the camera keeps its view on: Hearthfield's (WORLD), or the place the tamer travelled
## to (PlaceTravel sets it, PlaceMaps.ground_rect).
var world_rect: Rect2 = WORLD
## The middle of the room floor the tamer is in, or null outdoors.
var room: Variant = null:
	set(value):
		room = value
		room_lean = 0.0
		room_depth = ROOM_DEPTH
		for name: String in BuildingList.NAMES:
			if value is Vector3 and (value as Vector3).is_equal_approx(BuildingList.room_origin(name)):
				room_depth = BuildingList.room_size(name).y
## That room's depth (z, m).
var room_depth: float = ROOM_DEPTH
## How far south of its place it aims in a room (m): GymLife leans it while people talk, so the
## talk box covers the floor and not the tamer.
var room_lean: float = 0.0
## The look-ahead now (metres on the ground, the spring's lag included) and the pull-back now (1 is
## OFFSET).
var _lead: Vector3 = Vector3.ZERO
var _pull: float = PULL_WALK
## How fast the camera moves now (the spring's speed).
var _speed: Vector3 = Vector3.ZERO


## The camera's resting place for a tamer standing at `feet`.
static func place_for(feet: Vector3) -> Transform3D:
	var at: Vector3 = feet + OFFSET
	return Transform3D(Basis.IDENTITY, at).looking_at(feet + LOOK_AT, Vector3.UP)


## Where the camera sits for `feet`, pulled back `pull` along its line of sight (it still looks at
## the same point, so the view does not tilt).
static func eye_for(feet: Vector3, pull: float) -> Vector3:
	return feet + LOOK_AT + (OFFSET - LOOK_AT) * pull


## One step of a critically damped spring from `from` (moving at `speed`) towards `to`: returns
## [where it is now, its speed now]. Stable for any frame length; from rest it never passes `to`.
static func spring(from: Vector3, speed: Vector3, to: Vector3, delta: float, rate: float = FOLLOW_RATE) -> Array[Vector3]:
	var x: float = rate * delta
	# exp(-x), as the usual cubic approximation (exact enough, and cheap).
	var fall: float = 1.0 / (1.0 + x + 0.48 * x * x + 0.235 * x * x * x)
	var change: Vector3 = from - to
	var push: Vector3 = (speed + change * rate) * delta
	return [to + (change + push) * fall, (speed - push * rate) * fall]


## Where it aims ahead for a tamer going `travel` (metres a second; only along the ground): LEAD_TIME
## of travel (at most LEAD_MAX), plus the spring's lag, which it never catches up, so the camera
## settles at most LEAD_MAX ahead.
static func lead_for(travel: Vector3) -> Vector3:
	var flat := Vector3(travel.x, 0.0, travel.z)
	var lag: float = 2.0 / FOLLOW_RATE
	return (flat * LEAD_TIME).limit_length(LEAD_MAX) + flat * lag


## How far it pulls back for the tamer as it moves now.
static func pull_for(walker: Tamer) -> float:
	if walker.is_riding():
		return PULL_BIKE
	if walker.ground_speed() > Tamer.RUN_FROM:
		return PULL_RUN
	return PULL_WALK


func _process(delta: float) -> void:
	if target == null:
		return
	if room != null:
		follow(room_aim(target.drawn_position()), Vector3.ZERO, ROOM_PULL, delta)
		return
	follow(target.drawn_position(), target.velocity, pull_for(target), delta)


## Where the camera aims, in a room, for a tamer at `feet`.
func room_aim(feet: Vector3) -> Vector3:
	var middle: Vector3 = room
	return middle + ROOM_AIM + Vector3(0.0, 0.0, room_lean) + (feet - middle) * Vector3(ROOM_FOLLOW, ROOM_FOLLOW, room_follow(room_depth))


## The share of the tamer's way up and down a room `depth` deep that the camera follows: the room's
## ends sit on screen where a ROOM_DEPTH room's do.
static func room_follow(depth: float) -> float:
	return 1.0 - (1.0 - ROOM_FOLLOW) * minf(ROOM_DEPTH / depth, 1.0)


## One frame of following a tamer drawn at `feet`, going `travel`, that wants pull-back `pull`.
func follow(feet: Vector3, travel: Vector3, pull: float, delta: float) -> void:
	_lead = _lead.lerp(lead_for(travel), 1.0 - exp(-LEAD_RATE * delta))
	_pull = lerpf(_pull, pull, 1.0 - exp(-PULL_RATE * delta))
	var step: Array[Vector3] = spring(global_position, _speed, eye_for(feet + _lead, _pull), delta)
	global_position = step[0]
	_speed = step[1]
	if room != null:
		return
	var slide: Vector3 = inside_world()
	if not slide.is_zero_approx():
		global_position += slide
		# At the world's edge it stops going further out (no spring push back out next frame).
		if _speed.dot(slide) < 0.0:
			_speed -= _speed.project(slide.normalized())


## How far ahead of the tamer the camera aims now, the spring's lag included (tests read it).
func lead() -> Vector3:
	return _lead


## The pull-back now (tests read it).
func pull() -> float:
	return _pull


## How far the camera must slide (on the ground plane) so its view of the ground stays on world_rect.
func inside_world() -> Vector3:
	if not is_inside_tree():
		return Vector3.ZERO
	var view: Rect2 = get_viewport().get_visible_rect()
	var seen := Rect2()
	var corners: Array[Vector2] = [view.position, Vector2(view.end.x, view.position.y), view.end, Vector2(view.position.x, view.end.y)]
	for i: int in corners.size():
		var ground: Vector3 = ground_under(corners[i])
		var flat := Vector2(ground.x, ground.z)
		seen = Rect2(flat, Vector2.ZERO) if i == 0 else seen.expand(flat)
	return Vector3(_slide_into(seen.position.x, seen.end.x, world_rect.position.x, world_rect.end.x), 0.0,
			_slide_into(seen.position.y, seen.end.y, world_rect.position.y, world_rect.end.y))


## How far a seen span [from, to] must move to lie inside [low, high]; a span wider than that is
## centred on it instead (so the two edges never pull against each other).
static func _slide_into(from: float, to: float, low: float, high: float) -> float:
	if to - from >= high - low:
		return (low + high - from - to) / 2.0
	return maxf(low - from, 0.0) - maxf(to - high, 0.0)


## Where the line of sight through `pixel` meets the flat ground (y = 0). The camera always looks
## down steeply, so every corner of the screen sees the ground.
func ground_under(pixel: Vector2) -> Vector3:
	var from: Vector3 = project_ray_origin(pixel)
	var way: Vector3 = project_ray_normal(pixel)
	return from + way * (from.y / maxf(-way.y, 0.01))


## Jumps straight to the resting place (when Story Mode opens, or after the tamer is moved).
func snap() -> void:
	if target == null:
		return
	_lead = Vector3.ZERO
	_speed = Vector3.ZERO
	if room != null:
		_pull = ROOM_PULL
		var aim: Vector3 = room_aim(target.drawn_position())
		global_transform = Transform3D(Basis.IDENTITY, eye_for(aim, ROOM_PULL)).looking_at(aim + LOOK_AT, Vector3.UP)
		return
	_pull = PULL_WALK
	global_transform = place_for(target.drawn_position())
	global_position += inside_world()
