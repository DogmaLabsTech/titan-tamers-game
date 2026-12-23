extends GameTest
## A place's fight stage takes its own models among its wild props (FightPlaces' wild_props: a res://
## model of the place's own beside the shared wild names, docs/world-kit.md): the made-up place
## "zorblax" has one own model and one shared log; both stand on the wild stage, the own one with its
## own materials and solid as a whole. Made-up data only.

const ID: String = "zorblax"
const OWN: String = "res://assets/story/places/hearth/caboose.glb"
const OWN_AT: Vector3 = Vector3(9.5, 0.0, -11.0)


func run() -> void:
	check(FightPlaces.is_own_model(OWN) and not FightPlaces.is_own_model("log"), "a res:// path is the place's own model, a name is shared")
	var look: Dictionary = FightPlaces.LOOKS[GamePlaces.HEARTHFIELD].duplicate()
	look["wild_props"] = [[OWN, OWN_AT.x, OWN_AT.z, 30.0, 0.8], ["log", -8.5, -7.5, 70.0, 1.0]]
	var log_only: Dictionary = look.duplicate()
	log_only["wild_props"] = [["log", -8.5, -7.5, 70.0, 1.0]]
	FightPlaces.add_test_look(ID + "-plain", log_only)
	FightPlaces.add_test_look(ID, look)
	var plain: Node3D = await build(ID + "-plain")
	var stage: Node3D = await build(ID)
	var extras: Node3D = stage.get_node("WildProps") as Node3D
	var own: Node3D = null
	for child: Node in extras.get_children():
		if child is Node3D and (child as Node3D).scene_file_path == OWN:
			own = child
	check(own != null, "the place's own model stands on the wild stage")
	if own != null:
		check(Vector2(own.position.x, own.position.z).is_equal_approx(Vector2(OWN_AT.x, OWN_AT.z)) and is_equal_approx(own.scale.x, 0.8), "where and as big as its entry says (%s, %s)" % [own.position, own.scale])
		check(is_equal_approx(own.rotation_degrees.y, 30.0), "turned as its entry says (%.1f)" % own.rotation_degrees.y)
	check(extras.get_node_or_null("Log") != null, "the shared log stands beside it")
	var solids: Array = stage.get_meta(&"fight_solids", [])
	var plain_solids: Array = plain.get_meta(&"fight_solids", [])
	check(solid_at(solids, OWN_AT) and not solid_at(plain_solids, OWN_AT), "the own model is solid where it stands")
	check(solids.size() == plain_solids.size() + 1, "its solid is kept with the others (%d, without it %d)" % [solids.size(), plain_solids.size()])
	FightPlaces.remove_test_look(ID)
	FightPlaces.remove_test_look(ID + "-plain")
	own_props_leave_room()
	check(FightPlaces.look(ID) == FightPlaces.LOOKS[GamePlaces.HEARTHFIELD], "the made-up look is gone after the test")
	plain.free()
	stage.free()


func solid_at(solids: Array, at: Vector3) -> bool:
	for box: AABB in solids:
		if box.has_point(Vector3(at.x, box.get_center().y, at.z)):
			return true
	return false


func build(place: String) -> Node3D:
	var stage := Node3D.new()
	root.add_child(stage)
	var w: Dictionary = {"place": place, "setting": FightPlaces.WILD, "gym": "", "wild": true}
	FightStage.add_to(stage, [BattleScreen.MINE_AT, BattleScreen.FOE_AT], BattleScreen.PAD_TOP, [], 40.0, w)
	await process_frame
	return stage


## Every place's own wild props (and this test's) stand clear of the ring round the titans and the
## trainers' spots, as FightStage keeps the field's rocks (needs_room), measured by the model's box.
func own_props_leave_room() -> void:
	var pads: Array[Vector3] = [BattleScreen.MINE_AT, BattleScreen.FOE_AT]
	var looks: Dictionary = FightPlaces.LOOKS.duplicate()
	looks[ID] = {"wild_props": [[OWN, OWN_AT.x, OWN_AT.z, 30.0, 0.8]]}
	for place: Variant in looks:
		for item: Array in (looks[place] as Dictionary).get("wild_props", []):
			if not FightPlaces.is_own_model(str(item[0])):
				continue
			var box: AABB = PlaceKit.model_box(str(item[0]))
			var reach: float = maxf(box.size.x, box.size.z) / 2.0 * float(item[4])
			var at := Vector3(float(item[1]), 0.0, float(item[2]))
			check(not FightStage.needs_room(at, reach, pads), "%s: %s keeps out of the fight's room" % [place, str(item[0]).get_file()])
