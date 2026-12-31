extends SceneTree
## Stills of the clothing shop's screen with a made-up save (never the player's).
## Run on a hidden screen (never on the real desktop), from the repo root:
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --audio-driver Dummy --resolution 1920x1080 \
##     --fixed-fps 30 --script tests/clothes/capture_shop.gd -- --out <folder> [--shots hat,top,shirt,trousers,shoes,pack] [--kind controller]
## Writes <folder>/<size>-<shelf>.png.

const SAVE: String = "user://tests/capture-clothes.json"
## shelf -> what is tried on there.
const TRIED: Dictionary[String, String] = {
	"hat": "starfall-hat", "top": "hoodie-teal", "shirt": "shirt-sea", "trousers": "trousers-sand", "shoes": "shoes-red", "pack": "pack-coral",
}


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	var out: String = _arg("--out", "/tmp/shop")
	DirAccess.make_dir_recursive_absolute(out)
	DirAccess.make_dir_recursive_absolute("user://tests")
	for tail: String in ["", ".bak", ".tmp"]:
		DirAccess.remove_absolute(ProjectSettings.globalize_path(SAVE + tail))
	var save: GameSave = GameSave.of(root)
	save.use_file(SAVE)
	var party: Party = Party.open(save, GameTitans.of(root))
	party.fighters.append(Fighter.make(party.titans, "driplet", 12))
	party.coins = 1000
	Wardrobe.buy(party, "trail-cap")
	Wardrobe.buy(party, "shirt-leaf")
	party.coins = 610
	party.persist()
	GameInput.of(root).last_kind = _arg("--kind", "controller")
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("clothes")
	var shop: ClothesShop = current_scene as ClothesShop
	for slot: String in _arg("--shots", "hat,shirt,trousers,shoes,pack").split(","):
		if shop.shelf != slot:
			shop.open_shelf(slot)
			await _wait(4)
		if GameInput.of(root).wants_highlight():
			shop.tile_of(TRIED[slot]).grab_focus()
		else:
			shop.tile_of(TRIED[slot]).pressed.emit()
		await _wait(32)
		await RenderingServer.frame_post_draw
		var at: String = "%s/%d-%s.png" % [out, root.size.x, slot]
		root.get_texture().get_image().save_png(at)
		print("saved ", at)
	quit()


func _wait(frames: int) -> void:
	for i: int in frames:
		await process_frame
