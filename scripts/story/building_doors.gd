class_name BuildingDoors
extends Node
## Walking into the buildings and out again. When the tamer, on foot, steps through a house's open
## door (HouseLife opens it), the screen fades to dark while the tamer walks on into the hall, the
## tamer stands in that building's room (BuildingList: TownLayout.HOUSES names which), just inside
## its door gap, and the screen fades up while it takes a few steps in. The camera keeps its angle
## but comes in closer (FollowCamera.room). Walking out through the room's door gap does the same
## the other way: the tamer comes out onto the house's step facing away from the door, which stays
## open behind it until it walks off. The bike stays outside: the doorway is blocked to a rider and
## getting on is refused indoors (Tamer.indoors).
##
## While it fades the tamer is held (Tamer.held): the player's input waits, so a second push or tap
## cannot start another trip, and nothing can enter twice. One trip at a time: OUTSIDE -> GOING_IN
## -> COMING_IN -> INSIDE -> GOING_OUT -> COMING_OUT -> OUTSIDE.
## Built by scenes/story/build_story.gd as the screen's child "Doors".

enum Trip { OUTSIDE, GOING_IN, COMING_IN, INSIDE, GOING_OUT, COMING_OUT }

## The world's parts that stay drawn inside a room; everything else outdoors (town, wild area, trees,
## grass) is hidden while the tamer is in, so a room draws only itself (some of the outdoor rows have
## bounds so wide the camera never culls them).
const SHOWN_INSIDE: Array[StringName] = [&"Rooms", &"Tamer", &"Camera", &"Sun", &"WorldEnvironment", &"GroundMarks"]
## Seconds for each half of the fade (to dark, then up again).
const FADE_TIME: float = 0.3
## The veil's colour (the router's, so every fade in the game looks the same).
const VEIL: Color = Color(0.05, 0.07, 0.16)
## The tamer walks on this push while held (a walk, not a run: GameInput's walk tilt).
const WALK_PUSH: float = 0.5
## Going in starts once the tamer's middle is this far past the house's front wall, into the hall.
const ENTER_PAST: float = 0.05
## In a room: where the tamer appears, this far in from the front edge of the floor, and going out
## starts once its middle is this far past the front edge.
const ROOM_ARRIVE: float = 0.7
const ARRIVE_MOST: float = 0.4
## The tamer's body round its middle (build_story.gd's capsule).
const TAMER_RADIUS: float = 0.35
const LEAVE_PAST: float = 0.15
## Outside: where the tamer appears, on the step, this far out from the footprint's front edge.
const STEP_OUT: float = 0.55

## The tamer has arrived in a building's room, or back outside from it (tests listen).
signal entered(building: String)
signal left(building: String)

var tamer: Tamer
var camera: FollowCamera
## The houses whose doors lead in: Hearthfield's (World/Houses), or the place the tamer travelled to
## (PlaceTravel sets it).
var houses: HouseLife
var trip: Trip = Trip.OUTSIDE
## The house (its index in `houses`) the trip goes through, and its building's name.
var house: int = -1
var building: String = ""
var _time: float = 0.0
var _veil: ColorRect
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
	var layer := CanvasLayer.new()
	layer.name = "Fade"
	# Over the world and the stick, under the router's own veil.
	layer.layer = 50
	add_child(layer)
	_veil = ColorRect.new()
	_veil.name = "Veil"
	_veil.color = Color(VEIL, 0.0)
	_veil.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_veil.set_anchors_preset(Control.PRESET_FULL_RECT)
	_veil.visible = false
	layer.add_child(_veil)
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


## How dark the fade is now (0 clear, 1 dark).
func darkness() -> float:
	return _veil.color.a if _veil.visible else 0.0


## True while the tamer is in a room (or on its way there or back).
func is_inside() -> bool:
	return trip == Trip.COMING_IN or trip == Trip.INSIDE or trip == Trip.GOING_OUT


func _physics_process(delta: float) -> void:
	if tamer == null:
		return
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
			_fade_on(delta)


## The house whose open doorway the tamer has just stepped into, or -1.
func door_walked_through() -> int:
	if tamer.is_riding() or houses == null:
		return -1
	for i: int in houses.shapes.size():
		if not houses.doorway_open(i):
			continue
		var local: Vector3 = (houses.get_child(i) as Node3D).to_local(tamer.global_position)
		var shape: Dictionary = houses.shapes[i]
		var wall: float = shape["wall"]
		if absf(local.x - float(shape["door_x"])) < float(shape["half"]) \
				and local.z < wall - ENTER_PAST and local.z > wall - float(shape["hall"]) - 0.5:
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


func _go_in(index: int) -> void:
	house = index
	building = houses.buildings[index]
	trips_in += 1
	var out: Vector3 = houses.door_of(index)[1]
	_start(Trip.GOING_IN, Vector2(-out.x, -out.z) * WALK_PUSH)


func _go_out() -> void:
	trips_out += 1
	_start(Trip.GOING_OUT, Vector2(0.0, 1.0) * WALK_PUSH)


func _start(next: Trip, push: Vector2) -> void:
	trip = next
	_time = 0.0
	tamer.held = true
	tamer.held_push = push
	_veil.visible = true


## One step of a fade: the veil darkens (going) or clears (coming); at the end of the dark half the
## tamer is moved, at the end of the clear half the player has it back.
func _fade_on(delta: float) -> void:
	_time += delta
	var share: float = clampf(_time / FADE_TIME, 0.0, 1.0)
	var going: bool = trip == Trip.GOING_IN or trip == Trip.GOING_OUT
	_veil.color.a = share if going else 1.0 - share
	if share < 1.0:
		return
	_time = 0.0
	match trip:
		Trip.GOING_IN:
			_show_outdoors(false)
			tamer.indoors = true
			tamer.place_at(room_arrival(building))
			tamer.held_push = Vector2(0.0, -1.0) * WALK_PUSH
			camera.room = BuildingList.room_origin(building)
			camera.snap()
			trip = Trip.COMING_IN
		Trip.GOING_OUT:
			var step: Array = step_out_of(house)
			_show_outdoors(true)
			tamer.indoors = false
			tamer.place_at(step[0], float(step[1]))
			var out: Vector3 = houses.door_of(house)[1]
			tamer.held_push = Vector2(out.x, out.z) * WALK_PUSH
			houses.hold_open(house)
			camera.room = null
			camera.snap()
			trip = Trip.COMING_OUT
		Trip.COMING_IN:
			_arrive(Trip.INSIDE)
			entered.emit(building)
		Trip.COMING_OUT:
			var was: String = building
			_arrive(Trip.OUTSIDE)
			house = -1
			building = ""
			left.emit(was)


func _arrive(next: Trip) -> void:
	trip = next
	tamer.held = false
	tamer.held_push = Vector2.ZERO
	_veil.visible = false
	_veil.color.a = 0.0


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


## Stands the tamer in `name`'s room at `at`, facing `yaw`, with no fade: the room camera, the indoor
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
