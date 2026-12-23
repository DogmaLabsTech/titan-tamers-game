class_name LookLod
extends RefCounted
## Level of detail for the field's props (docs/art-style.md, "Trees, rocks and flowers"): a kind of
## prop is drawn as a near copy (the full model, every flower) and a far copy (the cheap far tree,
## a share of the flowers), each cut into square patches (CELL) so a patch is culled whole: its near
## copy is not drawn at all past the band, its far copy not before it (visibility ranges). Inside the
## band the shaders blend the two copy by copy (assets/titans/look/look_lod.gdshaderinc for the
## trees, look_flowers.gdshader for the flowers), so nothing pops. The look test (LookProps) and
## Story Mode use it the same way.

## Patches are this wide (m): smaller means fewer copies drawn twice, more draw calls. Flowers are
## small and many: their patches are wider (fewer draw calls; a far flower costs 17 triangles).
const CELL: float = 8.0
const FLOWER_CELL: float = 16.0
## Trees: the near model gives way to the far one between these distances from the camera (m).
const TREE_FROM: float = 22.0
const TREE_TO: float = 28.0
## Flowers: past FLOWER_TO only the share FLOWER_KEEP of them is drawn; the rest shrink away
## between FLOWER_FROM and FLOWER_TO.
const FLOWER_FROM: float = 15.0
const FLOWER_TO: float = 22.0
## Trees' shadow-only rows (LookProps.trees with crown_shadows) draw up to this far from the camera
## (m, plus each patch's reach): Story Mode's farthest ground on screen is the top corners at 16:9
## with the camera pulled back for the bike, 39.2 m away (tests/story/test_town_pieces.gd), inside
## the sun's 42 m of shadow.
const SHADOW_TO: float = 40.0
## The shadow-only rows are grouped in patches this wide (m): their reach is loose anyway, and fewer
## rows are fewer draw calls in the shadow pass.
const SHADOW_CELL: float = 16.0
const FLOWER_KEEP: float = 0.35
## Which patch `size` wide a spot on the ground falls in.
static func cell_of(at: Vector3, size: float = CELL) -> Vector2i:
	return Vector2i(floori(at.x / size), floori(at.z / size))


## The indices of `spots` per patch `size` wide, in a fixed order (patches sorted), so a build is the
## same each time.
static func cells(spots: Array[Transform3D], size: float = CELL) -> Array[Array]:
	var by_cell: Dictionary[Vector2i, Array] = {}
	for i: int in spots.size():
		var key: Vector2i = cell_of(spots[i].origin, size)
		if not by_cell.has(key):
			by_cell[key] = []
		by_cell[key].append(i)
	var keys: Array[Vector2i] = by_cell.keys()
	keys.sort()
	var out: Array[Array] = []
	for key: Vector2i in keys:
		out.append(by_cell[key])
	return out


## How far the farthest copy of `mesh` at `spots` stands from the middle of the patch's box (m).
## Godot measures a visibility range from the camera to that middle; the shaders blend by each copy's
## own foot, so a patch's range is widened by this much.
static func reach(mesh: Mesh, spots: Array[Transform3D]) -> float:
	if spots.is_empty():
		return 0.0
	var middle: Vector3 = middle_of(mesh, spots)
	var out: float = 0.0
	for at: Transform3D in spots:
		out = maxf(out, at.origin.distance_to(middle))
	return out


## The middle of the box round every copy of `mesh` at `spots` (where Godot measures its range from).
static func middle_of(mesh: Mesh, spots: Array[Transform3D]) -> Vector3:
	var box: AABB = spots[0] * mesh.get_aabb()
	for at: Transform3D in spots:
		box = box.merge(at * mesh.get_aabb())
	return box.get_center()


## The visibility range of a patch's near copy and far copy for a band from `from` to `to`, whose
## copies stand up to `slack` m from the middle of its box: [near end, far begin]. The near copy shows
## until every copy is past the band, the far one as soon as any copy may be in it.
static func ranges(from: float, to: float, slack: float) -> Vector2:
	return Vector2(to + slack, maxf(from - slack, 0.0))


## A material that draws its prop as the near (`role` 1) or far (2) copy, blending between `from` and
## `to`: a copy of `material` with the level-of-detail settings (look_lod.gdshaderinc's uniforms).
static func role_material(material: ShaderMaterial, role: int, from: float, to: float) -> ShaderMaterial:
	var out: ShaderMaterial = material.duplicate() as ShaderMaterial
	out.set_shader_parameter(&"lod_role", role)
	out.set_shader_parameter(&"lod_from", from)
	out.set_shader_parameter(&"lod_to", to)
	return out
