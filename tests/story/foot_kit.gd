class_name FootKit
extends RefCounted
## Measures whether the tamer's feet slide on the ground (tests/story/test_tamer.gd on flat ground,
## test_motion.gd on a slope). A walking foot rolls: the heel lands, the sole goes flat, the heel
## lifts and the toes push off. So the check follows the sole's heel and toe points: whichever is
## on the ground must stay put while it is there. Not a test itself (check.sh runs only test_*.gd).

## A sole point this close to the ground under it is on the ground (metres).
const ON_GROUND: float = 0.012
## The heel and the toe of the sole from the ankle, in the model's space (it faces -z, the sole is
## ANKLE metres below the ankle): build_tamer.py's HEEL and TOE. The toe goes with the bone `toes`, which bends over the foot's ball.
const ANKLE: float = 0.1
const HEEL: Vector3 = Vector3(0.0, -ANKLE, 0.075)
const TOE: Vector3 = Vector3(0.0, -ANKLE, -0.14)


## The heel and toe of the sole of `bone` ("foot.L" or "foot.R") in the world, as posed now.
static func sole(skeleton: Skeleton3D, bone: String) -> Array[Vector3]:
	var foot: int = skeleton.find_bone(bone)
	var ankle: Vector3 = skeleton.get_bone_global_rest(foot).origin
	var out: Array[Vector3] = []
	for part: Array in [[foot, HEEL], [skeleton.find_bone(bone.replace("foot.", "toes.")), TOE]]:
		var id: int = part[0]
		out.append(skeleton.global_transform * skeleton.get_bone_global_pose(id) * (skeleton.get_bone_global_rest(id).affine_inverse() * (ankle + (part[1] as Vector3))))
	return out


## Over samples of one foot, each [heel, toe, body, heel's ground height, toe's ground height] (one
## per drawn frame), how far the heel and toe moved over the ground while on it (added up), and
## how far the body went while either was on it: Vector2(foot travel, body travel).
static func slide(samples: Array) -> Vector2:
	var foot: float = 0.0
	var body: float = 0.0
	for n: int in range(1, samples.size()):
		var before: Array = samples[n - 1]
		var now: Array = samples[n]
		var down: bool = false
		var moved: float = 0.0
		for i: int in 2:
			var was: Vector3 = before[i]
			var is_at: Vector3 = now[i]
			if was.y - float(before[3 + i]) < ON_GROUND and is_at.y - float(now[3 + i]) < ON_GROUND:
				moved = maxf(moved, Vector2(is_at.x - was.x, is_at.z - was.z).length())
				down = true
		foot += moved
		if down:
			var went: Vector3 = (now[2] as Vector3) - (before[2] as Vector3)
			body += Vector2(went.x, went.z).length()
	return Vector2(foot, body)
