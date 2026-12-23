class_name ClockHands
extends RefCounted
## The hands of a clock model, showing the game's time (DayCycle's): Hearthfield's clock tower
## (LandmarkLife) and any place's landmark with "clock" (LandmarkMotion; docs/world-kit.md). The hands
## are meshes named HourHand<i> and MinuteHand<i>, one pair per face, face i looking out along +z
## turned i * 90 degrees about y (scripts/story/blender/build_hearth_landmarks.py makes four); at rest
## each points at twelve. A face without hands is skipped. The hands turn only when the shown minute
## changes. A hand keeps its own rest pose (size, tilt): the turn is put on top of it.

const FACES: int = 4

## [hand, the outward normal of its face, its rest basis], hour hands then minute hands.
var _hours: Array[Array] = []
var _minutes: Array[Array] = []
## The minute of the day the hands show now (-1 before the first).
var _shown: int = -1


## The hands under `clock` (null when it has none).
static func of(clock: Node) -> ClockHands:
	var hands := ClockHands.new()
	for i: int in FACES:
		var out: Vector3 = Vector3.BACK.rotated(Vector3.UP, deg_to_rad(90.0 * i))
		var hour: Node = clock.find_child("HourHand%d" % i, true, false)
		var minute: Node = clock.find_child("MinuteHand%d" % i, true, false)
		if hour is Node3D:
			hands._hours.append([hour, _axis(hour as Node3D, clock, out), (hour as Node3D).basis])
		if minute is Node3D:
			hands._minutes.append([minute, _axis(minute as Node3D, clock, out), (minute as Node3D).basis])
	if hands._hours.is_empty() and hands._minutes.is_empty():
		return null
	return hands


## The face's outward normal `out` (in `clock`'s space) in the space of `hand`'s parent, which may be
## a node of the model turned its own way.
static func _axis(hand: Node3D, clock: Node, out: Vector3) -> Vector3:
	var parent_basis := Basis.IDENTITY
	var at: Node = hand.get_parent()
	while at != null and at != clock and at is Node3D:
		parent_basis = (at as Node3D).basis * parent_basis
		at = at.get_parent()
	return (parent_basis.inverse() * out).normalized()


## Sets every face's hands to `day_time` (DayCycle's: 0 midnight, 0.5 noon).
func show_time(day_time: float) -> void:
	var minute: int = int(fposmod(day_time, 1.0) * 24.0 * 60.0)
	if minute == _shown:
		return
	_shown = minute
	# Clockwise as seen from outside the face is a turn backwards round its outward normal.
	var hour_turn: float = TAU * float(minute % 720) / 720.0
	var minute_turn: float = TAU * float(minute % 60) / 60.0
	for pair: Array in _hours:
		_turn(pair, hour_turn)
	for pair: Array in _minutes:
		_turn(pair, minute_turn)


## The minute of the day the hands show (-1 before the first).
func shown_minute() -> int:
	return _shown


func _turn(pair: Array, angle: float) -> void:
	var hand: Node3D = pair[0] as Node3D
	if is_instance_valid(hand):
		hand.basis = Basis(pair[1] as Vector3, -angle) * (pair[2] as Basis)
