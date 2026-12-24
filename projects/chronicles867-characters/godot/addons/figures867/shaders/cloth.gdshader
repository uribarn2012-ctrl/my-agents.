shader_type spatial;
render_mode cull_disabled,diffuse_burley,specular_schlick_ggx;
// Everything woven, tanned or forged that a person wears. Patterns are laid in metres, so they keep their size on every body.
uniform int kind=0;            // 0 wool 1 linen 2 silk 3 leather 4 mail 5 lamellar 6 scale 7 quilted 8 fur 9 belt
uniform vec3 color_a:source_color=vec3(.4,.15,.1);uniform vec3 color_b:source_color=vec3(.7,.55,.3);uniform vec3 color_c:source_color=vec3(.2,.25,.4);
uniform sampler2D pattern:repeat_enable,filter_linear_mipmap_anisotropic;uniform float pattern_on=0.;uniform float pattern_size=.24;uniform float pattern_gold=0.;
uniform vec3 trim_a:source_color=vec3(.2,.1,.08);uniform vec3 trim_b:source_color=vec3(.8,.6,.25);uniform vec3 trim_c:source_color=vec3(.7,.2,.1);uniform float trim_gold=0.;
uniform sampler2D trim:repeat_enable,filter_linear_mipmap_anisotropic;
uniform float hem_w=0.;uniform float neck_w=0.;uniform float cuff_w=0.;uniform float arm_w=0.;uniform float arm_at=.2;uniform float clavi=0.;uniform float yoke=0.;
uniform sampler2D relief:repeat_enable,filter_linear_mipmap_anisotropic;
uniform sampler2D noise:repeat_enable,filter_linear_mipmap;
uniform int neck_type=0;       // 0 round 1 slit 2 crossed 3 open front 4 round collar closed at the side 5 V
uniform float collar=.02;uniform vec3 notch=vec3(0,1.42,.08);uniform float belly=1.02;uniform float ridge=0.;uniform vec3 under:source_color=vec3(.85,.82,.75);uniform float layers=0.;uniform vec3 under2:source_color=vec3(.5,.1,.1);
uniform float wear=.15;uniform float metal_tone=.5;uniform vec3 lace:source_color=vec3(.35,.08,.06);
uniform vec2 span=vec2(9.);uniform vec4 over=vec4(0);     // hides what lies under armour: hem height, sleeve length, collar, on
uniform float belt_h=.032;
uniform float skirt_on=0.;uniform vec3 skirt:source_color=vec3(.6,.2,.2);uniform float skirt_y=1.;
uniform float straps=0.;uniform vec3 strap_c:source_color=vec3(.2,.3,.4);uniform float wraps=0.;uniform vec3 wrap_c:source_color=vec3(.6,.55,.42);
varying vec4 ca;varying vec4 cb;
uniform float puff=0.; // pushes belts and sashes out over the folds below
void vertex(){VERTEX+=NORMAL*puff;ca=CUSTOM0;cb=CUSTOM1;}
float seg_line(vec2 p,vec2 a,vec2 b){vec2 d=normalize(b-a);return dot(p-a,vec2(d.y,-d.x));}
vec4 look(sampler2D t,vec2 uv){return texture(t,uv);}
void fragment(){
	vec3 p=ca.xyz;float part=cb.w,sa=cb.z;bool trunk=part<.5;
	if(trunk&&p.y>span.x+.02&&p.y<span.y-.012)discard;
	if(over.w>.5){if(trunk&&p.y>over.x+.025&&cb.x>over.z-.002&&(over.y>.01||p.y<notch.y-.085))discard;if(!trunk&&over.y>.01&&sa<over.y-.016)discard;}
	vec2 uv=UV;float front=step(ridge,p.z);
	if(kind<=7){float sx=length(dFdx(p))+length(dFdy(p)),su=length(dFdx(UV))+length(dFdy(UV));if(su>sx*1.9||su<sx*.45)uv=vec2(p.x*.7+p.z*.7,p.y+p.z*.3);} // the few triangles that bridge two pieces of the pattern
	// ---- neck and front opening: e>0 is cloth, along runs beside the edge
	float e=cb.x-collar;float along=atan(p.x,p.z-ridge)*.09;float seam=9.;float sidev=1.;
	if(front>.5&&trunk&&kind!=9){
		vec2 q=p.xy-notch.xy;
		if(neck_type==1){float s=max(abs(q.x)-.0035,-.105-q.y);if(s<e){e=s;along=q.y;}}
		else if(neck_type==5){float s=(-.10+abs(q.x)*1.7-q.y)/1.97;if(s<e){e=s;along=q.y*1.15;}}
		else if(neck_type==2){
			vec2 c1=vec2(.066,.045),c2=vec2(-.15,belly-notch.y+.02);float o=-seg_line(q,c1,c2);float i=-seg_line(q*vec2(-1,1),c1,c2);
			// o>0 : below the outer edge
			float hole=max(-o,-i);float s=o>i?o:i;s=(o>0.)?o:((i>0.)?i:max(o,i));
			if(o>0.){seam=o;}
			float ee=(o>0.)?o:i;if(ee<e+.03){e=min(ee,9.);along=q.y*1.2;}
			if(o<=0.&&i>0.){e=i;}
		}else if(neck_type==3){float s=abs(q.x)-.004;seam=s;sidev=sign(q.x);if(s<e){e=s;along=q.y;}}
		else if(neck_type==4){float s=abs(q.x+.085);if(q.y<.03&&s<.05){seam=s;}}
	}
	float lay=0.;
	if(e<0.){if(layers>.5&&e>-.011*layers)lay=floor(-e/.011)+1.;else if(neck_type==3&&e>-.006)e=0.;else discard;}
	// ---- colour
	float n1=texture(noise,uv*3.1).r,n2=texture(noise,uv*11.).g;vec3 alb=color_a;float gold=0.;float h=0.;float rough=.88;float met=0.;float rim=.35;
	vec4 m=texture(pattern,uv/pattern_size);float mo=m.r*pattern_on;alb=mix(alb,color_b,mo);alb=mix(alb,color_c,m.g*pattern_on*(1.-m.r));gold=max(gold,mo*pattern_gold);h+=mo*.00025;
	if(skirt_on>.5&&trunk&&p.y<skirt_y)alb=mix(skirt,mix(skirt,color_b,.6),mo);
	if(straps>.5&&trunk&&abs(abs(p.x)-.088)<.012&&p.y>belly+.12){alb=strap_c;h+=.0012;}
	if(wraps>.5&&p.y<.47){float w=fract((p.y+uv.x*.16)/.042);alb=wrap_c*(.78+.3*w);h+=w*.0022;}
	// trims
	float tw=0.;vec2 tu=vec2(0);
	if(kind!=9&&kind!=4){
		if(hem_w>0.&&ca.w<hem_w&&ca.w>-.02){tw=1.;tu=vec2(uv.x,ca.w/hem_w)/vec2(4.*hem_w,1.);}
		if(cuff_w>0.&&cb.y<cuff_w){tw=1.;tu=vec2(uv.x,cb.y/cuff_w)/vec2(4.*cuff_w,1.);}
		if(arm_w>0.&&!trunk&&abs(sa-arm_at)<arm_w*.5){tw=1.;tu=vec2(uv.x,(sa-arm_at)/arm_w+.5)/vec2(4.*arm_w,1.);}
		if(clavi>0.&&trunk&&abs(abs(p.x)-.075)<clavi*.5&&p.y>belly-.4){tw=1.;tu=vec2(uv.y,(abs(p.x)-.075)/clavi+.5)/vec2(4.*clavi,1.);}
		if(yoke>0.&&trunk&&cb.x<yoke){tw=1.;tu=vec2(atan(p.x,p.z-ridge)*.16,(cb.x-collar)/yoke)/vec2(4.*yoke*.5,1.);}
		if(neck_w>0.&&trunk&&e<neck_w&&lay<.5){tw=1.;tu=vec2(along,e/neck_w)/vec2(4.*neck_w,1.);}
	}
	if(tw>.5){vec4 t=texture(trim,tu);alb=mix(trim_a,trim_b,t.r);alb=mix(alb,trim_c,t.g*(1.-t.r));gold=trim_gold*max(t.r,0.);h+=.0004+t.b*.0004;}
	if(lay>.5){alb=mod(lay,2.)>.5?under:under2;gold=0.;h-=lay*.0008;}
	// ---- weave / armour relief (metres)
	vec2 fw=fwidth(uv);float fd=max(fw.x,fw.y);
	if(kind==0){vec2 w=uv/.0026;float a=sin((w.x+w.y)*6.283)*.5+.5;float k=clamp(1.4-fd/.0013*1.4,0.,1.);h+=(a*k*.00016)+n2*.0002;alb*=.86+.14*mix(.5,a,k)+(n1-.5)*.22+(n2-.5)*.16;rough=.95;}
	else if(kind==1){vec2 w=uv/.0019*3.1416;float a=abs(sin(w.x))*abs(sin(w.y));float sl=texture(noise,uv*vec2(2.,40.)).g*.5+texture(noise,uv*vec2(40.,2.)).g*.5;float k=clamp(1.4-fd/.0010*1.4,0.,1.);h+=a*k*.00012+sl*.0002;alb*=.9+(sl-.5)*.3+(n1-.5)*.1;rough=.86;rim=.15;}
	else if(kind==2){float a=texture(noise,uv*vec2(60.,3.)).r;h+=a*.00005;alb*=.95+(a-.5)*.12;rough=mix(.56,.66,mo);rim=.45;}
	else if(kind==3){vec4 r=texture(relief,uv/.22);h+=r.b*.0011;alb*=.55+.6*r.b+(n1-.5)*.3;rough=.58-.12*r.b;rim=.05;}
	else if(kind==8){vec4 r=texture(relief,uv/.10);h+=r.b*.004;alb*=.35+1.0*r.b;rough=.95;rim=.5;}
	else if(kind==7){vec4 r=texture(relief,uv/.30);h+=r.b*.0075;alb*=(.62+.42*r.b)*(.9+(n2-.5)*.25);rough=.93;}
	else if(kind==4){vec4 r=texture(relief,uv/.066);h=r.b*.0030;float c=smoothstep(.05,.55,r.b);vec3 st=mix(vec3(.17,.155,.14),vec3(.46,.45,.43),metal_tone);st*=.75+.5*n1;st=mix(st,vec3(.22,.11,.05),wear*smoothstep(.45,.8,texture(noise,uv*1.7).b)*.8);alb=mix(vec3(.018,.015,.013),st,c);met=c*.92;rough=.40+.22*n2;rim=0.;}
	else if(kind==5||kind==6){vec4 r=texture(relief,uv/(kind==5?.21:.24));h=r.b*.0042;float c=smoothstep(.12,.5,r.b);float id=n1;alb=color_a*(.7+.55*id);alb=mix(alb,vec3(.20,.10,.05),wear*smoothstep(.5,.8,texture(noise,uv*2.3).b)*.6);alb=mix(lace,alb,c);met=metal_tone*c;rough=mix(.5,.34,metal_tone)+.18*n2;rim=0.;
		if(tw>.5){vec4 t=texture(trim,tu);alb=mix(trim_a,trim_b,t.r);gold=trim_gold*t.r;met=0.;rough=.85;h=.004;}}
	if(kind==9){
		// strap with cast fittings; the buckle sits at the front (uv.x=0)
		vec4 r=texture(relief,uv/.16);h=r.b*.0008;alb=color_a*(.6+.6*r.b);rough=.52;rim=.03;float v=uv.y/belt_h-.5;float st=smoothstep(.02,.0,abs(abs(v)-.40)-.012);alb*=1.-.35*st;h-=st*.0004;
		if(pattern_on>.0){float g=mod(uv.x+.0225,.045)-.0225;vec2 c=vec2(g/.013,v/.34);float d=max(abs(c.x)*.9+.25*c.y*c.y,abs(c.y));float ed=1.-smoothstep(.86,1.,d);if(abs(uv.x)>.05&&pattern_on>.5){float w=texture(trim,vec2(uv.x/.09,.5+v*.7)).r;alb=mix(alb,color_b*(.75+.5*w),ed);met=ed*.95;rough=mix(rough,.36,ed);h=mix(h,.0022+w*.0011-d*.0004,ed);}
			vec2 b=vec2(uv.x/.030,v/.66);float o=max(abs(b.x),abs(b.y));float ring=smoothstep(1.,.93,o)*smoothstep(.55,.64,o);float tongue=smoothstep(.14,.08,abs(b.y))*step(-.9,b.x)*step(b.x,.75);float bk=max(ring,tongue);alb=mix(alb,color_b,bk);met=max(met,bk*.95);rough=mix(rough,.32,bk);h+=bk*.0024;}
	}else if(seam<9.&&trunk&&lay<.5){float s=1.-smoothstep(.0,.0035,seam);alb*=1.-.55*s;h-=s*.0012;
		if(neck_type==3||neck_type==4){float k=mod(p.y,.062)-.031;float x=neck_type==3?abs(p.x-notch.x):abs(p.x-notch.x+.085);if(p.y>belly+.02&&p.y<notch.y+.005){float bt=1.-smoothstep(.0045,.0055,length(vec2(x-.002,k)));alb=mix(alb,trim_b,bt);h+=bt*.002;gold=max(gold,bt*trim_gold);}}}
	if(gold>0.){float th=.72+.28*sin(uv.y*6.283/.0011)*clamp(1.4-fd/.0006*1.4,0.,1.);vec3 g=mix(alb,vec3(.86,.60,.24)*th,gold*.85);alb=g;met=max(met,gold*.78);rough=mix(rough,.40,gold);rim*=1.-gold;}
	// use: dust and fading, stronger at the hem and cuffs
	if(kind<4||kind==7){float d=wear*(.35+.65*exp(-max(ca.w,0.)*9.)+.5*exp(-max(cb.y,0.)*25.))*smoothstep(.35,.75,n1*.6+n2*.4);alb=mix(alb,vec3(dot(alb,vec3(.33)))*.8+vec3(.07,.05,.03),clamp(d,0.,.7));}
	if(!FRONT_FACING){alb*=.42;met*=.3;}
	ALBEDO=clamp(alb,0.,1.);METALLIC=met;ROUGHNESS=clamp(rough,.05,1.);SPECULAR=kind==2?.36:.22;RIM=rim*(1.-met);RIM_TINT=.75;
	// relief without tangents
	vec3 N=NORMAL;vec3 dpx=dFdx(VERTEX),dpy=dFdy(VERTEX);float hx=dFdx(h),hy=dFdy(h);vec3 r1=cross(dpy,N),r2=cross(N,dpx);float det=dot(dpx,r1);
	float lim=length(dpx)*1.3;hx=clamp(hx,-lim,lim);hy=clamp(hy,-lim,lim);
	NORMAL=normalize(abs(det)*N-sign(det)*(hx*r1+hy*r2));
}
