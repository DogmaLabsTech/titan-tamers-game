class_name Buddy
extends Node3D
## The first titan outdoors. Its trail holds the tamer's actual steps, including the height of the
## ground. It has no body of its own to bump into. StoryLife gives it a turn at Talk after people.

const GAP: float = 1.35
const FAR: float = 3.5
const TURN: float = 9.0
const REST: float = 3.5
const BLOCKED: float = 0.45
## How long it stands before sitting by day or curling up at night. Leave a good while between pictures.
const SIT: float = 6.0
const YAWN: float = 2.5
const QUIET: float = 16.0
const FIRST_SHAKE: float = 4.0
## Leave room for the tallest one's tail between the tamer and the low camera.
const TALLEST: float = 1.12
## It stands nearer the camera than anything else, so it is drawn in full; the heaviest models a little lighter. (Much
## lower and thin parts and fur come apart.)
const DETAIL: Dictionary[String, float] = {"rooktan": 0.5, "abyssa": 0.5, "hailjaw": 0.5, "cristallord": 0.5}

var figure: TitanFigure
var tired: bool = false
var _tamer: Tamer
var _marks: GroundMarks
var _uid: String
var _kind: GameTitans.Titan
var _trail: Array[Vector3] = []
var _left: float = 0.0
var _pace: float
var _rest: float = 0.0
var _hop: float = 0.0
var _step: float = 0.0
var _side: float = 1.0
var _gaze: TitanGaze
var _blocked: float = 0.0
var _day: DayCycle
var _story: StoryLife
var _legs: TitanLegs
var _bubble: BuddyBubble
var _doing: String = ""
var _age: float = 0.0
var _quiet: float = 0.0
var _patch: Vector3
var _moving: bool = false
var _raining: bool = false
var _shake_in: float = FIRST_SHAKE
var _sniffed: bool = false
var _in_pool: bool = false
var _wet: float = 0.0


static func follow(story: StoryLife, free: bool, delta: float) -> void:
	var walker: Tamer = story.tamer
	var party: Party = story.life.party
	if not GameAudio.of(story).settings.walk_with_titan or party.fighters.is_empty():
		if walker.buddy != null:
			walker.buddy._marks.clear_paws()
			walker.buddy.free()
			walker.buddy = null
		return
	if walker.buddy == null:
		walker.buddy = make(story)
	walker.buddy.step(party.fighters[0], free, delta)


## Has the first titan ready, still hidden, while the screen is dark: coming with the first steps it would stop the game
## until the graphics card's programs for it are made (DrawAhead draws it with the town).
static func get_ready(story: StoryLife) -> void:
	var party: Party = story.life.party
	if not GameAudio.of(story).settings.walk_with_titan or party.fighters.is_empty():
		return
	var walker: Tamer = story.tamer
	if walker.buddy == null:
		walker.buddy = make(story)
		walker.buddy.visible = false
	if walker.buddy.figure == null:
		walker.buddy._change(party.fighters[0])


static func make(story: StoryLife) -> Buddy:
	var one := Buddy.new()
	one.name = "Buddy"
	one._tamer = story.tamer
	# This part of World travels with the tamer and rests during fights.
	one._marks = story.screen.get_node("World/GroundMarks") as GroundMarks
	one._marks.add_child(one)
	one._story = story
	one._day = one._marks.get_node("../DayCycle") as DayCycle
	one._bubble = BuddyBubble.new()
	one.add_child(one._bubble)
	return one


func _change(lead: Fighter) -> void:
	_stop()
	if figure != null:
		figure.free()
		if visible:
			_marks.puff(global_position)
	_uid = lead.uid
	_kind = lead.species
	_hop = 0.0
	_step = 0.0
	figure = TitanFigure.make(_kind, minf(TALLEST, LandTitan.height_of(_kind) * 0.61))
	figure.face_camera()
	figure.stand_on_ground(false)
	for part: Node in figure.find_children("*", "MeshInstance3D", true, false):
		(part as MeshInstance3D).lod_bias = DETAIL.get(_kind.id, 1.0)
	add_child(figure)
	_day.light_newcomer(figure)
	_pace = figure.walk_pace()
	_gaze = null
	_legs = null
	var bones := figure.find_child("Skeleton3D", true, false) as Skeleton3D
	if bones != null:
		_legs = TitanLegs.new()
		_legs.body = figure.model
		if _legs.find_bones(bones):
			_legs.active = false
			bones.add_child(_legs)
		else:
			_legs.free()
			_legs = null
		_gaze = TitanGaze.new()
		bones.add_child(_gaze)
		if not _gaze.find_bones():
			_gaze.free()
			_gaze = null


func step(lead: Fighter, free: bool, delta: float) -> void:
	if not free or _tamer.indoors or _tamer.held:
		_stop()
		_raining = false
		visible = false
		process_mode = Node.PROCESS_MODE_DISABLED
		return
	process_mode = Node.PROCESS_MODE_INHERIT
	var feet: Vector3 = _tamer.global_position
	if _trail.is_empty() or feet.distance_to(_trail.back()) > 0.5:
		_start(feet)
	if lead.uid != _uid or lead.species != _kind:
		_change(lead)
	tired = lead.health_share() <= BattleRules.LOW_HEALTH
	var distance: float = feet.distance_to(_trail.back())
	if distance > 0.02:
		_trail.append(feet)
		_left += distance
	var went: float = _follow(delta)
	var gap: float = global_position.distance_to(feet)
	# When the tamer doubles back through it, tuck away until there is room again.
	var size: float = smoothstep(0.3, 0.88, gap) * (1.0 - smoothstep(0.25, BLOCKED, _blocked))
	size = clampf(size, 0.05, figure.scale.y + 5.0 * delta)
	visible = size > 0.05
	if not is_equal_approx(figure.scale.y, size):
		figure.scale = Vector3.ONE * size
	_move(went, delta)


## No trail yet (coming out of a door, say). Only stand behind the tamer if there is room and
## ground there. Otherwise wait for the first few steps.
func _start(feet: Vector3) -> void:
	_stop()
	_quiet = 0.0
	_in_pool = false
	_raining = false
	_trail.assign([feet])
	_blocked = 0.0
	_left = 0.0
	global_position = feet
	rotation.y = _tamer.rotation.y + PI
	_hop = 0.0
	_rest = 0.0
	var back: Vector3 = _tamer.basis.z * GAP
	if _tamer.test_move(_tamer.global_transform, back):
		return
	var at: Vector3 = feet + back
	var ray := PhysicsRayQueryParameters3D.create(at + Vector3.UP * 0.4, at + Vector3.DOWN * 0.4)
	ray.exclude = [_tamer.get_rid()]
	var hit: Dictionary = get_world_3d().direct_space_state.intersect_ray(ray)
	if hit.is_empty() or GroundKind.at(at) == GroundKind.WATER or GroundMarks.in_water(at):
		return
	global_position = hit.position
	_left = global_position.distance_to(feet)


## Leave a few steps for later. Never take a shortcut across a bend.
func _follow(delta: float) -> float:
	var extra: float = _left - GAP
	if extra <= 0.01:
		return 0.0
	var speed: float = minf(extra * 8.0, Tamer.RIDE_SPEED + 1.0)
	if tired:
		speed = minf(speed, 1.2 + maxf(0.0, extra - 0.85) * 6.0)
	var amount: float = minf(speed * delta, extra)
	# When out of sight, skip only as far as the edge of the picture.
	if _left > FAR:
		var camera: Camera3D = get_viewport().get_camera_3d()
		if camera != null and not camera.is_position_in_frustum(global_position + Vector3.UP * 0.4):
			var skip: float = 0.0
			var at: Vector3 = global_position
			for point: Vector3 in _trail:
				if camera.is_position_in_frustum(point + Vector3.UP * 0.4):
					break
				skip += at.distance_to(point)
				at = point
			amount = minf(extra, amount + skip)
	var before: Vector3 = global_position
	var left: float = amount
	var next: Vector3 = before
	var passed: int = 0
	while left > 0.0 and passed < _trail.size():
		var to: Vector3 = _trail[passed]
		var length: float = next.distance_to(to)
		next = next.move_toward(to, left)
		if length <= left:
			passed += 1
		left -= length
	# Something closed across the trail. Wait a moment, then come back with the tamer while hidden.
	if _blocked >= BLOCKED:
		_start(_tamer.global_position)
		return 0.0
	if _in_way(before, next):
		_blocked += delta
		return 0.0
	_blocked = 0.0
	for i: int in passed:
		_trail.pop_front()
	global_position = next
	_left -= amount
	var way: Vector3 = global_position - before
	if way.length_squared() > 0.000001:
		rotation.y = rotate_toward(rotation.y, atan2(way.x, way.z), TURN * delta)
	return amount


func _in_way(from: Vector3, to: Vector3) -> bool:
	var up := Vector3.UP * 0.35
	var ray := PhysicsRayQueryParameters3D.create(from + up, to + up, _tamer.collision_mask)
	ray.exclude = [_tamer.get_rid()]
	ray.hit_from_inside = true
	return not get_world_3d().direct_space_state.intersect_ray(ray).is_empty()


func _move(went: float, delta: float) -> void:
	var going: bool = went > 0.001
	_rest = 0.0 if going else _rest + delta
	_notice(going, delta)
	var rate: float = went / delta / _pace if _pace > 0.01 else 1.0
	figure.walk(going, clampf(rate, 0.65, 1.3 if tired else 2.4))
	if not going:
		var to: Vector3 = _tamer.global_position - global_position
		var look: float = 0.0
		if _doing == "listen":
			to = _patch - global_position
		elif not tired and _hop <= 0.0 and _rest < REST and _doing.is_empty():
			look = 0.55 * sin(TAU * _rest / REST)
		rotation.y = rotate_toward(rotation.y, atan2(to.x, to.z) + look, delta * 2.8)
	if _gaze != null:
		_gaze.nod = TitanGaze.ALL_HEAD.get(_kind.id, TeamSleep.BOW) if tired else 0.0
		_gaze.target = _tamer.global_position + Vector3.UP * 1.2 if _hop > 0.0 else Vector3.INF
	elif figure.model != null:
		# A fish or cloud with no separate head bows as a whole.
		figure.model.rotation.x = move_toward(figure.model.rotation.x, 0.28 if tired else 0.0, 1.5 * delta)
	_hop = maxf(0.0, _hop - delta)
	var up: float = LandTitan.HOP * figure.height * sin(PI * _hop / LandTitan.HOP_TIME)
	if not _doing.is_empty():
		up += _pose()
	# walk_pace is zero for the titans with no walking feet.
	figure.position.y = up + (0.18 if _pace <= 0.01 else 0.0)
	figure.ground_y = global_position.y
	if visible and going and _pace > 0.01 and up <= 0.0:
		_step += went
		if _step >= 0.55 * figure.height:
			_step = 0.0
			_side = -_side
			_marks.paw(global_position + basis.x * _side * figure.height * 0.17, basis.z, figure.height * 0.24, _wet > 0.0)


func _stop() -> void:
	_rest = 0.0
	_wet = 0.0
	if _doing.is_empty():
		return
	_doing = ""
	_bubble.clear()
	_pose()


func _begin(what: String, picture: String) -> void:
	_stop()
	_doing = what
	_age = 0.0
	_quiet = QUIET
	_bubble.pop(picture, what == "dry", what == "shake" and _kind.type == "fire")


## A puddle hop goes on over the walk. The next walk ends whatever it was doing.
func _notice(going: bool, delta: float) -> void:
	_age += delta
	_quiet = maxf(0.0, _quiet - delta)
	_wet = maxf(0.0, _wet - delta)
	var sky: Weather = _day.weather
	var rain: bool = sky.kind == Weather.RAIN
	var ended: bool = _raining and sky.kind == Weather.CLEAR
	_raining = rain
	_shake_in = _shake_in - delta if rain else FIRST_SHAKE
	if sky.kind != Weather.SNOW:
		_sniffed = false
	if tired or not visible or _hop > 0.0:
		_stop()
		return
	var moving: bool = going or _tamer.asked != Vector2.ZERO or _tamer.ground_speed() > 0.01
	if moving and not _moving:
		_stop()
		# Starting off in a puddle is not stepping into one.
		_in_pool = GroundMarks.puddle(global_position, sky.wet)
	_moving = moving
	if ended:
		_begin("dry", "drop")
		return
	if going and _pace > 0.01 and sky.wet > 0.0:
		var pool: bool = GroundMarks.puddle(global_position, sky.wet)
		# Two pools on the same patch of path get one hop between them.
		if pool and not _in_pool and _doing.is_empty() and _quiet <= QUIET - 5.0:
			_begin("jump", "drop")
			_wet = 1.6
		_in_pool = pool
	elif sky.wet <= 0.0:
		_in_pool = false
	if _age >= BuddyBubble.LASTS and _doing not in ["", "sit", "sleep"]:
		_stop()
	if moving or _rest < 0.15:
		return
	var night: bool = _day.night() >= NightDust.FROM
	if (_doing == "sit" and night) or (_doing == "sleep" and not night):
		_stop()
	if _quiet > 0.0 or _doing == "sleep":
		return
	var travel: PlaceTravel = _story.travel
	var wild: WildLife = travel.place.wild if travel != null and travel.place != null else _story.life.wild
	if wild.rustling() and _hear(wild):
		_begin("listen", "!")
		return
	if rain and _shake_in <= 0.0:
		_shake_in = 35.0
		_begin("shake", "drop")
		return
	if sky.kind == Weather.SNOW and not _sniffed and _rest >= 1.5:
		_sniffed = true
		_begin("sniff", "!")
		return
	if _doing.is_empty() and _rest >= (YAWN if night else SIT):
		_begin("sleep" if night else "sit", "z" if night else "heart")


## Only the patch the blades belong to. Never look at the hiding spot itself.
func _hear(wild: WildLife) -> bool:
	var feet := Vector2(global_position.x, global_position.z)
	var blades: Vector3 = wild.rustle.global_position
	for patch: Array in wild.grass_patches():
		var middle: Vector2 = patch[0]
		var grass := Rect2(middle - (patch[1] as Vector2) / 2.0, patch[1])
		if grass.grow(StoryLife.GRASS_NEAR).has_point(feet) and grass.has_point(Vector2(blades.x, blades.z)):
			_patch = wild.ground_at(middle) + Vector3.UP * 0.9
			return true
	return false


## Over the idle or the walk. Only the puddle lifts the feet.
func _pose() -> float:
	var up: float = 0.0
	var press: float = 0.0
	var fold: float = 0.0
	var tuck: float = 0.0
	var nod: float = 0.0
	var tilt: float = 0.0
	var turn: float = 0.0
	var target: Vector3 = Vector3.INF
	match _doing:
		"shake", "dry":
			var u: float = minf(1.0, _age / (0.92 if _doing == "dry" else 0.65))
			turn = sin(u * TAU * 3.0) * sin(u * PI) * (0.38 if _doing == "dry" else 0.24)
			press = 0.6 * sin(u * PI)
		"jump":
			var u: float = clampf((_age - 0.08) / LandTitan.HOP_TIME, 0.0, 1.0)
			var spring: float = 4.0 * u * (1.0 - u)
			up = LandTitan.HOP * figure.height * spring
			press = 0.6 * (sin(PI * minf(_age / 0.1, 1.0)) + TitanBounce.landing((_age - 0.08 - LandTitan.HOP_TIME) / TitanBounce.LAND_TIME))
			tuck = spring * 0.38
		"sniff":
			var low: float = smoothstep(0.0, 0.45, _age) * (1.0 - smoothstep(0.95, 1.5, _age))
			nod = low * (0.5 + 0.12 * sin(_age * 22.0))
			fold = low * 0.4
			press = low * 0.55
		"listen":
			press = -0.9 * TitanBounce.overshoot(_age / 0.7)
			target = _patch
			tilt = 0.22 * sin(PI * _age / BuddyBubble.LASTS)
		"sit":
			fold = 0.65 * smoothstep(0.0, 0.6, _age)
			press = fold * 0.8
			target = _tamer.global_position + Vector3.UP * 1.4
			tilt = 0.15 * sin(minf(PI, _age * 1.6))
		"sleep":
			var yawn: float = sin(PI * minf(_age / 1.15, 1.0))
			fold = 0.84 * smoothstep(0.85, 1.85, _age)
			press = fold - 0.6 * yawn
			nod = 0.6 * fold - 0.38 * yawn
			tilt = fold * 0.3
			turn = fold * 0.28
	figure.squash(press)
	figure.rotation.y = turn
	if _legs != null:
		_legs.active = fold > 0.0 or tuck > 0.0
		_legs.fold = fold
		_legs.sits = fold
		_legs.tuck = tuck
		_legs.tail_side = -fold * 0.65
	if _gaze != null:
		_gaze.target = target
		_gaze.nod = minf(nod, TitanGaze.ALL_HEAD.get(_kind.id, TeamSleep.BOW))
		_gaze.tilt = tilt
		_gaze.shake = turn
	elif figure.model != null:
		figure.model.rotation.x = -0.2 if target.is_finite() else nod * 0.5
	return up


func can_greet() -> bool:
	if not is_visible_in_tree() or _tamer.held or figure.scale.y < 0.9:
		return false
	var way: Vector3 = global_position - _tamer.global_position
	return way.length() <= StoryLife.TALK_REACH and -_tamer.basis.z.dot(way.normalized()) > 0.75 \
			and not _in_way(global_position, _tamer.global_position)


## Called: it says hello, and one that is far behind, stuck or out of sight comes from right behind the tamer.
func come_here() -> void:
	if figure == null or _tamer.indoors:
		return
	if not visible or _blocked > 0.0 or global_position.distance_to(_tamer.global_position) > FAR:
		_start(_tamer.global_position)
	greet()


func greet() -> void:
	_stop()
	if _hop <= 0.0:
		_hop = LandTitan.HOP_TIME
		FightSound.cry(_kind.look_id())
