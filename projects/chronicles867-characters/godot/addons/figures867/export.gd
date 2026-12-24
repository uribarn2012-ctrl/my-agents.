extends RefCounted
## Writes everything another program needs for one person, into user://export/<id>/
const Ch=preload("res://addons/figures867/character.gd");const Bake=preload("res://addons/figures867/bake.gd");const Fig=preload("res://addons/figures867/figure.gd");const Studio=preload("res://addons/figures867/studio.gd")
const GAME_DATA="Chronicles 867"
## the ground of the portrait files, same night blue as the page (the game shows square pictures)
static var _ground={}
static func on_ground(im,c=Color("14232c")):
	var W=im.get_width();var H=im.get_height();var k=[W,H,c]
	if not _ground.has(k):
		var g=Image.create(64,64,false,Image.FORMAT_RGBAF)
		for y in 64:for x in 64:g.set_pixel(x,y,c.lightened(.07).lerp(c.darkened(.5),smoothstep(.0,.8,Vector2(x/64.-.46,y/64.-.42).length())))
		g.resize(W,H,Image.INTERPOLATE_CUBIC);g.convert(Image.FORMAT_RGBA8);_ground[k]=g
	var o=_ground[k].duplicate();im.convert(Image.FORMAT_RGBA8);o.blend_rect(im,Rect2i(0,0,W,H),Vector2i.ZERO);o.convert(Image.FORMAT_RGB8);return o
static func shoot(host,st,size,view,yaw):
	st.set_size(size);st.frame(view,yaw);for i in 5:await host.get_tree().process_frame
	await RenderingServer.frame_post_draw;return st.get_image()
static func run(ch,host,dir="",light=false):
	if dir=="":dir="user://export/%s/"%ch.id
	if DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(dir))!=OK:return ""
	var st=Studio.new();host.add_child(st);var f=Fig.new();st.stage(f);f.apply(ch.look);var ok=true
	var a=await shoot(host,st,Vector2i(512,512),"portrait",-14.0);ok=on_ground(a).save_png(dir+"portrait_512.png")==OK and ok
	if not light:
		a=await shoot(host,st,Vector2i(1024,1024),"portrait",-14.0);ok=a.save_png(dir+"portrait_clear_1024.png")==OK and ok
		a=await shoot(host,st,Vector2i(1000,1600),"full",-16.0);ok=a.save_png(dir+"full_clear.png")==OK and ok
	var fj=FileAccess.open(dir+"character.json",FileAccess.WRITE);if fj:fj.store_string(JSON.stringify(ch,"\t"));fj.close()
	else:ok=false
	var b=Bake.new(f);var r
	if not light:r=b.full();ok=Bake.write(r,dir+"figure.glb") and ok;r.free()
	r=b.battle();ok=Bake.write(r,dir+"battle.glb") and ok;r.free();st.queue_free()
	return dir if ok else ""
## Hands the person to the next new campaign, with the face, the look and the battle model. Only runs when the player presses the button.
static func to_game(ch,host,d=""):
	if d=="":d=OS.get_user_data_dir().get_base_dir().path_join(GAME_DATA)
	if not DirAccess.dir_exists_absolute(d):return false
	if await run(ch,host,d.path_join("characters/%s/"%ch.id),true)=="":return false
	var f=FileAccess.open(d.path_join("incoming_character.json"),FileAccess.WRITE);if f==null:return false
	f.store_string(JSON.stringify(ch,"\t"));f.close();return true # closed first: the game reads it at once
