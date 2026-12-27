extends GameTest
## Every titan moves in the game as it was built: in every frame of every move each bone of the imported scene is where its GLB has it, and turned as there.
## Godot's animation optimizer (on for a fresh import) leaves out keys and moves feet by up to 53 mm and other parts by up to 38 mm;
## tests/titans/import_titan.py <id> switches it off.

## How far a bone may be from the GLB's (m): 2 mm, for feet, tails and everything else.
const NEAR: float = 0.002
## Two spots 10 cm from a bone: with both in place the bone is turned right too.
const REACHES: Array[Vector3] = [Vector3(0.0, 0.1, 0.0), Vector3(0.1, 0.0, 0.0)]


func run() -> void:
	for file: String in DirAccess.get_files_at(LookToon.TITANS):
		if file.get_extension() == "glb":
			await _check_titan(file.get_basename())


func _check_titan(id: String) -> void:
	var state := GLTFState.new()
	state.handle_binary_image = GLTFState.HANDLE_BINARY_DISCARD_TEXTURES
	var document := GLTFDocument.new()
	check(document.append_from_file(ProjectSettings.globalize_path(TitanModel.path_for(id)), state) == OK, "%s: its GLB can be read" % id)
	var built: Node = document.generate_scene(state, 30.0)
	var shown: Node = (load(TitanModel.path_for(id)) as PackedScene).instantiate()
	root.add_child(built)
	root.add_child(shown)
	await process_frame
	var players: Array[AnimationPlayer] = []
	var skeletons: Array[Skeleton3D] = []
	for model: Node in [built, shown]:
		players.append(model.find_children("*", "AnimationPlayer", true, false)[0])
		skeletons.append(model.find_children("*", "Skeleton3D", true, false)[0])
	for clip: StringName in players[0].get_animation_list():
		check(players[1].has_animation(clip), "%s has %s in the game" % [id, clip])
		var most: float = 0.0
		var where: String = ""
		# The GLB leaves out the bones a move holds still: read by itself, they start from rest. The game's one goes on from the move before.
		skeletons[0].reset_bone_poses()
		for player: AnimationPlayer in players:
			player.play(clip)
		for i: int in roundi(players[0].get_animation(clip).length * 30.0) + 1:
			for player: AnimationPlayer in players:
				player.seek(i / 30.0, true)
			for bone: int in skeletons[0].get_bone_count():
				var name: String = skeletons[0].get_bone_name(bone)
				var wanted: Transform3D = skeletons[0].get_bone_global_pose(bone)
				var got: Transform3D = skeletons[1].get_bone_global_pose(skeletons[1].find_bone(name))
				var gap: float = wanted.origin.distance_to(got.origin)
				for reach: Vector3 in REACHES:  # and the skin round it: a jaw or an ear's tip turns without moving
					gap = maxf(gap, (wanted * reach).distance_to(got * reach))
				if gap > most:
					most = gap
					where = "%s at frame %d" % [name, i]
		check(most <= NEAR, "%s %s: the game's bones are where the GLB has them (%.1f mm off: %s); run tests/titans/import_titan.py %s" % [id, clip, most * 1000.0, where, id])
	built.free()
	shown.free()
