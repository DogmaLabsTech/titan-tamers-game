extends PlacesKit
## Details of Cinder Hollow, checked on its own data and models and in Story Mode from a made-up save:
## - the Forge Gym's name board sits on the door's lintel: its letters are in the gym model there, and from
##   the game's own camera before the gym's door (1366x1024 and 1920x1080) it shows below the HUD's top row
##   (Back, Pause and the title), not under it;
## - Ash Trail climbs in switchbacks (more than one bend), its own ground
##   (landmarks/trail.glb, at the place's middle, unturned) lies over the whole game strip, the corner discs
##   too, and above them, and its corners are the builder's (blender/build_landmarks.py TRAIL_CORNERS);
## - the trail's named scenes (trailhead, camp, Dome View, mossy log) stand in the place, and the ember
##   sources (the camp's fire ring and lantern, the lookout's lantern, the anvil, coals, ore cart, the
##   mill's stack sparks) carry "Glow" materials, so they light up at night;
## - the town, the trail and the rooms play Cinder Hollow's own tunes (forge, forge_wild, forge_room), and Story Mode picks them;
## - the hills outside are the faceted hill models, standing outside the town and the wild area;
## - the fight stage shows Cinder Hollow's landmarks round the field (the Mill Works on the wild stage; never the trail's ground, with nothing set), and its embers glow there;

const ID: String = "cinder-hollow"
const DIR: String = "res://assets/story/places/cinder-hollow/"
const LANDMARKS: String = "res://assets/story/places/cinder-hollow/blender/build_landmarks.py"
## The name board's middle above the ground and its letters off the door's wall (build_buildings.py:
## BOARD_Y; the letters' face at wall + 0.173).
const BOARD_Y: float = 3.05
const LETTERS_OFF: float = 0.173
## The gym's door wall (building.json's door z).
const GYM_WALL: float = 3.575
## The game's own strip: its corner discs' top, and how far out the trail must cover (half its width).
const STRIP_TOP: float = 0.025
const STRIP_HALF: float = 1.3
const SIZES: Array[Vector2i] = [Vector2i(1366, 1024), Vector2i(1920, 1080)]
const GLOWING: Array[String] = ["props/fire-ring.glb", "props/camp-lantern.glb", "props/lookout-deck.glb",
	"props/anvil-stump.glb", "props/coal-pile.glb", "props/ore-cart.glb", "scenes/camp.glb", "scenes/dome-view.glb",
	"scenes/foundry-west.glb", "scenes/foundry-side.glb", "landmarks/mill.glb"]
## Cinder Hollow's embers (coals, sparks, the hot bar, the furnace, the stack sparks) glow on their own "Glow-ember"
## material, apart from the windows' warm "Glow", so DayCycle lights them ember orange (one glow surface glows
## one colour: docs/world-kit.md, "Light at night").
const EMBERS: Array[String] = ["props/fire-ring.glb", "props/anvil-stump.glb", "props/coal-pile.glb",
	"props/ore-cart.glb", "scenes/camp.glb", "landmarks/mill.glb", "buildings/gym/outside.glb"]
const EMBER_GLOW: String = "Glow-ember"
## The lake painted on the trailhead's map (build_props.py, map_board).
const LAKE_PAINT := Color("4f8aa0")
const SCENES: Array[String] = ["scenes/trailhead.glb", "scenes/camp.glb", "scenes/dome-view.glb", "scenes/fern-log.glb"]

var data: Dictionary = {}


func run() -> void:
	data = PlaceMaps.of(ID)
	board_in_the_model()
	trail_follows_the_path()
	trail_covers_the_strip()
	scenes_and_embers()
	map_faces_the_camera()
	own_music_data()
	hills_outside()
	fight_landmarks()
	var watch: ErrorWatch = ErrorWatch.start()
	await in_the_game()
	no_error_lines(watch)


## The surfaces of every mesh in `path`'s model: [{"material": name, "points": PackedVector3Array}] in the
## model's own space.
func surfaces(path: String) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var scene: PackedScene = load(path) as PackedScene
	check(scene != null, "%s loads" % path)
	if scene == null:
		return out
	var model: Node = scene.instantiate()
	for found: Node in model.find_children("*", "MeshInstance3D", true, false):
		var item := found as MeshInstance3D
		var to_model: Transform3D = Transform3D.IDENTITY
		var node: Node = item
		while node != model and node is Node3D:
			to_model = (node as Node3D).transform * to_model
			node = node.get_parent()
		for i: int in item.mesh.get_surface_count():
			var material: Material = item.mesh.surface_get_material(i)
			var points: PackedVector3Array = item.mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX]
			var placed := PackedVector3Array()
			for point: Vector3 in points:
				placed.append(to_model * point)
			out.append({"material": material.resource_name if material != null else "", "points": placed,
				"indices": item.mesh.surface_get_arrays(i)[Mesh.ARRAY_INDEX],
				"colours": item.mesh.surface_get_arrays(i)[Mesh.ARRAY_COLOR]})
	model.free()
	return out


## A surface's colour as DayCycle reads it for its glow: the average of its vertex colours.
func surface_colour(surface: Dictionary) -> Color:
	var colours: PackedColorArray = surface["colours"] if surface["colours"] != null else PackedColorArray()
	if colours.is_empty():
		return Color.WHITE
	var sum := Color(0.0, 0.0, 0.0, 0.0)
	for c: Color in colours:
		sum += c
	return sum / colours.size()


func board_in_the_model() -> void:
	var letters: int = 0
	for surface: Dictionary in surfaces(DIR + "buildings/gym/outside.glb"):
		if surface["material"] != "Glow":
			continue
		for point: Vector3 in surface["points"]:
			if absf(point.y - BOARD_Y) < 0.2 and absf(point.z - (GYM_WALL + LETTERS_OFF)) < 0.02 and absf(point.x) < 1.2:
				letters += 1
	check(letters > 50, "the gym's lit name letters sit on the lintel (%d points there)" % letters)


## The trail's corners in its builder (TRAIL_CORNERS = [(x, z), ...]).
func builder_corners() -> Array[Vector2]:
	var text: String = FileAccess.get_file_as_string(LANDMARKS)
	var start: int = text.find("TRAIL_CORNERS = [")
	var stop: int = text.find("]", start)
	var out: Array[Vector2] = []
	if start < 0 or stop < 0:
		return out
	var regex := RegEx.create_from_string("\\((-?[0-9.]+), (-?[0-9.]+)\\)")
	for found: RegExMatch in regex.search_all(text.substr(start, stop - start)):
		out.append(Vector2(float(found.get_string(1)), float(found.get_string(2))))
	return out


func trail_follows_the_path() -> void:
	var corners: Array = data["wild_path"]
	check(corners.size() >= 7, "the trail climbs in switchbacks (%d corners)" % corners.size())
	var turns: int = 0
	for i: int in range(1, corners.size() - 1):
		var a: Vector2 = (corners[i] as Vector2) - (corners[i - 1] as Vector2)
		var b: Vector2 = (corners[i + 1] as Vector2) - (corners[i] as Vector2)
		if absf(a.angle_to(b)) > deg_to_rad(40.0):
			turns += 1
	check(turns >= 4, "at least four real turns (%d)" % turns)
	var built: Array[Vector2] = builder_corners()
	var same: bool = built.size() == corners.size()
	for i: int in mini(built.size(), corners.size()):
		same = same and built[i].distance_to(corners[i]) < 0.001
	check(same, "the trail model's corners are place.gd's wild_path (%s / %s)" % [built, corners])
	var own: Array = data["landmarks"].filter(func(entry: Dictionary) -> bool: return entry["model"] == DIR + "landmarks/trail.glb")
	check(own.size() == 1, "the trail's own ground is one landmark")
	if own.size() == 1:
		var entry: Dictionary = own[0]
		check(entry["at"] == Vector2.ZERO and float(entry.get("turn", 0.0)) == 0.0 and float(entry.get("scale", 1.0)) == 1.0
			and not entry.has("block"), "it lies at the place's middle, unturned, unscaled and walk-through")


## The trail model's height over (x, z) (-INF where it has no ground there), from its triangles.
func ground_at(triangles: Array[PackedVector3Array], spot: Vector2) -> float:
	var best: float = -INF
	for tri: PackedVector3Array in triangles:
		var a := Vector2(tri[0].x, tri[0].z)
		var b := Vector2(tri[1].x, tri[1].z)
		var c := Vector2(tri[2].x, tri[2].z)
		var area: float = (b - a).cross(c - a)
		if absf(area) < 1e-6:
			continue
		var u: float = (b - spot).cross(c - spot) / area
		var v: float = (c - spot).cross(a - spot) / area
		var w: float = 1.0 - u - v
		if u >= -1e-4 and v >= -1e-4 and w >= -1e-4:
			best = maxf(best, u * tri[0].y + v * tri[1].y + w * tri[2].y)
	return best


func trail_covers_the_strip() -> void:
	var triangles: Array[PackedVector3Array] = []
	for surface: Dictionary in surfaces(DIR + "landmarks/trail.glb"):
		var points: PackedVector3Array = surface["points"]
		var indices: PackedInt32Array = surface["indices"]
		for k: int in range(0, indices.size(), 3):
			var tri: PackedVector3Array = [points[indices[k]], points[indices[k + 1]], points[indices[k + 2]]]
			# the ground only: its own height band (TRAIL_Y 0.042 +- 0.008) and lying flat, not the leaves on
			# it nor the sunk bottoms of roots, stones and logs
			var low: float = minf(tri[0].y, minf(tri[1].y, tri[2].y))
			var top: float = maxf(tri[0].y, maxf(tri[1].y, tri[2].y))
			var normal: Vector3 = (tri[1] - tri[0]).cross(tri[2] - tri[0])
			if low > 0.0335 and top < 0.0505 and absf(normal.y) > 0.9 * normal.length():
				triangles.append(tri)
	check(triangles.size() > 1000, "the trail model has its ground (%d triangles)" % triangles.size())
	# the game culls back faces: every ground triangle is wound the same way (all face up), or the outside of
	# some bends would be holes
	var up: int = 0
	var down: int = 0
	for tri: PackedVector3Array in triangles:
		var rise: float = (tri[1] - tri[0]).cross(tri[2] - tri[0]).y
		if rise > 1e-9:
			up += 1
		elif rise < -1e-9:
			down += 1
	check(mini(up, down) == 0, "all the trail's ground faces one way (%d one way, %d the other)" % [up, down])
	var corners: Array = data["wild_path"]
	var spots: Array[Vector2] = []
	for i: int in corners.size() - 1:
		var a: Vector2 = corners[i]
		var b: Vector2 = corners[i + 1]
		var along: Vector2 = (b - a).normalized()
		var across := Vector2(-along.y, along.x)
		var count: int = int(a.distance_to(b) / 0.5)
		for k: int in count + 1:
			for off: float in [-STRIP_HALF, -0.6, 0.0, 0.6, STRIP_HALF]:
				spots.append(a.lerp(b, float(k) / count) + across * off)
	for i: int in range(1, corners.size()):
		for step: int in 24:
			spots.append((corners[i] as Vector2) + Vector2.from_angle(TAU * step / 24.0) * STRIP_HALF)
	var bare: Array[Vector2] = []
	for spot: Vector2 in spots:
		if ground_at(triangles, spot) <= STRIP_TOP + 0.003:
			bare.append(spot)
	check(bare.is_empty(), "the trail's ground covers the game's strip, over its corner discs (%d of %d spots bare: %s)"
		% [bare.size(), spots.size(), bare])


func scenes_and_embers() -> void:
	var placed: Array[String] = []
	for entry: Variant in data["props"]:
		if entry is Dictionary:
			placed.append(str(entry["model"]))
	for scene: String in SCENES:
		check(placed.has(DIR + scene), "%s stands on the trail" % scene)
	for path: String in GLOWING:
		var glows: bool = false
		for surface: Dictionary in surfaces(DIR + path):
			var material := StandardMaterial3D.new()
			material.resource_name = str(surface["material"])
			glows = glows or DayCycle.is_glow(material)
		check(glows, "%s has embers that light at night (a Glow material)" % path)
	# the camp's fire ring and lantern are separate glow surfaces, each small enough for a pool of light
	var camp_glows: int = 0
	for surface: Dictionary in surfaces(DIR + "scenes/camp.glb"):
		var material := StandardMaterial3D.new()
		material.resource_name = str(surface["material"])
		if not DayCycle.is_glow(material):
			continue
		camp_glows += 1
		var box := AABB((surface["points"] as PackedVector3Array)[0], Vector3.ZERO)
		for point: Vector3 in surface["points"]:
			box = box.expand(point)
		var widest: float = maxf(box.size.x, maxf(box.size.y, box.size.z))
		check(widest <= LampPools.LAMP_SIZE, "the camp's %s glows small enough for a pool of light (%.2f m)" % [surface["material"], widest])
	check(camp_glows >= 2, "the camp's fire ring and lantern glow apart (%d glow surfaces)" % camp_glows)
	for path: String in EMBERS:
		var ember: Color = Color.BLACK
		for surface: Dictionary in surfaces(DIR + path):
			if surface["material"] == EMBER_GLOW:
				ember = surface_colour(surface)
		var lit: Color = DayCycle.glow_colour_of(ember)
		check(ember != Color.BLACK and lit.r > 0.9 and lit.g < 0.75 and lit.b < 0.4,
			"%s: its embers glow ember orange on their own material (%s glows %s)" % [path, ember, lit])


## The trailhead's map table reads from the game's camera, which looks north from the south: the painted map
## (its blue lake picked out by colour) lies tipped up towards +z, not sideways.
func map_faces_the_camera() -> void:
	var lean := Vector3.ZERO
	var count: int = 0
	for surface: Dictionary in surfaces(DIR + "scenes/trailhead.glb"):
		var colours: PackedColorArray = surface["colours"] if surface["colours"] != null else PackedColorArray()
		if colours.is_empty():
			continue
		var points: PackedVector3Array = surface["points"]
		var indices: PackedInt32Array = surface["indices"]
		for k: int in range(0, indices.size(), 3):
			var c: Color = colours[indices[k]]
			if not c.is_equal_approx(LAKE_PAINT):
				continue
			var normal: Vector3 = (points[indices[k + 1]] - points[indices[k]]).cross(points[indices[k + 2]] - points[indices[k]])
			if normal.length() < 1e-8:
				continue
			normal = normal.normalized()
			if normal.y < 0.0:
				normal = -normal
			# the top of the patch: the face that leans up, not its thin sides
			if normal.y > 0.3:
				lean += normal
				count += 1
	check(count > 0, "the trailhead's map has its lake painted on (%d faces)" % count)
	check(lean.z > 2.0 * absf(lean.x), "the map table tips up towards the camera, not sideways (lean %s)" % lean)


func own_music_data() -> void:
	# its own tunes, not the shared ones nor the credits' (ending), in the town, on the trail and indoors
	for kind: String in ["town", "wild", "room"]:
		var piece: String = StoryMusic.piece_for(ID, kind)
		check(piece.begins_with("forge") and GameAudio.LOOPS.has(piece), "Cinder Hollow's %s plays its own tune (%s)" % [kind, piece])


func hills_outside() -> void:
	check(not (data["terrain"] as Dictionary).has("hills"), "no smooth terrain hills are left")
	var town := Rect2(Vector2(-16.0, -16.0), Vector2(32.0, 32.0))
	var wild := Rect2(Vector2(-20.0, -56.0), Vector2(40.0, 40.0))
	var hills: int = 0
	for entry: Dictionary in data["landmarks"]:
		var model: String = entry["model"]
		if not model.get_file().begins_with("hill-"):
			continue
		hills += 1
		var turn := Transform2D(deg_to_rad(-float(entry.get("turn", 0.0))), entry["at"])
		var scale: float = float(entry.get("scale", 1.0))
		var foot := Rect2(entry["at"], Vector2.ZERO)
		for surface: Dictionary in surfaces(model):
			for point: Vector3 in surface["points"]:
				foot = foot.expand(turn * (Vector2(point.x, point.z) * scale))
		check(not foot.intersects(town) and not foot.intersects(wild), "%s at %s stands outside the town and the wild area (%s)"
			% [model.get_file(), entry["at"], foot])
	check(hills >= 6, "the hills are the faceted models (%d)" % hills)


func fight_landmarks() -> void:
	var models: Array[String] = []
	for prop: Array in FightPlaces.look(ID)["wild_props"]:
		models.append(str(prop[0]))
	for wild: bool in [true, false]:
		var backdrop: Array[String] = FightPlaces.backdrop_of(ID, null, wild)
		if wild:
			check(backdrop.has(DIR + "landmarks/mill.glb"), "the wild fight shows the Mill Works round the field (%s)" % [backdrop])
		check(not backdrop.has(DIR + "landmarks/trail.glb"), "its backdrop never stands the trail's flat ground up (%s)" % [backdrop])
		for path: String in backdrop:
			if not models.has(path):
				models.append(path)
	# the fight stage has no DayCycle: its embers glow by the import alone (piece_import.gd sets up "Glow-ember")
	for path: String in models:
		if not path.begins_with(DIR):
			continue
		var model: Node = (load(path) as PackedScene).instantiate()
		for found: Node in model.find_children("*", "MeshInstance3D", true, false):
			var mesh: Mesh = (found as MeshInstance3D).mesh
			for i: int in mesh.get_surface_count():
				var material := mesh.surface_get_material(i) as BaseMaterial3D
				if material != null and material.resource_name == EMBER_GLOW:
					check(material.emission_enabled and material.emission.r > 0.9 and material.emission.b < 0.5,
						"on the fight stage %s's embers glow ember orange (emission %s)" % [path.get_file(), material.emission])
		model.free()


## In Story Mode: the gym's board shows below the HUD's top row at both sizes, and the town's music is its own.
func in_the_game() -> void:
	router = GameRouter.of(root)
	router.fade_time = 0.0
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/hollow-fixes-save.json" % checkout
	write(SAVE)
	await router.go("story")
	await settle()
	await steps(4)
	travel().go_now(ID)
	await steps(3)
	check(travel().area == ID and travel().place != null, "Cinder Hollow is built")
	if travel().place == null:
		clear()
		return
	tamer().place_at(PlaceMaps.start(ID))
	await steps(3)
	var music: StoryMusic = screen().get_node("StoryMusic") as StoryMusic
	check(music.piece_now() == StoryMusic.piece_for(ID, "town") and music.piece_now() == "forge",
		"Story Mode plays Cinder Hollow's own town tune (%s)" % music.piece_now())
	var gym: int = doors().houses.buildings.find("gym")
	check(gym >= 0, "Cinder Hollow has its gym")
	if gym >= 0:
		var door: Array[Vector3] = doors().houses.door_of(gym)
		var board: Vector3 = door[0] + Vector3(0.0, BOARD_Y, 0.0) + door[1] * LETTERS_OFF
		var size_before: Vector2i = root.size
		for size: Vector2i in SIZES:
			root.size = size
			tamer().place_at((doors().step_out_of(gym)[0] as Vector3) + door[1] * 2.5, atan2(-door[1].x, -door[1].z) + PI)
			screen().camera().snap()
			await steps(4)
			var top_row: float = 0.0
			for name: String in ["PauseMenu/PauseButton", "Title"]:
				var control: Control = screen().get_node_or_null(name) as Control
				if control != null and control.is_visible_in_tree():
					top_row = maxf(top_row, control.get_global_rect().end.y)
			var shown: Vector2 = screen().camera().unproject_position(board)
			var seen: bool = not screen().camera().is_position_behind(board) and Rect2(Vector2.ZERO, Vector2(size)).has_point(shown)
			check(seen and shown.y > top_row + 8.0, "%dx%d: the Forge Gym board shows below the HUD's top row (at y %.0f, the row ends at %.0f)"
				% [size.x, size.y, shown.y, top_row])
		root.size = size_before
	travel().go_now(GamePlaces.HEARTHFIELD)
	await steps(2)
	clear()
