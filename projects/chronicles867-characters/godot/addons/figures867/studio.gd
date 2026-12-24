extends SubViewport
## Lighting and camera shared by every view of a person, so the face always looks the same.
var cam:Camera3D;var fig;var lights=[]
# The game's simple renderer adds every shadow light as one more bright layer, which turns hair white. There the lights cast no shadow.
var simple=RenderingServer.get_current_rendering_method()=="gl_compatibility"
func _init():
	own_world_3d=true;transparent_bg=true;msaa_3d=Viewport.MSAA_4X;render_target_update_mode=SubViewport.UPDATE_ALWAYS;positional_shadow_atlas_size=4096
	cam=Camera3D.new();cam.fov=22;add_child(cam)
	var we=WorldEnvironment.new();var e=Environment.new();e.background_mode=Environment.BG_CLEAR_COLOR
	var sky=Sky.new();var sm=ProceduralSkyMaterial.new();sm.sky_top_color=Color("8b7a68");sm.sky_horizon_color=Color("5d5148");sm.ground_bottom_color=Color("1b1512");sm.ground_horizon_color=Color("3a2f29");sky.sky_material=sm
	e.sky=sky;e.ambient_light_source=Environment.AMBIENT_SOURCE_SKY;e.ambient_light_energy=.55;e.reflected_light_source=Environment.REFLECTION_SOURCE_SKY
	e.tonemap_mode=Environment.TONE_MAPPER_FILMIC;e.tonemap_white=3.0;e.ssao_enabled=not simple;e.ssao_radius=.05;e.ssao_intensity=2.2;e.ssao_power=1.4
	we.environment=e;add_child(we)
	_spot(Vector3(-1.35,2.75,2.05),Color("ffe6cc"),1.75,.16,true)
	_spot(Vector3(1.9,1.7,1.9),Color("c4cbd2"),.40,.3,false)
	lights[0].light_specular=.55;lights[1].light_specular=.08 # one soft catch light in each eye
	_spot(Vector3(1.5,2.6,-1.6),Color("ffd3a6"),1.5,.12,true)
	_spot(Vector3(-1.7,2.2,-1.5),Color("b4c2d6"),.7,.12,false)
	if simple:
		lights[0].light_energy=1.2;lights[1].light_energy=.3;lights[2].light_energy=.65;lights[3].light_energy=.35
		for l in lights:l.shadow_enabled=false
func _spot(p,c,e,s,sh):
	var l=SpotLight3D.new();l.position=p;l.light_color=c;l.light_energy=e;l.light_size=s;l.shadow_enabled=sh;l.spot_range=9;l.spot_angle=38;l.spot_attenuation=.6;l.shadow_bias=.02;l.shadow_normal_bias=.6;l.shadow_blur=1.4;add_child(l);l.look_at_from_position(p,Vector3(0,1.45,0));lights.append(l)
func set_size(s):size=s
func get_image():return get_texture().get_image()
func stage(f):fig=f;add_child(f)
func frame(view,yaw=0.0):
	var head=fig.joint(fig.rig.bones.find("head"))*fig.scale.y;var top=head.y+.19;var c;var h
	match view:
		"face":c=head+Vector3(0,.052,0);h=.36
		"portrait":c=head+Vector3(0,-.02,0);h=.52
		"bust":c=head+Vector3(0,-.16,0);h=.85
		"legs":c=Vector3(0,.5,0);h=1.1
		_:c=Vector3(0,top*.5,0);h=top*1.12
	c.x=0;var d=h*.5/tan(deg_to_rad(cam.fov*.5));fig.rotation.y=deg_to_rad(yaw);cam.position=c+Vector3(0,h*.02,d);cam.look_at(c)
