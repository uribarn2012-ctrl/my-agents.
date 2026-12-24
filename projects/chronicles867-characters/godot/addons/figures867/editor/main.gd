extends Control
## Character creator: the person in the middle, choices on the right, the finished sheet on the left. All on one page.
const U=preload("res://addons/figures867/ui/ui.gd");const C=preload("res://addons/figures867/catalog.gd");const Looks=preload("res://addons/figures867/looks.gd");const Ch=preload("res://addons/figures867/character.gd")
const Fig=preload("res://addons/figures867/figure.gd");const Studio=preload("res://addons/figures867/studio.gd");const Portraits=preload("res://addons/figures867/portraits.gd");const Sculpt=preload("res://addons/figures867/editor/sculpt.gd");const People=preload("res://addons/figures867/people.gd");const Card=preload("res://addons/figures867/ui/person_card.gd");const Export=preload("res://addons/figures867/export.gd")
const TABS=[["id","זהות"],["face","פנים"],["hair","שיער"],["body","גוף ועור"],["wear","לבוש"],["story","סיפור"]]
const CULTURE_BAND=["lozenge","plait","zigzag","star","scroll","scroll","key","lozenge","gems","key","gems"]
var ch;var tab="id";var view="bust";var yaw=-14.0;var goal=-14.0
var studio;var fig;var stage;var thumbs;var panel;var scroll;var tabs={};var views={};var sheet={};var band_top;var band_mats=[];var sculpt;var undo=[];var redo=[];var last_key="";var last_time=0;var touched=false;var open_groups={};var face_seed=0;var undo_b;var redo_b;var overlay;var note;var dirty=false;var saved=true
# set by bridge.gd when the editor runs inside the game: home() goes back, use(ch) plays with this person, own_id(ch) says under which id, first is the person to open with
var home=null;var use=null;var own_id=null;var first=null;var busy=false
func _ready():
	theme=U.theme();if home==null:DisplayServer.window_set_title("867: יצירת דמות");get_window().min_size=Vector2i(1200,700)
	var bg=ColorRect.new();bg.set_anchors_preset(PRESET_FULL_RECT);var m=ShaderMaterial.new();m.shader=load("res://addons/figures867/ui/ground.gdshader");m.set_shader_parameter("noise",load("res://addons/figures867/tex/noise.png"));bg.material=m;bg.mouse_filter=MOUSE_FILTER_IGNORE;add_child(bg)
	studio=Studio.new();add_child(studio);fig=Fig.new();studio.stage(fig);thumbs=Portraits.new();add_child(thumbs)
	var page=VBoxContainer.new();page.set_anchors_preset(PRESET_FULL_RECT);page.add_theme_constant_override("separation",0);add_child(page)
	band_top=_band(26);page.add_child(band_top)
	var mar=MarginContainer.new();mar.size_flags_vertical=3;for s in["left","right"]:mar.add_theme_constant_override("margin_"+s,28)
	mar.add_theme_constant_override("margin_top",16);mar.add_theme_constant_override("margin_bottom",20);page.add_child(mar);var body=U.row(18);mar.add_child(body)
	# right: choices
	var right=U.col(12);right.custom_minimum_size.x=470;body.add_child(right)
	var tr=U.row(4);right.add_child(tr);var grp=ButtonGroup.new()
	for t in TABS:
		var b=Button.new();b.text=t[1];b.toggle_mode=true;b.button_group=grp;b.size_flags_horizontal=3;b.custom_minimum_size.y=44;b.mouse_default_cursor_shape=CURSOR_POINTING_HAND;b.add_theme_font_override("font",U.serif);b.add_theme_font_size_override("font_size",21);b.add_theme_stylebox_override("normal",U.box(Color.TRANSPARENT,Color.TRANSPARENT,5,4));b.add_theme_stylebox_override("hover",U.box(U.RAISED,Color.TRANSPARENT,5,4))
		var on=U.box(Color("2a3f49"),U.GOLD,5,4);b.add_theme_stylebox_override("pressed",on);b.add_theme_stylebox_override("hover_pressed",on);b.pressed.connect(open_tab.bind(t[0]));tr.add_child(b);tabs[t[0]]=b
	scroll=ScrollContainer.new();scroll.size_flags_vertical=3;scroll.horizontal_scroll_mode=ScrollContainer.SCROLL_MODE_DISABLED;right.add_child(scroll)
	var pm=MarginContainer.new();pm.size_flags_horizontal=3;pm.add_theme_constant_override("margin_left",14);scroll.add_child(pm);panel=U.col(10);panel.size_flags_horizontal=3;pm.add_child(panel)
	# middle: the person
	var mid=U.col(6);mid.size_flags_horizontal=3;body.add_child(mid)
	stage=TextureRect.new();stage.size_flags_vertical=3;stage.size_flags_horizontal=3;stage.expand_mode=TextureRect.EXPAND_IGNORE_SIZE;stage.stretch_mode=TextureRect.STRETCH_KEEP_ASPECT_CENTERED;stage.texture=studio.get_texture();var fm=ShaderMaterial.new();fm.shader=load("res://addons/figures867/ui/fade.gdshader");stage.material=fm;mid.add_child(stage);stage.resized.connect(_fit)
	sculpt=Sculpt.new();sculpt.set_anchors_preset(PRESET_FULL_RECT);sculpt.owner_ui=self;stage.add_child(sculpt)
	var vr=U.row(6);vr.alignment=BoxContainer.ALIGNMENT_CENTER;mid.add_child(vr);var vg=ButtonGroup.new()
	for v in[["face","פנים"],["bust","פלג עליון"],["full","גוף מלא"]]:
		var b=Button.new();b.text=v[1];b.toggle_mode=true;b.button_group=vg;b.custom_minimum_size=Vector2(104,38);b.pressed.connect(set_view.bind(v[0]));vr.add_child(b);views[v[0]]=b
	undo_b=U.button("","undo",step_back,"ביטול הפעולה האחרונה (Ctrl+Z)");redo_b=U.button("","redo",step_forward,"ביצוע מחדש (Ctrl+Y)");vr.add_child(undo_b);vr.add_child(redo_b)
	# left: the sheet
	var left=U.col(10);left.custom_minimum_size.x=330;body.add_child(left)
	sheet.name=U.wrap("",46,U.IVORY,true);sheet.name.add_theme_constant_override("line_spacing",-6);left.add_child(sheet.name);sheet.meta=U.wrap("",19,U.GOLD);left.add_child(sheet.meta);left.add_child(U.gap(2))
	sheet.story=U.wrap("",20,Color("dfd8c6"),true);sheet.story.add_theme_font_override("font",U.book);sheet.story.add_theme_constant_override("line_spacing",5);var sf=ScrollContainer.new();sf.size_flags_vertical=3;sf.horizontal_scroll_mode=0;sf.add_child(sheet.story);left.add_child(sf)
	note=U.wrap("",16,U.TEAL);left.add_child(note)
	var dice=U.button("דמות חדשה לגמרי","dice",surprise,"מגריל תרבות, פנים, שיער, בגדים וסיפור");left.add_child(dice if home else U.primary(dice));var r2=U.row(8);left.add_child(r2)
	for q in[["שמירה","save",save_now],["הדמויות שלי","people",gallery]]:var b=U.button(q[0],q[1],q[2]);b.size_flags_horizontal=3;r2.add_child(b)
	left.add_child(U.button("אנשי העולם","people",world,"44 הדמויות ההיסטוריות ודמויות בדיוניות, עם כרטיס לכל אחת"))
	if home:
		left.add_child(U.primary(U.button("לשחק עם הדמות","send",play,"שומר את הדמות ומכניס אותה למשחק")));left.add_child(U.button("חזרה","close",leave,"חזרה למשחק (Esc)"))
	else:left.add_child(U.button("העברה למשחק","send",send_dialog,"תמונות, נתוני מראה ומודל תלת־ממד"))
	for q in left.get_children():if q is Button:q.size_flags_horizontal=3
	var saved_list=Ch.load_all();ch=Ch.normalize(first) if first else saved_list[-1] if saved_list.size() else Ch.create(randi()%11,str(Time.get_unix_time_from_system()));set_view("bust");open_tab("id");refresh();_autotest()
func _band(h,upright=false):
	var c=ColorRect.new();c.custom_minimum_size=Vector2(0,h);var m=ShaderMaterial.new();m.shader=load("res://addons/figures867/ui/band.gdshader");m.set_shader_parameter("upright",upright);c.material=m;c.mouse_filter=MOUSE_FILTER_IGNORE;c.resized.connect(func():m.set_shader_parameter("ratio",c.size.x/maxf(1,c.size.y)));band_mats.append(m);return c
func _fit():
	var s=stage.size*get_viewport().get_final_transform().get_scale().x;studio.set_size(Vector2i(maxi(64,int(s.x)),maxi(64,int(s.y))))
	if fig.rig:studio.frame(view,yaw)
func _process(d):
	if absf(goal-yaw)>.05:yaw=lerpf(yaw,goal,1.-exp(-d*9.));studio.frame(view,yaw);sculpt.queue_redraw()
func set_view(v):
	view=v;views[v].button_pressed=true
	if fig.rig:studio.frame(view,yaw)
	stage.material.set_shader_parameter("bottom",.02 if v=="full" else .13);sculpt.queue_redraw()
func _unhandled_key_input(e):
	if home and e.keycode==KEY_ESCAPE: # the game must not see this key
		get_viewport().set_input_as_handled()
		if e.pressed and not e.echo and not busy:
			if overlay:close_overlay()
			else:leave()
		return
	if e.pressed and e.ctrl_pressed:
		if e.keycode==KEY_Z:step_back()
		elif e.keycode==KEY_Y:step_forward()
		elif e.keycode==KEY_S:save_now()
	elif e.pressed and e.keycode==KEY_ESCAPE and overlay:close_overlay()
# ---- state
## Every change goes through here. Changes with the same key within a second are one undo step (dragging a slider).
func change(key,f,rebuild=false):
	var now=Time.get_ticks_msec()
	if key=="" or key!=last_key or now-last_time>900:undo.append(ch.duplicate(true));if undo.size()>120:undo.pop_front()
	last_key=key;last_time=now;redo.clear();f.call();saved=false;refresh();if rebuild:build.call_deferred()
func refresh():
	fig.apply(shown(ch.look));studio.frame(view,yaw);sheet.name.text=ch.name;var g=1 if ch.look.sex=="f" else 0
	sheet.meta.text="%s, %s %d, %s"%[[["סוחר","סוחרת"],["איכר","איכרה"],["לוחם","לוחמת"]][ch.background][g],["בן","בת"][g],ch.age,C.CULTURES[ch.culture]];sheet.story.text=Ch.story(ch);undo_b.disabled=undo.is_empty();redo_b.disabled=redo.is_empty();sculpt.queue_redraw()
	for m in band_mats:m.set_shader_parameter("motif",load("res://addons/figures867/tex/cloth/t_%s.png"%CULTURE_BAND[ch.culture]))
## On the face and hair pages the hat comes off, so that the player sees what is being changed.
func shown(l):
	if not tab in["face","hair"] or l.outfit.head=="":return l
	l=l.duplicate(true);l.outfit.head="";return l
func step_back():
	if undo.size():redo.append(ch);ch=undo.pop_back();last_key="";refresh();build()
func step_forward():
	if redo.size():undo.append(ch);ch=redo.pop_back();last_key="";refresh();build()
func say(t,bad=false):
	note.text=t;note.add_theme_color_override("font_color",U.RED if bad else U.TEAL);note.modulate.a=1;var tw=create_tween();tw.tween_interval(5);tw.tween_property(note,"modulate:a",0.,.6)
func surprise():
	touched=false;change("",func():ch=Ch.create(randi()%11,str(randi())+str(Time.get_ticks_usec())),true)
func save_now():
	if ch.name.strip_edges()=="":say("צריך לתת לדמות שם לפני השמירה.",true);return
	var d=ch.duplicate(true);thumbs.ask(d.look,Vector2i(512,512),_saved.bind(d),"portrait",-14.0)
# ---- panel building blocks
func head(t,sub=""):
	if panel.get_child_count():panel.add_child(U.gap(10))
	panel.add_child(U.label(t,25,U.IVORY,true));if sub!="":panel.add_child(U.wrap(sub,16,U.MUTED))
func slider(parent,t,get,put,lo,hi,step=.01,show=false):
	var r=U.row(10);var l=U.label(t,17);l.custom_minimum_size.x=130;r.add_child(l);var s=HSlider.new();s.min_value=lo;s.max_value=hi;s.step=step;s.value=get.call();s.size_flags_horizontal=3;s.size_flags_vertical=SIZE_SHRINK_CENTER;s.custom_minimum_size.y=30;s.accessibility_name=t;r.add_child(s)
	var n=null;if show:n=U.label(str(int(s.value)),18,U.GOLD);n.custom_minimum_size.x=34;r.add_child(n)
	s.value_changed.connect(_slid.bind(n,"s:"+t,put));parent.add_child(r)
func _slid(v,n,key,put):
	if n:n.text=str(int(v))
	change(key,put.bind(v))
func swatches(list,get,put,custom=true):
	var f=U.flow(7);panel.add_child(f);var cur=Color(get.call());var grp=ButtonGroup.new()
	for q in list:
		var c=Color(q[0]);var b=Button.new();b.toggle_mode=true;b.button_group=grp;b.custom_minimum_size=Vector2(36,36);b.tooltip_text=q[1];b.accessibility_name=q[1];for k in["normal","hover","pressed","hover_pressed"]:b.add_theme_stylebox_override(k,U.box(c,U.IVORY if k!="normal" else Color(1,1,1,.16),18,0,3 if "pressed" in k else 1 if k=="normal" else 2))
		b.add_theme_stylebox_override("focus",U.focus(18));b.set_pressed_no_signal(cur.is_equal_approx(c));b.pressed.connect(func():change("",put.bind(c.to_html(false))));f.add_child(b)
	if custom:
		var p=ColorPickerButton.new();p.custom_minimum_size=Vector2(76,36);p.color=cur;p.edit_alpha=false;p.tooltip_text="צבע אחר";p.accessibility_name="צבע אחר";p.color_changed.connect(func(c):change("c"+str(p.get_instance_id()),put.bind(c.to_html(false))));f.add_child(p)
func chips(dict,ids,get,put,rebuild=false):
	var f=U.flow(6);panel.add_child(f);var grp=ButtonGroup.new();var cur=get.call()
	for id in ids:
		var b=Button.new();b.text=dict[id] if dict[id] is String else dict[id][0];b.toggle_mode=true;b.button_group=grp;b.set_pressed_no_signal(cur==id);b.custom_minimum_size.y=36;b.pressed.connect(func():change("",put.bind(id),rebuild));f.add_child(b)
## Pictures of the real person with each option on. Options that fit the culture come first.
func cards(dict,ids,fits,get,put,vw,columns=4,size_=Vector2i(200,220),yw=-16.0):
	var a=ids.filter(func(i):return i in fits);var rest=ids.filter(func(i):return not i in fits);var cur=get.call();var grp=ButtonGroup.new()
	if cur in rest:rest.erase(cur);a.append(cur)
	_card_grid(dict,a,cur,put,vw,columns,size_,yw,grp)
	if rest.size():
		var key=str(ids);var b=Button.new();b.text="עוד אפשרויות מתרבויות אחרות";b.icon=U.icon("down");b.flat=true;b.add_theme_color_override("font_color",U.MUTED);b.alignment=HORIZONTAL_ALIGNMENT_RIGHT;panel.add_child(b);var at=b.get_index()+1
		var show=func():b.visible=false;open_groups[key]=true;_card_grid(dict,rest,cur,put,vw,columns,size_,yw,grp,at)
		b.pressed.connect(show);if open_groups.get(key,false):show.call()
func _card_grid(dict,ids,cur,put,vw,columns,size_,yw,grp,at=-1):
	var g=GridContainer.new();g.columns=columns;g.add_theme_constant_override("h_separation",6);g.add_theme_constant_override("v_separation",6);panel.add_child(g);if at>=0:panel.move_child(g,at)
	for id in ids:
		var name_=dict[id] if dict[id] is String else dict[id][0];var b=_card(name_,size_,columns);b.button_group=grp;b.set_pressed_no_signal(id==cur);g.add_child(b)
		b.pressed.connect(func():change("",put.bind(id)))
		var keep=ch;ch=ch.duplicate(true);put.call(id);var look=shown(ch.look);ch=keep;var pic=b.get_meta("pic");thumbs.ask(look,size_,_show.bind(pic),vw,yw,"panel")
func _card(t,size_,columns):
	var b=Button.new();b.toggle_mode=true;var w=int((452-(columns-1)*6)/columns);var h=int(w*size_.y/float(size_.x));b.custom_minimum_size=Vector2(w,h+(28 if t!="" else 0));b.tooltip_text=t;b.accessibility_name=t if t!="" else "פנים";b.clip_contents=true;b.add_theme_stylebox_override("normal",U.box(Color(.11,.17,.21,.75)))
	var pic=TextureRect.new();pic.set_anchors_preset(PRESET_TOP_WIDE);pic.offset_bottom=h;pic.expand_mode=TextureRect.EXPAND_IGNORE_SIZE;pic.stretch_mode=TextureRect.STRETCH_KEEP_ASPECT_CENTERED;pic.mouse_filter=MOUSE_FILTER_IGNORE;b.add_child(pic);b.set_meta("pic",pic)
	if t!="":var l=U.label(t,15);l.set_anchors_preset(PRESET_BOTTOM_WIDE);l.offset_top=-27;l.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER;l.clip_text=true;l.text_overrun_behavior=TextServer.OVERRUN_TRIM_ELLIPSIS;l.mouse_filter=MOUSE_FILTER_IGNORE;b.add_child(l)
	return b
func fold(t,key,fill):
	var b=Button.new();b.text=t;b.icon=U.icon("down");b.toggle_mode=true;b.alignment=HORIZONTAL_ALIGNMENT_RIGHT;b.custom_minimum_size.y=42;panel.add_child(b);var v=U.col(4);panel.add_child(v);v.visible=open_groups.get(key,false);b.set_pressed_no_signal(v.visible);fill.call(v);b.toggled.connect(func(on):v.visible=on;open_groups[key]=on)
func open_tab(t):
	tab=t;tabs[t].button_pressed=true;sculpt.active=t=="face";sculpt.queue_redraw();if t in["face","hair"]:set_view("face")
	elif t=="wear":set_view("full")
	elif t!="story":set_view("bust")
	scroll.scroll_vertical=0;if fig.rig:refresh()
	build()
func build():
	thumbs.forget("panel");for q in panel.get_children():panel.remove_child(q);q.queue_free()
	var l=ch.look;var o=l.outfit;var F=C.FIT[ch.culture];var m=l.sex=="m"
	match tab:
		"id":
			head("שם");var r=U.row(8);panel.add_child(r);var e=LineEdit.new();e.text=ch.name;e.max_length=40;e.size_flags_horizontal=3;e.custom_minimum_size.y=42;e.placeholder_text="איך קוראים לדמות?";e.accessibility_name="שם";e.text_changed.connect(func(t):change("name",func():ch.name=t));r.add_child(e)
			r.add_child(U.button("","dice",func():change("",func():ch.name=Looks.random_name(ch.culture,ch.look.sex,randi()),true),"שם אחר שמתאים לתרבות"))
			head("מין וגיל");chips({"m":"גבר","f":"אישה"},["m","f"],func():return l.sex,set_sex,true)
			slider(panel,"גיל",func():return ch.age,func(v):ch.age=int(v);ch.look.age=int(v),18,85,1,true)
			head("תרבות");var d={};for i in 11:d[i]=C.CULTURES[i]
			chips(d,range(11),func():return ch.culture,set_culture,true)
			head("רקע");d={};for i in 3:d[i]=[["סוחר","סוחרת"],["איכר","איכרה"],["לוחם","לוחמת"]][i][0 if m else 1]
			chips(d,range(3),func():return ch.background,set_background,true)
		"face":
			head("פנים מוכנות","בחרו פנים להתחלה, ואז גררו נקודות על הפנים הגדולות כדי לשנות אותן.")
			var g=GridContainer.new();g.columns=4;g.add_theme_constant_override("h_separation",6);g.add_theme_constant_override("v_separation",6);panel.add_child(g)
			var rr=RandomNumberGenerator.new();rr.seed=hash([ch.culture,l.sex,face_seed])
			for q in Looks.faces(rr,l.sex,12):
				var fc=q.face;var sh=q.shape;var b=_card("",Vector2i(200,214),4);g.add_child(b);b.toggle_mode=false
				var k=shown(l).duplicate(true);k.face=fc;k.shape=sh;k.beard="";k.hair="crop" if l.sex=="m" else "lowbun";var pic=b.get_meta("pic");thumbs.ask(k,Vector2i(200,214),_show.bind(pic),"face",-14.0,"panel");b.pressed.connect(func():change("",_pick_face.bind(fc,sh)))
			panel.add_child(U.button("עוד פנים","dice",func():face_seed+=1;build()))
			head("גבות");chips(C.BROWS,C.BROWS.keys(),func():return l.brow,func(v):ch.look.brow=v)
			head("צבע עיניים");swatches(_named(C.EYE_COLORS),func():return l.eyes,func(v):ch.look.eyes=v)
			head("כוונון עדין");fold("צורת הראש","shape",func(v):for k in C.SHAPES:slider(v,C.SHAPES[k],func():return ch.look.shape.get(k,0.0),func(x):ch.look.shape[k]=x,0,1))
			for gr in C.GROUPS:fold(gr[0],"g"+gr[0],func(v):for k in gr[1]:slider(v,C.FACE[k][0],func():return ch.look.face.get(k,0.0),func(x):ch.look.face[k]=x;touched=true,-C.FACE[k][4],C.FACE[k][4]))
		"hair":
			head("צבע שיער");swatches(_named(C.HAIR_COLORS),func():return l.hair_c,func(v):ch.look.hair_c=v)
			slider(panel,"שיער שיבה",func():return Looks.grey(l),func(v):ch.look.grey=v,0,1)
			head("תסרוקת");if o.head!="":panel.add_child(U.wrap("כיסוי הראש מוסתר בעמוד הזה כדי שהשיער ייראה.",15,U.MUTED))
			var bare=func(id):ch.look.hair=id
			_hair_cards(C.HAIR,C.HAIR_M if m else C.HAIR_F,F.hm if m else F.hf,func():return ch.look.hair,bare)
			if m:head("זקן ושפם");_hair_cards(C.BEARDS,C.BEARDS.keys(),F.bm,func():return ch.look.beard,func(id):ch.look.beard=id)
		"body":
			head("גוון עור");var t=[];for i in 14:t.append([Fig.tone(i/13.).to_html(false),"גוון %d"%(i+1)])
			swatches(t,func():return Fig.tone(roundf(l.tone*13)/13.).to_html(false),_pick_tone,false)
			slider(panel,"גוון מדויק",func():return l.tone,func(v):ch.look.tone=v,0,1);slider(panel,"סומק",func():return l.ruddy,func(v):ch.look.ruddy=v,0,1);slider(panel,"נמשים",func():return l.freckles,func(v):ch.look.freckles=v,0,1);slider(panel,"לכלוך דרכים",func():return l.dirt,func(v):ch.look.dirt=v,0,1)
			head("מבנה גוף");for k in[["height","גובה"],["fat","משקל"],["muscle","שרירים"],["shoulders","כתפיים"],["hips","אגן"]]:slider(panel,k[1],func():return l.body[k[0]],func(v):ch.look.body[k[0]]=v,-1,1)
			head("צלקת");chips(C.SCARS,C.SCARS.keys(),func():return l.scar,func(v):ch.look.scar=v)
			head("סימן או איפור");chips(C.PAINTS,C.PAINTS.keys(),func():return l.paint,func(v):ch.look.paint=v,true);if l.paint!="":swatches([["0c0a0a","שחור"],["26384a","כחול קעקוע"],["b5381e","אדום"],["d9d0bd","לבן"],["b98a2c","אוכרה"]],func():return l.paint_c,func(v):ch.look.paint_c=v)
		"wear":
			panel.add_child(U.button("הלבשה אחרת שמתאימה לתרבות","dice",func():change("",_redress,true)))
			head("בגד");var cs=C.CUTS.keys().filter(func(k):return l.sex in C.CUTS[k][1]);cards(C.CUTS,cs,F.cm if m else F.cf,func():return ch.look.outfit.cut,func(v):ch.look.outfit.cut=v,"full",4,Vector2i(200,330))
			head("בד");chips(C.FABRICS,C.FABRICS.keys(),func():return o.fabric,func(v):ch.look.outfit.fabric=v)
			for q in[["main","צבע ראשי"],["second","צבע שני"],["trim_c","צבע העיטור"]]:head(q[1]);swatches(_dyes(F),func():return ch.look.outfit[q[0]],func(v):ch.look.outfit[q[0]]=v)
			head("דוגמה");chips(C.PATTERNS,C.PATTERNS.keys(),func():return o.pattern,func(v):ch.look.outfit.pattern=v);head("סרט בשוליים");chips(C.TRIMS,C.TRIMS.keys(),func():return o.trim,func(v):ch.look.outfit.trim=v)
			slider(panel,"חוט זהב",func():return o.gold,func(v):ch.look.outfit.gold=v,0,1);slider(panel,"בלאי",func():return o.wear,func(v):ch.look.outfit.wear=v,0,1)
			head("שריון");cards(C.ARMOURS,C.ARMOURS.keys(),[""]+F.arm,func():return ch.look.outfit.armour,set_armour,"bust",4)
			head("גלימה");cards(C.CLOAKS,C.CLOAKS.keys(),[""]+F.cloaks,func():return ch.look.outfit.cloak,func(v):ch.look.outfit.cloak=v,"full",4,Vector2i(200,300));swatches(_dyes(F),func():return o.cloak_c,func(v):ch.look.outfit.cloak_c=v)
			head("כיסוי ראש");cards(C.HEADS,C.HEADS.keys().filter(func(k):return k=="" or Fig.has_gear("hat_"+k,l.sex)),[""]+(F.headm+F.noble_m if m else F.headf+F.noble_f)+F.helm,func():return ch.look.outfit.head,func(v):ch.look.outfit.head=v,"face",4);swatches(_dyes(F),func():return o.head_c,func(v):ch.look.outfit.head_c=v)
			head("תכשיטים","אפשר לבחור עד שישה. אצעדות נראות רק על זרוע חשופה.");var f=U.flow(6);panel.add_child(f)
			for j in C.JEWELS:
				if not(Fig.has_gear("jewel_"+j,l.sex) or Fig.has_gear("hat_"+j,l.sex)):continue
				var b=Button.new();b.text=C.JEWELS[j];b.toggle_mode=true;b.set_pressed_no_signal(j in o.jewels);b.toggled.connect(_jewel.bind(j,b));f.add_child(b)
		"story":
			head("מאיפה באים?");var d={};for i in C.HOMES[ch.culture].size():d[i]=C.HOMES[ch.culture][i]
			chips(d,d.keys(),func():return ch.home,func(v):ch.home=v);head("משפחה");chips(Ch.FAMILY,Ch.FAMILY.keys(),func():return ch.story.family,func(v):ch.story.family=v);head("ילדות");chips(Ch.CHILDHOOD,Ch.CHILDHOOD.keys(),func():return ch.story.childhood,func(v):ch.story.childhood=v);head("הרגע ששינה הכול");chips(Ch.EVENT,Ch.EVENT.keys(),func():return ch.story.event,func(v):ch.story.event=v)
	panel.add_child(U.gap(30))
func _named(d):return d.keys().map(func(k):return [d[k],k])
func _dyes(F):return (F.dyes+F.light+["1e1b1a","3b2a1c","efe8d8"]).map(func(c):return [c,"צבע בד"])
func _hair_cards(dict,ids,fits,get,put):cards(dict,ids,fits,get,put,"face",4)
# ---- choices that move other choices
func _redress():var r=RandomNumberGenerator.new();r.randomize();Looks.dress(ch.look,r)
func _jewel(on,j,b):
	if on and ch.look.outfit.jewels.size()>=6:b.set_pressed_no_signal(false);say("כבר נבחרו שישה תכשיטים.",true);return
	change("",_set_jewel.bind(j,on))
func _set_jewel(j,on):
	if on:ch.look.outfit.jewels.append(j)
	else:ch.look.outfit.jewels.erase(j)
func _pick_face(f,s):ch.look.face=f;ch.look.shape=s;touched=true
func _pick_tone(v):
	for i in 14:if Fig.tone(i/13.).to_html(false)==v:ch.look.tone=i/13.
func _show(t,pic):if is_instance_valid(pic):pic.texture=t
func _saved(t,d):
	if Ch.save(d,t.get_image()):say(("%s נשמר במחשב." if d.look.sex=="m" else "%s נשמרה במחשב.")%d.name);saved=true
	else:say("השמירה לא הצליחה. בדקו שיש מקום פנוי בדיסק.",true)
func _make_files(st):
	st.text="יוצר את הקבצים, זה לוקח כמה שניות.";var p=await Export.run(ch,self)
	st.text="מוכן. התיקייה נפתחת עכשיו." if p!="" else "היצירה לא הצליחה. בדקו שיש מקום פנוי בדיסק."
	if p!="":if not has_meta("try"):OS.shell_open(ProjectSettings.globalize_path(p))
func _hand_over(st):
	st.text="מעביר את הדמות, זה לוקח כמה שניות.";st.text="הדמות מחכה למסע החדש." if await Export.to_game(ch,self) else "לא נמצאה תיקיית הנתונים של 867. צריך להפעיל את המשחק פעם אחת ואז לנסות שוב."
func set_sex(s):
	var keep=ch.look;var n=Ch.create(ch.culture,ch.id+s+str(ch.age),{"sex":s,"age":ch.age,"background":ch.background});for k in["tone","hair_c","eyes","ruddy","freckles","race"]:n.look[k]=keep[k]
	ch.look=n.look;ch.name=n.name
func set_culture(c):
	var n=Ch.create(c,ch.id+str(c),{"sex":ch.look.sex,"age":ch.age,"background":ch.background});ch.culture=c;ch.home=n.home;ch.name=n.name
	if touched:n.look.face=ch.look.face;n.look.shape=ch.look.shape;n.look.body=ch.look.body
	ch.look=n.look
func set_background(b):
	ch.background=b;ch.look.role=Ch.ROLE_OF[b];var r=RandomNumberGenerator.new();r.seed=hash([ch.id,b]);Looks.dress(ch.look,r)
func set_armour(v):
	ch.look.outfit.armour=v;var o=ch.look.outfit
	if v!="" and o.cut in["shawl","bare","chestwrap","highgown","habit","clergy"]:o.cut="tunic"
# ---- windows
func open_overlay(title):
	close_overlay();overlay=ColorRect.new();overlay.color=Color(.03,.055,.075,.97);overlay.set_anchors_preset(PRESET_FULL_RECT);add_child(overlay);var mm=MarginContainer.new();mm.set_anchors_preset(PRESET_FULL_RECT);for s in["left","right"]:mm.add_theme_constant_override("margin_"+s,90)
	for s in["top","bottom"]:mm.add_theme_constant_override("margin_"+s,46)
	overlay.add_child(mm);var v=U.col(16);mm.add_child(v);var r=U.row(12);v.add_child(r);var t=U.label(title,40,U.IVORY,true);t.size_flags_horizontal=3;r.add_child(t);var x=U.button("","close",close_overlay,"סגירה (Esc)");r.add_child(x);x.grab_focus();return v
func close_overlay():
	thumbs.forget("world")
	if overlay:overlay.queue_free();overlay=null
func gallery():
	var v=open_overlay("הדמויות שלי");var all=Ch.load_all()
	if all.is_empty():v.add_child(U.wrap("עוד לא נשמרה כאן אף דמות. סגרו את החלון, צרו דמות ולחצו על ״שמירה״.",20,U.MUTED));return
	var s=ScrollContainer.new();s.size_flags_vertical=3;s.horizontal_scroll_mode=0;v.add_child(s);var f=U.flow(14);f.size_flags_horizontal=3;s.add_child(f)
	for d in all:
		var c=U.col(6);var b=_card("",Vector2i(200,200),2);b.toggle_mode=false;b.custom_minimum_size=Vector2(200,200);b.get_meta("pic").offset_bottom=200;b.accessibility_name=d.name;c.add_child(b);var p=Ch.DIR+d.id+".png"
		if FileAccess.file_exists(p):b.get_meta("pic").texture=ImageTexture.create_from_image(Image.load_from_file(p))
		b.pressed.connect(func():close_overlay();touched=true;change("",func():ch=d.duplicate(true),true);saved=true)
		var r=U.row(6);var n=U.label(d.name,20,U.IVORY,true);n.size_flags_horizontal=3;n.clip_text=true;r.add_child(n);var del=U.button("","trash",func():_confirm("למחוק את %s? אי אפשר לשחזר."%d.name,"מחיקה",func():Ch.remove(d.id);gallery()),"מחיקת "+d.name);r.add_child(del);c.add_child(r);c.add_child(U.label("%s, גיל %d"%[C.CULTURES[d.culture],d.age],15,U.MUTED));f.add_child(c)
var world_seed=0
func world():
	var v=open_overlay("אנשי העולם");v.add_child(U.wrap("לחצו על דמות כדי לפתוח את הכרטיס שלה. כך זה ייראה גם בתוך המשחק.",19,U.MUTED))
	var s=ScrollContainer.new();s.size_flags_vertical=3;s.horizontal_scroll_mode=0;v.add_child(s);var page=U.col(10);page.size_flags_horizontal=3;s.add_child(page)
	for made in[false,true]:
		var hr=U.row(14);page.add_child(hr);hr.add_child(U.label("דמויות בדיוניות" if made else "דמויות היסטוריות",28,U.GOLD,true))
		if made:hr.add_child(U.button("הגרלה מחדש","dice",func():world_seed+=1;world()))
		var f=U.flow(12);f.size_flags_horizontal=3;page.add_child(f)
		for i in(22 if made else 44):
			var key="office/%d/try%d"%[i,world_seed] if made else i;var kind=["office","leader"][i%2];var info={"culture":i%11,"role":kind,"realm":"","place":Ch.home_name(i%11,i)} if made else {}
			var c=People.card(key,info);if made:c.title=("מפקדת צבא" if c.sex=="f" else "מפקד צבא") if kind=="leader" else ("בעלת אחוזה" if c.sex=="f" else "בעל אחוזה")
			var q=U.col(4);var b=_card("",Vector2i(150,150),2);b.toggle_mode=false;b.custom_minimum_size=Vector2(150,150);b.get_meta("pic").offset_bottom=150;b.accessibility_name=c.name;q.add_child(b);var p="res://addons/figures867/people/%03d.webp"%i
			if not made and ResourceLoader.exists(p):b.get_meta("pic").texture=load(p)
			else:thumbs.ask(c.look,Vector2i(150,150),_show.bind(b.get_meta("pic")),"portrait",-14.0,"world")
			b.pressed.connect(func():var k=Card.new();add_child(k);k.open(c,{"relation":(absi(hash(str(key)))%121)-50}))
			var n=U.label(c.name,18,U.IVORY,true);n.custom_minimum_size.x=150;n.clip_text=true;n.tooltip_text=c.name;n.mouse_filter=MOUSE_FILTER_PASS;q.add_child(n);var t=U.label(C.CULTURES[c.culture],14,U.MUTED);q.add_child(t);f.add_child(q)
func _confirm(t,ok,act):
	var d=ConfirmationDialog.new();d.dialog_text=t;d.title="";d.ok_button_text=ok;d.cancel_button_text="ביטול";d.confirmed.connect(act);add_child(d);d.popup_centered(Vector2i(460,170));d.visibility_changed.connect(func():if not d.visible:d.queue_free())
func send_dialog():
	var v=open_overlay("העברה למשחק");v.add_child(U.wrap("נוצרת תיקייה עם כל מה שהמשחק צריך: תמונת פנים, תמונה גדולה בלי רקע, נתוני המראה, מודל תלת־ממד וגרסה קלה לקרב.",20,Color("dfd8c6")));var st=U.wrap("",19,U.TEAL)
	v.add_child(U.primary(U.button("יצירת התיקייה","save",_make_files.bind(st))))
	v.add_child(st);v.add_child(U.gap(14));v.add_child(U.label("שימוש כדמות השחקן",26,U.IVORY,true));v.add_child(U.wrap("הכפתור הבא מעביר את הדמות אל 867: שם, גיל, תרבות, רקע, פנים וגוף לקרב. היא תיכנס בפתיחת מסע חדש. קובצי המשחק עצמם לא משתנים.",18,U.MUTED))
	v.add_child(U.button("העברת הדמות למסע חדש","send",func():_confirm("להעביר את %s למסע החדש הבא? דמות שהועברה קודם תוחלף."%ch.name,"העברה",_hand_over.bind(st))))
	for b in v.get_children():if b is Button:b.size_flags_horizontal=SIZE_SHRINK_BEGIN;b.custom_minimum_size=Vector2(330,46)
# ---- inside the game
func leave():
	if busy:return
	if saved:home.call()
	else:_confirm("לצאת בלי לשמור את השינויים ב%s?"%ch.name,"יציאה",home)
func play():
	if busy:return
	if ch.name.strip_edges()=="":say("צריך לתת לדמות שם לפני שמשחקים איתה.",true);return
	busy=true;var d=ch.duplicate(true);if own_id:d.id=own_id.call(d)
	var v=open_overlay("מכינים את %s למסע"%d.name);v.get_child(0).get_child(1).hide();v.add_child(U.wrap("הפנים, הלבוש והגוף לקרב נבנים עכשיו. זה לוקח כמה שניות.",20,Color("dfd8c6")))
	for i in 3:await get_tree().process_frame
	var ok=await Export.to_game(d,self,ProjectSettings.globalize_path("user://"));busy=false;close_overlay()
	if ok:Ch.save(d,Image.load_from_file("user://characters/%s/portrait_512.png"%d.id));saved=true;use.call(d)
	else:say("ההכנה לא הצליחה. בדקו שיש מקום פנוי בדיסק.",true)
# ---- picture of the running tool for checks: main.tscn -- shot out.png tab culture seed [size]
func _autotest():
	var a=OS.get_cmdline_user_args();if a.size() and a[0]=="try":set_meta("try",load("res://tools/try_editor.gd").new());get_meta("try").run(self,a[1])
	if a.size()<5 or a[0]!="shot":return
	ch=Ch.create(int(a[3]),a[4]);refresh();open_tab(a[2]) if a[2] in tabs else (gallery() if a[2]=="gallery" else (world() if a[2]=="world" else send_dialog()));await get_tree().create_timer(6.0).timeout
	if a.size()>5:
		if overlay:for q in overlay.find_children("*","ScrollContainer",true,false):q.scroll_vertical=int(a[5])
		scroll.scroll_vertical=int(a[5]);await get_tree().create_timer(.3).timeout
	await RenderingServer.frame_post_draw;get_viewport().get_texture().get_image().save_png(a[1]);get_tree().quit()
