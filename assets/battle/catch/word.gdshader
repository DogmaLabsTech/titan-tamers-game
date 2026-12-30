shader_type canvas_item;
// The catch's big word (CatchGame): its letters light at the top and deep at the foot, a clear cut across the middle;
// the dark edge round them stays as it is drawn. Each letter is drawn round its own middle line (y 0).
uniform vec4 high : source_color = vec4(1.0, 0.97, 0.72, 1.0);
uniform vec4 deep : source_color = vec4(1.0, 0.62, 0.10, 1.0);
uniform float tall = 80.0;
varying float y;

void vertex() {
	y = VERTEX.y;
}

void fragment() {
	// White is a letter's face, anything darker its edge.
	float face = step(0.5, COLOR.b);
	float down = clamp(y / tall + 0.5, 0.0, 1.0);
	vec3 paint = mix(high.rgb, deep.rgb, smoothstep(0.15, 1.0, down));
	paint = mix(paint, high.rgb, 0.65 * (1.0 - smoothstep(0.40, 0.44, down)));
	paint *= mix(vec3(1.0), vec3(1.0, 0.74, 0.6), smoothstep(0.56, 0.96, down));
	COLOR.rgb = mix(COLOR.rgb, paint, face);
}
