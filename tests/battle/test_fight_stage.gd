extends GameTest
## The fight's stage is built from where the fight starts (FightStage, FightPlaces): every place's
## wild area, town, gym and villain night has its own look; a story fight picks its stage from where
## the tamer stands; and no camera the fight uses (its own, the level-up close-ups, every anime
## shot for every foe size and both titan spots) sees the edge of the world or a solid thing in
## front of a titan or a trainer. Made-up data only; the story part uses a throw-away save under
## user://tests, deleted at the end, never the player's.

## A second pair of titan spots beside the fight's own (BattleScreen): the fight's screen
## may move to them, so the stage must hold for both.
const PROTO_MINE: Vector3 = Vector3(-1.7, 0.0, 1.1)
const PROTO_FOE: Vector3 = Vector3(1.7, 0.0, -0.9)
## Heights checked on each titan (a stage-3 kaiju stands 2.2 m) and each trainer (m).
const TITAN_HEIGHTS: Array[float] = [0.3, 1.0, 2.0]
const PERSON_HEIGHTS: Array[float] = [0.5, 1.2, 1.7]
## The stage's own meshes outside the grass and flowers (buildings, props, ground, paving, pads, ring)
## stay under this many triangles (the grass and flowers are thinned to the cameras at run time).
## Hearthfield measures 73964 and Cinder Hollow 67809, with buildings made of the painted
## kit (house_kit.py): far off they are drawn at their lower details (LODs), which this count leaves out.
const SOLID_TRIANGLES: int = 74500
## In a trainer's close-up, nothing solid stands this far behind them on the line from the camera (m).
const BEHIND_CLEAR: float = 10.0


func run() -> void:
	where_follows_the_fight()
	the_field_leaves_room()
	await every_stage_builds()
	no_camera_sees_the_edge()
	await no_camera_is_blocked()
	await the_story_picks_the_stage()


## The holes that take the field's rocks out: every rock inside the ring; and the trees are the place's
## own, as many as it says. (The headless renderer keeps no MultiMesh data, so the holes are checked here.)
func the_field_leaves_room() -> void:
	for place: String in GamePlaces.ORDER:
		var look: Dictionary = FightPlaces.look(place)
		var holes: Array[Vector3] = FightStage.field_holes([BattleScreen.MINE_AT, BattleScreen.FOE_AT])
		var trees: Array[Vector4] = FightPlaces.trees_of(look)
		var plants: Array[Vector4] = FightPlaces.plants_of(look)
		check(plants.size() >= 3, "%s's field has its own trees (%d)" % [place, plants.size()])
		var kept: Array[Vector4] = FightPlaces.trees_of(look.merged({"trees": 2}, true))
		check(kept == trees.slice(0, 2), "\"trees\" keeps the first so many")
		for tree: Vector4 in trees:
			LookLand.set_shape(look.get("path", {}), look.get("water", {}))
			check(LookLand.bare_reach(Vector2(tree.x, tree.y)) > LookProps.TRUNK_REACH * tree.w * 0.5, "%s: the tree at %s is not in the path or the creek" % [place, tree])
			LookLand.set_shape()
		for rock: Vector4 in LookProps.BIG_ROCKS + LookProps.SMALL_ROCKS:
			var at := Vector3(rock.x, 0.0, rock.y)
			var middle: Vector3 = (BattleScreen.MINE_AT + BattleScreen.FOE_AT) / 2.0
			if Vector2(at.x - middle.x, at.z - middle.z).length() < FightStage.CLEAR_RING:
				check(FightStage.in_hole(at, holes), "%s leaves out the rock in the ring at %s" % [place, at])
	check(FightStage.in_hole(Vector3(1.0, 0.0, -2.0), [Vector3(1.0, -2.5, 1.0)] as Array[Vector3]), "a hole holds a foot inside it")
	check(not FightStage.in_hole(Vector3(1.0, 0.0, -4.0), [Vector3(1.0, -2.5, 1.0)] as Array[Vector3]), "a hole leaves a foot outside it")


func where_follows_the_fight() -> void:
	var w: Dictionary = FightPlaces.where("shellport", true)
	check(w["place"] == "shellport" and w["setting"] == FightPlaces.WILD and w["wild"], "a wild fight in Shellport is Shellport's wild area")
	w = FightPlaces.where("cinder-hollow", false)
	check(w["setting"] == FightPlaces.TOWN and not w["wild"], "a fight in a town is its square")
	w = FightPlaces.where("galecrest", false, "gale")
	check(w["setting"] == FightPlaces.GYM and w["gym"] == "gale", "a gym fight is at the gym, with its id")
	w = FightPlaces.where("starfall-summit", true, "", true)
	check(w["setting"] == FightPlaces.VILLAIN and w["wild"], "a villain met in the wild gets the night stage there")
	w = FightPlaces.where("nowhere", true)
	check(w["place"] == GamePlaces.HEARTHFIELD, "an unknown place falls back to Hearthfield")
	for who: String in ["Hacker Lord", "Dark Lord", "Hackeen", "Hackerlord", "dark-lord"]:
		check(FightPlaces.is_villain(who), "%s is a villain (however the name is written)" % who)
	check(not FightPlaces.is_villain("Zorblax") and not FightPlaces.is_villain("Cristal Lord"), "a plain trainer is not a villain")
	for id: String in GameGyms.ORDER:
		check(FightPlaces.gym_id_of(GameGyms.of(id), GamePlaces.HEARTHFIELD) == id, "gym data %s gives back its id" % id)
		check(FightPlaces.GYM_COLOURS.has(id), "gym %s has a colour" % id)
	for place: String in GamePlaces.ORDER:
		check(FightPlaces.LOOKS.has(place), "%s has a fight look" % place)


## Every place and setting builds its own stage, with the parts that setting has and no others.
func every_stage_builds() -> void:
	var kinds: Dictionary = {}
	for place: String in GamePlaces.ORDER:
		for setting: String in FightPlaces.SETTINGS:
			var stage: Node3D = await build(place, setting)
			var name: String = "%s %s" % [place, setting]
			var set_node: FightSet = stage.get_node_or_null("FightSet") as FightSet
			check(set_node != null and set_node.ring != null and set_node.weather != null,
				"%s: the ring and particles are there" % name)
			if set_node == null:
				stage.free()
				continue
			var town: bool = not setting in [FightPlaces.WILD, FightPlaces.NIGHT]
			check((stage.get_node_or_null("Town") != null) == town, "%s: a square only in town, gym and villain fights" % name)
			check((stage.get_node_or_null("Props") != null) == not town, "%s: the field's trees and rocks only in the wild" % name)
			check((stage.get_node_or_null("Town/BuildingGym") != null) == (setting == FightPlaces.GYM), "%s: the gym stands only in a gym fight" % name)
			check(set_node.spotlights.size() == (2 if setting == FightPlaces.GYM else 0), "%s: spotlights only at the gym" % name)
			check((set_node.bolt != null) == (setting == FightPlaces.VILLAIN), "%s: lightning only for a villain" % name)
			var env: Environment = (stage.get_node("LookEnvironment") as WorldEnvironment).environment
			check((env.sky.sky_material.get_shader_parameter(&"top_colour") == FightPlaces.NIGHT_SKY_TOP) == FightPlaces.is_night(setting), "%s: the night sky only for a villain and a dark titan" % name)
			for i: int in 2:
				var pad: MeshInstance3D = stage.get_node_or_null("Pad%d" % i) as MeshInstance3D
				check(pad != null, "%s: pad %d is there" % [name, i])
				if pad != null:
					var box: AABB = pad.transform * pad.get_aabb()
					check(is_equal_approx(box.end.y, BattleScreen.PAD_TOP) and box.position.y < -0.2, "%s: pad %d's top is the titans' ground" % [name, i])
			# Every grass material (the blades and the field's tall clumps) wears the place's colours.
			check((stage.get_node_or_null("Town/Arena") != null) == (setting == FightPlaces.GYM), "%s: a gym's own arena only in a gym fight" % name)
			check((stage.get_node_or_null("FieldRing") != null) == (not town), "%s: the old ring of stones only in the field" % name)
			var lawn: MeshInstance3D = stage.get_node_or_null("Lawn") as MeshInstance3D
			check((lawn != null) == not town, "%s: grass painted on the ground only in the field" % name)
			if lawn != null:
				var ground: MeshInstance3D = stage.get_node("Ground") as MeshInstance3D
				var share: float = float((lawn.mesh as ArrayMesh).surface_get_array_index_len(0)) / (ground.mesh as ArrayMesh).surface_get_array_index_len(0)
				check(share > 0.05 and share < 0.4, "%s: and only near the fight (%.2f of the ground's triangles)" % [name, share])
				check(lawn.transform == ground.transform, "%s: exactly on the ground" % name)
			var tips: Dictionary = {}
			for found: Node in stage.find_children("*", "MultiMeshInstance3D", true, false):
				var m: ShaderMaterial = (found as MultiMeshInstance3D).material_override as ShaderMaterial
				if m != null and m.shader != null and m.shader.resource_path == LookGrass.SHADER:
					tips[m.get_shader_parameter(&"tip_light")] = true
			check(tips.size() == 1 and not tips.has(null), "%s: all the grass has one colour, the place's (%s)" % [name, tips.keys()])
			var tris: int = solid_triangles(stage)
			check(tris < SOLID_TRIANGLES, "%s: the stage's buildings, props and ground stay under %d triangles (%d)" % [name, SOLID_TRIANGLES, tris])
			kinds["%s|%s" % [set_node.ring_colour().to_html(), set_node.weather_kind_colour().to_html()]] = true
			if setting == FightPlaces.VILLAIN:
				set_node.strike()
				check(set_node.bolt.visible and set_node.bolt.mesh != null, "%s: a strike shows a bolt" % name)
			stage.free()
	# Each place looks its own: the ring and particle colours differ from place to place.
	check(kinds.size() >= GamePlaces.ORDER.size() + 2, "the places and settings do not all look the same (%d looks)" % kinds.size())


func build(place: String, setting: String, mine: Vector3 = BattleScreen.MINE_AT, foe: Vector3 = BattleScreen.FOE_AT) -> Node3D:
	var stage := Node3D.new()
	root.add_child(stage)
	var gym: String = GamePlaces.gym_of(place) if setting == FightPlaces.GYM else ""
	var w: Dictionary = FightPlaces.where(place, setting in [FightPlaces.WILD, FightPlaces.NIGHT], gym, setting == FightPlaces.VILLAIN, null, setting == FightPlaces.NIGHT)
	FightStage.add_to(stage, [mine, foe], BattleScreen.PAD_TOP, views(mine), 40.0, w)
	await process_frame
	return stage


## The fight's own camera and the level-up close-ups (BattleScreen._build_stage), at 40 degrees.
func views(mine: Vector3) -> Array[Transform3D]:
	var camera := Transform3D(Basis(), FightCamera.WIDE_EYE).looking_at(FightCamera.WIDE_LOOK, Vector3.UP)
	var out: Array[Transform3D] = [camera]
	for stage: int in BattleScreen.STAGE_TALL:
		var near: Transform3D = GrowthScene.close_up(mine + Vector3(0.0, BattleScreen.PAD_TOP, 0.0), BattleScreen.STAGE_TALL[stage])
		out.append(near)
	return out


## Every camera to check for titans at `mine` and `foe`: [name, view, fov].
func cameras(mine: Vector3, foe: Vector3) -> Array[Array]:
	var out: Array[Array] = []
	for v: Transform3D in views(mine):
		out.append(["game", v, 40.0])
	for shot: Array in FightStage.all_shots(mine, foe):
		out.append([shot[0], FightStage.shot_view(shot), shot[3]])
	# The game's fight screen cuts between its own shots (FightCamera), for every size of titan.
	for tall: float in BattleScreen.STAGE_TALL.values():
		var real := FightCamera.new()
		real.set_up(mine, foe, tall, tall)
		for key: String in real.shots:
			var shot: FightCamera.Shot = real.shots[key]
			out.append(["fight %s %.2f" % [key, tall], Transform3D(Basis(), shot.eye).looking_at(shot.look, Vector3.UP), shot.fov])
		real.free()
	return out


func solid_triangles(stage: Node3D) -> int:
	var total: int = 0
	for found: Node in stage.find_children("*", "MeshInstance3D", true, false):
		var mesh: Mesh = (found as MeshInstance3D).mesh
		# A shadow-only copy is drawn at its cheapest level of detail, into the shadow only.
		if mesh == null or (found as MeshInstance3D).cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
			continue
		for s: int in mesh.get_surface_count():
			var arrays: Array = mesh.surface_get_arrays(s)
			var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX] != null else PackedInt32Array()
			total += indices.size() / 3 if not indices.is_empty() else (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size() / 3
	return total


## The ground is the same disc everywhere: no camera, from either pair of titan spots, looks past
## its edge or stands under it.
func no_camera_sees_the_edge() -> void:
	for spots: Array in [[BattleScreen.MINE_AT, BattleScreen.FOE_AT], [PROTO_MINE, PROTO_FOE]]:
		for cam: Array in cameras(spots[0], spots[1]):
			check(not FightStage.sees_edge(cam[1], cam[2]), "the %s camera at %s sees no edge of the world" % [cam[0], (cam[1] as Transform3D).origin])
	# The check itself: a camera low over the rim, looking out, does see the edge.
	var out_there := Transform3D(Basis(), Vector3(0.0, 1.0, -LookGround.RADIUS + 5.0)).looking_at(Vector3(0.0, 0.5, -LookGround.RADIUS - 50.0), Vector3.UP)
	check(FightStage.sees_edge(out_there, 40.0), "a camera at the rim looking out sees the edge (the check works)")
	# A ray that meets the ground right at the rim meets it (no false edge from a long last step).
	var rim_y: float = LookGround.surface_height(Vector2(0.0, -LookGround.RADIUS))
	var eye := Vector3(0.0, rim_y + 30.0, -LookGround.RADIUS + 40.0)
	var to_rim: Vector3 = (Vector3(0.0, rim_y - 0.5, -LookGround.RADIUS + 0.2) - eye).normalized()
	check(FightStage.ground_hit(eye, to_rim) != INF, "a ray down onto the rim meets the ground")
	var under := Transform3D(Basis(), Vector3(0.0, -1.0, 4.0)).looking_at(Vector3.ZERO, Vector3.UP)
	check(FightStage.sees_edge(under, 40.0), "a camera under the ground counts as seeing the edge")


## No solid thing (a building, a tree, a rock, a lamp, a bench, a well) stands between any camera and
## a titan or a trainer, or round the ring, in any stage.
func no_camera_is_blocked() -> void:
	for place: String in GamePlaces.ORDER:
		for setting: String in FightPlaces.SETTINGS:
			for spots: Array in [[BattleScreen.MINE_AT, BattleScreen.FOE_AT], [PROTO_MINE, PROTO_FOE]]:
				var mine: Vector3 = spots[0]
				var foe: Vector3 = spots[1]
				var stage: Node3D = await build(place, setting, mine, foe)
				var solids: Array[AABB] = []
				solids.assign(stage.get_meta(&"fight_solids", []))
				var name: String = "%s %s" % [place, setting]
				check(not solids.is_empty(), "%s: the stage lists its solid things" % name)
				var targets: Array[Vector3] = []
				for at: Vector3 in [mine, foe]:
					for h: float in TITAN_HEIGHTS:
						targets.append(at + Vector3(0.0, h, 0.0))
				for at: Vector3 in [mine + FightStage.TAMER_FROM_MINE, foe + FightStage.LEADER_FROM_FOE]:
					for h: float in PERSON_HEIGHTS:
						targets.append(at + Vector3(0.0, h, 0.0))
				var blocked: Array[String] = []
				for cam: Array in cameras(mine, foe):
					var eye: Vector3 = (cam[1] as Transform3D).origin
					for target: Vector3 in targets:
						var box: AABB = FightStage.blocker(eye, target, solids)
						if box.size != Vector3.ZERO:
							blocked.append("%s -> %s by %s" % [cam[0], target, box])
				check(blocked.is_empty(), "%s (titans at %s, %s): no camera is blocked %s" % [name, mine, foe, blocked.slice(0, 3)])
				# A trainer's close-up: nothing grows out of their head (no lamp or trunk right behind them).
				var behind: Array[String] = []
				for shot: Array in FightStage.all_shots(mine, foe):
					if shot[0] not in ["tamer", "tamer_end", "leader"]:
						continue
					var person: Vector3 = shot[2]
					var away: Vector3 = (person - (shot[1] as Vector3)).normalized()
					var box: AABB = FightStage.blocker(person, person + away * BEHIND_CLEAR, solids)
					if box.size != Vector3.ZERO:
						behind.append("%s by %s" % [shot[0], box])
				check(behind.is_empty(), "%s (titans at %s, %s): nothing stands right behind a trainer %s" % [name, mine, foe, behind.slice(0, 2)])
				var middle: Vector3 = (mine + foe) / 2.0
				for box: AABB in solids:
					var near: Vector2 = Vector2(clampf(middle.x, box.position.x, box.end.x), clampf(middle.z, box.position.z, box.end.z))
					check(near.distance_to(Vector2(middle.x, middle.z)) > FightStage.CLEAR_RING, "%s: nothing solid inside the ring (%s)" % [name, box])
				stage.free()


## A fight in Story Mode gets the stage of where the tamer stands: the town or the wild area.
func the_story_picks_the_stage() -> void:
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	var file: String = "user://tests/%s/fight-stage-save.json" % checkout
	for suffix: String in ["", ".bak", ".tmp"]:
		DirAccess.remove_absolute(file + suffix)
	GameSave.of(root).use_file(file)
	await GameRouter.of(root).go("story")
	await settle()
	var screen: StoryScreen = current_scene as StoryScreen
	var life: BattleLife = screen.get_node_or_null("BattleLife") as BattleLife
	check(life != null, "Story Mode has its battle side")
	if life == null:
		for suffix: String in ["", ".bak", ".tmp"]:
			DirAccess.remove_absolute(file + suffix)
		return
	var party: Party = life.party
	var wild_battle: Battle = Battle.start(party, [Fighter.make(party.titans, "bubbo", 3)] as Array[Fighter], false, 3)
	screen.tamer().place_at(Vector3(0.0, 0.0, 8.0))
	await physics_frame
	var w: Dictionary = life.fight_where(wild_battle)
	check(w["place"] == GamePlaces.HEARTHFIELD and w["setting"] == FightPlaces.TOWN, "a fight in Hearthfield's town is on its square (%s)" % w)
	screen.tamer().place_at(Vector3(0.0, 0.0, GamePlaces.WILD_NORTH_OF - 8.0))
	await physics_frame
	w = life.fight_where(wild_battle)
	check(w["setting"] == FightPlaces.WILD, "a fight past the gate is in the wild (%s)" % w)
	var gym_battle: Battle = Battle.start_gym(party, GameGyms.FIRST, 3)
	check(life.fight_where(gym_battle)["setting"] == FightPlaces.GYM, "the gym leader's fight is at the gym")
	var trainer: Battle = Battle.start_trainer(party, [Fighter.make(party.titans, "bubbo", 3)] as Array[Fighter], "Zorblax", 10, 3)
	check(life.fight_where(trainer)["setting"] != FightPlaces.GYM, "a trainer's fight is not at the gym")
	for place: String in GamePlaces.ORDER:
		var gym_id: String = GamePlaces.gym_of(place)
		for member: Dictionary in GameGyms.members_of(gym_id):
			var their: Array[Fighter] = [Fighter.make(GameTitans.of(root), str(member["team"][0][0]), int(member["team"][0][1]))]
			var fought: Battle = Battle.start_trainer(party, their, str(member["name"]), int(member["prize"]), 3)
			w = FightPlaces.of_fight(place, "gym", Vector3.ZERO, fought)
			check(w["setting"] == FightPlaces.GYM and w["gym"] == gym_id and w["place"] == place, "%s, met in %s's gym, fights in its arena (%s)" % [member["name"], place, w])
			check(FightPlaces.of_fight(place, "", Vector3.ZERO, fought)["setting"] != FightPlaces.GYM and FightPlaces.of_fight(place, "shop", Vector3.ZERO, fought)["setting"] == FightPlaces.TOWN, "met anywhere else, a trainer does not")
	var villain: Battle = Battle.start_trainer(party, [Fighter.make(party.titans, "bubbo", 3)] as Array[Fighter], "Hacker Lord", 10, 3)
	check(life.fight_where(villain)["setting"] == FightPlaces.VILLAIN, "Hacker Lord's fight is the villain's night")
	# The fight's screen builds the stage of `where`.
	var fight := BattleScreen.new()
	fight.where = FightPlaces.where("galecrest", false, "gale")
	root.add_child(fight)
	fight.begin(Battle.start_gym(party, "gale", 3), "Stage")
	await process_frame
	check(fight.stage_set != null and fight.stage_set.spotlights.size() == 2, "the fight's screen builds the gym stage it was given")
	fight.queue_free()
	await process_frame
	# With its entrance on: the spotlights sweep the ring while the leader is named, the ring flares
	# at VERSUS.
	BattleScreen.shows_in_scripts = true
	fight = BattleScreen.new()
	fight.where = FightPlaces.where("galecrest", false, "gale")
	root.add_child(fight)
	fight.begin(Battle.start_gym(party, "gale", 3), "Stage")
	BattleScreen.shows_in_scripts = false
	fight.time_scale = 2.0
	var pool: Node3D = fight.stage_set.spotlights[0].get_meta(&"pool") as Node3D
	var rest: Vector3 = pool.position
	var swept: bool = false
	var flared: bool = false
	for i: int in 900:
		if fight.show_playing() == null:
			break
		swept = swept or pool.position.distance_to(rest) > 0.5
		var pulse: Variant = fight.stage_set._ring_material.get_shader_parameter(&"pulse")  # null until first set
		flared = flared or (pulse != null and float(pulse) > 0.1)
		await process_frame
	check(swept, "the gym's spotlights sweep the ring in the leader's entrance")
	check(flared, "the fight ring flares at VERSUS")
	fight.queue_free()
	await process_frame
	for suffix: String in ["", ".bak", ".tmp"]:
		DirAccess.remove_absolute(file + suffix)
