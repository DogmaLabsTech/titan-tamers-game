extends "res://tests/titans/test_fire_family.gd"
## The nature family in 3D (Mossling, Thornbeast, Grovecolossus, Pebblump, Boulderback, Vinelet;
## docs/titan-bar.md): each has a model with idle, attack, hit and walk; each
## stage stands clearly taller than the one before it (Mossling, Thornbeast, Grovecolossus;
## Pebblump, Boulderback); none goes below the ground in any frame of any move; and no bone snaps
## when a move starts or idle comes back (test_titan_motion.gd's checks). Hard parts stay hard:
## Thornbeast's thorns and rock plates keep their size in every frame of every move, and
## Mossling's backpack strap rides the shoulder and torso, never an arm.

const NATURE: Array[String] = ["mossling", "thornbeast", "grovecolossus", "pebblump", "boulderback", "vinelet"]
## The nature evolution lines, first stage first (data/titans.json's evolves_to, checked below).
const LINES: Array = [["mossling", "thornbeast", "grovecolossus"], ["pebblump", "boulderback"]]
## Hard parts, as {titan: [material of the parts]}: each piece must keep its size in every move.
const RIGID: Dictionary = {"thornbeast": ["M_Thorn", "M_Rock"]}
## How much (share of its size) a hard piece may grow or shrink: the breathing scale of the chest
## and spine bones (3% at most) carries what rides them; a part bending with the skin changes more.
const RIGID_TOLERANCE: float = 0.04
## Bones the Mossling's strap must not ride (the arm swings away from the torso).
const ARM_BONES: Array[String] = ["upperarm", "forearm", "hand"]


## The nature titans whose skin glows: the light in the seams round Boulderback's plates.
func _glowing() -> Array[String]:
	return ["boulderback"]


func run() -> void:
	var heights := {}
	for id: String in NATURE:
		check(TitanModel.has_model(id), "%s has a model" % id)
		if TitanModel.has_model(id):
			heights[id] = await _check_family_member(id)
	_check_nature_lines(heights)
	for id: String in NATURE:
		if TitanModel.has_model(id):
			await _check_ground(id)
			for move: String in ["attack", "hit", "walk"]:
				for idle_time: float in IDLE_BEFORE:
					await _check_joins(id, move, idle_time)
	for id: String in RIGID:
		for material: String in RIGID[id]:
			await _check_rigid(id, material)
	await _check_strap()


## Each nature line evolves in the order given (the data says so) and grows STAGE_GROWTH times a stage.
func _check_nature_lines(heights: Dictionary) -> void:
	var next := {}
	for titan: Dictionary in _titans():
		next[titan.get("id", "")] = titan.get("evolves_to", "")
	for line: Array in LINES:
		for i: int in line.size() - 1:
			var from: String = line[i]
			var to: String = line[i + 1]
			check(next.get(from, "") == to, "%s evolves into %s in data/titans.json" % [from, to])
			if heights.has(from) and heights.has(to):
				check(heights[to] >= heights[from] * STAGE_GROWTH,
					"%s (%.2f m) stands at least %.1fx as tall as %s (%.2f m)" % [to, heights[to], STAGE_GROWTH, from, heights[from]])


## Each piece of the parts drawn in `material` keeps its size in every frame of every move: three
## of its points far apart keep their distances (a thorn bending like rubber changes them).
func _check_rigid(id: String, material: String) -> void:
	if not TitanModel.has_model(id):
		return  # "has a model" already failed in run()
	var model: Node3D = (load(TitanModel.path_for(id)) as PackedScene).instantiate()
	root.add_child(model)
	await process_frame
	var player: AnimationPlayer = model.find_children("*", "AnimationPlayer", true, false)[0]
	var skeleton: Skeleton3D = model.find_children("*", "Skeleton3D", true, false)[0]
	var pieces: Array = _pieces(model, skeleton, material)
	check(pieces.size() > 0, "%s has parts drawn in %s" % [id, material])
	var worst := 0.0
	var worst_at := ""
	for clip: StringName in player.get_animation_list():
		var anim: Animation = player.get_animation(clip)
		player.play(clip)
		var t := 0.0
		while t <= anim.length + 0.0001:
			player.seek(t, true)
			skeleton.force_update_all_bone_transforms()
			for piece: Array in pieces:
				var posed: Array[Vector3] = []
				for item: Array in piece:
					posed.append(_posed(skeleton, item))
				for pair: Vector2i in [Vector2i(0, 1), Vector2i(1, 2), Vector2i(0, 2)]:
					var rest: float = (piece[pair.x][0] as Vector3).distance_to(piece[pair.y][0])
					var change: float = absf(posed[pair.x].distance_to(posed[pair.y]) / rest - 1.0)
					if change > worst:
						worst = change
						worst_at = "%s frame %d" % [clip, roundi(t * 30.0)]
			t += STEP
	check(worst <= RIGID_TOLERANCE, "%s: each %s piece keeps its size in every move (worst %.1f%%, %s)" % [id, material, worst * 100.0, worst_at])
	model.queue_free()
	await process_frame


## The Mossling's strap rides no arm bone (it stays on the shoulder and torso when the arm swings).
func _check_strap() -> void:
	if not TitanModel.has_model("mossling"):
		return
	var model: Node3D = (load(TitanModel.path_for("mossling")) as PackedScene).instantiate()
	root.add_child(model)
	await process_frame
	var skeleton: Skeleton3D = model.find_children("*", "Skeleton3D", true, false)[0]
	var pieces: Array = _pieces(model, skeleton, "M_Strap")
	check(pieces.size() > 0, "mossling has a strap")
	var on_arm: Array[String] = []
	var weighted := 0
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		var mi := node as MeshInstance3D
		if mi.skin == null or mi.mesh == null:
			continue
		for surface: int in mi.mesh.get_surface_count():
			if not _drawn_in(mi, surface, "M_Strap"):
				continue
			var arrays: Array = mi.mesh.surface_get_arrays(surface)
			var bones: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
			var weights: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
			for i: int in bones.size():
				if weights[i] <= 0.0:
					continue
				weighted += 1
				var bone_name: String = _bind_name(mi.skin, skeleton, bones[i])
				for arm: String in ARM_BONES:
					if bone_name.begins_with(arm) and not on_arm.has(bone_name):
						on_arm.append(bone_name)
	check(weighted > 0, "mossling's strap is skinned (%d bone weights)" % weighted)
	check(skeleton.find_bone("upperarm.L") >= 0, "mossling has the arm bones the strap check looks for")
	check(on_arm.is_empty(), "mossling's strap rides no arm bone (%s)" % ", ".join(on_arm))
	model.queue_free()
	await process_frame


func _drawn_in(mi: MeshInstance3D, surface: int, material: String) -> bool:
	var mat: Material = mi.get_active_material(surface)
	return mat != null and mat.resource_name == material


func _bind_name(skin: Skin, skeleton: Skeleton3D, bind: int) -> String:
	var bind_name: StringName = skin.get_bind_name(bind)
	return String(bind_name) if bind_name != &"" else skeleton.get_bone_name(skin.get_bind_bone(bind))


## The connected pieces of the surfaces drawn in `material`, each as three of its points far apart
## ([rest position, influences] as _skinned_vertices gives them). Seam copies of a vertex join.
func _pieces(model: Node, skeleton: Skeleton3D, material: String) -> Array:
	var out: Array = []
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		var mi := node as MeshInstance3D
		if mi.skin == null or mi.mesh == null:
			continue
		for surface: int in mi.mesh.get_surface_count():
			if not _drawn_in(mi, surface, material):
				continue
			var arrays: Array = mi.mesh.surface_get_arrays(surface)
			var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var bones: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
			var weights: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
			var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
			var per: int = bones.size() / maxi(verts.size(), 1)
			var parent: PackedInt32Array = []
			for v: int in verts.size():
				parent.append(v)
			var at_spot := {}
			for v: int in verts.size():
				var key: Vector3 = verts[v].snapped(Vector3.ONE * 0.0002)
				if at_spot.has(key):
					_join(parent, v, at_spot[key])
				else:
					at_spot[key] = v
			for i: int in range(0, indices.size(), 3):
				_join(parent, indices[i], indices[i + 1])
				_join(parent, indices[i], indices[i + 2])
			var groups := {}
			for v: int in verts.size():
				var r: int = _root_of(parent, v)
				if not groups.has(r):
					groups[r] = []
				groups[r].append(v)
			for members: Array in groups.values():
				var a: int = members[0]
				var b: int = a
				for v: int in members:
					if verts[v].distance_to(verts[a]) > verts[b].distance_to(verts[a]):
						b = v
				var c: int = a
				for v: int in members:
					if verts[v].distance_to(verts[b]) > verts[c].distance_to(verts[b]):
						c = v
				if verts[a].distance_to(verts[b]) < 0.005 or verts[b].distance_to(verts[c]) < 0.005:
					continue  # a speck: too small to measure
				var piece: Array = []
				for v: int in [a, b, c]:
					var influences: Array = []
					for w: int in per:
						if weights[v * per + w] > 0.0:
							var bind: int = bones[v * per + w]
							var bone: int = skeleton.find_bone(_bind_name(mi.skin, skeleton, bind))
							check(bone >= 0, "%s: skin bind %d names a bone of the skeleton" % [material, bind])
							if bone < 0:
								continue
							influences.append([bone, mi.skin.get_bind_pose(bind), weights[v * per + w]])
					piece.append([verts[v], influences])
				out.append(piece)
	return out


func _posed(skeleton: Skeleton3D, item: Array) -> Vector3:
	var at := Vector3.ZERO
	for influence: Array in item[1]:
		at += influence[2] * (skeleton.get_bone_global_pose(influence[0]) * influence[1] * item[0])
	return at


func _root_of(parent: PackedInt32Array, v: int) -> int:
	while parent[v] != v:
		parent[v] = parent[parent[v]]
		v = parent[v]
	return v


func _join(parent: PackedInt32Array, a: int, b: int) -> void:
	parent[_root_of(parent, a)] = _root_of(parent, b)
