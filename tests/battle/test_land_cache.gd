extends GameTest
## A place's ground is worked out once: a second fight there builds the same stage from the kept pieces (LandCache),
## and nothing of one stage (a villain's night) shows on the next.


func run() -> void:
	LandCache.clear()
	var first: Array = built("hearthfield")
	var kept: int = LandCache.count()
	check(kept > 0, "the first fight keeps its ground (%d pieces)" % kept)
	check(built("hearthfield") == first, "a second fight in the same field has the same ground, lawn and flowers")
	check(LandCache.count() == kept, "and works nothing out again (%d pieces, was %d)" % [LandCache.count(), kept])

	var night: Node3D = stage("hearthfield", true, true)
	var day: Node3D = stage("hearthfield", true)
	check(colour_of(night) != colour_of(day), "a villain's night paints only its own ground")
	check(facts_of(day) == first, "the field after a villain's night is as it was")
	night.free()
	day.free()

	var there: Array = built("shellport")
	check(there != first, "another place has its own ground")
	check(built("hearthfield") == first, "and the first place keeps its own after it")
	for i: int in 3:
		for place: String in FightPlaces.LOOKS:
			for wild: bool in [true, false]:
				stage(place, wild).free()
	check(LandCache.count() <= LandCache.KEEP, "only the last %d pieces are kept (%d)" % [LandCache.KEEP, LandCache.count()])
	var again: Array = built("hearthfield")
	LandCache.clear()
	check(built("hearthfield") == again and again == first, "kept or worked out anew, it is the same")


func stage(place: String, wild: bool, villain: bool = false) -> Node3D:
	var to := Node3D.new()
	root.add_child(to)
	FightStage.add_to(to, [BattleScreen.MINE_AT, BattleScreen.FOE_AT], 0.05, [], 40.0, FightPlaces.where(place, wild, "", villain))
	return to


## The facts of a new stage in `place`'s field.
func built(place: String) -> Array:
	var to: Node3D = stage(place, true)
	var out: Array = facts_of(to)
	to.free()
	return out


## The stage's ground points, its lawn's triangles, and how many of each plant stand on it.
func facts_of(to: Node3D) -> Array:
	var ground: Array = (to.get_node("Ground") as MeshInstance3D).mesh.surface_get_arrays(0)
	var out: Array = [ground[Mesh.ARRAY_VERTEX], ground[Mesh.ARRAY_NORMAL], ground[Mesh.ARRAY_INDEX]]
	var lawn: MeshInstance3D = to.get_node_or_null("Lawn") as MeshInstance3D
	if lawn != null:
		out.append(lawn.mesh.surface_get_arrays(0)[Mesh.ARRAY_INDEX])
	for found: Node in to.find_children("*", "MultiMeshInstance3D", true, false):
		out.append([found.name, (found as MultiMeshInstance3D).multimesh.instance_count])
	return out


func colour_of(to: Node3D) -> Variant:
	return ((to.get_node("Ground") as MeshInstance3D).mesh.surface_get_material(0) as ShaderMaterial).get_shader_parameter(&"grass_light")
