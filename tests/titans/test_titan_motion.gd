extends GameTest
## How the titans with models move, as Godot plays them: no part of a titan goes below the ground in any
## frame of any move (a paw, a foot, Bubbo's belly), and (with TitanModel's blend) starting a move or
## going back to idle never snaps a bone.

## How far below the ground (metres) the posed model may reach: a little for the skin's softness.
const GROUND_TOLERANCE: float = 0.005
## Models left out of these checks (Diamondknite's moves end with its tail still swinging: test_titan_model.gd).
const NOT_REMADE: Array[String] = ["diamondknite"]
const STEP: float = 1.0 / 30.0
## Where a move starts or idle comes back, how much faster (degrees a frame) any bone may turn than
## the move turns it on its own there. Moves start and end on the rest pose while idle sways, so
## without TitanModel's blend a tail or fin snaps there (Bubbo's by over 15 degrees in one frame).
const JOIN_EXCESS: float = 8.0
## How long idle plays before the move starts (seconds): several points of its sway.
const IDLE_BEFORE: Array[float] = [0.4, 0.9, 1.3, 1.9, 2.4]
## Where a move starts or idle comes back, how much faster than the move on its own a bone may
## move its position (metres a frame) or scale (a frame): Bubbo's squash is scale and position.
const JOIN_EXCESS_MOVE: float = 0.01
const JOIN_EXCESS_SCALE: float = 0.02

## The most TitanModel lifted the model in the join being played (it lifts only during a blend).
var _most_lift: float = 0.0


func run() -> void:
	for id: String in ["bubbo", "blazehound", "drageen"]:
		check(TitanModel.has_model(id), "%s has a model" % id)
		if TitanModel.has_model(id):
			await _check_ground(id)
	for id: String in ["diamondknite", "bubbo", "blazehound", "drageen"]:
		if TitanModel.has_model(id):
			for move: String in ["attack", "hit", "walk"]:
				for idle_time: float in IDLE_BEFORE:
					await _check_joins(id, move, idle_time)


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
	_most_lift = 0.0
	if player != null:
		player.mixer_applied.connect(func() -> void: _most_lift = maxf(_most_lift, (titan.get_node(TitanModel.MODEL_NODE) as Node3D).position.y))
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
	# the ground is checked on the titans with models while each blend plays (BLEND, and a frame more)
	var points: Array = [] if NOT_REMADE.has(id) else _skinned_vertices(titan, skeleton)
	var blend_frames: int = ceili(TitanModel.BLEND / STEP) + 1
	var lowest := INF
	var lowest_at := ""
	var before: Array = _pose(skeleton)
	titan.play_once(move)
	var start := Vector3.ZERO
	for i: int in maxi(6, blend_frames):  # the move's first frames: the snap check looks at six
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
		player.advance(length - 8 * STEP - maxi(6, blend_frames) * STEP + 6 * STEP)
		before = _pose(skeleton)
		var back := Vector3.ZERO
		for i: int in maxi(10, 2 + blend_frames):  # the move's last two frames, then idle blending back in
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
	if NOT_REMADE.has(id):
		check(_most_lift == 0.0, "%s (as built) is never lifted in a blend (%.1f cm)" % [id, _most_lift * 100.0])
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
