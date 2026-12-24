shader_type canvas_item;
// Tablet-woven band. The motif is the trim of the chosen culture.
uniform sampler2D motif:repeat_enable,filter_linear_mipmap_anisotropic;uniform vec3 gold:source_color=vec3(.80,.62,.32);uniform vec3 cloth:source_color=vec3(.16,.23,.29);uniform vec3 accent:source_color=vec3(.52,.20,.16);uniform float ratio=20.;uniform bool upright=false;
void fragment(){vec2 u=upright?vec2(UV.y*ratio,UV.x):vec2(UV.x*ratio,UV.y);vec4 m=texture(motif,vec2(u.x*.25,u.y));vec2 e=vec2(.012,0.);float h=texture(motif,vec2(u.x*.25,u.y)+e).b-texture(motif,vec2(u.x*.25,u.y)-e).b;
	float w=.90+.10*sin(u.x*90.)*sin(u.y*70.);vec3 c=mix(cloth,accent,m.g*.8);c=mix(c,gold*(.86+.9*h),m.r);float ed=smoothstep(.0,.05,u.y)*smoothstep(1.,.95,u.y);c=mix(gold*.7,c,ed);COLOR=vec4(c*w,1.);}
