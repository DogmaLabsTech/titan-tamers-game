extends GameTest
## Street props wear the towns' painted sheet (scripts/story/trim_dress.gd, laid on when Godot imports them): every corner of a
## prop lies inside one band of the sheet, never across two; a tall brick wall keeps its courses level and unstretched; what
## stays plain sits on the sheet's white corner; and dressing a prop costs few more triangles than its plain model has.

const DRESS: GDScript = preload("res://scripts/story/trim_dress.gd")
const DRESSED: Array[String] = [
	"res://assets/story/props/sign.glb", "res://assets/story/props/well.glb", "res://assets/story/props/stall-flowers.glb",
	"res://assets/story/star-gate/star-gate.glb", "res://assets/story/wild/cliff.glb",
	"res://assets/story/places/galecrest/models/wall-pier.glb", "res://assets/story/places/galecrest/models/rail-yard.glb",
	"res://assets/story/places/cinder-hollow/props/barrels.glb", "res://assets/story/places/hearth/caboose.glb",
]
const PLAIN_MODEL: String = "res://assets/story/wild/rock-small.glb"


func run() -> void:
	faces_keep_to_one_band()
	bricks_lie_level()
	plain_props_stay_plain()
	cutting_stays_cheap()


func _surfaces(path: String) -> Array[Array]:
	var out: Array[Array] = []
	var scene: Node = (load(path) as PackedScene).instantiate()
	for found: Node in scene.find_children("*", "MeshInstance3D", true, false):
		var mesh: Mesh = (found as MeshInstance3D).mesh
		for s: int in mesh.get_surface_count():
			var material: BaseMaterial3D = mesh.surface_get_material(s) as BaseMaterial3D
			if material != null and material.albedo_texture != null and material.albedo_texture.resource_path == DRESS.SHEET:
				out.append(mesh.surface_get_arrays(s))
	scene.free()
	return out


func _band_of(row: float) -> String:
	for band: String in DRESS.BANDS:
		var rows: Vector2 = DRESS.BANDS[band]
		if row >= rows.x and row <= rows.x + rows.y:
			return band
	return ""


func faces_keep_to_one_band() -> void:
	for path: String in DRESSED:
		var surfaces: Array[Array] = _surfaces(path)
		check(not surfaces.is_empty(), "%s wears the sheet" % path.get_file())
		var astray: int = 0
		for arrays: Array in surfaces:
			var uvs: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
			var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
			for f: int in index.size() / 3:
				var middle: float = (uvs[index[f * 3]].y + uvs[index[f * 3 + 1]].y + uvs[index[f * 3 + 2]].y) / 3.0
				var rows: Vector2 = DRESS.BANDS.get(_band_of(middle * DRESS.SIDE), Vector2(-9.0, 0.0))
				for k: int in 3:
					var row: float = uvs[index[f * 3 + k]].y * DRESS.SIDE
					if row < rows.x - 1.0 or row > rows.x + rows.y + 1.0:
						astray += 1
		check(astray == 0, "%s: every face lies in one band (%d corners astray)" % [path.get_file(), astray])


## On the pillar's brick faces the sheet's rows follow the height, a texel for a texel.
func bricks_lie_level() -> void:
	var seen: int = 0
	var bent: int = 0
	var rows: Vector2 = DRESS.BANDS["brick"]
	for arrays: Array in _surfaces("res://assets/story/places/galecrest/models/wall-pier.glb"):
		var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var uvs: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
		var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
		for f: int in index.size() / 3:
			var a: int = index[f * 3]
			var facing: Vector3 = (points[index[f * 3 + 1]] - points[a]).cross(points[index[f * 3 + 2]] - points[a]).normalized()
			var middle: float = (uvs[a].y + uvs[index[f * 3 + 1]].y + uvs[index[f * 3 + 2]].y) / 3.0 * DRESS.SIDE
			if absf(facing.y) > 0.2 or middle < rows.x or middle > rows.x + rows.y:
				continue
			seen += 1
			for k: int in [1, 2]:
				var b: int = index[f * 3 + k]
				var up: float = (points[b].y - points[a].y) * DRESS.TEXEL
				var down: float = (uvs[a].y - uvs[b].y) * DRESS.SIDE
				if absf(up - down) > maxf(absf(up) * 0.05, 1.0):
					bent += 1
	check(seen >= 8, "the pillar has brick faces (%d)" % seen)
	check(bent == 0, "its courses lie level and unstretched (%d corners off)" % bent)


func plain_props_stay_plain() -> void:
	var scene: Node = (load(PLAIN_MODEL) as PackedScene).instantiate()
	var off: int = 0
	for found: Node in scene.find_children("*", "MeshInstance3D", true, false):
		for uv: Vector2 in (found as MeshInstance3D).mesh.surface_get_arrays(0)[Mesh.ARRAY_TEX_UV]:
			off += 0 if uv.is_zero_approx() else 1
	scene.free()
	check(off == 0, "a plain rock keeps to the sheet's white corner (%d corners off it)" % off)


## A plain wall 6 m wide, 3 m tall and 0.2 m deep is cut where the bricks' band ends (every 0.96 m: four strips, 14 faces a side) and no more.
func cutting_stays_cheap() -> void:
	var wall := BoxMesh.new()
	wall.size = Vector3(6.0, 3.0, 0.2)
	var arrays: Array = wall.surface_get_arrays(0)
	var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	for i: int in points.size():
		points[i].y += 1.5
	arrays[Mesh.ARRAY_VERTEX] = points
	var colours := PackedColorArray()
	colours.resize(points.size())
	colours.fill(Color(0.6, 0.2, 0.16))
	arrays[Mesh.ARRAY_COLOR] = colours
	arrays[Mesh.ARRAY_TANGENT] = null
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var look := StandardMaterial3D.new()
	look.resource_name = "Palette"
	mesh.surface_set_material(0, look)
	var out: Mesh = DRESS.dressed(mesh, "Palette", false)
	var faces: int = (out.surface_get_arrays(0)[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
	check(faces > 12 and faces <= 72, "a tall wall of 12 faces becomes %d" % faces)
