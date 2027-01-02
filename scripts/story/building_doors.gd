class_name BuildingDoors
extends Node
## Walking into the buildings and out again, in one go. The house's door swings open as the tamer comes up to it
## (HouseLife); where the tamer steps through, the view melts (SoftChange) from the street to that building's room
## (BuildingList: TownLayout.HOUSES names which). The tamer goes on at the pace and the way it had, the camera keeps its
## place behind it, and the player never loses hold of either: a push held on goes on meaning the same way
## (FollowCamera.carry_over). Walking out through the room's door gap does the same the other way: the tamer comes out in
## front of the house facing away from the door, the camera behind it, and the door shuts after it.
## The bike stays outside: a rider goes in on foot, with no press, and getting on is refused indoors (Tamer.indoors).
##
## One trip at a time: OUTSIDE -> COMING_IN -> INSIDE -> COMING_OUT -> OUTSIDE. While it is coming in or out nothing else
## starts (a talk, the pause menu, another trip).
## Built by scenes/story/build_story.gd as the screen's child "Doors".

enum Trip { OUTSIDE, COMING_IN, INSIDE, COMING_OUT }

## The world's parts that stay drawn inside a room; everything else outdoors (town, wild area, trees,
## grass) is hidden while the tamer is in, so a room draws only itself (some of the outdoor rows have
## bounds so wide the camera never culls them).
const SHOWN_INSIDE: Array[StringName] = [&"Rooms", &"Tamer", &"Camera", &"Sun", &"WorldEnvironment", &"GroundMarks"]
## Going in: once the tamer's middle is this near the house's front wall, at the open door (its body touches the door's line).
const ENTER_BEFORE: float = 0.25
## A rider goes in from this near: the bike never stands in the doorway.
const ENTER_RIDING: float = 0.75
## In a room: where the tamer appears, this far in from the front edge of the floor, and going out
## starts once its middle is this far past the front edge.
const ROOM_ARRIVE: float = 0.7
const ARRIVE_MOST: float = 0.4
## The tamer's body round its middle (build_story.gd's capsule).
const TAMER_RADIUS: float = 0.35
const LEAVE_PAST: float = 0.15
## The step before a door, where a tamer stands to go in: this far out from the footprint's front edge.
const STEP_OUT: float = 0.55
## Outside: where the tamer appears, this far out from the front edge: far enough for the camera to stand behind it. Nearer
## the door, one after the other, where someone or something is in the way.
const COME_OUT: Array[float] = [1.5, 1.2, 0.9, 0.55]

## A push at the wall beside a door, or beside a room's door gap, leads along it to the way through: from this far off the
## opening's edges (m), this near the wall, when it points at the wall at least this much (1 straight at it).
const GUIDE_ASIDE: float = 0.75
const GUIDE_NEAR: float = 1.3
const GUIDE_POINTS: float = 0.8

## The tamer has arrived in a building's room, or back outside from it (tests listen).
signal entered(building: String)
signal left(building: String)

var tamer: Tamer
var camera: FollowCamera
## The houses whose doors lead in: Hearthfield's (World/Houses), or the place the tamer travelled to
## (PlaceTravel sets it).
var houses: HouseLife
var trip: Trip = Trip.OUTSIDE
## The house (its index in `houses`) the trip goes through (-1: a door of a secret quest's, go_through), and its building's name.
var house: int = -1
var building: String = ""
var _change: SoftChange
## Where a trip through a quest's door comes out again, and the way (yaw) that is.
var _outside: Vector3
var _outside_yaw: float = 0.0
## The outdoor parts hidden on going in, shown again on coming out.
var _hidden: Array[Node3D] = []
## How many trips have started into a room and out of one (tests read these).
var trips_in: int = 0
var trips_out: int = 0


func _ready() -> void:
	var screen: Node = get_parent()
	tamer = screen.get_node("World/Tamer") as Tamer
	camera = screen.get_node("World/Camera") as FollowCamera
	houses = screen.get_node("World/Houses") as HouseLife
	_change = SoftChange.new()
	_change.name = "Change"
	add_child(_change)
	tamer.moved_to_start.connect(_back_in_town)


## The tamer was put back at the town's start (Tamer.back_to_start, its fall respawn): wherever the
## trip was, it is outside now, with the town shown and the follow camera.
func _back_in_town() -> void:
	if trip == Trip.OUTSIDE:
		return
	_show_outdoors(true)
	tamer.indoors = false
	camera.room = null
	camera.snap()
	_arrive(Trip.OUTSIDE)
	house = -1
	building = ""


## True while the view before a trip still melts away.
func is_changing() -> bool:
	return _change.is_changing()


## True while the tamer is in a room.
func is_inside() -> bool:
	return trip == Trip.COMING_IN or trip == Trip.INSIDE


func _physics_process(_delta: float) -> void:
	if tamer == null:
		return
	tamer.guide = _guide()
	if trip in [Trip.OUTSIDE, Trip.INSIDE] and tamer.held and tamer.held_push == Vector2.ZERO:
		return  # Held still by a talk that started in the doorway: through the door when it ends.
	match trip:
		Trip.OUTSIDE:
			var through: int = door_walked_through()
			if through >= 0:
				_go_in(through)
		Trip.INSIDE:
			if walked_out_of_room():
				_go_out()
		_:
			if not _change.is_changing():
				_come_to_rest()


## The way along the wall to the door (or the room's gap) that the tamer pushes at a little to the side of, or none.
func _guide() -> Vector2:
	if trip == Trip.INSIDE:
		var spot: Vector3 = tamer.global_position - BuildingList.room_origin(building)
		return _guide_to(spot, BuildingList.room_size(building).y / 2.0, tamer.asked.normalized(), BuildingList.DOOR_GAP / 2.0)
	if trip != Trip.OUTSIDE or houses == null or not houses.is_visible_in_tree():
		return Vector2.ZERO
	for i: int in houses.shapes.size():
		var shape: Dictionary = houses.shapes[i]
		var turn: float = _turn_out_of(i)
		# As a room's gap is seen from inside: its front towards +z.
		var spot: Vector3 = (tamer.global_position - houses.door_of(i)[0]).rotated(Vector3.UP, -turn)
		spot = Vector3(-spot.x, 0.0, -spot.z)
		var way: Vector3 = Vector3(tamer.asked.x, 0.0, tamer.asked.y).normalized().rotated(Vector3.UP, -turn)
		var to: Vector2 = _guide_to(spot, float(shape["wall"]) - float(shape["front"]), Vector2(-way.x, -way.z), float(shape["half"]))
		if to != Vector2.ZERO:
			var along: Vector3 = Vector3(-to.x, 0.0, 0.0).rotated(Vector3.UP, turn)
			return Vector2(along.x, along.z)
	return Vector2.ZERO


## For a tamer at `spot` pushing `way` at a wall along x at z `edge`, with an opening `half` to either side of x 0.
static func _guide_to(spot: Vector3, edge: float, way: Vector2, half: float) -> Vector2:
	var near: float = edge - spot.z
	if way.y < GUIDE_POINTS or near < 0.0 or near > GUIDE_NEAR or absf(spot.x) > half + GUIDE_ASIDE:
		return Vector2.ZERO
	# None while it fits through as it is.
	var off: float = absf(spot.x) - maxf(half - TAMER_RADIUS - 0.05, 0.0)
	return Vector2(-signf(spot.x) * clampf(off / 0.25, 0.0, 1.0), 0.0) if off > 0.0 else Vector2.ZERO


## The house whose open doorway the tamer has just come into, or -1.
func door_walked_through() -> int:
	if houses == null:
		return -1
	var near: float = ENTER_RIDING if tamer.is_riding() else ENTER_BEFORE
	for i: int in houses.shapes.size():
		if not houses.doorway_open(i):
			continue
		var local: Vector3 = (houses.get_child(i) as Node3D).to_local(tamer.global_position)
		var shape: Dictionary = houses.shapes[i]
		var wall: float = shape["wall"]
		if absf(local.x - float(shape["door_x"])) < float(shape["half"]) \
				and local.z < wall + near and local.z > wall - float(shape["hall"]) - 0.5:
			return i
	return -1


## True once the tamer's middle has gone out through the room's door gap.
func walked_out_of_room() -> bool:
	var local: Vector3 = tamer.global_position - BuildingList.room_origin(building)
	return local.z > BuildingList.room_size(building).y / 2.0 + LEAVE_PAST


## Where the tamer stands just inside building `name`'s room, facing in (north): ROOM_ARRIVE in from
## the door gap, or further out towards it where a block would overlap the tamer there, but never
## past ARRIVE_MOST.
static func room_arrival(name: String) -> Vector3:
	var half: float = BuildingList.room_size(name).y / 2.0
	var z: float = half - ROOM_ARRIVE
	var blocks: Array[Rect2] = BuildingList.blocks(name)
	var corners: PackedFloat32Array = BuildingList.corners(name)
	# Stepping out towards the door (never past ARRIVE_MOST) until clear of every block.
	var most: float = half - ARRIVE_MOST
	while z < most and not _clear_at(blocks, corners, z):
		z = minf(z + 0.01, most)
	if not _clear_at(blocks, corners, z):
		push_warning("BuildingDoors: no spot inside the %s room's door is clear of its furniture; the tamer arrives touching it" % name)
	return BuildingList.room_origin(name) + Vector3(0.0, 0.0, z)


## True when the tamer standing at (0, z) in a room keeps clear of every block (with its corner
## radius, BuildingList).
static func _clear_at(blocks: Array[Rect2], corners: PackedFloat32Array, z: float) -> bool:
	for k: int in blocks.size():
		if BuildingList.block_gap(blocks[k], corners[k], Vector2(0.0, z)) < TAMER_RADIUS + 0.05:
			return false
	return true


## Where the tamer stands coming out of Hearthfield's house `index`, on its step, and which way it
## faces (yaw).
static func doorstep(index: int) -> Array:
	return _step_from(TownLayout.door_of(index), TownLayout.house_shape(index))


## The same for house `index` of the houses the doors lead from now (Hearthfield's or a place's).
func step_out_of(index: int) -> Array:
	return _step_from(houses.door_of(index), houses.shapes[index])


static func _step_from(door: Array[Vector3], shape: Dictionary) -> Array:
	var out: Vector3 = door[1]
	var porch: float = float(shape["front"]) - float(shape["wall"])
	return [door[0] + out * (porch + STEP_OUT), atan2(-out.x, -out.z)]


## Where the tamer appears coming out of house `index`: the furthest of COME_OUT with room for it.
func come_out_of(index: int) -> Vector3:
	var door: Array[Vector3] = houses.door_of(index)
	var edge: Vector3 = door[0] + door[1] * (float(houses.shapes[index]["front"]) - float(houses.shapes[index]["wall"]))
	var body: CollisionShape3D = tamer.get_node("Shape") as CollisionShape3D
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = body.shape
	query.collision_mask = tamer.collision_mask
	query.exclude = [tamer.get_rid()]
	for far: float in COME_OUT:
		var spot: Vector3 = edge + door[1] * far
		query.transform = Transform3D(Basis(), spot + body.position + Vector3.UP * 0.05)
		if tamer.get_world_3d().direct_space_state.intersect_shape(query, 1).is_empty():
			return spot
	return edge + door[1] * COME_OUT[-1]


## The street's way out of house `index`'s door as a turn from the room's (south).
func _turn_out_of(index: int) -> float:
	var out: Vector3 = houses.door_of(index)[1]
	return atan2(out.x, out.z)


func _go_in(index: int) -> void:
	house = index
	building = houses.buildings[index]
	trips_in += 1
	var door: Array[Vector3] = houses.door_of(index)
	_melt_from(door[0] + Vector3.UP)
	_show_outdoors(false)
	tamer.indoors = true
	camera.room = BuildingList.room_origin(building)
	camera.carry_over(room_arrival(building), -_turn_out_of(index))
	trip = Trip.COMING_IN


## Goes in by a door that is no house's (a secret quest's, QuestDoor), to its room `name` (BuildingList.hidden): `door` is the
## door in the world, `out` the spot before it to come out at, `yaw` the way the tamer faces there.
func go_through(name: String, door: Vector3, out: Vector3, yaw: float) -> void:
	if trip != Trip.OUTSIDE:
		return
	house = -1
	building = name
	_outside = out
	_outside_yaw = yaw
	trips_in += 1
	_melt_from(door + Vector3.UP)
	_show_outdoors(false)
	tamer.indoors = true
	camera.room = BuildingList.room_origin(name)
	camera.carry_over(room_arrival(name), -wrapf(yaw + PI, -PI, PI))
	trip = Trip.COMING_IN


## True while the tamer is in a secret quest's room.
func in_hidden() -> bool:
	return is_inside() and BuildingList.hidden.has(building)


## Where the tamer stands outside while it is in a quest's room (StoryPlace keeps this: the game opens before the door again).
func way_out() -> Array:
	return [_outside, _outside_yaw]


func _go_out() -> void:
	trips_out += 1
	if house < 0:
		_melt_from(tamer.global_position + Vector3.UP)
		_show_outdoors(true)
		tamer.indoors = false
		camera.room = null
		camera.come_out(_outside, wrapf(_outside_yaw + PI, -PI, PI), _outside_yaw)
		trip = Trip.COMING_OUT
		return
	var turn: float = _turn_out_of(house)
	_melt_from(tamer.global_position + Vector3.UP)
	_show_outdoors(true)
	tamer.indoors = false
	camera.room = null
	camera.come_out(come_out_of(house), turn, float(step_out_of(house)[1]))
	houses.hold_open(house)
	trip = Trip.COMING_OUT


## The view on the screen now melts away from `spot` in the world outwards.
func _melt_from(spot: Vector3) -> void:
	_change.begin(camera.unproject_position(spot) if camera.is_inside_tree() and not camera.is_position_behind(spot) else camera.get_viewport().get_visible_rect().size / 2.0)


## The new view is all there: the trip is over.
func _come_to_rest() -> void:
	if trip == Trip.COMING_IN:
		trip = Trip.INSIDE
		entered.emit(building)
		return
	var was: String = building
	trip = Trip.OUTSIDE
	house = -1
	building = ""
	left.emit(was)


## Puts an end to any trip under way, at `next`, and gives the player the tamer.
func _arrive(next: Trip) -> void:
	trip = next
	tamer.held = false
	tamer.held_push = Vector2.ZERO
	_change.stop()


## Shows (or hides) every outdoor part of the world: the World's 3D children not in SHOWN_INSIDE; and
## has DayCycle light a room as indoors (the same light at any hour) or the town for the real hour.
func _show_outdoors(on: bool) -> void:
	var day: DayCycle = tamer.get_parent().get_node_or_null("DayCycle") as DayCycle
	if day != null:
		day.indoors = not on
		day.apply()
	if not on:
		# Added to, never cleared here: hiding twice (already in a room) still remembers the first.
		for part: Node in tamer.get_parent().get_children():
			if part is Node3D and not SHOWN_INSIDE.has(part.name) and (part as Node3D).visible:
				(part as Node3D).visible = false
				_hidden.append(part as Node3D)
	else:
		# Only what was hidden for the room: a part hidden for its own reasons stays hidden.
		for part: Node3D in _hidden:
			if is_instance_valid(part):
				part.visible = true
		_hidden.clear()


## Stands the tamer in `name`'s room at `at`, facing `yaw`, with no change to see: the room camera, the indoor
## light and the outdoors hidden, as at the end of walking in (Story Mode coming back from the pack
## screen into the shop, RoomLife).
func start_inside(name: String, at: Vector3, yaw: float) -> void:
	house = houses.buildings.find(name)
	if house < 0:
		push_warning("BuildingDoors: no house holds the building %s; staying in the town" % name)
		return
	building = name
	_show_outdoors(false)
	tamer.indoors = true
	tamer.place_at(at, yaw)
	camera.room = BuildingList.room_origin(name)
	camera.snap()
	_arrive(Trip.INSIDE)


## True while the outdoor parts are drawn (tests read this): the houses the doors lead from now.
func outdoors_shown() -> bool:
	return houses.is_visible_in_tree()
