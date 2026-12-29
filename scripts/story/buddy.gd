class_name Buddy
extends Node3D
## The first titan outdoors. Its trail holds the tamer's actual steps, including the height of the
## ground. It has no body of its own to bump into. StoryLife gives it a turn at Talk after people.

const GAP: float = 1.35
const FAR: float = 3.5
const TURN: float = 9.0
const REST: float = 3.5
const BLOCKED: float = 0.45
## The high camera's limits (docs/world-kit.md). Before bringing a titan back, leave room for
## even a full 25k model, its patch, dust and prints. The low camera has no such limit.
const HIGH_CALLS: int = 245
const HIGH_TRIANGLES: int = 132000
## Leave room for the tallest one's tail between the tamer and the low camera.
const TALLEST: float = 1.12
## A few models keep most of their triangles even at this distance.
const DETAIL: Dictionary[String, float] = {"rooktan": 0.005, "abyssa": 0.04, "hailjaw": 0.04, "cristallord": 0.02}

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
var _patch: Vector2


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
	var buddy := walker.buddy
	var lead: Fighter = party.fighters[0]
	if free and story.screen.camera().style == FollowCamera.HIGH and not buddy._fits_view(lead):
		if buddy.visible:
			buddy._marks.clear_paws()
			buddy._trail.clear()
		free = false
	buddy.step(lead, free, story.doors.trip, delta)


## In a busy high view the titan waits out of sight. The last frame already includes a visible
## titan. Leave a wider margin for coming back so it never blinks in and out at the limit.
func _fits_view(lead: Fighter) -> bool:
	var calls: int = RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)
	var triangles: int = RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)
	if not visible or lead.species != _kind:
		calls += 5
		triangles += 26000
	return calls <= HIGH_CALLS and triangles <= HIGH_TRIANGLES


static func make(story: StoryLife) -> Buddy:
	var one := Buddy.new()
	one.name = "Buddy"
	one._tamer = story.tamer
	# This part of World travels with the tamer and rests during fights.
	one._marks = story.screen.get_node("World/GroundMarks") as GroundMarks
	one.add_to_group(SoftPatches.ROWS)
	one._marks.add_child(one)
	return one


func _change(lead: Fighter) -> void:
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
	_patch = SoftPatches.size_for(figure._spread, figure.height)
	for part: Node in figure.find_children("*", "MeshInstance3D", true, false):
		(part as MeshInstance3D).lod_bias = DETAIL.get(_kind.id, 0.15)
	add_child(figure)
	var day := _marks.get_node("../DayCycle") as DayCycle
	day.light_newcomer(figure)
	_pace = figure.walk_pace()
	_gaze = null
	var bones := figure.find_child("Skeleton3D", true, false) as Skeleton3D
	if bones != null:
		_gaze = TitanGaze.new()
		bones.add_child(_gaze)
		if not _gaze.find_bones():
			_gaze.free()
			_gaze = null


## One of the world's shared patches, left on the ground when the titan hops.
func lay_patches(on: SoftPatches) -> void:
	on.lay(global_position, figure.position.y, _patch * figure.scale.y, rotation.y, false, SoftPatches.lean_at(global_position))


func step(lead: Fighter, free: bool, trip: BuildingDoors.Trip, delta: float) -> void:
	var leaving: bool = trip == BuildingDoors.Trip.COMING_OUT
	# The wind can let go above the ground. The drop to the landing is not a trail.
	var airborne: bool = _tamer.carried_to != null or (_trail.is_empty() and not _tamer.is_on_floor())
	if (not free and not leaving) or _tamer.indoors or _tamer.held or airborne:
		visible = false
		process_mode = Node.PROCESS_MODE_DISABLED
		if _tamer.indoors or airborne:
			_trail.clear()
			_hop = 0.0
			_step = 0.0
			if figure != null:
				figure.scale = Vector3.ONE * 0.05
		return
	process_mode = Node.PROCESS_MODE_INHERIT
	var feet: Vector3 = _tamer.global_position
	if _trail.is_empty() or feet.distance_to(_trail.back()) > 0.5:
		# The player can turn while coming out. Start on the street, never in the doorway.
		_start(feet, not leaving)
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
	size = 0.05 if leaving else clampf(size, 0.05, figure.scale.y + 5.0 * delta)
	visible = size > 0.05
	if not is_equal_approx(figure.scale.y, size):
		figure.scale = Vector3.ONE * size
	_move(went, delta)


## No trail yet (coming out of a door, say). Only stand behind the tamer if there is room and
## ground there. Otherwise wait for the first few steps.
func _start(feet: Vector3, behind: bool = true) -> void:
	_trail.assign([feet])
	_blocked = 0.0
	_left = 0.0
	global_position = feet
	rotation.y = _tamer.rotation.y + PI
	_hop = 0.0
	_rest = 0.0
	var back: Vector3 = _tamer.basis.z * GAP
	if not behind or _tamer.test_move(_tamer.global_transform, back):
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
		speed = minf(speed, 1.2 + maxf(0.0, extra - 0.7) * 6.0)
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
	var rate: float = went / delta / _pace if _pace > 0.01 else 1.0
	figure.walk(going, clampf(rate, 0.65, 1.3 if tired else 2.4))
	if not going:
		var to: Vector3 = _tamer.global_position - global_position
		var look: float = 0.0
		if not tired and _hop <= 0.0 and _rest < REST:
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
	# walk_pace is zero for the titans with no walking feet.
	figure.position.y = up + (0.18 if _pace <= 0.01 else 0.0)
	if visible and going and _pace > 0.01 and _hop <= 0.0:
		_step += went
		if _step >= 0.55 * figure.height:
			_step = 0.0
			_side = -_side
			_marks.paw(global_position + basis.x * _side * figure.height * 0.17, basis.z, figure.height * 0.24)


func can_greet() -> bool:
	if not is_visible_in_tree() or _tamer.held or figure.scale.y < 0.9:
		return false
	var way: Vector3 = global_position - _tamer.global_position
	return way.length() <= StoryLife.TALK_REACH and -_tamer.basis.z.dot(way.normalized()) > 0.75 \
			and not _in_way(global_position, _tamer.global_position)


func greet() -> void:
	if _hop <= 0.0:
		_hop = LandTitan.HOP_TIME
		FightSound.cry(_kind.look_id())
