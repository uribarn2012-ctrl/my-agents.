extends Control
## Pull the face with the mouse. Each handle moves one or two face values; drag anywhere else to turn the person.
const U=preload("res://addons/figures867/ui/ui.gd");const C=preload("res://addons/figures867/catalog.gd")
## name, position from the point between the eyes (metres, x outwards), horizontal value, vertical value (minus = reversed)
const H=[["מצח",.0,.052,.0,"","forehead_h"],["רקה",.056,.030,-.035,"temple",""],["גבה",.028,.021,.004,"brow_a","brow_y"],["עין",.030,.0,.0,"eye_x","eye_s"],["זווית העין",.046,.002,-.012,"","eye_out"],["גשר האף",.0,-.012,.022,"nose_bridge","nose_hump"],["קצה האף",.0,-.040,.042,"nose_z","-nose_h"],["נחיר",.017,-.045,.022,"nose_w","nose_tip"],["עצם הלחי",.052,-.026,-.012,"cheekbone",""],["לחי",.047,-.058,-.012,"cheek","face_fat"],["שפה עליונה",.0,-.060,.030,"mouth_w","lip_up"],["שפה תחתונה",.0,-.078,.026,"mouth_w","-lip_low"],["זווית הפה",.024,-.069,.014,"mouth_w","mouth_a"],["סנטר",.0,-.108,.018,"chin_w","-chin_h"],["לסת",.052,-.092,-.030,"jaw","-jaw_drop"],["אוזן",.077,-.020,-.085,"ear_w","ear_s"],["צוואר",.055,-.140,-.070,"neck_w",""]]
const EYE={"m":[1.6408,0.1304],"f":[1.5035,0.1115]}
var owner_ui;var active=false;var hot=-1;var side=1.0;var drag=0;var start
func _ready():mouse_filter=MOUSE_FILTER_STOP;mouse_exited.connect(func():if drag==0:hot=-1;queue_redraw());tooltip_text=""
func _points():
	var st=owner_ui.studio;var f=owner_ui.fig;var out=[]
	if f.rig==null:return out
	var h=f.joint(f.rig.bones.find("head"));var lm=Vector3(0,EYE[f.sex][0],EYE[f.sex][1])+h-f.rig.joints[f.rig.bones.find("head")];var rot=Basis(Vector3.UP,f.rotation.y);var scl=size/Vector2(st.size)
	for i in H.size():
		for s in([1.0,-1.0] if H[i][1]>0 else [1.0]):
			var p=Vector3(H[i][1]*s,H[i][2],H[i][3])+lm;var w=rot*(p*f.scale);var n=rot*Vector3(H[i][1]*s*8.,0,.5+H[i][3]*6.)
			if n.z<-.05:continue
			out.append([i,s,st.cam.unproject_position(w)*scl])
	return out
func _pick(m):
	var best=26.0;hot=-1
	for p in _points():var d=p[2].distance_to(m);if d<best:best=d;hot=p[0];side=p[1]
func _gui_input(e):
	if e is InputEventMouseButton and e.button_index in[MOUSE_BUTTON_LEFT,MOUSE_BUTTON_RIGHT]:
		if e.pressed:
			drag=2;if active and owner_ui.view=="face" and e.button_index==MOUSE_BUTTON_LEFT:_pick(e.position);if hot>=0:drag=1;start=owner_ui.ch.look.face.duplicate();owner_ui.last_key=""
		else:drag=0
		queue_redraw()
	elif e is InputEventMouseButton and e.pressed and e.button_index in[MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN]:
		var o=["face","bust","full"];owner_ui.set_view(o[clampi(o.find(owner_ui.view)+(-1 if e.button_index==MOUSE_BUTTON_WHEEL_UP else 1),0,2)])
	elif e is InputEventMouseMotion:
		if drag==1:pull(hot,side,e.relative)
		elif drag==2:owner_ui.goal=wrapf(owner_ui.goal+e.relative.x*.45,-100000,100000)
		elif active and owner_ui.view=="face":_pick(e.position);queue_redraw()
		mouse_default_cursor_shape=CURSOR_MOVE if hot>=0 and drag!=2 else CURSOR_DRAG
func pull(i,s,rel):
	var k=2.6/size.y*3.0;var out=rel.x*(s if cos(owner_ui.fig.rotation.y)>0 else -s);if H[i][1]==0:out=rel.x
	owner_ui.touched=true;owner_ui.change("pull%d"%i,func():
		for q in[[H[i][4],out],[H[i][5],-rel.y]]:
			if q[0]=="":continue
			var n=q[0].trim_prefix("-");var v=q[1]*(-1.0 if q[0].begins_with("-") else 1.0)*k;var lim=C.FACE[n][4];owner_ui.ch.look.face[n]=clampf(owner_ui.ch.look.face.get(n,0.0)+v,-lim,lim))
func _draw():
	if not active or owner_ui.view!="face" or drag==2:return
	for p in _points():
		var on=p[0]==hot;draw_circle(p[2],7.0 if on else 3.6,Color(0,0,0,.45));draw_circle(p[2],5.5 if on else 2.4,U.GOLD if on else Color(.95,.86,.66,.75))
		if on and p[1]==side:
			var t=H[hot][0];var w=U.sans.get_string_size(t,0,-1,18).x;var a=p[2]+Vector2(16,-14);draw_style_box(U.box(Color(.05,.08,.1,.9)),Rect2(a-Vector2(8,20),Vector2(w+16,30)));draw_string(U.sans,a+Vector2(0,1),t,0,-1,18,U.IVORY)
