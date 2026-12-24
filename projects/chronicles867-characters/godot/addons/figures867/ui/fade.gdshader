shader_type canvas_item;
// lets the person melt into the page at the edge of the picture instead of being cut
uniform float bottom=.10;uniform float sides=.05;
void fragment(){vec4 c=texture(TEXTURE,UV);if(c.a>.001)c.rgb/=mix(1.,c.a,0.);float s=smoothstep(0.,sides,UV.x)*smoothstep(1.,1.-sides,UV.x);c.a*=s*smoothstep(1.,1.-bottom,UV.y);COLOR=c;}
