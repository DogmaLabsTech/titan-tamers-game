@tool
extends RefCounted
## Dresses a prop at import in the towns' painted sheet (assets/story/paint/props.png, build_prop_paint.py): finds the parts its
## vertex-coloured mesh was joined from, reads from each part's colour what it is made of, and lays its faces on that band of the
## sheet, wood and metal along the part's length. The sheet multiplies the vertex colours, so a prop keeps its colours and gains
## boards, grain, worn paint and stone, with no more draw calls. The lowest parts darken softly towards the ground, so a prop
## stands on it rather than floating. Loaded by piece_import.gd (no class_name: import scripts read no game class).

const SHEET: String = "res://assets/story/paint/props.png"
const SIDE: float = 1024.0
## Each band's first row and height (px, build_prop_paint.py BANDS: keep the two the same).
const BANDS: Dictionary[String, Vector2] = {
	"paint": Vector2(16, 80), "metal": Vector2(96, 64), "board": Vector2(160, 128), "grain": Vector2(288, 128), "stone": Vector2(416, 128),
	"block": Vector2(544, 128), "brick": Vector2(672, 144), "cloth": Vector2(816, 40), "leaf": Vector2(856, 64), "shingle": Vector2(920, 64),
	"rib": Vector2(984, 24),
}
## The bands that may be squeezed to any width.
const QUIET: Array[String] = ["paint", "metal", "cloth", "leaf"]
## The bands whose courses lie level and run on up the wall.
const LEVEL: Array[String] = ["block", "brick", "shingle", "rib"]
## Pixels of the sheet to a metre, and how far from a band's edges a part keeps (px: the smaller pictures of it blur them).
const TEXEL: float = 150.0
const INSET: float = 5.0
## The side of a pole its light starts from.
const LIT_SIDE: Vector3 = Vector3(-0.77, 0.0, 0.64)
## A face that would be cut into more pieces than this stays whole.
const MOST_CUTS: int = 24
## Corners nearer than this are one (m), and faces whose colours differ by more are two parts.
const JOIN: float = 0.0005
const SAME: float = 0.1
## The ground's shade: how dark at the foot, and up to what height (m).
const FOOT: float = 0.77
const FOOT_TO: float = 0.45

## Whose props wear the sheet: every model under these folders...
const FOLDERS: Array[String] = ["res://assets/story/props/", "res://assets/story/wild/", "res://assets/story/star-gate/", "res://assets/story/places/hearth/",
	"res://assets/story/places/cinder-hollow/props/", "res://assets/story/places/cinder-hollow/landmarks/", "res://assets/story/places/cinder-hollow/scenes/",
	"res://assets/story/places/cinder-hollow/signs/", "res://assets/story/places/galecrest/models/", "res://assets/story/places/starfall-summit/",
	"res://assets/story/town-gate.glb"]
## ...but the ground, water, clouds, light and far hills, what is worn, and the houses the tamer walks into.
const PLAIN: Array[String] = ["trail", "town-ground", "wild-ground", "garden-loop", "meadow-*", "cloud-*", "fog-*", "star-sparks", "hill-*", "ridge*", "*-lights",
	"flood-beams", "town-shadows", "treeline", "undergrowth", "rock-big", "rock-small", "flowers*", "reeds", "bank-stones", "hat-*", "beanie", "felt-hat", "hood", "climb-helmet",
	"bobble-hat", "*-outside", "porch-house", "depot-store", "mountain-clinic", "greenhouse", "gap-shop", "cloud-inn", "ranger-post", "star-dome", "bird*", "butterfly", "deer-*", "duck*"]
## What hangs or rolls: no ground's shade at its lowest points.
## Trains, cars, carts and steel frames: painted metal whatever their colour (a green one is no hedge, a brown one no crate).
const VEHICLES: Array[String] = ["rail-yard", "train", "engine", "popcorn-cart", "grandstand", "windpump", "weather-mast"]
## Rock as it grew: no courses.
const GROWN: Array[String] = ["cave-knoll", "outcrop-*", "limestone-shelf", "rock-*", "ledge-*", "cairn", "gap-cairn", "star-gate", "cliff"]
const HANGS: Array[String] = ["rope*", "kite", "string-*", "*banner*", "bunting-*", "quilt-*", "cloud-deer", "gale-sign"]


## True for a model file that is dressed.
static func wears(file: String) -> bool:
	return FOLDERS.any(func(folder: String) -> bool: return file.begins_with(folder)) and not _among(file, PLAIN)


## True for a model of painted metal.
static func rolls(file: String) -> bool:
	return _among(file, VEHICLES)


## True for rock as it grew.
static func grew(file: String) -> bool:
	return _among(file, GROWN)


## True for a model that stands on the ground.
static func stands(file: String) -> bool:
	return not _among(file, HANGS)


## `mesh` with every corner on the sheet's white one: it keeps its plain colours in the props' shared material.
static func bare(mesh: Mesh) -> Mesh:
	var out := ArrayMesh.new()
	for s: int in mesh.get_surface_count():
		var arrays: Array = mesh.surface_get_arrays(s)
		var none := PackedVector2Array()
		none.resize((arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size())
		arrays[Mesh.ARRAY_TEX_UV] = none
		out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		out.surface_set_material(s, mesh.surface_get_material(s))
	return out


static func _among(file: String, names: Array[String]) -> bool:
	var own: String = file.get_file().get_basename()
	return names.any(func(name: String) -> bool: return own.match(name))


## `mesh` with its surfaces of material `palette` dressed (the material gets the sheet). `standing` props get the ground's
## shade; `linear` is for colours kept in linear light (the shared props: PropRows reads them so), `painted` for trains and cars,
## `grown` for natural rock.
static func dressed(mesh: Mesh, palette: String, standing: bool, linear: bool = false, painted: bool = false, grown: bool = false) -> Mesh:
	# The far copies are made from the plain model and dressed like it: the sheet's seams would keep them from getting simpler.
	var plain := ImporterMesh.new()
	var any: bool = false
	for s: int in mesh.get_surface_count():
		plain.add_surface(Mesh.PRIMITIVE_TRIANGLES, mesh.surface_get_arrays(s), [], {}, mesh.surface_get_material(s),
				mesh.surface_get_name(s) if mesh is ArrayMesh else "")
	plain.generate_lods(60.0, 60.0, [])
	var made := ImporterMesh.new()
	for s: int in plain.get_surface_count():
		var arrays: Array = plain.get_surface_arrays(s)
		var material: BaseMaterial3D = plain.get_surface_material(s) as BaseMaterial3D
		var far: Dictionary = {}
		for lod: int in plain.get_surface_lod_count(s):
			far[plain.get_surface_lod_size(s, lod)] = plain.get_surface_lod_indices(s, lod)
		if material != null and arrays[Mesh.ARRAY_COLOR] != null and material.resource_name.begins_with(palette) and arrays[Mesh.ARRAY_BONES] == null:
			any = true
			var dresser := _Dresser.new(arrays, standing, linear, painted, grown)
			var near: PackedInt32Array = dresser.laid(dresser.index)
			for size: float in far:
				far[size] = dresser.laid(far[size], true)
			arrays = dresser.arrays(near)
			material.albedo_texture = load(SHEET) as Texture2D
			if material.albedo_texture == null:
				push_error("trim_dress: %s is missing (build_prop_paint.py paints it)" % SHEET)
		made.add_surface(Mesh.PRIMITIVE_TRIANGLES, arrays, [], far, plain.get_surface_material(s), plain.get_surface_name(s))
	if not any:
		return mesh
	var out: ArrayMesh = made.get_mesh()
	out.resource_name = mesh.resource_name
	return out


## Lays one surface's faces on the sheet, and keeps the corners that makes.
class _Dresser:
	var index: PackedInt32Array
	var _points: PackedVector3Array
	var _normals: PackedVector3Array
	var _colours := PackedColorArray()
	var _part_of: PackedInt32Array
	var _parts: Dictionary[int, _Part] = {}
	var _seen: Dictionary[Vector3i, int] = {}
	var _out_points := PackedVector3Array()
	var _out_normals := PackedVector3Array()
	var _out_colours := PackedColorArray()
	var _out_uvs := PackedVector2Array()

	func _init(arrays: Array, standing: bool, linear: bool, painted: bool, grown: bool) -> void:
		_points = arrays[Mesh.ARRAY_VERTEX]
		_normals = arrays[Mesh.ARRAY_NORMAL]
		var colours: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
		index = arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX] != null else PackedInt32Array(range(_points.size()))
		_part_of = _Join.parts(_points, colours, index)
		var faces: Dictionary[int, PackedInt32Array] = {}
		for f: int in index.size() / 3:
			var part: int = _part_of[index[f * 3]]
			if not faces.has(part):
				faces[part] = PackedInt32Array()
			faces[part].append(f)
		for part: int in faces:
			_parts[part] = _Part.new(_points, colours, index, faces[part], _parts.size() + 1, linear, painted, grown)
		# The ground's shade reaches FOOT_TO up, or over the lower half of a low prop.
		var height: float = 0.0
		for p: Vector3 in _points:
			height = maxf(height, p.y)
		var shade_to: float = maxf(minf(FOOT_TO, height * 0.55), 0.01)
		var foot: float = lerpf(1.0, FOOT, clampf(height / 0.7, 0.0, 1.0)) if standing else 1.0
		if linear:
			foot = pow(foot, 2.2)
		for i: int in _points.size():
			var shade: float = lerpf(foot, 1.0, smoothstep(0.0, shade_to, _points[i].y))
			var colour: Color = colours[i]
			_colours.append(Color(colour.r * shade, colour.g * shade, colour.b * lerpf(1.0, shade, 0.85), colour.a))

	## The faces `corners` (three to a face, as numbers in the model's own arrays), laid on the sheet: their new numbers.
	## In a `far` copy only courses are worth cutting for.
	func laid(corners: PackedInt32Array, far: bool = false) -> PackedInt32Array:
		var out := PackedInt32Array()
		for f: int in corners.size() / 3:
			var face: Array[_Corner] = []
			for k: int in 3:
				var i: int = corners[f * 3 + k]
				face.append(_Corner.new(_points[i], _normals[i], _colours[i], i))
			var part: _Part = _parts[_part_of[corners[f * 3]]]
			part.lay(face, (face[1].point - face[0].point).cross(face[2].point - face[0].point).normalized(), far)
			# A face wider than its band is cut where the sheet folds back, or the sheet would stretch between its corners.
			for piece: Array in ([face] if far and not part.level else part.cut(face)):
				var cell: int = part.cell_of(piece)
				var made := PackedInt32Array()
				for corner: _Corner in piece:
					made.append(_number(corner, part.uv(corner, cell)))
				for k: int in range(1, made.size() - 1):
					out.append_array([made[0], made[k], made[k + 1]])
		return out

	## The number of `corner` with its place `uv` on the sheet, one for all the faces that share both.
	func _number(corner: _Corner, uv: Vector2) -> int:
		var key := Vector3i(corner.from, roundi(uv.x * 8192.0), roundi(uv.y * 8192.0))
		if corner.from >= 0:
			if _seen.has(key):
				return _seen[key]
			_seen[key] = _out_points.size()
		_out_points.append(corner.point)
		_out_normals.append(corner.normal)
		_out_colours.append(corner.colour)
		_out_uvs.append(uv)
		return _out_points.size() - 1

	## The surface's arrays, with the faces `near`.
	func arrays(near: PackedInt32Array) -> Array:
		var out: Array = []
		out.resize(Mesh.ARRAY_MAX)
		out[Mesh.ARRAY_VERTEX] = _out_points
		out[Mesh.ARRAY_NORMAL] = _out_normals
		out[Mesh.ARRAY_COLOR] = _out_colours
		out[Mesh.ARRAY_TEX_UV] = _out_uvs
		out[Mesh.ARRAY_INDEX] = near
		return out


## Finds which corners of a model make one part.
class _Join:
	## Which part each corner belongs to: corners that touch, in about one colour, are one part.
	static func parts(points: PackedVector3Array, colours: PackedColorArray, index: PackedInt32Array) -> PackedInt32Array:
		var root: PackedInt32Array = PackedInt32Array(range(points.size()))
		var at: Dictionary[Vector3i, PackedInt32Array] = {}
		for i: int in points.size():
			var cell := Vector3i((points[i] / JOIN).round())
			if at.has(cell):
				for other: int in at[cell]:
					if _near(colours[i], colours[other]):
						_join(root, i, other)
						break
				at[cell].append(i)
			else:
				at[cell] = PackedInt32Array([i])
		for f: int in index.size() / 3:
			_join(root, index[f * 3], index[f * 3 + 1])
			_join(root, index[f * 3], index[f * 3 + 2])
		for i: int in points.size():
			root[i] = _root(root, i)
		return root

	static func _near(a: Color, b: Color) -> bool:
		return absf(a.r - b.r) + absf(a.g - b.g) + absf(a.b - b.b) < SAME

	static func _root(root: PackedInt32Array, i: int) -> int:
		while root[i] != i:
			root[i] = root[root[i]]
			i = root[i]
		return i

	static func _join(root: PackedInt32Array, a: int, b: int) -> void:
		var ra: int = _root(root, a)
		var rb: int = _root(root, b)
		if ra != rb:
			root[maxi(ra, rb)] = mini(ra, rb)


## A corner of a face: `from` its number in the model's own arrays (-1 where a face was cut), `at` where it lies along the
## part and across it, in pixels of the sheet.
class _Corner:
	var point: Vector3
	var normal: Vector3
	var colour: Color
	var from: int
	var at: Vector2

	func _init(p: Vector3, n: Vector3, c: Color, i: int, where: Vector2 = Vector2.ZERO) -> void:
		point = p
		normal = n
		colour = c
		from = i
		at = where

	## The corner `t` of the way to `other`.
	func towards(other: _Corner, t: float) -> _Corner:
		return _Corner.new(point.lerp(other.point, t), normal.lerp(other.normal, t).normalized(), colour.lerp(other.colour, t), -1, at.lerp(other.at, t))


## One part and how it lies on the sheet.
class _Part:
	# Its length, the two ways across it, its reach along the three, and its middle.
	var axis: Vector3
	var side: Vector3
	var third: Vector3
	var size: Vector3
	var middle: Vector3
	var quiet: bool
	var top: float
	var free: float
	var slide: Vector2
	var level: bool
	var ribbed: bool
	# How much a wall's courses are drawn out or in to fill it, and from which height (m).
	var course: float = 1.0
	var base: float = 0.0
	var staves: int = 0
	# A pole: its light runs down one side of it.
	var pole: bool
	var near_side: float = INF
	var far_side: float = -INF

	func _init(points: PackedVector3Array, colours: PackedColorArray, index: PackedInt32Array, faces: PackedInt32Array, number: int, linear: bool, painted: bool, grown: bool) -> void:
		var sum := Color(0, 0, 0)
		var edges: Array[Vector3] = []
		# How much of its surface there is, stands straight or lies flat, and slopes like a roof.
		var whole: float = 0.0
		var upright: float = 0.0
		var sloped: float = 0.0
		# The ways its sides face (tens of degrees).
		var turns: Dictionary[int, bool] = {}
		for f: int in faces:
			for k: int in 3:
				sum += colours[index[f * 3 + k]]
				edges.append(points[index[f * 3 + (k + 1) % 3]] - points[index[f * 3 + k]])
			var facing: Vector3 = edges[-3].cross(edges[-2])
			var area: float = facing.length()
			var up: float = absf(facing.y) / maxf(area, 1e-9)
			whole += area
			if up < 0.35 and area > 1e-7:
				turns[roundi(atan2(facing.z, facing.x) * 18.0 / PI)] = true
			upright += area if up < 0.12 or up > 0.95 else 0.0
			sloped += area if up > 0.4 and up < 0.94 else 0.0
		axis = _length_way(edges)
		# The part's reach along its length and across it.
		side = axis.cross(Vector3.UP if absf(axis.y) < 0.9 else Vector3.RIGHT).normalized()
		third = axis.cross(side)
		var least := Vector3(INF, INF, INF)
		var most := -least
		var least_up: float = INF
		var most_up: float = -INF
		for f: int in faces:
			for k: int in 3:
				var p: Vector3 = points[index[f * 3 + k]]
				least_up = minf(least_up, p.y)
				most_up = maxf(most_up, p.y)
				var round_at: float = p.dot(LIT_SIDE)
				near_side = minf(near_side, round_at)
				far_side = maxf(far_side, round_at)
				var q := Vector3(p.dot(axis), p.dot(side), p.dot(third))
				least = least.min(q)
				most = most.max(q)
		size = most - least
		var centre: Vector3 = (most + least) * 0.5
		middle = axis * centre.x + side * centre.y + third * centre.z
		var thick: float = maxf(size.y, size.z)
		var mean: Color = sum / (faces.size() * 3.0)
		var colour: Color = mean.linear_to_srgb() if linear else mean
		var band: String = band_of(colour, size.x, thick, minf(size.y, size.z) < 0.08)
		var tall: float = most_up - least_up
		if painted and (size.x > 4.0 and tall > 1.4):
			band = "rib"
		elif painted and band in ["leaf", "brick", "board", "grain", "stone"]:
			band = "paint"
		elif grown and band == "paint" and colour.h * 360.0 >= 65.0 and colour.h * 360.0 <= 135.0 and colour.s > 0.3 and colour.v < 0.75:
			# Mossy turf overhanging a natural cliff or rock ledge.
			band = "leaf"
		elif grown and band in ["board", "grain", "paint"] and colour.h * 360.0 >= 36.0 and colour.h * 360.0 <= 52.0 and colour.s >= 0.58 and colour.v >= 0.65:
			# Gold inlays and trim on stone monuments.
			band = "metal"
		elif band in ["board", "grain"] and colour.h * 360.0 > 34.0 and colour.v > 0.6 and size.x < 1.0 and minf(size.y, size.z) < 0.08:
			# A brass plate.
			band = "paint"
		elif sloped > whole * 0.7 and thick > 1.2 and size.x > 1.6 and colour.v < 0.66 and band in ["paint", "metal", "stone", "leaf"]:
			band = "shingle"
		elif band == "stone" and upright > whole * 0.8 and not grown:
			# Dressed stone; what is too small for courses of it is one smooth stone.
			band = "block" if tall > 0.5 and thick > 0.3 else "paint"
		elif band == "paint" and absf(axis.y) > 0.97 and thick < 0.32 and size.x > thick * 4.0 and colour.v < 0.8:
			band = "metal"
		# A barrel, a tub or a bucket is made of staves, one to each of its sides.
		if band == "grain" and turns.size() >= 6 and turns.size() <= 24 and thick > 0.25:
			band = "board"
			staves = turns.size()
		pole = band == "metal" and absf(axis.y) > 0.97 and thick < 0.4
		top = BANDS[band].x
		var room: float = BANDS[band].y
		if band == "board":
			# One board of the band's two.
			room *= 0.5
			top += room * (number % 2)
		level = band in LEVEL
		# As many whole heights of the band as come near the wall's own, so that few faces are cut and no course is.
		var heights: float = tall * TEXEL / BANDS[band].y
		if level and roundf(heights) >= 1.0 and absf(roundf(heights) / heights - 1.0) < 0.26:
			course = roundf(heights) / heights
			base = least_up
		quiet = band in QUIET or (grown and band == "stone")
		ribbed = band == "rib"
		var random := RandomNumberGenerator.new()
		random.seed = number * 7919
		slide = Vector2(random.randf(), random.randf())
		free = room
		if level:
			slide.y = 0.0
		else:
			top += INSET
			free -= INSET * 2.0

	## Lays `corners`, of a face that looks `facing`, along the part and across it.
	func lay(corners: Array[_Corner], facing: Vector3, far: bool) -> void:
		var along: Vector3 = axis
		if level and absf(facing.y) < 0.96:
			# Courses lie level, however tall the wall.
			along = Vector3.UP.cross(facing).normalized()
		elif absf(facing.dot(axis)) > 0.8:
			along = axis.cross(Vector3.UP if absf(axis.y) < 0.9 else Vector3.RIGHT).normalized()
		var across: Vector3 = facing.cross(along).normalized()
		# A part no wider than its band (or not twice as wide, or of a quiet stuff: it is squeezed), or one
		# seen `far` off, lies within it, uncut.
		var reach: float = absf(across.dot(axis)) * size.x + absf(across.dot(side)) * size.y + absf(across.dot(third)) * size.z
		var wide: float = minf(reach * TEXEL, free)
		var fits: bool = not level and (quiet or far or reach * TEXEL * 0.5 <= free)
		for corner: _Corner in corners:
			corner.at = Vector2(corner.point.dot(along) * TEXEL + slide.x * SIDE, corner.point.dot(across) * TEXEL + slide.y * free)
			if fits:
				corner.at.y = (corner.point - middle).dot(across) / maxf(reach, 0.001) * wide + free * 0.5 + (slide.y - 0.5) * (free - wide)
			if staves > 0 and absf(facing.y) < 0.5:
				var off: Vector3 = corner.point - middle
				var turned: float = wrapf(atan2(off.z, off.x) - atan2(facing.z, facing.x), -PI, PI)
				corner.at = Vector2(corner.point.y * TEXEL + slide.x * SIDE, free * clampf(turned * staves / TAU + 0.5, 0.0, 1.0))
			if level and absf(facing.y) < 0.2:
				corner.at.y = (corner.point.y - base) * TEXEL * course
			if ribbed:
				corner.at.y = free * 0.5
			elif pole:
				corner.at.y = free * (corner.point.dot(LIT_SIDE) - near_side) / maxf(far_side - near_side, 0.001)

	## The face `corners` cut into pieces that each lie within one height of the band.
	func cut(corners: Array[_Corner]) -> Array[Array]:
		var low: int = floori(minf(minf(corners[0].at.y, corners[1].at.y), corners[2].at.y) / free + 0.001)
		var high: int = ceili(maxf(maxf(corners[0].at.y, corners[1].at.y), corners[2].at.y) / free - 0.001)
		if high - low <= 1 or high - low > MOST_CUTS:
			return [corners]
		var pieces: Array[Array] = []
		for cell: int in range(low, high):
			var piece: Array = _side(_side(corners, cell * free, 1.0), (cell + 1) * free, -1.0)
			if piece.size() >= 3:
				pieces.append(piece)
		return pieces

	## The part of the outline `corners` above the line `at` (`way` 1) or below it (-1).
	static func _side(corners: Array, at: float, way: float) -> Array:
		var kept: Array = []
		for i: int in corners.size():
			var a: _Corner = corners[i]
			var b: _Corner = corners[(i + 1) % corners.size()]
			var da: float = (a.at.y - at) * way
			var db: float = (b.at.y - at) * way
			if da >= 0.0:
				kept.append(a)
			if (da > 0.0 and db < 0.0) or (da < 0.0 and db > 0.0):
				kept.append(a.towards(b, da / (da - db)))
		return kept

	## Which height of the band the piece `corners` lies in.
	func cell_of(corners: Array) -> int:
		var sum: float = 0.0
		for corner: _Corner in corners:
			sum += corner.at.y
		return floori(sum / corners.size() / free)

	## Where `corner` of a piece in the band's height `cell` lies on the sheet: bricks run on course by course, everything else
	## folds back at the band's edge.
	func uv(corner: _Corner, cell: int) -> Vector2:
		var rows: float = clampf(corner.at.y - cell * free, 0.0, free)
		if level or cell % 2 != 0:
			rows = free - rows
		return Vector2(corner.at.x / SIDE, (top + rows) / SIDE)

	## The way most of the part's long edges run.
	static func _length_way(edges: Array[Vector3]) -> Vector3:
		edges.sort_custom(func(a: Vector3, b: Vector3) -> bool: return a.length_squared() > b.length_squared())
		var best := Vector3.RIGHT
		var most: float = 0.0
		var some: int = mini(edges.size(), 40)
		for i: int in some:
			if edges[i].length_squared() < 1e-10:
				break
			var way: Vector3 = edges[i].normalized()
			var total: float = 0.0
			for j: int in some:
				if absf(edges[j].dot(way)) > edges[j].length() * 0.995:
					total += edges[j].length()
			if total > most * 1.001:
				most = total
				best = way
		return best

	## What a part of this colour is made of, as a band of the sheet: `long` and `thick` are its two longest sides (m), `thin` a
	## sheet no thicker than cloth.
	static func band_of(colour: Color, long: float, thick: float, thin: bool) -> String:
		var h: float = colour.h * 360.0
		if (h <= 16.0 or h >= 350.0) and colour.s >= 0.45 and colour.v <= 0.72 and thick >= 0.35 and long >= 0.7 and not thin:
			return "brick"
		if h >= 12.0 and h <= 48.0 and colour.s >= (0.24 if colour.v < 0.62 else 0.38) and colour.s <= 0.78 and colour.v >= 0.16 and colour.v <= 0.9:
			return "board" if thick <= 0.5 and long > thick * 2.0 else "grain"
		if colour.s < 0.24 and colour.v < 0.36:
			return "metal"
		var pastel: bool = colour.s >= 0.16 and colour.v >= 0.62 and (h < 8.0 or h > 70.0)
		if colour.s < 0.38 and colour.v <= 0.86 and not pastel:
			return "stone" if thick > 0.12 else "metal"
		if thin and thick > 0.25 and long < 6.0:
			return "cloth"
		if h >= 65.0 and h <= 135.0 and colour.s > 0.3 and colour.v < 0.72 and thick > 0.16 and long < thick * 2.5:
			return "leaf"
		return "paint"
