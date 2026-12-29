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
