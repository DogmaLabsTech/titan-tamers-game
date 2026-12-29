extends GameTest
## Starfall Summit's own models (assets/story/places/starfall-summit/): every model its
## place file names loads, draws its vertex colours and keeps within its triangle budget; the place file
## passes the world kit's own check; the four buildings have a Door and put nothing a tamer could walk
## into outside their footprint (so doors, steps and paths stay clear); every prop and tree stands on the
## ground (nothing floats, nothing sinks) except the few hung on something; the cloud sea stays low and
## outside where the tamer walks; the hats sit on heads; the fight stage has Starfall Summit's palette; Starfall Summit looks
## high and windswept (its cool light, its own benches and lanterns, mixed rhododendrons, cairns,
## flagged spruce, drifting fog); and its night shines (starlight glow, wheeling sparks, a dark cloud sea).
## Its meadow, trail and rhododendron drifts are test_summit_meadow.gd's. Layout (paths, doors, homes, grass
## kept clear) is tests/game/test_place_roads.gd's; walking the place,
## its doors, music and lamps are test_place_walk/visit_starfall_summit.gd's; the trainers spotting the
## tamer, test_chapter5.gd's.

const ID: String = "starfall-summit"
const DIR: String = "res://assets/story/places/starfall-summit/"
## Triangle budgets [lowest, highest] per kind of model (the Blender scripts' own, a little looser):
## buildings, the big landmarks, the cloud sea and ground details, the props, the trees and the hats.
const BUDGETS: Dictionary[String, Vector2i] = {
	# The four buildings are made with house_kit (round logs, framed windows, porches), like every
	# town's: they measure 8,770, 10,445, 9,526 and 9,402. The kit allows 14,000; this town is the slowest, so less here.
	"gap-shop": Vector2i(3000, 9500), "star-dome": Vector2i(3000, 11000), "cloud-inn": Vector2i(3000, 10000),
	"ranger-post": Vector2i(3000, 10000),
	"summit-arch": Vector2i(400, 2200), "star-lookout": Vector2i(1000, 4500), "cloudtop-ruins": Vector2i(800, 3500),
	"trail-shelter": Vector2i(600, 2500), "garden-loop": Vector2i(600, 2500), "gap-cairn": Vector2i(100, 900),
	"cloud-sea-south": Vector2i(1000, 8000), "cloud-sea-side": Vector2i(500, 5000), "cloud-sea-wild": Vector2i(500, 5000),
	"cloud-sea-far": Vector2i(500, 5000), "town-ground": Vector2i(1000, 3300), "wild-ground": Vector2i(1000, 6000),
	"trail": Vector2i(1200, 5200), "meadow-town": Vector2i(1500, 6000), "meadow-wild": Vector2i(2500, 7000),
}
## The towns' painted leaves (plant_import.gd) draw their vertex colours in a shader of their own.
const LEAF_SHADER: String = "res://assets/titans/look/look_leaves_tinted.gdshader"
const PROP_BUDGET: Vector2i = Vector2i(30, 1400)
const TREE_BUDGET: Vector2i = Vector2i(80, 700)
const HAT_BUDGET: Vector2i = Vector2i(40, 300)
## Hung on a wall, a rail or two posts (not standing on the ground), and the trail's half-sunk log steps.
const HUNG: Array[String] = ["quilt-rail", "snowshoe-rack", "bunting-line"]
const SUNK: Array[String] = ["log-step"]
## Above a kerb and below the tamer's head: a part outside a building's footprint at this height would
## stand in the tamer's way.
const KERB: float = 0.12
const HEAD: float = 1.7
## The cloud sea never rises higher than this (it is seen past the edges, it hides nothing).
const CLOUD_TOP: float = 3.6
## How far south of a north edge line a tall own tree would hide ground the tamer reaches (the camera looks
## from the south at about 60 degrees; a 5.5-7 m fir hides 3-4 m behind it).
const NEAR_NORTH: float = 4.0
## The largest size a young fir may have: young firs (and flagged spruce no taller than the tallest of them) may
## stand on walkable ground, as they hide only a little behind them (the_kit_accepts_the_place).
const YOUNG_MOST: float = 1.2
## The people who stand in Starfall Summit (data/story/chapter5.json, area "starfall-summit"): only they can be given
## a look here.
const PEOPLE_HERE: Array[String] = ["lumi", "comet", "nova", "orbit", "sol", "astra", "vega"]

var data: Dictionary


func run() -> void:
	data = PlaceMaps.of(ID)
	the_kit_accepts_the_place()
	var models: Dictionary[String, String] = own_models()
	check(models.size() >= 50, "the place names its own models (%d)" % models.size())
	for path: String in models:
		model_is_sound(path, models[path])
	buildings_have_doors_and_clear_fronts()
	clouds_stay_low_and_outside()
	the_fight_stage_is_summits()
	summit_is_high_and_windswept()
	its_night_shines()


## Every own model the place file names, path -> its kind (building, landmark, prop, tree, hat).
func own_models() -> Dictionary[String, String]:
	var out: Dictionary[String, String] = {}
	for building: String in data["buildings"]:
		out[str(data["buildings"][building]["model"])] = "building"
	for mark: Dictionary in data["landmarks"]:
		out[str(mark["model"])] = "landmark"
	for entry: Variant in data["props"]:
		var model: String = str(PlaceKit.prop_spec(entry)["model"])
		if model.begins_with(DIR):
			out[model] = "prop"
	for i: int in (data["trees"] as Array).size():
		var kind: String = str(PlaceKit.tree_spec(data["trees"][i], i)["kind"])
		if kind.begins_with(DIR):
			out[kind] = "tree"
	for who: String in data["people"]["who"]:
		var hat: String = str((data["people"]["who"][who] as Dictionary).get("hat", ""))
		if hat.begins_with(DIR):
			out[hat] = "hat"
	return out


func the_kit_accepts_the_place() -> void:
	var problems: PackedStringArray = PlaceKit.problems(data)
	check(problems.is_empty(), "the world kit finds nothing wrong with Starfall Summit's place file (%s)" % [problems])
	for name: String in ["buildings", "landmarks", "props", "trees", "ground", "light", "sky", "ambient", "music", "people"]:
		check(data.has(name), "Starfall Summit sets its own %s" % name)
	check((data["props"] as Array).size() >= 100, "Starfall Summit places its props (%d)" % (data["props"] as Array).size())
	# A tint sends a shared model through ModelRows, where it loses its own colours: Starfall Summit's shared props
	# (the bench, the small rocks) are drawn plain.
	for entry: Variant in data["props"]:
		var prop: Dictionary = PlaceKit.prop_spec(entry)
		if not str(prop["model"]).begins_with(DIR):
			check(not prop.has("tint") or prop["tint"] == Color.WHITE, "the shared %s at %s keeps its own colours (no tint)" % [prop["model"], prop["at"]])
	# Nothing that blocks stands in a tall grass patch (its whole rect, not only its middle).
	var blocks: Array[Array] = []
	for entry: Variant in data["props"]:
		var prop: Dictionary = PlaceKit.prop_spec(entry)
		var box: Vector3 = prop["block"]
		if box != Vector3.ZERO:
			blocks.append([prop["model"], (prop["at"] as Vector2) + shift_of(prop, float(prop["turn"])), half_of(box, float(prop["turn"]))])
	for mark: Dictionary in data["landmarks"]:
		if mark.has("block"):
			var box: Vector3 = mark["block"]
			blocks.append([mark["model"], (mark["at"] as Vector2) + shift_of(mark, float(mark.get("turn", 0.0))), half_of(box, float(mark.get("turn", 0.0)))])
	for i: int in (data["trees"] as Array).size():
		var tree: Dictionary = PlaceKit.tree_spec(data["trees"][i], i)
		if bool(tree["block"]):
			blocks.append(["a tree", tree["at"], Vector2.ONE * float(tree["radius"])])
	for patch: Array in data["grass"]:
		var rect := Rect2((patch[0] as Vector2) - (patch[1] as Vector2) / 2.0, patch[1])
		for block: Array in blocks:
			var reach: Vector2 = block[2]
			var foot := Rect2((block[1] as Vector2) - reach, 2.0 * reach)
			check(not foot.intersects(rect), "%s at %s keeps out of the tall grass at %s" % [block[0], block[1], patch[0]])
	# Own trees never fade: no fir but the young ones (and flagged spruce no taller) stands on ground the tamer walks with walkable ground NEAR_NORTH m
	# behind it (north), where it would hide the tamer. The tall ones stand outside the hedges.
	var young_size: float = 0.0
	for i: int in (data["trees"] as Array).size():
		var young: Dictionary = PlaceKit.tree_spec(data["trees"][i], i)
		if str(young["kind"]).ends_with("fir-young.glb"):
			young_size = maxf(young_size, float(young["size"]))
	check(young_size <= YOUNG_MOST, "no young fir is bigger than %s (%s)" % [YOUNG_MOST, young_size])
	var young_top: float = tree_height({"kind": DIR + "fir-young.glb", "size": young_size})
	for i: int in (data["trees"] as Array).size():
		var tree: Dictionary = PlaceKit.tree_spec(data["trees"][i], i)
		var at: Vector2 = tree["at"]
		if str(tree["kind"]).ends_with("fir-young.glb") or (str(tree["kind"]).ends_with("fir-flagged.glb") and tree_height(tree) <= young_top):
			continue
		var behind := Vector2(at.x, at.y - NEAR_NORTH)
		check(not (walkable(at) and walkable(behind)), "the tall fir at %s hides no ground the tamer walks behind it" % at)
	# Each townsperson given a look stands in Starfall Summit (a wrong id would silently do nothing).
	for who: String in data["people"]["who"]:
		check(PEOPLE_HERE.has(who), "%s, given a look, is one of Starfall Summit's people" % who)


func model_is_sound(path: String, kind: String) -> void:
	check(ResourceLoader.exists(path), "%s is made" % path)
	if not ResourceLoader.exists(path):
		return
	var model: Node3D = (load(path) as PackedScene).instantiate() as Node3D
	var name: String = path.get_file().get_basename()
	var tris: int = triangles(model)
	var budget: Vector2i = BUDGETS.get(name, {"prop": PROP_BUDGET, "tree": TREE_BUDGET, "hat": HAT_BUDGET}.get(kind, Vector2i(30, 6500)))
	check(tris >= budget.x and tris <= budget.y, "%s has %d triangles, within %s" % [name, tris, budget])
	var plain: int = 0
	for mesh: MeshInstance3D in meshes(model):
		for s: int in mesh.mesh.get_surface_count():
			var leaves: ShaderMaterial = mesh.mesh.surface_get_material(s) as ShaderMaterial
			if leaves != null and leaves.shader.resource_path == LEAF_SHADER:
				continue
			var material: BaseMaterial3D = mesh.mesh.surface_get_material(s) as BaseMaterial3D
			if material == null or not material.vertex_color_use_as_albedo:
				plain += 1
	check(plain == 0, "%s draws its vertex colours on every surface (%d do not)" % [name, plain])
	var box: AABB = bounds(model)
	if kind in ["prop", "tree"] and not HUNG.has(name):
		var lowest: float = -0.1 if SUNK.has(name) else -0.02
		check(box.position.y >= lowest and box.position.y <= 0.06, "%s stands on the ground (lowest point %.2f)" % [name, box.position.y])
	if kind == "landmark":
		check(box.position.y <= 0.06 and box.position.y >= -0.6, "%s reaches the ground (lowest %.2f)" % [name, box.position.y])
	if kind == "hat":
		# Its rim sits a little under the head's top (StoryFigure puts the hat's origin there).
		check(box.position.y < 0.0 and box.end.y < 0.25 and box.size.x < 0.7, "%s sits on a head (%s)" % [name, box])
	model.free()


## Each building: its Door is there, and outside its footprint it has only parts at its feet (a step, a
## stoop) or above the tamer's head (eaves, a porch roof, a sign board).
func buildings_have_doors_and_clear_fronts() -> void:
	for building: String in data["buildings"]:
		var shape: Dictionary = PlaceMaps.building_shape(ID, building)
		var model: Node3D = (load(str(shape["model"])) as PackedScene).instantiate() as Node3D
		check(model.find_child("Door", true, false) != null, "%s's model has its Door" % building)
		var size: Vector3 = shape["size"]
		var stray: int = 0
		var worst := Vector3.ZERO
		for p: Vector3 in points(model):
			if (absf(p.x) > size.x / 2.0 + 0.06 or absf(p.z) > size.z / 2.0 + 0.06) and p.y > KERB and p.y < HEAD:
				stray += 1
				worst = p
		check(stray == 0, "%s puts nothing in the way outside its footprint (%d points, e.g. %s)" % [building, stray, worst])
		model.free()


## The cloud sea: low (below CLOUD_TOP) and, wherever it rises above the ground's details, outside the
## town's and wild area's hedges, so it never covers a path or a tamer.
func clouds_stay_low_and_outside() -> void:
	var town := Rect2(-PlaceMaps.TOWN_HALF, -PlaceMaps.TOWN_HALF, 2.0 * PlaceMaps.TOWN_HALF, 2.0 * PlaceMaps.TOWN_HALF)
	var wild := Rect2(-PlaceMaps.WILD_HALF, PlaceMaps.WILD_NORTH, 2.0 * PlaceMaps.WILD_HALF, -PlaceMaps.WILD_NORTH - PlaceMaps.TOWN_HALF)
	for mark: Dictionary in data["landmarks"]:
		if not str(mark["model"]).get_file().begins_with("cloud-sea"):
			continue
		var model: Node3D = (load(str(mark["model"])) as PackedScene).instantiate() as Node3D
		var at: Vector2 = mark["at"]
		var turn: Transform3D = Transform3D(Basis(Vector3.UP, deg_to_rad(float(mark.get("turn", 0.0)))), Vector3(at.x, 0.0, at.y))
		var high: float = 0.0
		var inside: int = 0
		for p: Vector3 in points(model):
			var w: Vector3 = turn * p
			high = maxf(high, w.y)
			if w.y > 0.1 and (town.has_point(Vector2(w.x, w.z)) or wild.has_point(Vector2(w.x, w.z))):
				inside += 1
		check(high < CLOUD_TOP, "%s at %s stays low (top %.2f)" % [mark["model"], at, high])
		check(inside == 0, "%s at %s rises nowhere inside the hedges (%d points)" % [mark["model"], at, inside])
		model.free()


func the_fight_stage_is_summits() -> void:
	var look: Dictionary = FightPlaces.LOOKS[ID]
	check((look["ground"] as Array)[0] == (data["look"]["grass"] as Array)[0], "the fight's field is Starfall Summit's bald grass")
	check(str(look["weather"][0]) == "stars", "Starfall Summit's fights have stars")
	var own: int = 0
	for prop: Array in look["wild_props"]:
		var model: String = str(prop[0])
		if model.begins_with(DIR):
			own += 1
		var path: String = model if model.begins_with("res://") else "res://assets/story/wild/%s.glb" % model
		check(ResourceLoader.exists(path), "the fight's %s is a model" % model)
	check(own >= 3, "the fight stage stands Starfall Summit's own outcrops and rhododendrons round its field (%d)" % own)
	check(data["edge"] is Dictionary and str(data["edge"]["model"]) == DIR + "rail-fence.glb", "Starfall Summit's edge is its split-rail fence")


## How tall a tree entry stands (its model's height times its size).
func tree_height(tree: Dictionary) -> float:
	var model: Node3D = (load(str(tree["kind"])) as PackedScene).instantiate() as Node3D
	var tall: float = bounds(model).end.y * float(tree["size"])
	model.free()
	return tall


## Starfall Summit's own look against the valley towns: a cold blue-white light, a magenta dusk and a deep blue
## night; its own log benches and low stone lanterns instead of the shared benches and rows of tall lamps;
## rhododendrons in three colours, never three of one model side by side along the edge; cairns, wind-flagged
## spruce on the lip past the fence, fog drifting round the edges and the balds.
func summit_is_high_and_windswept() -> void:
	var light: Dictionary = data["light"]
	var sun: Color = light["sun"]
	var ambient: Color = light["ambient"]
	check(sun.b > sun.r and ambient.b > ambient.r, "Starfall Summit's sun and shade are cool, bluer than red (%s, %s)" % [sun, ambient])
	var tint: Dictionary = data["sky"]["tint"]
	var dusk: Color = tint["dusk"]
	check(dusk.r > dusk.g and dusk.b > dusk.g, "Starfall Summit's dusk is magenta (%s)" % dusk)
	check((tint["night"] as Color).get_luminance() < 0.5, "Starfall Summit's night haze sinks to a deep blue (%s)" % tint["night"])
	var counts: Dictionary[String, int] = {}
	var edge_row: Array[String] = []
	for entry: Variant in data["props"]:
		var prop: Dictionary = PlaceKit.prop_spec(entry)
		var name: String = str(prop["model"]).get_file().get_basename()
		counts[name] = counts.get(name, 0) + 1
		var at: Vector2 = prop["at"]
		if name.begins_with("rhodo-") and (absf(at.x) > PlaceMaps.TOWN_HALF + 1.0 or at.y > PlaceMaps.TOWN_HALF + 1.0) and at.y > -PlaceMaps.TOWN_HALF:
			edge_row.append(name)
	for shared: String in ["bench", "lamp-post"]:
		check(counts.get(shared, 0) == 0, "Starfall Summit uses its own, not the shared %s (%d)" % [shared, counts.get(shared, 0)])
	check(counts.get("lantern-post", 0) <= 4, "only the square keeps tall lantern posts (%d)" % counts.get("lantern-post", 0))
	check(counts.get("stone-lantern", 0) >= 3 and counts.get("log-bench", 0) >= 3, "Starfall Summit has its stone lanterns and log benches (%s)" % counts)
	var kinds: int = 0
	for name: String in ["rhodo-dome", "rhodo-catawba", "rhodo-blush"]:
		if counts.get(name, 0) >= 8:
			kinds += 1
	check(kinds == 3, "Starfall Summit's rhododendrons come in three models, each used often (%s)" % counts)
	check(edge_row.size() >= 20, "the rhododendron rows stand past the fence (%d)" % edge_row.size())
	for i: int in range(2, edge_row.size()):
		check(not (edge_row[i] == edge_row[i - 1] and edge_row[i] == edge_row[i - 2]), "no three %s side by side along the edge" % edge_row[i])
	check(counts.get("cairn", 0) >= 5, "cairns mark the trail and the lawns (%d)" % counts.get("cairn", 0))
	var flagged: int = 0
	var lip: int = 0
	for i: int in (data["trees"] as Array).size():
		var tree: Dictionary = PlaceKit.tree_spec(data["trees"][i], i)
		var at: Vector2 = tree["at"]
		if str(tree["kind"]).ends_with("fir-flagged.glb"):
			flagged += 1
		if at.y > -PlaceMaps.TOWN_HALF and (absf(at.x) > PlaceMaps.TOWN_HALF + 3.0 or at.y > PlaceMaps.TOWN_HALF + 3.0):
			lip += 1
	check(flagged >= 4, "wind-flagged spruce stand on the balds and the lip (%d)" % flagged)
	check(lip >= 10, "spruce stand on the land's lip past the town's fence (%d)" % lip)
	var fog: int = 0
	for mark: Dictionary in data["landmarks"]:
		if str(mark["model"]).ends_with("fog-drift.glb"):
			check(not is_zero_approx(float(mark.get("spin", 0.0))) and not mark.has("block"), "the fog at %s drifts and blocks nothing" % mark["at"])
			fog += 1
	check(fog >= 5, "fog drifts round Starfall Summit's edges and balds (%d)" % fog)
	var model: Node3D = (load(DIR + "fog-drift.glb") as PackedScene).instantiate() as Node3D
	check(bounds(model).end.y < 1.3, "the fog stays low, under the tamer's shoulders (top %.2f)" % bounds(model).end.y)
	model.free()


## Starfall Summit's night: stars on the ground and in the air glow cold blue (their Glow surfaces are star
## blue; DayCycle glows each its own colour), lanterns stay amber, the fog and sparks cast no shadow, and the
## cloud sea takes no ambient light, so it sinks into the dark at night instead of glowing paler than the town.
func its_night_shines() -> void:
	var summit: Dictionary = (load(DIR + "summit_import.gd") as GDScript).get_script_constant_map()
	for name: String in ["town-ground", "wild-ground", "star-dome", "star-stone", "telescope", "armillary", "star-sparks",
			"cloud-sea-south", "cloud-sea-side", "cloud-sea-wild"]:
		var colours: Array[Color] = glow_colours_of(DIR + name + ".glb")
		check(not colours.is_empty(), "%s has a Glow surface" % name)
		for colour: Color in colours:
			check(colour.b > 0.95 and colour.r < 0.75, "%s's stars glow cold blue at night (%s)" % [name, colour])
	for name: String in ["lantern-post", "stone-lantern"]:
		var colours: Array[Color] = glow_colours_of(DIR + name + ".glb")
		check(not colours.is_empty(), "%s has a lit lantern" % name)
		for colour: Color in colours:
			check(colour.r > colour.b + 0.3, "%s's lantern glows warm (%s)" % [name, colour])
	var sparks: int = 0
	for mark: Dictionary in data["landmarks"]:
		if str(mark["model"]).ends_with("star-sparks.glb"):
			check(not is_zero_approx(float(mark.get("spin", 0.0))), "the star sparks at %s wheel round" % mark["at"])
			sparks += 1
	check(sparks >= 4, "star sparks hang over the square, the star yard and the balds (%d)" % sparks)
	for name: String in summit["SHADOWLESS"]:
		var model: Node3D = (load(DIR + name + ".glb") as PackedScene).instantiate() as Node3D
		for mesh: MeshInstance3D in meshes(model):
			check(mesh.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, "%s casts no shadow" % name)
			for s: int in mesh.mesh.get_surface_count():
				var material: BaseMaterial3D = mesh.mesh.surface_get_material(s) as BaseMaterial3D
				if name == "fog-drift":
					check(material.transparency == BaseMaterial3D.TRANSPARENCY_ALPHA and is_equal_approx(material.albedo_color.a, summit["MIST_ALPHA"]),
						"the fog is a thin see-through mist (alpha %.2f)" % material.albedo_color.a)
		model.free()
	for name: String in summit["SUNLIT"]:
		var model: Node3D = (load(DIR + str(name) + ".glb") as PackedScene).instantiate() as Node3D
		var plain: int = 0
		for mesh: MeshInstance3D in meshes(model):
			for s: int in mesh.mesh.get_surface_count():
				var material: BaseMaterial3D = mesh.mesh.surface_get_material(s) as BaseMaterial3D
				if not DayCycle.is_glow(material):
					plain += 1
					check(material.disable_ambient_light and material.backlight_enabled,
						"%s's clouds take only the sun's and moon's light, let through softly on their shaded sides" % name)
		check(plain > 0, "%s has its clouds" % name)
		model.free()


## The colour each Glow surface of the model at `path` glows at night: DayCycle.glow_colour_of its vertex
## colours' average (as DayCycle works it out for a place's glow surfaces).
func glow_colours_of(path: String) -> Array[Color]:
	var model: Node3D = (load(path) as PackedScene).instantiate() as Node3D
	var found: Array[Color] = []
	for mesh: MeshInstance3D in meshes(model):
		for s: int in mesh.mesh.get_surface_count():
			var material: BaseMaterial3D = mesh.mesh.surface_get_material(s) as BaseMaterial3D
			if not DayCycle.is_glow(material):
				continue
			var colour: Color = material.albedo_color
			var coloured: bool = material.vertex_color_use_as_albedo and mesh.mesh.surface_get_format(s) & Mesh.ARRAY_FORMAT_COLOR
			check(coloured, "%s's Glow surface %d has its vertex colours" % [path.get_file(), s])
			if not coloured:
				continue
			var colours: PackedColorArray = mesh.mesh.surface_get_arrays(s)[Mesh.ARRAY_COLOR]
			var sum := Color(0.0, 0.0, 0.0, 0.0)
			for c: Color in colours:
				sum += c
			colour *= sum / maxf(colours.size(), 1.0)
			found.append(DayCycle.glow_colour_of(colour))
	model.free()
	return found


## Where an entry's block box sits from its foot: its block_at (x, z) turned with it (nothing without one).
func shift_of(entry: Dictionary, turn: float) -> Vector2:
	if not entry.has("block_at"):
		return Vector2.ZERO
	var at: Variant = entry["block_at"]
	# PlaceKit.prop_spec gives Vector3.INF for none.
	if at is Vector3 and not (at as Vector3).is_finite():
		return Vector2.ZERO
	var flat: Vector2 = Vector2((at as Vector3).x, (at as Vector3).z) if at is Vector3 else at as Vector2
	return flat.rotated(-deg_to_rad(turn))


## How far a block box reaches each way on the ground: its own half sizes when it is not turned (or turned
## a half or whole turn), else the half diagonal (turned any way).
func half_of(box: Vector3, turn: float) -> Vector2:
	if is_zero_approx(fmod(turn, 180.0)):
		return Vector2(box.x, box.z) / 2.0
	return Vector2.ONE * Vector2(box.x, box.z).length() / 2.0


## On the ground the tamer can walk: inside the town's or the wild area's hedges.
func walkable(at: Vector2) -> bool:
	var town := Rect2(-PlaceMaps.TOWN_HALF, -PlaceMaps.TOWN_HALF, 2.0 * PlaceMaps.TOWN_HALF, 2.0 * PlaceMaps.TOWN_HALF)
	var wild := Rect2(-PlaceMaps.WILD_HALF, PlaceMaps.WILD_NORTH, 2.0 * PlaceMaps.WILD_HALF, -PlaceMaps.WILD_NORTH - PlaceMaps.TOWN_HALF)
	return town.has_point(at) or wild.has_point(at)


func meshes(node: Node) -> Array[MeshInstance3D]:
	var out: Array[MeshInstance3D] = []
	for found: Node in node.find_children("*", "MeshInstance3D", true, false):
		if (found as MeshInstance3D).mesh != null:
			out.append(found as MeshInstance3D)
	return out


func triangles(node: Node) -> int:
	var count: int = 0
	for mesh: MeshInstance3D in meshes(node):
		for s: int in mesh.mesh.get_surface_count():
			var arrays: Array = mesh.mesh.surface_get_arrays(s)
			var index: Variant = arrays[Mesh.ARRAY_INDEX]
			count += (index as PackedInt32Array).size() / 3 if index != null else (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size() / 3
	return count


## Every vertex of `model`'s meshes in the model's own space.
func points(model: Node3D) -> PackedVector3Array:
	var out := PackedVector3Array()
	for mesh: MeshInstance3D in meshes(model):
		var to: Transform3D = model.global_transform.affine_inverse() * mesh.global_transform if mesh.is_inside_tree() else local_of(mesh, model)
		for s: int in mesh.mesh.get_surface_count():
			for v: Vector3 in mesh.mesh.surface_get_arrays(s)[Mesh.ARRAY_VERTEX] as PackedVector3Array:
				out.append(to * v)
	return out


## `node`'s transform in `root_node`'s space, from the parents between (the model is not in the tree).
func local_of(node: Node3D, root_node: Node3D) -> Transform3D:
	var t: Transform3D = Transform3D.IDENTITY
	var at: Node = node
	while at != null and at != root_node:
		if at is Node3D:
			t = (at as Node3D).transform * t
		at = at.get_parent()
	return t


func bounds(model: Node3D) -> AABB:
	var all: PackedVector3Array = points(model)
	var box := AABB(all[0], Vector3.ZERO)
	for p: Vector3 in all:
		box = box.expand(p)
	return box
