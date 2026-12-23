extends GameTest
## The island's places as data (GamePlaces, PlaceMaps), with no screen: which places a save opens
## (road flags, or the badge before), what a closed one says, that an old save's remembered place
## still reads and an unknown or closed one falls back; every place's layout is tidy (nothing stands
## on a path, a door step, the signpost or another thing; the wild path and the homes of its titans
## are clear); its wild titans are real, not the story's stars, and their levels rise from place to
## place; and no place lies on Hearthfield, its rooms or another place.

## The story's stars and the titans that come after the ending: never met in the wild.
const NOT_WILD: Array[String] = ["hackerlord", "hackeen", "darklord", "diamondknite", "obsidraan", "crownadon"]
## The levels of the wild titans, per place.
const LEVELS: Dictionary[String, Vector2i] = {
	"shellport": Vector2i(6, 9), "cinder-hollow": Vector2i(10, 13), "galecrest": Vector2i(14, 17),
	"starfall-summit": Vector2i(18, 22),
}
## The tamer's body round its middle, and a little room to pass between things.
const BODY: float = 0.35
const PASS: float = 0.9
## A blocking box whose bottom is higher than this is over the tamer's head (its body is 1.6 m tall),
## as a bridge's deck: it blocks nothing on the ground.
const HEAD: float = 2.5


func run() -> void:
	roads_open_from_the_save()
	old_saves_keep_their_place()
	for id: String in PlaceMaps.PLACES:
		layout_is_tidy(id)
		wild_titans_are_real(id)
	places_stand_apart()
	footsteps_know_the_ground()
	# The world kit's entry shapes (own props, trees, landmarks, terrain, own buildings) are read too.
	PlaceMaps.add_test_place(WorldKitDemo.ID, WorldKitDemo.data())
	layout_is_tidy(WorldKitDemo.ID)
	check(blocks_of(WorldKitDemo.ID).any(func(b: Array) -> bool: return str(b[0]).begins_with("landmark")), "the made-up place's landmark is a block")
	PlaceMaps.remove_test_place(WorldKitDemo.ID)


func roads_open_from_the_save() -> void:
	var none: Array[String] = []
	check(GamePlaces.opened(none, none) == ([GamePlaces.HEARTHFIELD] as Array[String]), "a new save: only Hearthfield")
	var first: Array[String] = ["first"]
	check(GamePlaces.opened(first, none) == (["hearthfield", "shellport"] as Array[String]), "the Sprout Badge opens Shellport")
	check(not GamePlaces.is_open("cinder-hollow", first, none), "but not Cinder Hollow")
	check(GamePlaces.why_closed("cinder-hollow", first, none) == "The road is closed. Win the Tide Badge first.", "a closed road says why (%s)" % GamePlaces.why_closed("cinder-hollow", first, none))
	check(GamePlaces.why_closed("shellport", none, none) == "The road is closed. Win the Sprout Badge first.", "Shellport's says the Sprout Badge")
	check(GamePlaces.why_closed("shellport", first, none).is_empty(), "an open one has nothing to say")
	var all: Array[String] = ["first", "tide", "ember", "gale"]
	check(GamePlaces.opened(all, none) == GamePlaces.ORDER, "four badges open every place")
	for id: String in GamePlaces.ORDER:
		var road: String = GamePlaces.PLACES[id]["road"]
		if road.is_empty():
			continue
		var flags: Array[String] = [road]
		check(GamePlaces.is_open(id, none, flags), "the flag %s opens %s with no badge" % [road, id])
		check(road == "road_" + id, "%s's road flag is road_%s" % [id, id])
	check(not GamePlaces.is_open("atlantis", all, none), "a place that is not one never opens")
	check(GamePlaces.gym_of("galecrest") == "gale" and GamePlaces.gym_of("nowhere") == GameGyms.FIRST, "each place's gym")


func old_saves_keep_their_place() -> void:
	var shellport: Dictionary = {"area": "shellport", "room": "", "x": -250.0, "y": 0.0, "z": 12.5, "yaw": 0.0}
	var first: Array[String] = ["hearthfield", "shellport"]
	check(GamePlaces.clean(shellport, first) == shellport, "an opened place is kept")
	check(GamePlaces.clean(shellport).is_empty(), "with no badge it is not (the start instead)")
	var cinder: Dictionary = shellport.duplicate()
	cinder["area"] = "cinder-hollow"
	check(GamePlaces.clean(cinder, first).is_empty(), "a place not opened yet falls back")
	var unknown: Dictionary = shellport.duplicate()
	unknown["area"] = "atlantis"
	check(GamePlaces.clean(unknown, GamePlaces.ORDER).is_empty(), "an unknown place falls back")
	var home: Dictionary = {"area": "hearthfield", "room": "shop", "x": 0.0, "y": 0.0, "z": 0.0, "yaw": 1.0}
	check(GamePlaces.clean(home) == home, "an old save's Hearthfield place reads as before")
	# An in-memory save, never written (no file is chosen).
	var save := GameSave.new()
	save.set_field("badges", ["first"])
	save.set_field("place", shellport)
	var party := Party.open(save, GameTitans.of(root))
	check(party.place == shellport, "a save with the Sprout Badge keeps its place in Shellport")
	check(party.set_place(cinder) == false and party.place == shellport, "and cannot be put in Cinder Hollow yet")
	save.set_field("flags", ["road_cinder-hollow"])
	save.set_field("place", cinder)
	party = Party.open(save, GameTitans.of(root))
	check(party.place == cinder, "the road's flag opens it")
	save.free()


## The town's things, the houses' boxes, the trees and blocking rocks (and the world kit's
## landmarks, own props and trees with blocks, and its terrain), each [name, Rect2 on the ground from
## the place's middle] (a landmark or own prop marked "against" adds true: see joined()). Entries
## are read in every shape the kit allows (PlaceKit.prop_spec, tree_spec) and the place's own
## buildings' sizes (PlaceMaps.building_shape); own "block" boxes as the game builds them (own_block).
func blocks_of(id: String) -> Array[Array]:
	var data: Dictionary = PlaceMaps.of(id)
	var out: Array[Array] = []
	for house: Array in data["houses"]:
		var shape: Dictionary = PlaceMaps.building_shape(id, house[0])
		var size: Vector3 = shape["size"]
		out.append(["house " + str(house[0]), Rect2((house[1] as Vector2) - Vector2(size.x, size.z) / 2.0, Vector2(size.x, size.z))])
	for entry: Variant in data["props"]:
		var prop: Dictionary = PlaceKit.prop_spec(entry)
		var at: Vector2 = prop["at"]
		var own_box: Vector3 = prop["block"]
		if own_box != Vector3.ZERO:
			var spot: Variant = own_block(at, own_box, prop["block_at"], float(prop["turn"]))
			if spot != null:
				out.append(["%s at %s" % [prop["model"], at], spot, entry is Dictionary and bool((entry as Dictionary).get("against", false))])
		elif TownLayout.PROP_BLOCKS.has(str(prop["model"])):
			var box: AABB = TownLayout.prop_box(prop["model"], Vector3(at.x, 0.0, at.y), float(prop["turn"]))
			var grow: float = float(prop["scale"])
			var middle := Vector2(box.get_center().x, box.get_center().z)
			var flat := Vector2(box.size.x, box.size.z) * grow
			out.append(["%s at %s" % [prop["model"], at], Rect2(at + (middle - at) * grow - flat / 2.0, flat)])
	var sign: AABB = TownLayout.prop_box("sign", Vector3(PlaceMaps.SIGN.x, 0.0, PlaceMaps.SIGN.y), 0.0)
	out.append(["the signpost", Rect2(Vector2(sign.position.x, sign.position.z), Vector2(sign.size.x, sign.size.z))])
	for i: int in (data["trees"] as Array).size():
		var tree: Dictionary = PlaceKit.tree_spec(data["trees"][i], i)
		if bool(tree["block"]):
			out.append(["tree at %s" % tree["at"], around(tree["at"], float(tree["radius"]))])
	for mark: Dictionary in data.get("landmarks", []):
		if mark.has("block"):
			var spot: Variant = own_block(mark["at"], mark["block"], mark.get("block_at", Vector3.INF), float(mark.get("turn", 0.0)))
			if spot != null:
				out.append(["landmark at %s" % mark["at"], spot, bool(mark.get("against", false))])
	out.append_array(terrain_blocks(data))
	for rock: Array in data["rocks"]:
		if not WildLayout.PROP_BLOCKS.has(rock[0]):
			continue
		var size3: Vector3 = (WildLayout.PROP_BLOCKS[rock[0]][0] as Vector3) * float(rock[3])
		# Turned any way: its box's half diagonal round its foot.
		var reach: float = Vector2(size3.x, size3.z).length() / 2.0
		out.append(["%s at %s" % [rock[0], rock[1]], Rect2((rock[1] as Vector2) - Vector2(reach, reach), Vector2(2.0 * reach, 2.0 * reach))])
	for pond: Array in data["water"]:
		var radius: float = pond[1]
		out.append(["pond at %s" % pond[0], Rect2((pond[0] as Vector2) - Vector2(radius, radius), Vector2(2.0 * radius, 2.0 * radius))])
	return out


## A square round `middle` reaching `reach` each way (a box turned any way fits in its half diagonal).
func around(middle: Vector2, reach: float) -> Rect2:
	return Rect2(middle - Vector2(reach, reach), Vector2(2.0 * reach, 2.0 * reach))


## The ground under an own "block" box of a prop or landmark at `at`, as the game builds it
## (PlaceKit.box_shape): `size`, its middle `block_at` from the foot (Vector3.INF: resting on the
## ground at the foot), both turned with it `turn` degrees. The box's turned outline is held in its
## axis-aligned rectangle. null when the box's bottom is over the tamer's head (it blocks nothing on
## the ground).
func own_block(at: Vector2, size: Vector3, block_at: Vector3, turn: float) -> Variant:
	var middle: Vector3 = block_at if block_at != Vector3.INF else Vector3(0.0, size.y / 2.0, 0.0)
	if middle.y - size.y / 2.0 > HEAD:
		return null
	var angle: float = deg_to_rad(turn)
	var centre: Vector2 = at + Vector2(middle.x, middle.z).rotated(-angle)
	var half := Vector2(absf(cos(angle)) * size.x + absf(sin(angle)) * size.z, absf(sin(angle)) * size.x + absf(cos(angle)) * size.z) / 2.0
	return Rect2(centre - half, 2.0 * half)


## The world kit's terrain that blocks (PlaceTerrain), as blocks_of's entries: hills, banks, steps,
## ponds, and squares along each river.
func terrain_blocks(data: Dictionary) -> Array[Array]:
	var terrain: Dictionary = data.get("terrain", {})
	var out: Array[Array] = []
	for hill: Dictionary in terrain.get("hills", []):
		if bool(hill.get("block", true)):
			var size: Vector2 = hill.get("size", Vector2(8.0, 8.0))
			out.append(["hill at %s" % hill["at"], around(hill["at"], minf(size.x, size.y) / 2.0 * PlaceTerrain.HILL_BLOCK)])
	for bank: Dictionary in terrain.get("banks", []):
		var size: Vector3 = bank.get("size", Vector3(6.0, 0.8, 1.5))
		out.append(["bank at %s" % bank["at"], around(bank["at"], Vector2(size.x, size.z).length() / 2.0)])
	for flight: Dictionary in terrain.get("steps", []):
		var size: Vector3 = flight.get("size", Vector3(3.0, 0.2, 0.4))
		var depth: float = size.z * int(flight.get("count", 4))
		out.append(["steps at %s" % flight["at"], around(flight["at"], Vector2(size.x, depth).length())])
	for pond: Dictionary in terrain.get("ponds", []):
		out.append(["pond at %s" % pond["at"], around(pond["at"], float(pond.get("radius", 3.0)))])
	for river: Dictionary in terrain.get("rivers", []):
		var points: Array = river["points"]
		var half: float = float(river.get("width", 3.0)) / 2.0
		for k: int in points.size() - 1:
			for t: int in 11:
				var p: Vector2 = (points[k] as Vector2).lerp(points[k + 1], t / 10.0)
				out.append(["river at %s" % p, around(p, half)])
	return out


## Where nothing may stand: the town's paths (and each door's step), the wild path, the start.
func keep_clear(id: String) -> Array[Array]:
	var out: Array[Array] = []
	for path: Array in PlaceMaps.paths(id):
		var size: Vector2 = path[1]
		out.append(["a path", Rect2((path[0] as Vector2) - size / 2.0, size)])
	for house: Array in PlaceMaps.of(id)["houses"]:
		var door: Vector2 = PlaceMaps.door_spot_in(id, house)
		out.append(["the %s's step" % house[0], Rect2(door - Vector2(TownLayout.STEP_HALF_WIDTH, 0.0), Vector2(2.0 * TownLayout.STEP_HALF_WIDTH, TownLayout.STEP_DEPTH))])
	var corners: Array = PlaceMaps.of(id)["wild_path"]
	for i: int in corners.size() - 1:
		var a: Vector2 = corners[i]
		var b: Vector2 = corners[i + 1]
		for k: int in 11:
			var p: Vector2 = a.lerp(b, k / 10.0)
			var half: float = PlaceMaps.WILD_PATH_WIDTH / 2.0
			out.append(["the wild path", Rect2(p - Vector2(half, half), Vector2(2.0 * half, 2.0 * half))])
	out.append(["the start", Rect2(PlaceMaps.START - Vector2(1.0, 1.0), Vector2(2.0, 2.0))])
	return out


func inside_place(spot: Rect2) -> bool:
	var town := Rect2(-PlaceMaps.TOWN_HALF, -PlaceMaps.TOWN_HALF, 2.0 * PlaceMaps.TOWN_HALF, 2.0 * PlaceMaps.TOWN_HALF).grow(-0.5)
	var wild := Rect2(-PlaceMaps.WILD_HALF, PlaceMaps.WILD_NORTH, 2.0 * PlaceMaps.WILD_HALF, -PlaceMaps.WILD_NORTH - PlaceMaps.TOWN_HALF).grow(-0.5)
	return town.encloses(spot) or wild.encloses(spot)


## A river's stretches and the ponds they run into are one water: they may touch.
func is_water(name: String) -> bool:
	return name.begins_with("river") or name.begins_with("pond")


## True when one of two blocks is a landmark or own prop marked "against" (docs/world-kit.md: built
## against a building or another landmark, or standing in the water, as its place's design says) and
## the other is a building, a landmark or water: those may touch. It is still kept off the paths,
## steps and the start, and apart from other props, trees and rocks.
func joined(a: Array, b: Array) -> bool:
	var against: Callable = func(block: Array) -> bool: return block.size() > 2 and bool(block[2])
	var built: Callable = func(block: Array) -> bool:
		var name: String = block[0]
		return name.begins_with("house") or name.begins_with("landmark") or is_water(name)
	return (against.call(a) and built.call(b)) or (against.call(b) and built.call(a))


func layout_is_tidy(id: String) -> void:
	var blocks: Array[Array] = blocks_of(id)
	var problems: Array[String] = []
	for i: int in blocks.size():
		# The kit's terrain and landmarks may stand at or past the hedges: scenery the tamer never reaches.
		var scenery: bool = ["hill", "bank", "steps", "river", "landmark"].any(func(kind: String) -> bool: return str(blocks[i][0]).begins_with(kind))
		if not scenery and not inside_place(blocks[i][1]):
			problems.append("%s is not inside the hedges" % blocks[i][0])
		for clear: Array in keep_clear(id):
			# A house's own door path and step start at its front: touching is not standing on.
			if (blocks[i][1] as Rect2).intersects((clear[1] as Rect2).grow(-0.05)):
				problems.append("%s stands on %s" % [blocks[i][0], clear[0]])
		for k: int in range(i + 1, blocks.size()):
			var row: bool = (str(blocks[i][0]).begins_with("fence") and str(blocks[k][0]).begins_with("fence")) \
					or (is_water(blocks[i][0]) and is_water(blocks[k][0]))
			if not row and not joined(blocks[i], blocks[k]) and (blocks[i][1] as Rect2).grow(BODY).intersects(blocks[k][1]):
				problems.append("%s is too near %s" % [blocks[i][0], blocks[k][0]])
	var data: Dictionary = PlaceMaps.of(id)
	for home: Vector2 in data["homes"]:
		for block: Array in blocks:
			if (block[1] as Rect2).grow(PASS).has_point(home):
				problems.append("a wild titan's home %s is in %s" % [home, block[0]])
	for patch: Array in data["grass"]:
		var rect := Rect2((patch[0] as Vector2) - (patch[1] as Vector2) / 2.0, patch[1])
		if not inside_place(rect):
			problems.append("tall grass at %s is not inside the hedges" % patch[0])
		for block: Array in blocks:
			if (block[1] as Rect2).has_point(patch[0]):
				problems.append("tall grass at %s has %s in its middle" % [patch[0], block[0]])
	check(problems.is_empty(), "%s: its layout is tidy (%s)" % [id, problems])
	check((data["houses"] as Array).map(func(h: Array) -> String: return h[0]).size() == 4, "%s: four buildings" % id)
	for name: String in BuildingList.NAMES:
		check((data["houses"] as Array).any(func(h: Array) -> bool: return h[0] == name), "%s: has a %s" % [id, name])
	check(PlaceMaps.paths(id).size() <= PathEdge.SHADER_PATHS, "%s: its paths fit the ground shader" % id)


func wild_titans_are_real(id: String) -> void:
	var data: Dictionary = PlaceMaps.of(id)
	for species: String in data["pool"]:
		check(GameTitans.of(root).get_titan(species) != null, "%s: %s is a titan" % [id, species])
		check(not NOT_WILD.has(species), "%s: %s is not one of the story's stars" % [id, species])
	check(data["levels"] == LEVELS[id], "%s: levels %s" % [id, data["levels"]])
	check((data["grass"] as Array).size() > 0 and (data["homes"] as Array).size() >= WildLife.WANDERERS, "%s: tall grass and homes for its wanderers" % id)


## GroundKind in a place: cobbles on its paths, wood on a door step, dirt on the wild path and a
## pond's shore, water in a pond and Shellport's sea, grass elsewhere.
func footsteps_know_the_ground() -> void:
	for id: String in PlaceMaps.PLACES:
		var data: Dictionary = PlaceMaps.of(id)
		var w: Callable = func(spot: Vector2) -> Vector3: return PlaceMaps.world(id, spot)
		var paved: StringName = GroundKind.COBBLE if not data.has("ground") else PlaceKit.path_step(data)
		check(GroundKind.at(w.call(PlaceMaps.START)) == paved, "%s: its paths' ground at the start (cobbles without its own)" % id)
		var door: Vector2 = PlaceMaps.door_spot_in(id, data["houses"][0])
		check(GroundKind.at(w.call(door + Vector2(0.0, TownLayout.STEP_DEPTH / 2.0))) == GroundKind.WOOD, "%s: wood on a door step" % id)
		check(GroundKind.at(w.call(data["wild_path"][1])) == GroundKind.DIRT, "%s: dirt on the wild path" % id)
		check(GroundKind.at(w.call(Vector2(-PlaceMaps.TOWN_HALF + 0.6, 6.0))) == GroundKind.GRASS, "%s: grass by the hedge" % id)
		for pond: Array in data["water"]:
			check(GroundKind.at(w.call(pond[0])) == GroundKind.WATER, "%s: water in a pond" % id)
			check(GroundKind.at(w.call((pond[0] as Vector2) + Vector2(float(pond[1]) + 0.4, 0.0))) == GroundKind.DIRT, "%s: mud on its shore" % id)
	check(GroundKind.at(PlaceMaps.world("shellport", Vector2(0.0, PlaceMaps.TOWN_HALF + 3.0))) == GroundKind.WATER, "Shellport: the sea is water")
	check(GroundKind.at(TownLayout.START) == GroundKind.COBBLE, "Hearthfield's start is still cobbles")
	# The story's people stand and walk on the ground they are on.
	var high: Vector3 = PlaceMaps.world("galecrest", Vector2(8.0, -40.0))
	check(is_zero_approx(StoryFigure.ground_height(high.x, high.z)), "a person in a place stands on its flat ground")
	check(is_equal_approx(StoryFigure.ground_height(5.0, -40.0), WildLayout.height(5.0, -40.0)), "and in Hearthfield on its land")


func places_stand_apart() -> void:
	var hearthfield := Rect2(-60.0, -100.0, 120.0, 100.0 + BuildingList.ROOMS_Z + 30.0)
	var rects: Array[Rect2] = []
	for id: String in PlaceMaps.PLACES:
		var rect: Rect2 = PlaceMaps.ground_rect(id)
		check(not rect.intersects(hearthfield), "%s lies away from Hearthfield and the rooms" % id)
		for other: Rect2 in rects:
			check(not rect.intersects(other.grow(20.0)), "%s lies away from the other places" % id)
		rects.append(rect)
		var far: float = maxf(Vector2(rect.position.x, rect.position.y).length(), Vector2(rect.end.x, rect.end.y).length())
		check(far < GamePlaces.WORLD_REACH, "%s is within the saved place's reach (%.0f m)" % [id, far])
		check(PlaceMaps.place_at(PlaceMaps.start(id)) == id and PlaceMaps.place_at(TownLayout.START).is_empty(), "%s: a spot knows its place" % id)
		check(rect.end.y < BuildingList.ROOMS_FROM_Z, "%s: nothing of it counts as a room" % id)
