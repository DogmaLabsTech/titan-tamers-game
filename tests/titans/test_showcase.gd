extends GameTest
## The titan look test shows any titan: beside an older model when there is one
## (Diamondknite, Drageen), alone otherwise, and never with the two models overlapping as they turn.

const SCENE: String = "res://scenes/titans/showcase.tscn"


func run() -> void:
	var showcase: TitanShowcase = (load(SCENE) as PackedScene).instantiate() as TitanShowcase
	root.add_child(showcase)
	showcase.turn_speed = 0.0
	await process_frame
	for file: String in DirAccess.get_files_at("res://assets/titans/"):
		if file.get_extension() == "glb":
			_check_titan(showcase, file.get_basename())
	check(showcase.show_titan("diamondknite") == OK, "the showcase shows diamondknite")
	check(showcase.show_titan("zorblax") == ERR_FILE_NOT_FOUND, "a titan without a model is refused")
	check(showcase.new_model().titan_id == "diamondknite" and (showcase.get_node("OldPivot") as Node3D).visible,
		"a refused titan leaves the titan on show as it was (got '%s')" % showcase.new_model().titan_id)
	for not_3d: String in ["res://scenes/dex/dex.tscn", "res://data/titans.json"]:
		check(showcase.show_titan("bubbo", not_3d) == OK and not (showcase.get_node("OldPivot") as Node3D).visible
			and showcase.get_node("OldPivot").get_child_count() == 0,
			"an older 'model' that is not 3D (%s) is left out: the titan stands alone" % not_3d)
	await _check_refits_on_resize(showcase)
	showcase.set_captions("Before", "After")
	check((showcase.get_node("OldLabel") as Label3D).text == "Before" and (showcase.get_node("NewLabel") as Label3D).text == "After",
		"the captions can be changed")
	showcase.free()


func _check_refits_on_resize(showcase: TitanShowcase) -> void:
	check(showcase.show_titan("drageen") == OK, "the showcase shows drageen")
	var camera: Camera3D = showcase.get_node("Camera") as Camera3D
	var wide: Vector2i = root.size
	root.size = Vector2i(1600, 900)
	await process_frame
	var far_wide: float = camera.position.z
	root.size = Vector2i(900, 900)
	await process_frame
	check(camera.position.z > far_wide + 0.1, "a narrower window pulls the camera back to fit (%.2f to %.2f)" % [far_wide, camera.position.z])
	root.size = wide
	await process_frame


func _check_titan(showcase: TitanShowcase, id: String) -> void:
	check(showcase.show_titan(id) == OK, "the showcase shows %s" % id)
	check(showcase.new_model().titan_id == id, "%s is the titan on show" % id)
	var has_old: bool = ResourceLoader.exists(TitanShowcase.OLD_PATH % id)
	var old_pivot: Node3D = showcase.get_node("OldPivot") as Node3D
	check(old_pivot.visible == has_old and (showcase.get_node("OldLabel") as Node3D).visible == has_old,
		"%s: the older model shows exactly when there is one (%s)" % [id, has_old])
	var new_pivot: Node3D = showcase.get_node("NewPivot") as Node3D
	if not has_old:
		check(is_zero_approx(new_pivot.position.x), "%s stands in the middle on its own" % id)
		return
	check(old_pivot.get_child_count() == 1, "%s: one older model on the left" % id)
	var reach_new: float = showcase._reach(showcase._bounds(new_pivot))
	var reach_old: float = showcase._reach(showcase._bounds(old_pivot))
	check(new_pivot.position.x - old_pivot.position.x >= reach_new + reach_old,
		"%s: the two models never overlap as they turn" % id)
