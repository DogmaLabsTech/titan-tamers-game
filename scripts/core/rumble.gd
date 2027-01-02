class_name Rumble
extends RefCounted
## Short, soft pulses. Tests can listen to them without a controller.

static var vibrate: Callable = _controllers


static func tap(at: Node) -> void:
	_play(at, 0.16, 0.04, 0.05)


static func thump(at: Node) -> void:
	_play(at, 0.24, 0.16, 0.09)


static func roll(at: Node) -> void:
	_play(at, 0.18, 0.10, 0.16)


static func _play(at: Node, weak: float, strong: float, seconds: float) -> void:
	if GameAudio.of(at).settings.rumble:
		vibrate.call(weak, strong, seconds)


static func _controllers(weak: float, strong: float, seconds: float) -> void:
	for pad: int in Input.get_connected_joypads():
		Input.start_joy_vibration(pad, weak, strong, seconds)
