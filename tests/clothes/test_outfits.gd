extends GameTest
## Three places per player. Only the clothes he wears go in, and he puts them all on in one go.

const FILE: String = "user://tests/outfits.json"
const OTHER: String = "user://tests/other-outfits.json"
const ON: Dictionary = {"hat": "trail-cap--berry", "top": "hoodie-teal", "shirt": "shirt-honey", "trousers": "trousers-sand", "shoes": "shoes-red", "pack": "pack-coral"}
const OWNED: Array = ["trail-cap", "hoodie-teal", "shirt-honey", "trousers-sand", "shoes-red", "pack-coral"]

var save: GameSave
var titans: GameTitans
var router: GameRouter
var writes: int = 0


func run() -> void:
	DirAccess.make_dir_recursive_absolute("user://tests")
	save = GameSave.of(root)
	titans = GameTitans.of(root)
	router = GameRouter.of(root)
	save.saved.connect(func() -> void: writes += 1)
	old_save()
	bad_pieces()
	not_written()
	two_copies()
	for size: Vector2i in [Vector2i(1366, 1024), Vector2i(1920, 1080)]:
		root.size = size
		await in_the_shop()
	clear(FILE)
	clear(OTHER)
	HeroClothes.outfit = {}


func clear(path: String) -> void:
	for tail: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(path + tail):
			DirAccess.remove_absolute(ProjectSettings.globalize_path(path + tail))


func open(clothes: Dictionary = {}, path: String = FILE) -> Party:
	clear(path)
	var raw: Dictionary = {"version": 1, "titans": [], "coins": 0, "badges": []}
	if not clothes.is_empty():
		raw["clothes"] = clothes
	var f := FileAccess.open(path, FileAccess.WRITE)
	f.store_string(JSON.stringify(raw))
	f.close()
	save.use_file(path)
	return Party.open(save, titans)


func disk() -> Dictionary:
	return GameSave.read_file(FILE).get("clothes", {})


func old_save() -> void:
	var party: Party = open({"owned": OWNED, "worn": ON})
	check(party.persist() == OK and not disk().has("outfits"), "a wardrobe without outfits stays that way")
	for number: int in [1, 2, 3]:
		check(not party.clothes.kept(number) and not Wardrobe.wear_outfit(party, number), "an empty place changes nothing")
	check(not Wardrobe.keep_outfit(party, 0) and not Wardrobe.keep_outfit(party, 4), "there are only three places")
	check(Wardrobe.keep_outfit(party, 2), "the whole outfit is kept")
	check(Wardrobe.wear(party, "hat", "trail-cap--forest") and Wardrobe.keep_outfit(party, 3), "the same hat in green")
	var other: Party = open({}, OTHER)
	check(not other.clothes.kept(2) and Wardrobe.keep_outfit(other, 1), "another player can keep his starting clothes")
	check(other.clothes.kept(1) and other.clothes.outfit(1) == {}, "his own is different from an empty place")
	save.use_file(FILE)
	party = Party.open(save, titans)
	check(not party.clothes.kept(1) and party.clothes.outfit(2) == ON, "the first player's clothes are still his")
	var before: int = writes
	check(Wardrobe.wear_outfit(party, 2) and writes == before + 1 and disk()["worn"] == ON, "one write puts the whole outfit on")
	check(HeroClothes.outfit == ON and party.coins == 0 and disk()["owned"] == OWNED, "no purchase, even with no coins")
	check(Wardrobe.wear_outfit(party, 3) and party.clothes.wears("hat", "trail-cap--forest"), "the colour was kept too")


func bad_pieces() -> void:
	var bad: Array = [5, [], {"hat": 5}, {"hat": "trail-cap--bad"}, {"hat": "shirt-honey"}, {"cape": "wings"},
		{"hat": "trail-cap", "shoes": "shoes-sky"}]
	for piece: Variant in bad:
		var party: Party = open({"owned": OWNED, "worn": ON, "outfits": {"1": piece, "4": {"cape": "wings"}}})
		var before: Variant = disk()["outfits"]["1"]
		check(not Wardrobe.wear_outfit(party, 1) and party.clothes.worn == ON, "no part of a broken outfit goes on")
		check(Wardrobe.keep_outfit(party, 2) and disk()["outfits"]["1"] == before and disk()["outfits"].has("4"), "what this game cannot use stays in the file (%s)" % [piece])
	var broken: Party = open({"owned": OWNED, "worn": ON, "outfits": "more"})
	check(not broken.clothes.kept(1) and broken.persist() == OK and disk()["outfits"] == "more", "a field of the wrong kind is safe")
	broken.clothes.worn = broken.clothes.worn.duplicate()
	broken.clothes.worn["hat"] = "starfall-hat"
	check(not Wardrobe.keep_outfit(broken, 1) and disk()["outfits"] == "more", "a hat that is not his cannot go in")


func not_written() -> void:
	var party: Party = open()
	var copy: Callable = save.copy_file
	save.copy_file = func(_from: String, _to: String) -> Error: return ERR_CANT_CREATE
	check(not Wardrobe.keep_outfit(party, 1) and save.get_field("clothes") == null, "the first outfit could not be saved")
	save.copy_file = copy
	check(party.persist() == OK and disk().is_empty(), "it is not saved later either")
	party = open({"owned": OWNED, "worn": ON, "outfits": {"1": {}}})
	save.copy_file = func(_from: String, _to: String) -> Error: return ERR_CANT_CREATE
	check(not Wardrobe.wear_outfit(party, 1) and HeroClothes.outfit == ON and party.clothes.worn == ON, "a failed write leaves him as he was")
	check(not Wardrobe.keep_outfit(party, 1) and party.clothes.outfit(1) == {}, "the outfit is still there")
	save.copy_file = copy
	check(party.persist() == OK and disk()["outfits"]["1"] == {} and disk()["worn"] == ON, "the next write keeps both")


func two_copies() -> void:
	var party: Party = open({"owned": OWNED, "worn": ON})
	var other := GameSave.new()
	root.add_child(other)
	other.use_file(FILE)
	var theirs: Party = Party.open(other, titans)
	check(Wardrobe.wear(theirs, "pack", "") and Wardrobe.keep_outfit(theirs, 2), "the other copy keeps one without the pack")
	check(Wardrobe.keep_outfit(party, 1) and disk()["outfits"]["1"] == ON and not disk()["outfits"]["2"].has("pack"), "both outfits are kept")
	check(Wardrobe.wear(theirs, "shoes", "") and Wardrobe.wear_outfit(party, 1) and disk()["worn"] == ON, "even the parts another copy changed go on together")
	other.queue_free()


func in_the_shop() -> void:
	await press_key(KEY_DOWN)
	open({"owned": OWNED, "worn": ON})
	await router.go("clothes")
	await settle()
	var shop := current_scene as ClothesShop
	var page: OutfitPage = shop.outfits
	check(not page.visible and shop.shelf == "hat", "the shop opens as before")
	await press_key(KEY_RIGHT)
	check(shop.stage.wearing.hat == "snow-beanie", "trying a hat he does not own")
	await press_key(KEY_UP)
	check(root.gui_get_focus_owner() == shop.outfit_button, "up reaches Outfits")
	await press_key(KEY_ENTER)
	check(page.visible and shop.stage.wearing == ON and not disk().has("outfits"), "the mirror shows what he really wears")
	await press_key(KEY_ENTER)
	check(disk()["outfits"]["1"] == ON and page.cards.size() == 3, "Enter keeps the clothes he owns")
	await press_key(KEY_ESCAPE)
	check(not page.visible and root.gui_get_focus_owner() == shop.tile_of("trail-cap"), "Escape goes back to his hat")
	await tap(shop.swatches[3])
	await tap(shop.outfit_button)
	await tap(page.cards[1])
	check(shop.party.clothes.outfit(2)["hat"] == "trail-cap--forest", "a finger keeps the other colour")
	await click(shop.outfit_button)
	for slot: String in ClothesList.SLOTS:
		await click(shop.tabs[slot])
		await click(shop.tiles[0])
	await click(shop.outfit_button)
	await click(page.cards[2])
	check(disk()["outfits"]["3"] == {} and shop.stage.wearing.is_empty(), "a mouse keeps his own clothes")
	for i: int in page.cards.size():
		var card: Button = page.cards[i]
		check(root.get_visible_rect().encloses(card.get_global_rect()), "the card fits at %s" % root.size)
		var on: Dictionary = shop.party.clothes.outfit(i + 1)
		for slot: String in ClothesList.SLOTS:
			var picture := card.find_child(slot, true, false) as TextureRect
			if slot == "top" and not on.has("top"):
				check(picture == null, "no second shirt when he has nothing over his")
			else:
				check(picture != null and picture.texture == ClothesTile.picture_of(slot, on.get(slot, "")), "the %s picture in its colour" % slot)
	await press_button(JOY_BUTTON_DPAD_UP)
	check(root.gui_get_focus_owner() == page.cards[0], "the controller finds the first card")
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	await press_button(JOY_BUTTON_A)
	check(root.gui_get_focus_owner() == page.replace[0] and page.replace[0].text == "Cancel", "the first press asks before replacing")
	await press_button(JOY_BUTTON_B)
	check(page.visible and page.replace[0].text == "Replace" and disk()["outfits"]["1"] == ON, "Back keeps the old outfit")
	await press_button(JOY_BUTTON_DPAD_LEFT)
	await press_button(JOY_BUTTON_A)
	check(shop.stage.wearing == ON and HeroClothes.outfit == ON and disk()["worn"] == ON, "one press puts everything on")
	check(HatFit.worn_by(shop.stage.hero) == "trail-cap--berry" and TopFit.worn_by(shop.stage.hero) == "trail-hoodie--teal", "in the mirror too")
	await press_button(JOY_BUTTON_DPAD_DOWN)
	await press_button(JOY_BUTTON_DPAD_DOWN)
	await press_button(JOY_BUTTON_A)
	check(shop.stage.wearing.is_empty() and disk()["worn"] == {}, "starting clothes take everything off")
	await tap(page.replace[1])
	await tap(page.cards[1])
	check(disk()["outfits"] == {"1": ON, "2": {}, "3": {}}, "only the place picked was replaced")
	await tap(page.cards[0])
	await tap(shop.get_node("BackButton") as Button)
	check(not page.visible and shop.stage.wearing == ON and shop.picked.hat == "trail-cap--berry", "the shelves show the outfit he put on")
	await tap(shop.get_node("BackButton") as Button)
	await settle()
	check(router.current == GameRouter.MENU and HeroClothes.outfit == ON, "it goes out with him")
