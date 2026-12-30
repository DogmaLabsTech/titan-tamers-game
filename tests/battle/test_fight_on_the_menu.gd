extends ChapterKit
## Story Mode's first fight is got ready beside the main menu (FightWarm.begin), so its opening does not wait for it: the
## menu goes on meanwhile, a press on Story Mode before it is done still opens it with everything drawn, and a stage built
## a piece a frame is the same stage. A made-up save of its own, never the player's.

const SMOOTH: String = FightWarm.SMOOTH

## How many things stand straight on the wild stage when it is done.
var whole: int = 0


func run() -> void:
	router = GameRouter.of(root)
	file = "user://tests/%s/fight-on-the-menu.json" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	clear()
	GameSave.of(root).use_file(file)
	await slowly_is_the_same()
	set_wanted(true)
	await menu_gets_it_ready()
	await pressed_too_early()
	await another_section_stops_it()
	await a_quick_look_elsewhere()
	await an_ended_run_changes_nothing()
	await for_who_plays()
	set_wanted(false)
	clear()


func set_wanted(on: bool) -> void:
	ReadAhead.in_scripts = on
	DrawAhead.in_scripts = on
	FightWarm.in_scripts = on


func forget() -> void:
	FightWarm._drawn = false
	FightWarm._warmed = false
	LandCache.clear()


func slowly_is_the_same() -> void:
	var spots: Array[Vector3] = [BattleScreen.MINE_AT, BattleScreen.FOE_AT]
	var land: Array = LookLand.shape()
	for where: Dictionary in [FightPlaces.where(GamePlaces.HEARTHFIELD, true), FightPlaces.where("cinder-hollow", false, GamePlaces.gym_of("cinder-hollow"))]:
		LandCache.clear()
		var at_once := Node3D.new()
		root.add_child(at_once)
		FightStage.add_to(at_once, spots, BattleScreen.PAD_TOP, [], 40.0, where)
		LandCache.clear()
		var slow := Node3D.new()
		root.add_child(slow)
		var odd: Array[int] = [0, 0]
		var watch: Callable = func() -> void:
			odd[0] += 1
			odd[1] += int(LookLand.shape() != land)
		process_frame.connect(watch)
		await FightStage.add_slowly(self, slow, spots, BattleScreen.PAD_TOP, where)
		process_frame.disconnect(watch)
		check(odd[0] > 5, "%s: frames go by between the pieces (%d)" % [where["setting"], odd[0]])
		check(odd[1] == 0, "the land has its own shape in each of them (%d not)" % odd[1])
		check(pieces(slow) == pieces(at_once), "and it is the same stage (%d and %d pieces)" % [pieces(slow).size(), pieces(at_once).size()])
		if whole == 0:
			whole = slow.get_child_count()
		check(str(slow.get_meta(&"fight_solids", [])) == str(at_once.get_meta(&"fight_solids", [])), "with the same solid boxes")
		at_once.free()
		slow.free()


## Every thing drawn on a stage: what it is, where it stands and how many copies.
func pieces(stage: Node3D) -> Array[String]:
	var out: Array[String] = []
	for thing: GeometryInstance3D in DrawAhead.things(stage):
		var many: MultiMesh = (thing as MultiMeshInstance3D).multimesh if thing is MultiMeshInstance3D else null
		out.append("%s %s %d" % [thing.get_class(), thing.global_transform, many.instance_count if many != null else 1])
	return out


func menu_gets_it_ready() -> void:
	forget()
	var before: Variant = ProjectSettings.get_setting(SMOOTH)
	await router.go(GameRouter.MENU)
	check(FightWarm._running, "the menu starts it")
	var smooth: Array[bool] = [false]
	var watch: Callable = func() -> void: smooth[0] = smooth[0] or ProjectSettings.get_setting(SMOOTH) == Viewport.MSAA_2X
	process_frame.connect(watch)
	await until(func() -> bool: return not FightWarm._running, "the fight to be ready")
	process_frame.disconnect(watch)
	check(router.current == GameRouter.MENU and not router.is_busy(), "and stays open")
	check(FightWarm._drawn, "a fight was drawn")
	check(smooth[0], "with the programs of a picture as smooth-edged as the fight's")
	check(ProjectSettings.get_setting(SMOOTH) == before, "the project's setting is put back")
	check(root.find_children("FightWarm*", "SubViewport", true, false).is_empty(), "nothing of it stays")
	check(StoryScreen.shadows_soft, "Story Mode's shadows are on before it: switched on after, they throw every program away")
	check(not FightWarm.warm(), "the opening has no ground left to work out")
	await router.go("story")
	check(router.current == "story", "Story Mode opens (got %s)" % router.current)
	check(await FightWarm.draw(current_scene, GamePlaces.HEARTHFIELD, []) == 0, "and draws no fight a second time")


func pressed_too_early() -> void:
	await router.go(GameRouter.MENU)
	check(FightWarm._drawn and not FightWarm._running, "back from Story Mode nothing is got ready a second time")
	forget()
	var before: Variant = ProjectSettings.get_setting(SMOOTH)
	FightWarm.begin(self, router.ahead, Callable())
	for i: int in 3:
		await process_frame
	check(FightWarm._running, "it is not done when Story Mode is pressed")
	var late: Array[bool] = [false]
	var watch: Callable = func() -> void: late[0] = late[0] or (FightWarm._running and current_scene is StoryScreen)
	process_frame.connect(watch)
	await router.go("story")
	process_frame.disconnect(watch)
	check(router.current == "story", "it opens all the same (got %s)" % router.current)
	check(FightWarm._drawn and not FightWarm._running, "with the fight drawn")
	check(not late[0], "before the town was there")
	check(ProjectSettings.get_setting(SMOOTH) == before, "and the project's setting put back")


## The stage of the menu's hidden fight.
func stage() -> Node:
	var views: Array[Node] = root.find_children("FightWarm*", "SubViewport", true, false)
	return views[0].get_child(0) if not views.is_empty() and views[0].get_child_count() > 0 else null


## Left while the stage is being built: it stops, and begins again on the menu.
func another_section_stops_it() -> void:
	await router.go(GameRouter.MENU)
	forget()
	var before: Variant = ProjectSettings.get_setting(SMOOTH)
	FightWarm.begin(self, router.ahead, Callable())
	await until(func() -> bool: return stage() != null, "the stage to be begun")
	var pieces_put: Array[int] = [stage().get_child_count()]
	stage().child_entered_tree.connect(func(_piece: Node) -> void: pieces_put[0] += 1)
	await router.go("dex")
	await until(func() -> bool: return not FightWarm._running, "it to stop")
	check(pieces_put[0] < whole, "the stage is not built to its end (%d of %d things)" % [pieces_put[0], whole])
	check(not FightWarm._drawn, "no fight is got ready beside another section")
	check(ProjectSettings.get_setting(SMOOTH) == before, "the project's setting is put back")
	await router.go(GameRouter.MENU)
	check(FightWarm._running, "back on the menu it begins again")
	await until(func() -> bool: return not FightWarm._running, "it to be done")
	check(FightWarm._drawn, "and is done there")


## To another section and back before the run there was has noticed: its programs are gone, so a new one is begun.
func a_quick_look_elsewhere() -> void:
	forget()
	FightWarm.begin(self, router.ahead, Callable())
	await until(func() -> bool: return not root.find_children("FightWarm*", "SubViewport", true, false).is_empty(), "the stage to be begun")
	await router.go("dex")
	await router.go(GameRouter.MENU)
	await until(func() -> bool: return not FightWarm._running, "it to be done")
	check(FightWarm._drawn and StoryScreen.shadows_soft, "the fight is drawn with Story Mode's shadows")


func an_ended_run_changes_nothing() -> void:
	forget()
	var before: Variant = ProjectSettings.get_setting(SMOOTH)
	FightWarm.begin(self, router.ahead, Callable())
	var views: Callable = func() -> int: return root.find_children("FightWarm*", "SubViewport", true, false).size()
	await until(func() -> bool: return views.call() > 0, "the stage to be begun")
	FightWarm._cancel()
	await until(func() -> bool: return views.call() == 0, "its stage to go")
	await wait_frames(20)
	check(not FightWarm._drawn and views.call() == 0, "a run that was ended draws nothing more")
	check(ProjectSettings.get_setting(SMOOTH) == before, "and leaves the project's setting alone")


## Somebody is asked who plays: nothing is got ready until that is known, and an opening for another team draws its own.
func for_who_plays() -> void:
	await router.go("dex")
	await router.go(GameRouter.MENU)
	await until(func() -> bool: return not FightWarm._running, "the menu's own")
	forget()
	var asking: Array[bool] = [true]
	FightWarm.begin(self, router.ahead, func() -> bool: return asking[0])
	await wait_frames(20)
	check(FightWarm._running and FightWarm._for.is_empty() and stage() == null, "it waits for the answer")
	router.ahead.let_go()
	asking[0] = false
	await until(func() -> bool: return not FightWarm._running, "it to be done")
	var theirs: Array[String] = FightWarm.files(Party.open(GameSave.of(root), GameTitans.of(root)))
	check(theirs.all(func(path: String) -> bool: return router.ahead.held.has(path) or not ResourceLoader.exists(path)),
			"their files were read first")
	var mine: Array = FightWarm._for.duplicate()
	FightWarm.player_changed(self, router.ahead, Callable())
	check(not FightWarm._running, "the same player again: it stays")
	FightWarm._for = ["cinder-hollow", ["krakashell"]]
	FightWarm.player_changed(self, router.ahead, Callable())
	check(FightWarm._running, "another player: it begins again")
	await until(func() -> bool: return not FightWarm._running, "theirs to be done")
	check(FightWarm._drawn and FightWarm._for == mine, "and is of their team and place")
	var other: Array[GameTitans.Titan] = [GameTitans.of(root).get_titan("krakashell")]
	check(await FightWarm.draw(root, "cinder-hollow", other) == 2, "somebody else's fight is drawn after all")
	check(await FightWarm.draw(root, "cinder-hollow", other) == 0, "once")
