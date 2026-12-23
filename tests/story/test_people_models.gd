extends GameTest
## The people of the story (scripts/story/blender/build_people.py, PeopleLooks, PeoplePaint, PersonLife): each
## model is one skinned mesh with one material on the tamer's bones, with its clips and its blink; every person in
## the data has a look of their own; colours change only the parts they are for; hats hold the hair down; people
## blink, look at the tamer and wave.

const MODELS: Array[String] = ["boy", "tinkerer", "girl", "explorer", "man", "woman", "grandpa", "grandma"]
const KEEPERS: Array[String] = ["res://assets/story/buildings/medical/healer.glb", "res://assets/story/buildings/gym/leader.glb"]
const CLIPS: Array[String] = ["idle", "fidget", "talk", "wave", "walk"]
const BONES: Array[String] = ["root", "hips", "spine", "chest", "neck", "head", "upper_arm.L", "forearm.L", "hand.L", "upper_arm.R", "forearm.R", "hand.R", "thigh.L", "shin.L", "foot.L", "thigh.R", "shin.R", "foot.R"]
const MOST_TRIANGLES: int = 18000
## The parts every person has.
const EVERYONE: Array[String] = ["skin", "hair", "top", "bottom"]


func run() -> void:
	for model: String in MODELS:
		is_a_person(PeopleLooks.path_of(model), -1.0)
	for path: String in KEEPERS:
		is_a_person(path, 1.0)
	everyone_has_a_look()
	colours_stay_in_their_parts()
	hats_hold_the_hair()
	await they_live()


func is_a_person(path: String, front: float) -> void:
	var what: String = path.get_file()
	var packed: PackedScene = load(path) as PackedScene
	check(packed != null, "%s loads" % what)
	if packed == null:
		return
	var model: Node3D = packed.instantiate() as Node3D
	root.add_child(model)
	var meshes: Array[Node] = model.find_children("*", "MeshInstance3D", true, false)
	check(meshes.size() == 1 and PeoplePaint.meshes_of(model).size() == 1, "%s is one mesh that can be dressed (%d)" % [what, meshes.size()])
	var body := meshes[0] as MeshInstance3D
	var box: AABB = body.global_transform * body.get_aabb()
	check(box.end.y > 1.4 and box.end.y < 2.0 and absf(box.position.y) < 0.02, "%s stands on the ground, person-sized (%.2f to %.2f m)" % [what, box.position.y, box.end.y])
	var arrays: Array = body.mesh.surface_get_arrays(0)
	var triangles: int = (arrays[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
	check(triangles <= MOST_TRIANGLES, "%s keeps its budget (%d triangles)" % [what, triangles])
	var paint: BaseMaterial3D = body.mesh.surface_get_material(0) as BaseMaterial3D
	check(paint != null and paint.albedo_texture != null and paint.vertex_color_use_as_albedo, "%s is painted, times its colours" % what)
	check(body.find_blend_shape_by_name(&"blink") >= 0 and body.find_blend_shape_by_name(&"talk") >= 0, "%s can blink and move its mouth" % what)
	var bones: Skeleton3D = model.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
	for bone: String in BONES:
		check(bones.find_bone(bone) >= 0, "%s has the bone %s" % [what, bone])
	var toes: Vector3 = bones.global_transform.basis * bones.get_bone_global_rest(bones.find_bone("foot.L")).basis.y
	check(toes.z * front > 0.0, "%s faces the right way (toes %s)" % [what, toes])
	var player: AnimationPlayer = model.find_children("*", "AnimationPlayer", true, false)[0] as AnimationPlayer
	for clip: String in CLIPS:
		check(player.has_animation(clip), "%s has the clip %s" % [what, clip])
	check(absf(player.get_animation("idle").length - 4.0) < 0.05, "%s's idle takes four seconds (%.2f)" % [what, player.get_animation("idle").length])
	var seen: Dictionary = {}
	for part: int in PeoplePaint.parts_of(body.mesh):
		seen[PeoplePaint.PARTS[part]] = true
	check(EVERYONE.all(func(part: String) -> bool: return seen.has(part)), "%s's points say which part they are (%s)" % [what, seen.keys()])
	model.free()


## Every person and trainer of the chapters and gyms is in LOOKS, and no two neighbours look the same.
func everyone_has_a_look() -> void:
	var book := StoryBook.open()
	var by_place: Dictionary = {}
	for list: Dictionary in [book.people, book.trainers]:
		for id: String in list:
			var data: Dictionary = list[id]
			var model: String = str(data.get("model", "tamer"))
			if model.begins_with(StoryFigure.TITAN) or model == StoryFigure.LEADER or str(data.get("where", "")).begins_with("counter:"):
				continue
			var who: String = PeopleLooks._who(id)
			check(PeopleLooks.LOOKS.has(who), "%s has a look" % id)
			var colours: Dictionary = PeopleLooks.colours_of(id, model, Color.html(str(data.get("tint", "#ffffff"))))
			var look: String = "%s %s %s" % [PeopleLooks.model_of(id, model), colours["skin"].to_html(), colours["hair"].to_html()]
			var place: String = StoryLife.area_of(data)
			if not by_place.has(place):
				by_place[place] = {}
			check(by_place[place].get(look, who) == who, "%s and %s of %s look different" % [id, by_place[place].get(look, ""), place])
			by_place[place][look] = who
	check(PeopleLooks.model_of("zorbie", "tamer") in PeopleLooks.KIDS and PeopleLooks.model_of("zorbie", "healer") in PeopleLooks.GROWN_UPS, "a stranger gets a look for the data's model")
	check(PeopleLooks.colours_of("juno_3", "tamer", Color.RED) == PeopleLooks.colours_of("juno", "tamer", Color.RED), "Juno looks the same each time")


func colours_stay_in_their_parts() -> void:
	var figure: StoryFigure = StoryFigure.make("bramble", "tamer", Color("d02020"))
	root.add_child(figure)
	var body: MeshInstance3D = PeoplePaint.meshes_of(figure.model)[0]
	var own: Mesh = body.get_meta(PeoplePaint.OWN_MESH)
	var parts: PackedByteArray = PeoplePaint.parts_of(own)
	var before: PackedColorArray = own.surface_get_arrays(0)[Mesh.ARRAY_COLOR]
	var after: PackedColorArray = body.mesh.surface_get_arrays(0)[Mesh.ARRAY_COLOR]
	check(before.size() == after.size() and body.mesh.get_blend_shape_count() == own.get_blend_shape_count(), "a dressed person keeps every point and shape")
	var red: bool = true
	var kept: bool = true
	for i: int in after.size():
		var part: String = PeoplePaint.PARTS[parts[i]]
		if part == "top":
			red = red and after[i].r > after[i].g * 4.0
		elif part == "fixed" or part == "trim":
			kept = kept and after[i].is_equal_approx(before[i])
	check(red, "the top takes the person's colour")
	check(kept, "what is not named keeps its own")
	check(body.get_surface_override_material(0) is ShaderMaterial, "in the toon shading")
	var again: StoryFigure = StoryFigure.make("bramble", "tamer", Color("d02020"))
	check(PeoplePaint.meshes_of(again.model)[0].mesh == body.mesh, "the same clothes are one mesh")
	GymOutfit.wear(figure.model, Color.GREEN, Color.BLUE)
	check(PeoplePaint.worn(figure.model).get("top") == Color.GREEN and PeoplePaint.worn(figure.model).has("skin"), "a gym's clothes go on, the skin stays")
	GymOutfit.take_off(figure.model)
	check(body.mesh == own, "and come off")
	again.free()
	figure.free()


func hats_hold_the_hair() -> void:
	var figure: StoryFigure = StoryFigure.make("bramble", "tamer", Color.WHITE)
	root.add_child(figure)
	var body: MeshInstance3D = PeoplePaint.meshes_of(figure.model)[0]
	var bare: float = body.mesh.get_aabb().end.y
	figure.dress(1.0, "res://assets/story/props/sign.glb")
	check(body.mesh.get_aabb().end.y < bare - 0.01, "under a hat the hair lies down (%.3f, then %.3f)" % [bare, body.mesh.get_aabb().end.y])
	figure.free()


func they_live() -> void:
	var world := Node3D.new()
	root.add_child(world)
	var camera := Camera3D.new()
	world.add_child(camera)
	camera.position = Vector3(0.0, 1.5, -4.0)
	camera.make_current()
	var tamer := Node3D.new()
	tamer.name = "Tamer"
	world.add_child(tamer)
	tamer.position = Vector3(20.0, 0.0, 0.0)
	var figure: StoryFigure = StoryFigure.make("bramble", "tamer", Color.WHITE)
	world.add_child(figure)
	await wait_frames(3)
	var life: PersonLife = figure.life
	check(life != null and figure.player.is_playing(), "a person is alive")
	if life == null:
		world.free()
		return
	life._blink_in = 0.0
	var shut: float = 0.0
	for i: int in 40:
		await process_frame
		shut = maxf(shut, life.mesh.get_blend_shape_value(life._blink))
	check(shut > 0.5, "they blink (%.2f)" % shut)
	figure.play(&"idle")
	tamer.position = Vector3(1.6, 0.0, -1.6)
	life._greet_in = 0.0
	await until(func() -> bool: return figure.player.current_animation == "wave", "a wave for the tamer who comes near")
	await until(func() -> bool: return absf(life._turn) > 25.0, "their head turns to the tamer")
	check(life._turn < 0.0, "towards their side (%.0f)" % life._turn)
	tamer.position = Vector3(20.0, 0.0, 0.0)
	await until(func() -> bool: return absf(life._turn) < 5.0, "and back when they leave")
	figure.talk(true)
	check(figure.player.current_animation == "talk", "they talk with their hands")
	await until(func() -> bool: return life.mesh.get_blend_shape_value(life._mouth) > 0.4, "and move their mouth")
	figure.talk(false)
	check(figure.player.current_animation == "idle", "and rest again")
	camera.position = Vector3(0.0, 1.5, -200.0)
	await until(func() -> bool: return not life.awake, "far away they hold still")
	world.free()


func until(ready: Callable, what: String, frames: int = 400) -> void:
	for i: int in frames:
		if ready.call():
			return
		await process_frame
	check(false, what)
