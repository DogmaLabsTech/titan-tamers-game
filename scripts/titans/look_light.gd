class_name LookLight
extends RefCounted
## The game's style light (docs/art-style.md, "Light and shadow"): a warm sun from front-left and
## above with soft shadows, a cool rim light from behind that outlines bodies, a soft painted sky
## that also lights the shade, a warm haze that fades the distance, and a gently muted AgX colour
## grade. The look test (scenes/titans/look_test.tscn) and the fights' stages call add_to(), Story Mode
## takes its grade (grade()), so the whole game shares one light.
## Mobile renderer only: no SSAO, SSR or volumetric fog, so soft shade comes from the sky light and
## from the shade painted into each model's texture.

## Sun: 40 degrees above the horizon, from 35 degrees left of straight ahead (the camera looks -z).
const SUN_ROTATION: Vector3 = Vector3(-40.0, -35.0, 0.0)
const SUN_COLOUR: Color = Color(1.0, 0.92, 0.77)
const SUN_ENERGY: float = 1.7
const COMPATIBILITY_SUN: float = 0.36
## How wide the sun looks (degrees): wider gives softer shadow edges.
const SUN_SIZE: float = 1.5
const SHADOW_DISTANCE: float = 20.0
## How dark a cast shadow is (1: no sun at all in it).
const SHADOW_DARK: float = 0.86
## Rim: low, from behind and to the right, a soft pale blue without shadows, and with only a
## faint highlight (RIM_SHINE) so skin and cloth never look shiny.
const RIM_ROTATION: Vector3 = Vector3(-18.0, 160.0, 0.0)
const RIM_COLOUR: Color = Color(0.74, 0.84, 1.0)
const RIM_ENERGY: float = 0.7
const RIM_SHINE: float = 0.12
## The painted sky (assets/titans/look/look_sky.gdshader): a deep clear blue over a pale horizon, soft
## painted clouds (look_clouds.gdshaderinc) and a warm glow round the sun. It is also
## the ambient light for the ground and grass (their shade takes a soft blue from it); toon-shaded
## models (LookToon) and the trees' crowns turn it off and use their own shade colour.
const SKY_SHADER: String = "res://assets/titans/look/look_sky.gdshader"
const AMBIENT_ENERGY: float = 0.8
## The sky's colours (look_sky.gdshader's own; paint_sky mixes a place's air into them).
const SKY_TOP: Color = Color(0.09, 0.36, 0.72)
const SKY_MIDDLE: Color = Color(0.27, 0.6, 0.84)
const SKY_HORIZON: Color = Color(0.62, 0.84, 0.9)
## Haze: starts 20 m away, full at 240 m (the far hills fade into it), a light cyan-blue; the sky
## paints its own haze at the horizon.
const HAZE_COLOUR: Color = Color(0.72, 0.86, 0.9)
const HAZE_BEGIN: float = 20.0
const HAZE_END: float = 240.0
const HAZE_STRENGTH: float = 0.8
## Colour grade: clear, friendly colour that is never harsh. The tonemap's own contrast is gentle, and the
## grade's curve (grade_curve) lifts the deepest shade to a soft blue instead of black and warms the brightest
## light a little, as a painter mixes shade. (More contrast turns the shadows on grass
## near black and the midday paths orange.)
const SATURATION: float = 1.16
const CONTRAST: float = 1.0
const TONE_CONTRAST: float = 1.22
## The light that becomes pure white. The Mobile renderer keeps nothing brighter than 2, so the tonemap's own 16 leaves
## every sunlit wall and cloud a dull grey.
const TONE_WHITE: float = 4.0
## The camera's exposure: AgX draws the middle dark, so a sunny noon needs a little more.
const EXPOSURE: float = 1.16
## The colour black becomes and the colour white becomes, at the style's noon.
const SHADE_LIFT: Color = Color(0.035, 0.055, 0.1)
const LIGHT_TINT: Color = Color(1.0, 0.995, 0.97)
## How many points the grade's curve is drawn through, and how fast the lift fades towards the light.
const CURVE_POINTS: int = 12
const LIFT_FADE: float = 2.6


## The style's environment: sky, ambient light, haze, tonemap and grade.
static func make_environment() -> Environment:
	var sky_material := ShaderMaterial.new()
	sky_material.shader = load(SKY_SHADER) as Shader
	sky_material.set_shader_parameter(&"haze_colour", HAZE_COLOUR)
	LookLand.paint(sky_material)
	var sky := Sky.new()
	sky.sky_material = sky_material
	# The sky stands still: its light is worked out once, at a small size.
	sky.process_mode = Sky.PROCESS_MODE_QUALITY
	sky.radiance_size = Sky.RADIANCE_SIZE_128
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = AMBIENT_ENERGY
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	grade(env)
	return env


## The style's tonemap, haze and colour grade on `env` (no sky or ambient): make_environment() uses
## it, and Story Mode, whose sky and ambient follow its time of day (scripts/story/day_cycle.gd),
## sets them on its own environment the same way.
static func grade(env: Environment) -> void:
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = EXPOSURE
	env.fog_enabled = true
	env.fog_mode = Environment.FOG_MODE_DEPTH
	env.fog_light_color = HAZE_COLOUR
	env.fog_depth_begin = HAZE_BEGIN
	env.fog_depth_end = HAZE_END
	env.fog_density = HAZE_STRENGTH
	env.fog_sky_affect = 0.0
	env.fog_aerial_perspective = 0.5
	env.glow_enabled = true
	env.glow_intensity = 0.4
	env.glow_bloom = 0.03
	env.glow_hdr_threshold = 1.1
	env.tonemap_agx_contrast = TONE_CONTRAST
	env.tonemap_agx_white = TONE_WHITE
	env.adjustment_enabled = true
	env.adjustment_saturation = SATURATION
	env.adjustment_contrast = CONTRAST
	env.adjustment_color_correction = grade_curve(SHADE_LIFT, LIGHT_TINT)


## How much of its strength a sun with shadows keeps on this renderer. The Compatibility renderer (opengl3) draws such a
## sun on its own and adds it to the shade as the eye sees it (sRGB), not as light, so sun and shade together come out
## far too pale; this much of the sun brings a sunlit wall back to what the Mobile renderer shows.
static func sun_share() -> float:
	return COMPATIBILITY_SUN if RenderingServer.get_current_rendering_method() == "gl_compatibility" else 1.0


## Gives the painted sky of `env` (make_environment) a place's own air: its haze at the horizon and below, and its
## sun's colour in the glow and on the clouds' lit sides. A low red sun over a dusty haze so gets a warm evening sky,
## a cold high one stays blue.
static func paint_sky(env: Environment, haze: Color, sun_colour: Color) -> void:
	var sky: ShaderMaterial = env.sky.sky_material as ShaderMaterial if env.sky != null else null
	if sky == null or sky.shader.resource_path != SKY_SHADER:
		return
	var warm: float = clampf((sun_colour.r - sun_colour.b) * 1.6 - 0.35, 0.0, 1.0)
	sky.set_shader_parameter(&"haze_colour", haze)
	# Every place has a haze of its own, so the haze also picks which clouds stand ahead.
	sky.set_shader_parameter(&"turned", fposmod(haze.r * 31.0 + haze.g * 17.0 + haze.b * 7.0, TAU))
	sky.set_shader_parameter(&"horizon_colour", SKY_HORIZON.lerp(haze.lerp(sun_colour, 0.5), 0.35 + 0.6 * warm))
	sky.set_shader_parameter(&"middle_colour", SKY_MIDDLE.lerp(haze.lerp(Color(0.62, 0.62, 0.8), 0.45), 0.75 * warm))
	sky.set_shader_parameter(&"top_colour", SKY_TOP.lerp(Color(0.2, 0.3, 0.58), warm))
	sky.set_shader_parameter(&"glow_colour", sun_colour)
	sky.set_shader_parameter(&"cloud_lit", Color(1.0, 0.985, 0.95).lerp(sun_colour, 0.2 + 0.5 * warm))
	sky.set_shader_parameter(&"cloud_shade", Color(0.6, 0.7, 0.84).lerp(haze.lerp(Color(0.52, 0.48, 0.66), 0.6), 0.8 * warm))


## The grade's curve: what every channel's brightness becomes, from `lift` (black) to `tint` (white). The lift
## fades fast, so only the deep shade takes its colour and the middle tones stay as painted.
static func grade_curve(lift: Color, tint: Color) -> GradientTexture1D:
	var curve := GradientTexture1D.new()
	curve.gradient = Gradient.new()
	set_grade_curve(curve, lift, tint)
	return curve


## Sets `curve` (grade_curve) to another lift and tint: Story Mode's follows the time of day.
static func set_grade_curve(curve: GradientTexture1D, lift: Color, tint: Color) -> void:
	var offsets: PackedFloat32Array = []
	var colours: PackedColorArray = []
	for i: int in CURVE_POINTS:
		var x: float = float(i) / (CURVE_POINTS - 1)
		offsets.append(x)
		colours.append(graded(x, lift, tint))
	curve.gradient.offsets = offsets
	curve.gradient.colors = colours


## What brightness `x` (0 to 1) becomes in each channel under `lift` and `tint`.
static func graded(x: float, lift: Color, tint: Color) -> Color:
	var share: float = pow(1.0 - x, LIFT_FADE)
	return Color(minf(x * tint.r + lift.r * share, 1.0), minf(x * tint.g + lift.g * share, 1.0), minf(x * tint.b + lift.b * share, 1.0))


## Adds the style light to `root`: a WorldEnvironment ("LookEnvironment"), the sun ("Sun") and the
## rim light ("RimLight").
static func add_to(root: Node3D) -> void:
	var world := WorldEnvironment.new()
	world.name = "LookEnvironment"
	world.environment = make_environment()
	root.add_child(world)
	var sun := DirectionalLight3D.new()
	sun.name = "Sun"
	sun.rotation_degrees = SUN_ROTATION
	sun.light_color = SUN_COLOUR
	# A saved scene keeps the builder's renderer's share: LookTest sets it again when it runs.
	sun.light_energy = SUN_ENERGY * sun_share()
	sun.light_angular_distance = SUN_SIZE
	sun.shadow_enabled = true
	sun.shadow_blur = 2.4
	sun.shadow_opacity = SHADOW_DARK
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sun.directional_shadow_max_distance = SHADOW_DISTANCE
	# The near half gets the finer shadow picture: that is where the fighters and the tamer stand.
	sun.directional_shadow_split_1 = 0.5
	root.add_child(sun)
	var rim := DirectionalLight3D.new()
	rim.name = "RimLight"
	rim.rotation_degrees = RIM_ROTATION
	rim.light_color = RIM_COLOUR
	rim.light_energy = RIM_ENERGY
	rim.light_specular = RIM_SHINE
	# Lights the models only: the sky's glow and lit cloud edges follow the sun (the sky shader's
	# first light) and never the rim.
	rim.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY
	root.add_child(rim)
