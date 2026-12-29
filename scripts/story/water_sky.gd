class_name WaterSky
## The sky that Story Mode's waters mirror (assets/story/shaders/water_sky.gdshaderinc): DayCycle hands every one of them
## the hour's colours at once, as it paints the sky, through the project's shader globals (project.godot, shader_globals:
## noon's). So no pond, river or puddle needs its material looked up, not even in a place added later.

## The sun's sparkle on the water is at most this strong, and the moon's this many times its light: faint light, but on
## dark water it is what shows.
const SUN_MOST: float = 1.3
const MOON: float = 2.2
## How bright the mirrored clouds are by day and by night.
const CLOUDS_DAY: float = 1.35
const CLOUDS_NIGHT: float = 0.8


## Lights the waters for the day's values `now` (DayCycle.values_at, moody()), the light coming from `sunward`.
static func light(now: Dictionary, sunward: Vector3) -> void:
	var colours: Dictionary[StringName, Vector3] = colours_of(now)
	for name: StringName in colours:
		RenderingServer.global_shader_parameter_set(name, colours[name])
	RenderingServer.global_shader_parameter_set(&"water_sun_way", sunward)


## The shader globals' colours for the day's values `now`, in linear light (both renderers).
static func colours_of(now: Dictionary) -> Dictionary[StringName, Vector3]:
	var night: float = now.night
	var sparkle: float = minf(float(now.energy), SUN_MOST) * lerpf(1.0, MOON, night)
	return {&"water_sky_top": linear(now.top), &"water_sky_horizon": linear(now.horizon),
			&"water_sky_clouds": linear(now.clouds) * lerpf(CLOUDS_DAY, CLOUDS_NIGHT, night), &"water_sun": linear(now.light) * sparkle}


static func linear(colour: Color) -> Vector3:
	var lit: Color = colour.srgb_to_linear()
	return Vector3(lit.r, lit.g, lit.b)
