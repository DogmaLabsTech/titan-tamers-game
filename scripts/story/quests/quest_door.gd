class_name QuestDoor
extends QuestThing
## A door that leads to a hidden room (QuestRoom, "into"). It opens while "opens" holds; before that it is something to look at
## ("looks"). Its model's "Door" part, when it has one, swings on its hinge as the tamer comes near.

const GO_IN: String = "Go in"
const STEP: float = 1.25
var _leaf: Node3D
var _open: float = 0.0


static func problems(thing_id: String, thing: Dictionary) -> Array[String]:
	if not QuestRoom.ROOMS.has(str(thing.get("into", ""))):
		return ["the door '%s' leads to a room this version does not know: %s" % [thing_id, thing.get("into", "")]]
	return []


static func files(thing: Dictionary) -> Array[String]:
	return [QuestRoom.MODEL % str(thing.get("into", ""))]


func build() -> void:
	super()
	_leaf = find_child("Door", true, false) as Node3D
	QuestRoom.node(str(data["into"]), quests.story)


func is_open() -> bool:
	return meets(data.get("opens", []))


func prompt(feet: Vector2) -> String:
	if gap(feet) <= float(data.get("reach", REACH)) and is_open():
		return GO_IN
	return super(feet)


func use(feet: Vector2) -> void:
	if not is_open():
		super(feet)
		return
	GameAudio.of(self).sfx("ball_open", 0.7)
	var out: Vector3 = to_global(Vector3(0.0, 0.0, STEP))
	var way: Vector3 = global_basis.z
	quests.story.doors.go_through(QuestRoom.name_of(str(data["into"])), global_position, Vector3(out.x, quests.story.tamer.global_position.y, out.z), atan2(-way.x, -way.z))


func step(delta: float, feet: Vector2, _free: bool) -> void:
	if _leaf != null:
		_open = move_toward(_open, 1.0 if is_open() and gap(feet) < 2.6 else 0.0, delta / 0.5)
		_leaf.rotation.y = -1.7 * smoothstep(0.0, 1.0, _open)
