extends RoomWalkKit
## The shop's room walked by the player's own input: see RoomWalkKit (tests/story/room_walk_kit.gd).


func run() -> void:
	building = "shop"
	await super()
