extends DoorsKit
## Every door of the island's other towns (four a town, and the daycare's in Shellport, turned west), in and out at a run (DoorsKit.through).


func run() -> void:
	await open_story("doors-places")
	var travel: PlaceTravel = screen().get_node("PlaceTravel") as PlaceTravel
	var tried: int = 0
	for place: String in GamePlaces.ORDER:
		if place == GamePlaces.HEARTHFIELD:
			continue
		travel.go_now(place)
		await steps(5)
		for index: int in doors().houses.buildings.size():
			await through(index, place)
			tried += 1
	check(tried == 17, "every door was tried (%d)" % tried)
