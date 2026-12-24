extends Node3D
# dev harness: godot --path godot tools/shot.tscn -- out.png W H json
var Fig=load("res://addons/figures867/figure.gd")
func _ready():
	var a=OS.get_cmdline_user_args();var jobs=JSON.parse_string(FileAccess.get_file_as_string(a[1]));var W=int(jobs.w);var H=int(jobs.h);var cols=int(jobs.cols)
	var sheet=Image.create(W*cols,H*int(ceil(jobs.items.size()/float(cols))),false,Image.FORMAT_RGBA8);sheet.fill(Color("241c17"))
	var studio=load("res://addons/figures867/studio.gd").new();add_child(studio);studio.set_size(Vector2i(W,H))
	var f=Fig.new();studio.stage(f)
	for i in jobs.items.size():
		var it=jobs.items[i]
		if it.has("person"):var P=load("res://addons/figures867/people.gd");f.apply(P.look(int(it.person)) if it.person is float else P.card(it.person.get_slice("@",0),{"culture":int(it.person.get_slice("@",1))}).look)
		elif it.has("random"):f.apply(load("res://addons/figures867/looks.gd").random(int(it.random[0]),it.random[1],it.get("opt",{})))
		elif it.has("look"):f.apply(it.look)
		else:f.set_sex(it.sex);f.set_weights(it.w);f.paint_skin(it.get("skin",{}).merged({"tone":Fig.tone(it.get("tone",.2))},false))
		if it.has("hair"):f.set_hair(it.hair[0],it.hair[1],it.hair[2]);f.hair_color(Color(it.hair[3]),it.hair[4])
		if it.has("wear"):f.wear(it.wear)
		if it.has("gear"):f.gear(it.gear)
		studio.frame(it.get("view","face"),it.get("yaw",0.0))
		for k in 5:await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var im=studio.get_image();im.convert(Image.FORMAT_RGBA8);sheet.blend_rect(im,Rect2i(0,0,W,H),Vector2i(i%cols*W,i/cols*H))
	sheet.save_png(a[0]);get_tree().quit()
