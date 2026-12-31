extends WildTestKit
## Hearthfield's props and scenery: the prop models load within their
## triangle budgets and stand on the ground (or the platform's top), clear of the start, the gate and
## each other's story spots; the town's drawn triangles stay within 1.5x of the base number; the rail bank and the
## creek stop the tamer, with a gap for the footbridge; the ground draws Hearthfield's paths; the
## trees come in kinds, the coloured ones with their own crowns that fade with their tree; the string
## lights hang their bulbs; the signs carry their words; and the town's own sounds play where and when
## they should, the crossing lights blinking with the train.

## Every prop model (build_hearth_props.py), with where it lives (PropRows' folders).
const TOWN_MODELS: Array[String] = [
	"lamp-downtown", "lamp-banner", "bench-park", "platform-bench", "bike-rack", "news-box", "hydrant",
	"trash-bin", "brick-planter", "planter-wall", "chalkboard", "stall-apples", "stall-flowers",
	"apple-crates", "pumpkins", "hay-bale", "picnic-table", "string-bulb", "luggage-cart", "water-tank",
	"milk-churns", "crossbuck", "buffer-stop", "handcar", "mile-post", "flower-barrel", "mailbox",
	"little-library", "tire-swing", "birdbath", "clothes-line", "dog-house", "drinking-fountain", "veg-bed",
	"rose-arch", "wheelbarrow-cans", "sunflowers", "scarecrow", "notice-kiosk", "reading-statue", "duck",
	"garden-fence", "flower-border", "signal-post", "station-sign", "baggage", "pigeon", "pigeon-wings", "butterfly",
	"deer-body", "deer-head", "deer-stag-head",
]
const WILD_MODELS: Array[String] = ["bluebird-box", "canoe", "bbq-grill", "wheelbarrow-soil", "mile-post", "sign-post"]
## A prop's triangle budget, and the few big ones allowed more: the two market stalls
## (each a whole stall with its goods and awning) and the rose arch.
const PROP_BUDGET: int = 800
const BIG_PROPS: Dictionary[String, int] = {"stall-apples": 1500, "stall-flowers": 1500, "rose-arch": 950}
## A model's lowest point may sit this little below its foot (sunk into the ground) and no higher.
const SINK: Vector2 = Vector2(-0.1, 0.02)
## Hangs from the oak's branch above it, so it starts off the ground.
const HANGING: Array[String] = ["tire-swing"]
## The outdoors' drawn triangles and draw calls that the town's cost is measured against (counted as
## town_cost_stays_within_budget does; the town itself has about 409,000 and 374), and how many times these
## it may cost at most.
const BASE_TRIANGLES: int = 386759
const BASE_DRAWS: int = 319
const MOST_GROWTH: float = 1.5
## The painted houses' leaf cards and lit door panes, one draw each on six buildings, come on top of the
## 1.5x: they are nine of the 482 draws.
const HOUSE_DRAWS: int = 9
## So do the five of the clothing shop's wagon (assets/clothes/shop-wagon.glb). How many wild titans are about when it is
## counted moves the sum by up to ten.
const WAGON_DRAWS: int = 5
## The tamer's head (a crown must start above it).
const HEAD: float = 1.6
## Lights on the crossbucks: two per crossbuck.
const CROSSING_LIGHTS: int = 4


func run() -> void:
	models_keep_their_budgets()
	props_stand_on_the_ground()
	props_keep_clear_of_the_start_and_gate()
	tree_kinds_are_complete()
	creek_blockers_leave_the_bridge_gap()
	if not await open_story():
		return
	town_cost_stays_within_budget()
	ground_draws_hearth_paths()
	trees_draw_by_kind()
	string_lights_hang_their_bulbs()
	signs_carry_their_words()
	await rail_bank_stops_the_tamer()
	await creek_stops_the_tamer()
	await sounds_play_where_they_should()
	await train_blinks_the_crossing_lights()
	await tower_chimes_on_the_hour()
	await quiet_away_from_town()


static func triangles(mesh: Mesh) -> int:
	var count: int = 0
	for s: int in mesh.get_surface_count():
		var arrays: Array = mesh.surface_get_arrays(s)
		var indices: Variant = arrays[Mesh.ARRAY_INDEX]
		var has_indices: bool = indices != null and (indices as PackedInt32Array).size() > 0
		count += (indices as PackedInt32Array).size() / 3 if has_indices else (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size() / 3
	return count


func models_keep_their_budgets() -> void:
	for pair: Array in [[TOWN_MODELS, PropRows.TOWN], [WILD_MODELS, PropRows.WILD]]:
		for model: String in pair[0]:
			var mesh: Mesh = PropRows.prop_mesh(model, pair[1])
			check(mesh != null, "%s (%s) loads" % [model, pair[1]])
			if mesh == null:
				continue
			var budget: int = BIG_PROPS.get(model, PROP_BUDGET)
			var count: int = triangles(mesh)
			check(count > 0 and count <= budget, "%s keeps its budget (%d triangles, at most %d)" % [model, count, budget])


## Each model's lowest point is at its foot, so placed at a spot's height it stands on that ground; and
## every town prop stands at ground height, or on the depot platform's top.
func props_stand_on_the_ground() -> void:
	for pair: Array in [[TOWN_MODELS, PropRows.TOWN], [WILD_MODELS, PropRows.WILD]]:
		for model: String in pair[0]:
			if model in ["string-bulb", "duck", "pigeon-wings", "butterfly", "deer-head", "deer-stag-head"] or model in HANGING:
				continue
			var mesh: Mesh = PropRows.prop_mesh(model, pair[1])
			if mesh == null:
				continue
			var low: float = mesh.get_aabb().position.y
			check(low >= SINK.x and low <= SINK.y, "%s stands on its foot (lowest point %.3f m)" % [model, low])
	# The ground, the depot platform's (and the rail bank's) top, or the rails' top (the handcar's wheels).
	var heights: Array[float] = [0.0, TownLayout.PLATFORM_TOP, HearthScenery.BANK_TOP, HearthScenery.RAIL_TOP - 0.02]
	for spot: Array in TownLayout.PROPS:
		var y: float = (spot[1] as Vector3).y
		check(heights.any(func(h: float) -> bool: return is_equal_approx(y, h)), "%s at %s stands on the ground, the platform or the rails" % [spot[0], spot[1]])


## No prop's blocking box covers the tamer's start, the gate's way through or the trail's middle line.
func props_keep_clear_of_the_start_and_gate() -> void:
	var keep: Array[Vector3] = [TownLayout.START, Vector3(0.0, 0.0, -TownLayout.HALF + 1.0)]
	for z: float in range(-16, 16, 2):
		keep.append(Vector3(0.0, 0.0, z))
	for spot: Array in TownLayout.prop_spots():
		if not TownLayout.prop_blocks(spot[0]):
			continue
		var box: AABB = TownLayout.prop_box(spot[0], spot[1], float(spot[2])).grow(TAMER_RADIUS)
		for at: Vector3 in keep:
			check(not (at.x > box.position.x and at.x < box.end.x and at.z > box.position.z and at.z < box.end.z),
				"%s at %s keeps clear of %s" % [spot[0], spot[1], at])


func tree_kinds_are_complete() -> void:
	check(TownLayout.TREE_KINDS.size() == TownLayout.TREES.size(), "every town tree has a kind (%d kinds, %d trees)" % [TownLayout.TREE_KINDS.size(), TownLayout.TREES.size()])
	for kind: String in TownLayout.TREE_KINDS:
		check(TownLayout.TREE_LOOKS.has(kind), "the %s kind has a look" % kind)


## The creek's blockers stop at the footbridge (x -10.8 to -9.2) and run on either side of it.
func creek_blockers_leave_the_bridge_gap() -> void:
	var gap := Vector2(-10.8, -9.2)
	var west: bool = false
	var east: bool = false
	for block: Array in HearthScenery.blocks():
		var middle: Vector3 = block[0]
		var size: Vector3 = block[1]
		if absf(middle.z - HearthScenery.CREEK_Z) > 0.01:
			continue
		var from: float = middle.x - size.x / 2.0
		var to: float = middle.x + size.x / 2.0
		check(to <= gap.x + 0.01 or from >= gap.y - 0.01, "a creek blocker (x %.1f to %.1f) keeps out of the footbridge's gap" % [from, to])
		west = west or is_equal_approx(to, gap.x)
		east = east or is_equal_approx(from, gap.y)
	check(west and east, "the creek is blocked right up to the footbridge on both sides")


## What the outdoors draws: every prop copy, tree crown and trunk, and the scenery's meshes. Static (no
## GPU needed): the sum of each drawn mesh's triangles times its copies, and a draw call per mesh
## surface or MultiMesh row (frame cost: within 1.5x of the base numbers). The other rooms are counted;
## the gym's hall, with its gates, banners and centrepieces, is not: it
## stands far off the town, never in the outdoor camera's sight, and test_gym_view.gd holds a limit for it.
## The two base numbers include a plain gym (5 draw calls, about 44,000 triangles), so the town's limit is that much looser.
func town_cost_stays_within_budget() -> void:
	var total: int = 0
	var draws: int = 0
	var hall: Node = world().get_node("Rooms/Gym")
	for found: Node in world().find_children("*", "GeometryInstance3D", true, false):
		var shape := found as GeometryInstance3D
		if hall.is_ancestor_of(shape):
			continue
		if not shape.is_visible_in_tree() or shape.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
			continue
		if shape is MultiMeshInstance3D:
			var multi: MultiMesh = (shape as MultiMeshInstance3D).multimesh
			if multi != null and multi.mesh != null:
				total += triangles(multi.mesh) * (multi.visible_instance_count if multi.visible_instance_count >= 0 else multi.instance_count)
				draws += 1
		elif shape is MeshInstance3D and (shape as MeshInstance3D).mesh != null:
			total += triangles((shape as MeshInstance3D).mesh)
			draws += (shape as MeshInstance3D).mesh.get_surface_count()
	print("TOWN COST triangles=%d draws=%d" % [total, draws])
	check(draws <= int(BASE_DRAWS * MOST_GROWTH) + HOUSE_DRAWS + WAGON_DRAWS, "the outdoors makes at most %.1fx the base draw calls, and the houses' and the wagon's %d (%d, base %d)" % [MOST_GROWTH, HOUSE_DRAWS + WAGON_DRAWS, draws, BASE_DRAWS])
	check(total <= int(BASE_TRIANGLES * MOST_GROWTH), "the outdoors draws at most %.1fx the base triangles (%d, base %d)" % [MOST_GROWTH, total, BASE_TRIANGLES])


func ground_draws_hearth_paths() -> void:
	# The crosswalk's stripes lie inside Main Street, not on its kerbs.
	var street: Array = TownLayout.PATHS[1]
	var north: float = (street[0] as Vector3).z - (street[1] as Vector2).y / 2.0
	var south: float = (street[0] as Vector3).z + (street[1] as Vector2).y / 2.0
	check(HearthGround.STRIPE_Z[0] >= north and HearthGround.STRIPE_Z[-1] + HearthGround.STRIPE_WIDTH <= south,
		"the crosswalk lies inside Main Street (z %.2f to %.2f, street %.2f to %.2f)" % [HearthGround.STRIPE_Z[0], HearthGround.STRIPE_Z[-1] + HearthGround.STRIPE_WIDTH, north, south])
	var ground: MeshInstance3D = world().get_node("Ground/Grass") as MeshInstance3D
	var look := ground.get_active_material(0) as ShaderMaterial
	check(look != null and look.get_shader_parameter(&"hearth_ground") == true, "the ground draws Hearthfield's paths")
	if look == null:
		return
	var paths: Array = look.get_shader_parameter(&"path_look")
	check(paths.size() >= TownLayout.PATHS.size() and int(paths[0]) == HearthGround.GRAVEL and int(paths[1]) == HearthGround.HERRINGBONE,
		"the trail is gravel and Main Street herringbone brick (%s)" % [paths])
	check(look.get_shader_parameter(&"creek_hole") == HearthScenery.ground_holes()[0] and (look.get_shader_parameter(&"pool_hole") as Vector3).is_equal_approx(Vector3(HearthScenery.ground_holes()[1].x, HearthScenery.ground_holes()[1].y, HearthScenery.ground_holes()[1].z)),
		"the ground opens for the creek and the pool")


func trees_draw_by_kind() -> void:
	var rows: StoryTrees = world().get_node("TreeRows") as StoryTrees
	var spots: Array[Transform3D] = StoryTrees.spots()
	var poplar: int = TownLayout.TREE_KINDS.find("poplar")
	var oak: int = TownLayout.TREE_KINDS.find("oak")
	var tall_poplar: float = spots[poplar].basis.y.length() / spots[poplar].basis.x.length()
	var broad_oak: float = spots[oak].basis.y.length() / spots[oak].basis.x.length()
	check(tall_poplar > broad_oak + 0.4, "a poplar grows tall and thin, an oak broad (height to width %.2f and %.2f)" % [tall_poplar, broad_oak])
	# Each town tree's crown, at its own height, starts above the tamer's head, and below the head only
	# the trunk stands, inside the blocking circle.
	var crown: AABB = (LookProps.meshes().Tree_FarCrown as Mesh).get_aabb()
	var trunk: AABB = (LookProps.meshes().Tree_FarTrunk as Mesh).get_aabb()
	for i: int in TownLayout.TREES.size():
		var up: float = spots[i].basis.y.length()
		var across: float = spots[i].basis.x.length()
		var starts: float = spots[i].origin.y + crown.position.y * up
		check(starts >= HEAD, "the %s at %s has its crown above the tamer's head (from %.2f m)" % [TownLayout.TREE_KINDS[i], TownLayout.TREES[i], starts])
		check(trunk.size.x / 2.0 * across <= TownLayout.TREE_RADIUS, "the %s's trunk stands inside its blocking circle" % TownLayout.TREE_KINDS[i])
	for i: int in TownLayout.TREES.size():
		var kind: String = TownLayout.TREE_KINDS[i]
		var tinted: Array = rows.kind_crown_of(i)
		if kind in StoryTrees.GREEN_KINDS:
			check(tinted.is_empty(), "tree %d (%s) keeps the style's green crown" % [i, kind])
			continue
		check(not tinted.is_empty(), "tree %d (%s) has its own coloured crown" % [i, kind])
		if tinted.is_empty():
			continue
		var row: MultiMeshInstance3D = tinted[0]
		var look := row.material_override as ShaderMaterial
		check(row.multimesh.mesh == ModelRows.parts_of(StoryTrees.KIND_CROWNS % kind)[0][0], "the %s wears its kind's own crown" % kind)
		check(look.get_shader_parameter(&"fade_by_instance") == true, "the %s crowns fade copy by copy" % kind)
		# (A headless run keeps no MultiMesh transforms or custom data: count the copies.)
		var of_kind: int = TownLayout.TREE_KINDS.count(kind)
		check(row.multimesh.instance_count == of_kind, "every %s has its coloured crown (%d of %d)" % [kind, row.multimesh.instance_count, of_kind])


func string_lights_hang_their_bulbs() -> void:
	var scenery: HearthScenery = world().get_node("HearthScenery") as HearthScenery
	for found: Node in scenery.find_children("*", "MultiMeshInstance3D", true, false):
		if String(found.name).contains("Duck"):
			check((found as MultiMeshInstance3D).cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, "the pool's ducks cast no shadow")
	check(scenery.bulb_count() >= 15, "the market's string lights hang their bulbs (%d)" % scenery.bulb_count())
	var bulbs: MultiMeshInstance3D = scenery.get_node("StringBulbs") as MultiMeshInstance3D
	var props: PropRows = world().get_node("Props") as PropRows
	check(bulbs.material_override == props.glow_material(), "the bulbs glow with the lamps at dusk")


func signs_carry_their_words() -> void:
	var signs: Node = world().get_node("HearthScenery/Signs")
	var words: Array[String] = []
	for found: Node in signs.find_children("*", "Label3D", true, false):
		words.append((found as Label3D).text)
	for sign: Array in HearthScenery.SIGNS:
		check(str(sign[0]) in words, "the sign at %s reads \"%s\"" % [sign[1], str(sign[0]).replace("\n", " / ")])
	check("Main St" in words and "Trail" in words, "the street sign reads Main St and Trail")


## Walking south down the trail's east side towards the rails, the tamer stops at the bank's foot.
func rail_bank_stops_the_tamer() -> void:
	await place(6.0, 13.0)
	var furthest: float = -INF
	await walk(Vector2(0.0, 1.0), STEPS_PER_SECOND * 3, func(at: Vector3) -> void: furthest = maxf(furthest, at.z))
	check(furthest < HearthScenery.BANK_BLOCK_FROM, "the rail bank stops the tamer (got to z %.2f, bank from %.2f)" % [furthest, HearthScenery.BANK_BLOCK_FROM])


## Walking south into the creek west of the footbridge, the tamer stops at its north bank; walking
## round the pool's east side it never steps into the pool.
func creek_stops_the_tamer() -> void:
	await place(-13.0, -12.0)
	var furthest: float = INF
	await walk(Vector2(0.0, -1.0), STEPS_PER_SECOND * 3, func(at: Vector3) -> void: furthest = minf(furthest, at.z))
	var bank: float = HearthScenery.CREEK_Z + (HearthScenery.CREEK_WIDTH - 0.3) / 2.0
	check(furthest > bank, "the creek stops the tamer at its north bank (got to z %.2f, bank %.2f)" % [furthest, bank])
	await place(-5.0, -11.5)
	var nearest: float = INF
	var pool: Vector3 = HearthScenery.pool_block()[0]
	await walk(Vector2(0.0, -1.0), STEPS_PER_SECOND * 3, func(at: Vector3) -> void: nearest = minf(nearest, Vector2(at.x - pool.x, at.z - pool.z).length()))
	check(nearest > float(HearthScenery.pool_block()[1]), "the splash pool stops the tamer at its rim (came within %.2f m)" % nearest)


func sounds() -> HearthSounds:
	return world().get_node("HearthSounds") as HearthSounds


func sounds_play_where_they_should() -> void:
	var day: DayCycle = world().get_node("DayCycle") as DayCycle
	day.held = true
	day.time = 0.5
	day.apply()
	await place(6.0, 5.0)
	await steps(4)
	check(sounds().gain_of(&"market") > 0.05, "by day the market murmurs beside the stalls (%.3f)" % sounds().gain_of(&"market"))
	check(sounds().gain_of(&"peepers") == 0.0, "no peepers sing in the town at noon")
	await place(-11.0, -12.5)
	await steps(4)
	check(sounds().gain_of(&"creek") > 0.05, "the creek runs beside the tamer (%.3f)" % sounds().gain_of(&"creek"))
	check(is_equal_approx((sounds().get_node("Creek") as AudioStreamPlayer3D).pitch_scale, 1.2), "the creek is the river's water, pitched up")
	day.time = 0.85
	day.apply()
	await place(6.0, -36.0)
	await steps(4)
	check(sounds().gain_of(&"peepers") > 0.03, "in the evening the peepers sing at the lake (%.3f)" % sounds().gain_of(&"peepers"))
	check(sounds().gain_of(&"market") < 0.01, "the market is quiet at night, far off (%.3f)" % sounds().gain_of(&"market"))
	day.time = 0.5
	day.apply()
	day.held = false


func train_blinks_the_crossing_lights() -> void:
	var lights: Array[MeshInstance3D] = sounds().crossing_lights()
	check(lights.size() == CROSSING_LIGHTS, "each crossbuck has two red lights (%d)" % lights.size())
	check(not sounds().lights_on(), "the crossing lights are off with no train")
	var trains: int = sounds().trains
	sounds().train()
	check(sounds().trains == trains + 1, "a train passes")
	# Stepped by hand (not the clock): tenths of a second through the blink, then past its end.
	var seen_left: bool = false
	var seen_right: bool = false
	var both: bool = false
	for i: int in 20:
		sounds()._process(0.1)
		seen_left = seen_left or lights[0].visible
		seen_right = seen_right or lights[1].visible
		both = both or (lights[0].visible and lights[1].visible)
	check(not both, "a crossbuck's two lights take turns")
	check(seen_left and seen_right, "both lights blink while the train passes")
	for i: int in int((HearthSounds.TRAIN_BLINK + 0.5) / 0.1):
		sounds()._process(0.1)
	check(not sounds().lights_on(), "the lights go out once the train has passed")
	# A sounding horn follows the volume (StorySound's setting).
	var story_sound: StorySound = world().get_node("Sound") as StorySound
	sounds().train()
	story_sound.volume = 0.25
	sounds()._process(0.01)
	var horn: AudioStreamPlayer3D = sounds().get_node("Horn") as AudioStreamPlayer3D
	check(is_equal_approx(db_to_linear(horn.volume_db), HearthSounds.HORN * 0.25), "a horn already sounding follows the volume (%.3f)" % db_to_linear(horn.volume_db))
	story_sound.volume = 1.0
	for i: int in int((HearthSounds.TRAIN_BLINK + 0.5) / 0.1):
		sounds()._process(0.1)


func tower_chimes_on_the_hour() -> void:
	var day: DayCycle = world().get_node("DayCycle") as DayCycle
	var chimes: int = sounds().chimes
	day.time = (HearthSounds.CHIME_EVERY * 4 - 0.02) / 24.0
	await process_frame
	await process_frame
	day.time = (HearthSounds.CHIME_EVERY * 4 + 0.02) / 24.0
	await process_frame
	await process_frame
	check(sounds().chimes == chimes + 1, "the clock tower chimes on its hour (%d chimes)" % (sounds().chimes - chimes))
	day.time = (HearthSounds.CHIME_EVERY * 4 + 1.02) / 24.0
	await process_frame
	await process_frame
	check(sounds().chimes == chimes + 1, "and not on the hours between")


## Away in another place (Hearthfield's world hidden) no train comes, the loops fall silent and the
## crossing lights stay dark; back home it all goes on.
func quiet_away_from_town() -> void:
	var trains: int = sounds().trains
	sounds().hide()
	sounds().train_in = 0.0
	await process_frame
	await process_frame
	check(sounds().trains == trains, "no train comes while the town is hidden")
	check(not sounds().lights_on(), "the crossing lights stay dark away")
	for tag: StringName in HearthSounds.LAYERS:
		check(sounds().gain_of(tag) == 0.0, "the %s is silent away" % tag)
	var day: DayCycle = world().get_node("DayCycle") as DayCycle
	var chimes: int = sounds().chimes
	day.time = (HearthSounds.CHIME_EVERY * 5 + 0.5) / 24.0
	await process_frame
	await process_frame
	sounds().show()
	await process_frame
	await process_frame
	check(sounds().trains == trains + 1, "back in town the waiting train comes")
	check(sounds().chimes == chimes, "an hour passed while away does not chime on coming back")
