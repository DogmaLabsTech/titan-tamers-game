extends "res://tests/titans/test_titan_motion.gd"
## The shortest blend with which a titan's attack and hit start out of its swaying idle without a snap, by the limits of
## test_titan_motion.gd (JOIN_EXCESS...). Run it after a titan's moves or idle changed (every titan without ids):
##   godot --headless --audio-driver Dummy --path . --script tests/titans/measure_blends.gd -- pebblump,bubbo
## A line per move: the blend it has now (TitanModel.blend_of), the shortest it needs, and for each time tried how much more a bone turns
## (degrees), moves (cm) and grows in a frame than the move alone. A titan that no longer needs its line in TitanModel.SLOWER loses it;
## one that newly snaps at TitanModel.BLENDS gets one.

const TRIED: Array[float] = [0.06, 0.08, 0.1, 0.12, 0.15, 0.18, 0.21, 0.25, 0.3]


func run() -> void:
	var asked: PackedStringArray = OS.get_cmdline_user_args()
	var ids: PackedStringArray = asked[0].split(",") if not asked.is_empty() else PackedStringArray()
	if ids.is_empty():
		for file: String in DirAccess.get_files_at(LookToon.TITANS):
			if file.get_extension() == "glb":
				ids.append(file.get_basename())
	for id: String in ids:
		var titan := TitanModel.new()
		root.add_child(titan)
		check(titan.load_titan(id) == OK, "%s has a model" % id)
		for move: String in TitanModel.BLENDS:
			if titan.animation_player() != null and titan.animation_player().has_animation(move):
				_measure(titan, id, move)
		titan.free()


func _measure(titan: TitanModel, id: String, move: String) -> void:
	var player: AnimationPlayer = titan.animation_player()
	var skeleton: Skeleton3D = titan.find_children("*", "Skeleton3D", true, false)[0]
	var own: Vector3 = _own_speed(player, skeleton, move, 0.0, 6)
	var least: float = -1.0
	var line: String = ""
	for blend: float in TRIED:
		var over := Vector3.ZERO
		for wait: float in IDLE_BEFORE:
			player.stop()
			player.play(TitanModel.IDLE)
			player.seek(0.0, true)
			player.advance(wait)
			var before: Array = _pose(skeleton)
			player.play(move, blend)
			for i: int in 6:
				player.advance(STEP)
				var now: Array = _pose(skeleton)
				over = over.max(_changed(before, now) - own)
				before = now
		var good: bool = over.x <= JOIN_EXCESS and over.y <= JOIN_EXCESS_MOVE and over.z <= JOIN_EXCESS_SCALE
		if good and least < 0.0:
			least = blend
		line += "  %.2f%s %.1f/%.1f/%.3f" % [blend, "" if good else " SNAPS", over.x, over.y * 100.0, over.z]
	print("%s %s: has %.2f, shortest without a snap %s |%s" % [id, move, TitanModel.blend_of(move, id), "%.2f" % least if least >= 0.0 else "none", line])
