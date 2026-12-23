extends GymPlayKit
## Sol, the cosmic gym of starfall-summit, played from its door to the badge by touch, then by controller, and
## visited with a save that already has the badge (GymPlayKit says how).


func run() -> void:
	await play_gym("starfall-summit")
