class_name MpTestKit
extends RefCounted
## Helpers for the Multiplayer tests: a free port on this computer, whether a port is taken, and
## waiting until something is true.


## A UDP port on 127.0.0.1 that nothing uses right now.
static func free_port() -> int:
	var candidate: int = 0
	for attempt: int in 50:
		candidate = 30000 + randi() % 30000
		if port_is_free(candidate):
			break
	return candidate


## True when nothing listens on `port` (UDP, any address): binding it ourselves works.
static func port_is_free(port: int) -> bool:
	var probe := PacketPeerUDP.new()
	var ok: bool = probe.bind(port, "*") == OK
	probe.close()
	return ok


## Waits until `condition` returns true, for at most `seconds`. True when it did.
static func until(tree: SceneTree, condition: Callable, seconds: float = 3.0) -> bool:
	var deadline: int = Time.get_ticks_msec() + int(seconds * 1000.0)
	while Time.get_ticks_msec() < deadline:
		if condition.call():
			return true
		await tree.process_frame
	return bool(condition.call())


## Waits until a list that a finger pushed has stopped gliding.
static func at_rest(tree: SceneTree, scroll: ScrollContainer) -> void:
	var still: int = 0
	while still < 5:
		var before: int = scroll.scroll_vertical
		await tree.process_frame
		still = still + 1 if scroll.scroll_vertical == before else 0


## Puts a made-up team in the save, in memory only (never written), so tests never send or show a
## real player's titans.
static func use_made_up_team(tree: SceneTree) -> void:
	var save: GameSave = GameSave.of(tree.root)
	save.titans.clear()
	save.titans.append(GameSave.OwnedTitan.new("drageen", "Flapjack"))
	save.titans.append(GameSave.OwnedTitan.new("splashfin", ""))
	save.set_field("fighters", [{"uid": "a", "id": "drageen", "nickname": "Flapjack", "level": 5}, {"uid": "b", "id": "splashfin", "level": 5}])
