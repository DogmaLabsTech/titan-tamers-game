class_name LandmarkMotion
extends Node
## A place's moving landmarks (the world kit's "spin" and "clock" keys, PlaceKit.landmark_motion;
## docs/world-kit.md): a carousel's model turns `spin` degrees a second about its own y at its pivot
## (its box that blocks stays still), and a clock's hands (ClockHands) show DayCycle's time.
## DayCycle is found beside the World node this place is under; without one the clocks show START_TIME.

## [the landmark's Model node, degrees per second].
var spins: Array[Array] = []
## The clocks' hands.
var clocks: Array[ClockHands] = []

var _day: DayCycle


func _ready() -> void:
	var at: Node = get_parent()
	while at != null and _day == null:
		_day = at.get_node_or_null("DayCycle") as DayCycle
		at = at.get_parent()
	show_time(_day.time if _day != null else DayCycle.START_TIME)


func _process(delta: float) -> void:
	for spin: Array in spins:
		var model: Node3D = spin[0] as Node3D
		model.rotation.y = fposmod(model.rotation.y + deg_to_rad(float(spin[1])) * delta, TAU)
	if _day != null:
		show_time(_day.time)


## Sets every clock's hands to `day_time` (DayCycle's: 0 midnight, 0.5 noon).
func show_time(day_time: float) -> void:
	for clock: ClockHands in clocks:
		clock.show_time(day_time)
