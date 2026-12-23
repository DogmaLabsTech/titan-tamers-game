shader_type spatial;
// Gold on the menu's pictures: it mirrors a little painted studio, as polished metal does: a dark floor that
// warms towards its far edge, a crisp dark line there, a pale wall above it that deepens to honey, and a bright
// window high on the left. So every bevel is either bright or deep, and turning it makes the light run over it.
// The model's own baked shade stays in its creases.
render_mode unshaded, shadows_disabled;

uniform sampler2D paint : source_color, filter_linear_mipmap;
uniform vec4 deep : source_color = vec4(0.42, 0.21, 0.05, 1.0);
uniform vec4 amber : source_color = vec4(0.84, 0.53, 0.10, 1.0);
uniform vec4 honey : source_color = vec4(0.98, 0.76, 0.24, 1.0);
uniform vec4 bright : source_color = vec4(1.0, 0.93, 0.58, 1.0);
uniform vec4 window : source_color = vec4(1.0, 0.99, 0.90, 1.0);

void fragment() {
	vec3 r = normalize(mat3(INV_VIEW_MATRIX) * reflect(-VIEW, NORMAL));
	// Where the floor ends is low, so an upright face (a coin, a petal) mirrors the pale wall.
	float up = r.y + 0.46 + 0.05 * sin(r.x * 5.0);
	vec3 floor_c = mix(deep.rgb, amber.rgb, smoothstep(-0.85, -0.12, up));
	vec3 wall_c = mix(bright.rgb, honey.rgb, smoothstep(0.06, 0.62, up));
	wall_c = mix(wall_c, amber.rgb, 0.65 * smoothstep(0.80, 1.40, up));
	vec3 c = mix(floor_c, wall_c, smoothstep(-0.035, 0.035, up));
	c = mix(c, deep.rgb, 0.70 * smoothstep(0.13, 0.0, abs(up + 0.10)));
	// The wall away from the window is in shade.
	c = mix(c, amber.rgb * 0.80, 0.55 * smoothstep(0.25, 0.95, r.x));
	c = mix(c, window.rgb, smoothstep(0.80, 0.90, dot(r, normalize(vec3(-0.46, 0.58, 0.66)))));
	// A narrow light on the other side, and a band that runs over it as it turns.
	c = mix(c, bright.rgb, 0.85 * smoothstep(0.90, 0.97, dot(r, normalize(vec3(0.80, 0.10, 0.58)))));
	float band = r.x * 0.8 + r.y * 0.6;
	c = mix(c, window.rgb, 0.50 * smoothstep(0.09, 0.0, abs(band + 0.12)) * step(0.0, up));
	float crease = clamp(dot(texture(paint, UV).rgb, vec3(0.35, 0.5, 0.15)) * 2.9, 0.62, 1.04);
	ALBEDO = c * crease;
}
