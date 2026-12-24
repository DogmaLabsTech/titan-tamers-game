extends GameTest
## Each visit to Story Mode lets go of the meshes its lamps were found in (LampPools), so they do not pile up.

const SAVE_FILE: String = "user://tests/lamp_memory.json"


func run() -> void:
	GameSave.of(root).use_file(SAVE_FILE)
	var router: GameRouter = GameRouter.of(root)
	for visit: int in 2:
		await router.go("story")
		await settle()
		check(not LampPools._lamps_of.is_empty(), "visit %d finds the lamps of the place" % (visit + 1))
		await router.go("menu")
		await settle()
		check(LampPools._lamps_of.is_empty() and LampPools._glass_of.is_empty(),
			"after visit %d no lamp's mesh is kept (%d lists)" % [visit + 1, LampPools._lamps_of.size()])
