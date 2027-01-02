extends GameTest
## The townsfolk (scripts/story/blender/build_folk.py, assets/story/folk): one skinned mesh each on the people's bones, with
## the people's clips and shapes, dressed by PeoplePaint and alive with PersonLife; a slimmer copy throws their shadow, and they
## get simpler with distance.

const DIR: String = "res://assets/story/folk/"
const FOLK: Array[String] = ["girl", "bob_girl", "puffs_girl", "waves_girl", "braids_girl", "boy", "curls_boy", "crop_boy", "curtains_boy", "cap_boy",
		"bun_lady", "short_lady", "wave_lady", "beard_man", "neat_man", "snow_grandpa", "knit_grandpa", "bun_granny", "curl_granny",
		"hazel", "marlo", "bram", "wren", "sol", "healer", "benny"]
const CLIPS: Array[String] = ["idle", "fidget", "talk", "wave", "walk"]
const SHAPES: Array[StringName] = [&"blink", &"talk", &"smile"]
const BONES: Array[String] = ["root", "hips", "spine", "chest", "neck", "head", "upper_arm.L", "forearm.L", "hand.L", "upper_arm.R", "forearm.R", "hand.R", "thigh.L", "shin.L", "foot.L", "thigh.R", "shin.R", "foot.R"]
const MOST_TRIANGLES: int = 31000
const MOST_IN_SHADOW: int = 6000
## Across a street (the last level of detail) hardly any are left.
const MOST_FAR: int = 3000


func run() -> void:
	for who: String in FOLK:
		is_a_person(who)
	await they_live()


func is_a_person(who: String) -> void:
	var packed := load(DIR + who + ".glb") as PackedScene
	check(packed != null, "%s loads" % who)
	if packed == null:
		return
	var model := packed.instantiate() as Node3D
	root.add_child(model)
	var body: MeshInstance3D
	var shadow: MeshInstance3D
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		var one := node as MeshInstance3D
		if one.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
			shadow = one
		else:
			body = one
	check(body != null and body.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF and shadow != null, "%s has a body and a copy that throws its shadow" % who)
	if body == null or shadow == null:
		model.free()
		return
	check(PeoplePaint.meshes_of(model).size() == 1 and PeoplePaint.meshes_of(model)[0] == body, "%s's clothes go on the body alone" % who)
	var box: AABB = body.global_transform * body.get_aabb()
	check(box.end.y > 1.4 and box.end.y < 1.95 and absf(box.position.y) < 0.02, "%s stands on the ground, their height (%.2f to %.2f m)" % [who, box.position.y, box.end.y])
	var source: Dictionary = PeoplePaint._source(body.mesh)
	if source.has("runs"):
		wears_things(who, body.mesh)
	else:
		check(triangles_of(body) <= MOST_TRIANGLES, "%s keeps the budget (%d triangles)" % [who, triangles_of(body)])
	check(triangles_of(shadow) <= MOST_IN_SHADOW, "%s's shadow too (%d)" % [who, triangles_of(shadow)])
	var fewest: int = triangles_of(body)
	for far: float in source["lods"]:
		var drawn: PackedInt32Array = source["lods"][far]
		if source.has("runs"):
			drawn = PeoplePaint._worn_of(drawn, source["lod_runs"][far], [])
		fewest = mini(fewest, drawn.size() / 3)
	check(fewest <= MOST_FAR, "%s gets simple far away (%d triangles)" % [who, fewest])
	var paint := body.mesh.surface_get_material(0) as BaseMaterial3D
	check(paint != null and paint.albedo_texture != null and paint.normal_enabled and paint.vertex_color_use_as_albedo, "%s is painted, times their colours" % who)
	for picture: Texture2D in [paint.albedo_texture, paint.normal_texture]:
		var path: String = picture.resource_path
		var how := ConfigFile.new()
		check(how.load(path + ".import") == OK and how.get_value("params", "compress/mode") == 2 and how.get_value("params", "mipmaps/generate") == true, "%s is kept small in memory, with mipmaps" % path.get_file())
	check(paint.cull_mode == BaseMaterial3D.CULL_BACK, "%s takes the toon light (one-sided)" % who)
	LookToon.apply(model)
	var drawn := body.get_surface_override_material(0) as ShaderMaterial
	check(drawn != null and drawn.shader.resource_path == LookToon.PERSON_SHADER, "and is drawn with it, the way skin, hair and cloth take light")
	for shape: StringName in SHAPES:
		check(body.find_blend_shape_by_name(shape) >= 0, "%s has the face %s" % [who, shape])
	var bones := model.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
	for bone: String in BONES:
		check(bones.find_bone(bone) >= 0, "%s has the bone %s" % [who, bone])
	var player := model.find_children("*", "AnimationPlayer", true, false)[0] as AnimationPlayer
	for clip: String in CLIPS:
		check(player.has_animation(clip), "%s has the clip %s" % [who, clip])
	var toes: Vector3 = bones.global_transform.basis * bones.get_bone_global_rest(bones.find_bone("foot.L")).basis.y
	check(toes.z < 0.0, "%s faces the people's way" % who)
	var parts: Dictionary = {}
	for part: int in PeoplePaint.parts_of(body.mesh):
		parts[PeoplePaint.PARTS[part]] = true
	check(["skin", "hair", "top", "shoes", "brow"].all(func(part: String) -> bool: return parts.has(part)), "%s's points say which part they are (%s)" % [who, parts.keys()])
	model.free()


## The things to choose from: each one's triangles lie together (PeoplePaint reads them so), and whatever is given to
## somebody in the game is there and keeps the budget.
func wears_things(who: String, mesh: Mesh) -> void:
	var indices: PackedInt32Array = mesh.surface_get_arrays(0)[Mesh.ARRAY_INDEX]
	var colours: PackedColorArray = mesh.surface_get_arrays(0)[Mesh.ARRAY_COLOR]
	var runs: Array[Array] = PeoplePaint._source(mesh)["runs"]
	var together: bool = true
	for run: Array in runs:
		for i: int in range(run[1], run[2], 3):
			together = together and colours[indices[i]].a8 / PeoplePaint.CHOICE_STEP == run[0]
	check(together and runs[-1][2] == indices.size(), "each thing of %s's keeps its triangles together" % who)
	var given: Array = [[]]
	for look: Array in PeopleLooks.LOOKS.values():
		if look[0] == who:
			given.append(look[4].get(PeoplePaint.WEARS, []))
	for place: String in TownFolk.PAIRS:
		for pair: Array in TownFolk.PAIRS[place]:
			for one: Array in [pair[2], pair[3]]:
				if one[0] == who:
					given.append(one[4].get(PeoplePaint.WEARS, []))
	var offered: Array[String] = PeoplePaint.offers(mesh)
	for wears: Array in given:
		check(wears.all(func(thing: String) -> bool: return thing in offered), "%s has %s to wear (%s)" % [who, wears, offered])
		var drawn: int = PeoplePaint._worn_of(indices, runs, wears).size() / 3
		check(drawn <= MOST_TRIANGLES, "%s with %s keeps the budget (%d triangles)" % [who, wears, drawn])


func triangles_of(mesh: MeshInstance3D) -> int:
	return (mesh.mesh.surface_get_arrays(0)[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3


func they_live() -> void:
	var world := Node3D.new()
	root.add_child(world)
	var camera := Camera3D.new()
	world.add_child(camera)
	camera.position = Vector3(0.0, 1.5, -4.0)
	camera.make_current()
	var girl := (load(DIR + "girl.glb") as PackedScene).instantiate() as Node3D
	world.add_child(girl)
	LookToon.apply(girl)
	PeoplePaint.dress(girl, {"hair": Color("2a1f1f"), "top": Color("3f7fb8")})
	var life: PersonLife = PersonLife.give(girl)
	await wait_frames(3)
	check(life != null and life.player != null and life.player.is_playing(), "she is alive")
	if life == null:
		world.free()
		return
	check(life.mesh != null and life.mesh.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, "her own face blinks, not her shadow's")
	life._blink_in = 0.0
	var shut: float = 0.0
	for i: int in 40:
		await process_frame
		shut = maxf(shut, life.mesh.get_blend_shape_value(life._blink))
	check(shut > 0.5, "she blinks (%.2f)" % shut)
	var body: MeshInstance3D = PeoplePaint.meshes_of(girl)[0]
	var dressed: PackedColorArray = body.mesh.surface_get_arrays(0)[Mesh.ARRAY_COLOR]
	var own: PackedColorArray = (body.get_meta(PeoplePaint.OWN_MESH) as Mesh).surface_get_arrays(0)[Mesh.ARRAY_COLOR]
	var parts: PackedByteArray = PeoplePaint.parts_of(body.get_meta(PeoplePaint.OWN_MESH))
	var skin_kept: bool = true
	var hair_dark: bool = true
	for i: int in dressed.size():
		match PeoplePaint.PARTS[parts[i]]:
			"skin": skin_kept = skin_kept and dressed[i].is_equal_approx(own[i])
			"hair": hair_dark = hair_dark and dressed[i].get_luminance() < own[i].get_luminance()
	check(skin_kept and hair_dark, "another hair colour goes on, her skin stays")
	world.free()
