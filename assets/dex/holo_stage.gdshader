shader_type canvas_item;
// The dark little stage the holograms stand on: night blue with a breath of the titan's own colour, a brass lamp plate in the
// floor whose rings turn, the cone of light that comes out of it, and motes that rise in it. (DexPageParts)

uniform vec2 size = vec2(600.0, 600.0);
uniform vec4 own : source_color = vec4(0.9, 0.35, 0.13, 1.0);
uniform vec4 beam : source_color = vec4(0.42, 0.93, 1.0, 1.0);
// Where the plate is (0 top, 1 bottom), its half width (a share of the height), and how bright the light is (0 off).
uniform float plate = 0.845;
uniform float wide = 0.34;
uniform float lit : hint_range(0.0, 1.0) = 1.0;
uniform float corner = 30.0;

float hash(vec2 p) {
	p = fract(p * vec2(0.3183, 0.3678) + 0.1);
	p *= 17.0;
	return fract(p.x * p.y * (p.x + p.y));
}

void fragment() {
	vec2 px = UV * size;
	float unit = 1.0 / size.y;
	// Seen from the middle of the plate, in shares of the height.
	vec2 at = (px - vec2(size.x * 0.5, size.y * plate)) * unit;
	float soft = 1.5 * unit;

	vec3 c = mix(vec3(0.055, 0.095, 0.205), vec3(0.030, 0.050, 0.120), smoothstep(0.0, 1.0, UV.y));
	c += own.rgb * 0.38 * exp(-dot((at + vec2(0.0, 0.42)) * vec2(1.35, 1.7), (at + vec2(0.0, 0.42)) * vec2(1.35, 1.7)) * 3.4);
	// Faint rings behind, like ripples of the light.
	float back = length(at + vec2(0.0, 0.40));
	c += beam.rgb * 0.045 * smoothstep(0.012, 0.0, abs(fract(back * 5.0 - TIME * 0.05) - 0.5) * 0.2) * smoothstep(0.75, 0.15, back) * lit;

	// The floor: a little lighter round the plate.
	const float FLAT = 0.235;
	vec2 on = vec2(at.x, at.y / FLAT);
	float r = length(on) / wide;
	float a = atan(on.y, on.x);
	c += beam.rgb * 0.32 * exp(-max(r - 1.0, 0.0) * 3.2) * step(1.0, r) * lit;

	// The cone of light, wider at the top.
	float up = -at.y;
	float half_wide = wide * (0.80 + 0.55 * up);
	float cone = smoothstep(half_wide, half_wide * 0.55, abs(at.x)) * smoothstep(-0.02, 0.06, up) * exp(-up * 2.1);
	float streak = 0.75 + 0.25 * sin(at.x / max(half_wide, 0.01) * 21.0 + sin(TIME * 0.4) * 2.0);
	c += beam.rgb * cone * streak * 0.40 * lit;

	// The plate: a brass rim with a dark lip, glass inside with turning rings.
	float rr = soft / (wide * FLAT);
	float lip = smoothstep(1.16 + rr, 1.16, length(vec2(at.x, (at.y - 0.016) / FLAT)) / wide);
	c = mix(c, mix(vec3(0.24, 0.125, 0.035), vec3(0.64, 0.34, 0.09), smoothstep(-wide, wide, -at.x)), lip);
	float rim = smoothstep(1.16 + rr, 1.16, r);
	vec3 brass = mix(vec3(0.55, 0.33, 0.09), vec3(1.0, 0.80, 0.36), 0.5 + 0.5 * sin(a * 2.0 + 0.9)) * (0.92 + 0.18 * smoothstep(1.02, 1.14, r));
	c = mix(c, brass, rim);
	float glass = smoothstep(1.0 + rr, 1.0, r);
	vec3 inside = mix(vec3(0.03, 0.12, 0.18), beam.rgb, (0.15 + 0.82 * smoothstep(1.0, 0.0, r)) * lit);
	float ring = smoothstep(0.035, 0.0, abs(r - 0.86)) + smoothstep(0.022, 0.0, abs(r - 0.50));
	float ticks = smoothstep(0.30, 0.42, abs(fract(a / 6.2832 * 28.0 + TIME * 0.16) - 0.5)) * smoothstep(0.055, 0.03, abs(r - 0.70));
	float arcs = step(0.5, fract(a / 6.2832 * 3.0 - TIME * 0.07)) * smoothstep(0.03, 0.0, abs(r - 0.30));
	inside += beam.rgb * (0.65 * ring + 0.55 * ticks + 0.6 * arcs) * lit;
	c = mix(c, inside, glass);

	// Motes.
	for (float k = 0.0; k < 2.0; k++) {
		vec2 grid = vec2(at.x * (9.0 + 4.0 * k) + k * 3.7, at.y * (5.0 + 2.0 * k) + TIME * (0.16 + 0.08 * k));
		vec2 id = floor(grid);
		vec2 spot = vec2(0.2) + 0.6 * vec2(hash(id + 3.0), hash(id + 9.0));
		vec2 off = (fract(grid) - spot) / vec2(9.0 + 4.0 * k, 5.0 + 2.0 * k);
		float dot_here = smoothstep(0.0048, 0.0012, length(off)) * step(0.45, hash(id));
		c += beam.rgb * dot_here * 0.75 * (0.5 + 0.5 * sin(TIME * 1.7 + hash(id) * 40.0)) * smoothstep(half_wide * 1.25, half_wide * 0.5, abs(at.x)) * smoothstep(0.0, 0.10, up) * smoothstep(0.95, 0.5, up) * lit;
	}

	// Round corners and a brass edge, the same as the plate's.
	vec2 q = abs(px - size * 0.5) - size * 0.5 + corner;
	float edge = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - corner;
	c = mix(c, c * 0.55, smoothstep(-26.0, -5.0, edge));
	vec3 band = mix(vec3(1.0, 0.82, 0.42), vec3(0.62, 0.38, 0.12), UV.y);
	c = mix(c, band, smoothstep(-6.2, -5.0, edge));
	c = mix(c, vec3(0.20, 0.10, 0.04), smoothstep(-1.6, -0.6, edge));
	COLOR = vec4(c, smoothstep(0.7, -0.7, edge)) * COLOR;
}
