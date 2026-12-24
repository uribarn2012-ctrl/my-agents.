shader_type canvas_item;
// Page ground: dyed night-blue vellum with a soft pool of candle light. Shared by the person and the text about them.
uniform sampler2D noise:repeat_enable,filter_linear_mipmap;uniform vec2 light=vec2(.42,.42);uniform float aspect=1.78;
void fragment(){vec2 p=UV;float n=texture(noise,p*vec2(aspect,1.)*1.3).r*.6+texture(noise,p*vec2(aspect,1.)*5.).r*.4-.5;float d=length((p-light)*vec2(aspect,1.12));
	vec3 c=mix(vec3(.098,.140,.172),vec3(.036,.062,.084),smoothstep(.0,.95,d));c*=1.+n*.16;COLOR=vec4(c+(fract(sin(dot(FRAGCOORD.xy,vec2(12.98,78.2)))*43758.5)-.5)/255.,1.);}
