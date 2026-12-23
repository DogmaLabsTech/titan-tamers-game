extends "res://tests/titans/test_fire_family.gd"
## The ladder's top titans in 3D (Rooktan, Gnashor, Skarn, Abyssa, Obsidraan and Crownadon;
## docs/titan-bar.md): each has a model with idle, attack, hit and walk; each
## stands as tall as a stage 3 titan should; the ones whose skin glows (Abyssa's spots, Obsidraan's
## cracks, Crownadon's sparkles) carry their baked glow picture; none goes below the ground in any frame
## and no bone snaps when a move starts or idle comes back (test_titan_motion.gd's checks). None of them
## is in an evolution line (all stage 3, nothing evolves into them): the test says so, and if one ever
## joins a line, test_fire_family.gd's stage-growth check measures it as soon as both stages have models.

const LADDER: Array[String] = ["rooktan", "gnashor", "skarn", "abyssa", "obsidraan", "crownadon"]
const LADDER_GLOWING: Array[String] = ["abyssa", "obsidraan", "crownadon"]
## The least a stage 3 titan may stand (model height at rest, metres): the fire family's stage 3
## titans stand about 2 m; a stage 1 titan about 0.6 m.
const STAGE3_LEAST: float = 1.8


func run() -> void:
	var stage_of := {}
	var evolves_into := {}
	for titan: Dictionary in _titans():
		stage_of[titan.get("id", "")] = int(titan.get("stage", 0))
		var to: String = titan.get("evolves_to", "")
		if to != "":
			evolves_into[to] = titan.get("id", "")
	for id: String in LADDER:
		check(stage_of.get(id, 0) == 3, "%s is a stage 3 titan" % id)
		check(not evolves_into.has(id), "nothing evolves into %s (it starts no line to measure)" % id)
		check(TitanModel.has_model(id), "%s has a model" % id)
		if not TitanModel.has_model(id):
			continue
		var height: float = await _check_family_member(id)
		check(height >= STAGE3_LEAST, "%s stands %.2f m, at least the %.1f m of a stage 3 titan" % [id, height, STAGE3_LEAST])
		await _check_ground(id)
		for move: String in ["attack", "hit", "walk"]:
			for idle_time: float in IDLE_BEFORE:
				await _check_joins(id, move, idle_time)


## The ladder's glowing titans, for test_fire_family's member check.
func _glowing() -> Array[String]:
	return LADDER_GLOWING
