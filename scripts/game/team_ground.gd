class_name TeamGround
extends RefCounted
## The shadow a titan stands on, worked out from its own shape: dark and tight where a foot (or a belly) touches the
## ground, wide and soft under the rest of it. One flat picture on the ground that turns with it; costs no light.

const CELLS: int = 48
## So many of a model's points are looked at.
const POINTS: int = 5000
## Points this near the ground touch it (a share of the titan's height).
const TOUCH: float = 0.045
const TIGHT: float = 0.70
const WIDE: float = 0.56

## The pictures made so far, by TeamStudio.key_of.
static var _made: Dictionary[String, ImageTexture] = {}


## The shadow for `figure`, whose space is `box` (its own frame), in `colour` (its ground, darker).
static func make(key: String, figure: Node3D, box: AABB, colour: Color) -> MeshInstance3D:
	var half: float = maxf(maxf(absf(box.position.x), absf(box.end.x)), maxf(absf(box.position.z), absf(box.end.z))) * 1.3
	if not _made.has(key):
		_made[key] = ImageTexture.create_from_image(_paint(figure, box, half, colour))
	var look := StandardMaterial3D.new()
	look.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	look.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	look.albedo_texture = _made[key]
	look.texture_repeat = false
	var flat := PlaneMesh.new()
	flat.size = Vector2.ONE * half * 2.0
	var shadow := MeshInstance3D.new()
	shadow.name = "Shadow"
	shadow.mesh = flat
	shadow.set_meta(&"wide", half * 2.0)
	shadow.material_override = look
	shadow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	shadow.position.y = 0.002 * box.size.y
	return shadow


## `half`: how far the picture reaches each way.
static func _paint(figure: Node3D, box: AABB, half: float, colour: Color) -> Image:
	var near := PackedFloat32Array()
	near.resize(CELLS * CELLS)
	var over: PackedFloat32Array = near.duplicate()
	var meshes: Array[Node] = figure.find_children("*", "MeshInstance3D", true, false)
	var total: int = 0
	var all: Array[Array] = []
	for found: Node in meshes:
		var mesh := found as MeshInstance3D
		if mesh.mesh == null:
			continue
		for s: int in mesh.mesh.get_surface_count():
			var points: PackedVector3Array = mesh.mesh.surface_get_arrays(s)[Mesh.ARRAY_VERTEX]
			all.append([TeamStudio.up_to(figure, mesh), points])
			total += points.size()
	var step: int = maxi(1, ceili(float(total) / POINTS))
	for one: Array in all:
		var way: Transform3D = one[0]
		var points: PackedVector3Array = one[1]
		for i: int in range(0, points.size(), step):
			var p: Vector3 = way * points[i]
			var cell: int = clampi(floori((p.z / half * 0.5 + 0.5) * CELLS), 0, CELLS - 1) * CELLS + clampi(floori((p.x / half * 0.5 + 0.5) * CELLS), 0, CELLS - 1)
			# One that floats has its shadow as well: from its own underside.
			var up: float = (p.y - maxf(0.0, box.position.y)) / maxf(box.size.y, 0.001)
			if up < TOUCH:
				near[cell] = 1.0
			over[cell] = maxf(over[cell], clampf(1.1 - up, 0.45, 1.0))
	near = _soft(near, 1, 2)
	over = _soft(over, 4, 3)
	var paint := Image.create_empty(CELLS, CELLS, false, Image.FORMAT_RGBA8)
	for i: int in CELLS * CELLS:
		var dark: float = 1.0 - (1.0 - TIGHT * minf(1.0, near[i] * 1.5)) * (1.0 - WIDE * over[i])
		paint.set_pixel(i % CELLS, i / CELLS, Color(colour, dark))
	paint.generate_mipmaps()
	return paint


## Blurs the cells: `times` passes over `reach` cells each way (a running sum, so the reach costs nothing).
static func _soft(cells: PackedFloat32Array, reach: int, times: int) -> PackedFloat32Array:
	var share: float = 1.0 / float(reach * 2 + 1)
	for pass_: int in times * 2:
		var next := PackedFloat32Array()
		next.resize(cells.size())
		var step: int = 1 if pass_ % 2 == 0 else CELLS
		for line: int in CELLS:
			var start: int = line * (CELLS if step == 1 else 1)
			var sum: float = 0.0
			for k: int in reach:
				sum += cells[start + k * step]
			for k: int in CELLS:
				if k + reach < CELLS:
					sum += cells[start + (k + reach) * step]
				if k - reach - 1 >= 0:
					sum -= cells[start + (k - reach - 1) * step]
				next[start + k * step] = maxf(sum, 0.0) * share
		cells = next
	return cells
