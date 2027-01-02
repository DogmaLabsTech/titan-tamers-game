class_name PlaceKit
extends RefCounted
## The world kit's pieces of a place (docs/world-kit.md): what PlaceArea builds from a place's
## optional keys (PlaceMaps, and the place's own file assets/story/places/<id>/place.gd). Each
## function here reads one key and returns the nodes for it, or nothing when the key is absent, so
## a place without the kit's keys is built from the shared pieces alone (tests/story/test_world_kit.gd).
## Spots are metres from the place's origin, as everywhere in PlaceMaps; `area.at()` puts them in
## the world.

## The path materials of the "ground" key: the shader's path_kind, the size of one piece (along the
## way, across it; metres) and the footstep sound walking on it (GroundKind).
const PATHS: Dictionary[String, Array] = {
	"cobble": [0, Vector2(0.38, 0.38), GroundKind.COBBLE],
	"brick": [1, Vector2(0.25, 0.12), GroundKind.COBBLE],
	"planks": [2, Vector2(0.22, 4.0), GroundKind.WOOD],
	"flagstone": [3, Vector2(0.7, 0.55), GroundKind.COBBLE],
	"gravel": [4, Vector2(0.2, 0.2), GroundKind.DIRT],
	"ash": [4, Vector2(0.2, 0.2), GroundKind.DIRT],
	"asphalt": [5, Vector2(1.0, 1.0), GroundKind.COBBLE],
}
const GROUND_SHADER: String = "res://assets/story/shaders/place_ground.gdshader"
const POND_SHADER: String = "res://assets/story/shaders/pond_water.gdshader"
const WATER_MARK_SHADER: String = "res://assets/story/shaders/water_mark.gdshader"
## A shared prop's model (PropRows' town props) or tree kind (TownPieces: tree, tree-pine,
## tree-fruit, bush); anything starting with res:// is a model file of its own.
const SHARED_TREES: String = TownPieces.FOLDER
## Sounds by name: the Story Mode sounds (assets/story/audio/<name>.ogg), then the game's
## (assets/audio/<name>.mp3: nature, water, storm, fire...).
const SOUND_FOLDERS: Array[String] = ["res://assets/story/audio/%s.ogg", "res://assets/audio/%s.mp3"]
## The kinds of edge drawn by name ("edge"), and an edge model's default spacing (m).
const EDGES: Array[String] = ["hedge", "rock", "none"]
const EDGE_STEP: float = 2.0
## The most lines of its own words a place's signpost may have (the travel panel fits 4:3 with them).
const SIGNPOST_LINES: int = 2
## A hill, bank or step's default colour when it gives none: the place's darkest grass, a little lighter.
const EARTH_LIFT: float = 1.12
## Painted marks lie this far over the ground (over the wild path's LIFT, so they never flicker).
const MARK_LIFT: float = 0.03


## A prop entry as one shape: [model, spot, turned (, size (, tint))] or {model, at, turn, scale,
## tint, block, block_at}. Returns {model, at, turn, scale, tint, block (Vector3, ZERO for none),
## block_at}.
static func prop_spec(entry: Variant) -> Dictionary:
	var spec: Dictionary = {"turn": 0.0, "scale": 1.0, "tint": Color.WHITE, "block": Vector3.ZERO, "block_at": Vector3.INF}
	if entry is Array:
		var a: Array = entry
		spec["model"] = str(a[0])
		spec["at"] = a[1]
		spec["turn"] = float(a[2]) if a.size() > 2 else 0.0
		spec["scale"] = float(a[3]) if a.size() > 3 else 1.0
		spec["tint"] = a[4] if a.size() > 4 else Color.WHITE
	else:
		var d: Dictionary = entry
		spec["model"] = str(d["model"])
		spec["at"] = d["at"]
		for key: String in ["turn", "scale", "tint", "block", "block_at"]:
			if d.has(key):
				spec[key] = d[key]
		spec["turn"] = float(spec["turn"])
		spec["scale"] = float(spec["scale"])
	return spec


## True for a prop the shared rows draw (PlaceProps): a shared model, not tinted.
static func is_shared_prop(spec: Dictionary) -> bool:
	return not str(spec["model"]).begins_with("res://") and spec["tint"] == Color.WHITE


## A tree entry as one shape: a spot (Vector2: the style tree) or {at, kind ("style", a
## shared kind or a res:// model), size (1 = the model's own; the style tree's default when left
## out), turn, block (true), radius}.
static func tree_spec(entry: Variant, index: int) -> Dictionary:
	var spec: Dictionary = {"kind": "style", "size": -1.0, "turn": index * 67.0, "block": true,
			"radius": TownLayout.TREE_RADIUS}
	if entry is Vector2:
		spec["at"] = entry
		return spec
	var d: Dictionary = entry
	spec["at"] = d["at"]
	for key: String in ["kind", "size", "turn", "block", "radius"]:
		if d.has(key):
			spec[key] = d[key]
	return spec


## The model file of a shared tree kind or own model path.
static func tree_model(kind: String) -> String:
	return kind if kind.begins_with("res://") else SHARED_TREES % kind


## What edge place `data` has round it ("edge"): "hedge" (the default), "rock", "none" (the boxes
## block, nothing is drawn) or "model" (a dictionary {model, step, height, toon}: its own model
## laid along each line). Anything else is a hedge, with a warning.
static func edge_kind(data: Dictionary) -> String:
	var edge: Variant = data.get("edge", "hedge")
	if edge is Dictionary:
		if (edge as Dictionary).has("model"):
			return "model"
		push_warning("PlaceKit: the edge model has no 'model'; a hedge instead")
		return "hedge"
	if EDGES.has(str(edge)):
		return str(edge)
	push_warning("PlaceKit: no edge called '%s'; a hedge instead" % edge)
	return "hedge"


## The copies of an edge model ({model, step, height}) along one hedge line (its middle and box
## size, in the world): one every `step` m (EDGE_STEP), spread evenly to fill the line, each its
## model's x along the line, standing on the ground, stretched up to `height` m when given.
## [path, Transform3D, Color.WHITE] as ModelRows draws them.
static func edge_copies(edge: Dictionary, middle: Vector3, size: Vector3) -> Array[Array]:
	var path: String = str(edge["model"])
	var along_x: bool = size.x >= size.z
	var length: float = maxf(size.x, size.z)
	var count: int = maxi(roundi(length / maxf(float(edge.get("step", EDGE_STEP)), 0.1)), 1)
	var stretch: float = 1.0
	if edge.has("height"):
		var tall: float = model_box(path).size.y
		stretch = float(edge["height"]) / tall if tall > 0.0 else 1.0
	var basis: Basis = Basis(Vector3.UP, 0.0 if along_x else PI / 2.0) * Basis.from_scale(Vector3(1.0, stretch, 1.0))
	var way: Vector3 = Vector3.RIGHT if along_x else Vector3.BACK
	var out: Array[Array] = []
	for k: int in count:
		var spot: Vector3 = middle + way * (-length / 2.0 + length * (k + 0.5) / count)
		spot.y = 0.0
		var own: Basis = basis
		if bool(edge.get("vary", false)):
			# Every other piece turned about, each a little higher or lower: no pattern along the edge.
			own = basis * Basis(Vector3.UP, PI * (k % 2)) * Basis.from_scale(Vector3(1.0, 1.0 + 0.24 * sin(k * 2.4 + middle.x + middle.z), 1.0))
		out.append([path, Transform3D(own, spot), Color.WHITE])
	return out


## The box round model `path`'s meshes as they sit in it (ModelRows.parts_of); empty for none.
static func model_box(path: String) -> AABB:
	var box := AABB()
	var first: bool = true
	for part: Array in ModelRows.parts_of(path):
		var piece: AABB = (part[1] as Transform3D) * (part[0] as Mesh).get_aabb()
		box = piece if first else box.merge(piece)
		first = false
	return box


## The ground's material for place `id` with the "ground" key: place_ground.gdshader in the place's
## colours, its paths painted in its own material. `paths` are the town paths in the world (x, z,
## half x, half z).
static func ground_material(data: Dictionary, paths: Array[Vector4]) -> ShaderMaterial:
	var ground: Dictionary = data["ground"]
	var look := ShaderMaterial.new()
	look.shader = load(GROUND_SHADER) as Shader
	GroundPaint.grass(look)
	GroundPaint.paving(look)
	var colours: Array = data["look"]["grass"]
	look.set_shader_parameter("grass_dark", colours[0])
	look.set_shader_parameter("grass_light", colours[1])
	look.set_shader_parameter("grass_dry", colours[2])
	look.set_shader_parameter("paths", paths.slice(0, PathEdge.SHADER_PATHS))
	look.set_shader_parameter("path_count", mini(paths.size(), PathEdge.SHADER_PATHS))
	look.set_shader_parameter("edge_base", PathEdge.EDGE_BASE)
	look.set_shader_parameter("edge_reach", PathEdge.EDGE_REACH)
	look.set_shader_parameter("edge_share", PathEdge.EDGE_SHARE)
	var kind: String = str(ground.get("path", "cobble"))
	if not PATHS.has(kind):
		push_warning("PlaceKit: no path material '%s'; cobble instead" % kind)
		kind = "cobble"
	look.set_shader_parameter("path_kind", int(PATHS[kind][0]))
	look.set_shader_parameter("piece_size", ground.get("piece", PATHS[kind][1]))
	var stones: Array = ground.get("colours", [])
	for i: int in mini(stones.size(), 3):
		look.set_shader_parameter(["stone_a", "stone_b", "gap_color"][i], stones[i])
	if ground.has("worn"):
		look.set_shader_parameter("stone_worn", ground["worn"])
	if ground.has("moss"):
		look.set_shader_parameter("moss", ground["moss"])
	look.set_shader_parameter("kerb_width", float(ground.get("kerb", 0.0)))
	if ground.has("kerb_colour"):
		look.set_shader_parameter("kerb_color", ground["kerb_colour"])
	look.set_shader_parameter("lines", bool(ground.get("lines", false)))
	if ground.has("line_colour"):
		look.set_shader_parameter("line_color", ground["line_colour"])
	look.set_shader_parameter("sand", bool(ground.get("sand", false)))
	if ground.has("second"):
		look.set_shader_parameter("ground_second", ground["second"])
		look.set_shader_parameter("second_share", float(ground.get("second_share", 0.35)))
		look.set_shader_parameter("second_size", float(ground.get("second_size", 6.0)))
	return look


## The footstep sound on place `data`'s town paths (GroundKind.COBBLE unless its "ground" says else).
static func path_step(data: Dictionary) -> StringName:
	var ground: Dictionary = data.get("ground", {})
	if ground.has("step"):
		return StringName(str(ground["step"]))
	var kind: String = str(ground.get("path", "cobble"))
	return PATHS[kind][2] if PATHS.has(kind) else GroundKind.COBBLE


## The ground's painted marks ("ground" -> "marks": [{at, size, turn, colour, texture, paint, water}]): flat
## see-through quads just over the ground (lines, arrows, a line, puddles, leaf litter). "paint" (GroundPaint.mark):
## what it is made of, so it has the paths' own grain up close. One that is `water` (true) has the hour's sky lying on it
## (water_mark.gdshader).
static func marks(area: PlaceArea) -> Node3D:
	var list: Array = (area.data.get("ground", {}) as Dictionary).get("marks", [])
	if list.is_empty():
		return null
	var node := Node3D.new()
	node.name = "Marks"
	for i: int in list.size():
		var mark: Dictionary = list[i]
		var look: Material = _water_mark(mark) if bool(mark.get("water", false)) \
				else GroundPaint.mark(mark) if mark.has("paint") else _painted_mark(mark)
		# The painted ground draws before the lamp pools and glows: a big mark near the camera would cover them.
		look.render_priority = -1
		var plane := PlaneMesh.new()
		plane.size = mark.get("size", Vector2.ONE)
		plane.material = look
		var quad := MeshInstance3D.new()
		quad.name = "Mark%d" % i
		quad.mesh = plane
		quad.position = area.at(mark["at"]) + Vector3(0.0, MARK_LIFT, 0.0)
		quad.rotation.y = deg_to_rad(float(mark.get("turn", 0.0)))
		quad.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.add_child(quad)
	return node


static func _painted_mark(mark: Dictionary) -> StandardMaterial3D:
	var look := StandardMaterial3D.new()
	look.albedo_color = mark.get("colour", Color(1.0, 1.0, 1.0, 0.8))
	look.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	look.roughness = 1.0
	look.albedo_texture = _mark_picture(mark)
	return look


static func _water_mark(mark: Dictionary) -> ShaderMaterial:
	var look := ShaderMaterial.new()
	look.shader = load(WATER_MARK_SHADER) as Shader
	GroundPaint.water(look)
	look.set_shader_parameter(&"colour", mark.get("colour", Color.WHITE))
	look.set_shader_parameter(&"picture", _mark_picture(mark))
	return look


static func _mark_picture(mark: Dictionary) -> Texture2D:
	if mark.has("texture") and ResourceLoader.exists(str(mark["texture"])):
		return load(str(mark["texture"])) as Texture2D
	return null


## A landmark's mesh of so many triangles casts its shadow from a copy at this detail (BuildingList.cheap_shadows): a depot
## or a clock tower drawn whole into every shadow pass costs as much again as it does on the screen.
const LANDMARK_SHADOW_FROM: int = 3000
const LANDMARK_SHADOW_DETAIL: float = 0.1


## The landmarks ("landmarks": [{model, at, turn, scale, block, block_at, shadow (false: it throws none)}]): structures to look at,
## each its model as made (its own materials, as the buildings'), blocking a box when it has one.
static func landmarks(area: PlaceArea) -> Node3D:
	var list: Array = area.data.get("landmarks", [])
	if list.is_empty():
		return null
	var node := Node3D.new()
	node.name = "Landmarks"
	for i: int in list.size():
		var mark: Dictionary = list[i]
		var path: String = str(mark["model"])
		var holder: Node3D = StaticBody3D.new() if mark.has("block") else Node3D.new()
		holder.name = "Landmark%d" % i
		holder.position = area.at(mark["at"])
		holder.rotation.y = deg_to_rad(float(mark.get("turn", 0.0)))
		var packed: PackedScene = load(path) as PackedScene if ResourceLoader.exists(path) else null
		if packed == null:
			push_warning("PlaceKit: no landmark model at %s" % path)
		else:
			var model: Node3D = packed.instantiate() as Node3D
			model.name = "Model"
			model.scale = Vector3.ONE * float(mark.get("scale", 1.0))
			if not bool(mark.get("shadow", true)):
				for mesh: Node in model.find_children("*", "MeshInstance3D", true, false):
					(mesh as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			BuildingList.cheap_shadows(model, LANDMARK_SHADOW_DETAIL, LANDMARK_SHADOW_FROM)
			holder.add_child(model)
		if mark.has("block"):
			var size: Vector3 = mark["block"]
			holder.add_child(box_shape(size, mark.get("block_at", Vector3(0.0, size.y / 2.0, 0.0))))
		node.add_child(holder)
	return node


## The landmarks' motion ("spin": degrees a second; "clock": true, its hands follow the day), or
## null when none moves. Built after landmarks(): it reads their Model nodes.
static func landmark_motion(area: PlaceArea) -> LandmarkMotion:
	if area.landmarks == null:
		return null
	var list: Array = area.data.get("landmarks", [])
	var motion := LandmarkMotion.new()
	motion.name = "LandmarkMotion"
	for i: int in list.size():
		var mark: Dictionary = list[i]
		var model: Node3D = area.landmarks.get_child(i).get_node_or_null("Model") as Node3D
		if model == null:
			continue
		if mark.has("spin") and not is_zero_approx(float(mark["spin"])):
			motion.spins.append([model, float(mark["spin"])])
		if bool(mark.get("clock", false)):
			var hands: ClockHands = ClockHands.of(model)
			if hands == null:
				push_warning("PlaceKit: landmark %s has no HourHand or MinuteHand" % mark["model"])
			else:
				motion.clocks.append(hands)
	if motion.spins.is_empty() and motion.clocks.is_empty():
		motion.free()
		return null
	return motion


static func box_shape(size: Vector3, middle: Vector3) -> CollisionShape3D:
	var shape := CollisionShape3D.new()
	shape.name = "Shape"
	var box := BoxShape3D.new()
	box.size = size
	shape.shape = box
	shape.position = middle
	return shape


## The place's ambient sounds ("ambient": [{sound, volume, at, reach}]), looped.
static func ambient(area: PlaceArea) -> PlaceSounds:
	var list: Array = area.data.get("ambient", [])
	if list.is_empty():
		return null
	var sounds := PlaceSounds.new()
	sounds.name = "Ambient"
	sounds.tamer = area.tamer
	for entry: Dictionary in list:
		var spec: Dictionary = entry.duplicate()
		if entry.has("at"):
			spec["at"] = area.at(entry["at"])
		sounds.specs.append(spec)
	return sounds


## The stream of sound `name` (a name in SOUND_FOLDERS, or a res:// file), set to loop; null with a
## warning when there is none.
static func looped_sound(name: String) -> AudioStream:
	var path: String = name
	if not name.begins_with("res://"):
		path = ""
		for folder: String in SOUND_FOLDERS:
			if ResourceLoader.exists(folder % name):
				path = folder % name
				break
	if path.is_empty() or not ResourceLoader.exists(path):
		push_warning("PlaceKit: no sound called %s" % name)
		return null
	var stream: AudioStream = (load(path) as AudioStream).duplicate() as AudioStream
	if stream is AudioStreamOggVorbis:
		(stream as AudioStreamOggVorbis).loop = true
	elif stream is AudioStreamMP3:
		(stream as AudioStreamMP3).loop = true
	elif stream is AudioStreamWAV:
		(stream as AudioStreamWAV).loop_mode = AudioStreamWAV.LOOP_FORWARD
	return stream


## The earth colour of a hill, bank or step that names none: the place's darkest grass, a little lighter.
static func earth(area: PlaceArea, given: Variant) -> Color:
	if given is Color:
		return given
	return (area.data["look"]["grass"][0] as Color) * EARTH_LIFT


## The keys a place may have: PlaceMaps' own and the kit's.
const KEYS: Array[String] = ["origin", "look", "edge", "houses", "props", "trees", "rocks", "water", "wild_path",
	"grass", "homes", "pool", "levels", "sea", "buildings", "turned_houses", "landmarks", "ground", "terrain", "sky", "light",
	"ambient", "music", "people", "signpost", "cuts", "no_shadow",
	# A star gate ("gate"), and the keys of a place behind one (PlaceMaps.BEYOND).
	"walk", "start", "gate", "lanterns", "shells", "tides", "moon", "guardian", "isles", "isle_model", "winds", "storm", "crystals", "lava", "stars", "cosmos"]
## The keys each part of a place's data may hold (problems() names any other: a typo would be quietly
## ignored). Entries that may be a plain array (props, trees) are checked only when they are dictionaries.
const INNER_KEYS: Dictionary = {
	"buildings": ["model", "footprint", "door", "door_width", "scale", "sign", "sign_model", "sign_at", "sign_size"],
	"landmarks": ["model", "at", "scale", "turn", "block", "block_at", "against", "spin", "clock", "backdrop", "shadow"],
	"edge": ["model", "step", "height", "toon", "vary"],
	"signpost": ["words"],
	"props": ["model", "at", "turn", "scale", "tint", "block", "block_at", "against"],
	"trees": ["at", "kind", "size", "turn", "block", "radius"],
	"ground": ["path", "colours", "piece", "kerb", "kerb_colour", "lines", "line_colour", "second", "second_share",
		"second_size", "sand", "moss", "worn", "step", "trail", "marks"],
	"marks": ["at", "size", "turn", "texture", "colour", "paint", "water"],
	"terrain": ["hills", "banks", "steps", "rivers", "ponds"],
	"hills": ["at", "size", "height", "colour", "block"],
	"banks": ["at", "size", "turn", "colour"],
	"steps": ["at", "size", "turn", "count", "colour"],
	"rivers": ["points", "width"],
	"ponds": ["at", "radius"],
	"sky": ["tint", "clouds"],
	"light": ["sun", "sun_energy", "ambient", "ambient_energy", "fog", "exposure", "saturation", "fog_density",
		"fog_begin", "fog_end", "sun_turn", "mist", "beams", "hour"],
	"ambient": ["sound", "volume", "at", "reach"],
	"people": ["tint", "scale", "hat", "hat_at", "who"],
	"who": ["tint", "scale", "hat", "hat_at"],
	"gate": ["at", "to", "steps"],
	"guardian": ["titan", "at", "level", "tall", "flag"],
	"moon": ["at", "radius", "face", "wide"],
	"isles": ["at", "half", "seed"],
	"storm": ["level", "banks"],
}
## The keys an entry of each part must have.
const NEEDED_KEYS: Dictionary = {"edge": ["model"], "props": ["model", "at"], "trees": ["at"], "landmarks": ["model", "at"], "marks": ["at"], "hills": ["at"], "banks": ["at"],
	"steps": ["at"], "rivers": ["points"], "ponds": ["at"], "ambient": ["sound"],
	"gate": ["at", "to"], "guardian": ["titan", "at", "level", "flag"], "moon": ["at", "radius", "face", "wide"],
	"isles": ["at", "half", "seed"], "storm": ["level", "banks"]}


## What is wrong with place data `data` (tests/story/test_place_files.gd): unknown keys, model and
## sound files that are not there, tunes and path materials the game does not have. [] when all is well.
static func problems(data: Dictionary) -> PackedStringArray:
	var out: PackedStringArray = []
	for key: Variant in data:
		if not KEYS.has(str(key)):
			out.append("unknown key '%s'" % key)
	var ground: Dictionary = data.get("ground", {})
	var terrain: Dictionary = data.get("terrain", {})
	var people: Dictionary = data.get("people", {})
	var models: Array[String] = []
	# Those drawn by ModelRows (own or tinted props, trees with a kind, the edge): the only ones "no_shadow" can name.
	var in_rows: Array[String] = []
	var parts: Array[Array] = [["ground", [ground]], ["terrain", [terrain]], ["sky", [data.get("sky", {})]],
		["light", [data.get("light", {})]], ["people", [people]], ["landmarks", data.get("landmarks", [])],
		["props", data.get("props", [])], ["trees", data.get("trees", [])], ["ambient", data.get("ambient", [])],
		["marks", ground.get("marks", [])], ["buildings", (data.get("buildings", {}) as Dictionary).values()],
		["who", (people.get("who", {}) as Dictionary).values()], ["signpost", [data.get("signpost", {})]]]
	parts.append(["isles", data.get("isles", [])])
	for part: String in ["gate", "guardian", "moon", "storm"]:
		if data.has(part):
			parts.append([part, [data[part]]])
	var edge: Variant = data.get("edge", "hedge")
	if edge is Dictionary:
		parts.append(["edge", [edge]])
		if (edge as Dictionary).has("model"):
			models.append(str(edge["model"]))
			in_rows.append(str(edge["model"]))
	elif not EDGES.has(str(edge)):
		out.append("no edge called '%s' (hedge, rock, none or {model, ...})" % edge)
	for part: String in ["hills", "banks", "steps", "rivers", "ponds"]:
		parts.append([part, terrain.get(part, [])])
	for part: Array in parts:
		for entry: Variant in part[1]:
			if entry is Dictionary:
				out.append_array(entry_problems(part[0], entry))
	for building: Variant in data.get("buildings", {}):
		if not BuildingList.knows(str(building)):
			out.append("no building called '%s'" % building)
		var own: Dictionary = data["buildings"][building]
		for key: String in ["model", "sign_model"]:
			if own.has(key):
				models.append(str(own[key]))
	for mark: Dictionary in data.get("landmarks", []):
		models.append(str(mark.get("model", "")))
		if mark.has("backdrop") and not mark["backdrop"] is bool:
			out.append("landmark %s: \"backdrop\" is true or false, not %s" % [str(mark.get("model", "")).get_file(), mark["backdrop"]])
	for entry: Variant in data.get("props", []):
		if entry is Dictionary and not entry_problems("props", entry).is_empty():
			continue
		var prop: Dictionary = prop_spec(entry)
		var model: String = str(prop["model"])
		model = model if model.begins_with("res://") else PropRows.FOLDERS[PropRows.TOWN] % model
		models.append(model)
		if not is_shared_prop(prop):
			in_rows.append(model)
	for i: int in (data.get("trees", []) as Array).size():
		if data["trees"][i] is Dictionary and not entry_problems("trees", data["trees"][i]).is_empty():
			continue
		var kind: String = str(tree_spec(data["trees"][i], i)["kind"])
		if kind != "style":
			models.append(tree_model(kind))
			in_rows.append(tree_model(kind))
	for look: Dictionary in [people] + (people.get("who", {}) as Dictionary).values():
		if look.has("hat"):
			models.append(str(look["hat"]))
	for model: String in models:
		if not ResourceLoader.exists(model):
			out.append("no model at '%s'" % model)
	for sound: Dictionary in data.get("ambient", []):
		if looped_sound(str(sound.get("sound", ""))) == null:
			out.append("no sound called '%s'" % sound.get("sound", ""))
	for kind: Variant in data.get("music", {}):
		if not GameAudio.LOOPS.has(str(data["music"][kind])) or not StoryMusic.PLACE_MUSIC.has(str(kind)):
			out.append("music '%s': '%s' is not a tune of GameAudio.LOOPS for town, wild or room" % [kind, data["music"][kind]])
	var cuts: Variant = data.get("cuts", [])
	if not cuts is Array or not (cuts as Array).all(func(z: Variant) -> bool: return z is float or z is int):
		out.append("cuts: a list of z values ([-16.0])")
	var flat: Variant = data.get("no_shadow", [])
	if not flat is Array:
		out.append("no_shadow: a list of models")
	else:
		for model: Variant in flat:
			if not in_rows.has(str(model)):
				out.append("no_shadow: no own or tinted prop, no edge and no tree with a kind here is '%s'" % model)
	var signpost: Variant = data.get("signpost", {})
	if not signpost is Dictionary or not (signpost as Dictionary).get("words", []) is Array \
			or not ((signpost as Dictionary).get("words", []) as Array).all(func(w: Variant) -> bool: return w is String):
		out.append("signpost: words must be a list of words ([\"...\"])")
	elif ((signpost as Dictionary).get("words", []) as Array).size() > SIGNPOST_LINES:
		out.append("signpost: at most %d lines of words (the travel panel must fit on the screen)" % SIGNPOST_LINES)
	if ground.has("path") and not PATHS.has(str(ground["path"])):
		out.append("no path material '%s'" % ground["path"])
	for mark: Dictionary in ground.get("marks", []):
		if mark.has("texture") and not ResourceLoader.exists(str(mark["texture"])):
			out.append("no texture at '%s'" % mark["texture"])
	return out


## The problems of one dictionary entry of `part` (a key of INNER_KEYS): keys it may not hold and keys
## it must hold but does not.
static func entry_problems(part: String, entry: Dictionary) -> PackedStringArray:
	var out: PackedStringArray = []
	for key: Variant in entry:
		if not (INNER_KEYS[part] as Array).has(str(key)):
			out.append("%s: unknown key '%s'" % [part, key])
	for key: String in NEEDED_KEYS.get(part, []):
		if not entry.has(key):
			out.append("%s: needs '%s'" % [part, key])
	if part == "ambient":
		if entry.has("reach") and float(entry["reach"]) < PlaceSounds.MIN_REACH:
			out.append("ambient: reach %s is under %s m" % [entry["reach"], PlaceSounds.MIN_REACH])
		if entry.has("volume") and (float(entry["volume"]) < 0.0 or float(entry["volume"]) > 1.0):
			out.append("ambient: volume %s is not 0 to 1" % entry["volume"])
	return out
