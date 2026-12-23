class_name TownWind
extends RefCounted
## The town's wind for code (chimney smoke). The shaders read the same numbers from
## assets/story/shaders/town_wind.gdshaderinc: keep the two the same. Code runs on the game's clock
## and the shaders on their own TIME, so smoke and trees share the rhythm, not the exact moment.

## Which way the wind blows, on the ground (x, z).
const DIRECTION: Vector2 = Vector2(0.92, 0.39)
## One turn an hour: every speed is a whole number of these, so the shaders' TIME, which starts
## again every hour, never makes the wind jump.
const HOUR: float = TAU / 3600.0
## Gusts an hour, and how many times an hour they drift earlier and later.
## tests/story/test_house_life.gd checks the shader include uses the same numbers.
const GUSTS: float = 250.0
const DRIFTS: float = 75.0
## How far a gust drifts (as a turn of the wave) and how sharp its peak is.
const DRIFT_AMOUNT: float = 0.8
const SHARPNESS: float = 6.0


## How strong the wind is at `time` (seconds): about 0 between gusts, 1 at the top of one.
static func gust(time: float) -> float:
	var wave: float = sin(time * HOUR * GUSTS + DRIFT_AMOUNT * sin(time * HOUR * DRIFTS))
	return pow(maxf(wave, 0.0), SHARPNESS)


## The wind as a push along the ground (x, z in metres per second²) for something light like
## smoke, at `time`.
static func push(time: float, calm: float, gusting: float) -> Vector3:
	var strength: float = lerpf(calm, gusting, gust(time))
	return Vector3(DIRECTION.x, 0.0, DIRECTION.y) * strength
