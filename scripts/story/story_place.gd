class_name StoryPlace
extends Node
## Remembers where the tamer stands, in the save's "place" field (Party.place, GamePlaces.clean's
## shape), and puts it back there when Story Mode opens again. Added by StoryScreen after BattleLife
## (it shares that party).
##
## Kept when the player leaves Story Mode, closes the game or the iPad sends it to the background, and
## when the pause menu opens; only when the tamer moved or took steps (even back to the same spot),
## so a visit that walks nowhere writes nothing; or when the
## last save failed (GameSave.unsaved), so the change that is not in the file yet is tried again.
## Put back on the first physics step (the world's collision is ready then), unless the tamer came
## back into the shop from the pack screen (RoomLife.come_back). A spot with no floor under it or no
## room for the tamer, a room it is not in, or a bad saved value gives the town's start. A spot in
## another place (one the save has opened) builds that place first (PlaceTravel.go_now); a spot off
## that place's ground goes back to Hearthfield's start.
##
## Script runs (tests, tours, stills) use the player's real save path unless they choose their own
## file, so this only works in the game itself (a main loop with no script) or when a test sets
## force_on and points the save at its own file.

## How far (m) the tamer must stand from the remembered spot before a new one is written.
const MOVED: float = 0.5
## The saved spot needs floor within this far under it, and no wall where the body would be (checked
## with the body this much slimmer, so a tamer left leaning on a wall or a table still fits).
const FLOOR_BELOW: float = 1.5
const LIFT: float = 0.05
const SLIM: float = 0.06
## A room's spot must be this close to the room's middle (the largest, the gym's, is 9 x 12 m).
const ROOM_REACH: float = 8.0

## Tests that check this turn it on (with their own save file).
static var force_on: bool = false

var screen: StoryScreen
var party: Party
var doors: BuildingDoors
var tamer: Tamer
var travel: PlaceTravel
## What happened on opening: "restored", "start" (none, or a bad one) or "shop" (back from the pack
## screen). Tests read it.
var outcome: String = ""
var _restored: bool = false
## The spot the tamer was put at on opening (the saved one, or the start when there was none or it
## was refused), then the last one written: a new spot is written only when the tamer left this one.
var _kept: Dictionary = {}
## The last spot the tamer stood still enough to be put back at (outside or in a room, not halfway
## through a door, not in a fight).
var _last_good: Dictionary = {}


static func attach(story: StoryScreen) -> StoryPlace:
	var keeper := StoryPlace.new()
	keeper.name = "StoryPlace"
	keeper.screen = story
	story.add_child(keeper)
	return keeper


## True when places are kept and put back in this run.
static func active(node: Node) -> bool:
	return force_on or node.get_tree().get_script() == null


func _ready() -> void:
	tamer = screen.tamer()
	doors = screen.get_node("Doors") as BuildingDoors
	party = (screen.get_node("BattleLife") as BattleLife).party
	tamer.footstep.connect(_on_step)
	travel = screen.get_node_or_null("PlaceTravel") as PlaceTravel


func _on_step(_foot: int, _at: Vector3) -> void:
	if not tamer.held:
		party.album.counts["steps"] += 1
		if tamer.buddy != null and tamer.buddy.is_visible_in_tree():
			party.album.counts["buddy_steps"] += 1


func _physics_process(_delta: float) -> void:
	if not _restored:
		_restored = true
		if active(self):
			_restore()
		return
	var life: BattleLife = screen.get_node_or_null("BattleLife") as BattleLife
	var steady: bool = doors.trip == BuildingDoors.Trip.OUTSIDE or doors.trip == BuildingDoors.Trip.INSIDE
	if travel != null and travel.travelling():
		steady = false
	if steady and tamer.is_on_floor() and (life == null or life.fight == null):
		_last_good = here()


## Where the tamer stands now, in the save's shape.
func here() -> Dictionary:
	var at: Vector3 = tamer.global_position
	var room: String = doors.building if doors.trip == BuildingDoors.Trip.INSIDE else ""
	var area: String = travel.area if travel != null else GamePlaces.HEARTHFIELD
	if doors.in_hidden():
		at = doors.way_out()[0]
		return {"area": area, "room": "", "x": at.x, "y": at.y, "z": at.z, "yaw": doors.way_out()[1]}
	return {"area": area, "room": room, "x": at.x, "y": at.y, "z": at.z, "yaw": tamer.rotation.y}


## Writes where the tamer stands, when it moved, and whatever the last save could not write. Returns
## the save's result (OK when nothing to write).
## Never during a fight: the fight changes the party as it goes (balls, items, health) and writes it
## only when it ends, so leaving mid-fight must not save half a fight.
func keep() -> Error:
	if not active(self) or not _restored or _last_good.is_empty():
		return OK
	var life: BattleLife = screen.get_node_or_null("BattleLife") as BattleLife
	if life != null and life.fight != null:
		return OK
	var moved: bool = _kept.get("room") != _last_good["room"] \
			or GamePlaces.feet(_kept).distance_to(GamePlaces.feet(_last_good)) > MOVED
	if moved:
		moved = party.set_place(_last_good)
	if not moved and not party.save.unsaved and not party.album.walked() and not party.daycare.learned_more():
		return OK
	var result: Error = party.persist()
	if result == OK and moved:
		_kept = _last_good.duplicate()
	return result


func _exit_tree() -> void:
	keep()


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST or what == NOTIFICATION_APPLICATION_PAUSED:
		keep()


func _restore() -> void:
	if doors.trip == BuildingDoors.Trip.INSIDE:
		outcome = "shop"  # RoomLife.come_back stood the tamer at the shop's counter.
		_last_good = here()
		_kept = party.place if not party.place.is_empty() else _last_good
		return
	var place: Dictionary = party.place
	# Another place is built first, so the spot can be checked on its ground.
	if not place.is_empty() and travel != null and str(place["area"]) != travel.area:
		travel.go_now(place["area"])
	if not place.is_empty() and str(place["room"]) == GymLife.BUILDING and not _fits(place):
		# An old save's spot may lie where the gyms' hall has furniture: from a spot that is not free the tamer
		# stands at its door, in the same town.
		place = place.duplicate()
		var door: Vector3 = BuildingDoors.room_arrival(GymLife.BUILDING)
		place.merge({"x": door.x, "y": door.y, "z": door.z, "yaw": 0.0}, true)
	if place.is_empty() or not _fits(place):
		# Behind a star gate the tamer stays, at that place's own start: something may have gone back to where they stood (a
		# crystal pushed halfway, PushCrystals), and the way there is long.
		var stays: bool = not place.is_empty() and travel != null and travel.area == str(place["area"]) and PlaceMaps.is_pocket(travel.area)
		if travel != null and travel.area != GamePlaces.HEARTHFIELD and not stays:
			travel.go_now(GamePlaces.HEARTHFIELD)
		if not place.is_empty():
			push_warning("StoryPlace: the saved spot is not a place to stand; starting %s" % ("where the place begins" if stays else "in the town"))
		outcome = "start"
		_last_good = here()
		_kept = _last_good.duplicate()
		return
	var feet: Vector3 = GamePlaces.feet(place)
	if str(place["room"]).is_empty():
		tamer.place_at(feet, place["yaw"])
		screen.camera().snap()
	else:
		doors.start_inside(place["room"], feet, place["yaw"])
	outcome = "restored"
	_last_good = here()
	_kept = place.duplicate()


## True when an outdoor spot lies in its place: another place's within that place's hedges,
## Hearthfield's in none of theirs.
static func _in_its_place(area: String, feet: Vector3) -> bool:
	if area == GamePlaces.HEARTHFIELD:
		return PlaceMaps.place_at(feet).is_empty()
	return PlaceMaps.contains(area, feet)


## True when the tamer fits at the place: floor under it, nothing in the way, in its place and in
## its room.
func _fits(place: Dictionary) -> bool:
	var feet: Vector3 = GamePlaces.feet(place)
	var room: String = place["room"]
	if room.is_empty() and feet.z > BuildingList.ROOMS_FROM_Z:
		return false  # The rooms stand out there; outdoors is never that far south.
	if room.is_empty() and not _in_its_place(str(place["area"]), feet):
		return false
	if not room.is_empty():
		var middle: Vector3 = BuildingList.room_origin(room)
		if Vector2(feet.x - middle.x, feet.z - middle.z).length() > ROOM_REACH:
			return false
	var space: PhysicsDirectSpaceState3D = tamer.get_world_3d().direct_space_state
	var ray := PhysicsRayQueryParameters3D.create(feet + Vector3.UP, feet + Vector3.DOWN * FLOOR_BELOW, tamer.collision_mask, [tamer.get_rid()])
	var hit: Dictionary = space.intersect_ray(ray)
	if hit.is_empty():
		return false
	var body: CollisionShape3D = tamer.get_node("Shape") as CollisionShape3D
	var capsule: CapsuleShape3D = (body.shape as CapsuleShape3D).duplicate() as CapsuleShape3D
	capsule.radius -= SLIM
	capsule.height -= 2.0 * SLIM
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = capsule
	query.collision_mask = tamer.collision_mask
	query.exclude = [tamer.get_rid()]
	query.transform = Transform3D(Basis(), (hit["position"] as Vector3) + body.position + Vector3.UP * LIFT)
	return space.intersect_shape(query, 1).is_empty()
