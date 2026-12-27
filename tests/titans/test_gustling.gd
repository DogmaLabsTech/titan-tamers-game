extends "res://tests/titans/test_titan_skin.gd"
## Gustling's shape and skin, as its card has them (scripts/titans/blender/build_gustling.py): a cloud of round billows with real
## valleys between them from every side, four wind curls that grow broad out of the cloud and taper to a
## point, the kit's painted eyes, and a surface picture (the soft halo of a cloud).

const ID: String = "gustling"
## A valley in the outline: this deep (a share of the cloud's width), under the highest points within REACH steps on both
## sides. Measured on the card: 7 of them where no curl hides the outline, two over 0.09 (beside
## the tuft). The side and the quarters (45 degrees to its left and right) are not on the card: 5, so no side is a stone. (From
## behind the outline is the front's again, mirrored.)
const VALLEY: float = 0.015
const VALLEYS: Dictionary[String, int] = {"front": 7, "side": 5, "left quarter": 5, "right quarter": 5}
const DEEP_VALLEY: float = 0.08
const DEEP_VALLEYS: int = 2
const STEPS: int = 120
const REACH: int = 13
## What the curls are made of, and how many there are. Their UVs run along the curl: v 1 at its root, 0 at its tip (the file
## counts from the top).
const WIND: String = "M_Swirl"
const CURLS: Array[String] = ["swirl.L", "swirl.L.2", "swirl.R", "swirl.R.2"]
## The card: the wind reaches 1.32 times the cloud's width.
const SPAN: Vector2 = Vector2(1.2, 1.5)


func run() -> void:
	var skin: Array = []
	var wind: Array = []
	for row: Array in _surfaces(ID):
		var name: String = (row[0] as Material).resource_name
		if name == "M_Body":
			skin = row
		elif name == WIND:
			wind = row
	check(not skin.is_empty() and not wind.is_empty(), "it has a cloud and wind")
	if skin.is_empty() or wind.is_empty():
		return
	check((skin[1] as ShaderMaterial).get_shader_parameter(&"use_surface") == true, "its picture says how each spot takes the light")
	_check_eyes(ID)
	_check_eye_backs()
	_check_outline((skin[2] as Mesh).surface_get_arrays(skin[3]))
	_check_curls(skin, wind)


## Its eyes have no back in the cloud: in a blink some of it would go up instead of down, dark specks over the shut eye.
func _check_eye_backs() -> void:
	for row: Array in _surfaces(ID):
		if (row[0] as Material).resource_name != LookToon.EYE:
			continue
		var arrays: Array = (row[2] as Mesh).surface_get_arrays(row[3])
		var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
		var corners: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
		var behind: int = 0
		for i: int in range(0, corners.size(), 3):  # by the faces themselves: the normals in the file are all the eye's own way
			var a: Vector3 = at[corners[i]]
			var way: Vector3 = (at[corners[i + 2]] - a).cross(at[corners[i + 1]] - a)
			behind += int(way.dot(normals[corners[i]]) <= 0.0)
		check(behind == 0, "no part of its eyes faces into its head (%d faces do)" % behind)


func _check_outline(arrays: Array) -> void:
	var points: PackedVector3Array = _all_over(arrays)
	var box := AABB(points[0], Vector3.ZERO)
	for p: Vector3 in points:
		box = box.expand(p)
	var middle: Vector3 = box.position + box.size * Vector3(0.5, 0.4, 0.5)
	for view: String in VALLEYS:
		var across: Vector3 = {"front": Vector3.RIGHT, "side": Vector3.FORWARD, "left quarter": Vector3(1.0, 0.0, -1.0).normalized(),
			"right quarter": Vector3(1.0, 0.0, 1.0).normalized()}[view]
		var out: PackedFloat32Array = []
		out.resize(STEPS)
		for p: Vector3 in points:
			var at := Vector2((p - middle).dot(across), p.y - middle.y)
			var step: int = posmod(roundi(at.angle() / TAU * STEPS), STEPS)
			out[step] = maxf(out[step], at.length())
		var found: int = 0
		var deep: int = 0
		for i: int in STEPS:
			var low: bool = true
			for j: int in range(-2, 3):
				low = low and (out[i] < out[posmod(i + j, STEPS)] or j == 0 or (j > 0 and out[i] == out[posmod(i + j, STEPS)]))
			if not low:
				continue
			var left: float = 0.0
			var right: float = 0.0
			for j: int in range(1, REACH + 1):
				left = maxf(left, out[posmod(i - j, STEPS)])
				right = maxf(right, out[posmod(i + j, STEPS)])
			var depth: float = (minf(left, right) - out[i]) / box.size.x
			found += int(depth >= VALLEY)
			deep += int(depth >= DEEP_VALLEY)
		print("%s: %d valleys, %d deep" % [view, found, deep])
		check(found >= VALLEYS[view], "from the %s its outline has the valleys of a cloud (%d of %d)" % [view, found, VALLEYS[view]])
		if view == "front":
			check(deep >= DEEP_VALLEYS, "from the %s the tuft stands off the cloud (%d deep valleys of %d)" % [view, deep, DEEP_VALLEYS])


## The mesh's points and more on its faces, so that no step of the outline falls between two points.
func _all_over(arrays: Array) -> PackedVector3Array:
	var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var corners: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	var out: PackedVector3Array = at.duplicate()
	for i: int in range(0, corners.size(), 3):
		for j: int in 3:
			var a: Vector3 = at[corners[i + j]]
			var b: Vector3 = at[corners[i + (j + 1) % 3]]
			out.append(a.lerp(b, 0.33))
			out.append(a.lerp(b, 0.67))
	return out


func _check_curls(skin: Array, wind: Array) -> void:
	var model: Node = (load(TitanModel.path_for(ID)) as PackedScene).instantiate()
	var mesh := model.find_children("*", "MeshInstance3D", true, false).front() as MeshInstance3D
	var names: PackedStringArray = []
	var skeleton: Skeleton3D = model.find_children("*", "Skeleton3D", true, false).front()
	for b: int in mesh.skin.get_bind_count():
		var bone: int = mesh.skin.get_bind_bone(b)
		names.append(mesh.skin.get_bind_name(b) if bone < 0 else skeleton.get_bone_name(bone))
	model.free()
	var arrays: Array = (wind[2] as Mesh).surface_get_arrays(wind[3])
	var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var uv: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
	var bones: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
	var weights: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
	var per: int = bones.size() / at.size()
	var curls: Dictionary[String, Dictionary] = {}  # by curl: its rings, by v in thousandths
	var span := Vector2(INF, -INF)
	for i: int in at.size():
		span = Vector2(minf(span.x, at[i].x), maxf(span.y, at[i].x))
		var curl: String = ""  # the strongest of its bones, but for the cloud's: that holds every curl's root
		var most: float = 0.0
		for w: int in per:
			var bone: String = names[bones[i * per + w]]
			if weights[i * per + w] > most and bone != "cloud":
				most = weights[i * per + w]
				curl = bone.trim_suffix(".tip")
		var rings: Dictionary = curls.get_or_add(curl, {})
		var step: int = roundi((1.0 - uv[i].y) * 1000.0)
		step = 0 if step <= 2 else (1000 if step >= 998 else step)  # its closed ends have a little room in the UV picture
		(rings.get_or_add(step, []) as Array).append(at[i])
	var cloud: PackedVector3Array = (skin[2] as Mesh).surface_get_arrays(skin[3])[Mesh.ARRAY_VERTEX]
	var wide := Vector2(INF, -INF)
	for p: Vector3 in cloud:
		wide = Vector2(minf(wide.x, p.x), maxf(wide.y, p.x))
	var share: float = (span.y - span.x) / (wide.y - wide.x)
	check(share > SPAN.x and share < SPAN.y, "the wind reaches %.2f times the cloud's width (the card 1.32)" % share)
	for curl: String in CURLS:
		check(curls.has(curl), "it has the curl %s" % curl)
		if not curls.has(curl):
			continue
		var steps: Array = curls[curl].keys()
		steps.sort()
		var broadest := Vector2.ZERO  # where, how broad
		for step: int in steps:
			var broad: float = _breadth(curls[curl][step])
			if broad > broadest.y:
				broadest = Vector2(step / 1000.0, broad)
		check(steps[0] == 0 and steps[-1] == 1000 and steps.size() > 12, "%s's UVs run along it (%d rings, %d to %d)" % [curl, steps.size(), steps[0], steps[-1]])
		check(broadest.x < 0.55 and broadest.y > 0.05, "%s is broadest in its first half (%.3f m at %.2f)" % [curl, broadest.y, broadest.x])
		check(_breadth(curls[curl][steps[-1]]) < broadest.y * 0.25, "%s tapers to a point" % curl)
		var root := Vector3.ZERO
		for p: Vector3 in curls[curl][steps[0]]:
			root += p / curls[curl][steps[0]].size()
		check(_inside(root, skin), "%s grows out of the cloud (its root lies in it)" % curl)


func _breadth(ring: Array) -> float:
	var most: float = 0.0
	for a: Vector3 in ring:
		most = maxf(most, a.distance_to(ring[0]))
	return most


## True when the point lies in the closed skin: a line up from it leaves the skin an odd number of times.
func _inside(point: Vector3, skin: Array) -> bool:
	var arrays: Array = (skin[2] as Mesh).surface_get_arrays(skin[3])
	var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var corners: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	var way := Vector3(0.0137, 1.0, 0.0071)
	var crossed: int = 0
	for i: int in range(0, corners.size(), 3):
		if Geometry3D.ray_intersects_triangle(point, way, at[corners[i]], at[corners[i + 1]], at[corners[i + 2]]) != null:
			crossed += 1
	return crossed % 2 == 1
