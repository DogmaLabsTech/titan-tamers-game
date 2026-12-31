class_name PeoplePaint
extends RefCounted
## Dresses the people models (scripts/story/blender/build_people.py) in colours: one model, many people.
## Their paint is nearly white and every part of a person (PARTS) carries its colour in the mesh, with
## which part it is in the colour's alpha. dress() gives a model a copy of its mesh in other colours, so
## everyone of a model shares one texture and one material and costs one draw. A model without parts (the
## tamer, a titan) is left alone.

## The parts, in the order of people_kit.py's REGIONS (a point's alpha is its place here over 255).
const PARTS: Array[String] = ["fixed", "skin", "hair", "top", "bottom", "trim", "shoes", "extra", "under", "socks", "brow"]
## What a piece belongs to that not everybody of the model wears, in the order of folk_mesh.py's CHOICES (a point's alpha is
## its part and CHOICE_STEP times its place here). dress() leaves out what is not named under WEARS, so people of one model
## get outlines of their own in one mesh and one draw. "" is always there; of an _a and _b one is always worn, the _a when
## neither is named.
const CHOICES: Array[String] = ["", "hat", "bag", "scarf", "shawl", "apron", "hand", "back", "hair_a", "hair_b", "over_a", "over_b", "legs_a", "legs_b", "brim"]
const CHOICE_STEP: int = 16
## The entry of dress()'s colours that names what is worn (an Array of CHOICES).
const WEARS: String = "wears"
## How bright (linear) the parts are painted (people_kit.py: LEVEL, CLOTH_LEVEL): a part's colour in the mesh is
## its true colour over this. The old people's white hair is painted brighter than the others'.
const LEVEL: float = 0.84
const HAIR_LEVEL: float = 0.62
const WHITE_HAIR_LEVEL: float = 0.86
const WHITE_HAIRED: Array[String] = ["grandpa", "grandma"]
## Brows are the hair's colour, this much darker.
const BROW: float = 0.8
## What a dressed mesh was given, kept on its node: {part: Color}.
const WORN: StringName = &"people_colours"
const OWN_MESH: StringName = &"people_mesh"
## Under a hat the hair is pressed onto the head: this much (m) over the skull, from HAT_RIM (m over the head's
## middle) up, eased in over HAT_EASE. The skull's half sizes are tamer_body.py's HEAD_HALF.
const SKULL: Vector3 = Vector3(0.112, 0.138, 0.122)
const HAT_OVER: float = 0.007
const HAT_RIM: float = 0.028
const HAT_EASE: float = 0.03

## One entry per model mesh: its arrays, parts and levels of detail, read once.
static var _read: Dictionary[Mesh, Dictionary] = {}
## The dressed meshes, kept for the run: the same clothes on the same model are the same mesh.
static var _made: Dictionary[String, ArrayMesh] = {}


## Gives every people mesh under `person` these colours ({part: Color}; parts not named keep the model's own),
## its hair pressed down when `under_hat` (the head's middle and size, or an empty array). Returns how many.
static func dress(person: Node, colours: Dictionary, under_hat: Array = []) -> int:
	var count: int = 0
	for mesh_node: MeshInstance3D in meshes_of(person):
		var own: Mesh = mesh_node.get_meta(OWN_MESH) if mesh_node.has_meta(OWN_MESH) else mesh_node.mesh
		var key: String = "%d %s %s" % [own.get_rid().get_id(), str(colours), str(under_hat)]
		if not _made.has(key):
			_made[key] = _dressed(own, colours, under_hat)
		var toon: Material = mesh_node.get_surface_override_material(0)
		mesh_node.mesh = _made[key]
		mesh_node.set_surface_override_material(0, toon)
		mesh_node.set_meta(OWN_MESH, own)
		mesh_node.set_meta(WORN, colours)
		count += 1
	return count


## Back to the model's own colours.
static func undress(person: Node) -> void:
	for mesh_node: MeshInstance3D in meshes_of(person):
		if mesh_node.has_meta(OWN_MESH):
			var toon: Material = mesh_node.get_surface_override_material(0)
			mesh_node.mesh = mesh_node.get_meta(OWN_MESH)
			mesh_node.set_surface_override_material(0, toon)
			mesh_node.remove_meta(OWN_MESH)
			mesh_node.remove_meta(WORN)


## The colours `person` was dressed in ({} in the model's own).
static func worn(person: Node) -> Dictionary:
	for mesh_node: MeshInstance3D in meshes_of(person):
		return mesh_node.get_meta(WORN, {})
	return {}


## The meshes under `person` that can be dressed: skinned ones whose points say which part they are.
static func meshes_of(person: Node) -> Array[MeshInstance3D]:
	var out: Array[MeshInstance3D] = []
	for found: Node in person.find_children("*", "MeshInstance3D", true, false):
		var mesh_node := found as MeshInstance3D
		if mesh_node.skin != null and mesh_node.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY and mesh_node.mesh is ArrayMesh and mesh_node.mesh.get_surface_count() == 1 \
				and mesh_node.mesh.surface_get_format(0) & Mesh.ARRAY_FORMAT_COLOR:
			out.append(mesh_node)
	return out


## The part each of a mesh's points belongs to (its place in PARTS).
static func parts_of(mesh: Mesh) -> PackedByteArray:
	return _source(mesh)["parts"]


static func _source(mesh: Mesh) -> Dictionary:
	if _read.has(mesh):
		return _read[mesh]
	var arrays: Array = mesh.surface_get_arrays(0)
	var colours: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
	var parts := PackedByteArray()
	parts.resize(colours.size())
	var choices := PackedByteArray()
	for i: int in colours.size():
		var code: int = colours[i].a8
		parts[i] = clampi(code % CHOICE_STEP, 0, PARTS.size() - 1)
		if code >= CHOICE_STEP:
			if choices.is_empty():
				choices.resize(colours.size())
			choices[i] = code / CHOICE_STEP
	_read[mesh] = {"arrays": arrays, "parts": parts, "blend": mesh.surface_get_blend_shape_arrays(0), "lods": _lods(mesh)}
	if not choices.is_empty():
		_read[mesh]["runs"] = _runs(arrays[Mesh.ARRAY_INDEX], choices)
		_read[mesh]["lod_runs"] = {}
		for far: float in _read[mesh]["lods"]:
			_read[mesh]["lod_runs"][far] = _runs(_read[mesh]["lods"][far], choices)
	return _read[mesh]


## The triangles of `indices` in stretches of one choice: [[choice, from, up to], ...]. The builder keeps each choice's
## triangles together (test_folk_models holds it to that), so a stretch that starts and ends alike is one.
static func _runs(indices: PackedInt32Array, choices: PackedByteArray) -> Array[Array]:
	var out: Array[Array] = []
	if not indices.is_empty():
		_split(indices, choices, 0, indices.size() / 3 - 1, out)
	return out


static func _split(indices: PackedInt32Array, choices: PackedByteArray, first: int, last: int, out: Array[Array]) -> void:
	var choice: int = choices[indices[first * 3]]
	if choice == choices[indices[last * 3]]:
		if out.is_empty() or out[-1][0] != choice:
			out.append([choice, first * 3, first * 3])
		out[-1][2] = last * 3 + 3
		return
	var middle: int = (first + last) / 2
	_split(indices, choices, first, middle, out)
	_split(indices, choices, middle + 1, last, out)


## The triangles of `indices` that somebody who wears `wears` shows.
static func _worn_of(indices: PackedInt32Array, runs: Array[Array], wears: Array) -> PackedInt32Array:
	var on := PackedByteArray()
	for choice: String in CHOICES:
		var twin: String = choice.trim_suffix("_a") + "_b"
		on.append(1 if choice.is_empty() or choice in wears or (choice.ends_with("_a") and not twin in wears) else 0)
	var out := PackedInt32Array()
	for run: Array in runs:
		if on[mini(run[0], CHOICES.size() - 1)] == 1:
			out.append_array(indices.slice(run[1], run[2]))
	return out


## What `mesh` offers to choose from (CHOICES without "").
static func offers(mesh: Mesh) -> Array[String]:
	var out: Array[String] = []
	for run: Array in _source(mesh).get("runs", []):
		if run[0] > 0 and not CHOICES[run[0]] in out:
			out.append(CHOICES[run[0]])
	return out


## The import's levels of detail, as add_surface_from_arrays takes them ({edge length: indices}).
static func _lods(mesh: Mesh) -> Dictionary:
	var out: Dictionary = {}
	var surface: Dictionary = RenderingServer.mesh_get_surface(mesh.get_rid(), 0)
	var wide: bool = int(surface.get("vertex_count", 0)) > 65536
	for lod: Dictionary in surface.get("lods", []):
		var data: PackedByteArray = lod["index_data"]
		var indices := PackedInt32Array()
		if wide:
			indices = data.to_int32_array()
		else:
			indices.resize(data.size() / 2)
			for i: int in indices.size():
				indices[i] = data.decode_u16(i * 2)
		out[float(lod["edge_length"])] = indices
	return out


static func _dressed(own: Mesh, colours: Dictionary, under_hat: Array) -> ArrayMesh:
	var source: Dictionary = _source(own)
	var arrays: Array = (source["arrays"] as Array).duplicate()
	var parts: PackedByteArray = source["parts"]
	var shown: PackedColorArray = (arrays[Mesh.ARRAY_COLOR] as PackedColorArray).duplicate()
	var material: BaseMaterial3D = own.surface_get_material(0) as BaseMaterial3D
	var hair_level: float = WHITE_HAIR_LEVEL if WHITE_HAIRED.any(func(name: String) -> bool: return own.resource_path.contains("/%s.glb" % name)) else HAIR_LEVEL
	var palette: Array[Color] = []
	var changed := PackedByteArray()
	changed.resize(PARTS.size())
	for i: int in PARTS.size():
		var part: String = "hair" if PARTS[i] == "brow" else PARTS[i]
		changed[i] = 1 if colours.has(part) and i > 0 else 0
		var level: float = hair_level if PARTS[i] == "hair" else LEVEL
		var c: Color = (colours.get(part, Color.WHITE) as Color).srgb_to_linear() * ((BROW if PARTS[i] == "brow" else 1.0) / level)
		c = Color(minf(c.r, 1.0), minf(c.g, 1.0), minf(c.b, 1.0))
		if material != null and material.vertex_color_is_srgb:
			c = c.linear_to_srgb()
		palette.append(Color(c, i / 255.0))
	var choosy: bool = source.has("runs")
	for i: int in shown.size():
		if changed[parts[i]] == 1:
			shown[i] = palette[parts[i]]
		elif choosy:
			shown[i].a8 = parts[i]  # The shader reads the part alone.
	var lods: Dictionary = source["lods"]
	if choosy:
		var wears: Array = colours.get(WEARS, [])
		arrays[Mesh.ARRAY_INDEX] = _worn_of(arrays[Mesh.ARRAY_INDEX], source["runs"], wears)
		lods = {}
		for far: float in source["lods"]:
			var kept: PackedInt32Array = _worn_of(source["lods"][far], source["lod_runs"][far], wears)
			if not kept.is_empty():
				lods[far] = kept
	arrays[Mesh.ARRAY_COLOR] = shown
	var shapes: Array = source["blend"]
	if not under_hat.is_empty():
		arrays[Mesh.ARRAY_VERTEX] = _pressed(arrays[Mesh.ARRAY_VERTEX], parts, under_hat[0], under_hat[1])
		if (own as ArrayMesh).blend_shape_mode == Mesh.BLEND_SHAPE_MODE_NORMALIZED:
			# Each shape holds every point's own place, the hair's too: a blink would let it spring back.
			shapes = shapes.map(func(shape: Array) -> Array:
				var held: Array = shape.duplicate()
				held[Mesh.ARRAY_VERTEX] = _pressed(shape[Mesh.ARRAY_VERTEX], parts, under_hat[0], under_hat[1])
				return held)
	var out := ArrayMesh.new()
	out.resource_name = own.resource_name
	for i: int in own.get_blend_shape_count():
		out.add_blend_shape(own.get_blend_shape_name(i))
	out.blend_shape_mode = (own as ArrayMesh).blend_shape_mode
	out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, shapes, lods,
			own.surface_get_format(0) & Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES)
	out.surface_set_material(0, material)
	return out


## The points with the hair (and a band or a bow in it) on top of the head pressed down to where a hat holds it.
static func _pressed(points: PackedVector3Array, parts: PackedByteArray, middle: Vector3, size: float) -> PackedVector3Array:
	var out: PackedVector3Array = points.duplicate()
	var hair: int = PARTS.find("hair")
	var trim: int = PARTS.find("trim")
	var extra: int = PARTS.find("extra")
	var hold: Vector3 = (SKULL + Vector3.ONE * HAT_OVER) * size
	for i: int in out.size():
		if parts[i] != hair and parts[i] != trim and parts[i] != extra:
			continue
		var off: Vector3 = out[i] - middle
		var share: float = smoothstep(HAT_RIM * size, (HAT_RIM + HAT_EASE) * size, off.y)
		var far: float = (off / hold).length()
		if share > 0.0 and far > 1.0:
			out[i] = middle + off * lerpf(1.0, 1.0 / far, share)
	return out
