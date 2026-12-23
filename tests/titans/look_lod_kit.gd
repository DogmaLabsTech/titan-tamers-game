extends RefCounted
## Checks that trees and flowers drawn by LookProps.trees() and LookProps.flowers() really use their
## level of detail (LookLod): shared by tests/titans/test_look_test.gd and Story Mode's tests. Each
## returns a list of what is wrong (empty when all is well).


## The shadow-only rows (LookProps.trees with crown_shadows) and the model each draws.
const SHADOW_ROWS: Dictionary[String, String] = {"CrownShadows": "Tree_FarCrown", "TrunkShadows": "Tree_FarTrunk"}


## `trees` holds the trees at `spots` (blending between `band`'s distances): every one drawn near as the full tree up to the band's end and
## far as the cheap far tree from the band's start (each patch's range widened by how far its copies
## stand from its box's middle), with the near and far materials' roles. Without `near` (Story Mode),
## only the cheap far tree, at every distance, blending with nothing, and no near rows at all.
static func tree_issues(trees: Node, spots: Array[Transform3D],
		band: Vector2 = Vector2(LookLod.TREE_FROM, LookLod.TREE_TO), near: bool = true) -> PackedStringArray:
	var issues := PackedStringArray()
	var meshes: Dictionary = LookProps.meshes()
	var want: Dictionary[String, Array] = {
		"FarTrunks": [meshes.Tree_FarTrunk, 2 if near else 0], "FarCrowns": [meshes.Tree_FarCrown, 2 if near else 0]}
	var totals: Dictionary[String, int] = {"FarTrunks": 0, "FarCrowns": 0}
	if near:
		want["Trunks"] = [meshes.Tree_Trunk, 1]
		want["Crowns"] = [meshes.Tree_Crown, 1]
		totals["Trunks"] = 0
		totals["Crowns"] = 0
	if not near:
		for child: Node in trees.get_children():
			if String(child.name).begins_with("Trunks") or String(child.name).begins_with("Crowns"):
				issues.append("%s: the full tree's near row is drawn, though only the far tree should be" % child.name)
	var groups: Array[Array] = LookLod.cells(spots)
	# With crown shadows (Story Mode), every shadow patch (LookLod.SHADOW_CELL) has both shadow rows
	# and no trunk row casts (the shadow rows do). Without them the near trunk casts, or the far trunk
	# when there is no near tree.
	var shadow_rows: Dictionary[String, int] = {}
	var shadow_groups: Array[Array] = LookLod.cells(spots, LookLod.SHADOW_CELL)
	for child: Node in trees.get_children():
		var row := child as MultiMeshInstance3D
		var kind: String = String(child.name).rstrip("0123456789")
		var patch: int = int(String(child.name).substr(kind.length()))
		if kind in SHADOW_ROWS and row != null and patch < shadow_groups.size():
			# Shadow only, the cheap crown or trunk, up to LookLod.SHADOW_TO (a shadow never pops at the band).
			if row.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY or row.multimesh.mesh != meshes[SHADOW_ROWS[kind]] \
					or not is_equal_approx(row.visibility_range_end, LookLod.SHADOW_TO + LookLod.reach(row.multimesh.mesh, _spots_of(shadow_groups[patch], spots))) \
					or row.visibility_range_begin != 0.0 \
					or row.multimesh.instance_count != shadow_groups[patch].size():
				issues.append("%s is not the near trees' cheap shadow" % child.name)
			shadow_rows[kind] = int(shadow_rows.get(kind, 0)) + 1
			continue
		if row == null or not want.has(kind) or patch >= groups.size():
			issues.append("%s is not a tree row" % child.name)
			continue
		var w: Array = want[kind]
		totals[kind] += row.multimesh.instance_count
		var look := row.material_override as ShaderMaterial
		if row.multimesh.mesh != w[0]:
			issues.append("%s draws the wrong model" % child.name)
		if look == null or int(look.get_shader_parameter(&"lod_role")) != w[1] \
				or (near and not is_equal_approx(float(look.get_shader_parameter(&"lod_from")), band.x)) \
				or (near and not is_equal_approx(float(look.get_shader_parameter(&"lod_to")), band.y)):
			issues.append("%s does not blend as the %s copy" % [child.name, ["only", "near", "far"][w[1]]])
		# The patch's own copies (headless, a MultiMesh keeps no transforms: they come from the spots).
		var at: Array[Transform3D] = []
		for i: int in groups[patch]:
			at.append(spots[i])
		var ends: Vector2 = LookLod.ranges(band.x, band.y, LookLod.reach(w[0], at))
		var begin: float = ends.y if w[1] == 2 else 0.0
		var end: float = ends.x if w[1] == 1 else 0.0
		if row.multimesh.instance_count != at.size() or not is_equal_approx(row.visibility_range_end, end) \
				or not is_equal_approx(row.visibility_range_begin, begin):
			issues.append("%s draws %d trees from %.1f to %.1f m, not %d from %.1f to %.1f" % [child.name,
				row.multimesh.instance_count, row.visibility_range_begin, row.visibility_range_end, at.size(), begin, end])
		# With the shadow rows (Story Mode), far crowns take no cast shadow.
		var unshadowed: bool = kind == "FarCrowns" and trees.has_node("TrunkShadows0")
		if look != null and unshadowed != (look.shader.resource_path == LookProps.UNSHADOWED_LEAVES_SHADER):
			issues.append("%s %s the unshadowed leaves" % [child.name, "lacks" if unshadowed else "uses"])
		var trunk_casts: bool = (kind == "Trunks" or (kind == "FarTrunks" and not near)) and not trees.has_node("TrunkShadows0")
		if not trunk_casts and row.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_OFF:
			issues.append("%s casts a shadow" % child.name)
		if trunk_casts and row.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_ON:
			issues.append("%s casts no shadow" % child.name)
	if not shadow_rows.is_empty() and (int(shadow_rows.get("CrownShadows", 0)) != shadow_groups.size() \
			or int(shadow_rows.get("TrunkShadows", 0)) != shadow_groups.size()):
		issues.append("not every patch has its crown and trunk shadow (%s of %d)" % [shadow_rows, shadow_groups.size()])
	for kind: String in totals:
		if totals[kind] != spots.size():
			issues.append("%s: %d trees, not %d" % [kind, totals[kind], spots.size()])
	var near_tris: int = _triangles(meshes.Tree_Trunk) + _triangles(meshes.Tree_Crown)
	var far_tris: int = _triangles(meshes.Tree_FarTrunk) + _triangles(meshes.Tree_FarCrown)
	if far_tris * 4 > near_tris:
		issues.append("the far tree (%d triangles) is not a quarter of the near one (%d)" % [far_tris, near_tris])
	return issues


static func _spots_of(patch: Array, spots: Array[Transform3D]) -> Array[Transform3D]:
	var at: Array[Transform3D] = []
	for i: int in patch:
		at.append(spots[i])
	return at


## `flowers` draws all `count` flowers near, and far only those whose wind phase (custom .a) is under
## LookLod.FLOWER_KEEP (`kept` of them), each far row coming on before its patch's near row goes off.
static func flower_issues(flowers: Node, count: int, kept: int) -> PackedStringArray:
	var issues := PackedStringArray()
	var near: int = 0
	var far: int = 0
	for child: Node in flowers.get_children():
		var row := child as MultiMeshInstance3D
		var look := row.material_override as ShaderMaterial if row != null else null
		if look == null:
			issues.append("%s is not a flower row" % child.name)
			continue
		var role: int = int(look.get_shader_parameter(&"lod_role"))
		if String(child.name).begins_with("Near"):
			near += row.multimesh.instance_count
			if role != 1 or row.visibility_range_end <= LookLod.FLOWER_TO:
				issues.append("%s does not hand over to the far flowers past the band" % child.name)
		else:
			far += row.multimesh.instance_count
			var partner := flowers.get_node_or_null("Near" + String(child.name).trim_prefix("Far")) as MultiMeshInstance3D
			# Not drawn near by (it would draw its flowers twice for nothing), and on before its
			# patch's near row goes off (no gap where a patch has no flowers).
			if role != 2 or partner == null or row.visibility_range_begin <= LookLod.FLOWER_FROM \
					or row.visibility_range_begin > partner.visibility_range_end:
				issues.append("%s does not take over from its near row without a gap" % child.name)
		if not is_equal_approx(float(look.get_shader_parameter(&"far_keep")), LookLod.FLOWER_KEEP):
			issues.append("%s keeps another share far off" % child.name)
	if near != count or far != kept:
		issues.append("flowers: %d near and %d far, not %d and %d" % [near, far, count, kept])
	return issues


static func _triangles(mesh: Mesh) -> int:
	var count: int = 0
	for s: int in mesh.get_surface_count():
		var arrays: Array = mesh.surface_get_arrays(s)
		var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
		count += (index.size() if not index.is_empty() else (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()) / 3
	return count
