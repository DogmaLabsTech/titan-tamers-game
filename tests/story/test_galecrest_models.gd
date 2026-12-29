extends GameTest
## Galecrest's own models (assets/story/places/galecrest/models/, built by the place's Blender builders)
## load and keep their budgets: each under its triangle budget, few
## materials ("Palette", "Glow" and "Glow-<colour>"; the painted buildings of build_houses.py "Palette", "Glow" and
## "Leaves"), vertex-coloured, standing on the ground (nothing floats, nothing
## sinks more than a few centimetres). The four buildings' outsides keep their building's contract
## (assets/story/buildings/<b>/building.json): inside the footprint, a "Door" mesh as wide as a doorway
## whose outer face sits on the door plane at the door's x, its origin on the hinge (its west edge), an
## empty hall behind it for the door to swing into, and glowing windows. Moving parts are their own
## meshes (the windpump's Wheel, the ridge's five rotors, the weather mast's Cups and Sock, the flag).

const DIR: String = "res://assets/story/places/galecrest/models/"
const BUILDINGS: String = "res://assets/story/buildings/"

## Triangle budgets (with a little room for words where they read from the camera).
const BUDGETS: Dictionary[String, int] = {
	# The four buildings are made of house_kit's painted parts (at most 14,000
	# each, one draw per material, thinned by Godot with distance): framed windows, neon tubes, records in the window.
	# Measured: shop 11,972, gym 12,376, home 12,400, medical 8,480.
	"shop-outside": 12400, "gym-outside": 12800, "home-outside": 12800, "medical-outside": 9000,
	# So are the theatre and the depot (build_street.py; measured 10,841 and 6,983).
	"theatre": 11200, "depot": 7400,
	"gale-sign": 3600, "guitar-statue": 1000, "windpump": 1400,
	"cave-knoll": 3500, "town-shadows": 900, "grandstand": 8000, "track-bank": 2200, "rail-yard": 6000,
	# The suburb: six kinds of house with porches, fences, cars and trees;
	# west of the wall, it shows in the overview only, not from the game cameras.
	"hill-houses": 7500, "hill-front": 2700,
	"ridge": 3600, "ridge-west": 900, "storm-hut": 1500, "rock-arch": 1800, "walnut": 1400,
	# The sets (GaleLayout.set_models()): their pieces' own triangles together. Each covers one area, so
	# a view draws only the few it sees.
	"set-lamps-south": 1800, "set-line": 50, "set-lamps-north": 2300, "set-lamps-gate": 1600, "set-street-south": 1900,
	"set-street-north": 2500, "set-street-gate": 1900,
	"set-edge-south": 4200, "set-edge-mid": 1900, "set-edge-north": 3100, "set-small-south": 3200,
	"set-small-mid": 4300, "set-small-north": 2500, "set-small-gate": 2500, "set-park": 6000,
	# It holds its whole side's shrubs and flowers, one draw call (build_sets.py, LEAVES_IN).
	"set-wild-east-4": 4200,
}
## Each of the wild's areas (its "set-wild-..." and "set-edge-west/east-..." sets): the wild's views also hold
## three wild titans and the tall grass, so these are the tightest.
const WILD_AREA_BUDGET: int = 3800
## Every prop: at most this many triangles (800, and a little more for signs with words).
const PROP_BUDGET: int = 1100
const PROPS: Array[String] = [
	"lamp-west", "lamp-east", "hydrant-west", "hydrant-east", "parking-meter", "traffic-signal", "photo-sign",
	"bench-west", "bench-east", "dogwood", "redbud", "iris-planter", "cafe-table", "cafe-chair", "bike-rack", "mailbox",
	"record-crate", "chalkboard-songs", "chalkboard-sing", "jukebox", "rope-post", "rope", "popcorn-cart",
	"tyre-stack", "checker-flag", "pit-barrier", "weather-mast", "instrument-box", "busker-stage", "speaker-box",
	"mic-stand", "guitar-case", "hay-bale", "light-pole", "station-clock", "luggage-cart", "timetable-board",
	"wall-pier", "wall-piece", "railing-piece", "split-rail-fence", "edging-stone", "outcrop-big",
	"outcrop-small", "sumac", "flowers-goldenrod", "flowers-chicory", "flowers-lace", "picnic-table",
	"lightning-tree", "kite", "drinking-fountain", "feed-sack", "signpost", "trail-sign", "oak", "pine-bent",
	"drain-grate", "ledge-low", "ledge-high", "string-lights-street",
	"string-lights-busker", "line-disc", "music-star", "line-strip", "walnut-basket", "walnut-drop",
	"whirligig-red", "whirligig-blue", "limestone-shelf", "hat-checker-cap", "hat-straw", "hat-beret", "hat-back-cap",
	"hat-hood", "hat-scarf", "log-bench", "storm-glass-big", "trail-lantern",
]
## The gateway carries "WINDY PASS" in big letters: its own budget.
const GATEWAY_BUDGET: int = 1600
## The sign arch's highest point (m): low enough that "GALECREST" reads under the screen's top buttons
## from the game camera at the town's start (at 7 m it hides under them).
const SIGN_TOP: float = 5.6
## Models that light up at night: each has a "Glow"
## surface. The state strip is the line itself.
const NIGHT: Array[String] = ["gale-sign", "theatre", "gym-outside", "track-bank", "grandstand", "line-strip",
		"line-disc", "set-lamps-south", "set-lamps-north", "set-street-south", "set-street-north",
		"storm-glass-big", "trail-lantern", "storm-hut", "set-wild-west-2", "set-wild-east-2"]
## Materials per model: Palette, Glow and the glow colour families (bkit.glow_family: neon glows its
## own colour, one surface per colour).
const MAX_MATERIALS: int = 7
## The towns' painted leaves (plant_import.gd) draw their vertex colours in a shader of their own.
const LEAF_SHADER: String = "res://assets/titans/look/look_leaves_tinted.gdshader"
## The lamps' set keeps one glow surface per lamp (each a draw call), so the pools of lamplight find them.
const MAX_LAMP_GLOWS: int = 14
## The lamp pieces that cast a pool of light at night (LampPools), in the lamps' set.
const POOL_LAMPS: Array[String] = ["lamp-west", "lamp-east", "light-pole", "trail-lantern"]
## The suburb's colours (walls, roofs, doors, cars, trees...): copies of one box have about a dozen.
const SUBURB_COLOURS: int = 30
## The medical roof's membrane, seen from the gym's door: never brighter than this (else it reads as a white slab).
const ROOF_BRIGHT: float = 0.7
## Glowing faces less saturated than DEEP count as pale; model -> the largest pale share (its white letters).
const DEEP: float = 0.6
const NEON: Dictionary[String, float] = {"gale-sign": 0.75, "theatre": 0.05, "gym-outside": 0.35, "medical-outside": 0.05,
		"shop-outside": 0.35, "home-outside": 0.05, "storm-glass-big": 0.0, "trail-lantern": 0.0}
## The buildings made of house_kit's painted parts (build_houses.py, build_street.py): their panes glow through the painted window sheet,
## their neon is a flat colour in the top strip of their own night picture (house_kit.NEON_STRIP, on the second UV).
const PAINTED: Array[String] = ["shop-outside", "gym-outside", "home-outside", "medical-outside", "theatre", "depot"]
const NEON_STRIP: float = 24.0 / 1024.0
## The ridge's land and trees stay under this height (m); above it stand only the turbines.
const TURBINE_FOOT: float = 15.0
## Moving parts: [model, mesh name].
const MOVING: Array[Array] = [["windpump", "Wheel"], ["ridge", "Rotor1"], ["ridge", "Rotor5"],
		["weather-mast", "Cups"], ["weather-mast", "Sock"], ["checker-flag", "Flag"]]
## Hanging things start above the ground on purpose (a rope between posts, a kite in
## a pine, the string lights): they skip the stands-on-the-ground check, and so do hats (they sit round the top of a head).
const HANGING: Array[String] = ["rope", "kite", "string-lights-street", "string-lights-busker",
		"hat-checker-cap", "hat-straw", "hat-beret", "hat-back-cap", "hat-hood", "hat-scarf"]
## How far below the ground a model may reach (a plinth's foot, a hall's floor) and how high above it
## its lowest point may be.
const SINK: float = 0.06
const FLOAT: float = 0.03
## How far past its footprint a building may reach (a trim's lip).
const FOOTPRINT_SLACK: float = 0.03
## The door's outer face may stand this far off the door plane.
const DOOR_PLANE: float = 0.12


func run() -> void:
	for model: String in BUDGETS:
		model_keeps_its_budget(model, BUDGETS[model])
	for model: String in GaleLayout.set_models():
		if not BUDGETS.has(model):
			model_keeps_its_budget(model, BUDGETS.get(model, WILD_AREA_BUDGET))
	for model: String in PROPS:
		model_keeps_its_budget(model, PROP_BUDGET)
	model_keeps_its_budget("gateway", GATEWAY_BUDGET)
	for b: String in ["shop", "gym", "home", "medical"]:
		building_keeps_the_contract(b)
	for item: Array in MOVING:
		moving_part_is_its_own_mesh(str(item[0]), str(item[1]))
	sign_reads_under_the_buttons()
	night_pieces_glow()
	beams_are_their_own()
	suburb_is_varied()
	lamps_keep_their_pools()
	medical_roof_is_not_a_white_slab()
	neon_is_deep()
	ridge_has_a_skyline()
	shadows_are_cheap()


func load_model(model: String) -> Node3D:
	var scene: PackedScene = load(DIR + model + ".glb") as PackedScene
	check(scene != null, "%s loads" % model)
	return scene.instantiate() as Node3D if scene != null else null


func meshes_of(node: Node3D) -> Array[MeshInstance3D]:
	var out: Array[MeshInstance3D] = []
	for found: Node in node.find_children("*", "MeshInstance3D", true, false):
		out.append(found as MeshInstance3D)
	return out


## The model-space box round every mesh of `node` (each mesh's own transform applied).
func box_of(node: Node3D, only: String = "") -> AABB:
	var box := AABB()
	var first: bool = true
	for mi: MeshInstance3D in meshes_of(node):
		if not only.is_empty() and mi.name != only:
			continue
		var b: AABB = _to_model(node, mi) * mi.get_aabb()
		box = b if first else box.merge(b)
		first = false
	return box


func _to_model(root: Node3D, node: Node3D) -> Transform3D:
	var t := Transform3D.IDENTITY
	var n: Node = node
	while n != null and n != root:
		t = (n as Node3D).transform * t
		n = n.get_parent()
	return t


func triangles_of(node: Node3D) -> int:
	var count: int = 0
	for mi: MeshInstance3D in meshes_of(node):
		for s: int in mi.mesh.get_surface_count():
			var arrays: Array = mi.mesh.surface_get_arrays(s)
			var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
			count += index.size() / 3 if index.size() > 0 else (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size() / 3
	return count


func model_keeps_its_budget(model: String, budget: int) -> void:
	var node: Node3D = load_model(model)
	if node == null:
		return
	var tris: int = triangles_of(node)
	check(tris > 0 and tris <= budget, "%s has %d triangles, budget %d" % [model, tris, budget])
	var names: Dictionary[String, bool] = {}
	var lamp_glows: int = 0
	var coloured: bool = true
	for mi: MeshInstance3D in meshes_of(node):
		for s: int in mi.mesh.get_surface_count():
			var mat: BaseMaterial3D = mi.mesh.surface_get_material(s) as BaseMaterial3D
			var leaves: ShaderMaterial = mi.mesh.surface_get_material(s) as ShaderMaterial
			if leaves != null and leaves.shader.resource_path == LEAF_SHADER:
				names["Plants"] = true
				continue
			var name: String = mat.resource_name if mat != null else ""
			# A lamp's own glow in the lamps' set ("Glow.03", for LampPools) counts as its kind.
			if model.begins_with("set-") and name.contains("."):
				lamp_glows += 1
				name = name.get_slice(".", 0)
			names[name] = true
			coloured = coloured and mat != null and mat.vertex_color_use_as_albedo
	var painted: bool = model in PAINTED
	check(names.keys().all(func(n: String) -> bool: return n in ["Palette", "Glow"] or (n == "Leaves" if painted else n == "Plants" or n.begins_with("Glow-"))),
			"%s uses only Palette, Glow and %s (has %s)" % [model, "Leaves" if painted else "Plants, Glow-<colour>", names.keys()])
	var most: int = MAX_MATERIALS + (MAX_LAMP_GLOWS if model.begins_with("set-lamps") else 0)
	check(names.size() + lamp_glows <= most, "%s has at most %d materials (%d: each is a draw call)" % [model, most, names.size() + lamp_glows])
	check(coloured, "%s is vertex-coloured (imported with piece_import.gd)" % model)
	if model not in HANGING:
		var box: AABB = box_of(node)
		check(box.position.y >= -SINK and box.position.y <= FLOAT,
				"%s stands on the ground (lowest point %.3f m)" % [model, box.position.y])
	node.free()


func building_keeps_the_contract(building: String) -> void:
	var info: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(BUILDINGS + building + "/building.json"))
	var node: Node3D = load_model(building + "-outside")
	if node == null or info.is_empty():
		return
	var footprint: Array = info["footprint"]
	var door_at: Array = info["door"]
	var half := Vector2(float(footprint[0]) / 2.0 + FOOTPRINT_SLACK, float(footprint[2]) / 2.0 + FOOTPRINT_SLACK)
	var box: AABB = box_of(node)
	check(box.position.x >= -half.x and box.end.x <= half.x and box.position.z >= -half.y and box.end.z <= half.y,
			"%s outside fits its %.2f x %.2f footprint (x %.2f..%.2f, z %.2f..%.2f)" % [building, footprint[0], footprint[2],
			box.position.x, box.end.x, box.position.z, box.end.z])
	var door: MeshInstance3D = node.find_child("Door", true, false) as MeshInstance3D
	check(door != null, "%s outside has a Door mesh" % building)
	if door != null:
		var d: AABB = _to_model(node, door) * door.get_aabb()
		check(d.size.x >= 0.9 and d.size.x <= 1.5, "%s door is a doorway wide (%.2f m)" % [building, d.size.x])
		check(absf(d.get_center().x - float(door_at[0])) < 0.1, "%s door stands at x %.2f (door.x %.2f)" % [building, d.get_center().x, door_at[0]])
		check(absf(d.end.z - float(door_at[1])) < DOOR_PLANE, "%s door's face is on the door plane (%.2f, plane %.2f)" % [building, d.end.z, door_at[1]])
		check(absf(door.position.x - d.position.x) < 0.02, "%s door's origin is on its hinge (west edge)" % building)
		hall_is_empty(node, door, d, building)
	var glows: bool = false
	for mi: MeshInstance3D in meshes_of(node):
		for s: int in mi.mesh.get_surface_count():
			var mat: BaseMaterial3D = mi.mesh.surface_get_material(s) as BaseMaterial3D
			glows = glows or (mat != null and DayCycle.is_glow(mat) and mat.emission_enabled)
	check(glows, "%s outside has glowing windows" % building)
	node.free()


## No vertex of the body lies inside the box the door sweeps as it opens (a quarter turn about its hinge
## into the building), apart from the dark hall's own lining at its edges.
func hall_is_empty(node: Node3D, door: MeshInstance3D, d: AABB, building: String) -> void:
	var width: float = d.size.x
	var sweep := AABB(Vector3(d.position.x + 0.03, d.position.y + 0.05, d.end.z - width + 0.03),
			Vector3(width - 0.06, d.size.y - 0.1, width - 0.06))
	var inside: int = 0
	for mi: MeshInstance3D in meshes_of(node):
		if mi == door:
			continue
		var t: Transform3D = _to_model(node, mi)
		for s: int in mi.mesh.get_surface_count():
			var verts: PackedVector3Array = mi.mesh.surface_get_arrays(s)[Mesh.ARRAY_VERTEX]
			for v: Vector3 in verts:
				if sweep.has_point(t * v):
					inside += 1
	check(inside == 0, "%s door can swing open: %d points stand in its sweep" % [building, inside])


func moving_part_is_its_own_mesh(model: String, part: String) -> void:
	var node: Node3D = load_model(model)
	if node == null:
		return
	var mi: MeshInstance3D = node.find_child(part, true, false) as MeshInstance3D
	check(mi != null, "%s has its own %s mesh" % [model, part])
	if mi != null:
		var local: AABB = mi.get_aabb()
		check(local.has_point(Vector3.ZERO) or local.grow(0.4).has_point(Vector3.ZERO),
				"%s's %s has its origin on its axle" % [model, part])
	node.free()


func sign_reads_under_the_buttons() -> void:
	var node: Node3D = load_model("gale-sign")
	if node == null:
		return
	var top: float = box_of(node).end.y
	check(top <= SIGN_TOP, "the sign arch is %.2f m tall (at most %.1f, so GALECREST clears the buttons)" % [top, SIGN_TOP])
	node.free()


func night_pieces_glow() -> void:
	for model: String in NIGHT:
		var node: Node3D = load_model(model)
		if node == null:
			continue
		var glows: bool = false
		for mi: MeshInstance3D in meshes_of(node):
			glows = glows or not DayCycle.glow_materials_of(mi.mesh).is_empty()
		check(glows, "%s has a Glow surface that lights at night" % model)
		node.free()
	var strip: Node3D = load_model("line-strip")
	if strip != null:
		check(box_of(strip).size.z >= 31.0, "the state strip runs the street's length (%.1f m)" % box_of(strip).size.z)
		strip.free()


## The floodlights' cones (flood-beams.glb): one mesh "Beam" on a material "Beam" only, so the game's
## Beam convention can draw it as light (and nothing else in it is drawn as a beam).
func beams_are_their_own() -> void:
	var node: Node3D = load_model("flood-beams")
	if node == null:
		return
	var found: Array[MeshInstance3D] = meshes_of(node)
	check(found.size() == 1 and found[0].name == "Beam", "flood-beams holds one mesh, Beam (%s)" % [found.map(func(m: MeshInstance3D) -> String: return m.name)])
	for mi: MeshInstance3D in found:
		for s: int in mi.mesh.get_surface_count():
			check((mi.mesh.surface_get_material(s) as Material).resource_name == "Beam", "the beams use only the Beam material")
	node.free()


## The suburb is no row of copied boxes: many colours, so many kinds.
func suburb_is_varied() -> void:
	var node: Node3D = load_model("hill-houses")
	if node == null:
		return
	var seen: Dictionary[String, bool] = {}
	for mi: MeshInstance3D in meshes_of(node):
		for s: int in mi.mesh.get_surface_count():
			var colours: PackedColorArray = mi.mesh.surface_get_arrays(s)[Mesh.ARRAY_COLOR]
			for c: Color in colours:
				seen[c.to_html(false)] = true
	check(seen.size() >= SUBURB_COLOURS, "the suburb has %d colours (at least %d)" % [seen.size(), SUBURB_COLOURS])
	node.free()


## The medical roof as the gym view sees it: the faces facing up
## at the roof's height, weighed by their area, are no brighter than ROOF_BRIGHT.
func medical_roof_is_not_a_white_slab() -> void:
	var node: Node3D = load_model("medical-outside")
	if node == null:
		return
	var weight: float = 0.0
	var bright: float = 0.0
	for mi: MeshInstance3D in meshes_of(node):
		for s: int in mi.mesh.get_surface_count():
			var arrays: Array = mi.mesh.surface_get_arrays(s)
			var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var colours: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
			var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
			for i: int in range(0, index.size(), 3):
				var a: Vector3 = points[index[i]]
				var cross: Vector3 = (points[index[i + 1]] - a).cross(points[index[i + 2]] - a)
				var area: float = cross.length() / 2.0
				if area < 0.0001 or absf(cross.normalized().y) < 0.9 or a.y < 4.3 or a.y > 4.6:
					continue
				weight += area
				bright += area * colours[index[i]].v
	check(weight > 4.0, "the medical roof has its membrane (%.1f m2 facing up at 4.3-4.6 m)" % weight)
	if weight > 0.0:
		check(bright / weight <= ROOF_BRIGHT, "the medical roof is %.2f bright (at most %.2f)" % [bright / weight, ROOF_BRIGHT])
	node.free()


## The street lamps joined into the lamps' sets still each light a pool at night (one
## street-long glow surface would give Line Street one pool instead of about ten).
func lamps_keep_their_pools() -> void:
	var lamps: Dictionary[String, int] = {}
	for model: String in GaleLayout.set_models():
		var want: int = GaleLayout.set_items(model).filter(func(item: Array) -> bool: return str(item[0]) in POOL_LAMPS).size()
		if want == 0:
			continue
		for item: Array in GaleLayout.set_items(model):
			lamps[str(item[0])] = lamps.get(str(item[0]), 0) + 1
		var node: Node3D = load_model(model)
		if node == null:
			return
		var found: int = 0
		for mi: MeshInstance3D in meshes_of(node):
			found += LampPools.lamps_of(mi.mesh).size()
		check(found >= want, "the %s lights %d pools for its %d lamps" % [model, found, want])
		node.free()
	for lamp: String in POOL_LAMPS:
		check(lamps.get(lamp, 0) > 0, "a set holds the %s" % lamp)


## Neon in strong colours (pale pink and cyan read white at night, and pale windows blow
## out to white blocks): every face that glows on these models is deep in colour, apart from the share of
## white ones named (the GALECREST letters), so the night's glow has a colour to show.
func neon_is_deep() -> void:
	for model: String in NEON:
		var node: Node3D = load_model(model)
		if node == null:
			return
		if model in PAINTED:
			painted_neon_is_deep(model, node)
			node.free()
			continue
		var area: float = 0.0
		var pale: float = 0.0
		for mi: MeshInstance3D in meshes_of(node):
			for s: int in mi.mesh.get_surface_count():
				if not DayCycle.is_glow(mi.mesh.surface_get_material(s)):
					continue
				var arrays: Array = mi.mesh.surface_get_arrays(s)
				var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
				var colours: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
				var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
				for i: int in range(0, index.size(), 3):
					var a: Vector3 = points[index[i]]
					var face: float = (points[index[i + 1]] - a).cross(points[index[i + 2]] - a).length() / 2.0
					area += face
					if colours[index[i]].s < DEEP:
						pale += face
		check(area > 0.0 and pale <= area * NEON[model], "%s: %.0f%% of its glow is pale (at most %.0f%%)" % [model, 100.0 * pale / maxf(area, 0.001), 100.0 * NEON[model]])
		node.free()


## The same for a painted building, whose glow is in its pictures: what each lit pane and each neon tube shines at night
## (the material's light times its picture there) is deep in colour, apart from the same share; and it has neon at all,
## bright enough to read, and none of it by day.
func painted_neon_is_deep(model: String, node: Node3D) -> void:
	var area: float = 0.0
	var pale: float = 0.0
	var neon: float = 0.0
	var dim: float = 0.0
	for mi: MeshInstance3D in meshes_of(node):
		DayCycle.glow_materials_of(mi.mesh)
		for s: int in mi.mesh.get_surface_count():
			var mat: BaseMaterial3D = mi.mesh.surface_get_material(s) as BaseMaterial3D
			var walls: bool = mat.resource_name == "Palette"
			if not walls and not DayCycle.is_glow(mat):
				continue
			if walls:
				check(DayCycle.glow_by_day(mat) == 0.0, "%s's neon is off by day (%.2f)" % [model, DayCycle.glow_by_day(mat)])
			var picture: Image = mat.emission_texture.get_image()
			if picture.is_compressed():
				picture.decompress()
			var arrays: Array = mi.mesh.surface_get_arrays(s)
			var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var spots: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV2 if walls else Mesh.ARRAY_TEX_UV]
			var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
			var light: Color = mat.emission.srgb_to_linear() * DayCycle.glow_by_night(mat)
			for i: int in range(0, index.size(), 3):
				var spot: Vector2 = (spots[index[i]] + spots[index[i + 1]] + spots[index[i + 2]]) / 3.0
				if walls and spot.y > NEON_STRIP:
					continue
				var a: Vector3 = points[index[i]]
				var face: float = (points[index[i + 1]] - a).cross(points[index[i + 2]] - a).length() / 2.0
				var shone: Color = (picture.get_pixelv(Vector2i((spot * Vector2(picture.get_size())).clamp(Vector2.ZERO, Vector2(picture.get_size()) - Vector2.ONE))).srgb_to_linear() * light).linear_to_srgb()
				area += face
				if shone.s < DEEP:
					pale += face
				if walls:
					neon += face
					if shone.v < 0.45:
						dim += face
	check(area > 0.0 and pale <= area * NEON[model], "%s: %.0f%% of its glow is pale (at most %.0f%%)" % [model, 100.0 * pale / maxf(area, 0.001), 100.0 * NEON[model]])
	check(neon > 0.1 and dim <= neon * 0.02, "%s has neon that shines at night (%.1f m2, %.0f%% of it dim)" % [model, neon, 100.0 * dim / maxf(neon, 0.001)])


## Windy Pass's skyline: a broken crest, not a level one, and
## woods of many colours.
func ridge_has_a_skyline() -> void:
	var node: Node3D = load_model("ridge")
	if node == null:
		return
	var body: MeshInstance3D = node.find_child("Body", true, false) as MeshInstance3D
	var tops: Dictionary[int, float] = {}
	var seen: Dictionary[String, bool] = {}
	for s: int in body.mesh.get_surface_count():
		var arrays: Array = body.mesh.surface_get_arrays(s)
		var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		for i: int in points.size():
			seen[(arrays[Mesh.ARRAY_COLOR] as PackedColorArray)[i].to_html(false)] = true
			if points[i].y < TURBINE_FOOT:
				var bin: int = floori(points[i].x / 8.0)
				tops[bin] = maxf(tops.get(bin, 0.0), points[i].y)
	var heights: Array = tops.values()
	check(heights.min() >= 3.0 and heights.max() - heights.min() >= 3.0, "the ridge's crest rises and falls (%s)" % [heights])
	check(seen.size() >= 60, "its woods have %d colours" % seen.size())
	node.free()


## The theatre, the gateway and the track bank cast no shadow of their own: town-shadows.glb casts it from plain
## shapes that stand where they do (their letters and bulbs would fill every shadow pass, in the wild too).
func shadows_are_cheap() -> void:
	var covered := AABB()
	var casters: Dictionary[String, AABB] = {}
	for model: String in ["theatre", "gateway", "track-bank"]:
		var node: Node3D = load_model(model)
		if node == null:
			return
		check(meshes_of(node).all(func(mi: MeshInstance3D) -> bool: return mi.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF),
				"the %s casts no shadow of its own" % model)
		var at: Vector2 = Vector2.ZERO
		for mark: Array in GaleLayout.LANDMARKS:
			if mark[0] == model:
				at = mark[1]
		var box: AABB = box_of(node)
		box.position += Vector3(at.x, 0.0, at.y)
		casters[model] = box
		covered = box if covered.size == Vector3.ZERO else covered.merge(box)
		node.free()
	var shadows: Node3D = load_model("town-shadows")
	if shadows == null:
		return
	var found: Array[MeshInstance3D] = meshes_of(shadows)
	check(found.size() == 1 and found[0].name == BuildingList.SHADOW_NODE
			and found[0].cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY, "town-shadows is one mesh that is only a shadow")
	var shade: AABB = box_of(shadows)
	check(covered.grow(0.1).encloses(shade), "the shadows stand inside what casts them (%s in %s)" % [shade, covered])
	# Each part stands inside its own caster, so none of the three can move away from its shadow.
	var tops: Dictionary[String, float] = {}
	var stray: int = 0
	for point: Vector3 in found[0].mesh.get_faces():
		var at: Vector3 = found[0].transform * point
		var homes: Array = casters.keys().filter(func(model: String) -> bool: return casters[model].grow(0.1).has_point(at))
		stray += int(homes.is_empty())
		for model: String in homes:
			tops[model] = maxf(tops.get(model, 0.0), at.y)
	check(stray == 0, "every part of the shadow is inside its own caster (%d points astray)" % stray)
	for model: String in casters:
		check(casters[model].end.y - tops.get(model, 0.0) < 1.0, "the %s's shadow is as tall as it is (%.1f of %.1f m)" % [model, tops.get(model, 0.0), casters[model].end.y])
	# The track's foot (x 16.6) needs no shadow; the theatre's west side, the masts' heads and the bank's ends do.
	check(absf(shade.position.x - covered.position.x) < 0.3 and absf(shade.end.y - covered.end.y) < 0.6
			and absf(shade.size.z - covered.size.z) < 1.0, "and cover their whole outline")
	shadows.free()
