shader_type canvas_item;
// The catch game's panel: a slanted, softly rounded slab like the fight's own, plum with a cream rim, a rosy light
// along its top and a shadow under it.
uniform vec2 box = vec2(980.0, 170.0);
uniform float room = 30.0; // px round the box for its shadow
uniform float lean = 0.2;
uniform float radius = 24.0;
uniform vec4 top : source_color = vec4(0.51, 0.31, 0.45, 1.0);
uniform vec4 low : source_color = vec4(0.28, 0.15, 0.32, 1.0);
uniform vec4 rim : source_color = vec4(1.0, 0.94, 0.80, 1.0);
uniform vec4 warm : source_color = vec4(1.0, 0.46, 0.56, 1.0);
uniform float beat : hint_range(0.0, 1.0) = 0.0;
uniform float shown : hint_range(0.0, 1.0) = 1.0;

float slab(vec2 p, vec2 half_box) {
	p.x += p.y * lean;
	vec2 q = abs(p) - half_box + radius;
	return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - radius;
}

void fragment() {
	vec2 p = UV * (box + 2.0 * room) - room - box * 0.5;
	vec2 half_box = box * 0.5 - vec2(box.y * 0.5 * lean, 0.0);
	float d = slab(p, half_box);
	float shadow = 0.42 * (1.0 - smoothstep(-6.0, room - 6.0, slab(p - vec2(0.0, 8.0), half_box)));
	float down = clamp(p.y / box.y + 0.5, 0.0, 1.0);
	vec3 face = mix(top.rgb, low.rgb, smoothstep(0.0, 1.0, down));
	float aside = p.x / (box.x * 0.42);
	float glow = exp(-aside * aside) * (1.0 - down);
	face = mix(face, warm.rgb, glow * (0.45 + 0.32 * beat));
	float lip = smoothstep(-16.0, -5.0, d);
	face *= 1.0 + lip * (0.24 - 0.56 * down);
	face = mix(face, rim.rgb * (1.0 - 0.22 * down), smoothstep(-5.5, -4.0, d));
	float inside = 1.0 - smoothstep(-0.8, 0.8, d);
	float a = mix(shadow, mix(top.a, 1.0, smoothstep(-5.5, -4.0, d)), inside);
	COLOR = vec4(mix(vec3(0.05, 0.02, 0.10), face, inside), a * shown);
}
