shader_type canvas_item;
render_mode unshaded;
// Every skin detail is painted here once, in UV space. The same image is used by the live view, the portrait and the exported model.
uniform sampler2D a0:filter_linear_mipmap;uniform sampler2D a1:filter_linear_mipmap;uniform sampler2D a2:filter_linear_mipmap;
uniform sampler2D b0:filter_linear_mipmap;uniform sampler2D b1:filter_linear_mipmap;uniform sampler2D b2:filter_linear_mipmap;
uniform vec3 ma0;uniform vec3 ma1;uniform vec3 ma2;uniform vec3 mb0;uniform vec3 mb1;uniform vec3 mb2;
uniform vec3 race=vec3(1,0,0);uniform float age=0.0;uniform vec3 tone:source_color=vec3(.8,.6,.5);
uniform sampler2D mask1:filter_linear_mipmap;   // R scalp  G beard  B lips  A cheeks+nose
uniform sampler2D mask2:filter_linear_mipmap;   // R under-eye G brow zone B face A forehead lines
uniform sampler2D noise:repeat_enable,filter_linear_mipmap;
uniform sampler2D marks:hint_default_black,filter_linear_mipmap;uniform sampler2D paint_map:hint_default_black,filter_linear_mipmap; // r scar, g paint, b second paint
uniform vec3 hair:source_color=vec3(.2,.12,.08);uniform float stubble=0.0;uniform float scalp_hair=1.0;
uniform float ruddy=.2;uniform float freckles=0.0;uniform float dirt=0.0;uniform float lip=.3;
uniform vec4 paint:source_color=vec4(.1,.2,.35,0);uniform float scar=0.0;uniform float tired=.2;
vec3 lin(vec3 c){return mix(c/12.92,pow((c+.055)/1.055,vec3(2.4)),step(.04045,c));}
vec3 srgb(vec3 c){c=max(c,vec3(0));return mix(c*12.92,1.055*pow(c,vec3(1./2.4))-.055,step(.0031308,c));}
vec3 stage(sampler2D x,sampler2D y,sampler2D z,vec3 mx,vec3 my,vec3 mz,vec2 uv){
	return race.x*lin(texture(x,uv).rgb)/mx+race.y*lin(texture(y,uv).rgb)/my+race.z*lin(texture(z,uv).rgb)/mz;}
void fragment(){
	vec2 uv=UV;vec4 m=texture(mask1,uv);vec4 n=texture(mask2,uv);
	vec3 d=mix(stage(a0,a1,a2,ma0,ma1,ma2,uv),stage(b0,b1,b2,mb0,mb1,mb2,uv),age);
	vec3 T=lin(tone); // 2D colours arrive as sRGB, the mixing below is linear
	float dark=1.0-smoothstep(.02,.25,dot(T,vec3(.33)));
	d=clamp(d,vec3(.05),vec3(3.));d=pow(d,vec3(mix(1.05,.72,dark)));
	vec4 n1=texture(noise,uv*6.);vec4 n2=texture(noise,uv*31.);vec4 n3=texture(noise,uv*70.);
	// clean scalp instead of the painted hair of the source textures
	d=mix(d,vec3(1.02,.99,.97)*(.94+.12*n1.r),m.r);
	vec3 c=T*d;
	c=mix(c,c*vec3(1.22,.80,.76),clamp(m.a*(ruddy*1.5)*(.6+.8*n1.g),0.,1.));
	c=mix(c,c*vec3(1.05,.72,.70),m.b*lip);
	c=mix(c,c*vec3(.70,.62,.66),n.r*tired);
	float fr=smoothstep(.62,.72,n2.b)*smoothstep(.35,.6,n1.b)*n.b;c=mix(c,c*vec3(.72,.52,.38),fr*freckles);
	// shaved hair and stubble: individual follicles
	float fol=smoothstep(.50,.72,n3.g);float shade=.55+.45*fol;
	c=mix(c,mix(c*.8,lin(hair),.55),m.g*stubble*shade*.75);
	c=mix(c,mix(c*.6,lin(hair),.85),m.r*scalp_hair*mix(shade*.9,.86+.1*fol,smoothstep(.3,1.,scalp_hair)));
	vec4 k=texture(marks,uv);
	c=mix(c,c*vec3(1.18,.82,.80)+vec3(.012,.004,.004),k.r*scar);
	k.g=texture(paint_map,uv).r;c=mix(c,lin(paint.rgb),k.g*paint.a*(.72+.35*n1.r)*(1.-.45*smoothstep(.55,.75,n2.r)));
	c=mix(c,c*vec3(.45,.38,.30),dirt*smoothstep(.42,.75,n1.a)*.8);
	COLOR=vec4(srgb(c),1.);
}
