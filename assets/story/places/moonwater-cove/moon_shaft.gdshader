shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// A shaft of moonlight (MoonPool): a soft pale pane, brightest low over the pool, with slow streaks and dust in it.
// Every motion makes whole turns an hour, so TIME's hourly restart never shows.

uniform vec3 colour : source_color = vec3(0.5, 0.72, 1.0);
uniform float strength = 0.16;

void fragment() {
	float across = UV.x * 2.0 - 1.0;
	float up = 1.0 - UV.y;
	float soft = pow(max(1.0 - across * across, 0.0), 2.0);
	float streaks = 0.75 + 0.25 * sin(across * 9.0 + 6.2831853 * 90.0 * TIME / 3600.0) * sin(across * 4.0 - 6.2831853 * 60.0 * TIME / 3600.0);
	float tall = smoothstep(0.0, 0.06, up) * (1.0 - smoothstep(0.25, 1.0, up));
	// Gone before it reaches the lens: a pane through the camera would end in a hard line down the screen.
	float near = smoothstep(2.5, 8.0, -VERTEX.z);
	ALBEDO = colour * strength * soft * streaks * tall * near;
}
