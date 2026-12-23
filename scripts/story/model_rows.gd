class_name ModelRows
extends Node3D
## Draws many copies of models from their own GLB files (the world kit's own props and trees,
## PlaceArea; docs/world-kit.md): every copy of one model with one tint in a single MultiMesh per
## mesh of the model, so forty barrels cost one draw call (each mesh of a model made of several
## costs one). A model's meshes keep where they sit in its scene. `toon` draws them in the style's
## toon shading (LookToon, as the shared props), else with the GLB's own materials (as the shared
## trees, which sway in their own wind shader). A tint multiplies the colour of each material it can
## (the toon shading's and a StandardMaterial3D's; a material of another kind keeps its own colour).
## Materials named "Glow" (DayCycle.GLOW_NAME: lit windows, lamp glass) keep their own look and
## glow as the buildings' do: DayCycle lights them with set_glow as the day goes (watch_place).
## What blocks the tamer is not here: PlaceArea gives each blocking copy its own box or trunk.
## Set `copies` (and `toon`, `shadows`, `cuts`, `shadowless`) before it enters the tree.

## From how many triangles (all its copies together) a model's rows part at the `cuts`.
const SPLIT_FROM: int = 1000

## [model path, Transform3D (in this node's space), tint (Color.WHITE for none)].
var copies: Array[Array] = []
var toon: bool = true
var shadows: bool = true
## The models whose copies cast no shadow (a place's "no_shadow"): a tuft or a leaf on the ground has none worth
## the two draw calls a view pays for it.
var shadowless: Array = []
## Lines across this node (z values) no row reaches over: the copies on each side of one get rows of their own. A
## MultiMesh is drawn whole when any copy is in view, so a view of the town would draw the wild area's copies too
## (PlaceArea: a place's "cuts"). Each side in view costs its own draw calls, so a model whose copies come to
## fewer than SPLIT_FROM triangles together keeps its one row.
var cuts: Array[float] = []
## The "Glow" materials of this node's rows (set_glow lights them), and its light shafts ("Beam":
## DayCycle.make_beam; set_beams lights them).
var _glows: Array[BaseMaterial3D] = []
var _beams: Array[BaseMaterial3D] = []

## The meshes of each model file, as [mesh, its place in the model], loaded once per run.
static var _parts: Dictionary[String, Array] = {}
## The tinted (and toon) copies of each mesh: "path|part|tint|toon" -> Mesh.
static var _looks: Dictionary[String, Mesh] = {}
## The triangles of each model file (triangles_of).
static var _triangles: Dictionary[String, int] = {}


func _ready() -> void:
	var groups: Dictionary[String, Array] = {}
	var order: Array[String] = []
	var parted: Array[String] = _parted_models()
	for copy: Array in copies:
		var key: String = "%s|%s" % [copy[0], (copy[2] as Color).to_html()]
		if parted.has(str(copy[0])):
			key += "|%d" % stretch_of((copy[1] as Transform3D).origin.z)
		if not groups.has(key):
			groups[key] = []
			order.append(key)
		groups[key].append(copy)
	for key: String in order:
		_add_rows(groups[key])
	for row: Node in get_children():
		var mesh: Mesh = (row as MultiMeshInstance3D).multimesh.mesh
		for material: BaseMaterial3D in DayCycle.glow_materials_of(mesh):
			if not _glows.has(material):
				_glows.append(material)
		for material: BaseMaterial3D in DayCycle.beam_materials_of(mesh):
			if not _beams.has(material):
				_beams.append(material)


## Lights the rows' "Glow" materials `strength` bright (their emission energy; DayCycle calls this
## as the day goes, as it lights the buildings' windows).
func set_glow(strength: float) -> void:
	for material: BaseMaterial3D in _glows:
		material.emission_energy_multiplier = strength


## Lights the rows' light shafts `strength` strong (DayCycle: 0 by day, more at night).
func set_beams(strength: float) -> void:
	for material: BaseMaterial3D in _beams:
		DayCycle.set_beam(material, strength)


## The rows' light shafts (tests read them).
func beam_materials() -> Array[BaseMaterial3D]:
	return _beams


## The rows' "Glow" materials (tests read them).
func glow_materials() -> Array[BaseMaterial3D]:
	return _glows


## Which stretch between the `cuts` a copy standing at `z` is in (how many cuts lie north of it).
func stretch_of(z: float) -> int:
	return cuts.filter(func(cut: float) -> bool: return z > cut).size()


## The models whose rows part at the `cuts` (SPLIT_FROM).
func _parted_models() -> Array[String]:
	var out: Array[String] = []
	if cuts.is_empty():
		return out
	var weights: Dictionary[String, int] = {}
	for copy: Array in copies:
		var path: String = str(copy[0])
		weights[path] = weights.get(path, 0) + triangles_of(path)
	for path: String in weights:
		if weights[path] >= SPLIT_FROM:
			out.append(path)
	return out


## How many triangles model `path` draws (its meshes' surfaces), worked out once per run.
static func triangles_of(path: String) -> int:
	if _triangles.has(path):
		return _triangles[path]
	var count: int = 0
	for part: Array in parts_of(path):
		var mesh := part[0] as ArrayMesh
		if mesh == null:
			continue
		# Lengths only (no copy of the arrays), so building a place or its first fight does not stall.
		for i: int in mesh.get_surface_count():
			var indices: int = mesh.surface_get_array_index_len(i)
			@warning_ignore("integer_division")
			count += (indices if indices > 0 else mesh.surface_get_array_len(i)) / 3
	_triangles[path] = count
	return count


## How many rows (MultiMeshes) this node draws.
func row_count() -> int:
	return get_child_count()


func _add_rows(group: Array) -> void:
	var path: String = group[0][0]
	var tint: Color = group[0][2]
	var parts: Array = parts_of(path)
	for p: int in parts.size():
		var place: Transform3D = parts[p][1]
		var multi := MultiMesh.new()
		multi.transform_format = MultiMesh.TRANSFORM_3D
		multi.mesh = _look(path, p, parts[p][0], tint)
		multi.instance_count = group.size()
		for i: int in group.size():
			multi.set_instance_transform(i, (group[i][1] as Transform3D) * place)
		var row := MultiMeshInstance3D.new()
		row.name = "%s%d" % [path.get_file().get_basename().to_pascal_case().replace("-", ""), get_child_count()]
		row.multimesh = multi
		if not shadows or shadowless.has(path):
			row.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(row)


## The meshes inside model `path`, each with its place in the model's scene: [[Mesh, Transform3D]].
## [] (and a warning) for a file that is missing or holds no mesh.
static func parts_of(path: String) -> Array:
	if _parts.has(path):
		return _parts[path]
	var found: Array = []
	var packed: PackedScene = load(path) as PackedScene if ResourceLoader.exists(path) else null
	if packed == null:
		push_warning("ModelRows: no model at %s; its copies are left out" % path)
		_parts[path] = found
		return found
	var scene: Node3D = packed.instantiate() as Node3D
	for node: Node in scene.find_children("*", "MeshInstance3D", true, false):
		var mesh_node := node as MeshInstance3D
		if mesh_node.mesh == null:
			continue
		var place: Transform3D = Transform3D.IDENTITY
		var at: Node = mesh_node
		while at != scene and at is Node3D:
			place = (at as Node3D).transform * place
			at = at.get_parent()
		found.append([mesh_node.mesh, place])
	scene.free()
	if found.is_empty():
		push_warning("ModelRows: %s holds no mesh; its copies are left out" % path)
	_parts[path] = found
	return found


## Mesh `mesh` (part `part` of `path`) in this node's look: toon or its own, tinted.
func _look(path: String, part: int, mesh: Mesh, tint: Color) -> Mesh:
	if not toon and tint == Color.WHITE:
		return mesh
	var key: String = "%s|%d|%s|%s" % [path, part, tint.to_html(), toon]
	if _looks.has(key):
		return _looks[key]
	var look: Mesh = mesh.duplicate() as Mesh
	for s: int in look.get_surface_count():
		look.surface_set_material(s, _material(look.surface_get_material(s), tint))
	_looks[key] = look
	return look


## The toon look: "Glow" and "Beam" materials keep their own (tinted), so they can glow (set_glow,
## set_beams); see-through materials (glass, alpha-cut leaf cards) keep their own (tinted), as in
## LookToon.apply. Two-sided solid ones are toon-lit (one-sided), as the shared prop rows draw the
## game's props, whose models are all two-sided.
func _material(old: Material, tint: Color) -> Material:
	if DayCycle.is_glow(old) or DayCycle.is_beam(old):
		if tint == Color.WHITE:
			return old
		# Made a light shaft first: made one after, its colour would go back to white and lose the tint.
		if DayCycle.is_beam(old):
			DayCycle.make_beam(old as BaseMaterial3D)
		var lit: BaseMaterial3D = old.duplicate() as BaseMaterial3D
		lit.albedo_color = lit.albedo_color * tint
		# Its glow colour is worked out again with the tint (DayCycle.glow_materials_of).
		lit.remove_meta(DayCycle.GLOW_COLOURED)
		return lit
	var plain_toon: bool = old is BaseMaterial3D \
			and (old as BaseMaterial3D).transparency == BaseMaterial3D.TRANSPARENCY_DISABLED
	if plain_toon and toon:
		var made: ShaderMaterial = LookToon.toon_of(old as BaseMaterial3D)
		var colour: Color = made.get_shader_parameter(&"albedo_colour")
		made.set_shader_parameter(&"albedo_colour", colour * tint)
		return made
	if old is BaseMaterial3D and tint != Color.WHITE:
		var tinted: BaseMaterial3D = old.duplicate() as BaseMaterial3D
		tinted.albedo_color = tinted.albedo_color * tint
		return tinted
	if old is ShaderMaterial and toon and tint != Color.WHITE:
		var shaded: ShaderMaterial = old.duplicate() as ShaderMaterial
		var colour: Variant = shaded.get_shader_parameter(&"albedo_colour")
		if colour is Color:
			shaded.set_shader_parameter(&"albedo_colour", (colour as Color) * tint)
		return shaded
	return old
