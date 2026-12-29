extends WildTestKit
## Story Mode's ground: the town's cobbled paths have a wandering, broken edge
## and still read as paths (PathEdge mirrors grass_ground.gdshader); the short grass tufts in town and
## in the wild part round the tamer's feet and the bike's wheels and spring back (GrassPush mirrors
## grass_tuft.gdshader); footprints at each foot's landing on dirt, the muddy shore and (fainter)
## grass, none on cobbles or wood, lying on the wild slope, a few at most; a tyre track on dirt; small
## step dust on dry dirt only (GroundMarks).

## The edge along a path's side must wander in and out by more than this (metres).
const EDGE_WANDER: float = 0.25
## A tuft's bend that counts as bent, and as straight again.
const BENT: float = 0.3
const STRAIGHT: float = 0.02
## Heights may differ this much from the drawn ground (metres), and the slope this much (dot).
const ON_GROUND: float = 0.02
const ALONG_SLOPE: float = 0.995


func run() -> void:
	# Opens with the high camera: what it checks is that camera's, or it walks by its fixed north.
	FollowCamera.opens_with = FollowCamera.HIGH
	if not await open_story():
		return
	path_edge_wanders_and_paths_read()
	await grass_parts_round_the_feet(cover_in_town(), Vector2(12.0, 14.0), "town")
	await grass_parts_round_the_feet(cover_in_wild(), Vector2(-12.0, -48.5), "wild area")
	await grass_parts_round_the_wheels()
	await prints_on_dirt_lie_on_the_slope()
	await prints_by_ground()
	await prints_are_few_and_fade()
	await tyre_track_on_dirt_only()
	await dust_on_dry_dirt_only()
	marks_are_three_draws()


func ground_marks() -> GroundMarks:
	return world().get_node("GroundMarks") as GroundMarks


func cover_in_town() -> GroundCover:
	return world().get_node("GroundCover") as GroundCover


func cover_in_wild() -> WildCover:
	return world().get_node("WildCover") as WildCover


# --- Cobbles -------------------------------------------------------------------------------------

## Where stone stops going out from a path's side at `from`, along `out`: the first point that is not
## stone (searched to 1.5 m in 1 cm steps).
func edge_out(from: Vector2, out: Vector2) -> float:
	for i: int in 150:
		var d: float = i * 0.01
		if not PathEdge.stone_laid(from + out * d):
			return d
	return 1.5


func path_edge_wanders_and_paths_read() -> void:
	var ground: MeshInstance3D = world().get_node("Ground/Grass") as MeshInstance3D
	var look: ShaderMaterial = (ground.mesh as PlaneMesh).material as ShaderMaterial
	var paths: Array = look.get_shader_parameter("paths")
	check(paths.size() == TownLayout.all_paths().size() and int(look.get_shader_parameter("path_count")) == paths.size(), "the ground paints every path (%d of %d)" % [paths.size(), TownLayout.all_paths().size()])
	check(is_equal_approx(float(look.get_shader_parameter("edge_reach")), PathEdge.EDGE_REACH) and is_equal_approx(float(look.get_shader_parameter("edge_base")), PathEdge.EDGE_BASE), "the ground's edge numbers are PathEdge's")
	check(world().get_node_or_null("Paths") == null, "no path boxes or kerbs are drawn over the grass")
	# The shader's wobble is the same sum as PathEdge.wobble (the tests read the mirror).
	var source: String = FileAccess.get_file_as_string("res://assets/story/shaders/cobble_path.gdshaderinc")
	for term: String in ["0.22 * sin(p.x * 2.3 + p.y * 1.1)", "0.17 * sin(-p.x * 1.7 + p.y * 3.9 + 1.3)", "0.11 * sin(p.x * 5.3 - p.y * 4.1 + 2.0)"]:
		check(source.contains(term), "cobble_path.gdshaderinc's wobble has %s like PathEdge" % term)
	# The main path's east side, away from the cross path: the edge wanders in and out.
	var main: Array = TownLayout.PATHS[0]
	var east: float = (main[0] as Vector3).x + (main[1] as Vector2).x / 2.0
	var edges: Array[float] = []
	for i: int in 120:
		var z: float = 3.0 + i * 0.1
		edges.append(edge_out(Vector2(east, z), Vector2.RIGHT))
	var turns: int = 0
	for i: int in range(1, edges.size() - 1):
		if (edges[i] - edges[i - 1]) * (edges[i + 1] - edges[i]) < 0.0:
			turns += 1
	var wander: float = edges.max() - edges.min()
	check(wander > EDGE_WANDER, "the stones' edge along the main path wanders by more than %.2f m (%.2f m)" % [EDGE_WANDER, wander])
	check(turns >= 4, "it goes in and out several times along 12 m, not one straight slant (%d turns)" % turns)
	check(edges.min() >= PathEdge.EDGE_BASE - 0.011, "stones always reach at least %.2f m past the path's edge (least %.2f)" % [PathEdge.EDGE_BASE, edges.min()])
	# Still paths: stone inside every path, grass out on the lawns.
	for path: Array in TownLayout.all_paths():
		var middle: Vector3 = path[0]
		check(PathEdge.stone_laid(Vector2(middle.x, middle.z)), "stone in the middle of the path at %s" % middle)
	var furthest: float = PathEdge.EDGE_BASE + PathEdge.EDGE_REACH + 0.05
	for spot: Vector2 in [Vector2(12.0, 14.0), Vector2(6.0, 9.0), Vector2(-12.0, -12.0), Vector2(east + furthest, 8.0)]:
		check(not PathEdge.stone_laid(spot), "grass at %s, off the paths" % spot)


# --- Grass that parts ----------------------------------------------------------------------------

func bend_now(cover: Node, root: Vector3) -> Vector2:
	var look: ShaderMaterial = cover.call("material")
	var at: Array[Vector4] = []
	at.assign(look.get_shader_parameter("pushers"))
	var strength: PackedFloat32Array = look.get_shader_parameter("push_strength")
	return GrassPush.bend_at(root, at, strength)


## The real tuft nearest to `at` (from the cover's scatter).
func nearest_tuft(cover: Node, at: Vector3) -> Vector3:
	var best: Vector3 = Vector3.INF
	for spot: Transform3D in cover.call("scatter"):
		if Vector2(spot.origin.x, spot.origin.z).distance_to(flat(at)) < Vector2(best.x, best.z).distance_to(flat(at)):
			best = spot.origin
	return best


func grass_parts_round_the_feet(cover: Node, spot: Vector2, where: String) -> void:
	# The tuft shader pushes the same way GrassPush.bend_at() reads it.
	var source: String = FileAccess.get_file_as_string(GroundCover.SHADER)
	for line: String in ["push += normalize(away + vec2(0.0001, 0.0)) * near * push_strength[i];", "push /= max(pressed, 1.0);", "* bend * height * height"]:
		check(source.contains(line), "grass_tuft.gdshader has `%s` like GrassPush" % line)
	check(float((cover.call("material") as ShaderMaterial).get_shader_parameter("bend")) > 0.1, "the %s's tufts bend at all (bend %.2f)" % [where, (cover.call("material") as ShaderMaterial).get_shader_parameter("bend")])
	# Stand 0.25 m west of a real tuft.
	var tuft: Vector3 = nearest_tuft(cover, WildLayout.ground_at(spot.x, spot.y))
	await place(tuft.x - 0.25, tuft.z)
	await wait_frames(3)
	var feet: Vector3 = tamer().global_position
	var away: Vector2 = flat(tuft) - flat(feet)
	check(away.length() < 0.45, "a %s tuft stands next to the feet (%.2f m)" % [where, away.length()])
	var bend: Vector2 = bend_now(cover, tuft)
	check(bend.length() > BENT and bend.normalized().dot(away.normalized()) > 0.95, "the %s tuft next to the feet bends away from them (%.2f, along %.2f)" % [where, bend.length(), bend.normalized().dot(away.normalized())])
	var close: float = bend_now(cover, feet + Vector3(0.15, 0.0, 0.0)).length()
	var further: float = bend_now(cover, feet + Vector3(0.45, 0.0, 0.0)).length()
	check(close > further and further > 0.0, "closer to the feet it bends more (%.2f at 0.15 m, %.2f at 0.45 m)" % [close, further])
	check(bend_now(cover, feet + Vector3(3.0, 0.0, 0.0)).length() < STRAIGHT, "a %s tuft 3 m away stands straight" % where)
	# Walk off east and stop: the tuft is still pressed just after (the wake), then stands again.
	push(Vector2.RIGHT)
	await steps(22)
	let_go()
	await wait_frames(2)
	var just_after: float = bend_now(cover, tuft).length()
	check(flat(tamer().global_position).distance_to(flat(tuft)) > GrassPush.FOOT_RADIUS, "the tamer has walked off the %s tuft" % where)
	check(just_after > 0.05, "just after the tamer leaves, the %s tuft is still pressed (%.2f)" % [where, just_after])
	await steps(90)
	await wait_frames(2)
	var later: float = bend_now(cover, tuft).length()
	check(later < STRAIGHT, "then the %s tuft springs back up (%.3f)" % [where, later])
	check(later < just_after, "it rises over time (%.3f then %.3f)" % [just_after, later])


func grass_parts_round_the_wheels() -> void:
	await place(12.0, 14.0)
	await get_on()
	push(Vector2.RIGHT)
	await steps(40)
	var push_now: GrassPush = cover_in_town().push()
	for front: bool in [true, false]:
		var wheel: Vector3 = tamer().bike().wheel(front).global_position
		wheel.y = tamer().global_position.y
		var beside: Vector3 = wheel + Vector3(0.0, 0.0, 0.2)
		var bend: Vector2 = bend_now(cover_in_town(), beside)
		var name: String = "front" if front else "back"
		check(bend.length() > BENT and bend.y > 0.0, "a tuft beside the %s wheel bends away from it (%s)" % [name, bend])
		var at: Vector4 = push_now.pushers[0 if front else 1]
		check(flat(Vector3(at.x, at.y, at.z)).distance_to(flat(wheel)) < 0.05, "the %s wheel pushes the grass where it is drawn this frame (%.3f m off)" % [name, flat(Vector3(at.x, at.y, at.z)).distance_to(flat(wheel))])
	check(bend_now(cover_in_town(), tamer().global_position + Vector3(0.0, 0.0, 3.0)).length() < STRAIGHT, "a tuft 3 m from the bike stands straight")
	# The covers read the drawn wheels after the tamer has placed them this frame (not a frame late).
	for cover: Node in [cover_in_town(), cover_in_wild()]:
		check(cover.process_priority > tamer().process_priority, "%s moves its pushers after the tamer draws the bike" % cover.name)
	let_go()
	await get_off()


func tap_b() -> void:
	for down: bool in [true, false]:
		var k := InputEventKey.new()
		k.physical_keycode = KEY_B
		k.keycode = KEY_B
		k.pressed = down
		await send(k)


func get_on() -> void:
	await tap_b()
	await steps(ceili(Tamer.MOUNT_TIME * 60.0) + 4)
	check(tamer().is_riding(), "the tamer gets on the bike")


func get_off() -> void:
	let_go()
	await steps(90)
	await tap_b()
	var waited: int = 0
	while tamer().is_riding() and waited < 300:
		await steps(1)
		waited += 1


# --- Footprints ----------------------------------------------------------------------------------

func shoe_marks() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for mark: Dictionary in ground_marks().live_marks():
		if is_equal_approx(float(mark["shape"]), GroundMarks.SHOE):
			out.append(mark)
	return out


## Walks to `to` from where the tamer stands and gives the prints made on the way (new or reused slots).
func prints_walking(to: Vector2, limit: float = 4.0) -> Array[Dictionary]:
	var made: Dictionary = {}
	var watch := func(_at: Vector3) -> void:
		for mark: Dictionary in shoe_marks():
			made[mark["slot"]] = mark
	var reached: bool = await walk_to(to, limit, 0.6, watch)
	check(reached, "the tamer walks to %s" % to)
	await steps(10)
	var out: Array[Dictionary] = []
	for mark: Dictionary in made.values():
		out.append(mark)
	return out


func clear_marks() -> void:
	# Old marks out of the way: let them all fade, quickly.
	await fast_forward(GroundMarks.PRINT_LIFE + 0.3)
	await wait_frames(2)
	check(ground_marks().live_marks().is_empty(), "every mark has faded after its life (%d left)" % ground_marks().live_marks().size())


## Lets `seconds` of game time pass quickly (the clock runs 16 times as fast meanwhile).
func fast_forward(seconds: float) -> void:
	Engine.time_scale = 16.0
	await create_timer(seconds).timeout
	Engine.time_scale = 1.0


## The drawn ground under `at` (a ray down): [point, up].
func drawn_ground(at: Vector3) -> Array:
	var ray := PhysicsRayQueryParameters3D.create(at + Vector3.UP * 2.0, at + Vector3.DOWN * 2.0)
	ray.exclude = [tamer().get_rid()]
	var hit: Dictionary = world().get_world_3d().direct_space_state.intersect_ray(ray)
	return [hit.get("position", Vector3.INF), hit.get("normal", Vector3.UP)]


func prints_on_dirt_lie_on_the_slope() -> void:
	await clear_marks()
	await place(8.9, -45.8)
	var made: Array[Dictionary] = await prints_walking(Vector2(12.5, -43.0))
	check(made.size() >= 4, "walking up the sloping dirt path leaves prints (%d)" % made.size())
	var tilted: int = 0
	for mark: Dictionary in made:
		var at: Vector3 = mark["at"]
		check(GroundKind.at(at) == GroundKind.DIRT, "a print on the dirt path lies on dirt (%s)" % at)
		check(is_equal_approx(float(mark["surface"]), GroundMarks.ON_DIRT), "a print on the path is painted as dirt")
		var ground: Array = drawn_ground(at)
		var gap: float = at.y - GroundMarks.LIFT - (ground[0] as Vector3).y
		check(absf(gap) < ON_GROUND, "a print lies on the drawn slope, not floating or buried (%.3f m off at %s)" % [gap, at])
		check((mark["up"] as Vector3).dot(ground[1]) > ALONG_SLOPE, "a print is tipped to the slope (dot %.4f)" % (mark["up"] as Vector3).dot(ground[1]))
		if (ground[1] as Vector3).y < 0.98:
			tilted += 1
	check(tilted >= 2, "the slope there really is a slope (%d prints on ground tipped over 11 degrees)" % tilted)


func prints_by_ground() -> void:
	# The muddy shore (the pond's east side; the river flows in on its west): dark mud prints.
	await clear_marks()
	await place(11.6, -36.2)
	var shore: Array[Dictionary] = await prints_walking(Vector2(11.6, -40.5))
	var mud: int = 0
	for mark: Dictionary in shore:
		if GroundKind.at(mark["at"]) == GroundKind.DIRT and GroundMarks.is_mud(mark["at"]):
			mud += 1
			check(is_equal_approx(float(mark["surface"]), GroundMarks.ON_MUD), "a print on the shore is painted as mud")
	check(mud >= 2, "walking along the shore leaves mud prints (%d)" % mud)
	# Town grass: fainter prints.
	await clear_marks()
	await place(10.0, 14.0)
	var grass: Array[Dictionary] = await prints_walking(Vector2(14.0, 14.0))
	check(grass.size() >= 3, "walking on the grass leaves prints (%d)" % grass.size())
	for mark: Dictionary in grass:
		check(GroundKind.at(mark["at"]) == GroundKind.GRASS, "a grass print lies on grass")
		check(float(mark["strength"]) < 0.5 * GroundMarks.PRINT_STRENGTH[GroundKind.DIRT] + 0.01, "a print on grass is fainter than on dirt (%.2f)" % mark["strength"])
	# Cobbles: none, all along the main path.
	await clear_marks()
	await place(0.0, 12.0)
	var stones: Array[Dictionary] = await prints_walking(Vector2(0.0, 2.0))
	check(stones.is_empty(), "walking on the cobbles leaves no prints (%d)" % stones.size())
	# The wooden porch step: a foot landing there leaves none (the step is too small to walk a cycle on).
	tamer().place_at(Vector3(-7.3, 0.0, -5.65))
	await steps(3)
	check(GroundKind.at(tamer().global_position) == GroundKind.WOOD, "the tamer stands on house 0's porch step")
	ground_marks().foot_landed(0)
	ground_marks().foot_landed(1)
	check(shoe_marks().is_empty(), "feet landing on the wooden step leave no prints (%d)" % shoe_marks().size())
	# A stone of the wandering edge, past the 0.25 m GroundKind calls cobble: no print either.
	var east: float = 1.5
	var stone: Vector2 = Vector2.ZERO
	for i: int in 120:
		var z: float = 3.0 + i * 0.1
		if edge_out(Vector2(east, z), Vector2.RIGHT) > 0.5:
			stone = Vector2(east + 0.4, z)
			break
	check(stone != Vector2.ZERO and PathEdge.stone_laid(stone), "a laid stone stands 0.4 m past the main path's side")
	check(GroundKind.at(Vector3(stone.x, 0.0, stone.y)) == GroundKind.GRASS, "GroundKind calls that stone grass (the case this checks)")
	# The left foot lands FOOT_SIDE left of and FOOT_AHEAD ahead of the tamer (facing north).
	tamer().place_at(Vector3(stone.x + GroundMarks.FOOT_SIDE, 0.0, stone.y + GroundMarks.FOOT_AHEAD))
	await steps(3)
	ground_marks().foot_landed(0)
	check(shoe_marks().is_empty(), "a foot landing on a stone of the path's wandering edge leaves no print (%d)" % shoe_marks().size())
	# near_stones covers every laid stone's whole rim (a stone reaches STONE_RADIUS from its middle).
	var missed: int = 0
	for i: int in 300:
		var middle := Vector2(east + 0.2 + (i % 10) * 0.06, 3.0 + (i / 10) * 0.4)
		if not PathEdge.stone_laid(middle):
			continue
		for k: int in 8:
			if not PathEdge.near_stones(middle + Vector2.from_angle(TAU * k / 8.0) * PathEdge.STONE_RADIUS):
				missed += 1
	check(missed == 0, "the area kept clear of prints and tufts covers every laid stone's rim (%d points missed)" % missed)
	# A foot over the pond's water (GroundKind calls it dirt) leaves no print.
	# (Landed at once: a physics step would push the tamer out of the pond's edge.)
	var water_foot := Vector3(WildLayout.POND_MIDDLE.x + WildLayout.POND_RADIUS - 0.4, 0.0, WildLayout.POND_MIDDLE.z)
	check(GroundKind.at(water_foot) == GroundKind.DIRT, "GroundKind calls the water's edge dirt (the case this checks)")
	tamer().place_at(WildLayout.ground_at(water_foot.x + GroundMarks.FOOT_SIDE, water_foot.z + GroundMarks.FOOT_AHEAD))
	ground_marks().foot_landed(0)
	await steps(3)
	check(shoe_marks().is_empty(), "a foot landing in the pond's water leaves no print (%d)" % shoe_marks().size())
	# No grass tuft stands on a laid stone.
	var on_stone: int = 0
	for spot: Transform3D in GroundCover.scatter():
		if PathEdge.stone_laid(Vector2(spot.origin.x, spot.origin.z)):
			on_stone += 1
	check(on_stone == 0, "no grass tuft stands on a cobble (%d do)" % on_stone)


func prints_are_few_and_fade() -> void:
	await clear_marks()
	await place(0.0, -19.5)
	# Down the path and back: far more steps than there are prints.
	var most: Array[int] = [0]
	var watch := func(_at: Vector3) -> void:
		most[0] = maxi(most[0], shoe_marks().size())
	await walk_to(Vector2(-3.3, -33.0), 6.0, 0.6, watch)
	await walk_to(Vector2(0.0, -20.5), 6.0, 0.6, watch)
	check(most[0] == GroundMarks.PRINTS, "at most %d prints at once, and the ring fills on a long walk (most %d)" % [GroundMarks.PRINTS, most[0]])
	var strengths: Array[float] = []
	for mark: Dictionary in shoe_marks():
		strengths.append(float(mark["strength"]))
	check(not strengths.is_empty(), "prints are there after the walk")
	# Past the start of their fade, they are fainter; after their life, gone.
	await fast_forward(GroundMarks.PRINT_LIFE - GroundMarks.FADE * 0.5)
	await wait_frames(2)
	var faded: bool = false
	for mark: Dictionary in shoe_marks():
		faded = faded or float(mark["strength"]) < GroundMarks.PRINT_STRENGTH[GroundKind.DIRT] * 0.8
	check(faded, "old prints fade before they go")
	await clear_marks()


func tyre_track_on_dirt_only() -> void:
	await clear_marks()
	await place(0.0, -19.5)
	await get_on()
	var on_dirt: Array[int] = [0]
	var off_dirt: Array[int] = [0]
	var watch := func(_at: Vector3) -> void:
		for mark: Dictionary in ground_marks().live_marks():
			if is_equal_approx(float(mark["shape"]), GroundMarks.TYRE):
				if GroundKind.at(mark["at"]) == GroundKind.DIRT:
					on_dirt[0] += 1
				else:
					off_dirt[0] += 1
	var behind: Array[int] = [0, 0]
	var wake := func(at: Vector3) -> void:
		watch.call(at)
		if tamer().ground_speed() < 2.0:
			return
		var heading: Vector3 = Basis(Vector3.UP, tamer().drawn_yaw(1.0)) * Vector3.FORWARD
		var wheel: Vector3 = tamer().bike().wheel(false).global_position
		for mark: Dictionary in ground_marks().live_marks():
			if is_equal_approx(float(mark["shape"]), GroundMarks.TYRE) and flat(mark["at"]).distance_to(flat(wheel)) < 0.6:
				behind[1] += 1
				if (flat(mark["at"]) - flat(wheel)).dot(flat(heading)) < 0.0:
					behind[0] += 1
	var water := Vector3(WildLayout.POND_MIDDLE.x - WildLayout.POND_RADIUS + 0.3, 0.0, WildLayout.POND_MIDDLE.z)
	check(GroundKind.at(water) == GroundKind.DIRT and not GroundMarks.takes_track(water), "a wheel over the pond's water leaves no track (GroundKind calls it dirt)")
	check(GroundMarks.takes_track(Vector3(0.0, 0.0, -22.0)) and GroundMarks.takes_track(Vector3(WildLayout.POND_MIDDLE.x - WildLayout.POND_RADIUS - 0.4, 0.0, WildLayout.POND_MIDDLE.z)), "a wheel on the dirt path and the muddy shore leaves a track")
	var mark_source: String = FileAccess.get_file_as_string(GroundMarks.MARK_SHADER)
	check(mark_source.contains("NORMAL = normalize((VIEW_MATRIX * vec4(world_up, 0.0)).xyz);"), "ground_mark.gdshader lights every mark as the ground (a mirrored left shoe too)")
	await walk_to(Vector2(-2.0, -27.0), 5.0, 0.9, wake)
	check(on_dirt[0] > 0, "riding on the dirt path leaves a tyre track")
	check(behind[1] > 0 and behind[0] == behind[1], "the newest track lies behind the back wheel, in its wake (%d of %d)" % [behind[0], behind[1]])
	check(shoe_marks().is_empty(), "riding leaves no footprints (%d)" % shoe_marks().size())
	await get_off()
	await clear_marks()
	# On the cobbles and the town grass: no track.
	await place(0.0, 12.0)
	await get_on()
	push(Vector2(0.0, -1.0))
	await steps(80)
	push(Vector2.RIGHT)
	await steps(60)
	let_go()
	var tracks: int = 0
	for mark: Dictionary in ground_marks().live_marks():
		if is_equal_approx(float(mark["shape"]), GroundMarks.TYRE):
			tracks += 1
	check(tracks == 0, "riding on cobbles and grass leaves no tyre track (%d)" % tracks)
	check(off_dirt[0] == 0, "no piece of track lay off the dirt (%d)" % off_dirt[0])
	await get_off()


func dust_on_dry_dirt_only() -> void:
	await clear_marks()
	await place(0.0, -19.5)
	var most: Array[int] = [0]
	var biggest: Array[float] = [0.0]
	var watch := func(_at: Vector3) -> void:
		most[0] = maxi(most[0], ground_marks().puffs_alive())
		for size: float in ground_marks().puff_sizes():
			biggest[0] = maxf(biggest[0], size)
	await walk_to(Vector2(-2.5, -28.0), 4.0, 0.6, watch)
	check(most[0] > 0, "steps on the dirt path kick up dust")
	check(most[0] <= GroundMarks.PUFFS, "no more than %d puffs in the air at once (%d)" % [GroundMarks.PUFFS, most[0]])
	check(biggest[0] <= GroundMarks.PUFF_SIZE + 0.001, "a puff stays small (%.2f m)" % biggest[0])
	for walk_on: Array in [[Vector2(10.0, 14.0), Vector2(14.0, 14.0), "the grass"], [Vector2(0.0, 12.0), Vector2(0.0, 4.0), "the cobbles"], [Vector2(11.6, -36.2), Vector2(11.6, -40.5), "the wet shore"]]:
		await clear_marks()
		await place((walk_on[0] as Vector2).x, (walk_on[0] as Vector2).y)
		most[0] = 0
		await walk_to(walk_on[1], 4.0, 0.6, watch)
		check(most[0] == 0, "no step dust on %s (%d puffs)" % [walk_on[2], most[0]])


func marks_are_three_draws() -> void:
	var drawn: Array[Node] = []
	for child: Node in ground_marks().get_children():
		if child is GeometryInstance3D:
			drawn.append(child)
			check((child as GeometryInstance3D).cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, "%s casts no shadow" % child.name)
			check(child is MultiMeshInstance3D, "%s draws all its marks at once (a MultiMesh)" % child.name)
	check(drawn.size() == 3, "prints and tracks, dust, and the soft patches under all that moves are three draws (%d)" % drawn.size())
	check(ground_marks().marks().multimesh.instance_count == GroundMarks.PRINTS + GroundMarks.TRACKS, "one MultiMesh holds every print and piece of track")
