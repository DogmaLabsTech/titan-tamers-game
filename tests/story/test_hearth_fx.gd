extends WildTestKit
## Hearthfield's shadows, backdrop and night lights: the town's buildings, landmarks
## and bushes cast their shadows from one merged mesh (the budget), the clock's hands cast none, the
## backdrop past the edges stands in two meshes of its own (west: the back lane's shopfronts, east: the
## porch houses and the church), its windows glow at night and are plain glass by day, and warm pools of
## light lie under the depot's, the caboose's, the tower's, the gym's and the string lights at night only;
## lily pads float on the park's lake.

const NOON: float = 0.5
const NIGHT: float = 0.92


func run() -> void:
	shadow_mesh_merges_opaque_surfaces()
	upstairs_windows_fit_their_walls()
	if not await open_story():
		return
	await settle()
	buildings_cast_one_shadow()
	clock_hands_cast_no_shadow()
	backdrop_stands_apart()
	lily_pads_float_on_the_lake()
	await windows_and_pools_follow_the_night()


func scenery() -> HearthScenery:
	return world().get_node("HearthScenery") as HearthScenery


func day() -> DayCycle:
	return world().get_node("DayCycle") as DayCycle


## A made-up mesh of three surfaces (one see-through) becomes one surface of the two opaque ones.
func shadow_mesh_merges_opaque_surfaces() -> void:
	var mesh := ArrayMesh.new()
	var glass := StandardMaterial3D.new()
	glass.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	for k: int in 3:
		var box := BoxMesh.new()
		var arrays: Array = box.get_mesh_arrays()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		mesh.surface_set_material(k, glass if k == 2 else StandardMaterial3D.new())
	var one: ArrayMesh = HearthTown.shadow_mesh(mesh)
	check(one.get_surface_count() == 1, "the shadow copy is one surface (%d)" % one.get_surface_count())
	var box_triangles: int = (mesh.surface_get_arrays(0)[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
	var got: int = one.surface_get_array_index_len(0) / 3
	check(got == box_triangles * 2, "it holds the two opaque surfaces, not the glass (%d triangles, want %d)" % [got, box_triangles * 2])
	check(HearthTown.shadow_mesh(mesh) == one, "each mesh's shadow copy is made once")


## Each back-lane block's upstairs windows, sills and heads included, sit between its shop's sign band
## (top 2.75 m) and its cornice (its foot 0.36 m under the wall's top), at every block height.
func upstairs_windows_fit_their_walls() -> void:
	var heights: Array[float] = [3.6, 4.0, 4.4, 4.6, 5.0, 5.6, 6.5, 8.0]
	for b: Array in HearthScenery.BACK_LANE:
		heights.append(float(b[3]))
	for height: float in heights:
		var rows: Array[Vector2] = HearthScenery.upstairs_windows(height)
		check(rows.is_empty() == (height < 3.85), "a %.1f m block has upstairs windows when it is tall enough (%d rows)" % [height, rows.size()])
		for row: Vector2 in rows:
			check(row.y > 0.3, "its panes are big enough to see (%.2f m)" % row.y)
			check(row.x + row.y / 2.0 + 0.09 < height - 0.36, "a %.1f m block's window heads stay under its cornice (%.2f)" % [height, row.x + row.y / 2.0 + 0.09])
			check(row.x - row.y / 2.0 - 0.09 > 2.75, "a %.1f m block's sills stay over its sign band (%.2f)" % [height, row.x - row.y / 2.0 - 0.09])
		for k: int in rows.size() - 1:
			check(rows[k + 1].x - rows[k + 1].y / 2.0 - 0.09 > rows[k].x + rows[k].y / 2.0 + 0.09, "a %.1f m block's rows do not overlap" % height)


func buildings_cast_one_shadow() -> void:
	var meshes: Array[MeshInstance3D] = []
	for child: Node in scenery().get_children():
		if child is MeshInstance3D and String(child.name).begins_with("TownShadows"):
			meshes.append(child as MeshInstance3D)
	check(meshes.size() >= 2, "the town's still shadows are a few meshes, one per square (%d)" % meshes.size())
	if meshes.is_empty():
		return
	var triangles: int = 0
	var boxes: Array[AABB] = []
	for town: MeshInstance3D in meshes:
		check(town.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY and town.mesh.get_surface_count() == 1,
			"%s only casts a shadow, one surface" % town.name)
		triangles += town.mesh.surface_get_array_index_len(0) / 3
		boxes.append(town.global_transform * town.get_aabb())
	for holder: String in ["Houses", "Landmarks"]:
		for found: Node in world().get_node(holder).find_children(BuildingList.SHADOW_NODE, "MeshInstance3D", true, false):
			var shadow: MeshInstance3D = found as MeshInstance3D
			check(false, "no building keeps a shadow copy of its own (%s)" % shadow.get_path())
		for found: Node in world().get_node(holder).find_children("*", "MeshInstance3D", true, false):
			var shown: MeshInstance3D = found as MeshInstance3D
			if shown.name != BuildingList.SHADOW_NODE and shown.skin == null:
				check(shown.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, "%s casts its shadow from the town's mesh" % shown.name)
		# Every building and landmark stands inside one of the merged shadows' boxes (none left out).
		for child: Node in world().get_node(holder).get_children():
			if child is Node3D:
				var foot: Vector3 = (child as Node3D).global_position + Vector3(0.0, 0.5, 0.0)
				check(boxes.any(func(box: AABB) -> bool: return box.grow(0.5).has_point(foot)), "%s's shadow is in a town shadow mesh" % child.name)
	for found: Node in world().get_node("Bushes").find_children("*", "MeshInstance3D", true, false):
		check((found as MeshInstance3D).cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, "bush %s casts its shadow from the town's mesh" % found.get_parent().get_parent().name)
	# 24,000 with the painted houses: at the lowest detail the greenhouse and the depot lose their roofs' shade (HOUSE_SHADOW_DETAIL).
	check(triangles > 500 and triangles < 24000, "the merged shadow is the low-detail copies (%d triangles)" % triangles)


func clock_hands_cast_no_shadow() -> void:
	var hands: Array[Node] = world().get_node("Landmarks/ClockTower").find_children("*Hand*", "MeshInstance3D", true, false)
	check(hands.size() == 8, "the clock has four faces of two hands (%d)" % hands.size())
	for hand: Node in hands:
		check((hand as MeshInstance3D).cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, "%s casts no shadow" % hand.name)
		check(hand.get_node_or_null(BuildingList.SHADOW_NODE) == null, "%s has no shadow copy" % hand.name)


func backdrop_stands_apart() -> void:
	var west: MeshInstance3D = scenery().get_node("BackdropWest") as MeshInstance3D
	var east: MeshInstance3D = scenery().get_node("BackdropEast") as MeshInstance3D
	check(west.get_aabb().end.x < -TownLayout.HALF, "the back lane stands past the west edge (to x %.1f)" % west.get_aabb().end.x)
	check(east.get_aabb().position.x > TownLayout.HALF, "the porch houses and church stand past the east edge (from x %.1f)" % east.get_aabb().position.x)
	# Every back-lane block has its awning stripes and every porch house its roof: far more than bare boxes.
	check(west.mesh.surface_get_array_len(0) > HearthScenery.BACK_LANE.size() * 36 * 10, "the back lane has its shopfront details")
	check(east.mesh.surface_get_array_len(0) > HearthScenery.HOMES.size() * 36 * 6, "the porch houses have roofs, porches and chimneys")


func lily_pads_float_on_the_lake() -> void:
	var pads: MultiMeshInstance3D = scenery().get_node("LilyPads/Pads") as MultiMeshInstance3D
	var flowers: MultiMeshInstance3D = scenery().get_node("LilyPads/Flowers") as MultiMeshInstance3D
	check(pads.multimesh.instance_count == HearthScenery.LILY_PADS.size(), "every lily pad floats (%d)" % pads.multimesh.instance_count)
	check(flowers.multimesh.instance_count == ceili(HearthScenery.LILY_PADS.size() / float(HearthScenery.LILY_FLOWER_EVERY)), "every third pad has its flower")
	var spots: Array[Transform3D] = HearthScenery.lily_spots()
	for i: int in spots.size():
		var at: Vector3 = spots[i].origin
		var out: float = Vector2(at.x - WildLayout.POND_MIDDLE.x, at.z - WildLayout.POND_MIDDLE.z).length()
		var radius: float = float(HearthScenery.LILY_PADS[i][2])
		check(out + radius < WildLayout.POND_RADIUS - 0.2, "pad %d lies wholly on the water (its edge %.2f m from the middle)" % [i, out + radius])
		check(absf(at.y - WildLayout.WATER_LEVEL) < 0.05, "pad %d lies flat on the water's face" % i)
		check(at.distance_to(Vector3(11.0, at.y, -38.0)) > 1.5, "pad %d keeps off the dock" % i)
	for row: MultiMeshInstance3D in [pads, flowers]:
		check(row.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, "%s cast no shadow" % row.name)


func windows_and_pools_follow_the_night() -> void:
	day().held = true
	day().time = NOON
	day().apply()
	await wait_frames(3)
	check(scenery().pane_glow() < 0.01, "by day the backdrop's windows are plain glass (%.2f)" % scenery().pane_glow())
	check(not scenery().pools().visible, "by day the light pools are not drawn")
	day().time = NIGHT
	day().apply()
	await wait_frames(3)
	check(scenery().pane_glow() > HearthScenery.WINDOW_GLOW * 0.9, "at night the backdrop's windows glow (%.2f)" % scenery().pane_glow())
	var pools: MultiMeshInstance3D = scenery().pools()
	check(pools.visible, "at night the light pools show")
	check(pools.multimesh.instance_count == HearthScenery.POOLS.size(), "a pool under each light (%d)" % pools.multimesh.instance_count)
	check(pools.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, "the pools cast no shadow")
	var look := pools.material_override as StandardMaterial3D
	check(look.blend_mode == BaseMaterial3D.BLEND_MODE_ADD and look.albedo_color.a > 0.5, "the pools add warm light to the ground (%.2f)" % look.albedo_color.a)
	day().time = NOON
	day().apply()
	await wait_frames(3)
	check(not scenery().pools().visible and scenery().pane_glow() < 0.01, "morning puts the pools and windows out again")
	day().held = false
