extends "res://tests/titans/test_fire_family.gd"
## The leaf hat and the wings go along through all four moves, including the joins with idle.


func run() -> void:
	for id: String in ["lilybob", "galeshark"]:
		check(TitanModel.has_model(id), id + " has a model")
		if not TitanModel.has_model(id):
			continue
		await _check_family_member(id)
		await _check_ground(id)
		for move: String in ["attack", "hit", "walk"]:
			for idle_time: float in IDLE_BEFORE:
				await _check_joins(id, move, idle_time)
		if id == "lilybob":
			_check_face(id)


## A second colour layer from Bubbo used to turn the eyes and mouth all white on export.
func _check_face(id: String) -> void:
	var model := TitanModel.new()
	root.add_child(model)
	model.load_titan(id)
	var painted: Array[String] = []
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		var mesh: Mesh = (node as MeshInstance3D).mesh
		for i: int in mesh.get_surface_count():
			var part: String = mesh.surface_get_material(i).resource_name
			if part not in [LookToon.EYE_STILL, "M_Mouth"]:
				continue
			var colours: Variant = mesh.surface_get_arrays(i)[Mesh.ARRAY_COLOR]
			if colours == null:
				continue
			for colour: Color in colours:
				if colour.get_luminance() < 0.2:
					painted.append(part)
					break
	check(LookToon.EYE_STILL in painted and "M_Mouth" in painted, "Lilybob has ink in both its eyes and its mouth")
	model.free()
