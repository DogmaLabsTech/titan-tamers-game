extends "res://tests/story/test_camera_feel.gd"
## The follow camera keeps the tamer well on screen, and its view on the world's ground, all through
## the walk tour, the moves tour (walk, run, skid, turn back) and the bike tour, at the iPad's and
## the PC's screen sizes. The helpers are test_camera_feel.gd's.


func checks() -> void:
	for size: Vector2i in SIZES:
		root.size = size
		await steps(2)
		await keeps_the_tamer_on_screen_through(size, "walk_tour.gd", "ROUTE", TownLayout.START)
		await keeps_the_tamer_on_screen_through(size, "moves_tour.gd", "WALK_RUN", TownLayout.START)
		await keeps_the_tamer_on_screen_through(size, "moves_tour.gd", "BIKE", TownLayout.START + Vector3(0.0, 0.0, 4.0))
	root.size = BASE_SIZE
