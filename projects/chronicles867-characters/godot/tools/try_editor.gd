extends RefCounted
# Uses the real tool the way a person does, with mouse and keyboard events. main.tscn -- try outdir
var m;var bad=0
func ok(name,v):print("TRY ","ok   " if v else "FAIL ",name);bad+=0 if v else 1
func wait(s):await m.get_tree().create_timer(s).timeout
func at(p,down,move=false,rel=Vector2.ZERO):
	var e;var q=m.get_viewport().get_final_transform()*p
	if move:e=InputEventMouseMotion.new();e.relative=rel*m.get_viewport().get_final_transform().get_scale();e.button_mask=1 if down else 0
	else:e=InputEventMouseButton.new();e.button_index=MOUSE_BUTTON_LEFT;e.pressed=down;e.button_mask=1 if down else 0
	e.position=q;e.global_position=q;m.get_viewport().push_input(e)
func click(p):at(p,false,true);at(p,true);await wait(.08);at(p,false);await wait(.25)
func press(b):await click(b.get_global_rect().get_center())
func find(t,root=null):
	for b in (root if root else m).find_children("*","Button",true,false):if b.is_visible_in_tree() and (b.text==t or b.tooltip_text==t or b.accessibility_name==t):return b
	return null
func drag(a,b):
	at(a,false,true);at(a,true);await wait(.05);var n=12
	for i in n:at(a.lerp(b,(i+1)/float(n)),true,true,(b-a)/n);await m.get_tree().process_frame
	at(b,false);await wait(.3)
func pic(p):await RenderingServer.frame_post_draw;m.get_viewport().get_texture().get_image().save_png(p)
func run(main,dir):
	m=main;await wait(1.0);var Ch=load("res://addons/figures867/character.gd");m.ch=Ch.create(7,"try-one",{"sex":"f"});m.refresh();m.open_tab("id");await wait(1.5)
	for t in["פנים","שיער","גוף ועור","לבוש","סיפור","זהות"]:var b=find(t);await press(b);ok("tab "+t,b.button_pressed)
	m.open_tab("face");await wait(2.)
	var sc=m.sculpt;var f0=m.ch.look.face.duplicate();var hit=null
	for p in sc._points():if sc.H[p[0]][0]=="גבה":hit=p[2]
	var o=sc.get_global_rect().position;await drag(o+hit,o+hit+Vector2(18,-26));ok("dragging the brow changes the face",m.ch.look.face!=f0)
	await pic(dir+"/try_drag.png");var y0=m.goal;await drag(o+Vector2(60,120),o+Vector2(190,120));ok("dragging beside the face turns the person",absf(m.goal-y0)>20)
	m._unhandled_key_input(_key(KEY_Z));await wait(.4);ok("undo brings the face back",m.ch.look.face==f0)
	m._unhandled_key_input(_key(KEY_Y));await wait(.3);ok("redo",m.ch.look.face!=f0)
	var id0=m.ch.id;await press(find("דמות חדשה לגמרי"));await wait(.8);ok("random gives a new person",m.ch.id!=id0)
	var n0=Ch.load_all().size();var id=m.ch.id;var look=m.ch.look.duplicate(true);await press(find("שמירה"));await wait(1.5);ok("save",Ch.load_all().size()==n0+1 and FileAccess.file_exists(Ch.DIR+id+".png"))
	await press(find("דמות חדשה לגמרי"));await press(find("הדמויות שלי"));await wait(.8);await pic(dir+"/try_gallery.png")
	for d in Ch.load_all():if d.id==id:await press(find(d.name,m.overlay))
	await wait(.6);ok("loading gives the same person",m.ch.id==id and JSON.stringify(m.ch.look)==JSON.stringify(Ch.normalize({"look":look,"id":id}).look) or m.ch.look.hash()==look.hash() or same(m.ch.look,look))
	m.send_dialog();await wait(.5);var b=find("יצירת התיקייה");await press(b);await wait(6.);await pic(dir+"/try_send.png")
	var ex="user://export/%s/"%id;var all=true;for q in["character.json","portrait_512.png","portrait_clear_1024.png","full_clear.png","figure.glb","battle.glb"]:all=all and FileAccess.file_exists(ex+q)
	ok("export folder is complete",all);m._unhandled_key_input(_key(KEY_ESCAPE));await wait(.2);ok("Esc closes the window",m.overlay==null)
	Ch.remove(id);ok("remove",Ch.load_all().size()==n0)
	if all:for q in DirAccess.get_files_at(ex):DirAccess.remove_absolute(ex+q)
	if all:DirAccess.remove_absolute(ex)
	print("TRY done, failures: ",bad);m.get_tree().quit()
func same(a,b):
	if a is Dictionary:
		for k in a:if not b.has(k) or not same(a[k],b[k]):print("differs ",k," ",a[k]," ",b.get(k));return false
		return true
	if a is Array:
		for i in a.size():if not same(a[i],b[i]):return false
		return true
	return is_equal_approx(a,b) if a is float or a is int else a==b
func _key(k):var e=InputEventKey.new();e.keycode=k;e.pressed=true;e.ctrl_pressed=k!=KEY_ESCAPE;return e
