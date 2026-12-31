class_name StoryAhead
extends RefCounted
## The files Story Mode reads before its town can show, for the main menu to read while the player is still there
## (ReadAhead): the first opening after the game starts then no longer waits for the disk. The scene's own files
## come first, then what its scripts load by name. The wild titans are left out: which ones walk about is drawn
## by lot. tests/story/test_story_ahead.gd says when a big file the town opens with is missing here.

## The ground's and the light's pictures and shaders that scripts load by name.
const LOOKS: Array[String] = [
	"res://assets/story/ground/water_paint.png",
	"res://assets/story/places/shellport/paint/trim.png",
	"res://assets/fusion/lab-house-light.png",
	"res://assets/fusion/lab-house-night.png",
	"res://assets/story/paint/stone/old.png",
	"res://assets/titans/look/look_leaves.png",
	"res://assets/titans/look/look_bark.png",
	"res://assets/titans/look/look_toon.gdshader",
	"res://assets/titans/look/look_toon_person.gdshader",
	"res://assets/titans/look/look_toon_hero.gdshader",
	"res://assets/clothes/outfit/mask-a.png",
	"res://assets/clothes/outfit/mask-b.png",
	"res://assets/clothes/shop-wagon.glb",
	"res://assets/clothes/shop-wagon-light.png",
	"res://assets/clothes/shop-wagon-night.png",
	"res://assets/titans/look/look_toon_lod.gdshader",
	"res://assets/titans/look/look_leaves.gdshader",
	"res://assets/pack/benny.webp",
]


static func files() -> Array[String]:
	var out: Array[String] = []
	var scene: String = GameRouter.SCREENS["story"]
	for entry: String in ResourceLoader.get_dependencies(scene):
		# "uid://...::type::res://path", or only the path.
		out.append(entry.get_slice("::", entry.get_slice_count("::") - 1))
	out.append(scene)
	for who: String in PeopleLooks.FIRST_TOWN:
		var model: String = PeopleLooks.path_of(PeopleLooks.model_of(who, "tamer"))
		if ResourceLoader.exists(model) and not out.has(model):
			out.append(model)
	for pair: Array in TownFolk.PAIRS[GamePlaces.HEARTHFIELD]:
		for one: Array in [pair[2], pair[3]]:
			var model: String = PeopleLooks.path_of(one[0])
			if not out.has(model):
				out.append(model)
	for keeper: String in RoomLife.KEEPERS.values():
		out.append(keeper)
	out.append(GymLife.PIECES)
	for item: String in ItemModel.IDS:
		out.append(ItemModel.path_for(item))
	var quests: QuestBook = StoryBook.shared().quests
	for thing: String in quests.things:
		if str(quests.things[thing]["area"]) == GamePlaces.HEARTHFIELD:
			out.append_array(QuestThing.files_of(quests.things[thing]))
	out.append_array(LOOKS)
	return out
