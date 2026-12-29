shader_type canvas_item;
// The far city: its lit windows (warm, bright pixels) brighten and dim on their own, each little
// patch of the picture at its own pace, so the lights twinkle. Dark and cool parts stay as painted.

// How many patches across and down the picture is cut into (each one twinkles together).
uniform vec2 cells = vec2(320.0, 180.0);
// How much a lit window brightens at its peak (0.35 = 35 % brighter).
uniform float strength = 0.35;
uniform float speed = 1.3;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

void fragment() {
	// COLOR already holds the picture times the node's colour (Godot 4).
	vec4 c = COLOR;
	// Warm and bright: a lit window, not the violet haze or the sky.
	float warm = smoothstep(0.55, 0.85, c.r) * smoothstep(0.05, 0.25, c.r - c.b);
	vec2 cell = floor(UV * cells);
	float seed = hash(cell);
	// Most patches glow steadily; about one in four pulses now and then.
	float pulse = max(sin(TIME * speed * (0.6 + seed) + seed * 40.0), 0.0);
	pulse *= step(0.75, hash(cell + 7.0));
	// Sunset haze catches the high ridge. Keep the nearer roofs dark round the windows.
	float high = 1.0 - smoothstep(0.0, 0.34, UV.y);
	float sunset = high * (1.0 - smoothstep(0.0, 0.52, abs(UV.x - 0.73)));
	c.rgb += (vec3(0.075, 0.068, 0.155) * (0.45 + high) + vec3(0.24, 0.10, 0.055) * sunset) * (1.0 - c.rgb);
	c.rgb += vec3(1.0, 0.68, 0.26) * warm * pulse * strength;
	COLOR = c;
}
