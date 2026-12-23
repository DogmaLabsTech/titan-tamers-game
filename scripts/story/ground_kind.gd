class_name GroundKind
extends RefCounted
## What the ground is made of at a spot, for the footsteps and the bike's tyres (StorySound). It reads
## the same numbers the scene is built from: TownLayout's paths (cobbles, with their border), the
## porch steps (TownLayout.step_box(), wood), and in the wild area WildLayout's dirt path, the muddy
## shore round the pond, the bridge's planks (wood), the river's water and its muddy banks; the
## buildings' rooms are wooden floors. The island's other places read PlaceMaps the same way (their
## town paths, door steps, wild path, ponds and Shellport's sea; the world kit's path material,
## rivers and ponds: PlaceKit.path_step, PlaceTerrain.is_water). Everything else is grass.

const GRASS: StringName = &"grass"
const COBBLE: StringName = &"cobble"
const DIRT: StringName = &"dirt"
const WOOD: StringName = &"wood"
const ALL: Array[StringName] = [GRASS, COBBLE, DIRT, WOOD]
## The river's water: not in ALL, it has no footstep or tyre sound of its own
## and takes no prints (the tamer stops at its edge; a foot reaching past it is over water).
const WATER: StringName = &"water"

## The muddy shore reaches this far past the water's edge (wild_ground.gdshader paints about as far).
const SHORE: float = 0.8
## The river's muddy bank ends this far from its middle line (_wild and
## on_river_bank() share it).
const RIVER_MUD: float = WildLayout.RIVER_HALF + SHORE

## TownLayout.all_paths(), made once (it builds a new list each call; the layout never changes).
static var _paths: Array[Array] = []


## The ground under feet at `spot` (only x and z count).
static func at(spot: Vector3) -> StringName:
	# The rooms inside the buildings (BuildingList): wooden floors.
	if BuildingList.in_rooms(spot):
		return WOOD
	var place: String = PlaceMaps.place_at(spot)
	if not place.is_empty():
		return _place(place, spot - PlaceMaps.origin(place))
	if spot.z < WildLayout.SOUTH:
		return _wild(Vector2(spot.x, spot.z))
	return _town(spot)


static func _town(spot: Vector3) -> StringName:
	for i: int in TownLayout.HOUSES.size():
		var house: Array = TownLayout.HOUSES[i]
		var local: Vector3 = (spot - (house[1] as Vector3)).rotated(Vector3.UP, -deg_to_rad(float(house[2])))
		if TownLayout.step_box(i).has_point(Vector3(local.x, 0.0, local.z)):
			return WOOD
	if _paths.is_empty():
		_paths = TownLayout.all_paths()
	for path: Array in _paths:
		var middle: Vector3 = path[0]
		var half: Vector2 = (path[1] as Vector2) / 2.0 + Vector2.ONE * TownLayout.KERB_WIDTH
		if absf(spot.x - middle.x) <= half.x and absf(spot.z - middle.z) <= half.y:
			return COBBLE
	return GRASS


## The ground at `local` (from place `id`'s middle).
static func _place(id: String, local: Vector3) -> StringName:
	var spot := Vector2(local.x, local.z)
	var data: Dictionary = PlaceMaps.of(id)
	for house: Array in data["houses"]:
		var door: Vector2 = PlaceMaps.door_spot_in(id, house)
		if absf(spot.x - door.x) <= TownLayout.STEP_HALF_WIDTH and spot.y >= door.y and spot.y <= door.y + TownLayout.STEP_DEPTH:
			return WOOD
	if PlaceTerrain.is_water(data, spot):
		return WATER
	for path: Array in PlaceMaps.paths(id):
		var half: Vector2 = (path[1] as Vector2) / 2.0 + Vector2.ONE * TownLayout.KERB_WIDTH
		if absf(spot.x - (path[0] as Vector2).x) <= half.x and absf(spot.y - (path[0] as Vector2).y) <= half.y:
			return PlaceKit.path_step(data)
	for pond: Array in data["water"]:
		var away: float = spot.distance_to(pond[0])
		if away < float(pond[1]):
			return WATER
		if away <= float(pond[1]) + SHORE:
			return DIRT
	var sea: Array = data.get("sea", [])
	if not sea.is_empty() and Rect2((sea[0] as Vector2) - (sea[1] as Vector2) / 2.0, sea[1]).has_point(spot):
		return WATER
	var corners: Array = data["wild_path"]
	for i: int in corners.size() - 1:
		var near: Vector2 = Geometry2D.get_closest_point_to_segment(spot, corners[i], corners[i + 1])
		if spot.distance_to(near) <= PlaceMaps.WILD_PATH_WIDTH / 2.0:
			return DIRT
	return GRASS


static func _wild(spot: Vector2) -> StringName:
	# The river: the bridge's planks over it, its water, its muddy banks.
	if WildLayout.on_bridge(spot):
		return WOOD
	# One search of the river line per lookup.
	var river: float = WildLayout.river_at(spot).x
	if river < WildLayout.RIVER_HALF:
		return WATER
	if river <= RIVER_MUD:
		return DIRT
	if WildLayout.on_path(spot):
		return DIRT
	var pond := Vector2(WildLayout.POND_MIDDLE.x, WildLayout.POND_MIDDLE.z)
	if spot.distance_to(pond) <= WildLayout.POND_RADIUS + SHORE:
		return DIRT
	return GRASS


## True on the river's water or its wet bank strip, but not on the bridge's planks:
## GroundMarks reads its mud from here so the two never disagree.
static func on_river_bank(spot: Vector2) -> bool:
	return WildLayout.river_at(spot).x <= RIVER_MUD and not WildLayout.on_bridge(spot)
