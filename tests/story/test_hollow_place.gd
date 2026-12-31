extends GameTest
## Cinder Hollow's layout (assets/story/places/cinder-hollow/place.gd) keeps the
## town and Ash Trail open and honest, checked on its data (PlaceMaps.of merges it):
## - nothing that blocks (a prop's or landmark's box, a tree's trunk) stands on a town path or a door's
##   path (PlaceMaps.paths), the start, the signpost, the opening to the trail, the wild trail (2.6 m
##   wide along wild_path), a tall grass patch or a wild titan's home, and nothing blocks or wets a
##   story person's spot (data/story: Cinder Hollow's townspeople and trainers);
## - each trainer reaches the trail within its spotting range in a straight, dry, unblocked line (so it
##   sees the tamer walk by and can walk up to fight);
## - every box blocks only where its model stands (no invisible walls: the box lies inside the model's
##   footprint, 0.35 m grown), and every own model in the place is one of the ones built here;
## - the flat marks on the ground (the Circle, drains, puddles) and the leaf cards never overlap one
##   another (two flat things at one height flicker);
## - the four buildings' footprints, doors and door widths in place.gd are their building.json's and
##   their Door meshes';
## - every person's hat sits on their own model's head: at or above the head bone and well below the
##   top of the head (the hats' origin is the head's centre, not its top);
## - the moving and edge parts use the kit's keys: the carousel's ride spins about its middle,
##   the clock tower keeps the time, the edge is the town wall and the signpost has its words.

const ID: String = "cinder-hollow"
const DIR: String = "res://assets/story/places/cinder-hollow/"
## Half the wild trail's width.
const TRAIL_HALF: float = 1.3
## Room kept free round a spot someone stands on or walks to.
const FOOT: float = 0.6
## A tree blocks this round its trunk unless it says otherwise (docs/world-kit.md, "trees").
const TRUNK: float = 0.9
## A box may reach this far past its model's footprint (the model's edge is not a wall).
const BOX_SLACK: float = 0.35
## A hat's own top may lie this far (m) under the top of its wearer's head, no further: it covers the crown.
const HAT_COVERS: float = 0.005
## No deeper on the head than this (m) under where it belongs.
const HAT_SINKS: float = 0.02
## Cinder Hollow's flat leaf cards (props on the lawns, flat on the ground).
const LEAVES: String = DIR + "props/leaf-litter.glb"

var data: Dictionary = {}


func run() -> void:
	data = PlaceMaps.of(ID)
	var blocks: Array[Dictionary] = blockers()
	check(blocks.size() > 60, "the place has its blocking boxes and trunks (%d)" % blocks.size())
	nothing_blocks_the_ways(blocks)
	people_stand_clear(blocks)
	trainers_see_the_trail(blocks)
	boxes_fit_their_models()
	flat_things_do_not_overlap()
	buildings_match_their_files()
	hats_sit_on_heads()
	moving_parts_and_edge()


## Every blocking shape: {name, box (Rect2, x/z from the place's middle)}: props' and landmarks'
## boxes (turned), trees' trunks, the wild rocks and logs (WildLayout.PROP_BLOCKS, sized and turned
## any way: the square round their half diagonal) and the terrain's banks and hills.
func blockers() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for group: String in ["props", "landmarks"]:
		for entry: Variant in data.get(group, []):
			if entry is Dictionary and (entry as Dictionary).has("block"):
				out.append({"name": str(entry["model"]).get_file(), "box": box_of(entry)})
	for entry: Variant in data.get("trees", []):
		var at: Vector2 = entry if entry is Vector2 else (entry as Dictionary)["at"]
		if entry is Dictionary and not bool((entry as Dictionary).get("block", true)):
			continue
		var r: float = float((entry as Dictionary).get("radius", TRUNK)) if entry is Dictionary else TRUNK
		out.append({"name": "tree at %s" % at, "box": Rect2(at - Vector2(r, r), Vector2(r, r) * 2.0)})
	for rock: Array in data.get("rocks", []):
		if WildLayout.PROP_BLOCKS.has(rock[0]):
			var size: Vector3 = (WildLayout.PROP_BLOCKS[rock[0]][0] as Vector3) * float(rock[3])
			var reach: float = Vector2(size.x, size.z).length() / 2.0
			out.append({"name": "%s at %s" % [rock[0], rock[1]], "box": Rect2((rock[1] as Vector2) - Vector2(reach, reach), Vector2(reach, reach) * 2.0)})
	var terrain: Dictionary = data.get("terrain", {})
	for bank: Dictionary in terrain.get("banks", []):
		var size: Vector3 = bank.get("size", Vector3(6.0, 0.8, 1.5))
		var reach: float = Vector2(size.x, size.z).length() / 2.0
		out.append({"name": "bank at %s" % bank["at"], "box": Rect2((bank["at"] as Vector2) - Vector2(reach, reach), Vector2(reach, reach) * 2.0)})
	for hill: Dictionary in terrain.get("hills", []):
		if bool(hill.get("block", true)):
			var size: Vector2 = hill.get("size", Vector2(8.0, 8.0))
			var reach: float = minf(size.x, size.y) / 2.0 * PlaceTerrain.HILL_BLOCK
			out.append({"name": "hill at %s" % hill["at"], "box": Rect2((hill["at"] as Vector2) - Vector2(reach, reach), Vector2(reach, reach) * 2.0)})
	return out


## The ground a {at, turn, block, block_at} entry blocks, as the box round its turned corners.
func box_of(entry: Dictionary) -> Rect2:
	var size: Vector3 = entry["block"]
	var middle: Vector3 = entry.get("block_at", Vector3.ZERO)
	return turned_rect(entry["at"], float(entry.get("turn", 0.0)), Vector2(middle.x, middle.z), Vector2(size.x, size.z))


## The x/z box round a rectangle `size` centred `offset` from `at`, turned `turn` degrees about y
## (Godot's +y turn: x' = x cos + z sin, z' = -x sin + z cos).
func turned_rect(at: Vector2, turn: float, offset: Vector2, size: Vector2) -> Rect2:
	var a: float = deg_to_rad(turn)
	var box := Rect2()
	for k: int in 4:
		var corner: Vector2 = offset + Vector2(size.x * (0.5 if k % 2 == 0 else -0.5), size.y * (0.5 if k < 2 else -0.5))
		var turned := Vector2(corner.x * cos(a) + corner.y * sin(a), -corner.x * sin(a) + corner.y * cos(a))
		box = Rect2(at + turned, Vector2.ZERO) if k == 0 else box.expand(at + turned)
	return box


func nothing_blocks_the_ways(blocks: Array[Dictionary]) -> void:
	var ways: Array[Dictionary] = []
	for path: Array in PlaceMaps.paths(ID):
		var middle: Vector2 = path[0]
		var size: Vector2 = path[1]
		ways.append({"name": "the path at %s" % middle, "box": Rect2(middle - size / 2.0, size)})
	for spot: Array in [["the start", PlaceMaps.START], ["the signpost", PlaceMaps.SIGN]]:
		ways.append({"name": spot[0], "box": Rect2(spot[1] - Vector2(1.0, 1.0), Vector2(2.0, 2.0))})
	var half: float = PlaceMaps.OPENING_HALF
	ways.append({"name": "the opening", "box": Rect2(Vector2(-half, -PlaceMaps.TOWN_HALF - 1.0), Vector2(half * 2.0, 2.0))})
	for patch: Array in data["grass"]:
		ways.append({"name": "the grass at %s" % patch[0], "box": Rect2(patch[0] - patch[1] / 2.0, patch[1])})
	for home: Vector2 in data["homes"]:
		ways.append({"name": "the home at %s" % home, "box": Rect2(home - Vector2(FOOT, FOOT), Vector2(FOOT, FOOT) * 2.0)})
	var crossings: PackedStringArray = []
	for block: Dictionary in blocks:
		for way: Dictionary in ways:
			if (block["box"] as Rect2).intersects(way["box"] as Rect2):
				crossings.append("%s on %s" % [block["name"], way["name"]])
		if trail_gap(block["box"]) < TRAIL_HALF:
			crossings.append("%s on the wild trail" % block["name"])
	check(crossings.is_empty(), "nothing blocks a path, door path, the start, the signpost, the opening, the trail, a grass patch or a home (%s)" % ", ".join(crossings))


## How far box `box` is from the wild trail's middle line (0 when on it).
func trail_gap(box: Rect2) -> float:
	var corners: Array = data["wild_path"]
	var best: float = INF
	for i: int in corners.size() - 1:
		var a: Vector2 = corners[i]
		var b: Vector2 = corners[i + 1]
		var steps: int = int(a.distance_to(b) / 0.1) + 1
		for k: int in steps + 1:
			best = minf(best, gap_to(box, a.lerp(b, float(k) / steps)))
	return best


func gap_to(box: Rect2, point: Vector2) -> float:
	var nearest := Vector2(clampf(point.x, box.position.x, box.end.x), clampf(point.y, box.position.y, box.end.y))
	return nearest.distance_to(point)


## Cinder Hollow's townspeople and trainers standing outdoors: [{id, at, spot}].
func people() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for file: String in DirAccess.get_files_at("res://data/story"):
		if not file.ends_with(".json"):
			continue
		var book: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://data/story/" + file))
		if not book is Dictionary:
			continue
		for group: String in ["people", "trainers"]:
			var list: Dictionary = (book as Dictionary).get(group, {})
			for id: String in list:
				var person: Dictionary = list[id]
				if person.get("area", "") != ID or not str(person.get("where", "")) in ["town", "wild"]:
					continue
				var at: Array = person["at"]
				out.append({"id": id, "at": Vector2(float(at[0]), float(at[1])), "spot": float(person.get("spot", 0.0)),
						"model": str(person.get("model", "tamer"))})
	return out


func people_stand_clear(blocks: Array[Dictionary]) -> void:
	var standing: Array[Dictionary] = people()
	check(standing.size() >= 6, "Cinder Hollow's townspeople and trainers are found (%d)" % standing.size())
	for person: Dictionary in standing:
		var at: Vector2 = person["at"]
		var near: PackedStringArray = []
		for block: Dictionary in blocks:
			if gap_to(block["box"], at) < FOOT:
				near.append(block["name"])
		check(near.is_empty(), "%s stands clear of every block (%s)" % [person["id"], ", ".join(near)])
		check(water_gap(at) > FOOT, "%s stands on dry ground (%.2f m from water)" % [person["id"], water_gap(at)])


## How far `point` is from the nearest water's edge (the rivers' and creek's strips, the ponds).
func water_gap(point: Vector2) -> float:
	var terrain: Dictionary = data.get("terrain", {})
	var best: float = INF
	for river: Dictionary in terrain.get("rivers", []):
		var points: Array = river["points"]
		for i: int in points.size() - 1:
			var a: Vector2 = points[i]
			var b: Vector2 = points[i + 1]
			var along: float = clampf((point - a).dot(b - a) / (b - a).length_squared(), 0.0, 1.0)
			best = minf(best, point.distance_to(a.lerp(b, along)) - float(river.get("width", 3.0)) / 2.0)
	for pond: Dictionary in terrain.get("ponds", []):
		best = minf(best, point.distance_to(pond["at"]) - float(pond.get("radius", 3.0)))
	return best


func trainers_see_the_trail(blocks: Array[Dictionary]) -> void:
	var trainers: int = 0
	for person: Dictionary in people():
		if float(person["spot"]) <= 0.0:
			continue
		trainers += 1
		var at: Vector2 = person["at"]
		var nearest: Vector2 = nearest_on_trail(at)
		var reach: float = float(person["spot"])
		check(at.distance_to(nearest) < reach - 0.5, "%s sees the trail (%.1f m, spots at %.1f)" % [person["id"], at.distance_to(nearest), reach])
		var clear: bool = true
		var steps: int = int(at.distance_to(nearest) / 0.1) + 1
		for k: int in steps + 1:
			var point: Vector2 = at.lerp(nearest, float(k) / steps)
			if water_gap(point) < 0.3:
				clear = false
			for block: Dictionary in blocks:
				if gap_to(block["box"], point) < 0.3:
					clear = false
		check(clear, "%s walks straight to the trail, dry and unblocked" % person["id"])
	check(trainers >= 2, "Cinder Hollow's trail trainers are found (%d)" % trainers)


func nearest_on_trail(point: Vector2) -> Vector2:
	var corners: Array = data["wild_path"]
	var best := Vector2.INF
	for i: int in corners.size() - 1:
		var a: Vector2 = corners[i]
		var b: Vector2 = corners[i + 1]
		var along: float = clampf((point - a).dot(b - a) / (b - a).length_squared(), 0.0, 1.0)
		var on: Vector2 = a.lerp(b, along)
		if best == Vector2.INF or on.distance_to(point) < best.distance_to(point):
			best = on
	return best


func boxes_fit_their_models() -> void:
	var loose: PackedStringArray = []
	var strange: PackedStringArray = []
	for group: String in ["props", "landmarks"]:
		for entry: Variant in data.get(group, []):
			if not entry is Dictionary:
				strange.append(str(entry))
				continue
			var path: String = str(entry["model"])
			if not path.begins_with(DIR):
				strange.append(path)
				continue
			if not (entry as Dictionary).has("block"):
				continue
			var foot: AABB = footprint_of(path)
			var scale: float = float(entry.get("scale", 1.0))
			var model: Rect2 = turned_rect(entry["at"], float(entry.get("turn", 0.0)),
					Vector2(foot.get_center().x, foot.get_center().z) * scale, Vector2(foot.size.x, foot.size.z) * scale)
			if not model.grow(BOX_SLACK).encloses(box_of(entry)):
				loose.append("%s at %s" % [path.get_file(), entry["at"]])
	check(strange.is_empty(), "every prop and landmark is one of Cinder Hollow's own models (%s)" % ", ".join(strange))
	check(loose.is_empty(), "every blocking box lies within its model's footprint (%s)" % ", ".join(loose))


## The box round every mesh of model `path`, in the model's own space.
func footprint_of(path: String) -> AABB:
	var model: Node3D = (load(path) as PackedScene).instantiate() as Node3D
	var box := AABB()
	var first: bool = true
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		var mesh_node := node as MeshInstance3D
		var place: Transform3D = Transform3D.IDENTITY
		var at: Node = mesh_node
		while at != model:
			place = (at as Node3D).transform * place
			at = at.get_parent()
		var part: AABB = place * mesh_node.mesh.get_aabb()
		box = part if first else box.merge(part)
		first = false
	model.free()
	return box


func flat_things_do_not_overlap() -> void:
	var flats: Array[Dictionary] = []
	for mark: Dictionary in (data["ground"] as Dictionary).get("marks", []):
		var size: Vector2 = mark.get("size", Vector2.ONE)
		flats.append({"name": "mark at %s" % mark["at"], "box": turned_rect(mark["at"], float(mark.get("turn", 0.0)), Vector2.ZERO, size)})
	var leaves: AABB = footprint_of(LEAVES)
	for entry: Variant in data["props"]:
		if entry is Dictionary and str(entry["model"]) == LEAVES:
			flats.append({"name": "leaves at %s" % entry["at"], "box": turned_rect(entry["at"], float(entry.get("turn", 0.0)),
					Vector2(leaves.get_center().x, leaves.get_center().z), Vector2(leaves.size.x, leaves.size.z))})
	check(flats.size() >= 15, "the ground's marks and leaf cards are found (%d)" % flats.size())
	var overlaps: PackedStringArray = []
	for i: int in flats.size():
		for j: int in range(i + 1, flats.size()):
			if (flats[i]["box"] as Rect2).intersects(flats[j]["box"] as Rect2):
				overlaps.append("%s / %s" % [flats[i]["name"], flats[j]["name"]])
	check(overlaps.is_empty(), "no two flat things overlap (%s)" % ", ".join(overlaps))


func buildings_match_their_files() -> void:
	var own: Dictionary = data["buildings"]
	check(own.size() == 4, "all four buildings have their own outsides (%s)" % str(own.keys()))
	for building: String in own:
		var spec: Dictionary = own[building]
		var info: Variant = JSON.parse_string(FileAccess.get_file_as_string(DIR + "buildings/%s/building.json" % building))
		check(info is Dictionary, "%s: its building.json loads" % building)
		if not info is Dictionary:
			continue
		check(spec["footprint"] == info["footprint"] and spec["door"] == info["door"],
				"%s: place.gd's footprint and door are its building.json's" % building)
		check(str(spec["model"]) == DIR + "buildings/%s/outside.glb" % building, "%s: drawn with its own model" % building)
		var model: Node3D = (load(str(spec["model"])) as PackedScene).instantiate() as Node3D
		var door := model.find_child("Door", true, false) as MeshInstance3D
		var width: float = door.get_aabb().size.x if door != null else 0.0
		check(absf(width - float(spec["door_width"])) < 0.01, "%s: its door is %.3f m wide, as place.gd says (%.3f)" % [building, width, spec["door_width"]])
		model.free()


## The highest point `mesh` draws over the head's middle (not the loaves on somebody's back): a model also holds the
## things its person does not wear (PeoplePaint).
func _worn_top(mesh: MeshInstance3D) -> float:
	var top: float = -INF
	for surface: int in mesh.mesh.get_surface_count():
		var arrays: Array = mesh.mesh.surface_get_arrays(surface)
		var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		for index: int in arrays[Mesh.ARRAY_INDEX] as PackedInt32Array:
			var at: Vector3 = mesh.global_transform * points[index]
			if Vector2(at.x, at.z).length() < 0.1:
				top = maxf(top, at.y)
	return top


## Each person's hat, dressed as the game dresses them (StoryLife.people_look, StoryFigure.dress),
## sits on the head of their own model: its origin at or above the head bone, a skull's half height under the top of
## the head (its hair pressed down, PeoplePaint), HAT_SINKS deeper at most, and over the head's middle; and the hat covers the crown.
func hats_sit_on_heads() -> void:
	var hats: int = 0
	for person: Dictionary in people():
		var look: Dictionary = StoryLife.people_look(ID, person["id"], person["model"])
		if str(look.get("hat", "")).is_empty():
			continue
		hats += 1
		var figure: StoryFigure = StoryFigure.make(person["id"], person["model"], Color.WHITE)
		root.add_child(figure)
		figure.dress(float(look.get("scale", 1.0)), str(look["hat"]), look.get("hat_at", Vector3.INF))
		var hat: Node3D = figure.get_node("Hat")
		var head_bone: float = INF
		for found: Node in figure.model.find_children("*", "Skeleton3D", true, false):
			var bones: Skeleton3D = found as Skeleton3D
			var bone: int = bones.find_bone("head")
			if bone >= 0:
				head_bone = (bones.global_transform * bones.get_bone_global_rest(bone).origin).y
		var top: float = -INF
		for found: Node in figure.model.find_children("*", "MeshInstance3D", true, false):
			var mesh: MeshInstance3D = found as MeshInstance3D
			if mesh.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
				top = maxf(top, _worn_top(mesh))
		var at: Vector3 = hat.global_position
		var own: Vector2 = PeopleLooks.HEADS[PeopleLooks.model_of(person["id"], person["model"])] * PeopleLooks.size_of(person["id"], person["model"])
		var crown: float = PeoplePaint.SKULL.y * own.y * float(look.get("scale", 1.0))
		var hat_top: float = -INF
		for found: Node in hat.find_children("*", "MeshInstance3D", true, false):
			var part: MeshInstance3D = found as MeshInstance3D
			hat_top = maxf(hat_top, (part.global_transform * part.get_aabb()).end.y)
		check(hat_top >= top - HAT_COVERS, "%s's hat covers the crown of the head (hat to %.3f, head to %.3f)" % [person["id"], hat_top, top])
		check(at.y >= maxf(head_bone, top - crown - HAT_SINKS) and at.y <= top - crown and Vector2(at.x, at.z).length() < 0.05,
				"%s's hat sits on the head (at %.2f; head bone %.2f, top %.2f)" % [person["id"], at.y, head_bone, top])
		figure.free()
	check(hats >= 6, "Cinder Hollow's people wear their hats (%d)" % hats)


func moving_parts_and_edge() -> void:
	var marks: Dictionary = {}
	for mark: Dictionary in data["landmarks"]:
		marks[str(mark["model"]).get_file()] = mark
	var ride: Dictionary = marks.get("carousel-ride.glb", {})
	var carousel: Dictionary = marks.get("carousel.glb", {})
	check(float(ride.get("spin", 0.0)) > 0.0 and ride.get("at") == carousel.get("at"),
			"the carousel's ride spins about the carousel's middle")
	check(bool((marks.get("clock-tower.glb", {}) as Dictionary).get("clock", false)), "the clock tower keeps the time")
	var edge: Variant = data.get("edge", "hedge")
	check(edge is Dictionary and str((edge as Dictionary).get("model", "")) == DIR + "landmarks/town-wall.glb",
			"the edge is the town wall")
	check(not ((data.get("signpost", {}) as Dictionary).get("words", []) as Array).is_empty(), "the signpost has its words")
