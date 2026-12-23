extends "res://tests/titans/test_fire_family.gd"
## The water family in 3D (Driplet, Splashfin, Tsunamaw, Frostnip and Frostfang):
## each has a model with idle, attack, hit and walk; each stage of the two water lines (Driplet to
## Splashfin to Tsunamaw, Frostnip to Frostfang) stands at least STAGE_GROWTH times as tall as the
## stage before it; and, as the titans with models, none goes below the ground in any frame and no bone
## snaps when a move starts or idle comes back (test_titan_motion.gd's checks).

const WATER: Array[String] = ["driplet", "splashfin", "tsunamaw", "frostnip", "frostfang"]
## The water lines' steps, each [from, to].
const WATER_STEPS: Array = [["driplet", "splashfin"], ["splashfin", "tsunamaw"], ["frostnip", "frostfang"]]
## The ones whose skin glows (Driplet's light pooling in the water).
const WATER_GLOWING: Array[String] = ["driplet"]


func run() -> void:
	var heights := {}
	for id: String in WATER:
		check(TitanModel.has_model(id), "%s has a model" % id)
		if TitanModel.has_model(id):
			heights[id] = await _check_family_member(id)
	_check_water_stages(heights)
	for id: String in WATER:
		if TitanModel.has_model(id):
			await _check_ground(id)
			for move: String in ["attack", "hit", "walk"]:
				for idle_time: float in IDLE_BEFORE:
					await _check_joins(id, move, idle_time)


## Each water step is one data/titans.json evolution, and its stage is STAGE_GROWTH times taller.
func _check_water_stages(heights: Dictionary) -> void:
	var evolves := {}
	for titan: Dictionary in _titans():
		evolves[titan.get("id", "")] = titan.get("evolves_to", "")
	var measured := 0
	for step: Array in WATER_STEPS:
		var from: String = step[0]
		var to: String = step[1]
		check(evolves.get(from, "") == to, "%s evolves to %s in data/titans.json" % [from, to])
		if heights.has(from) and heights.has(to):
			measured += 1
			check(heights[to] >= heights[from] * STAGE_GROWTH,
				"%s (%.2f m) stands at least %.1fx as tall as %s (%.2f m), the stage before it" % [to, heights[to], STAGE_GROWTH, from, heights[from]])
	check(measured == WATER_STEPS.size(), "all %d water evolution steps were measured (%d)" % [WATER_STEPS.size(), measured])


## This family's glowing titans, for test_fire_family's member check.
func _glowing() -> Array[String]:
	return WATER_GLOWING
