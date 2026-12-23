extends GameTest
## Starfall Summit's meadow: its ground is deep green and gold, never purple; the trail's own surface covers the
## kit's plain strip all the way; the meadow's plants keep off the paths, the trail and the tall grass; the
## rhododendrons past the fence come in six shapes, in clumps of many sizes; and what lies on the ground costs
## no shadow pass. The models' budgets, colours and shadows (summit_import.gd's SHADOWLESS) are
## test_summit_town.gd's.

const ID: String = "starfall-summit"
const DIR: String = "res://assets/story/places/starfall-summit/"
## Higher than this over the ground a plant is in the way of the eye (flat stones and petals may lie anywhere).
const PLANT: float = 0.12
## The kit's strip lies at PlaceArea.LIFT and its corner discs reach 5 mm more.
const STRIP_TOP: float = 0.025

var data: Dictionary


func run() -> void:
	data = PlaceMaps.of(ID)
	ground_is_green_and_gold()
	trail_covers_the_strip()
	plants_keep_clear()
	rhododendrons_stand_in_drifts()
	low_things_cast_no_shadow()
	bank_is_lit_by_the_sky()
	fight_looks_over_the_clouds()


func ground_is_green_and_gold() -> void:
	var grass: Array = data["look"]["grass"]
	for i: int in 2:
		var green: Color = grass[i]
		check(green.g > green.r * 1.3 and green.g > green.b * 1.3, "Starfall Summit's grass %d is clearly green (%s)" % [i, green])
	var tall: Color = data["look"]["tall_grass"]
	check(tall.get_luminance() > 0.9, "the tall grass stays light, so a patch shows on the dark ground (%s)" % tall)
	check((grass[1] as Color).get_luminance() < 0.5, "and not pale (%s)" % grass[1])
	for gold: Color in [grass[2], data["ground"]["second"]]:
		check(gold.r > gold.b * 1.5 and gold.g > gold.b * 1.3, "its dry grass and sedge are gold, never purple (%s)" % gold)


## Every spot of the kit's strip (to its edge, its round end too) lies under the trail's surface.
func trail_covers_the_strip() -> void:
	var faces: PackedVector3Array = faces_of("trail")
	check(not faces.is_empty(), "Starfall Summit's trail is made")
	var corners: Array = data["wild_path"]
	var half: float = PlaceMaps.WILD_PATH_WIDTH / 2.0
	var bare: Array[Vector2] = []
	for i: int in corners.size() - 1:
		var a: Vector2 = corners[i]
		var b: Vector2 = corners[i + 1]
		var side: Vector2 = (b - a).normalized().orthogonal()
		var steps: int = ceili(a.distance_to(b) / 0.5)
		for k: int in steps + 1:
			for off: float in [-0.98, -0.5, 0.0, 0.5, 0.98]:
				var spot: Vector2 = a.lerp(b, float(k) / steps) + side * half * off
				if height_at(faces, spot) < STRIP_TOP:
					bare.append(spot)
	var end: Vector2 = corners[-1]
	for k: int in 9:
		var spot: Vector2 = end + Vector2.from_angle(PI + PI * k / 8.0) * half * 0.95
		if height_at(faces, spot) < STRIP_TOP:
			bare.append(spot)
	for i: int in range(1, corners.size() - 1):     # the round discs the kit lays where the strip bends
		for k: int in 24:
			var spot: Vector2 = (corners[i] as Vector2) + Vector2.from_angle(TAU * k / 24.0) * half * 0.97
			if height_at(faces, spot) < STRIP_TOP:
				bare.append(spot)
	check(bare.is_empty(), "the trail covers the plain strip everywhere (bare at %s)" % [bare])


## How high the highest of `faces` is over `spot` (-1 for none).
func height_at(faces: PackedVector3Array, spot: Vector2) -> float:
	var top: float = -1.0
	for i: int in range(0, faces.size(), 3):
		var a: Vector3 = faces[i]
		var b: Vector3 = faces[i + 1]
		var c: Vector3 = faces[i + 2]
		if minf(a.x, minf(b.x, c.x)) > spot.x or maxf(a.x, maxf(b.x, c.x)) < spot.x or minf(a.z, minf(b.z, c.z)) > spot.y or maxf(a.z, maxf(b.z, c.z)) < spot.y:
			continue
		var hit: Variant = Geometry3D.ray_intersects_triangle(Vector3(spot.x, 10.0, spot.y), Vector3.DOWN, a, b, c)
		if hit != null:
			top = maxf(top, (hit as Vector3).y)
	return top


func plants_keep_clear() -> void:
	var clear: Array[Rect2] = []
	for path: Array in PlaceMaps.paths(ID):
		clear.append(Rect2((path[0] as Vector2) - (path[1] as Vector2) / 2.0, path[1]))
	for patch: Array in data["grass"]:
		clear.append(Rect2((patch[0] as Vector2) - (patch[1] as Vector2) / 2.0, patch[1]).grow(-0.5))
	for entry: Variant in data["props"]:
		var prop: Dictionary = PlaceKit.prop_spec(entry)
		var kind: String = str(prop["model"]).get_file().get_basename()
		# Everything solid that people made (heather may lean on a rock or a bush), and the picnic's quilt.
		var block: Vector3 = prop["block"]
		if kind == "star-picnic":
			block = PlaceKit.model_box(str(prop["model"])).size
		elif kind.begins_with("rhodo") or kind.begins_with("azalea") or kind.begins_with("rock") or block == Vector3.ZERO:
			continue
		clear.append(footprint(prop["at"], block, float(prop["turn"])))
	for mark: Dictionary in data["landmarks"]:
		if mark.has("block"):
			clear.append(footprint(mark["at"], mark["block"], float(mark.get("turn", 0.0))))
	check(clear.size() >= 30, "the places to keep clear are read from the place file (%d)" % clear.size())
	var corners: Array = data["wild_path"]
	for name: String in ["meadow-town", "meadow-wild"]:
		check((data["landmarks"] as Array).any(func(mark: Dictionary) -> bool: return str(mark["model"]) == DIR + name + ".glb" and not mark.has("block") and mark["at"] == Vector2.ZERO),
			"%s lies over the place and blocks nothing" % name)
		var astray: Array[Vector3] = []
		for p: Vector3 in faces_of(name):
			if p.y < PLANT:
				continue
			var at := Vector2(p.x, p.z)
			var on: bool = clear.any(func(rect: Rect2) -> bool: return rect.has_point(at))
			for i: int in corners.size() - 1:
				on = on or Geometry2D.get_closest_point_to_segment(at, corners[i], corners[i + 1]).distance_to(at) < PlaceMaps.WILD_PATH_WIDTH / 2.0
			if on:
				astray.append(p)
		check(astray.is_empty(), "%s's plants keep off the paths, the trail, the tall grass and what stands there (%d, e.g. %s)" % [name, astray.size(), astray.slice(0, 3)])


## The ground under a block turned `turn` degrees with its prop (its box along x and z).
func footprint(at: Vector2, block: Vector3, turn: float) -> Rect2:
	var box: AABB = Transform3D(Basis(Vector3.UP, deg_to_rad(turn)), Vector3.ZERO) * AABB(-block / 2.0, block)
	return Rect2(at - Vector2(box.size.x, box.size.z) / 2.0, Vector2(box.size.x, box.size.z))


## Past the town's fence: six shapes, sizes from small to double, standing near the rails and well back, and the
## gaps between neighbours far from even.
func rhododendrons_stand_in_drifts() -> void:
	var shapes: Dictionary[String, bool] = {}
	var south: Array[float] = []
	var sizes: Array[float] = []
	var back: Array[float] = []
	for entry: Variant in data["props"]:
		var prop: Dictionary = PlaceKit.prop_spec(entry)
		var name: String = str(prop["model"]).get_file().get_basename()
		var at: Vector2 = prop["at"]
		var out: float = maxf(absf(at.x), at.y) - PlaceMaps.TOWN_HALF
		if not name.begins_with("rhodo-") or out < 1.0 or at.y < -PlaceMaps.TOWN_HALF:
			continue
		shapes[name] = true
		sizes.append(float(prop["scale"]))
		back.append(out)
		if at.y > PlaceMaps.TOWN_HALF + 1.0:
			south.append(at.x)
	check(shapes.size() >= 6, "the rhododendrons past the fence come in six shapes (%s)" % [shapes.keys()])
	check(sizes.max() >= 1.8 * float(sizes.min()), "small ones and big ones (%s to %s)" % [sizes.min(), sizes.max()])
	check(float(back.max()) - float(back.min()) >= 1.5, "by the rails and down the bank (%s to %s m)" % [back.min(), back.max()])
	south.sort()
	var gaps: Array[float] = []
	for i: int in range(1, south.size()):
		gaps.append(south[i] - south[i - 1])
	check(float(gaps.max()) >= 3.0 * float(gaps.min()), "in clumps with gaps between, not a row (%s)" % [gaps])


## summit_import.gd drops the shadows of everything flat or low that fills the view: with them the wild's worst view
## is over the budget (docs/world-kit.md).
func low_things_cast_no_shadow() -> void:
	var listed: Array = (load(DIR + "summit_import.gd") as GDScript).get_script_constant_map()["SHADOWLESS"]
	for name: String in ["trail", "meadow-town", "meadow-wild", "town-ground", "wild-ground", "garden-loop",
			"cloud-sea-south", "cloud-sea-side", "cloud-sea-wild", "cloud-sea-far"]:
		check(listed.has(name), "%s is listed to cast no shadow" % name)


## The bank past the fence is part of the ground models. The cloud models take no light from the sky (SUNLIT), so as
## a part of theirs it would be a black band all along the south fence at dusk.
func bank_is_lit_by_the_sky() -> void:
	var sunlit: Array = (load(DIR + "summit_import.gd") as GDScript).get_script_constant_map()["SUNLIT"]
	for spot: Array in [["town-ground", Vector2(3.0, 17.8)], ["town-ground", Vector2(17.8, 3.0)], ["town-ground", Vector2(-17.8, 3.0)],
			["wild-ground", Vector2(27.8, -40.0)], ["wild-ground", Vector2(-27.8, -40.0)]]:
		check(height_at(faces_of(spot[0]), spot[1]) > 0.036, "%s has the bank at %s, over the cloud floor" % spot)
		check(not sunlit.has(spot[0]), "%s takes the sky's light" % spot[0])
	for x: float in [-18.5, -17.5, 17.5, 18.5]:
		check(height_at(faces_of("town-ground"), Vector2(x, -16.5)) < 0.03, "the town's bank stops at the wild's first metre (x %s)" % x)


func fight_looks_over_the_clouds() -> void:
	var look: Dictionary = FightPlaces.LOOKS[ID]
	check(look["ground"] == data["look"]["grass"], "the fight's field has the meadow's three colours")
	var banks: int = 0
	for prop: Array in look["wild_props"]:
		if str(prop[0]) == DIR + "cloud-bank.glb":
			check(float(prop[2]) < -20.0, "a cloud bank lies behind the fight (z %s)" % prop[2])
			banks += 1
	for wild: bool in [true, false]:
		for path: String in FightPlaces.backdrop_of(ID, PlaceMaps.world(ID, Vector2(0.0, -31.0) if wild else Vector2.ZERO), wild):
			var name: String = path.get_file().get_basename()
			check(not (name.ends_with("-ground") or name.begins_with("cloud-sea") or name in ["trail", "meadow-town", "meadow-wild", "fog-drift", "star-sparks", "garden-loop"]),
				"%s is no backdrop: nothing flat or drifting stands behind a fight" % name)
	var bank: int = ModelRows.triangles_of(DIR + "cloud-bank.glb")
	check(bank >= 400 and bank <= 1500, "a cloud bank has %d triangles, within 400 to 1500" % bank)
	check(banks >= 2, "the fight looks out over the cloud sea (%d banks)" % banks)


## The corners of every triangle of the place's model `name`, three by three.
func faces_of(name: String) -> PackedVector3Array:
	var out := PackedVector3Array()
	var model: Node3D = (load(DIR + name + ".glb") as PackedScene).instantiate() as Node3D
	for found: Node in model.find_children("*", "MeshInstance3D", true, false):
		var mesh := found as MeshInstance3D
		for p: Vector3 in mesh.mesh.get_faces():
			out.append(mesh.transform * p)
	model.free()
	return out
