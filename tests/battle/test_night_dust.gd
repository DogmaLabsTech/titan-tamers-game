extends GameTest
## The dark titans of the night (NightDust): the same titan in black and purple dust with red eyes. What the data gives,
## what the save and a trade keep, the look on the model, and the wild area as night falls and day breaks: the dust falls
## on one wanderer, meeting it opens a fight at night, and the one that is caught stays dark.
## A made-up save of its own, never the player's.

var file: String
var titans: GameTitans
## Materials of figures that go: the headless renderer logs an error when one that was never drawn goes with its materials.
var kept: Array[Material] = []


func run() -> void:
	titans = GameTitans.of(root)
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/night-dust-save.json" % checkout
	clear()
	GameSave.of(root).use_file(file)
	the_dark_one_is_the_same_titan()
	the_save_keeps_it()
	it_stays_dark_as_it_grows()
	a_trade_keeps_it()
	every_kind_wears_the_look()
	every_titan_has_red_eyes()
	its_card_turns_dark()
	its_name_fits_the_screen()
	await the_night_brings_one_out()
	clear()


func clear() -> void:
	for suffix: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)


func the_dark_one_is_the_same_titan() -> void:
	var before: int = titans.count()
	var plain: GameTitans.Titan = titans.get_titan("frostfang")
	var dark: GameTitans.Titan = titans.dark_of("frostfang")
	check(dark != null and dark.dark and not plain.dark, "Frostfang has a dark one, and stays plain itself")
	check(dark.id == plain.id and dark.type == plain.type and dark.moves == plain.moves and [dark.hp, dark.atk, dark.def, dark.spd] == [plain.hp, plain.atk, plain.def, plain.spd]
		and dark.evolves_to == plain.evolves_to and dark.cutout == plain.cutout, "it is the same titan in everything but its look")
	check(dark.name == "Nightdust Frostfang" and plain.name == "Frostfang", "it has a name of its own (%s)" % dark.name)
	check(titans.dark_of("frostfang") == dark and titans.get_titan(dark.look_id()) == dark and titans.get_titan(plain.look_id()) == plain, "each is found by its look_id")
	check(titans.count() == before and not titans.all().has(dark), "it is no new kind for the Titan-dex")
	check(titans.dark_of("nobody") == null and titans.get_titan("nobody" + GameTitans.DARK_MARK) == null, "no dark one of a titan there is none of")


func the_save_keeps_it() -> void:
	var dark: Fighter = Fighter.make(titans, "driplet" + GameTitans.DARK_MARK, 6)
	check(dark.id == "driplet" and dark.species.dark and dark.title() == "Nightdust Driplet", "a dark fighter is made from its look_id")
	var kept: Dictionary = dark.to_dict()
	check(kept["id"] == "driplet" and kept.get(Fighter.DARK_FIELD) == true, "the save has it as a Driplet, and dark")
	check(Fighter.from_dict(titans, kept).species.dark, "read again it is dark")
	var plain: Dictionary = Fighter.make(titans, "driplet", 6).to_dict()
	check(not plain.has(Fighter.DARK_FIELD) and not Fighter.from_dict(titans, plain).species.dark, "a plain one's entry is as it always was")
	plain[Fighter.DARK_FIELD] = "maybe"
	var odd: Fighter = Fighter.from_dict(titans, plain)
	check(not odd.species.dark and odd.to_dict()[Fighter.DARK_FIELD] == "maybe", "a field that is no yes or no makes nothing dark and is kept")
	# Into the file and back, beside a plain one of its kind.
	var party: Party = Party.open(GameSave.of(root), titans)
	party.fighters.append(Fighter.make(titans, "driplet", 5))
	party.fighters.append(dark)
	check(party.persist() == OK, "the party with a dark titan is saved")
	GameSave.of(root).load_game()
	var again: Party = Party.open(GameSave.of(root), titans)
	check(again.fighters.map(func(f: Fighter) -> bool: return f.species.dark) == [false, false, true], "the file gives back the one dark titan")
	check(again.kinds_had.has("driplet") and not again.kinds_had.has("driplet" + GameTitans.DARK_MARK), "the Titan-dex counts it as a Driplet")
	clear()
	GameSave.of(root).load_game()


func it_stays_dark_as_it_grows() -> void:
	var f: Fighter = Fighter.make(titans, "cinderpup" + GameTitans.DARK_MARK, 1)
	var news: Array[String] = f.gain_xp(titans, BattleRules.XP_PER_LEVEL * f.species.evolves_at_level)
	check(f.id == "blazehound" and f.species.dark, "a dark Cinderpup grows into a dark Blazehound (%s)" % f.title())
	check(news.any(func(line: String) -> bool: return line.contains("Nightdust Cinderpup evolved into Nightdust Blazehound")), "and the news say so (%s)" % [news])


func a_trade_keeps_it() -> void:
	var f: Fighter = Fighter.make(titans, "mossling" + GameTitans.DARK_MARK, 7)
	var got: Dictionary = TradeBook.clean_fighter(TradeBook.wire_fighter(f), titans)
	check(not got.is_empty() and Fighter.from_dict(titans, got).species.dark and Fighter.from_dict(titans, got).id == "mossling", "a dark titan is still dark on the other side of a trade")
	check(TradeBook.wire_fighter(Fighter.make(titans, "mossling", 7))["id"] == "mossling", "a plain one goes as it always did")


## The shaders of a figure's titan materials.
func shaders_of(figure: Node) -> Dictionary:
	var out: Dictionary = {}
	for node: Node in figure.find_children("*", "MeshInstance3D", true, false):
		var mesh := node as MeshInstance3D
		for s: int in mesh.get_surface_override_material_count():
			var look := mesh.get_surface_override_material(s) as ShaderMaterial
			if look != null and look.shader != null:
				kept.append(look)
				out[look.shader.resource_path] = int(out.get(look.shader.resource_path, 0)) + 1
	return out


func every_kind_wears_the_look() -> void:
	for id: String in ["frostfang", "cinderpup", "stormzilla", "gnashor", "emberclaw"]:
		var dark: TitanFigure = TitanFigure.make(titans.dark_of(id), 1.2)
		var plain: TitanFigure = TitanFigure.make(titans.get_titan(id), 1.2)
		root.add_child(dark)
		root.add_child(plain)
		var on_dark: Dictionary = shaders_of(dark)
		var on_plain: Dictionary = shaders_of(plain)
		check(on_dark.has(NightDust.SHADER) and not on_dark.has(LookToon.TITAN_SHADER), "%s: all of the dark one is under the dust (%s)" % [id, on_dark])
		check(on_plain.has(LookToon.TITAN_SHADER) and not on_plain.has(NightDust.SHADER), "%s: none of the plain one is (%s)" % [id, on_plain])
		check(dark.has_node("Dust") and not plain.has_node("Dust"), "%s: only the dark one gives off dust" % id)
		# A fighter has copies of its own, and a night fight lights them.
		dark.stand_on_ground(true)
		dark.night_light(Vector3.ONE * 0.4, Vector3.ONE * 0.2, Color.WHITE)
		check(shaders_of(dark).has(NightDust.SHADER), "%s: it keeps its dust in a fight at night" % id)
		dark.free()
		plain.free()


## Any titan can turn dark: each is all under the dust, and each has eyes that burn red.
func every_titan_has_red_eyes() -> void:
	for t: GameTitans.Titan in titans.all() + titans.fusions():
		if not TitanModel.has_model(t.id):
			continue
		var dark: TitanFigure = TitanFigure.make(titans.dark_of(t.id), 1.2)
		root.add_child(dark)
		var eyes: int = 0
		var plain: int = 0
		for node: Node in dark.model.find_children("*", "MeshInstance3D", true, false):
			var mesh := node as MeshInstance3D
			for s: int in mesh.get_surface_override_material_count():
				var look := mesh.get_surface_override_material(s) as ShaderMaterial
				if look == null:
					continue
				kept.append(look)
				plain += int(look.shader.resource_path == LookToon.TITAN_SHADER)
				eyes += int(look.shader.resource_path == NightDust.SHADER and look.get_shader_parameter(&"eye") == 1.0)
		if NightDust.EYES_UNSEEN.has(t.id):
			LookToon.apply(dark.model)
			NightDust.put_on(dark.model)
			check(dark.model.find_children("RedEyes*", "BoneAttachment3D", true, false).size() == 1, "%s: one pair of eyes, however often the dust is put on" % t.name)
		check(plain == 0 and eyes > 0, "%s: all under the dust, with red eyes (%d parts without it, %d eyes)" % [t.name, plain, eyes])
		dark.free()


func its_card_turns_dark() -> void:
	var plain: Image = HudArt.face(titans.get_titan("frostfang")).get_image()
	var dark: Image = HudArt.face(titans.dark_of("frostfang")).get_image()
	check(plain.get_size() == dark.get_size(), "the dark card is as big")
	var seen: int = 0
	var purple: int = 0
	for y: int in range(0, dark.get_height(), 6):
		for x: int in range(0, dark.get_width(), 6):
			var c: Color = dark.get_pixel(x, y)
			if c.a > 0.9:
				seen += 1
				purple += int(c.b >= c.r and c.r >= c.g)
	check(seen > 50 and purple == seen, "its picture in the fight is black and purple (%d of %d spots)" % [purple, seen])


func its_name_fits_the_screen() -> void:
	var screen := FightScreenFx.new()
	root.add_child(screen)
	screen.size = Vector2(1366.0, 1024.0)
	for t: GameTitans.Titan in titans.all():
		var label: Label = screen.slam("A WILD %s!" % titans.dark_of(t.id).name.to_upper(), Color.WHITE, Vector2(683.0, 225.0), 84, 0.7)
		if label.size.x > 1366.0 * FightScreenFx.SLAM_WIDEST + 20.0 or label.position.x < 0.0:
			check(false, "%s fits on a narrow screen (%.0f wide)" % [label.text, label.size.x])
	check(true, "every dark titan's name fits on a narrow screen")
	screen.free()


func the_night_brings_one_out() -> void:
	var router: GameRouter = GameRouter.of(root)
	await router.go("story")
	for i: int in 5:
		await physics_frame
	var screen: StoryScreen = current_scene as StoryScreen
	var life: BattleLife = screen.get_node("BattleLife") as BattleLife
	var day: DayCycle = screen.get_node("World/DayCycle") as DayCycle
	var wild: WildLife = life.wild
	screen.tamer().place_at(WildLayout.ground_at(0.0, -19.0))
	day.held = true
	day.time = 0.5
	day.apply()
	var dark_now: Callable = func() -> Array: return wild.wanderers.filter(WildLife.is_dark)
	for i: int in 300:
		wild._dust(0.1)
	check(dark_now.call().is_empty() and not wild.is_dark_out(), "no titan is dark by day")
	for time: float in [0.7, 0.75]:
		day.time = time
		day.apply()
		wild._dust(60.0)
	check(dark_now.call().is_empty(), "nor in the evening")
	# A rare titan turns dark as itself, and one that was put here (a place's guardian) stays as it is.
	while not wild.wanderers.is_empty():
		wild._remove(0)
	var rare: Array[String] = wild.rare
	wild.rare = ["obsidraan"]
	wild.place_wanderer("skarn", WildLife.HOMES[0], 40)
	day.time = 0.9
	day.apply()
	wild._dust(60.0)
	check(dark_now.call().is_empty() and wild.wanderers[0]["species"] == "skarn", "one that does not live here is left as it is at night")
	wild.place_wanderer("obsidraan", WildLife.HOMES[1], 40)
	wild._dust(60.0)
	check(wild.wanderers[1]["species"] == "obsidraan" + GameTitans.DARK_MARK and int(wild.wanderers[1]["level"]) == 40 + NightDust.LEVELS_UP, "a rare titan turns dark as itself (%s)" % wild.wanderers[1]["species"])
	wild._remove(1)
	wild.rare = rare
	wild._remove(0)
	wild._dust_wait = NightDust.FIRST
	for i: int in 3:
		wild.place_wanderer("bubbo", WildLife.HOMES[i], 4)
	day.time = 0.9
	day.apply()
	wild._dust(NightDust.FIRST * 0.5)
	check(dark_now.call().is_empty(), "the dust takes a moment after nightfall")
	wild._dust(NightDust.FIRST)
	check(dark_now.call().size() == 1 and wild.wanderers.size() == 3, "then one wanderer is dark (%d)" % dark_now.call().size())
	var w: Dictionary = dark_now.call()[0]
	var figure: TitanFigure = w["node"]
	check(w["species"] == "bubbo" + GameTitans.DARK_MARK, "it is still the titan it was (%s)" % w["species"])
	check(int(w["level"]) == 4 + NightDust.LEVELS_UP, "it is stronger than the others (level %d)" % int(w["level"]))
	check(shaders_of(figure).has(NightDust.SHADER) and figure.is_inside_tree(), "it stands there under its dust")
	var lit: Array[ShaderMaterial] = day.shaded_materials()
	check(lit.any(func(m: ShaderMaterial) -> bool: return m.shader.resource_path == NightDust.SHADER), "the hour's light reaches it")
	for i: int in 100:
		wild._dust(1.0)
	check(dark_now.call().size() == 1, "one at a time")
	for i: int in 400:
		wild._wander(1.0 / 60.0)
	check(figure.is_inside_tree() and w["node"] == figure, "it wanders as the others do")
	# Day breaks.
	day.time = 0.3
	day.apply()
	wild._dust(0.1)
	check(dark_now.call().is_empty() and wild.wanderers.size() == 3 and wild.wanderers.all(func(one: Dictionary) -> bool: return int(one["level"]) == 4), "by day the dust is gone and all three are as they were")
	check(wild.level_for(true, "driplet" + GameTitans.DARK_MARK) >= WildLife.GRASS_LEVELS.x + NightDust.LEVELS_UP, "a dark one in the grass is stronger too")
	await meeting_one(screen, life, wild, day)


func meeting_one(screen: StoryScreen, life: BattleLife, wild: WildLife, day: DayCycle) -> void:
	day.time = 0.9
	day.apply()
	while not wild.wanderers.is_empty():
		wild._remove(0)
	var at := Vector2(-4.0, -24.5)
	wild.place_wanderer("driplet" + GameTitans.DARK_MARK, at, 6)
	screen.tamer().place_at(WildLayout.ground_at(at.x, at.y + 1.0))
	WildLife.meet_in_scripts = true
	wild._calm = 0.0
	for i: int in 300:
		await physics_frame
		if life.fight != null:
			break
	WildLife.meet_in_scripts = false
	check(life.fight != null, "walking up to it starts a fight")
	if life.fight == null:
		return
	var fight: BattleScreen = life.fight
	var foe: Fighter = fight.battle.foe()
	check(foe.species.dark and foe.level == 6, "against the dark one (%s, level %d)" % [foe.title(), foe.level])
	check(str(fight.where["setting"]) == FightPlaces.NIGHT, "at night (%s)" % fight.where["setting"])
	for i: int in 10:
		await process_frame
	check(shaders_of(fight.foe_figure).has(NightDust.SHADER) and not shaders_of(fight.mine_figure).has(NightDust.SHADER), "it stands there in its dust, ours without")
	check(FightPlaces.of_fight(GamePlaces.HEARTHFIELD, "", Vector3(0.0, 0.0, -30.0), null)["setting"] == FightPlaces.WILD, "any other wild fight is where it was")
	# Caught, it stays dark for good.
	foe.take(foe.hp())
	fight.battle.phase = Battle.Phase.THROWN
	for s: int in 400:
		fight.battle.rng.seed = s
		if fight.battle.rng.randf() < 0.02:
			fight.battle.rng.seed = s
			break
	var got: bool = fight.battle.land_calm(1.0)
	check(got and life.party.fighters.has(foe), "it can be caught")
	check(life.party.persist() == OK, "and is saved")
	GameSave.of(root).load_game()
	check(Party.open(GameSave.of(root), titans).fighters.any(func(f: Fighter) -> bool: return f.species.dark), "the next day it is still dark")
