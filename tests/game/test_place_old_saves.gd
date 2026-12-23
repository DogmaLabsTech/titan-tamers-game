extends GameTest
## An old save left in each of the island's other places (its place field holds the id, which the
## world kit and the shown names never change) still loads: the tamer stands in that town at the saved
## spot, the place is built (with its own file's keys, if any), and the map names it by its shown
## name. Made-up saves only (the fields of an old save, and one unknown field it must keep).

const OLD: String = '{"version": 1, "titans": [{"id": "bubbo", "nickname": "Blub"}], "badges": ["first", "tide", "ember", "gale"], "coins": 77, "zorblax": 3}'
## A spot in each place's town, from its middle.
const SPOT: Vector2 = Vector2(5.0, 9.0)

var router: GameRouter
var file: String


func run() -> void:
	router = GameRouter.of(root)
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/place-old-saves.json" % checkout
	StoryPlace.force_on = true
	for id: String in PlaceMaps.PLACES:
		await comes_back_in(id)
	StoryPlace.force_on = false
	clear()


func clear() -> void:
	for suffix: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)


func comes_back_in(id: String) -> void:
	clear()
	var data: Dictionary = JSON.parse_string(OLD)
	var spot: Vector3 = PlaceMaps.world(id, SPOT)
	data["place"] = {"area": id, "room": "", "x": spot.x, "y": 0.0, "z": spot.z, "yaw": 1.0}
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var out: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	out.store_string(JSON.stringify(data))
	out.close()
	GameSave.of(root).use_file(file)
	await router.go("story")
	await settle()
	for i: int in 4:
		await physics_frame
	var screen: StoryScreen = current_scene as StoryScreen
	var keeper: StoryPlace = screen.get_node("StoryPlace") as StoryPlace
	var travel: PlaceTravel = screen.get_node("PlaceTravel") as PlaceTravel
	var feet: Vector3 = screen.tamer().global_position
	check(keeper.outcome == "restored", "%s: the old save puts the tamer back (%s)" % [id, keeper.outcome])
	check(travel.area == id and travel.place != null and PlaceMaps.place_at(feet) == id, "%s: the tamer stands in that town (%s, %s)" % [id, travel.area, feet])
	check(Vector2(feet.x - spot.x, feet.z - spot.z).length() < 0.3, "%s: at the saved spot (%s)" % [id, feet])
	check(GamePlaces.where(id, "", feet) == GamePlaces.title(id), "%s: the map says %s" % [id, GamePlaces.title(id)])
	await click(screen.find_child(ScreenKit.BACK_BUTTON_NAME, true, false) as Control)
	await settle()
	var saved: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(file))
	check(int(saved.get("zorblax", 0)) == 3 and saved.get("badges", []).size() == 4, "%s: the save keeps its fields" % id)
