extends GameTest
## What the player buys and wears, in the save (Wardrobe, ClothesList): old saves and broken fields, too few coins, buying twice, one
## write for paying and getting, two copies of the game, and wares this version does not know.

const FILE: String = "user://tests/wardrobe.json"

var save: GameSave
var titans: GameTitans


func run() -> void:
	DirAccess.make_dir_recursive_absolute("user://tests")
	save = GameSave.of(root)
	titans = GameTitans.of(root)
	the_list()
	old_save()
	broken_fields()
	buying()
	not_written()
	wearing()
	later_game()
	two_copies()
	await in_a_fight()
	clear()
	HeroClothes.outfit = {}


func clear() -> void:
	for tail: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(FILE + tail):
			DirAccess.remove_absolute(ProjectSettings.globalize_path(FILE + tail))


func open(more: Dictionary = {}, coins: int = 500) -> Party:
	clear()
	var raw: Dictionary = {"version": 1, "titans": [], "coins": coins, "badges": [], "keepsake": {"mine": [1, 2]},
		"fighters": [{"uid": "f0", "id": "driplet", "nickname": "Drop", "level": 8, "xp": 3, "hurt": 1}]}
	raw.merge(more, true)
	var f := FileAccess.open(FILE, FileAccess.WRITE)
	f.store_string(JSON.stringify(raw))
	f.close()
	save.use_file(FILE)
	return Party.open(save, titans)


func disk() -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string(FILE))


func the_list() -> void:
	for id: String in ClothesList.WARES:
		check(ClothesList.SLOTS.has(ClothesList.slot(id)) and ClothesList.price(id) >= 60 and not ClothesList.title(id).is_empty(), "%s has a shelf, a price and a name" % id)
		if ClothesList.slot(id) == "hat":
			var made: PackedStringArray = HatFit.colours(id)
			made.append(id)
			var listed: Array[String] = ClothesList.colours(id)
			check(listed.size() == 4 and made.size() == 4 and Array(made).all(func(one: String) -> bool: return listed.has(one)), "%s: its colors are the painted ones" % id)
		elif ClothesList.slot(id) == "top":
			var parts: PackedStringArray = ClothesList.top(id).split(TopFit.COLOUR)
			check(ResourceLoader.exists("%s%s.glb" % [TopFit.TOPS, parts[0]]) and (parts.size() == 1 or TopFit.colours(parts[0]).has(ClothesList.top(id))), "%s is a top that was made" % id)
		else:
			check((ClothesList.WARES[id][3] as Array).size() == ClothesList.DYES[ClothesList.slot(id)].size(), "%s has a color for each part" % id)
		for one: String in ClothesList.colours(id):
			check(ClothesList.is_real(one) and ResourceLoader.exists(ClothesTile.PICTURES % one), "%s has a picture for its card" % one)
	for slot: String in ClothesList.SLOTS:
		check(ResourceLoader.exists(ClothesTile.PICTURES % ("own-" + slot)), "his own %s too" % slot)
	check(not ClothesList.is_real("trail-cap--nope") and not ClothesList.is_real("nope") and not ClothesList.is_real("shirt-sea--berry"), "made-up ids are none")


func old_save() -> void:
	var party: Party = open()
	check(party.clothes.owned.is_empty() and party.clothes.worn.is_empty() and HeroClothes.outfit.is_empty(), "an old save has him in his own clothes")
	check(party.persist() == OK, "it is written")
	var now: Dictionary = disk()
	check(not now.has("clothes"), "and gains nothing for clothes it never had")
	check(now["keepsake"] == {"mine": [1.0, 2.0]} and now["fighters"][0]["nickname"] == "Drop", "the rest is whole")


func broken_fields() -> void:
	for bad: Variant in ["rags", 7, [], {"owned": "trail-cap", "worn": 3}, {"owned": [4, null, "trail-cap", "trail-cap"], "worn": {"hat": 9, "nose": "trail-cap", "shirt": "trail-cap", "shoes": "shoes-red"}}]:
		var party: Party = open({"clothes": bad})
		check(party.clothes.worn.is_empty() and party.fighters.size() == 1 and party.coins == 500, "a broken field (%s) leaves him in his own clothes" % str(bad).left(30))
		check(party.persist() == OK, "and the game goes on saving")
	var twice: Party = open({"clothes": {"owned": ["trail-cap", "trail-cap"], "worn": {"hat": "trail-cap--dusk"}}})
	check(twice.clothes.owned == (["trail-cap"] as Array[String]) and twice.clothes.wears("hat", "trail-cap--dusk"), "listed twice is owned once")
	var stolen: Party = open({"clothes": {"owned": [], "worn": {"hat": "starfall-hat"}}})
	check(stolen.clothes.worn.is_empty(), "what is not theirs is not worn")


func buying() -> void:
	var party: Party = open({}, 210)
	check(Wardrobe.buy(party, "trail-cap--berry").is_empty() and party.coins == 60, "a hat is bought in the color asked for")
	var now: Dictionary = disk()
	check(int(now["coins"]) == 60 and now["clothes"] == {"owned": ["trail-cap"], "worn": {"hat": "trail-cap--berry"}}, "paid and worn, on disk at once (%s)" % now.get("clothes"))
	check(HeroClothes.outfit.get("hat", "") == "trail-cap--berry", "the hero has it on")
	check(Wardrobe.buy(party, "trail-cap") == Wardrobe.HAVE_IT and party.coins == 60, "not a second time, in no color")
	check(Wardrobe.buy(party, "trousers-moss") == Wardrobe.TOO_FEW % 20 and party.coins == 60 and party.clothes.owned.size() == 1, "too few coins: nothing happens, and it says how many are missing")
	check(Wardrobe.buy(party, "crown") == Wardrobe.NO_SUCH and party.coins == 60, "nor what the shop does not have")
	check(Wardrobe.buy(party, "shoes-red").is_empty() and party.coins == 0, "the last coins buy shoes")
	check(disk()["keepsake"] == {"mine": [1.0, 2.0]}, "the rest of the save is whole")


## The disk is full, or the folder is gone: nothing is paid and nothing is his.
func not_written() -> void:
	var party: Party = open()
	var folder: String = FILE + ".tmp"
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(folder + "/in-the-way"))
	var why: String = Wardrobe.buy(party, "trail-cap")
	var wore: bool = Wardrobe.wear(party, "hat", "trail-cap")
	DirAccess.remove_absolute(ProjectSettings.globalize_path(folder + "/in-the-way"))
	DirAccess.remove_absolute(ProjectSettings.globalize_path(folder))
	check(why == Wardrobe.NOT_SAVED and not wore, "a write that fails says so (%s)" % why)
	check(party.coins == 500 and party.clothes.owned.is_empty() and party.clothes.worn.is_empty() and not disk().has("clothes"), "and nothing was paid or got")
	check(HeroClothes.outfit.is_empty(), "nor put on")
	check(Wardrobe.buy(party, "trail-cap").is_empty() and party.coins == 350, "the next try works")


func wearing() -> void:
	var party: Party = open({"clothes": {"owned": ["trail-cap", "shirt-sea"], "worn": {}}})
	check(Wardrobe.wear(party, "hat", "trail-cap--dusk") and disk()["clothes"]["worn"] == {"hat": "trail-cap--dusk"}, "he puts on what is his")
	check(not Wardrobe.wear(party, "hat", "snow-beanie") and not Wardrobe.wear(party, "shoes", "shirt-sea") and not Wardrobe.wear(party, "hat", "trail-cap--nope"), "not what is not, nor in the wrong place")
	check(Wardrobe.wear(party, "shirt", "shirt-sea") and Wardrobe.wear(party, "hat", ""), "the shirt on, the hat off")
	var again: Party = Party.open(save, titans)
	check(again.clothes.worn == ({"shirt": "shirt-sea"} as Dictionary[String, String]) and again.clothes.owned.size() == 2 and HeroClothes.outfit == again.clothes.worn, "and so it is when the game opens again")


## A save from a later game with more in the shop: kept as it is, not worn, and not lost by buying here.
func later_game() -> void:
	var party: Party = open({"clothes": {"owned": ["moon-boots", "trail-cap"], "worn": {"hat": "trail-cap--gold", "cape": "red-cape", "shoes": "moon-boots"}, "closet": 3}})
	check(party.clothes.worn.is_empty() and party.clothes.owned == (["trail-cap"] as Array[String]), "what this game does not know is not worn")
	check(Wardrobe.buy(party, "shirt-sea").is_empty(), "he buys something")
	var now: Dictionary = disk()["clothes"]
	check((now["owned"] as Array).has("moon-boots") and int(now["closet"]) == 3, "what a later game wrote is still there")
	check(now["worn"] == {"hat": "trail-cap--gold", "cape": "red-cape", "shoes": "moon-boots", "shirt": "shirt-sea"}, "and worn there again (%s)" % now["worn"])


## The game is open twice (or the file came from another device): both buy.
func two_copies() -> void:
	var party: Party = open()
	var other := GameSave.new()
	root.add_child(other)
	other.use_file(FILE)
	var theirs: Party = Party.open(other, titans)
	check(Wardrobe.buy(theirs, "shoes-red").is_empty(), "the other copy buys shoes")
	check(Wardrobe.buy(party, "trail-cap").is_empty(), "this one a cap")
	var now: Dictionary = disk()["clothes"]
	check((now["owned"] as Array).has("shoes-red") and (now["owned"] as Array).has("trail-cap"), "both are theirs (%s)" % [now["owned"]])
	check(now["worn"] == {"hat": "trail-cap", "shoes": "shoes-red"}, "and on him (%s)" % now["worn"])
	other.queue_free()


## The hero of a fight wears what the player chose, each time, from one and the same shaped mesh (making it takes a while).
func in_a_fight() -> void:
	var party: Party = open({"clothes": {"owned": ["trail-cap", "shirt-sea", "jacket-plum"], "worn": {"hat": "trail-cap--dusk", "shirt": "shirt-sea", "top": "jacket-plum"}}})
	check(party.clothes.worn.size() == 3, "dressed up")
	var seen: Array[Mesh] = []
	for i: int in 2:
		var kid: FightTamer = FightTamer.make(BattleScreen.TAMER_AT, BattleScreen.FOE_AT)
		root.add_child(kid)
		check(HatFit.worn_by(kid) == "trail-cap--dusk", "his cap is on in the fight")
		check(TopFit.worn_by(kid) == "star-jacket--plum", "and his jacket")
		for node: Node in kid.find_children("*", "MeshInstance3D", true, false):
			var mesh_node := node as MeshInstance3D
			var paint := mesh_node.get_surface_override_material(0) as ShaderMaterial if mesh_node.get_surface_override_material_count() > 0 else null
			if paint != null and paint.shader.resource_path == LookToon.HERO_SHADER:
				check((paint.get_shader_parameter(&"dyed_a") as Vector4).x == 1.0, "his shirt has its color (%s)" % mesh_node.name)
				seen.append(mesh_node.mesh)
		root.remove_child(kid)
		kid.free()
		await wait_frames(2)
	check(seen.size() >= 2 and seen.all(func(mesh: Mesh) -> bool: return mesh == seen[0]), "both fights use one mesh (%d seen)" % seen.size())
