extends GameTest
## How the titans with models move, as Godot plays them: no part of a titan goes below the ground in any
## frame of any move (a paw, a foot, Bubbo's belly), and (with TitanModel's blend) starting a move or
## going back to idle never snaps a bone.

## How far below the ground (metres) the posed model may reach: a little for the skin's softness.
const GROUND_TOLERANCE: float = 0.005
const STEP: float = 1.0 / 30.0
## Where a move starts or idle comes back, how much faster (degrees a frame) any bone may turn than
## the move turns it on its own there. Moves start and end on the rest pose while idle sways, so
## without TitanModel's blend a tail or fin snaps there (Bubbo's by over 15 degrees in one frame).
const JOIN_EXCESS: float = 8.0
## How long idle plays before the move starts (seconds): several points of its sway.
## Checked at every one of IDLE_BEFORE; most other titans at the first.
const JOINS_IN_FULL: Array[String] = ["diamondknite", "bubbo", "blazehound", "drageen"]
## The other titans with a time of their own (TitanModel.SLOWER): attack and hit at every one of IDLE_BEFORE, or a lost line shows in nothing.
const OWN_TIMES: Array[String] = ["abyssa", "cinderpup", "coalcub", "frostnip", "galeforce", "magmite", "pebblump", "rockcor", "rooktan", "voltjaw", "sizzlet", "snolder", "krakashell",
	"chugbug", "boilhorn", "fossiblaze", "nibula", "cometooth", "galaxodon", "lilybob"]
const IDLE_BEFORE: Array[float] = [0.4, 0.9, 1.3, 1.9, 2.4]
## Where a move starts or idle comes back, how much faster than the move on its own a bone may
## move its position (metres a frame) or scale (a frame): Bubbo's squash is scale and position.
const JOIN_EXCESS_MOVE: float = 0.01
const JOIN_EXCESS_SCALE: float = 0.02


func run() -> void:
	for id: String in ["diamondknite", "bubbo", "blazehound", "drageen"]:
		check(TitanModel.has_model(id), "%s has a model" % id)
		if TitanModel.has_model(id):
			await _check_ground(id)
	for id: String in JOINS_IN_FULL:
		if TitanModel.has_model(id):
			for move: String in ["attack", "hit", "walk"]:
				for idle_time: float in IDLE_BEFORE:
					await _check_joins(id, move, idle_time)
	for id: String in TitanModel.SLOWER:
		check(JOINS_IN_FULL.has(id) or OWN_TIMES.has(id), "%s has times of its own: they are checked at every idle time" % id)
	_check_blend_times("driplet")
	_check_eyes_held("cinderpup")
	_check_cut_again("rooktan")
	for file: String in DirAccess.get_files_at(LookToon.TITANS):
		if file.get_extension() == "glb":
			_check_cuts(file.get_basename())
			if not JOINS_IN_FULL.has(file.get_basename()):  # every other titan's own times (TitanModel.SLOWER) and the usual one
				for move: String in ["attack", "hit"]:
					for idle_time: float in (IDLE_BEFORE if OWN_TIMES.has(file.get_basename()) else IDLE_BEFORE.slice(0, 1)):
						await _check_joins(file.get_basename(), move, idle_time)


## The posed model's lowest point over every frame of every move stays above the ground.
func _check_ground(id: String) -> void:
	var model: Node3D = (load(TitanModel.path_for(id)) as PackedScene).instantiate()
	root.add_child(model)
	await process_frame  # the skin is tied to its skeleton once in the tree
	var player: AnimationPlayer = model.find_children("*", "AnimationPlayer", true, false)[0]
	var skeleton: Skeleton3D = model.find_children("*", "Skeleton3D", true, false)[0]
	var points: Array = _skinned_vertices(model, skeleton)
	for clip: StringName in player.get_animation_list():
		var anim: Animation = player.get_animation(clip)
		player.play(clip)
		var lowest := INF
		var at := 0.0
		var t := 0.0
		while t <= anim.length + 0.0001:
			player.seek(t, true)
			skeleton.force_update_all_bone_transforms()
			var y: float = _lowest(skeleton, points)
			if y < lowest:
				lowest = y
				at = t
			t += STEP
		check(lowest < INF, "%s %s: the posed mesh could be measured" % [id, clip])
		check(lowest >= -GROUND_TOLERANCE, "%s %s stays above the ground: lowest %.1f cm at frame %d" % [id, clip, lowest * 100.0, roundi(at * 30.0)])
	model.free()


## A move played through TitanModel as the game does (idle, then play_once, then idle again): the
## frames where it starts and where idle comes back turn no bone much faster than the move itself.
func _check_joins(id: String, move: String, idle_time: float) -> void:
	var titan := TitanModel.new()
	root.add_child(titan)
	titan.load_titan(id)
	var player: AnimationPlayer = titan.animation_player()
	var skeleton: Skeleton3D = titan.find_children("*", "Skeleton3D", true, false)[0]
	if player == null or not player.has_animation(move):
		titan.free()
		return
	# the move's own speed over its first and last frames (a hit may snap on purpose): allowed too
	var length: float = player.get_animation(move).length
	var own_start: Vector3 = _own_speed(player, skeleton, move, 0.0, 6)
	var own_end: Vector3 = _own_speed(player, skeleton, move, length - 8 * STEP, 8)
	player.play(TitanModel.IDLE)
	player.seek(0.0, true)
	player.advance(idle_time)
	# the ground is checked while each blend plays (the move's own, and a frame more)
	var points: Array = _skinned_vertices(titan, skeleton)
	var start_frames: int = maxi(6, ceili(TitanModel.blend_of(move, id) / STEP) + 1)
	var back_frames: int = maxi(10, 2 + ceili(TitanModel.blend_of(TitanModel.IDLE) / STEP) + 1)
	var lowest := INF
	var lowest_at := ""
	var before: Array = _pose(skeleton)
	titan.play_once(move)
	var start := Vector3.ZERO
	for i: int in start_frames:  # the move's first frames: the snap check looks at six
		player.advance(STEP)
		var now: Array = _pose(skeleton)
		if i < 6:
			start = start.max(_changed(before, now))
		before = now
		if not points.is_empty():
			var y: float = _lowest(skeleton, points)
			if y < lowest:
				lowest = y
				lowest_at = "blending in, frame %d" % (i + 1)
	var joins: Array = [["idle (%.1f s) into %s" % [idle_time, move], start, own_start]]
	if not TitanModel.LOOPS.has(move):  # a loop (walk) never blends back on its own
		player.advance(length - 8 * STEP - start_frames * STEP + 6 * STEP)
		before = _pose(skeleton)
		var back := Vector3.ZERO
		for i: int in back_frames:  # the move's last two frames, then idle blending back in
			player.advance(STEP)
			var now: Array = _pose(skeleton)
			if i < 10:  # the snap check looks at ten frames
				back = back.max(_changed(before, now))
			before = now
			if not points.is_empty() and i >= 2:
				var y: float = _lowest(skeleton, points)
				if y < lowest:
					lowest = y
					lowest_at = "idle blending back, frame %d" % (i - 1)
		check(player.current_animation == TitanModel.IDLE, "%s is back in idle after %s" % [id, move])
		joins.append(["%s back into idle" % move, back, own_end])
	# once the blend is over the model is back on its own feet: no lift, even where a loop restarts
	player.advance(length if TitanModel.LOOPS.has(move) else 1.0)
	var model: Node3D = titan.get_node(TitanModel.MODEL_NODE)
	check(model.position.y == 0.0, "%s after %s blends: not lifted (%.1f cm)" % [id, move, model.position.y * 100.0])
	if not points.is_empty():
		check(lowest < INF, "%s %s blends: the posed mesh could be measured" % [id, move])
		check(lowest >= -GROUND_TOLERANCE, "%s idle (%.1f s) into %s%s stays above the ground: lowest %.1f cm (%s)" % [id, idle_time, move, "" if TitanModel.LOOPS.has(move) else " and back", lowest * 100.0, lowest_at])
	for join: Array in joins:
		var seen: Vector3 = join[1]
		var own: Vector3 = join[2]
		check(seen.x - own.x <= JOIN_EXCESS, "%s %s: no turn snap (%.1f° a frame, the move alone %.1f°)" % [id, join[0], seen.x, own.x])
		check(seen.y - own.y <= JOIN_EXCESS_MOVE, "%s %s: no position snap (%.1f cm a frame, the move alone %.1f)" % [id, join[0], seen.y * 100.0, own.y * 100.0])
		check(seen.z - own.z <= JOIN_EXCESS_SCALE, "%s %s: no scale snap (%.3f a frame, the move alone %.3f)" % [id, join[0], seen.z, own.z])
	titan.free()


## Seconds until a move is wholly itself, no idle left in it: a strike lands about 0.3 s after the attack starts, and a hit must be
## seen at once; the walk and the way back to idle take their time.
func _check_blend_times(id: String) -> void:
	var titan := TitanModel.new()
	root.add_child(titan)
	titan.load_titan(id)
	var player: AnimationPlayer = titan.animation_player()
	var skeleton: Skeleton3D = titan.find_children("*", "Skeleton3D", true, false)[0]
	for asked: Array in [["attack", 0.12], ["hit", 0.12], ["walk", 0.3]]:
		var move: String = asked[0]
		var whole: float = asked[1]
		check(_still_mixed(titan, player, skeleton, move, whole / 2.0), "%s: %s still blends in %.2f s after its start" % [id, move, whole / 2.0])
		check(titan._blending, "%s: %s: the paws are kept up while it blends" % [id, move])
		check(not _still_mixed(titan, player, skeleton, move, whole + 1.0 / 30.0), "%s: %s is wholly itself after %.2f s" % [id, move, whole])
		check(not titan._blending, "%s: %s: nothing lifts it once it has blended in" % [id, move])
	for wait: float in [0.18, 0.31]:
		titan.play_once("attack")
		player.advance(player.get_animation("attack").length - player.current_animation_position)
		player.advance(wait)
		check(player.current_animation == TitanModel.IDLE and titan._blending == (wait < 0.3), "%s: idle %s %.2f s after an attack" % [id, "still blends back" if wait < 0.3 else "is back", wait])
	titan.free()


## True when `move`, started by play_once out of a swaying idle, is not yet the move's own pose `at` seconds in. Only the bones
## it moves count: the others keep what idle left them.
func _still_mixed(titan: TitanModel, player: AnimationPlayer, skeleton: Skeleton3D, move: String, at: float) -> bool:
	player.stop()
	player.play(move)
	player.seek(roundi(at * 60.0) / 60.0, true)
	var own: Array = _pose(skeleton)
	player.stop()
	player.play(TitanModel.IDLE)
	player.seek(0.9, true)
	titan.play_once(move)
	for i: int in roundi(at * 60.0):  # as the game does: the mixer shares out the old and the new move a frame late
		player.advance(1.0 / 60.0)
	var now: Array = _pose(skeleton)
	var clip: Animation = player.get_animation(move)
	var most: float = 0.0
	for t: int in clip.get_track_count():
		var bone: int = skeleton.find_bone(clip.track_get_path(t).get_concatenated_subnames())
		if bone >= 0 and clip.track_get_type(t) == Animation.TYPE_ROTATION_3D:
			most = maxf(most, rad_to_deg((own[bone][0] as Quaternion).angle_to(now[bone][0])))
	return most > 0.1


## A move that cuts another one short (a hit in the middle of an attack) comes in from the pose of that moment: no bone goes much faster
## than it does somewhere in the two moves, and a loose part in the air (Driplet's drops) is never pulled across it. It ends as the move's own pose.
func _check_cuts(id: String) -> void:
	var titan := TitanModel.new()
	root.add_child(titan)
	titan.load_titan(id)
	var player: AnimationPlayer = titan.animation_player()
	var skeleton: Skeleton3D = titan.find_children("*", "Skeleton3D", true, false)[0]
	for pair: Array in [["attack", "hit"], ["hit", "attack"]]:
		if not (player.has_animation(pair[0]) and player.has_animation(pair[1])):
			continue
		var own := Vector3.ZERO
		var own_loose: float = 0.0
		for move: String in pair:
			own = own.max(_own_speed(player, skeleton, move, 0.0, int(player.get_animation(move).length / STEP)))
			player.stop()
			player.play(move)
			player.seek(0.0, true)
			var last: Array = _pose(skeleton)
			for i: int in int(player.get_animation(move).length / STEP):
				player.advance(STEP)
				var next: Array = _pose(skeleton)
				own_loose = maxf(own_loose, _loose_step(skeleton, last, next))
				last = next
		for part: float in [0.05, 0.28, 0.4, 0.55, 0.7, 0.85]:
			player.stop()
			player.play(TitanModel.IDLE)
			player.seek(0.9, true)
			titan.play_once(pair[0])
			var steps: int = maxi(1, int(player.get_animation(pair[0]).length * part / STEP))
			for i: int in steps:
				player.advance(STEP)
			var before: Array = _pose(skeleton)
			titan.play_once(pair[1])
			var worst := Vector3.ZERO
			var pulled: float = 0.0
			for i: int in ceili(titan._blend / STEP) + 2:
				player.advance(STEP)
				var now: Array = _pose(skeleton)
				var solid: Array = [[], []]
				for bone: int in now.size():
					if not skeleton.get_bone_name(bone).begins_with(TitanModel.LOOSE):
						solid[0].append(before[bone])
						solid[1].append(now[bone])
				worst = worst.max(_changed(solid[0], solid[1]))
				pulled = maxf(pulled, _loose_step(skeleton, before, now))
				before = now
			var what: String = "%s: %s cut short by %s at %.0f%%" % [id, pair[0], pair[1], part * 100.0]
			check(worst.x <= own.x + JOIN_EXCESS, "%s: no turn snap (%.1f° a frame, the moves %.1f°)" % [what, worst.x, own.x])
			check(worst.y <= own.y + JOIN_EXCESS_MOVE, "%s: no position snap (%.1f cm a frame, the moves %.1f)" % [what, worst.y * 100.0, own.y * 100.0])
			check(worst.z <= own.z + JOIN_EXCESS_SCALE, "%s: no scale snap (%.3f a frame, the moves %.3f)" % [what, worst.z, own.z])
			check(pulled <= own_loose + JOIN_EXCESS_MOVE, "%s: no loose part is pulled through the air (%.1f cm a frame, the moves %.1f)" % [what, pulled * 100.0, own_loose * 100.0])
			var at: float = player.current_animation_position
			player.stop()
			player.play(pair[1])
			player.seek(at, true)
			var gap: Vector3 = _changed(before, _pose(skeleton))
			check(gap.x < 0.5 and gap.y < 0.002, "%s: ends in the move's own pose (%.2f° and %.1f mm off)" % [what, gap.x, gap.y * 1000.0])
	titan.free()


## What can happen while a move that cut another short still comes in: the same move asked for again, a third move, a pause, a move
## started on the player itself, another titan loaded. Never a jump, and nothing of the old pose left.
func _check_cut_again(id: String) -> void:
	for then: String in ["again", "third", "pause", "player", "load", "hold"]:
		var titan := TitanModel.new()
		root.add_child(titan)
		titan.load_titan(id)
		var player: AnimationPlayer = titan.animation_player()
		var skeleton: Skeleton3D = titan.find_children("*", "Skeleton3D", true, false)[0]
		var own: Vector3 = _own_speed(player, skeleton, "attack", 0.0, int(player.get_animation("attack").length / STEP))
		own = own.max(_own_speed(player, skeleton, "hit", 0.0, int(player.get_animation("hit").length / STEP)))
		player.stop()
		player.play("attack")
		player.seek(0.35, true)
		titan.play_once("hit")
		for i: int in 3:
			player.advance(STEP)
		var before: Array = _pose(skeleton)
		match then:
			"again":
				titan.play_once("hit")
			"third":
				titan.play_once("attack")
			"pause":
				player.speed_scale = 0.0
			"player":
				player.play(TitanModel.IDLE)
			"load":
				titan.load_titan("driplet")
				player = titan.animation_player()
				skeleton = titan.find_children("*", "Skeleton3D", true, false)[0]
				player.advance(STEP)
				var fresh: Array = _pose(skeleton)
				player.seek(STEP, true)
				check(_changed(fresh, _pose(skeleton)).x < 0.1, "a titan loaded in the middle of %s's cut stands in its own idle" % id)
				titan.free()
				continue
			"hold":
				for still: String in ["hit", TitanModel.IDLE]:  # the move that is coming in, and another one
					titan.hold(still, 0.1)
					var held: Array = _pose(skeleton)
					titan.hold(still, 0.1)  # nothing is coming in any more: this is the still as it should be
					var off: Vector3 = _changed(held, _pose(skeleton))
					check(off.x < 0.1 and off.y < 0.0001, "%s: a still of %s asked for in the middle of a cut shows nothing of the cut (%.1f°, %.1f mm)" % [id, still, off.x, off.y * 1000.0])
					player.speed_scale = 1.0
					titan.play_once("attack")
					player.advance(0.35)
					titan.play_once("hit")
					player.advance(STEP)
				titan.free()
				continue
		var worst := Vector3.ZERO
		var paused: Array = before
		for i: int in (30 if then == "pause" else 10):
			player.advance(STEP)
			var now: Array = _pose(skeleton)
			if then != "player" or i > 0:  # the player starts a move with a cut
				worst = worst.max(_changed(before, now))
			before = now
		if then == "pause":
			var drift: Vector3 = _changed(paused, before)  # after 30 steps (an angle this small is only known to 0.06°)
			check(drift.x < 0.1 and drift.y < 0.0001, "%s: a pause in the middle of a cut holds the pose (%.2f°, %.1f mm off after 30 steps)" % [id, drift.x, drift.y * 1000.0])
		else:
			check(worst.x <= own.x + JOIN_EXCESS and worst.y <= own.y + JOIN_EXCESS_MOVE, "%s: no snap when a cut meets %s (%.1f° and %.1f cm a frame, the moves %.1f and %.1f)" % [id, then, worst.x, worst.y * 100.0, own.x, own.y * 100.0])
		if then == "player":
			var at: float = player.current_animation_position
			player.stop()
			player.play(TitanModel.IDLE)
			player.seek(at, true)
			check(_changed(before, _pose(skeleton)).x < 0.5, "%s: a move started on the player itself takes nothing of the cut" % id)
		titan.free()


## The furthest a loose part that can be seen (over a fifth of its size) goes from one pose to the next (m).
func _loose_step(skeleton: Skeleton3D, a: Array, b: Array) -> float:
	var far: float = 0.0
	for bone: int in a.size():
		if skeleton.get_bone_name(bone).begins_with(TitanModel.LOOSE) and minf((a[bone][2] as Vector3).x, (b[bone][2] as Vector3).x) > 0.2:
			far = maxf(far, (a[bone][1] as Vector3).distance_to(b[bone][1]))
	return far


## The painted eyes do not blink while a titan attacks or is hit, nor while idle blends back; then they do again. Only that
## titan's: another of its kind beside it wears the same materials.
func _check_eyes_held(id: String) -> void:
	check((load(LookToon.TITAN_SHADER) as Shader).code.contains("LOOK_TITAN") and FileAccess.get_file_as_string("res://assets/titans/look/look_titan.gdshaderinc").contains("instance uniform float %s" % TitanModel.EYES_HELD), "the titan shader holds a blink open titan by titan")
	var two: Array[TitanModel] = []
	for i: int in 2:
		var titan := TitanModel.new()
		root.add_child(titan)
		titan.load_titan(id)
		LookToon.apply(titan)
		two.append(titan)
	var player: AnimationPlayer = two[0].animation_player()
	for move: String in ["attack", "hit"]:
		player.advance(0.5)
		check(_eyes_held(two[0]) == 0.0, "%s blinks while it waits" % id)
		two[0].play_once(move)
		player.advance(0.06)
		var least: float = _eyes_held(two[0])
		while player.current_animation == move:
			player.advance(STEP)
			least = minf(least, _eyes_held(two[0]))
		check(least == 1.0, "%s: no blink from 0.06 s into its %s to the end (held %.2f)" % [id, move, least])
		player.advance(0.2)
		check(_eyes_held(two[0]) == 1.0, "%s: no blink while idle blends back after its %s" % [id, move])
		check(_eyes_held(two[1]) == 0.0, "the other %s blinks on" % id)
		player.advance(0.3)
		check(_eyes_held(two[0]) == 0.0, "%s blinks again after its %s" % [id, move])
	two[0].play_once("walk")
	player.advance(0.5)
	check(_eyes_held(two[0]) == 0.0, "%s blinks while it walks" % id)
	two[0].hold("attack", 0.3)
	check(_eyes_held(two[0]) == 1.0, "%s: a still of its attack has open eyes" % id)
	two[1].hold(TitanModel.IDLE, 0.0)
	two[1].animation_player().advance(STEP)
	check(_eyes_held(two[1]) == 1.0, "%s: so has a still of it standing (a menu picture is kept: it must not catch a blink)" % id)
	for titan: TitanModel in two:
		titan.free()


## How far a titan's blink is held open (the least of its meshes).
func _eyes_held(titan: TitanModel) -> float:
	var least: float = 1.0
	for node: Node in titan.find_children("*", "MeshInstance3D", true, false):
		var told: Variant = (node as MeshInstance3D).get_instance_shader_parameter(TitanModel.EYES_HELD)
		least = minf(least, 0.0 if told == null else float(told))
	return least


## The biggest per-frame bone turn of a move played on its own from `from` for `frames` frames.
func _own_speed(player: AnimationPlayer, skeleton: Skeleton3D, move: String, from: float, frames: int) -> Vector3:
	player.play(move)
	player.seek(from, true)
	var before: Array = _pose(skeleton)
	var worst := Vector3.ZERO
	for i: int in range(1, frames + 1):
		player.seek(minf(from + i * STEP, player.get_animation(move).length), true)
		var now: Array = _pose(skeleton)
		worst = worst.max(_changed(before, now))
		before = now
	return worst


## Every bone's [rotation, position, scale] as posed now.
func _pose(skeleton: Skeleton3D) -> Array:
	var out: Array = []
	for bone: int in skeleton.get_bone_count():
		out.append([skeleton.get_bone_pose_rotation(bone), skeleton.get_bone_pose_position(bone), skeleton.get_bone_pose_scale(bone)])
	return out


## The biggest change of any bone between two poses: x its turn (degrees), y its move (metres),
## z its scale (the largest axis).
func _changed(a: Array, b: Array) -> Vector3:
	var worst := Vector3.ZERO
	for i: int in a.size():
		var scale: Vector3 = ((a[i][2] as Vector3) - (b[i][2] as Vector3)).abs()
		worst = worst.max(Vector3(rad_to_deg((a[i][0] as Quaternion).angle_to(b[i][0])),
			((a[i][1] as Vector3) - (b[i][1] as Vector3)).length(), scale[scale.max_axis_index()]))
	return worst


## Every vertex of the model (as one per spot: the mesh repeats a vertex on each seam), as
## [position, influences], posed by hand (_lowest): a headless Godot cannot pose a skinned mesh.
func _skinned_vertices(model: Node, skeleton: Skeleton3D) -> Array:
	var out: Array = []
	var seen: Dictionary = {}
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		var mesh_instance := node as MeshInstance3D
		var skin: Skin = mesh_instance.skin
		if skin == null or mesh_instance.mesh == null:
			continue
		var bind_bone: PackedInt32Array = []
		for b: int in skin.get_bind_count():
			var bone: int = skin.get_bind_bone(b)
			bind_bone.append(bone if bone >= 0 else skeleton.find_bone(skin.get_bind_name(b)))
		for surface: int in mesh_instance.mesh.get_surface_count():
			var arrays: Array = mesh_instance.mesh.surface_get_arrays(surface)
			var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var bones: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
			var weights: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
			var per: int = bones.size() / maxi(verts.size(), 1)
			for v: int in verts.size():
				var influences: Array = []
				for w: int in per:
					var weight: float = weights[v * per + w]
					if weight <= 0.0:
						continue
					var bind: int = bones[v * per + w]
					influences.append([bind_bone[bind], skin.get_bind_pose(bind), weight])
				var key: Vector3 = verts[v].snapped(Vector3.ONE * 0.0005)
				if not seen.has(key):
					seen[key] = true
					out.append([verts[v], influences])
	return out


## The lowest point (world y) of the vertices, posed as the skeleton is now.
func _lowest(skeleton: Skeleton3D, low: Array) -> float:
	var y := INF
	var to_world: Transform3D = skeleton.global_transform
	for item: Array in low:
		var at := Vector3.ZERO
		for influence: Array in item[1]:
			at += influence[2] * (skeleton.get_bone_global_pose(influence[0]) * influence[1] * item[0])
		y = minf(y, (to_world * at).y)
	return y
