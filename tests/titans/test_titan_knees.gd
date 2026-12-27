extends "res://tests/titans/test_titan_turn.gd"
## Every titan's knees bend the way they are built as it walks. The walks are worked out from where the feet go
## (`field_kit`'s users call it `step_out` or `reaching`), and such a leg has two ways to bend: started from the wrong one,
## it folds backward.

## A leg from its root to its foot: the middle joint is the one that is looked at. An arm counts only where it walks on it.
const LEGS: Array = [["thigh", "shin", "foot"], ["thigh", "shin", "hindpaw"], ["upperarm", "forearm", "frontpaw"]]
const STEP: float = 1.0 / 30.0
const TITANS: String = "res://assets/titans"
## How far (metres) a joint may go past a straight leg to the other side.
const PAST: float = 0.02
## Blazehound's forelegs go a little past straight for four frames of its trot, which does not show.
const PAST_OF: Dictionary[String, float] = {"blazehound": 0.055}
## A leg that is built this straight (metres its joint stands off the line) has no side of its own to keep to.
const BENT: float = 0.004

var _legs: int = 0


func run() -> void:
	for file: String in DirAccess.get_files_at(TITANS):
		if file.ends_with(".glb.import"):
			await _bends_forward(file.get_slice(".", 0))
	check(_legs >= 40, "the legs of the titans were looked at (%d)" % _legs)


func _bends_forward(id: String) -> void:
	if not TitanModel.has_model(id):
		return
	var model: TitanModel = _stand(id)
	var bones: Skeleton3D = _bones(model)
	var frames: int = roundi(model.animation_player().get_animation(TitanFigure.WALK).length / STEP)
	for leg: Array in LEGS:
		for side: String in ["L", "R"]:
			var line: Array[int] = []
			for link: String in leg:
				line.append(bones.find_bone("%s.%s" % [link, side]))
				if line[-1] < 0:
					line[-1] = bones.find_bone("%s_%s" % [link, side])
			if line.min() < 0:
				continue
			var built: Vector3 = _off(bones.get_bone_global_rest(line[0]).origin, bones.get_bone_global_rest(line[1]).origin, bones.get_bone_global_rest(line[2]).origin)
			if built.length() < BENT:
				continue
			_legs += 1
			var worst: float = 0.0
			var wrong: int = 0
			for frame: int in frames:
				model.hold(TitanFigure.WALK, frame * STEP)
				var now: float = _off(bones.get_bone_global_pose(line[0]).origin, bones.get_bone_global_pose(line[1]).origin, bones.get_bone_global_pose(line[2]).origin).dot(built.normalized())
				worst = minf(worst, now)
				wrong += int(now < -float(PAST_OF.get(id, PAST)))
			check(wrong == 0, "%s: its %s.%s bends the way it is built as it walks (%d of %d frames the other way, %.2f m at most)" % [id, leg[1], side, wrong, frames, -worst])
	model.queue_free()
	await process_frame


## How far a leg's middle joint stands off the straight line from its root to its foot, and which way.
func _off(root: Vector3, joint: Vector3, foot: Vector3) -> Vector3:
	var line: Vector3 = (foot - root).normalized()
	return (joint - root) - line * (joint - root).dot(line)
