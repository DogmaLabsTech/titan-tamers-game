extends GameTest
## Galecrest's world-kit data (assets/story/places/galecrest/place.gd, written by make_place.gd from
## GaleLayout) is what the layout says, and nothing in it stands in the way: no blocking box or
## trunk lies on a town path, a door's step, the signpost, the wild path, a person's spot, a grass
## patch's middle, a wild home or a leg of the shared walk (tests/story/places_kit.gd); the kit draws
## no hedge and every edge line is lined with Galecrest's wall, railing and ledges, each piece on a line; no flat
## disc lies on a crosswalk, a puddle or the plaque; the painted grounds fit the place and draw under the lamps' light; the car park is out
## of reach; the wild is full; the fences block and the log stays; no model is placed twice on one spot; the
## landmarks stand inside the place and the backdrops where the layout puts them (the rail yard south
## of the street camera); every person of Galecrest wears their hat, except those who go bareheaded (PeopleLooks). A planted block on the street is
## caught. The sets (GaleLayout.SETS: small pieces joined into one model each) hold only pieces that
## neither block nor move, blender/sets.json is what the layout says, each set is placed once at the
## origin, and only the SHADOWED sets cast shadows (their .import says so).

const ID: String = "galecrest"
## The tamer's radius and a little room (m).
const ROOM: float = 0.45
## A box this high up (m) blocks nobody: the tamer is under 2 m tall.
const OVERHEAD: float = 2.2
## How finely a block's footprint is sampled (m).
const STEP: float = 0.1
## How far south of where it was built the rail yard must stand (m).
const RAIL_SOUTH: float = 9.0


func run() -> void:
	var data: Dictionary = PlaceMaps.of(ID)
	check(FileAccess.get_file_as_string(PlaceMaps.OWN_FILE % ID) == preload("res://assets/story/places/galecrest/make_place.gd").text(),
			"place.gd is what make_place.gd writes from the layout (run make_place.gd after changing it)")
	var blocks: Array[Array] = blocks_of(data)
	check(blocks.size() >= 30, "the place has its blocks (%d)" % blocks.size())
	var keep_clear: Array[Array] = clear_zones(data)
	var faults: PackedStringArray = []
	for block: Array in blocks:
		for zone: Array in keep_clear:
			if hits(block, zone):
				faults.append("%s at %s on %s" % [block[0], block[1], zone[0]])
	check(faults.is_empty(), "no block stands on a path, step, sign, person or walk (%s)" % ", ".join(faults))
	var planted: Array = ["planted", Vector2(0.0, 4.0), 0.0, Vector2(1.0, 1.0)]
	var caught: bool = keep_clear.any(func(zone: Array) -> bool: return hits(planted, zone))
	check(caught, "a block planted on Line Street is caught")
	hedges_are_covered(data)
	nothing_twice(data)
	var fences: Array = blocks.filter(func(block: Array) -> bool: return str(block[0]) == "split-rail-fence")
	check(fences.size() == GaleLayout.FENCES.size(), "each split-rail fence run blocks (%d)" % fences.size())
	check((data["rocks"] as Array).any(func(rock: Array) -> bool: return rock[0] == "log" and rock[1] == Vector2(-7.0, -21.5)),
			"the log at (-7, -21.5) stays (%s)" % [data["rocks"]])
	check(GaleLayout.on_a_mark(Vector2(0.0, -2.95), 0.0), "a disc on the crosswalk is caught")
	var on_marks: PackedStringArray = []
	var discs: Array = GaleLayout.placed().filter(func(item: Array) -> bool: return item[0] == "line-disc")
	check(discs.size() >= 5, "the line has its brass discs (%d)" % discs.size())
	for disc: Array in discs:
		if GaleLayout.on_a_mark(disc[1], 0.2):
			on_marks.append(str(disc[1]))
	check(on_marks.is_empty(), "no brass disc lies on a crosswalk or the plaque (%s)" % ", ".join(on_marks))
	landmarks_stand_right(data)
	sets_are_right(data)
	people_wear_hats()
	fight_stage_is_gales()
	painted_grounds_fit()
	marks_draw_under_the_light(data)
	var pools: float = DayCycle.beam_strength(1.0, data["light"])
	check(pools > 0.15 and pools < 0.35, "the neon's pools on the ground show at night, and the floodlights' cones stay soft (%.2f)" % pools)
	car_park_is_out_of_reach()
	wild_is_full(data)
	check((data.get("signpost", {}) as Dictionary).get("words", []) == ["Line Street"], "the signpost names Line Street")
	check(GamePlaces.miles(ID, GamePlaces.FERNWICK) == 5, "and Fernwick is 5 miles from Galecrest (%d)" % GamePlaces.miles(ID, GamePlaces.FERNWICK))


## Every blocking thing as [name, middle (Vector2, place space), turn (deg), half size (Vector2)].
## Trunks are squares round the trunk's circle.
static func blocks_of(data: Dictionary) -> Array[Array]:
	var out: Array[Array] = []
	for entry: Variant in data.get("props", []) + data.get("landmarks", []):
		var spec: Dictionary = PlaceKit.prop_spec(entry)
		var size: Vector3 = spec["block"]
		if size == Vector3.ZERO:
			continue
		var middle: Vector3 = spec["block_at"] if spec["block_at"] != Vector3.INF else Vector3(0.0, size.y / 2.0, 0.0)
		if middle.y - size.y / 2.0 >= OVERHEAD:
			continue  # The Wind Arch's span: the tamer walks under it.
		var turn: float = spec["turn"]
		var offset: Vector3 = middle.rotated(Vector3.UP, deg_to_rad(turn))
		out.append([str(spec["model"]).get_file().get_basename(), (spec["at"] as Vector2) + Vector2(offset.x, offset.z),
				turn, Vector2(size.x, size.z) / 2.0])
	var trees: Array = data.get("trees", [])
	for i: int in trees.size():
		var tree: Dictionary = PlaceKit.tree_spec(trees[i], i)
		if bool(tree["block"]):
			var r: float = float(tree["radius"])
			out.append(["tree %s" % str(tree["kind"]).get_file(), tree["at"], 0.0, Vector2(r, r)])
	return out


## What must stay free, each [what, kind, ...]: "rect" [middle, half size], "line" [from, to, half
## width], "spot" [middle, radius].
static func clear_zones(data: Dictionary) -> Array[Array]:
	var out: Array[Array] = []
	for path: Array in PlaceMaps.paths(ID):
		out.append(["the path at %s" % path[0], "rect", path[0], (path[1] as Vector2) / 2.0])
	for house: Array in data["houses"]:
		var door: Vector2 = PlaceMaps.door_spot_in(ID, house)
		out.append(["the %s's step" % house[0], "rect", door + Vector2(0.0, 0.9), Vector2(1.0, 1.0)])
	out.append(["the signpost", "spot", PlaceMaps.SIGN, 1.4])
	out.append(["the start", "spot", PlaceMaps.START, 1.2])
	var wild: Array = data["wild_path"]
	for i: int in wild.size() - 1:
		out.append(["the wild path", "line", wild[i], wild[i + 1], PlaceMaps.WILD_PATH_WIDTH / 2.0])
	for person: Array in people_spots():
		out.append(["%s's spot" % person[0], "spot", person[1], 0.9])
	for home: Vector2 in data["homes"]:
		out.append(["the wild home %s" % home, "spot", home, 0.8])
	# The shared walk (places_kit.gd walk_the_place): from the end of the wild path to each grass
	# patch and home and back.
	var last: Vector2 = wild[-1]
	for patch: Array in data["grass"]:
		out.append(["the walk to the grass at %s" % patch[0], "line", last, patch[0], ROOM])
	for home: Vector2 in data["homes"]:
		out.append(["the walk to %s" % home, "line", last, home, ROOM])
	var town: Array[Vector2] = [Vector2(0.0, 10.0), Vector2(-11.5, 10.0), Vector2(11.5, 10.0), Vector2(0.0, -1.0),
			Vector2(-12.5, -1.0), Vector2(12.5, -1.0)]
	for corner: Vector2 in town:
		out.append(["the walk's corner %s" % corner, "spot", corner, ROOM + 0.3])
	return out


## The people of Galecrest in data/story (town and wild): [id, spot].
static func people_spots() -> Array[Array]:
	var out: Array[Array] = []
	var book: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/story/chapter4.json"))
	for group: String in ["people", "trainers"]:
		var people: Dictionary = book.get(group, {})
		for who: String in people:
			var person: Dictionary = people[who]
			if str(person.get("area", "")) == ID and person.has("at"):
				out.append([who, Vector2(float(person["at"][0]), float(person["at"][1]))])
	return out


## True when block `block` overlaps zone `zone` (its footprint sampled every STEP).
static func hits(block: Array, zone: Array) -> bool:
	var middle: Vector2 = block[1]
	var half: Vector2 = block[3]
	var turn: float = deg_to_rad(float(block[2]))
	var x: float = -half.x
	while x <= half.x + 0.001:
		var z: float = -half.y
		while z <= half.y + 0.001:
			var local := Vector3(x, 0.0, z).rotated(Vector3.UP, turn)
			if inside(middle + Vector2(local.x, local.z), zone):
				return true
			z += STEP
		x += STEP
	return false


static func inside(p: Vector2, zone: Array) -> bool:
	match str(zone[1]):
		"rect":
			var d: Vector2 = (p - (zone[2] as Vector2)).abs()
			var half: Vector2 = zone[3]
			return d.x < half.x and d.y < half.y
		"line":
			var a: Vector2 = zone[2]
			var b: Vector2 = zone[3]
			return Geometry2D.get_closest_point_to_segment(p, a, b).distance_to(p) < float(zone[4])
		"spot":
			return p.distance_to(zone[2]) < float(zone[3])
	return false


## The kit draws no hedge ("edge": "none"); each edge line (PlaceMaps.hedges(), which still blocks)
## is lined with Galecrest's own pieces along its whole length, and every piece stands on a line.
func hedges_are_covered(data: Dictionary) -> void:
	check(str(data.get("edge", "")) == "none", "the kit draws no hedge round Galecrest (%s)" % data.get("edge", "hedge"))
	var pieces: Array[Vector2] = []
	for item: Array in placed(data):
		if str(item[0]) in [GaleLayout.WALL_PIECE, GaleLayout.RAILING_PIECE, "ledge-low", "ledge-high", "wall-pier"]:
			pieces.append(item[1])
	var bare: PackedStringArray = []
	for hedge: Array in PlaceMaps.hedges():
		var middle: Vector3 = hedge[0]
		var size: Vector3 = hedge[1]
		var along: Vector2 = Vector2.RIGHT if size.x > size.z else Vector2.DOWN
		var length: float = maxf(size.x, size.z)
		var t: float = -length / 2.0 + 0.6
		while t <= length / 2.0 - 0.6:
			var p := Vector2(middle.x, middle.z) + along * t
			if not pieces.any(func(q: Vector2) -> bool: return q.distance_to(p) < 1.6):
				bare.append(str(p))
				break
			t += 0.5
	check(bare.is_empty(), "every edge line is lined with the wall, railing and ledges (bare at %s)" % ", ".join(bare))
	var astray: PackedStringArray = []
	for piece: Vector2 in pieces:
		var on_hedge: bool = false
		for hedge: Array in PlaceMaps.hedges():
			var middle: Vector3 = hedge[0]
			var size: Vector3 = hedge[1]
			var d := Vector2(absf(piece.x - middle.x), absf(piece.y - middle.z))
			if d.x <= size.x / 2.0 + 0.5 and d.y <= size.z / 2.0 + 0.5:
				on_hedge = true
		if not on_hedge:
			astray.append(str(piece))
	check(astray.is_empty(), "every edge piece stands on an edge line (astray: %s)" % ", ".join(astray))


## No model is placed twice on the same spot (a copy hidden inside another costs draws and blocks).
func nothing_twice(data: Dictionary) -> void:
	var seen: Dictionary = {}
	var twice: PackedStringArray = []
	for item: Array in placed(data):
		var key: String = "%s %s" % [item[0], (item[1] as Vector2).snapped(Vector2(0.05, 0.05))]
		if seen.has(key):
			twice.append(key)
		seen[key] = true
	check(twice.is_empty(), "no model is placed twice on one spot (%s)" % ", ".join(twice))


## The landmarks stand inside the place (their foot within the hedges); each backdrop stands at its
## offset, the rail yard at least RAIL_SOUTH m south (nearer, its cars hide the town's start from the
## game's camera).
func landmarks_stand_right(data: Dictionary) -> void:
	var outside: PackedStringArray = []
	for mark: Dictionary in data["landmarks"]:
		var name: String = str(mark["model"]).get_file().get_basename()
		var at: Vector2 = mark["at"]
		if name in GaleLayout.set_models():
			check(at == Vector2.ZERO and not mark.has("block"), "the %s stands at the origin and blocks nothing (%s)" % [name, at])
			continue
		if GaleLayout.BACKDROPS.has(name):
			check(at == GaleLayout.BACKDROPS[name], "the %s backdrop stands at its offset (%s)" % [name, at])
			if name == "rail-yard":
				check(at.y >= RAIL_SOUTH, "the rail yard is out of the street camera's way (%s)" % at)
			continue
		if absf(at.x) > PlaceMaps.WILD_HALF or at.y > PlaceMaps.TOWN_HALF or at.y < PlaceMaps.WILD_NORTH:
			outside.append(name)
	check(outside.is_empty(), "every landmark stands inside the place (%s)" % ", ".join(outside))
	check((data["landmarks"] as Array).size() == GaleLayout.LANDMARKS.size() + GaleLayout.BACKDROPS.size() + GaleLayout.set_models().size(),
			"every landmark and backdrop is placed (%d)" % (data["landmarks"] as Array).size())


func people_wear_hats() -> void:
	for who: String in GaleLayout.HATS:
		var look: Dictionary = StoryLife.people_look(ID, who, "tamer")
		if who in PeopleLooks.BAREHEADED:
			check(not look.has("hat"), "%s goes bareheaded (%s)" % [who, look])
			continue
		check(str(look.get("hat", "")).ends_with(GaleLayout.HATS[who][0] + ".glb"), "%s wears the %s (%s)" % [who, GaleLayout.HATS[who][0], look])
	var spots: Array[Array] = people_spots()
	for person: Array in spots:
		check(GaleLayout.HATS.has(person[0]), "%s, in Galecrest, has a look of the place's" % person[0])


## Every placed piece, as [name, spot]: the place's props and the pieces joined into its sets.
static func placed(data: Dictionary) -> Array[Array]:
	var out: Array[Array] = []
	for entry: Variant in data["props"]:
		var spec: Dictionary = PlaceKit.prop_spec(entry)
		out.append([str(spec["model"]).get_file().get_basename(), spec["at"]])
	for set_name: String in GaleLayout.set_models():
		for item: Array in GaleLayout.set_items(set_name):
			out.append([item[0], item[1]])
	return out


## The sets hold no piece that blocks or moves (it would lose its box or its motion), no set piece is
## also a prop of its own, sets.json is what the layout says, each set's model exists, and only the
## SHADOWED sets cast shadows.
func sets_are_right(data: Dictionary) -> void:
	var moving: Array[String] = ["windpump", "weather-mast", "checker-flag", "ridge"]
	for set_name: String in GaleLayout.SETS:
		for name: String in GaleLayout.SETS[set_name]:
			check(not GaleLayout.BLOCKS.has(name) and name not in moving, "%s, in the %s, neither blocks nor moves" % [name, set_name])
	var joined: int = 0
	for set_name: String in GaleLayout.set_models():
		joined += GaleLayout.set_items(set_name).size()
	var pieces: int = GaleLayout.placed().filter(func(item: Array) -> bool: return not GaleLayout.set_of(item[0]).is_empty()).size()
	check(joined == pieces, "every set piece is in one set's area (%d of %d)" % [joined, pieces])
	for set_name: String in GaleLayout.set_models():
		check(not GaleLayout.set_items(set_name).is_empty(), "the %s has pieces" % set_name)
		check(ResourceLoader.exists(GaleLayout.model(set_name)), "the %s's model exists" % set_name)
		var scene: Node = (load(GaleLayout.model(set_name)) as PackedScene).instantiate()
		var body: MeshInstance3D = scene.find_child("Body", true, false) as MeshInstance3D
		var shadowless: bool = body == null or body.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		check(shadowless != (set_name in GaleLayout.SHADOWED),
				"the %s casts shadows only if SHADOWED (%s)" % [set_name, "off" if shadowless else "on"])
		# The lamps' own glass (set-lamps' "Lamps", for the pools of lamplight) never casts a shadow:
		# each of its surfaces would be drawn again in every shadow pass.
		var lamps: MeshInstance3D = scene.find_child("Lamps", true, false) as MeshInstance3D
		if lamps != null:
			check(lamps.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, "the %s's lamp glass casts no shadow" % set_name)
		scene.free()
	var own: PackedStringArray = []
	for entry: Variant in data["props"]:
		var name: String = str(PlaceKit.prop_spec(entry)["model"]).get_file().get_basename()
		if not GaleLayout.set_of(name).is_empty():
			own.append(name)
	check(own.is_empty(), "no set piece is also a prop of its own (%s)" % ", ".join(own))
	check(FileAccess.get_file_as_string("res://assets/story/places/galecrest/blender/sets.json") == GaleLayout.sets_json(),
			"blender/sets.json is what make_place.gd writes from the layout (run it, then build_sets.py)")


## Galecrest's fight stage shows Galecrest: Windy
## Pass's own Wind Arch, walnut and whirligigs stand round the field, and its grass is a real green.
func fight_stage_is_gales() -> void:
	var look: Dictionary = FightPlaces.LOOKS[ID]
	var models: Array = (look["wild_props"] as Array).map(func(p: Array) -> String: return str(p[0]).get_file().get_basename())
	for own: String in ["rock-arch", "walnut", "whirligig-red", "whirligig-blue", "storm-glass-big", "trail-lantern"]:
		check(own in models, "the fight stage has Galecrest's %s (%s)" % [own, models])
	var grass: Color = (look["ground"] as Array)[1]
	check(grass.get_luminance() <= 0.55 and grass.g - grass.b >= 0.25, "the fight stage's grass is a real green (%s)" % grass)
	# Behind a fight in the town, by the gym or in the wild: Galecrest's own landmarks, never a set or the
	# light cones (they stand at the origin, nearest to a tamer on Line Street).
	for spot: Vector2 in [Vector2(0.0, 10.0), Vector2(8.6, -5.0), Vector2(0.0, -30.0)]:
		var at: Vector3 = PlaceMaps.world(ID, spot)
		for wild: bool in [false, true]:
			var behind: Array[String] = FightPlaces.backdrop_of(ID, at, wild)
			var whole: Array[String] = behind.filter(func(path: String) -> bool:
				var name: String = path.get_file().get_basename()
				return ResourceLoader.exists(path) and not name.begins_with("set-") and name != "flood-beams")
			check(not behind.is_empty() and whole.size() == behind.size(), "a fight at %s has Galecrest's landmarks behind it (%s)" % [at, behind])


## The painted grounds (GaleLayout.GROUNDS, textures/make_ground.py), which tell Galecrest
## from Hearthfield by day: none overlaps another (which is drawn on top would be chance),
## each picture has its ground's shape, the west side's pavement is blue and the east side's red, the wild path's
## gravel lies along PlaceMaps' own path, the crosswalks are painted where GaleLayout.PAINTED says,
## and the car park covers the strip the start view shows past the railing.
func painted_grounds_fit() -> void:
	var grounds: Dictionary[String, Image] = {}
	var rects: Array[Rect2] = []
	for ground: Array in GaleLayout.GROUNDS:
		var file: String = "res://assets/story/places/galecrest/textures/%s.png" % ground[0]
		var image: Image = Image.load_from_file(ProjectSettings.globalize_path(file))
		check(image != null, "%s exists" % file)
		if image == null:
			return
		grounds[ground[0]] = image
		var size: Vector2 = ground[2]
		check(absf(float(image.get_width()) / image.get_height() - size.x / size.y) < 0.02, "%s has its ground's shape" % ground[0])
		var rect := Rect2((ground[1] as Vector2) - size / 2.0, size)
		check(not rects.any(func(other: Rect2) -> bool: return other.grow(-0.01).intersects(rect)), "%s lies over no other ground" % ground[0])
		rects.append(rect)
	var west: Color = mean_paint(grounds["ground-town"], rects[0], Rect2(-2.45, -12.0, 0.7, 8.0))
	var east: Color = mean_paint(grounds["ground-town"], rects[0], Rect2(1.75, -12.0, 0.7, 8.0))
	check(west.b > west.r * 1.5 and east.r > east.b * 1.5, "the west side's walk is blue and the east side's red (%s, %s)" % [west, east])
	var path: Array = PlaceMaps.PLACES[ID]["wild_path"]
	for i: int in path.size() - 1:
		for k: int in 5:
			var spot: Vector2 = (path[i] as Vector2).lerp(path[i + 1], (k + 0.5) / 5.0)
			var paint: Color = mean_paint(grounds["ground-ridge"], rects[1], Rect2(spot - Vector2.ONE * 0.5, Vector2.ONE))
			check(paint.a > 0.9 and paint.r > paint.b * 1.2, "the gravel lies on the wild path at %s (%s)" % [spot, paint])
	for trail: Array in GaleLayout.TRAILS:
		for i: int in trail.size() - 1:
			var spot: Vector2 = ((trail[i] as Vector2) + trail[i + 1]) / 2.0
			var paint: Color = mean_paint(grounds["ground-ridge"], rects[1], Rect2(spot - Vector2.ONE * 0.2, Vector2.ONE * 0.4))
			check(paint.a > 0.9 and paint.r > paint.g * 1.1, "a side trail is painted at %s (%s)" % [spot, paint])
	for crossing: Rect2 in GaleLayout.PAINTED.slice(0, 2):
		check(mean_paint(grounds["ground-town"], rects[0], crossing).a > 0.2, "a crosswalk is painted at %s" % crossing)
	var pond: Array = PlaceMaps.PLACES[ID]["water"][0]
	check(mean_paint(grounds["ground-ridge"], rects[1], Rect2((pond[0] as Vector2) - Vector2.ONE * 1.5, Vector2.ONE * 3.0)).a < 0.02,
			"nothing is painted over the spring")
	check(mean_paint(grounds["ground-south"], rects[2], Rect2(-12.0, 17.0, 24.0, 2.4)).a > 0.95, "the car park's paving is solid")
	check(rects[2].position.y <= PlaceMaps.TOWN_HALF + 0.5 and rects[2].end.y >= 20.0, "it fills what the start view shows past the railing (%s)" % rects[2])


## The mean colour (and alpha) of `image` (which covers `ground`, metres) over `area` (metres).
static func mean_paint(image: Image, ground: Rect2, area: Rect2) -> Color:
	var sum := Color(0.0, 0.0, 0.0, 0.0)
	for i: int in 12:
		for j: int in 12:
			var at: Vector2 = (area.position + area.size * Vector2(i + 0.5, j + 0.5) / 12.0 - ground.position) / ground.size
			sum += image.get_pixelv(Vector2i(at * Vector2(image.get_size())).clamp(Vector2i.ZERO, image.get_size() - Vector2i.ONE))
	return sum / 144.0


## The ground's marks are drawn before the lamp pools and the neon washes (priority 0): the town's painted
## ground, nearer the camera's side than the pools' middle, would cover every pool of light in the streets.
func marks_draw_under_the_light(data: Dictionary) -> void:
	var area := PlaceArea.new()
	area.id = ID
	area.data = data
	var node: Node3D = PlaceKit.marks(area)
	check(node.get_child_count() == GaleLayout.GROUNDS.size(), "every painted ground is a mark (%d)" % node.get_child_count())
	for quad: Node in node.get_children():
		var look: Material = ((quad as MeshInstance3D).mesh as PlaneMesh).material
		check(look.render_priority < 0, "%s draws before the light on the ground (priority %d)" % [quad.name, look.render_priority])
	node.free()
	area.free()


## The car park stands past the railing, where nobody walks, with cars on both sides of the walk in.
func car_park_is_out_of_reach() -> void:
	var sides: Dictionary[int, int] = {-1: 0, 1: 0}
	for item: Array in GaleLayout.CAR_PARK:
		var spot: Vector2 = item[1]
		check(spot.y > PlaceMaps.TOWN_HALF + 1.0, "the %s at %s stands past the railing" % [item[0], spot])
		if str(item[0]).begins_with("car-") and spot.y < 20.0:
			sides[signi(int(spot.x))] += 1
	check(sides[-1] >= 3 and sides[1] >= 3, "cars fill both sides of the start view's foot (%s)" % sides)


## Windy Pass is full: every stretch of it holds plants, the
## undergrowth keeps off the path, the spring and the tall grass and always grows the same, and the
## Wind Arch stands where the wild's first view (the tamer at WILD_SPOT) shows it.
const WILD_SPOT: Vector2 = Vector2(-1.0, -31.0)
func wild_is_full(data: Dictionary) -> void:
	for set_name: String in GaleLayout.set_models():
		if set_name.begins_with("set-wild"):
			var count: int = GaleLayout.set_items(set_name).size()
			check(count >= 10, "%s has %d pieces" % [set_name, count])
	var path: Array = data["wild_path"]
	var grown: Array[Array] = GaleLayout.undergrowth(path)
	check(grown == GaleLayout.undergrowth(path), "the undergrowth always grows the same")
	var want: int = 0
	for kind: Array in GaleLayout.UNDERGROWTH:
		want += int(kind[1])
	check(grown.size() == want, "all of it grows (%d of %d)" % [grown.size(), want])
	var astray: Array = grown.filter(func(plant: Array) -> bool: return not GaleLayout.grows_at(plant[1], path, data))
	check(astray.is_empty(), "none on the path, the spring or the tall grass (%s)" % [astray])
	check(not GaleLayout.grows_at(path[1], path, data), "a plant on the path is caught")
	check(not GaleLayout.grows_at(GaleLayout.TRAILS[0][1], path, data), "a plant on a side trail is caught")
	check(not GaleLayout.grows_at(GaleLayout.RILL[4], path, data), "a plant in the rill is caught")
	check(not GaleLayout.grows_at(GaleLayout.FENCES[2][0], path, data), "a plant in a fence is caught")
	check(not GaleLayout.grows_at((GaleLayout.WILD["storm-glass"][0][1] as Vector2) + Vector2(1.0, 0.0), path, data), "a plant on the storm glass is caught")
	check(not GaleLayout.grows_at(Vector2(-13.0, -52.5), path, data), "a plant inside the cave knoll is caught")
	check(not GaleLayout.grows_at(data["water"][0][0], path, data), "a plant in the spring is caught")
	check(not GaleLayout.grows_at(data["grass"][0][0], path, data), "a plant in the tall grass is caught")
	trails_are_open(data)
	for mark: Dictionary in data["landmarks"]:
		if str(mark["model"]).ends_with("rock-arch.glb"):
			var away: Vector2 = (mark["at"] as Vector2) - WILD_SPOT
			check(absf(away.x) < 14.0 and away.y < 0.0 and away.y > -8.0, "the wild's first view shows the Wind Arch (%s away)" % away)
			arch_is_open(data, mark["at"])


## The tamer can follow every side trail to its end (no fence stands across one).
func trails_are_open(data: Dictionary) -> void:
	var blocks: Array[Array] = blocks_of(data)
	var stops: PackedStringArray = []
	for trail: Array in GaleLayout.TRAILS:
		for i: int in trail.size() - 1:
			var lane: Array = ["trail", "line", trail[i], trail[i + 1], ROOM]
			for block: Array in blocks:
				if hits(block, lane):
					stops.append("%s at %s" % [block[0], block[1]])
	check(stops.is_empty(), "nothing stands across a side trail (%s)" % ", ".join(stops))


## The tamer can walk through the Wind Arch (no box fills its opening), and not through its legs.
func arch_is_open(data: Dictionary, middle: Vector2) -> void:
	var blocks: Array[Array] = blocks_of(data)
	var blocked: Callable = func(spot: Vector2) -> bool:
		var tamer: Array = ["tamer", "rect", spot, Vector2.ONE * ROOM]
		return blocks.any(func(block: Array) -> bool: return hits(block, tamer))
	for k: int in 9:
		var spot: Vector2 = middle + Vector2(0.0, -2.0 + 0.5 * k)
		check(not blocked.call(spot), "the way through the Wind Arch is open at %s" % spot)
	for leg: Vector2 in GaleLayout.ARCH_LEGS:
		check(blocked.call(middle + leg), "the arch's leg at %s blocks" % (middle + leg))
	for mark: Dictionary in data["landmarks"]:
		if mark["at"] == middle:
			var low: float = (mark["block_at"] as Vector3).y - (mark["block"] as Vector3).y / 2.0
			check(low >= OVERHEAD, "the arch's own box, which fades it when it hides the tamer, is overhead (%.1f m)" % low)
