extends WildTestKit
## The river, its bridge and the forest edge: the water flows (the shader's
## slide moves downstream over time and loops with Godot's hourly TIME restart); the tamer is
## stopped at the water's edge all along the river, at the hedge gap and beside the bridge, but
## walks, runs and rides over the bridge both ways with its feet on the deck; GroundKind says wood
## on the deck and water (never dirt or grass) on the river, so no print lands on it; footsteps on
## the bridge knock like wood; the running water is louder by the river; nothing of the wild area
## stands in the river or on its banks or floats over them; the bridge model's deck is the arch the
## tamer walks on; the forest edge has near trees, undergrowth and a far treeline outside the area.
## Planted breaks (a tree in the river, a bridge with no deck) are caught by the same checks.

## Feet on the deck: the tamer's feet this close to its walking height while on the bridge.
const ON_DECK: float = 0.06
## The bike's wheels touch within this (the bike does not tip with a slope; the deck's ends slope
## about 13 degrees, so a wheel 0.55 m ahead sits up to 0.13 m off).
const WHEEL_TOUCH: float = 0.2
## Along the river, every this many metres the tamer walks into it from both sides.
const BANK_WALK_STEP: float = 3.0


func run() -> void:
	# Steers by the compass and checks what the high camera shows, so it opens with that one.
	FollowCamera.opens_with = FollowCamera.HIGH
	water_flows()
	layout_keeps_clear()
	planted_tree_in_river_is_caught()
	bridge_model_is_the_deck()
	forest_edge_stands_outside()
	ground_kinds_on_river_and_bridge()
	if not await open_story():
		return
	river_is_drawn()
	await stopped_at_the_bank()
	await hedge_gap_is_closed()
	await rails_keep_to_the_deck()
	await walks_over_the_bridge()
	await rides_over_the_bridge()
	await missing_deck_is_caught()
	await no_print_on_the_river()
	await bridge_sounds_wooden()
	await river_louder_nearby()


## The shader's slide: two copies of the pattern drift downstream at FLOW_SPEED, cross-fading so
## each starts over unseen, and the whole thing repeats exactly at Godot's hourly TIME restart.
func water_flows() -> void:
	var code: String = (load(RiverWater.SHADER) as Shader).code
	check(code.contains("TIME * town_loop_rate(flow_rate)"), "the river's flow loops with the hourly TIME restart")
	check(code.contains("q.y - phase * flow_cycle") and code.contains("q.y - other * flow_cycle"), "the shader slides its pattern along the river (UV.y) by the flow's offset")
	var moved: int = 0
	for i: int in 20:
		var t: float = 13.7 * i + 0.3
		var now: Vector3 = RiverWater.flow_offsets(t)
		var later: Vector3 = RiverWater.flow_offsets(t + 0.25)
		var slid: float = fposmod(later.x - now.x, RiverWater.FLOW_CYCLE)
		if absf(slid - RiverWater.FLOW_SPEED * 0.25) < 0.02:
			moved += 1
		check(absf(fposmod(now.y - now.x, RiverWater.FLOW_CYCLE) - RiverWater.FLOW_CYCLE / 2.0) < 0.001, "the second copy is half a cycle on")
		# The copy that is starting over is the one not showing.
		if now.x < 0.05:
			check(now.z < 0.02, "a copy starts over only while hidden (shows %.3f)" % now.z)
	check(moved == 20, "over a quarter second the water slides %.2f m downstream every time (%d of 20)" % [RiverWater.FLOW_SPEED * 0.25, moved])
	var start: Vector3 = RiverWater.flow_offsets(0.0)
	var hour: Vector3 = RiverWater.flow_offsets(3600.0)
	check(start.distance_to(hour) < 0.001, "after an hour the flow is where it started (%s, %s)" % [start, hour])
	check(RiverWater.FLOW_SPEED > 0.3, "the water visibly moves (%.2f m/s)" % RiverWater.FLOW_SPEED)


## The ribbon runs from the river's west end to the pond, its UV.y growing downstream, its flow
## colour pointing the way the river flows, every triangle facing up; it uses the river shader.
func river_is_drawn() -> void:
	var water: RiverWater = world().get_node_or_null("River/Water") as RiverWater
	check(water != null and water.mesh != null, "the river's water is drawn")
	if water == null or water.mesh == null:
		return
	var look: ShaderMaterial = water.material_override as ShaderMaterial
	check(look != null and look.shader.resource_path == RiverWater.SHADER, "the river uses the river shader")
	check(is_equal_approx(float(look.get_shader_parameter("flow_rate")), RiverWater.flow_rate()) and is_equal_approx(float(look.get_shader_parameter("flow_cycle")), RiverWater.FLOW_CYCLE), "the shader flows at the script's rate (flow_offsets mirrors it)")
	var arrays: Array = water.mesh.surface_get_arrays(0)
	var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var uvs: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
	var flows: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
	var wrong_way: int = 0
	for i: int in range(1, points.size(), 3):
		var along: float = uvs[i].y
		var flow := Vector2(flows[i].r * 2.0 - 1.0, flows[i].g * 2.0 - 1.0)
		if flow.dot(WildLayout.river_direction(along)) < 0.9:
			wrong_way += 1
		if i >= 3 and uvs[i].y <= uvs[i - 3].y:
			wrong_way += 1
	check(wrong_way == 0, "the water's pattern runs downstream all along the river (%d wrong)" % wrong_way)
	var first := Vector2(points[1].x, points[1].z)
	var last := Vector2(points[points.size() - 2].x, points[points.size() - 2].z)
	check(first.distance_to(WildLayout.RIVER[0]) < 0.1 and last.distance_to(WildLayout.RIVER[WildLayout.RIVER.size() - 1]) < 0.1, "the water runs the river's whole length")
	var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	var down: int = 0
	for k: int in range(0, indices.size(), 3):
		if (points[indices[k + 1]] - points[indices[k]]).cross(points[indices[k + 2]] - points[indices[k]]).y >= 0.0:
			down += 1
	check(down == 0, "every triangle of the water faces up (%d do not)" % down)
	var near_hedge: Vector3 = WildLayout.river_at(Vector2(-WildLayout.SIDE + 3.0, WildLayout.hedge_gap().x))
	var at_pond: float = WildLayout.river_water(WildLayout.river_length())
	check(near_hedge.z > at_pond and is_equal_approx(at_pond, WildLayout.WATER_LEVEL), "the water falls towards the pond and meets it at its level")


## Trees, props, tall grass, tufts and the path keep clear of the river as WildLayout places them.
func layout_keeps_clear() -> void:
	check(river_trees(WildLayout.TREES) == 0, "no big tree stands in the river or on its banks")
	var forest: Array[Vector2] = []
	for foot: Vector3 in WildLayout.forest_feet():
		forest.append(Vector2(foot.x, foot.z))
	check(river_trees(forest) == 0, "no forest tree stands in the river or on its banks")
	var on_banks: Array[String] = []
	var in_water: Array[String] = []
	var floating: Array[String] = []
	for spot: Array in WildLayout.prop_spots():
		var foot: Vector3 = spot[1]
		var at := Vector2(foot.x, foot.z)
		var river: float = WildLayout.river_at(at).x
		if spot[0] == "bridge":
			continue
		if spot[0] in WildLayout.BANK_MODELS:
			if river < WildLayout.RIVER_HALF:
				in_water.append("%s at %s" % [spot[0], at])
		elif river < WildLayout.RIVER_OUTER + WildLayout.prop_reach(spot):
			on_banks.append("%s at %s" % [spot[0], at])
		if spot[0] != "cliff" and spot[0] != "treeline" and absf(foot.y - WildLayout.height(at.x, at.y)) > 0.01:
			floating.append("%s at %s" % [spot[0], at])
	check(on_banks.is_empty(), "no prop but reeds and bank stones stands on the river's banks %s" % [on_banks])
	check(in_water.is_empty(), "the bank props stand above the water %s" % [in_water])
	check(floating.is_empty(), "every prop stands on the carved ground %s" % [floating])
	for patch: Array in WildLayout.TALL_GRASS:
		var rect := Rect2((patch[0] as Vector2) - (patch[1] as Vector2) / 2.0, patch[1]).grow(0.3)
		check(river_reaches(rect) > WildLayout.RIVER_OUTER, "the tall grass at %s keeps off the river's banks (%.2f m)" % [patch[0], river_reaches(rect)])
	var wet: int = 0
	var off_ground: int = 0
	for spot: Transform3D in WildCover.scatter():
		var at := Vector2(spot.origin.x, spot.origin.z)
		if WildLayout.river_at(at).x < WildLayout.RIVER_OUTER - 0.3:
			wet += 1
		if absf(spot.origin.y - WildLayout.height(at.x, at.y)) > 0.01:
			off_ground += 1
	check(wet == 0 and off_ground == 0, "no short grass grows in the river or on its earth banks, all on the ground (%d on the banks, %d off)" % [wet, off_ground])
	# The path is unbroken: every bit of it is walkable, and where it meets the river it is on the deck.
	var broken: int = 0
	var crossed: int = 0
	for i: int in WildLayout.PATH.size() - 1:
		var a: Vector2 = WildLayout.PATH[i]
		var b: Vector2 = WildLayout.PATH[i + 1]
		var count: int = int(a.distance_to(b) / 0.25)
		for k: int in count + 1:
			var at: Vector2 = a.lerp(b, float(k) / count)
			if at.y > WildLayout.SOUTH - 0.5:
				continue
			if WildLayout.river_at(at).x < WildLayout.RIVER_OUTER:
				crossed += 1
				if not WildLayout.on_bridge(at, TAMER_RADIUS):
					broken += 1
			elif not wild_walkable(at):
				broken += 1
	check(crossed > 10 and broken == 0, "the path runs unbroken from the gate round the pond, over the bridge (%d points over the river, %d broken)" % [crossed, broken])
	var flow: Vector2 = WildLayout.river_direction(WildLayout.river_at(WildLayout.BRIDGE_MIDDLE).y)
	check(absf(flow.dot(WildLayout.bridge_axis())) < 0.1, "the bridge crosses the river square on (%.3f)" % flow.dot(WildLayout.bridge_axis()))
	check(WildLayout.river_at(WildLayout.BRIDGE_MIDDLE).x < 0.3, "the bridge's middle is over the river's middle")
	check(WildLayout.river_at(WildLayout.BRIDGE_MIDDLE + WildLayout.bridge_axis() * WildLayout.BRIDGE_LENGTH / 2.0).x > WildLayout.RIVER_OUTER + 1.0, "the bridge reaches past both banks")


## How many of `trees` (x, z) stand with their trunk in the river or on its banks.
func river_trees(trees: Array[Vector2]) -> int:
	var bad: int = 0
	for at: Vector2 in trees:
		if WildLayout.river_at(at).x < WildLayout.RIVER_OUTER + WildLayout.TREE_RADIUS:
			bad += 1
	return bad


## How near the river's middle line comes to `rect` (sampled every 0.25 m).
func river_reaches(rect: Rect2) -> float:
	var best: float = INF
	var x: float = rect.position.x
	while x <= rect.end.x:
		var z: float = rect.position.y
		while z <= rect.end.y:
			best = minf(best, WildLayout.river_at(Vector2(x, z)).x)
			z += 0.25
		x += 0.25
	return best


## The same check finds a tree planted in the river.
func planted_tree_in_river_is_caught() -> void:
	var planted: Array[Vector2] = WildLayout.TREES.duplicate()
	planted.append(WildLayout.river_point(WildLayout.river_length() * 0.6))
	check(river_trees(planted) == 1, "a tree planted in the river is caught (%d)" % river_trees(planted))


## The bridge model's planks lie on WildLayout.deck_height(): the top of the model between its rails,
## along its length, is the arch the tamer walks on.
func bridge_model_is_the_deck() -> void:
	var mesh: Mesh = PropRows.prop_mesh("bridge", PropRows.WILD)
	# The highest point in each half metre along the deck, as (along, height): the planks' corners
	# (a box's points are its corners, at the planks' ends under the rails), leaving out the posts
	# and rails that stand above the deck.
	var tops: Dictionary[int, Vector2] = {}
	for point: Vector3 in mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]:
		if absf(point.x) > WildLayout.BRIDGE_WIDTH / 2.0 + 0.2 or point.y > WildLayout.deck_height(-point.z) - WildLayout.bridge_foot() + 0.3:
			continue
		var bin: int = roundi(-point.z / 0.5)
		if not tops.has(bin) or point.y > tops[bin].y:
			tops[bin] = Vector2(-point.z, point.y)
	var worst: float = 0.0
	for bin: int in tops:
		var along: float = tops[bin].x
		if absf(along) > WildLayout.BRIDGE_LENGTH / 2.0 - 0.3:
			continue
		worst = maxf(worst, absf(tops[bin].y - (WildLayout.deck_height(along) - WildLayout.bridge_foot())))
	check(tops.size() > 12 and worst < 0.04, "the bridge model's planks follow the deck's arch (worst %.3f m off)" % worst)
	var aabb: AABB = mesh.get_aabb()
	check(absf(aabb.size.z - WildLayout.BRIDGE_LENGTH) < 0.1, "the bridge model is the deck's length (%.2f m)" % aabb.size.z)


## The forest edge: near trees behind both hedges, undergrowth along them and the cliff top, a dark
## treeline far back on both sides and in the north; all outside the walkable area, drawn one row per
## model, the low and far ones without shadows.
func forest_edge_stands_outside() -> void:
	var near: Array[Vector2] = WildLayout.forest_near()
	var west: int = 0
	var east: int = 0
	for at: Vector2 in near:
		check(not WildLayout.inside(at, -TownLayout.HEDGE_THICKNESS), "a near tree at %s stands outside the hedges" % at)
		if at.x < 0.0:
			west += 1
		else:
			east += 1
	check(west >= 8 and east >= 10, "near trees stand behind both hedges (%d west, %d east)" % [west, east])
	var counts: Dictionary[String, int] = {}
	var north_line: int = 0
	for spot: Array in WildLayout.forest_edge_spots():
		var foot: Vector3 = spot[1]
		check(not WildLayout.inside(Vector2(foot.x, foot.z), -0.5), "the forest's %s at %s stands outside the area" % [spot[0], foot])
		counts[spot[0]] = counts.get(spot[0], 0) + 1
		if spot[0] == "treeline" and foot.z < WildLayout.NORTH - 10.0 and absf(foot.x) < WildLayout.TREELINE_SIDE - 1.5:
			north_line += 1
	check(counts.get("undergrowth", 0) > 30, "undergrowth lines the forest's edge (%d)" % counts.get("undergrowth", 0))
	check(counts.get("treeline", 0) > 15 and north_line >= 6, "a dark treeline stands far back (%d pieces, %d across the north)" % [counts.get("treeline", 0), north_line])
	for model: String in PropRows.SHADOWLESS[PropRows.WILD]:
		check(model in WildLayout.MODELS, "%s is a wild model" % model)


## GroundKind: wood on the deck from end to end, water all over the river's water (never dirt or
## grass, so GroundMarks takes no print there), mud (dirt) at its edge.
func ground_kinds_on_river_and_bridge() -> void:
	var axis: Vector2 = WildLayout.bridge_axis()
	var side := Vector2(-axis.y, axis.x)
	var wood: int = 0
	for k: int in 17:
		for c: float in [-1.2, 0.0, 1.2]:
			var at: Vector2 = WildLayout.BRIDGE_MIDDLE + axis * lerpf(-3.9, 3.9, k / 16.0) + side * c
			if GroundKind.at(Vector3(at.x, 0.0, at.y)) == GroundKind.WOOD:
				wood += 1
	check(wood == 17 * 3, "the bridge's deck is wood end to end (%d of %d)" % [wood, 17 * 3])
	var bad: Array[String] = []
	var bridge: float = WildLayout.river_at(WildLayout.BRIDGE_MIDDLE).y
	var along: float = 0.5
	while along < WildLayout.river_length() - 3.0:
		if absf(along - bridge) > WildLayout.BRIDGE_WIDTH / 2.0:
			var middle: Vector2 = WildLayout.river_point(along)
			var flow: Vector2 = WildLayout.river_direction(along)
			for c: float in [-1.3, -0.6, 0.0, 0.6, 1.3]:
				var at: Vector2 = middle + Vector2(-flow.y, flow.x) * c
				var kind: StringName = GroundKind.at(Vector3(at.x, 0.0, at.y))
				var spot := Vector3(at.x, 0.0, at.y)
				if kind != GroundKind.WATER or not GroundMarks.in_water(spot) or GroundMarks.takes_track(spot):
					bad.append("%s at %s" % [kind, at])
		along += 1.0
	check(bad.is_empty(), "the river is water all along, never dirt or grass, no print or track %s" % [bad.slice(0, 4)])
	var edge: Vector2 = WildLayout.river_point(20.0) + Vector2(-WildLayout.river_direction(20.0).y, WildLayout.river_direction(20.0).x) * (WildLayout.RIVER_HALF + 0.4)
	check(GroundKind.at(Vector3(edge.x, 0.0, edge.y)) == GroundKind.DIRT and GroundMarks.is_mud(Vector3(edge.x, 0.0, edge.y)), "the river's edge is mud")
	check(not GroundKind.WATER in GroundKind.ALL, "water has no footstep sound of its own (not in GroundKind.ALL)")


## Walks into the river from both sides every BANK_WALK_STEP metres from the hedge to the pond (away
## from the bridge): the tamer stops at the water's edge every time.
func stopped_at_the_bank() -> void:
	var bridge: float = WildLayout.river_at(WildLayout.BRIDGE_MIDDLE).y
	var from: float = WildLayout.river_at(Vector2(-WildLayout.SIDE + 1.5, WildLayout.hedge_gap().x)).y
	var walks: int = 0
	var along: float = from
	while along < WildLayout.river_length() - 4.0:
		if absf(along - bridge) < WildLayout.BRIDGE_WIDTH / 2.0 + 1.5:
			along += 1.0
			continue
		var middle: Vector2 = WildLayout.river_point(along)
		var flow: Vector2 = WildLayout.river_direction(along)
		for side: float in [-1.0, 1.0]:
			var out := Vector2(-flow.y, flow.x) * side
			var start: Vector2 = middle + out * (WildLayout.RIVER_HALF + 1.4)
			if not wild_walkable(start):
				start = middle + out * (WildLayout.RIVER_HALF + 0.8)
			if not wild_walkable(start) or start.distance_to(flat(WildLayout.POND_MIDDLE)) < WildLayout.POND_RADIUS + 1.5:
				continue
			await place(start.x, start.y)
			var nearest: Array[float] = [INF]
			var watch := func(at: Vector3) -> void:
				nearest[0] = minf(nearest[0], WildLayout.river_at(flat(at)).x)
			await walk(-out, int(STEPS_PER_SECOND * 1.2), watch)
			walks += 1
			check(nearest[0] >= WildLayout.RIVER_HALF - 0.06, "walking into the river at %s the tamer stops at the edge (%.2f m from the middle, water to %.2f)" % [start, nearest[0], WildLayout.RIVER_HALF])
			check(nearest[0] < WildLayout.RIVER_HALF + 0.35, "it walks right up to the water at %s (%.2f m)" % [start, nearest[0]])
		along += BANK_WALK_STEP
	check(walks >= 10, "the river was walked into all along (%d walks)" % walks)


## Walks west along both banks into the hedge gap: the unseen wall on the hedge's line keeps the
## tamer inside. The hedge's ends stand clear of the water (no leaves in it).
func hedge_gap_is_closed() -> void:
	var gap: Vector2 = WildLayout.hedge_gap()
	var wet_corners: Array[Vector2] = []
	for hedge: Array in WildLayout.hedges():
		var middle: Vector3 = hedge[0]
		var size: Vector3 = hedge[1]
		if middle.x > 0.0:
			continue
		for corner: Vector2 in [Vector2(-1, -1), Vector2(-1, 1), Vector2(1, -1), Vector2(1, 1)]:
			var at := Vector2(middle.x + corner.x * size.x / 2.0, middle.z + corner.y * size.z / 2.0)
			if WildLayout.river_at(at).x < WildLayout.RIVER_HALF + 0.05:
				wet_corners.append(at)
	check(wet_corners.is_empty(), "the west hedge's ends stand clear of the river's water %s" % [wet_corners])
	for side: float in [-1.0, 1.0]:
		# Lanes on the bank (drifting towards the water), and straight at the hedge's end and the
		# water's edge. (The opening between the river's blocks and the hedge's end, about 0.6 m, is
		# narrower than the tamer even without the unseen wall; the wall keeps it shut if either moves.)
		for lane: Vector2 in [Vector2(WildLayout.RIVER_HALF + 0.1, 0.15), Vector2(WildLayout.RIVER_HALF + 0.6, 0.15), Vector2(gap.y - 0.2, 0.0), Vector2(WildLayout.RIVER_HALF, 0.0)]:
			var start := Vector2(-WildLayout.SIDE + 3.0, gap.x + side * lane.x)
			await place(start.x, start.y)
			var furthest: Array[float] = [0.0]
			var watch := func(at: Vector3) -> void:
				furthest[0] = minf(furthest[0], at.x)
			await walk(Vector2(-1.0, -side * lane.y), STEPS_PER_SECOND * 2, watch)
			var inner: float = -WildLayout.SIDE + TownLayout.HEDGE_THICKNESS / 2.0
			check(furthest[0] > inner, "walking west along the river's bank at %s the tamer stays inside the hedge (reached x %.2f)" % [start, furthest[0]])


## On the deck, walking sideways into either rail stops the tamer on the deck; beside the bridge,
## walking along it into the river stops at the rail's wall.
func rails_keep_to_the_deck() -> void:
	var axis: Vector2 = WildLayout.bridge_axis()
	var side := Vector2(-axis.y, axis.x)
	for sign_across: float in [-1.0, 1.0]:
		var start: Vector2 = WildLayout.BRIDGE_MIDDLE + axis * 0.5
		await place(start.x, start.y)
		var widest: Array[float] = [0.0]
		var lowest: Array[float] = [INF]
		var watch := func(at: Vector3) -> void:
			widest[0] = maxf(widest[0], absf(WildLayout.bridge_local(flat(at)).x))
			lowest[0] = minf(lowest[0], at.y - WildLayout.floor_height(at.x, at.z))
		await walk(Vector2(side.x, side.y) * sign_across, STEPS_PER_SECOND, watch)
		check(widest[0] < WildLayout.BRIDGE_WIDTH / 2.0, "walking into the bridge's rail the tamer stays on the deck (%.2f m from its middle)" % widest[0])
		check(lowest[0] > -ON_DECK, "and never sinks through it (%.2f m)" % lowest[0])


## Walks and runs over the bridge, south to north and back: the tamer gets across without sticking,
## its feet on the deck (never sinking or floating) all the way.
func walks_over_the_bridge() -> void:
	var axis: Vector2 = WildLayout.bridge_axis()
	var ends: float = WildLayout.BRIDGE_LENGTH / 2.0 + 1.2
	for slow: bool in [true, false]:
		for way: float in [1.0, -1.0]:
			var start: Vector2 = WildLayout.BRIDGE_MIDDLE - axis * ends * way
			var goal: Vector2 = WildLayout.BRIDGE_MIDDLE + axis * ends * way
			await place(start.x, start.y)
			if slow:
				Input.action_press(StoryControls.WALK_SLOW)
			var gap: Array[float] = [0.0]
			var watch := func(at: Vector3) -> void:
				if WildLayout.on_bridge(flat(at)):
					gap[0] = maxf(gap[0], absf(at.y - WildLayout.floor_height(at.x, at.z)))
			var limit: float = ends * 2.0 / (Tamer.WALK_SPEED if slow else Tamer.SPEED) * 1.5 + 1.0
			var reached: bool = await walk_to(goal, limit, 0.6, watch)
			Input.action_release(StoryControls.WALK_SLOW)
			await steps(10)
			var how: String = "walking" if slow else "running"
			check(reached, "%s %s over the bridge the tamer gets across (stuck at %s)" % [how, "north" if way > 0.0 else "south", tamer().global_position])
			check(gap[0] < ON_DECK, "%s over the bridge its feet stay on the deck (biggest gap %.3f m)" % [how, gap[0]])


## Rides the bike over the bridge both ways: across without sticking, on the deck all the way, the
## wheels touching it.
func rides_over_the_bridge() -> void:
	var axis: Vector2 = WildLayout.bridge_axis()
	var ends: float = WildLayout.BRIDGE_LENGTH / 2.0 + 2.0
	for way: float in [1.0, -1.0]:
		var start: Vector2 = WildLayout.BRIDGE_MIDDLE - axis * ends * way
		var goal: Vector2 = WildLayout.BRIDGE_MIDDLE + axis * (ends + 1.0) * way
		await place(start.x, start.y)
		tamer().rotation.y = deg_to_rad(WildLayout.bridge_turn() + (0.0 if way > 0.0 else 180.0))
		await steps(2)
		await get_on()
		check(tamer().is_riding(), "the tamer gets on the bike before the bridge")
		var gap: Array[float] = [0.0]
		var wheel_gap: Array[float] = [0.0]
		var watch := func(at: Vector3) -> void:
			if not WildLayout.on_bridge(flat(at)):
				return
			gap[0] = maxf(gap[0], absf(at.y - WildLayout.floor_height(at.x, at.z)))
			for front: bool in [true, false]:
				var wheel: Vector3 = tamer().bike().wheel(front).global_position
				if WildLayout.on_bridge(flat(wheel)):
					wheel_gap[0] = maxf(wheel_gap[0], absf(wheel.y - Bike.WHEEL_RADIUS - WildLayout.floor_height(wheel.x, wheel.z)))
		var reached: bool = await walk_to(goal, 6.0, 0.8, watch)
		check(reached, "riding %s over the bridge the bike gets across (stuck at %s)" % ["north" if way > 0.0 else "south", tamer().global_position])
		check(gap[0] < ON_DECK, "riding over the bridge the bike stays on the deck (biggest gap %.3f m)" % gap[0])
		check(wheel_gap[0] < WHEEL_TOUCH, "the wheels touch the deck (worst %.3f m off)" % wheel_gap[0])
		await get_off()


## Gets on the bike with B (as a player would) and waits until the mount move is over.
func get_on() -> void:
	await send(_key(KEY_B, true))
	await send(_key(KEY_B, false))
	await steps(ceili(Tamer.MOUNT_TIME * STEPS_PER_SECOND) + 2)


## Lets go, gets off and waits until the tamer stands on foot.
func get_off() -> void:
	let_go()
	if not tamer().is_riding():
		return
	await send(_key(KEY_B, true))
	await send(_key(KEY_B, false))
	var waited: int = 0
	while tamer().is_riding() and waited < 400:
		await steps(1)
		waited += 1


func _key(code: Key, pressed: bool) -> InputEventKey:
	var k := InputEventKey.new()
	k.physical_keycode = code
	k.keycode = code
	k.pressed = pressed
	return k


## With the deck's collision switched off (a bridge with no floor), the same walk over it is caught:
## the tamer drops into the river's bed and never stays on the deck.
func missing_deck_is_caught() -> void:
	var shape: CollisionShape3D = world().get_node("River/Deck/Shape") as CollisionShape3D
	shape.disabled = true
	var axis: Vector2 = WildLayout.bridge_axis()
	var start: Vector2 = WildLayout.BRIDGE_MIDDLE - axis * (WildLayout.BRIDGE_LENGTH / 2.0 + 1.2)
	await place(start.x, start.y)
	var gap: Array[float] = [0.0]
	var watch := func(at: Vector3) -> void:
		if WildLayout.on_bridge(flat(at)):
			gap[0] = maxf(gap[0], absf(at.y - WildLayout.floor_height(at.x, at.z)))
	await walk_to(WildLayout.BRIDGE_MIDDLE + axis * 2.0, 3.0, 0.6, watch)
	shape.disabled = false
	check(gap[0] > ON_DECK * 4.0, "a bridge with no deck is caught by the floor check (gap %.2f m)" % gap[0])
	await place(start.x, start.y)


## A foot landing over the river's water leaves no print (like the pond's).
func no_print_on_the_river() -> void:
	var marks: GroundMarks = world().get_node("GroundMarks") as GroundMarks
	var along: float = 15.0
	var flow: Vector2 = WildLayout.river_direction(along)
	var water_foot: Vector2 = WildLayout.river_point(along) + Vector2(-flow.y, flow.x) * (WildLayout.RIVER_HALF - 0.3)
	var before: int = marks.live_marks().size()
	# Landed at once: a physics step would push the tamer out of the river's edge.
	tamer().place_at(WildLayout.ground_at(water_foot.x + GroundMarks.FOOT_SIDE, water_foot.y + GroundMarks.FOOT_AHEAD))
	marks.foot_landed(0)
	check(marks.live_marks().size() == before, "a foot landing in the river's water leaves no print")
	await place(water_foot.x, water_foot.y)


## Footsteps on the bridge play the wood sound; the tyres too.
func bridge_sounds_wooden() -> void:
	var sound: StorySound = world().get_node("Sound") as StorySound
	var axis: Vector2 = WildLayout.bridge_axis()
	var start: Vector2 = WildLayout.BRIDGE_MIDDLE - axis * 3.0
	await place(start.x, start.y)
	Input.action_press(StoryControls.WALK_SLOW)
	var kinds: Array[StringName] = []
	var seen: Array[int] = [sound.steps_played]
	var watch := func(at: Vector3) -> void:
		if sound.steps_played != seen[0]:
			seen[0] = sound.steps_played
			if WildLayout.on_bridge(flat(at), 0.3) and absf(WildLayout.bridge_local(flat(at)).y) < WildLayout.BRIDGE_LENGTH / 2.0 - 0.5:
				kinds.append(sound.last_step_kind)
	await walk_to(WildLayout.BRIDGE_MIDDLE + axis * 3.0, 4.0, 0.5, watch)
	Input.action_release(StoryControls.WALK_SLOW)
	check(kinds.size() >= 3 and not kinds.has(GroundKind.DIRT) and not kinds.has(GroundKind.GRASS), "footsteps on the bridge knock like wood (%s)" % [kinds])
	var tyres: AudioStreamPlayer = sound.player(&"tyres") as AudioStreamPlayer
	await place(start.x, start.y)
	tamer().rotation.y = deg_to_rad(WildLayout.bridge_turn())
	await steps(2)
	await get_on()
	var heard: Array[String] = []
	var listen := func(_at: Vector3) -> void:
		if tyres.playing and tyres.stream != null and WildLayout.on_bridge(flat(tamer().global_position)):
			heard.append(tyres.stream.resource_path.get_file().get_basename())
	await walk_to(WildLayout.BRIDGE_MIDDLE + axis * 3.5, 4.0, 0.6, listen)
	check(heard.size() > 3 and heard.has("tyre-wood") and not heard.has("tyre-dirt"), "the bike's tyres roll over planks on the bridge (%s)" % [heard.slice(0, 3)])
	await get_off()


## The running water is heard by the river, louder at its edge than 10 m off; it sounds from the
## river's nearest point; with everything else at once on the bridge the mix stays under full scale.
func river_louder_nearby() -> void:
	var sound: StorySound = world().get_node("Sound") as StorySound
	var along: float = 42.0
	var flow: Vector2 = WildLayout.river_direction(along)
	var out := Vector2(-flow.y, flow.x)
	var close: Vector2 = WildLayout.river_point(along) + out * (WildLayout.RIVER_HALF + 0.6)
	if not wild_walkable(close):
		close = WildLayout.river_point(along) - out * (WildLayout.RIVER_HALF + 0.6)
	await place(close.x, close.y)
	await wait_frames(3)
	var near_river: float = float(sound.heard().get(&"river", 0.0))
	var player: Node3D = sound.player(&"river") as Node3D
	check(WildLayout.river_at(Vector2(player.global_position.x, player.global_position.z)).x < 0.1, "the running water sounds from the river")
	await place(9.0, -24.0)
	await wait_frames(3)
	var far: float = float(sound.heard().get(&"river", 0.0))
	check(near_river > 2.0 * far and near_river > 0.25, "the river is louder at its edge (%.3f) than 10 m off (%.3f)" % [near_river, far])
	await place(0.0, 5.0)
	await wait_frames(3)
	check(not sound.heard().has(&"river"), "in town, far from the river, it is paused (heard %s)" % sound.heard())
	var axis: Vector2 = WildLayout.bridge_axis()
	var start: Vector2 = WildLayout.BRIDGE_MIDDLE - axis * 2.5
	await place(start.x, start.y)
	var loudest: Array[float] = [0.0]
	var most: Array[int] = [0]
	var watch := func(_at: Vector3) -> void:
		var total: float = 0.0
		for tag: StringName in sound.heard():
			total += StorySound.WIND_GUST if tag == &"wind" else float(sound.heard()[tag])
		loudest[0] = maxf(loudest[0], total * StorySound.PEAK)
		most[0] = maxi(most[0], sound.heard().size())
	await walk_to(WildLayout.BRIDGE_MIDDLE + axis * 2.5, 3.0, 0.6, watch)
	check(loudest[0] <= 1.0, "running over the bridge by the pond the mix stays under full scale (%.2f)" % loudest[0])
	check(most[0] <= 6, "at most 6 sounds at once on the bridge (%d)" % most[0])
