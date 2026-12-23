shader_type spatial;
// The line of a closed eye (TitanLids), drawn over the lid: UV2 goes from -1 to 1 across and up the eye. It hangs
// down for a titan asleep and arches up for a happy one. wide 0: nothing at all.
render_mode unshaded, shadows_disabled, depth_draw_never;

uniform bool happy = false;
uniform float wide = 0.15;
uniform vec4 ink : source_color = vec4(0.17, 0.10, 0.13, 1.0);

void fragment() {
	float x = UV2.x;
	float at = happy ? 0.34 - 0.72 * x * x : -0.36 + 0.52 * x * x;
	float slope = happy ? -1.44 * x : 1.04 * x;
	float off = abs(UV2.y - at) / sqrt(1.0 + slope * slope);
	// Round at its ends, a little thicker in its middle.
	float thick = wide * (1.0 - 0.35 * x * x);
	float line = 1.0 - smoothstep(thick - 0.05, thick + 0.05, max(off, (abs(x) - 0.86) * 1.6 + thick));
	if (wide <= 0.0 || line < 0.02) {
		discard;
	}
	ALBEDO = ink.rgb;
	ALPHA = line;
}
