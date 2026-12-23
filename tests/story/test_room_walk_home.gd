extends RoomWalkKit
## The home's room walked by the player's own input: see RoomWalkKit (tests/story/room_walk_kit.gd).


func run() -> void:
	building = "home"
	await super()
