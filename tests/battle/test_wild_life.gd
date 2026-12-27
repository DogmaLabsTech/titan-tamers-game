extends GameTest
## Wild titans as they wander and meet the tamer (scripts/battle/wild_life.gd, titan_figure.gd),
## watched frame by frame in Story Mode: a model plays its walk while it moves and idle when it
## stops, moves at its feet's pace (no sliding), turns smoothly to face its way, leans with the
## slope, never walks into rocks, logs, trees, water or another wanderer; a flat stand-in steps; the
## rustle's blades stand in the ground; a wanderer turns to the tamer before a fight, and a hidden
## one leaps out of the grass at it, landing clear in front of it (round it when that is blocked); a
## tamer running in stops clear of the titan; other wanderers keep out of a meeting's way; wandering
## writes nothing to the save.
## A made-up save of its own, never the player's.

const DT: float = 1.0 / 60.0
## Test spots (x, z): open, gently rolling ground by the west tall grass, and a sloped spot.
const OPEN: Vector2 = Vector2(-4.0, -24.5)
## Furthest a wanderer may turn in a frame (radians a second), and how far off its way it may move.
const MOST_TURN: float = 6.0
const MOST_OFF: float = deg_to_rad(35.0)

var router: GameRouter
var file: String
var wild: WildLife


func run() -> void:
	# It steers by the compass (right is east), which holds while the camera never turns.
	FollowCamera.opens_with = FollowCamera.HIGH
	router = GameRouter.of(root)
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/wild-life-save.json" % checkout
	clear()
	GameSave.of(root).use_file(file)
	await router.go("story")
	for i: int in 5:
		await physics_frame
	var life: BattleLife = current_scene.get_node_or_null("BattleLife") as BattleLife
	check(life != null, "Story Mode has its battle side")
	if life == null:
		return
	wild = life.wild
	# The fights themselves are test_story_battle's: here only the meeting before one is watched.
	wild.met.disconnect(life._on_met)
	(current_scene as StoryScreen).tamer().place_at(WildLayout.ground_at(0.0, -19.0))
	a_model_walks_while_it_moves_and_idles_when_it_stops()
	its_feet_keep_pace_with_the_ground()
	it_turns_smoothly_and_faces_its_way()
	it_leans_with_the_slope()
	the_homes_and_ways_stay_clear_of_everything()
	a_flat_stand_in_steps()
	the_rustle_stands_in_the_ground()
	await a_wanderer_turns_to_the_tamer_before_a_fight()
	await a_running_tamer_stops_clear_of_a_wanderer()
	await a_titan_leaps_out_of_the_grass()
	a_blocked_landing_goes_round_the_tamer()
	await other_wanderers_keep_out_of_a_meeting()
	check(not FileAccess.file_exists(file), "wandering and meeting write nothing to the save")
	clear()


func clear() -> void:
	for suffix: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)


## Only the given wanderers, placed by hand (the random ones go).
func only(entries: Array[Array]) -> Array[Dictionary]:
	while not wild.wanderers.is_empty():
		wild._remove(0)
	var out: Array[Dictionary] = []
	for entry: Array in entries:
		out.append(wild.place_wanderer(entry[0], entry[1]))
	return out


## Sends `w` walking to `goal` now.
func send_to(w: Dictionary, goal: Vector2) -> void:
	w["goal"] = goal
	w["wait"] = 100.0


func node_of(w: Dictionary) -> TitanFigure:
	return w["node"] as TitanFigure


func flat(at: Vector3) -> Vector2:
	return Vector2(at.x, at.z)


## The current move on the figure's model ("" without one).
func move_of(figure: TitanFigure) -> String:
	if figure.model == null or figure.model.animation_player() == null:
		return ""
	return String(figure.model.animation_player().current_animation)


func a_model_walks_while_it_moves_and_idles_when_it_stops() -> void:
	for species: String in ["coalcub", "magmite", "bubbo"]:
		var w: Dictionary = only([[species, OPEN]])[0]
		var figure: TitanFigure = node_of(w)
		# Facing away from its goal, so it must turn first.
		w["yaw"] = -PI / 2.0
		send_to(w, OPEN + Vector2(1.2, 0.0))
		var moving_frames: int = 0
		var walking_frames: int = 0
		var on_the_spot: int = 0
		for i: int in 600:
			var before: Vector2 = flat(figure.position)
			wild._wander(DT)
			if flat(figure.position).distance_to(before) > 0.0005:
				moving_frames += 1
				if move_of(figure) == TitanFigure.WALK:
					walking_frames += 1
			elif move_of(figure) == TitanFigure.WALK:
				on_the_spot += 1
			if flat(figure.position).distance_to(w["goal"]) < 0.05:
				break
		check(moving_frames > 30, "%s walks to its goal (moved %d frames)" % [species, moving_frames])
		check(walking_frames == moving_frames, "%s plays its walk on every frame it moves (%d of %d)" % [species, walking_frames, moving_frames])
		check(on_the_spot == 0, "%s never steps on the spot (%d frames)" % [species, on_the_spot])
		wild._wander(DT)
		check(move_of(figure) == TitanModel.IDLE, "%s is back on idle when it stops (%s)" % [species, move_of(figure)])


## The ground speed against the feet: the stance feet's pace (measured here on a model of our own)
## times the walk's play speed.
func its_feet_keep_pace_with_the_ground() -> void:
	for species: String in ["coalcub", "magmite"]:
		var w: Dictionary = only([[species, OPEN]])[0]
		var figure: TitanFigure = node_of(w)
		var pace: float = stride_pace(species) * figure.model.scale.x
		send_to(w, OPEN + Vector2(0.0, -1.3))
		var travelled: float = 0.0
		var frames: int = 0
		var rate: float = 0.0
		for i: int in 600:
			var before: Vector2 = flat(figure.position)
			wild._wander(DT)
			var step: float = flat(figure.position).distance_to(before)
			if step > 0.0005:
				travelled += step
				frames += 1
				rate = figure.model.animation_player().speed_scale
			elif frames > 0:
				break
		var speed: float = travelled / maxf(frames * DT, DT)
		var feet: float = pace * rate
		check(pace > 0.0 and absf(speed - feet) <= 0.1 * feet,
			"%s moves at its feet's pace: %.3f m/s, feet %.3f m/s" % [species, speed, feet])


## How fast `species`'s walk moves a standing foot back (m/s at its own size, play speed 1): its
## foot bones' travel over a loop, measured on a model loaded here.
func stride_pace(species: String) -> float:
	var model := TitanModel.new()
	root.add_child(model)
	model.load_titan(species)
	var player: AnimationPlayer = model.animation_player()
	var skeleton: Skeleton3D = model.find_children("*", "Skeleton3D", true, false).front() as Skeleton3D
	var walk: Animation = player.get_animation("walk")
	player.play("walk")
	var most: float = 0.0
	for bone: int in skeleton.get_bone_count():
		var name: String = skeleton.get_bone_name(bone)
		if not (name.begins_with("foot.") or name.contains("paw.")):
			continue
		var low: float = INF
		var high: float = -INF
		for i: int in 40:
			player.seek(walk.length * i / 40.0, true)
			skeleton.force_update_all_bone_transforms()
			var z: float = skeleton.get_bone_global_pose(bone).origin.z
			low = minf(low, z)
			high = maxf(high, z)
		most = maxf(most, high - low)
	root.remove_child(model)
	model.free()
	return 2.0 * most / walk.length


func forward_of(figure: Node3D) -> Vector2:
	return flat(figure.global_transform.basis.z).normalized()


func it_turns_smoothly_and_faces_its_way() -> void:
	var w: Dictionary = only([["coalcub", OPEN]])[0]
	var figure: TitanFigure = node_of(w)
	var worst_turn: float = 0.0
	var worst_off: float = 0.0
	# Away to the east, then straight back west: a half turn.
	for goal: Vector2 in [OPEN + Vector2(1.2, 0.0), OPEN + Vector2(-0.2, 0.0)]:
		send_to(w, goal)
		for i: int in 600:
			var facing: Vector2 = forward_of(figure)
			var before: Vector2 = flat(figure.position)
			wild._wander(DT)
			worst_turn = maxf(worst_turn, absf(facing.angle_to(forward_of(figure))) / DT)
			var way: Vector2 = flat(figure.position) - before
			if way.length() > 0.0005:
				worst_off = maxf(worst_off, absf(forward_of(figure).angle_to(way)))
			if flat(figure.position).distance_to(goal) < 0.05:
				break
	check(worst_turn <= MOST_TURN, "it turns smoothly (at most %.1f rad/s, saw %.1f)" % [MOST_TURN, worst_turn])
	check(worst_off <= MOST_OFF, "it faces the way it walks (at most %.0f deg off, saw %.0f)" % [rad_to_deg(MOST_OFF), rad_to_deg(worst_off)])


## The steepest spot near a home: where the hills lean most (by the river's bank, feet stood
## upright there are up to 14 cm off the ground; leant with it, under 3.5 cm).
func sloped_spot() -> Vector2:
	var best: Vector2 = OPEN
	var steepest: float = 0.0
	for home: Vector2 in WildLife.HOMES:
		for i: int in 16:
			var at: Vector2 = home + Vector2.from_angle(i * TAU / 16.0) * 1.0
			var dx: float = WildLayout.height(at.x + 0.3, at.y) - WildLayout.height(at.x - 0.3, at.y)
			var dz: float = WildLayout.height(at.x, at.y + 0.3) - WildLayout.height(at.x, at.y - 0.3)
			if Vector2(dx, dz).length() > steepest:
				steepest = Vector2(dx, dz).length()
				best = at
	return best


func it_leans_with_the_slope() -> void:
	var at: Vector2 = sloped_spot()
	for species: String in ["coalcub", "frostnip"]:
		var w: Dictionary = only([[species, at]])[0]
		var figure: TitanFigure = node_of(w)
		var worst: float = 0.0
		for i: int in 8:
			w["yaw"] = i * TAU / 8.0
			wild._stand(w, at)
			for end: float in [-0.35, 0.35]:
				var foot: Vector3 = figure.transform * Vector3(0.0, 0.0, end)
				worst = maxf(worst, absf(foot.y - WildLayout.height(foot.x, foot.z)))
		check(worst <= 0.035, "%s's front and back stand on the slope (off by up to %.3f m)" % [species, worst])
		check(absf(figure.position.y - WildLayout.height(at.x, at.y)) < 0.005, "%s stands on the ground" % species)
		check(figure.contact.position.y > 0.0 and figure.contact.position.y <= 0.015, "%s's dark patch lies under its soles, not over its toes (%.3f m up)" % [species, figure.contact.position.y])
		wild._stand(w, at, 0.9)
		var patch: Vector3 = figure.contact.global_position
		check(absf(patch.y - WildLayout.height(at.x, at.y) - TitanFigure.CONTACT_LIFT) < 0.03 and flat(patch).distance_to(at) < 0.03, "%s's dark patch stays on the ground under it in a leap (%.2f m over it)" % [species, patch.y - WildLayout.height(at.x, at.y)])
		wild._stand(w, at)


## What the park's landmarks block (blocked() asks for it thousands of times).
var landmark_boxes: Array[AABB] = []


## What blocks the tamer, from the layout itself: true when a titan's middle at `at` is closer than
## `body` to a tree, a rock, a log, the pond, the river, an edge or what blocks of a landmark (the park's
## statue, the picnic shelter's tables).
func blocked(at: Vector2, body: float) -> bool:
	if not WildLayout.inside(at, body):
		return true
	for tree: Vector2 in WildLayout.TREES:
		if tree.distance_to(at) < WildLayout.TREE_RADIUS + body:
			return true
	if Vector2(WildLayout.POND_MIDDLE.x, WildLayout.POND_MIDDLE.z).distance_to(at) < WildLayout.POND_BLOCK + body:
		return true
	if WildLayout.in_river(at):
		return true
	if WildLayout.river_at(at).x < WildLayout.RIVER_BLOCK + body:
		return true
	for spot: Array in WildLayout.prop_spots():
		var box: Array = WildLayout.prop_block(spot)
		if not box.is_empty() and near_box(at, flat(box[0]), box[1], float(box[2]), body):
			return true
	if landmark_boxes.is_empty():
		for landmark: Array in HearthTown.WILD:
			landmark_boxes.append_array(HearthTown.boxes(landmark))
	for box: AABB in landmark_boxes:
		if near_box(at, flat(box.get_center()), box.size, 0.0, body):
			return true
	return false


## True when `at` is closer than `body` to the box round `middle`, `size` big, turned `turn` degrees.
func near_box(at: Vector2, middle: Vector2, size: Vector3, turn: float, body: float) -> bool:
	var local: Vector2 = (at - middle).rotated(deg_to_rad(turn))
	return Vector2(maxf(absf(local.x) - size.x / 2.0, 0.0), maxf(absf(local.y) - size.z / 2.0, 0.0)).length() < body


func the_homes_and_ways_stay_clear_of_everything() -> void:
	# A way through another wanderer, standing or walking across it, is not clear.
	var pair: Array[Dictionary] = only([["coalcub", OPEN], ["magmite", OPEN + Vector2(1.2, 0.0)]] as Array[Array])
	check(not wild.clear_way(OPEN, OPEN + Vector2(2.4, 0.0), pair[0]), "no way through a wanderer standing on it")
	pair[1]["goal"] = OPEN + Vector2(1.7, 1.4)
	wild._stand(pair[1], OPEN + Vector2(1.7, -1.4))
	check(not wild.clear_way(OPEN, OPEN + Vector2(2.4, 0.0), pair[0]), "no way across a wanderer's own way")
	check(wild.clear_way(OPEN, OPEN + Vector2(0.0, -1.0), pair[0]), "a way clear of it is clear")
	for home: Vector2 in WildLife.HOMES:
		check(not blocked(home, WildLife.BODY), "home %s is clear of everything" % home)
	# Every home at once, for a long while: no wanderer ever stands in anything or in another.
	var placed: Array[Array] = []
	for home: Vector2 in WildLife.HOMES:
		placed.append(["coalcub", home])
	var ws: Array[Dictionary] = only(placed)
	var bad: Array[String] = []
	var crowded: int = 0
	for i: int in 60 * 120:
		wild._wander(DT)
		for w: Dictionary in ws:
			var at: Vector2 = flat(node_of(w).position)
			if blocked(at, WildLife.BODY - 0.1) and bad.size() < 5:
				bad.append("%s (home %s)" % [at, w["home"]])
			for other: Dictionary in ws:
				if not is_same(w, other) and at.distance_to(flat(node_of(other).position)) < WildLife.BODY * 2.0:
					crowded += 1
	check(bad.is_empty(), "no wanderer walks into a rock, log, tree, water or edge: %s" % [bad])
	check(crowded == 0, "no wanderer walks into another (%d frames)" % crowded)


## A titan that has no 3D model yet (so it is drawn as a flat stand-in), or "" once every titan has one.
func flat_species() -> String:
	for id: String in ["gustling", "sparkit", "zaplet", "rooktan", "skarn", "abyssa", "gnashor"]:
		if not FileAccess.file_exists("res://assets/titans/%s.glb" % id):
			return id
	return ""


func a_flat_stand_in_steps() -> void:
	var species: String = flat_species()
	if species.is_empty():
		return  # every titan has a model: nothing is left to draw flat
	var w: Dictionary = only([[species, OPEN]])[0]
	var figure: TitanFigure = node_of(w)
	check(figure.picture != null, "%s should be a flat stand-in (it has no model)" % species)
	if figure.picture == null:
		return
	# Facing its goal, so it walks at once (a turn on the spot comes first otherwise, on idle).
	w["yaw"] = PI / 2.0
	send_to(w, OPEN + Vector2(1.0, 0.0))
	var low: float = INF
	var high: float = -INF
	for i: int in 40:
		wild._wander(DT)
		figure._process(DT)
		low = minf(low, figure.picture.position.y)
		high = maxf(high, figure.picture.position.y)
	check(high - low > 0.03, "a flat stand-in bobs a step at a time as it walks (%.3f m)" % (high - low))
	for i: int in 600:
		wild._wander(DT)
		figure._process(DT)
		if flat(figure.position).distance_to(w["goal"]) < 0.05:
			break
	wild._wander(DT)
	figure._process(DT)
	check(is_zero_approx(figure.picture.position.y), "it stands still when it stops")
	# From the game's high camera an upright card below it would be a line on the ground.
	check(figure.picture.billboard == BaseMaterial3D.BILLBOARD_ENABLED, "it faces the camera fully")
	check(is_equal_approx(figure.picture.offset.y, figure.picture.texture.get_height() / 2.0), "it pivots on its feet")


func the_rustle_stands_in_the_ground() -> void:
	var patch: Array = WildLayout.TALL_GRASS[0]
	wild.rustle_at(patch[0])
	var worst_root: float = 0.0
	for i: int in 30:
		wild._grass(DT)
		wild._clock += DT
		for blade: Node in wild.rustle.find_children("*", "MeshInstance3D", true, false):
			var mesh: MeshInstance3D = blade as MeshInstance3D
			var tall: float = (mesh.mesh as CylinderMesh).height
			var foot: Vector3 = mesh.global_transform * Vector3(0.0, -tall / 2.0, 0.0)
			worst_root = maxf(worst_root, absf(foot.y - WildLayout.height(foot.x, foot.z)))
	check(worst_root <= 0.03, "the rustle's blades grow from the ground (feet up to %.3f m off it)" % worst_root)
	wild.rustle.visible = false


func await_meeting(what: String) -> Array:
	var got: Array = []
	var take: Callable = func(species: String, level: int, surprise: bool) -> void: got.append([species, level, surprise])
	wild.met.connect(take)
	var frames: int = 0
	var seen: Array[Dictionary] = []
	while got.is_empty() and frames < 300:
		await physics_frame
		frames += 1
		var leaper: Node3D = wild.get_node_or_null("Leaper") as Node3D
		var figure: Node3D = leaper if leaper != null else wild.meeting.get("node") as Node3D
		if figure != null and is_instance_valid(figure):
			var tamer_at: Vector2 = flat((current_scene as StoryScreen).tamer().global_position)
			seen.append({
				"at": figure.global_position, "forward": forward_of(figure), "leaper": leaper != null,
				"gap": tamer_at.distance_to(flat(figure.global_position)),
				"speed": (current_scene as StoryScreen).tamer().ground_speed(),
			})
	wild.met.disconnect(take)
	check(not got.is_empty(), "%s: the fight starts" % what)
	return [got, seen, frames]


func a_wanderer_turns_to_the_tamer_before_a_fight() -> void:
	var tamer: Tamer = (current_scene as StoryScreen).tamer()
	var w: Dictionary = only([["coalcub", OPEN]])[0]
	w["yaw"] = PI
	wild._stand(w, OPEN)
	tamer.place_at(WildLayout.ground_at(OPEN.x, OPEN.y + 1.0))
	WildLife.meet_in_scripts = true
	wild._calm = 0.0
	var out: Array = await await_meeting("meeting a wanderer")
	WildLife.meet_in_scripts = false
	var seen: Array = out[1]
	var to_tamer: Vector2 = flat(tamer.global_position) - OPEN
	var faced: bool = not seen.is_empty() and (seen.back()["forward"] as Vector2).dot(to_tamer.normalized()) > 0.9
	check(faced, "the wanderer turns to face the tamer before the fight")
	check(int(out[2]) >= 10, "the fight waits for it (%d frames)" % int(out[2]))
	tamer.held = false


## The tamer runs at full speed (stick all the way) from `start` towards `at` (x, z) until a meeting
## plays out: [got, seen, frames] of await_meeting.
func run_in(start: Vector2, at: Vector2, what: String) -> Array:
	var tamer: Tamer = (current_scene as StoryScreen).tamer()
	var way: Vector2 = (at - start).normalized()
	tamer.place_at(WildLayout.ground_at(start.x, start.y), Tamer.facing_of(way))
	tamer.velocity = Vector3.ZERO
	StoryControls.ensure_actions()
	var actions: Array[StringName] = [StoryControls.RIGHT, StoryControls.LEFT, StoryControls.DOWN, StoryControls.UP]
	var strengths: Array[float] = [maxf(way.x, 0.0), maxf(-way.x, 0.0), maxf(way.y, 0.0), maxf(-way.y, 0.0)]
	for i: int in 4:
		if strengths[i] > 0.0:
			Input.action_press(actions[i], strengths[i])
	WildLife.meet_in_scripts = true
	wild._calm = 0.0
	var out: Array = await await_meeting(what)
	WildLife.meet_in_scripts = false
	for action: StringName in actions:
		Input.action_release(action)
	return out


func closest(seen: Array) -> float:
	var out: float = INF
	for s: Dictionary in seen:
		out = minf(out, float(s["gap"]))
	return out


func a_running_tamer_stops_clear_of_a_wanderer() -> void:
	var tamer: Tamer = (current_scene as StoryScreen).tamer()
	var w: Dictionary = only([["coalcub", OPEN]])[0]
	w["wait"] = 100.0
	var out: Array = await run_in(OPEN + Vector2(6.0, 0.0), OPEN, "running into a wanderer")
	var seen: Array = out[1]
	check(not seen.is_empty() and float(seen[0]["speed"]) > Tamer.STOP_FROM + 0.3,
		"the tamer runs in (%.1f m/s)" % (float(seen[0]["speed"]) if not seen.is_empty() else 0.0))
	check(closest(seen) >= WildLife.MEET_GAP - 0.05,
		"a tamer running in stops clear of the wanderer (came to %.2f m)" % closest(seen))
	check(not seen.is_empty() and float(seen.back()["gap"]) <= WildLife.TOUCH_WANDERER + 0.25,
		"and stops near it (%.2f m)" % (float(seen.back()["gap"]) if not seen.is_empty() else 0.0))
	tamer.held = false


func a_titan_leaps_out_of_the_grass() -> void:
	var tamer: Tamer = (current_scene as StoryScreen).tamer()
	only([])
	var patch: Array = WildLayout.TALL_GRASS[0]
	var spot: Vector2 = (patch[0] as Vector2) + Vector2(2.5, 1.0)
	wild.rustle_at(spot)
	wild._rustle_left = 100.0
	var out: Array = await run_in(spot + Vector2(6.0, 0.0), spot, "the grass surprise")
	var got: Array = out[0]
	var seen: Array = out[1]
	check(not got.is_empty() and bool(got[0][2]), "it is a surprise")
	var leaps: Array = seen.filter(func(s: Dictionary) -> bool: return bool(s["leaper"]))
	check(leaps.size() >= 10, "a titan comes out of the grass before the fight (%d frames)" % leaps.size())
	if leaps.size() < 10:
		return
	var highest: float = 0.0
	for s: Dictionary in leaps:
		var at: Vector3 = s["at"]
		highest = maxf(highest, at.y - WildLayout.height(at.x, at.z))
	check(highest > 0.5, "it leaps (%.2f m up)" % highest)
	var last: Dictionary = leaps.back()
	var landed: Vector3 = last["at"]
	var started: Vector3 = leaps.front()["at"]
	var feet: Vector2 = flat(tamer.global_position)
	check(absf(landed.y - WildLayout.height(landed.x, landed.z)) < 0.02, "it lands on the ground")
	check(feet.distance_to(flat(landed)) < feet.distance_to(flat(started)) - 0.3,
		"it leaps towards the tamer (from %.2f m to %.2f m)" % [feet.distance_to(flat(started)), feet.distance_to(flat(landed))])
	check((flat(started) - feet).dot(flat(landed) - feet) > 0.0, "it lands in front of the tamer, not past it")
	check(closest(seen) >= WildLife.MEET_GAP - 0.05, "the tamer running in stays clear of it (came to %.2f m)" % closest(seen))
	var to_tamer: Vector2 = (feet - flat(landed)).normalized()
	check((last["forward"] as Vector2).dot(to_tamer) > 0.9, "it lands facing the tamer")
	check(wild.get_node_or_null("Leaper") == null, "it goes when the fight starts")
	tamer.held = false


## A wanderer stands on the spot in front of the tamer: the titan from the grass lands beside it,
## round the tamer, clear of both, never hopping in place on the tamer.
func a_blocked_landing_goes_round_the_tamer() -> void:
	var tamer: Tamer = (current_scene as StoryScreen).tamer()
	var feet: Vector2 = OPEN + Vector2(1.0, 0.0)
	tamer.place_at(WildLayout.ground_at(feet.x, feet.y))
	var from: Vector2 = feet + Vector2(-0.3, 0.0)
	var front: Vector2 = feet + Vector2(-WildLife.LAND_FROM, 0.0)
	var blocker: Dictionary = only([["magmite", front]])[0]
	var landing: Vector2 = wild._landing(from, {})
	check(landing.distance_to(front) >= WildLife.BODY * 2.0, "it does not land on the wanderer (%.2f m from it)" % landing.distance_to(front))
	check(landing.distance_to(feet) >= WildLife.MEET_GAP, "nor on the tamer (%.2f m from it)" % landing.distance_to(feet))
	check(wild.clear_way(landing, landing, {}), "it lands on a clear spot")
	var far: Vector2 = feet + Vector2(-2.0, 0.0)
	check(wild._leaps_through_tamer(far, feet + Vector2(WildLife.LAND_FROM, 0.0)), "a leap past the tamer goes through it")
	check(not wild._leaps_through_tamer(far, front), "a leap to its front does not")
	check(not wild._leaps_through_tamer(from, front), "nor one from right by the tamer to its front")
	var round_landing: Vector2 = wild._landing(far, {})
	check(not wild._leaps_through_tamer(far, round_landing), "the leap round a blocked spot keeps clear of the tamer")
	wild._remove(wild.wanderers.find(blocker))


## A wanderer walking across where the titan comes out of the grass stops as the meeting starts,
## and none picks a way through the meeting while it lasts.
func other_wanderers_keep_out_of_a_meeting() -> void:
	var tamer: Tamer = (current_scene as StoryScreen).tamer()
	var patch: Array = WildLayout.TALL_GRASS[0]
	var spot: Vector2 = (patch[0] as Vector2) + Vector2(2.5, 1.0)
	var feet: Vector2 = spot + Vector2(WildLife.TOUCH_GRASS - 0.1, 0.0)
	var crossing: Dictionary = only([["coalcub", spot + Vector2(-0.4, -1.0)]])[0]
	crossing["yaw"] = 0.0
	send_to(crossing, spot + Vector2(-0.4, 1.6))
	crossing["home"] = spot
	# And one walking right past the held tamer, far from the titan's leap.
	var past: Dictionary = wild.place_wanderer("coalcub", feet + Vector2(0.3, -1.15))
	past["yaw"] = 0.0
	send_to(past, feet + Vector2(0.3, 1.6))
	past["home"] = feet
	tamer.place_at(WildLayout.ground_at(feet.x, feet.y), Tamer.facing_of(Vector2.LEFT))
	tamer.velocity = Vector3.ZERO
	wild.rustle_at(spot)
	wild._rustle_left = 100.0
	WildLife.meet_in_scripts = true
	wild._calm = 0.0
	var got: Array = []
	var take: Callable = func(species: String, level: int, surprise: bool) -> void: got.append([species, level, surprise])
	wild.met.connect(take)
	var nearest: float = INF
	var ways_through: int = 0
	var nearest_tamer: float = INF
	for i: int in 300:
		await physics_frame
		if got.size() > 0:
			break
		if wild.meeting.is_empty():
			continue
		var figure: Node3D = wild.meeting["node"]
		nearest = minf(nearest, flat(node_of(crossing).position).distance_to(flat(figure.position)))
		nearest_tamer = minf(nearest_tamer, flat(node_of(past).position).distance_to(flat(tamer.global_position)))
		for t: int in 20:
			var goal: Vector2 = wild._pick_goal(crossing)
			var near: PackedVector2Array = Geometry2D.get_closest_points_between_segments(
				flat(node_of(crossing).position), goal, wild.meeting["from"], wild.meeting["to"])
			if near[0].distance_to(near[1]) < WildLife.BODY * 2.0:
				ways_through += 1
	wild.met.disconnect(take)
	WildLife.meet_in_scripts = false
	check(not got.is_empty(), "the grass meeting with a wanderer about: the fight starts")
	check(nearest >= WildLife.BODY * 2.0, "a wanderer crossing the meeting stops clear of the titan (came to %.2f m)" % nearest)
	check(ways_through == 0, "no wanderer picks a way through a meeting (%d picked)" % ways_through)
	check(nearest_tamer >= WildLife.MEET_GAP, "a wanderer walking past the held tamer stops clear of it (came to %.2f m)" % nearest_tamer)
	tamer.held = false
