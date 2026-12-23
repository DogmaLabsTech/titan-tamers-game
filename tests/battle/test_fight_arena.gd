extends GameTest
## The fight's own ground (FightArena): each gym has its floor, its sign and a whole kit of posts, rails, showpieces and
## crests within their triangles, laid clear of the way to the door; each place's field has its old ring, off the
## path and out of the fight's room. And a fighter's life (TitanFigure, TitanGaze): it breathes from the feet up,
## watches the other titan, braces when that one attacks, shakes itself after a hit, hangs its head when worn out,
## and its feet keep their dark patches; a wild titan has none of it. Made-up data only.

## The most triangles of each piece (made by build_gym_arenas.py and build_field_marks.py), with a little over.
const GYM_MOST: Dictionary[String, int] = {"Post": 2300, "Rail": 560, "Feature": 3800, "Crest": 1200}
const FIELD_MOST: Dictionary[String, int] = {"MarkA": 480, "MarkB": 480, "MarkC": 480, "Tall": 1400, "Scatter": 500}
const STEP: float = 1.0 / 60.0

var holder: Node3D


func run() -> void:
	holder = Node3D.new()
	root.add_child(holder)
	every_gym_has_its_arena()
	every_field_has_its_ring()
	flowers_keep_their_colours()
	landmarks_stand_as_big_as_they_can()
	await a_fighter_lives()
	await a_fighter_braces_and_shakes()
	await what_is_cut_short_eases_out()
	await legs_fold_under_a_fighter()
	await loose_drops_stay_in_the_splash()
	await a_fighter_hops_in_the_fight()
	await a_worn_out_fighter_droops()
	await a_wild_titan_does_not()
	holder.queue_free()
	await process_frame


func triangles(mesh: Mesh) -> int:
	var count: int = 0
	for s: int in mesh.get_surface_count():
		var arrays: Array = mesh.surface_get_arrays(s)
		count += (arrays[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
	return count


func pieces_are_whole(kit_name: String, most: Dictionary[String, int]) -> void:
	var pieces: Dictionary = FightArena.kit(kit_name)
	for piece: String in most:
		var mesh: Mesh = pieces.get(piece) as Mesh
		check(mesh != null, "%s has its %s" % [kit_name, piece])
		if mesh == null:
			continue
		var count: int = triangles(mesh)
		check(count > 20 and count <= most[piece], "%s's %s stays under %d triangles (%d)" % [kit_name, piece, most[piece], count])
		for s: int in mesh.get_surface_count():
			var colours: Variant = mesh.surface_get_arrays(s)[Mesh.ARRAY_COLOR]
			check(colours is PackedColorArray and not (colours as PackedColorArray).is_empty(), "%s's %s is painted (surface %d)" % [kit_name, piece, s])


func every_gym_has_its_arena() -> void:
	var kinds: Dictionary = {}
	for gym: String in GameGyms.ORDER:
		var look: Dictionary = FightArena.floor_of(gym)
		check(not look.is_empty(), "gym %s has its own floor" % gym)
		if look.is_empty():
			continue
		kinds[look["kind"]] = true
		pieces_are_whole("gym-" + gym, GYM_MOST)
		var parent := Node3D.new()
		holder.add_child(parent)
		var solids: Array[AABB] = []
		FightArena.gym(gym, parent, solids)
		var arena: Node = parent.get_node_or_null("Arena")
		check(arena != null and arena.get_child_count() == 5, "gym %s's arena has its four kinds of pieces, the posts by the camera on their own" % gym)
		check(solids.size() == 2 * (FightArena.RAIL_AT.size() + FightArena.POST_AT.size() + 2), "all of them solid (%d)" % solids.size())
		for box: AABB in solids:
			# The way to the door: 1.5 m across, from the fight to the gym.
			var way := AABB(Vector3(-0.75, 0.0, -11.0), Vector3(1.5, 2.0, 11.0))
			check(not box.intersects(way), "gym %s: the way to the door is free (%s)" % [gym, box])
		parent.free()
	check(kinds.size() == GameGyms.ORDER.size(), "no two gyms have the same floor")


func every_field_has_its_ring() -> void:
	var pads: Array[Vector3] = [BattleScreen.MINE_AT, BattleScreen.FOE_AT]
	for place: String in GamePlaces.ORDER:
		pieces_are_whole("field-" + place, FIELD_MOST)
		var look: Dictionary = FightPlaces.look(place)
		LookLand.set_shape(look.get("path", {}), look.get("water", {}))
		var parent := Node3D.new()
		holder.add_child(parent)
		var solids: Array[AABB] = []
		FightArena.field(place, parent, pads, solids)
		check(solids.size() >= 7, "%s's ring still reads as one, whatever the path takes away (%d stones)" % [place, solids.size()])
		for box: AABB in solids:
			var at := Vector2(box.get_center().x, box.get_center().z)
			check(LookLand.bare_reach(at) >= 0.0, "%s: no stone on the path or in the creek (%s)" % [place, box])
		LookLand.set_shape()
		parent.free()


## A thinned MultiMesh with data of its own per flower gets a white colour each (keep_in_view), its data kept in place.
func flowers_keep_their_colours() -> void:
	var data := PackedFloat32Array()
	for i: int in 32:
		data.append(float(i))
	var out: PackedFloat32Array = FightStage._with_white(data, 16)
	check(out.size() == 40, "two flowers of 16 numbers become two of 20 (%d)" % out.size())
	check(out.slice(0, 12) == data.slice(0, 12) and out.slice(12, 16) == PackedFloat32Array([1, 1, 1, 1]) and out.slice(16, 20) == data.slice(12, 16)
		and out.slice(20, 32) == data.slice(16, 28), "each keeps its place and its data, with white between")


func landmarks_stand_as_big_as_they_can() -> void:
	var tower := AABB(Vector3(-1.5, 0.0, -1.5), Vector3(3.0, 12.0, 3.0))
	var shed := AABB(Vector3(-3.0, 0.0, -2.0), Vector3(6.0, 2.65, 4.0))
	check(is_equal_approx(FightStage.gap_size(tower, 0.0), FightPlaces.GAP_HEIGHT / 12.0), "a tower rises between the bars (%.2f)" % FightStage.gap_size(tower, 0.0))
	check(FightStage.gap_size(shed, 0.0) > 0.95, "a wide low shed stays below them nearly as big as it is (%.2f)" % FightStage.gap_size(shed, 0.0))
	check(FightStage.gap_size(AABB(Vector3(-0.5, 0.0, -0.5), Vector3.ONE), 0.0) == 1.0, "nothing is drawn bigger than it is")


func fighter(id: String, at: Vector3, casts: bool = true) -> TitanFigure:
	var figure: TitanFigure = TitanFigure.make(GameTitans.of(root).get_titan(id), 1.75)
	figure.stand_on_ground(casts)
	figure.position = at
	holder.add_child(figure)
	figure.ground_y = 0.0
	return figure


## Runs a figure's own clock for `seconds` (its bones and moves go with the frames).
func live(figures: Array[TitanFigure], seconds: float) -> void:
	for i: int in int(seconds / STEP):
		for figure: TitanFigure in figures:
			figure._live(STEP)
			if figure.gaze != null:
				figure.gaze._process_modification_with_delta(STEP)
	await process_frame


func a_fighter_lives() -> void:
	var mine: TitanFigure = fighter("blazehound", Vector3(-1.9, 0.0, 0.0))
	var foe: TitanFigure = fighter("tsunamaw", Vector3(1.9, 0.0, 3.0))
	# Facing each other as in a fight: a model looks along its own +z, the camera stands towards the stage's.
	mine.rotation.y = PI * 0.5
	foe.rotation.y = -PI * 0.85
	await process_frame
	check(mine.rival() == foe and foe.rival() == mine, "each fighter knows the other")
	check(mine.gaze != null and foe.gaze != null, "both have a head to turn")
	var size: Vector3 = mine.model.scale
	var low: float = INF
	var high: float = -INF
	for i: int in 240:
		mine._live(STEP)
		mine.fidget = ""
		low = minf(low, mine.body.scale.y)
		high = maxf(high, mine.body.scale.y)
		if i % 60 == 0:
			check(is_zero_approx(mine.body.position.y), "it breathes from the feet up")
	check(high > low * 1.01 and high < low * 1.1, "it breathes (%.4f to %.4f)" % [low, high])
	check(mine.model.scale == size, "and its model keeps its size (the fight's effects grow and shrink that)")
	await live([mine, foe], 1.5)
	mine.fidget = ""
	check(absf(mine.gaze.turned().x) > 0.03 and absf(mine.gaze.turned().x) <= deg_to_rad(TitanGaze.MOST_SIDE) + 0.001, "it turns its head to the other one, no further than a neck goes (%.2f)" % mine.gaze.turned().x)
	# The little things: each ends by itself, on the spot.
	mine._next_fidget = INF
	for what: String in TitanFigure.FIDGETS:
		mine.start_fidget(what)
		check(mine.fidget == what, "it starts to %s" % what)
		var most_up: float = 0.0
		for i: int in int(float(TitanFigure.FIDGETS[what]) / STEP) + 2:
			mine._live(STEP)
			most_up = maxf(most_up, mine._up * mine.model.scale.y)
		check(mine.fidget.is_empty() and is_zero_approx(mine._up), "and is done with it (%s)" % what)
		check((most_up > 0.1) == (what == "hop"), "only a hop leaves the ground (%s, %.3f)" % [what, most_up])
	for figure: TitanFigure in [mine, foe]:
		var front: Vector3 = figure.global_basis.orthonormalized() * Vector3.BACK
		var opened: Vector3 = figure.global_basis.orthonormalized() * Basis(Vector3.UP, figure._open) * Vector3.BACK
		check(opened.z >= front.z, "it opens up to the camera, not away from it (%.2f)" % figure._open)
	check(absf(foe._open) > 0.3, "the more so with its back to it (%.2f)" % foe._open)
	var sole: float = INF
	for found: Node in mine.model.find_children("*", "MeshInstance3D", true, false):
		sole = minf(sole, ((found as MeshInstance3D).global_transform * (found as MeshInstance3D).get_aabb()).position.y)
	check(sole > -0.03, "it stands on its soles, not in the ground (%.3f)" % sole)
	# The patches under its feet.
	var feet: PackedVector4Array = (mine.contact.material_override as ShaderMaterial).get_shader_parameter(&"feet")
	var standing: int = 0
	for foot: Vector4 in feet:
		standing += 1 if foot.w > 0.5 else 0
		check(Vector2(foot.x, foot.y).length() < 1.6, "a foot's patch is under the titan (%s)" % foot)
	check(standing == 4, "all four of a hound's feet stand on the ground (%d)" % standing)
	mine.free()
	foe.free()


func a_fighter_braces_and_shakes() -> void:
	var mine: TitanFigure = fighter("blazehound", Vector3(-1.9, 0.0, 0.0))
	var foe: TitanFigure = fighter("vinelet", Vector3(1.9, 0.0, 0.0))
	await process_frame
	var size: float = mine.body.scale.y
	foe.act("attack")
	var low: float = INF
	var folded: float = 0.0
	for i: int in int(TitanFigure.BRACE_TIME / STEP) + 2:
		mine._live(STEP)
		low = minf(low, mine.body.scale.y)
		folded = maxf(folded, mine.legs.fold)
	check(low < size * 0.93 and folded > 0.6, "it ducks when the other one attacks, its legs folded (%.3f of %.3f, %.2f)" % [low, size, folded])
	check(absf(mine.body.position.z) < 0.001 and absf(mine.body.scale.y / size - 1.0) < 0.05, "and stands up again")
	check(is_zero_approx(foe.body.position.z), "the one that attacks does not duck")
	# After a hit it shakes its head: once the hit's own move is over.
	mine._was_move = "hit"
	mine._live(STEP)
	var far: float = 0.0
	for i: int in int(TitanFigure.SHAKE_TIME / STEP) + 2:
		mine._live(STEP)
		far = maxf(far, absf(mine.gaze.shake))
	check(far > 0.2 and is_zero_approx(mine.gaze.shake), "it shakes its head after a hit, and stops (%.2f)" % far)
	mine.free()
	foe.free()
	# One without a head to shake: all of it, and it too stands straight again.
	var ball: TitanFigure = fighter("bubbo", Vector3.ZERO)
	await process_frame
	ball._next_fidget = INF
	ball._was_move = "hit"
	ball._live(STEP)
	far = 0.0
	for i: int in int(TitanFigure.SHAKE_TIME / STEP) + 20:
		ball._live(STEP)
		far = maxf(far, absf(ball._held[TitanFigure.TWIST]))
	check(far > 0.05 and is_zero_approx(ball._held[TitanFigure.TWIST]), "a titan without a head shakes all of itself, and stops (%.3f)" % far)
	ball.free()


## A little thing cut short by a move eases out: nothing jumps from one frame to the next.
func what_is_cut_short_eases_out() -> void:
	var mine: TitanFigure = fighter("blazehound", Vector3.ZERO)
	await process_frame
	mine._next_fidget = INF
	mine.start_fidget("hop")
	for i: int in int(float(TitanFigure.FIDGETS["hop"]) * 0.46 / STEP):
		mine._live(STEP)
	var last: float = mine._held[TitanFigure.UP]
	check(last > 0.1, "it is in the air (%.2f)" % last)
	mine.brace()
	var most: float = 0.0
	for i: int in 30:
		mine._live(STEP)
		most = maxf(most, absf(mine._held[TitanFigure.UP] - last))
		last = mine._held[TitanFigure.UP]
	check(most < 0.05 and is_zero_approx(last), "a hop cut short comes down smoothly (%.3f m in a frame)" % most)
	mine.free()


## Driplet's drops hang from its root, hidden in the splash on its head: a head the fight or sleep turns takes them along.
func loose_drops_stay_in_the_splash() -> void:
	var mine: TitanFigure = fighter("driplet", Vector3.ZERO)
	await process_frame
	mine.set_process(false)
	var skeleton: Skeleton3D = mine._skeleton
	var head: int = skeleton.find_bone("head")
	var drops: Array[int] = []
	for bone: int in skeleton.get_bone_count():
		if skeleton.get_bone_name(bone).begins_with(TitanModel.LOOSE):
			drops.append(bone)
	check(drops.size() > 3, "Driplet has loose drops (%d)" % drops.size())
	var sleep := TeamSleep.new()
	skeleton.add_child(sleep)
	for turner: SkeletonModifier3D in [mine.gaze, sleep]:
		skeleton.reset_bone_poses()
		var stood: Transform3D = skeleton.get_bone_global_pose(head)
		var at: Array[Vector3] = []
		for bone: int in drops:
			at.append(stood.affine_inverse() * skeleton.get_bone_global_pose(bone).origin)
		mine.gaze.shake = 0.5
		turner._process_modification_with_delta(STEP)
		var turned: Transform3D = skeleton.get_bone_global_pose(head)
		check(turned.basis.get_rotation_quaternion().angle_to(stood.basis.get_rotation_quaternion()) > 0.3, "its head turns")
		var most: float = 0.0
		for i: int in drops.size():
			most = maxf(most, (turned.affine_inverse() * skeleton.get_bone_global_pose(drops[i]).origin).distance_to(at[i]))
		check(most < 0.002, "and every drop goes with it (%.4f m off)" % most)
	mine.free()


## Folded legs keep their feet on the ground, drawn up ones leave it.
func legs_fold_under_a_fighter() -> void:
	for id: String in ["blazehound", "cinderpup", "driplet", "frostnip", "thornbeast", "coalcub", "pebblump", "rockcor", "vinelet"]:
		var mine: TitanFigure = fighter(id, Vector3.ZERO)
		await process_frame
		check(mine.legs != null and mine.legs.has_legs(), "%s has legs to fold" % id)
		mine.set_process(false)
		mine._next_fidget = INF
		var skeleton: Skeleton3D = mine._skeleton
		mine.legs.active = false
		var hip: int = mine.legs._legs[0][0]
		var feet: Array[float] = []
		var hips: Array[float] = []
		for pose: Vector2 in [Vector2.ZERO, Vector2(1.0, 0.0), Vector2(0.0, 1.0)]:
			skeleton.reset_bone_poses()
			mine.legs.fold = pose.x
			mine.legs.tuck = pose.y
			mine.legs._process_modification_with_delta(STEP)
			feet.append((skeleton.global_transform * skeleton.get_bone_global_pose(mine.legs._legs[0][2])).origin.y)
			hips.append((skeleton.global_transform * skeleton.get_bone_global_pose(hip)).origin.y)
		check(absf(feet[1] - feet[0]) < 0.06, "%s: folded, its feet stay where they stood (%.3f m)" % [id, feet[1] - feet[0]])
		_folds_smoothly(id, mine)
		check(hips[1] < hips[0] - 0.02, "%s: and it sinks between them (%.3f m)" % [id, hips[1] - hips[0]])
		check(feet[2] > feet[0] + 0.02, "%s: in the air it draws them up (%.3f m)" % [id, feet[2] - feet[0]])
		mine.free()


## Every foot stays on the ground however far the legs fold, in any moment of standing about, and no knee snaps over
## from one frame to the next.
func _folds_smoothly(id: String, mine: TitanFigure) -> void:
	var skeleton: Skeleton3D = mine._skeleton
	var player: AnimationPlayer = mine.model.animation_player()
	var length: float = player.get_animation(TitanModel.IDLE).length
	player.play(TitanModel.IDLE)
	var lifted: float = 0.0
	var snap: float = 0.0
	mine.legs.tuck = 0.0
	# First the fold grows while it stands still, then the idle runs once with the legs folded as a worn-out titan's are.
	for run: int in 2:
		var knees: Array[Quaternion] = []
		var frames: int = 60 if run == 0 else int(length / STEP)
		for i: int in frames + 1:
			skeleton.reset_bone_poses()
			player.seek(0.0 if run == 0 else length * i / frames, true)
			var stood: Array = mine.legs._legs.map(func(leg: PackedInt32Array) -> float: return (skeleton.global_transform * skeleton.get_bone_global_pose(leg[2])).origin.y)
			mine.legs.fold = float(i) / frames if run == 0 else TitanFigure.SAG_FOLD
			mine.legs._process_modification_with_delta(STEP)
			var now: Array[Quaternion] = []
			for k: int in mine.legs._legs.size():
				var leg: PackedInt32Array = mine.legs._legs[k]
				lifted = maxf(lifted, absf((skeleton.global_transform * skeleton.get_bone_global_pose(leg[2])).origin.y - stood[k]))
				now.append(skeleton.get_bone_global_pose(leg[1]).basis.get_rotation_quaternion())
				if not knees.is_empty():
					snap = maxf(snap, now[k].angle_to(knees[k]))
			knees = now
	check(lifted < 0.06, "%s: every foot stays on the ground as it folds (%.3f m)" % [id, lifted])
	check(snap < 0.25, "%s: no knee snaps over (%.2f rad in a frame)" % [id, snap])


## With the game's own frames, as TitanModel and the fight's effects have their say in them: grown out of a flash
## (FightFx.grow) it stands with its feet on the ground, and a hop takes all of it into the air.
func a_fighter_hops_in_the_fight() -> void:
	for id: String in ["blazehound", "cinderpup", "vinelet", "diamondknite"]:
		var mine: TitanFigure = fighter(id, Vector3.ZERO)
		FightFx.grow(mine, Vector3.ONE * 0.001)
		await seconds(0.3)
		check(mine.contact.scale.x < 0.1, "%s: no dark patch before it is there (%.2f)" % [id, mine.contact.scale.x])
		FightFx.grow(mine, Vector3.ONE)
		mine._next_fidget = INF
		mine.fidget = ""
		await seconds(1.2)
		var standing: float = strongest_foot(mine)
		check(standing > 0.85 or mine._feet.is_empty(), "%s: its feet stand on the ground once it has grown out of the flash (%.2f)" % [id, standing])
		mine.start_fidget("hop")
		var high: float = 0.0
		var least: float = 1.0
		var from: int = Time.get_ticks_msec()
		while not mine.fidget.is_empty() and Time.get_ticks_msec() - from < 4000:
			await process_frame
			high = maxf(high, mine.body.position.y * mine.model.scale.y)
			least = minf(least, strongest_foot(mine))
		check(high > TitanFigure.HOP_HIGH * 0.6 and high < TitanFigure.HOP_HIGH * 1.35, "%s hops off the ground (%.3f m)" % [id, high])
		check(least < 0.6 or mine._feet.is_empty(), "%s: and its feet's patches pale (%.2f)" % [id, least])
		await seconds(0.2)
		check(absf(mine.body.position.y) * mine.model.scale.y < 0.03, "%s lands again" % id)
		mine.free()


func strongest_foot(figure: TitanFigure) -> float:
	var most: float = 0.0
	for foot: Vector4 in (figure.contact.material_override as ShaderMaterial).get_shader_parameter(&"feet"):
		most = maxf(most, foot.w)
	return most


func seconds(time: float) -> void:
	var from: int = Time.get_ticks_msec()
	while Time.get_ticks_msec() - from < int(time * 1000.0):
		await process_frame


func a_worn_out_fighter_droops() -> void:
	var mine: TitanFigure = fighter("cinderpup", Vector3.ZERO)
	await process_frame
	mine._live(STEP)
	var fresh: float = mine.gaze.nod
	mine.weary = 2.0
	check(is_equal_approx(mine.weary, 1.0), "worn out is at most 1")
	mine._live(STEP)
	check(mine.gaze.nod > fresh + 0.4, "a worn-out titan hangs its head (%.2f, fresh %.2f)" % [mine.gaze.nod, fresh])
	mine.free()


func a_wild_titan_does_not() -> void:
	var wild: TitanFigure = fighter("blazehound", Vector3.ZERO, false)
	var fights: TitanFigure = fighter("vinelet", Vector3(2.0, 0.0, 0.0))
	await process_frame
	check(wild.gaze == null and not wild.is_in_group(TitanFigure.FIGHTERS), "a wild titan keeps to its own moves")
	check((wild.contact.material_override as ShaderMaterial).shader.resource_path == TitanFigure.CONTACT_SHADER, "and its plain patch")
	check(fights.rival() == null, "a fighter alone has nobody to watch")
	wild.free()
	fights.free()
