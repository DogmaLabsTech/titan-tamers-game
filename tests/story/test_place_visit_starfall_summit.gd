extends PlacesKit
## Starfall Summit visited (doors, healer, shop, gym, wild titans, music): see PlacesKit (tests/story/places_kit.gd).


func run() -> void:
	# Steers by the compass and checks what the high camera shows, so it opens with that one.
	FollowCamera.opens_with = FollowCamera.HIGH
	place = "starfall-summit"
	walk = false
	await super()
