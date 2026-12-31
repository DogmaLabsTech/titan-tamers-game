class_name GymAhead
extends Node
## Gets a gym's three fights ready beside the game while the tamer walks up to its door and in: the models of everyone
## fought in there, of the gym and of what stands behind it, their faces and their cries. Read as a fight begins, or as
## the next titan steps in, each would stop the game for as long as its file takes.
##   GymLife has one: ahead.get_ready(place, party) near the door; what was read is held until the next gym's is asked for.

## A titan's face is cut out of its card (HudArt), a few thousandths of a second each: one in so many frames.
const FACE_EVERY: int = 12
const CRY: String = GameAudio.FILES % GameAudio.CRIES

## The gym (a GameGyms id) it is ready for, or getting ready for.
var gym: String = ""
var _reader: ReadAhead
## [titan, whole] still to be cut out.
var _faces: Array[Array] = []
var _wait: int = 0


func _init() -> void:
	name = "GymAhead"
	_reader = ReadAhead.new()
	_reader.name = "ReadAhead"
	add_child(_reader)
	set_process(false)


func get_ready(place: String, party: Party) -> void:
	gym = GamePlaces.gym_of(place)
	_reader.read(files(place))
	_faces.clear()
	for titan: GameTitans.Titan in foes(gym, GameTitans.of(self)):
		_faces.append([titan, true])
	for fighter: Fighter in party.team():
		_faces.append([fighter.species, true])
		_faces.append([fighter.species, false])
	set_process(true)


## True while something is still to come.
func is_busy() -> bool:
	return _reader.is_reading() or not _faces.is_empty()


## Everyone the gym `of_gym` fights with, in the order they are met, each kind once.
static func foes(of_gym: String, titans: GameTitans) -> Array[GameTitans.Titan]:
	var out: Array[GameTitans.Titan] = []
	var teams: Array = GameGyms.members_of(of_gym).map(func(member: Dictionary) -> Array: return member["team"])
	teams.append(GameGyms.of(of_gym).get("team", []))
	for team: Array in teams:
		for entry: Array in team:
			var titan: GameTitans.Titan = titans.get_titan(str(entry[0]))
			if titan != null and not out.has(titan):
				out.append(titan)
	return out


## What the fights in `place`'s gym read (a missing one is skipped by ReadAhead).
func files(place: String) -> Array[String]:
	var out: Array[String] = []
	var titans: Array[GameTitans.Titan] = foes(GamePlaces.gym_of(place), GameTitans.of(self))
	for titan: GameTitans.Titan in titans:
		out.append(TitanModel.path_for(titan.id))
	out.append_array(FightStage.models_of(FightPlaces.where(place, false, GamePlaces.gym_of(place))))
	for titan: GameTitans.Titan in titans:
		out.append_array([titan.cutout, CRY % titan.id])
	out.append(GameAudio.FILES % "gym")
	return out


func _process(_delta: float) -> void:
	if _reader.is_reading():
		return
	_wait -= 1
	if _wait > 0:
		return
	_wait = FACE_EVERY
	if _faces.is_empty():
		set_process(false)
		return
	var next: Array = _faces.pop_front()
	HudArt.face(next[0], next[1])
