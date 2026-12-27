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
	"res://assets/titans/look/look_leaves.png",
	"res://assets/titans/look/look_bark.png",
	"res://assets/titans/look/look_toon.gdshader",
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
	for model: String in PeopleLooks.HEADS:
		if ResourceLoader.exists(PeopleLooks.path_of(model)):
			out.append(PeopleLooks.path_of(model))
	for keeper: String in RoomLife.KEEPERS.values():
		out.append(keeper)
	out.append(GymLife.PIECES)
	for item: String in ItemModel.IDS:
		out.append(ItemModel.path_for(item))
	out.append_array(LOOKS)
	return out
