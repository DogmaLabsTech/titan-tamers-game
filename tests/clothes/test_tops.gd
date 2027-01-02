extends GameTest
## The shop's hoodies and jackets on the hero (TopFit), on the model by itself:
## - each goes on over his shirt, on his own bones and with all his shapes, and comes off again without a trace;
## - what it covers of the shirt is left out, what shows at the neck stays, in the colour the shirt has;
## - it goes with every hat, whichever was put on first, and with or without it he keeps his face as it was;
## - its colours are the same top with another picture;
## - it follows every move: no point of it is left behind or torn off;
## - his shadow wears it too, and putting it on once more takes no time.

const MODEL: String = "res://assets/story/tamer/tamer.glb"
## However he moves, the top stays this close to where his shirt was (metres; the hood lies on the pack).
const NEAR: float = 0.12
## Putting on what was on him before (ms, on a busy machine).
const AGAIN: float = 12.0

var kid: Node3D
var body: MeshInstance3D
var sk: Skeleton3D
var player: AnimationPlayer


func run() -> void:
	kid = (load(MODEL) as PackedScene).instantiate() as Node3D
	root.add_child(kid)
	LookToon.apply(kid)
	sk = kid.find_child("Skeleton3D", true, false) as Skeleton3D
	body = HatFit._body(kid)
	player = kid.find_children("*", "AnimationPlayer", true, false)[0] as AnimationPlayer
	player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	await wait_frames(2)
	var own: Mesh = body.mesh
	var look: Material = body.get_surface_override_material(0)
	Tamer.cheap_shadow(sk)
	var shadow := body.get_node("../%s_shadow" % body.name) as MeshInstance3D
	var wares: Array[String] = ClothesList.on_shelf("top")
	check(wares.size() == 6, "six hoodies and jackets are on the shelf (%d)" % wares.size())
	var pictures: Array[Texture2D] = []
	for ware: String in wares:
		HeroClothes.dress(kid, {"top": ware, "shirt": "shirt-sea"} as Dictionary[String, String])
		var top: String = ClothesList.top(ware)
		check(TopFit.worn_by(kid) == top and body.mesh != own and body.mesh.get_surface_count() == 2, "%s goes on" % ware)
		if body.mesh.get_surface_count() != 2:
			continue
		check(body.get_blend_shape_count() == (own as ArrayMesh).get_blend_shape_count(), "%s keeps all his shapes" % ware)
		check(body.get_surface_override_material(0) == look and (look as ShaderMaterial).get_shader_parameter(&"dyed_a").x == 1.0, "%s: the shirt under it keeps its color" % ware)
		var paint := body.get_surface_override_material(1) as ShaderMaterial
		var picture: Texture2D = paint.get_shader_parameter(&"albedo_texture") as Texture2D if paint != null else null
		check(picture != null and not pictures.has(picture), "%s has a picture of its own" % ware)
		pictures.append(picture)
		check(shadow.mesh == body.mesh, "%s: his shadow wears it" % ware)
		var left: int = _corners(body.mesh, 0)
		check(left < _corners(own, 0) - 3000 and left > _corners(own, 0) / 2, "%s hides the shirt under it (%d of %d corners left)" % [ware, left, _corners(own, 0)])
	with_hats()
	for top: String in ["trail-hoodie", "star-jacket"]:
		check(TopFit.colours(top).size() == 2, "%s comes in two more colours" % top)
		TopFit.outfit(kid, "", top)
		follows(top)
	HeroClothes.dress(kid, {} as Dictionary[String, String])
	check(body.mesh == own and shadow.mesh == own and body.get_surface_override_material(0) == look and sk.get_node_or_null(NodePath(TopFit.NODE)) == null, "taken off, nothing is left of it")


func _corners(mesh: Mesh, surface: int) -> int:
	return (mesh.surface_get_arrays(surface)[Mesh.ARRAY_INDEX] as PackedInt32Array).size()


func with_hats() -> void:
	var slowest: float = 0.0
	var slowest_new: float = 0.0
	for hat: String in ClothesList.on_shelf("hat"):
		HeroClothes.dress(kid, {} as Dictionary[String, String])
		HeroClothes.dress(kid, {"hat": hat} as Dictionary[String, String])
		var tucked: Mesh = body.mesh
		var blink: int = body.find_blend_shape_by_name(&"blink")
		body.set_blend_shape_value(blink, 0.4)
		var t: int = Time.get_ticks_usec()
		HeroClothes.dress(kid, {"hat": hat, "top": "hoodie-teal"} as Dictionary[String, String])
		slowest_new = maxf(slowest_new, (Time.get_ticks_usec() - t) / 1000.0)
		var both: Mesh = body.mesh
		check(HatFit.worn_by(kid) == hat and TopFit.worn_by(kid) == "trail-hoodie--teal" and is_equal_approx(body.get_blend_shape_value(blink), 0.4), "%s and a hoodie, his face as it was" % hat)
		HeroClothes.dress(kid, {"top": "hoodie-teal"} as Dictionary[String, String])
		check(HatFit.worn_by(kid).is_empty() and TopFit.worn_by(kid) == "trail-hoodie--teal", "without %s the hoodie stays" % hat)
		t = Time.get_ticks_usec()
		HeroClothes.dress(kid, {"top": "hoodie-teal", "hat": hat} as Dictionary[String, String])
		slowest = maxf(slowest, (Time.get_ticks_usec() - t) / 1000.0)
		check(body.mesh == both, "%s over the hoodie is the same as the hoodie under it" % hat)
		HeroClothes.dress(kid, {"hat": hat} as Dictionary[String, String])
		check(body.mesh == tucked, "%s stays when the hoodie comes off" % hat)
		body.set_blend_shape_value(blink, 0.0)
	print("a top with a new hat: %.1f ms at most; again: %.1f ms" % [slowest_new, slowest])
	check(slowest < AGAIN, "what he had on before goes on at once (%.1f ms)" % slowest)
	HeroClothes.dress(kid, {} as Dictionary[String, String])


## In every move each point of the top is near the spot of his own that was closest at rest.
func follows(top: String) -> void:
	var cloth: Array = body.mesh.surface_get_arrays(1)
	var his: Array = body.mesh.surface_get_arrays(0)
	var binds: Array[Transform3D] = []
	var of_bone := PackedInt32Array()
	for b: int in body.skin.get_bind_count():
		of_bone.append(sk.find_bone(body.skin.get_bind_name(b)) if body.skin.get_bind_name(b) != &"" else body.skin.get_bind_bone(b))
		binds.append(body.skin.get_bind_pose(b))
	var near := PackedInt32Array()  # for some of the top's points the closest of his at rest
	var some := PackedInt32Array()
	var tops: PackedVector3Array = cloth[Mesh.ARRAY_VERTEX]
	var points: PackedVector3Array = his[Mesh.ARRAY_VERTEX]
	var held: PackedInt32Array = _held_by(his)
	var held_top: PackedInt32Array = _held_by(cloth)
	for i: int in range(0, tops.size(), 37):
		var best: int = -1
		for k: int in points.size():  # (on the same bone: a sleeve hangs close by his side)
			if held[k] == held_top[i] and (best < 0 or points[k].distance_squared_to(tops[i]) < points[best].distance_squared_to(tops[i])):
				best = k
		some.append(i)
		near.append(best)
	var worst: float = 0.0
	var at: String = ""
	for move: StringName in player.get_animation_list():
		if move == &"RESET":
			continue
		player.play(move)
		for part: int in 5:
			player.seek(player.get_animation(move).length * part / 4.0, true)
			var now: Array[Transform3D] = []
			for b: int in binds.size():
				now.append(sk.get_bone_global_pose(of_bone[b]) * binds[b])
			for i: int in some.size():
				var gone: float = _spot(cloth, some[i], now).distance_to(_spot(his, near[i], now))
				if gone > worst:
					worst = gone
					at = "%s, %d of 4, near %s" % [move, part, tops[some[i]]]
	player.play(&"idle")
	player.seek(0.0, true)
	print("%s: never more than %.0f mm from him (%s)" % [top, worst * 1000.0, at])
	check(worst < NEAR, "%s: %.0f mm away from him (%s)" % [top, worst * 1000.0, at])


func _spot(of: Array, i: int, now: Array[Transform3D]) -> Vector3:
	var bones: PackedInt32Array = of[Mesh.ARRAY_BONES]
	var weights: PackedFloat32Array = of[Mesh.ARRAY_WEIGHTS]
	var per: int = bones.size() / (of[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
	var out := Vector3.ZERO
	for k: int in per:
		if weights[i * per + k] > 0.0:
			out += now[bones[i * per + k]] * (of[Mesh.ARRAY_VERTEX] as PackedVector3Array)[i] * weights[i * per + k]
	return out


## Which bone holds each point most.
func _held_by(of: Array) -> PackedInt32Array:
	var bones: PackedInt32Array = of[Mesh.ARRAY_BONES]
	var weights: PackedFloat32Array = of[Mesh.ARRAY_WEIGHTS]
	var points: int = (of[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
	var per: int = bones.size() / points
	var out := PackedInt32Array()
	for i: int in points:
		var most: int = i * per
		for k: int in per:
			if weights[i * per + k] > weights[most]:
				most = i * per + k
		out.append(bones[most])
	return out
