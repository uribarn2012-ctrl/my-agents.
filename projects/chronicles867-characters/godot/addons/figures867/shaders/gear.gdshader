shader_type spatial;
render_mode cull_disabled,diffuse_burley,specular_schlick_ggx;
#include "follow.gdshaderinc"
// Hats, helmets and jewels. Up to four materials per piece, picked by vertex colour.
uniform bool on_head=true;
uniform int mat[4];uniform vec3 tint[4]:source_color;uniform vec3 tint2[4]:source_color;
uniform sampler2D pattern:repeat_enable,filter_linear_mipmap_anisotropic;uniform float pattern_on=0.;uniform float pattern_size=.12;uniform float pattern_gold=0.;
uniform sampler2D trim:repeat_enable,filter_linear_mipmap_anisotropic;uniform float edge_w=0.;uniform vec3 edge_a:source_color=vec3(.3);uniform vec3 edge_b:source_color=vec3(.7);uniform float edge_gold=0.;
uniform sampler2D noise:repeat_enable,filter_linear_mipmap;uniform sampler2D mail:repeat_enable,filter_linear_mipmap_anisotropic;uniform sampler2D fur:repeat_enable,filter_linear_mipmap_anisotropic;
uniform float wear=.2;uniform float sheer=0.;
varying float slot;varying float edge;
void vertex(){slot=COLOR.r*8.;edge=COLOR.g;if(on_head){VERTEX=head_rot*(follow(VERTEX,CUSTOM0,CUSTOM1)-head_pivot)+head_pivot+head_move;NORMAL=head_rot*NORMAL;}}
void fragment(){
	int s=clamp(int(slot+.5),0,3);int k=mat[s];vec3 alb=tint[s];float h=0.,met=0.,ro=.85,rim=.3;vec2 uv=UV;float n1=texture(noise,uv*4.3).r,n2=texture(noise,uv*13.).g;float fd=max(fwidth(uv.x),fwidth(uv.y));float em=0.;
	if(k<3){
		vec4 m=texture(pattern,uv/pattern_size);float mo=m.r*pattern_on*float(s==0);alb=mix(alb,tint2[s],mo);float gold=mo*pattern_gold;
		if(edge_w>0.&&s==0&&edge*.03<edge_w&&edge<.999){vec4 t=texture(trim,vec2(uv.x+uv.y,edge*.03/edge_w)/vec2(4.*edge_w,1.));alb=mix(edge_a,edge_b,t.r);gold=max(gold,t.r*edge_gold);h+=.0004;}
		if(k==0){vec2 w=uv/.0026;float a=sin((w.x+w.y)*6.283)*.5+.5;float q=clamp(1.4-fd/.0013*1.4,0.,1.);h+=a*q*.00016+n2*.0004;alb*=.84+(n1-.5)*.25+a*q*.16;ro=.95;}
		else if(k==1){float sl=texture(noise,uv*vec2(2.,40.)).g*.5+texture(noise,uv*vec2(40.,2.)).g*.5;vec2 w=uv/.0019*3.1416;float a=abs(sin(w.x))*abs(sin(w.y));float q=clamp(1.4-fd/.0010*1.4,0.,1.);h+=sl*.0003+a*q*.00012;alb*=.92+(sl-.5)*.3;rim=.15;}
		else{float a=texture(noise,uv*vec2(60.,3.)).r;alb*=.95+(a-.5)*.12;ro=.48;rim=.5;}
		if(gold>0.){alb=mix(alb,vec3(.86,.60,.24),gold*.85);met=gold*.78;ro=mix(ro,.4,gold);}
	}else if(k==3){float q=texture(noise,uv*9.).b;h=q*.0006;alb*=.65+.5*q;ro=.6;rim=.05;}
	else if(k==4){vec4 r=texture(mail,uv/.066);h=r.b*.003;float c=smoothstep(.05,.55,r.b);alb=mix(vec3(.018,.015,.013),alb*(.75+.5*n1),c);met=c*.92;ro=.42+.2*n2;rim=0.;}
	else if(k==8){vec4 r=texture(fur,uv/.10);h=r.b*.006;alb*=.35+1.05*r.b;ro=.95;rim=.6;}
	else if(k==10){h=(n1*.0007+n2*.00012);float d=smoothstep(.45,.8,texture(noise,uv*2.1).b)*wear;alb=mix(alb*(.82+.3*n2),alb*.28,d);met=.95;ro=.27+.22*n2+d*.3;rim=0.;}
	else if(k==11){ro=.07;alb*=.8;em=.10;rim=.6;SPECULAR=.9;}
	else if(k==12){ro=.22;rim=.6;SPECULAR=.7;alb*=mix(vec3(1.),vec3(1.05,.96,1.),n1);}
	else if(k==14){vec2 w=uv/.0022*3.1416;h=abs(sin(w.x))*abs(sin(w.y))*.0001;ro=.42;rim=.3;alb*=.9+.2*n1;}
	if(!FRONT_FACING&&k<9)alb*=.45;
	ALBEDO=clamp(alb,0.,1.);METALLIC=met;ROUGHNESS=ro;RIM=rim;RIM_TINT=.7;EMISSION=alb*em;
	vec3 N=NORMAL;vec3 dpx=dFdx(VERTEX),dpy=dFdy(VERTEX);float hx=dFdx(h),hy=dFdy(h);vec3 r1=cross(dpy,N),r2=cross(N,dpx);float det=dot(dpx,r1);float lim=length(dpx)*1.;NORMAL=normalize(abs(det)*N-sign(det)*(clamp(hx,-lim,lim)*r1+clamp(hy,-lim,lim)*r2));
}
