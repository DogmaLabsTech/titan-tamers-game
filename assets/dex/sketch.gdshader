shader_type canvas_item;
// An old sheet of drawing paper with nothing on it yet but a pencil's quick ground and a little shading: where the photo
// of a titan not caught yet will be.

uniform sampler2D grain : filter_linear_mipmap, repeat_enable;
uniform vec2 size = vec2(500.0, 500.0);
uniform vec4 paper : source_color = vec4(0.905, 0.848, 0.724, 1.0);
uniform vec4 pencil : source_color = vec4(0.42, 0.38, 0.36, 1.0);
uniform float corner = 16.0;
// Where the titan's feet are, from the top (pixels).
uniform float feet = 400.0;

varying vec2 at;

void vertex() {
	at = UV * size;
}

// Slanting strokes `apart` pixels from each other, wavering and worn by the paper: 0 none, 1 pencil.
float strokes(vec2 p, vec2 across, float apart, float g, float seed) {
	float wave = texture(grain, p / 900.0 + seed).r * 26.0;
	float line = abs(fract((dot(p, across) + wave) / apart) - 0.5) * 2.0;
	return smoothstep(0.62, 0.95, line) * smoothstep(0.36, 0.62, g + 0.10);
}

void fragment() {
	vec2 p = at;
	float g = texture(grain, p / 430.0).r;
	float fine = texture(grain, p / 150.0 + 0.3).r;
	float broad = texture(grain, p / 1500.0 + 0.7).r;
	vec2 q = abs(p - size * 0.5) - size * 0.5 + corner;
	float edge = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - corner;
	vec3 c = paper.rgb * (0.93 + 0.15 * g) * (0.95 + 0.10 * broad);
	// Age: tea-brown along the edges and in a blot or two.
	float age = smoothstep(-120.0, 0.0, edge + (broad - 0.5) * 90.0);
	c *= mix(vec3(1.0), vec3(0.86, 0.76, 0.60), age * 0.75);
	c *= mix(vec3(1.0), vec3(0.93, 0.87, 0.76), smoothstep(0.55, 0.72, broad));
	// A soft shade round the shape, and the ground under it.
	vec2 mid = vec2(size.x * 0.5, feet - size.y * 0.36);
	float round_it = (1.0 - smoothstep(size.y * 0.26, size.y * 0.62, length((p - mid) * vec2(1.0, 0.9))));
	float under = smoothstep(feet - 14.0, feet + 6.0, p.y) * (1.0 - smoothstep(feet + 20.0, size.y + 10.0, p.y));
	float sides = (1.0 - smoothstep(size.x * 0.24, size.x * 0.52, abs(p.x - size.x * 0.5)));
	float lead = 0.20 * round_it * strokes(p, vec2(0.80, 0.60), 15.0, fine, 0.1);
	lead += 0.55 * under * sides * strokes(p, vec2(0.10, 0.995), 9.0, fine, 0.5);
	lead += 0.40 * under * sides * strokes(p, vec2(0.45, 0.89), 13.0, fine, 0.8) * (1.0 - smoothstep(size.x * 0.10, size.x * 0.34, abs(p.x - size.x * 0.5)));
	c = mix(c, pencil.rgb, clamp(lead, 0.0, 0.8));
	c *= 1.0 - 0.25 * smoothstep(-7.0, 0.0, edge) * (1.0 - smoothstep(0.0, size.y * 0.6, p.y));
	COLOR = vec4(c, (1.0 - smoothstep(-0.7, 0.7, edge)));
}
