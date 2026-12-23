extends GameTest
## The places' shown names: the ids stay, the player reads the names from GamePlaces' one table, in the goal line too.

const SHOWN: Dictionary[String, Array] = {
	"hearthfield": ["Hearthfield", "Whisper Meadow"],
	"shellport": ["Shellport", "Tide Flats"],
	"cinder-hollow": ["Cinder Hollow", "Ash Trail"],
	"galecrest": ["Galecrest", "Windy Pass"],
	"starfall-summit": ["Starfall Summit", "Summit Trail"],
}


func run() -> void:
	check(GamePlaces.ORDER == (SHOWN.keys() as Array[String]), "the place ids and their order are unchanged")
	for id: String in SHOWN:
		check(GamePlaces.title(id) == SHOWN[id][0], "%s shows as %s (%s)" % [id, SHOWN[id][0], GamePlaces.title(id)])
		check(GamePlaces.where(id, "", PlaceMaps.world(id, Vector2(0.0, -40.0)) if id != "hearthfield" else Vector3(0, 0, -60)) == SHOWN[id][1],
				"%s's wild area shows as %s" % [id, SHOWN[id][1]])
	var badges: Array[String] = []
	for gym: String in GameGyms.ORDER:
		var place: String = GamePlaces.place_of_gym(gym)
		check(GamePlaces.goal(badges).contains(GamePlaces.title(place)), "the goal before the %s badge names %s (%s)" % [gym, GamePlaces.title(place), GamePlaces.goal(badges)])
		badges.append(str(GameGyms.of(gym).get("badge", gym)))
