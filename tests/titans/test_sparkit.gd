extends GameTest
## What makes Sparkit its card's kitten, measured on the model as the game loads it: the
## plume stands under the ear tips (the game scales a titan by its whole box, so a taller tail makes the kitten small), an
## ear's bone moves the ear and not the face, the eyes are painted ones and not a panda's patches, four whisker bolts run
## from beside the mouth out past the cheek fur, the coat says that it is fur, the attack leaps when a fight's hit lands, and a hit hurts: no smile, no calm eyes.

const ID: String = "sparkit"
## The lowest point (m) an ear's bone may own: the ears' roots.
const EAR_ROOT: float = 0.55
## The widest an eye may be, as a share of the head with its fur (the card's: 0.15; from 0.2 it looks like a panda).
const EYE_WIDEST: float = 0.19
## And the narrowest: from a fight's distance the eyes are the first thing one sees.
const EYE_NARROWEST: float = 0.12
const WHISKERS: int = 4
## How near the face's middle a whisker starts, as a share of half the head's width.
const WHISKER_ROOT: float = 0.62
## A bone owns a point when it has at least this much of its weight.
const OWNS: float = 0.5
## When a fight's plain strike and its flying move land (s): the attack must have leapt by then.
const STRIKE: float = minf(FightFx.DASH_TIME, FightFx.MOVE_TIME)
## How far a landed paw may move over the ground while the body squashes and shakes itself (m): it spreads, it does not slide.
const PAW_SPREADS: float = 0.025
## The tip of each paw's toes at rest (m).
const TOES: Dictionary[String, Vector3] = {
	"frontpaw.L": Vector3(0.10, 0.02, 0.15), "frontpaw.R": Vector3(-0.10, 0.02, 0.15),
	"hindpaw.L": Vector3(0.105, 0.02, -0.138), "hindpaw.R": Vector3(-0.105, 0.02, -0.138),
}
const FACE_SHOWS: float = 0.012  # how far a face part may sit inside its place and still be seen (m)

## The model's surfaces by material name: their mesh arrays.
var _surfaces: Dictionary[String, Array] = {}


func run() -> void:
	var model: Node3D = (load(TitanModel.path_for(ID)) as PackedScene).instantiate()
	root.add_child(model)
	await process_frame
	var mesh: MeshInstance3D = model.find_children("*", "MeshInstance3D", true, false)[0]
	var skeleton: Skeleton3D = model.find_children("*", "Skeleton3D", true, false)[0]
	for s: int in mesh.mesh.get_surface_count():
		_surfaces[mesh.mesh.surface_get_material(s).resource_name] = mesh.mesh.surface_get_arrays(s)
	var owned: Dictionary[String, PackedVector3Array] = _owned(mesh, skeleton)
	_check_tail_and_ears(owned)
	var head: AABB = _box(_points_of(owned, ["head", "ear.L", "ear.R", "crown", "cheek.L", "cheek.R"]))
	_check_eyes(head)
	_check_whiskers(head)
	var body := _material(mesh, "M_Body")
	check(body != null and body.roughness_texture != null, "the coat has its surface picture: the light lies on it as on fur")
	_check_painted_eyes(mesh)
	_check_strike(model, skeleton)
	_check_landing(model, skeleton)
	_check_faces(model, skeleton)
	_check_never_eyeless(model, skeleton)
	model.queue_free()
	await process_frame


func _check_tail_and_ears(owned: Dictionary[String, PackedVector3Array]) -> void:
	var tail: AABB = _box(_points_of(owned, ["tail.1", "tail.2", "tail.3", "tail.4"]))
	var ears: AABB = _box(_points_of(owned, ["ear.L", "ear.R"]))
	check(tail.size.y > 0.0 and ears.size.y > 0.0, "the tail and the ears could be measured")
	check(tail.end.y <= ears.end.y, "the plume (%.3f m) stands no higher than the ear tips (%.3f m)" % [tail.end.y, ears.end.y])
	check(ears.position.y >= EAR_ROOT, "an ear's bone moves the ear only, not the face (down to %.3f m)" % ears.position.y)


func _check_eyes(head: AABB) -> void:
	check(_surfaces.has(LookToon.EYE), "the eyes are painted ones, in one material")
	if not _surfaces.has(LookToon.EYE):
		return
	for side: float in [-1.0, 1.0]:
		var wide: float = _box(_on_side(LookToon.EYE, side)).size.x / head.size.x
		check(wide > EYE_NARROWEST and wide < EYE_WIDEST, "an eye is %.2f of the head's width (%.2f to %.2f)" % [wide, EYE_NARROWEST, EYE_WIDEST])


func _check_whiskers(head: AABB) -> void:
	var bolts: Array[AABB] = _pieces("M_Bolt")
	check(bolts.size() == WHISKERS, "four whisker bolts (%d)" % bolts.size())
	var half: float = head.size.x / 2.0
	for bolt: AABB in bolts:
		var near: float = minf(absf(bolt.position.x), absf(bolt.end.x))
		var far: float = maxf(absf(bolt.position.x), absf(bolt.end.x))
		check(near < half * WHISKER_ROOT, "a whisker starts beside the mouth (%.2f of the way out)" % (near / half))
		check(far > half, "a whisker ends past the cheek fur (%.3f m, the fur %.3f)" % [far, half])


## What test_titan_skin asks of a titan built on the kit: every surface painted, and eyes that blink to a line.
func _check_painted_eyes(mesh: MeshInstance3D) -> void:
	for name: String in _surfaces:
		check(_surfaces[name][Mesh.ARRAY_COLOR] != null and _material(mesh, name).vertex_color_use_as_albedo, "%s came in with its painted colours" % name)
	if not _surfaces.has(LookToon.EYE):
		return
	var look: ShaderMaterial = LookToon.toon_of(_material(mesh, LookToon.EYE))
	check(look.get_shader_parameter(&"eye") == 1.0 and look.get_shader_parameter(&"blink") == 1.0, "the eyes shine and blink")
	var eyes: Array = _surfaces[LookToon.EYE]
	var way: PackedFloat32Array = eyes[Mesh.ARRAY_TANGENT]
	var open := PackedVector3Array(eyes[Mesh.ARRAY_VERTEX])
	var shut := PackedVector3Array()
	for i: int in open.size():
		# As the shader closes it (look_titan.gdshaderinc, titan_move): along the binormal, onto the closing line.
		var up: Vector3 = (eyes[Mesh.ARRAY_NORMAL][i] as Vector3).cross(Vector3(way[i * 4], way[i * 4 + 1], way[i * 4 + 2])) * way[i * 4 + 3]
		var uv: Vector2 = eyes[Mesh.ARRAY_TEX_UV][i]
		shut.append(open[i] - up * (0.5 - uv.y - 3.0 * (uv.x - 0.5) * (uv.x - 0.5) + 0.012) * 0.92)
	check(_box(shut).size.y < 0.4 * _box(open).size.y, "the eyes close to a line (%.3f m open, %.3f shut)" % [_box(open).size.y, _box(shut).size.y])


## In a fight the hit lands STRIKE seconds after the attack starts: the kitten is most of its way forward by then.
func _check_strike(model: Node3D, skeleton: Skeleton3D) -> void:
	var player: AnimationPlayer = model.find_children("*", "AnimationPlayer", true, false)[0]
	var hips: int = skeleton.find_bone("hips")
	var rest: float = skeleton.get_bone_global_rest(hips).origin.z
	var furthest: float = 0.0
	var at_strike: float = 0.0
	player.play("attack")
	for frame: int in roundi(player.current_animation_length * 30.0) + 1:
		player.seek(frame / 30.0, true)
		var forward: float = skeleton.get_bone_global_pose(hips).origin.z - rest
		furthest = maxf(furthest, forward)
		if frame / 30.0 <= STRIKE + 0.02:
			at_strike = forward
	check(furthest > 0.03 and at_strike > 0.8 * furthest, "the leap is there when the hit lands (%.3f of %.3f m)" % [at_strike, furthest])


## Landed, from 0.37 to 0.83 s into the attack, all four paws stand: the body squashes above them and does not push them along.
func _check_landing(model: Node3D, skeleton: Skeleton3D) -> void:
	var player: AnimationPlayer = model.find_children("*", "AnimationPlayer", true, false)[0]
	player.play("attack")
	for paw: String in TOES:
		var at: int = skeleton.find_bone(paw)
		var toe: Vector3 = skeleton.get_bone_global_rest(at).affine_inverse() * TOES[paw]
		var stood := PackedVector3Array()
		for frame: int in range(11, 26):
			player.seek(frame / 30.0, true)
			var spot: Vector3 = skeleton.get_bone_global_pose(at) * toe
			stood.append(Vector3(spot.x, 0.0, spot.z))
		var moved: float = _box(stood).size.length()
		check(moved < PAW_SPREADS, "%s stands where it landed (its toes move %.3f m)" % [paw, moved])


## The faces wait inside the head on bones of their own and come forward in a move: at rest the calm one is out, just after
## a hit the hurt one is, its eyes and its smile put away.
func _check_faces(model: Node3D, skeleton: Skeleton3D) -> void:
	var player: AnimationPlayer = model.find_children("*", "AnimationPlayer", true, false)[0]
	for moment: Array in [["idle", 0.0, false], ["hit", 0.15, true], ["hit", 0.7, false]]:
		player.play(moment[0])
		player.seek(moment[1], true)
		for bone: String in ["face.eyes", "face.smile", "face.hurt", "face.mouth"]:
			var at: int = skeleton.find_bone(bone)
			check(at >= 0, "there is a bone %s" % bone)
			if at < 0:
				return
			var moved: float = (skeleton.get_bone_pose_position(at) - skeleton.get_bone_rest(at).origin).length()
			check((moved > 0.05) == moment[2], "%s at %.2f s: %s is %s (%.3f m)" % [moment[0], moment[1], bone, "moved" if moment[2] else "where it rests", moved])


## Blended in as the game does it, the hit never leaves the face without eyes: the open ones stay until the squeezed ones are out.
func _check_never_eyeless(model: Node3D, skeleton: Skeleton3D) -> void:
	var player: AnimationPlayer = model.find_children("*", "AnimationPlayer", true, false)[0]
	var eyes: int = skeleton.find_bone("face.eyes")
	var hurt: int = skeleton.find_bone("face.hurt")
	if eyes < 0 or hurt < 0:
		return  # _check_faces has said so
	player.play("hit")
	player.seek(0.3, true)
	var out: Vector3 = skeleton.get_bone_pose_position(hurt)
	player.play("idle")
	player.seek(0.4, true)
	player.play("hit", TitanModel.BLENDS["hit"])
	for frame: int in 42:
		player.advance(1.0 / 60.0)
		var open_off: float = (skeleton.get_bone_pose_position(eyes) - skeleton.get_bone_rest(eyes).origin).length()
		var hurt_off: float = (skeleton.get_bone_pose_position(hurt) - out).length()
		check(minf(open_off, hurt_off) < FACE_SHOWS, "hit, %.2f s in: a pair of eyes shows (open %.3f m in, squeezed %.3f m in)" % [(frame + 1) / 60.0, open_off, hurt_off])


## The body's points by the bone that owns them (rest pose).
func _owned(mesh: MeshInstance3D, skeleton: Skeleton3D) -> Dictionary[String, PackedVector3Array]:
	var out: Dictionary[String, PackedVector3Array] = {}
	var arrays: Array = _surfaces["M_Body"]
	var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var bones: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
	var weights: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
	var each: int = bones.size() / points.size()
	for i: int in points.size():
		for j: int in each:
			if weights[i * each + j] < OWNS:
				continue
			var bind: int = bones[i * each + j]
			var bone: String = mesh.skin.get_bind_name(bind)
			if bone.is_empty():
				bone = skeleton.get_bone_name(mesh.skin.get_bind_bone(bind))
			var list: PackedVector3Array = out.get(bone, PackedVector3Array())
			list.append(points[i])
			out[bone] = list
	return out


func _points_of(owned: Dictionary[String, PackedVector3Array], bones: Array[String]) -> PackedVector3Array:
	var out := PackedVector3Array()
	for bone: String in bones:
		out.append_array(owned.get(bone, PackedVector3Array()))
	return out


func _on_side(surface: String, side: float) -> PackedVector3Array:
	var out := PackedVector3Array()
	for p: Vector3 in (_surfaces[surface][Mesh.ARRAY_VERTEX] as PackedVector3Array):
		if p.x * side > 0.0:
			out.append(p)
	return out


func _box(points: PackedVector3Array) -> AABB:
	if points.is_empty():
		return AABB()
	var box := AABB(points[0], Vector3.ZERO)
	for p: Vector3 in points:
		box = box.expand(p)
	return box


## The boxes of a surface's connected pieces (corners at one spot count as one).
func _pieces(surface: String) -> Array[AABB]:
	var out: Array[AABB] = []
	if not _surfaces.has(surface):
		return out
	var points: PackedVector3Array = _surfaces[surface][Mesh.ARRAY_VERTEX]
	var corners: PackedInt32Array = _surfaces[surface][Mesh.ARRAY_INDEX]
	var first: Dictionary[Vector3i, int] = {}
	var parent: PackedInt32Array = []
	for i: int in points.size():
		var key := Vector3i((points[i] * 20000.0).round())
		parent.append(first.get_or_add(key, i))
	for t: int in range(0, corners.size(), 3):
		for j: int in [1, 2]:
			var a: int = _top(parent, corners[t])
			var b: int = _top(parent, corners[t + j])
			parent[b] = a
	var boxes: Dictionary[int, AABB] = {}
	for i: int in points.size():
		var top: int = _top(parent, i)
		boxes[top] = boxes[top].expand(points[i]) if boxes.has(top) else AABB(points[i], Vector3.ZERO)
	out.assign(boxes.values())
	return out


func _top(parent: PackedInt32Array, i: int) -> int:
	while parent[i] != i:
		i = parent[i]
	return i


func _material(mesh: MeshInstance3D, name: String) -> BaseMaterial3D:
	for s: int in mesh.mesh.get_surface_count():
		if mesh.mesh.surface_get_material(s).resource_name == name:
			return mesh.mesh.surface_get_material(s) as BaseMaterial3D
	return null
