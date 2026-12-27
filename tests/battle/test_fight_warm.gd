extends GameTest
## The first fight does not stop to read files and work out its ground: that is done while the screen is still dark,
## as Story Mode opens (FightWarm). A made-up save of its own, never the player's.

const WARM: String = "res://scripts/battle/fight_warm.gd"
## What the world has no use for, so only a fight (or the warm-up) reads it.
const FIGHT_FILES: Array[String] = ["res://assets/battle/fx/fx_shapes.glb", "res://assets/battle/fx/fx_sheet.png"]

var file: String


func run() -> void:
	file = "user://tests/%s/fight-warm.json" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	clear()
	GameSave.of(root).use_file(file)
	# By its path: the test still runs, and says what is missing, where there is no warm-up.
	if ResourceLoader.exists(WARM):
		load(WARM).set("in_scripts", true)
	LandCache.clear()
	await GameRouter.of(root).go("story")
	var life: BattleLife = current_scene.get_node("BattleLife") as BattleLife
	for path: String in FIGHT_FILES:
		check(ResourceLoader.has_cached(path), "%s is read before the first fight" % path)
	# In the tall grass of the wild area, where a wild titan is met.
	var wild: WildLife = life.wild
	life.tamer.place_at(wild.ground_at(wild.grass_patches()[0][0]))
	await wait_frames(2)
	var kept: int = LandCache.count()
	var their: Array[Fighter] = [Fighter.make(GameTitans.of(root), wild.pick_species(), 4)]
	life.start_fight(their, false, "A wild one!")
	check(life.fight != null and str(life.fight.where.get("setting", "")) == FightPlaces.WILD, "a wild fight starts")
	check(LandCache.count() == kept, "the first fight works out no ground (%d new pieces)" % (LandCache.count() - kept))
	life._on_finished("fled")
	await wait_frames(2)
	if ResourceLoader.exists(WARM):
		check(load(WARM).call("warm") == false, "Story Mode opening again does not wait for it a second time")
		load(WARM).set("in_scripts", false)
	clear()


func clear() -> void:
	for suffix: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)
