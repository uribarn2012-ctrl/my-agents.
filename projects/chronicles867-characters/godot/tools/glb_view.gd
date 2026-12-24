extends Node3D
# godot --path godot [--rendering-method gl_compatibility] tools/glb_view.tscn -- dir out.png : full model, battle parts put together the way the battle does it, and a walking pose
func _load(p):var d=GLTFDocument.new();var s=GLTFState.new();print("load ",d.append_from_file(p,s));return d.generate_scene(s)
func _ready():
	var a=OS.get_cmdline_user_args();get_window().size=Vector2i(1500,800)
	var e=WorldEnvironment.new();e.environment=Environment.new();e.environment.background_mode=Environment.BG_COLOR;e.environment.background_color=Color("6b7580");e.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR;e.environment.ambient_light_color=Color("aab4c0");e.environment.ambient_light_energy=.45;add_child(e)
	var l=DirectionalLight3D.new();l.rotation_degrees=Vector3(-42,-28,0);l.light_energy=.8;l.shadow_enabled=true;add_child(l);var c=Camera3D.new();c.fov=26;c.position=Vector3(0,1.15,5.3);c.look_at_from_position(c.position,Vector3(0,.95,0));add_child(c)
	var f=_load(a[0]+"/figure.glb");add_child(f);f.position.x=-1.5;f.rotation_degrees.y=18
	var b=_load(a[0]+"/battle.glb");var M={};for m in b.find_children("*","MeshInstance3D",true,false):M[m.name]=m.mesh
	for k in["Thigh0","Shin0"]:if not M.has(k):M[k]=ArrayMesh.new()
	for k in 2:
		var n=Node3D.new();add_child(n);n.position.x=0.0 if k==0 else 1.4;n.rotation_degrees.y=18 if k==0 else -50;_p(n,M.Torso0,Vector3.ZERO);_p(n,M.Head0,Vector3(0,1.48,0))
		for s in[1,-1]:
			var leg=_p(n,M.Thigh0,Vector3(s*.125,.88,0),s);var shin=_p(leg,M.Shin0,Vector3(0,-.4,.06));var arm=_p(n,M.Arm0,Vector3(s*.251,1.35,0),s)
			if k==1:leg.rotation.x=-.5*s;shin.rotation.x=.35;arm.rotation.x=.4*s
	for i in 20:await get_tree().process_frame
	await RenderingServer.frame_post_draw;get_viewport().get_texture().get_image().save_png(a[1]);get_tree().quit()
func _p(par,mesh,at,s=1):var m=MeshInstance3D.new();m.mesh=mesh;m.position=at;par.add_child(m);return m
