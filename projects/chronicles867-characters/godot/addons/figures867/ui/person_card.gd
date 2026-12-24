extends Control
## The card that opens when somebody in the game is clicked. The same card for historical and invented people.
##   var c=PersonCard.new();add_child(c);c.open(People.card(23),{"relation":12,"facts":[["מפגשים","3"]],"actions":[["הענקת תשורה",gift,false]]})
## Signals: closed, person_chosen(key) when a relative is clicked (the card already moves to that person by itself).
signal closed
signal person_chosen(key)
const U=preload("res://addons/figures867/ui/ui.gd");const C=preload("res://addons/figures867/catalog.gd");const People=preload("res://addons/figures867/people.gd")
const Fig=preload("res://addons/figures867/figure.gd");const Studio=preload("res://addons/figures867/studio.gd");const Portraits=preload("res://addons/figures867/portraits.gd")
const BAND=["lozenge","plait","zigzag","star","scroll","scroll","key","lozenge","gems","key","gems"]
## gives the extra game data for a person chosen inside the card: func(key)->Dictionary, same form as "extra" in open()
var extra_for:Callable
var card;var extra={};var trail=[];var studio;var fig;var stage;var right;var left;var foot;var band;var back_b;var yaw=-16.0;var goal=-16.0;var view="bust";var dragging=false;var thumbs;var views={}
func _init():set_anchors_preset(PRESET_FULL_RECT)
func _ready():
	theme=U.theme();mouse_filter=MOUSE_FILTER_STOP;layout_direction=Control.LAYOUT_DIRECTION_LTR # sides are fixed, the text columns below run right to left
	var bg=ColorRect.new();bg.set_anchors_preset(PRESET_FULL_RECT);var m=ShaderMaterial.new();m.shader=load("res://addons/figures867/ui/ground.gdshader");m.set_shader_parameter("noise",load("res://addons/figures867/tex/noise.png"));m.set_shader_parameter("light",Vector2(.47,.42));bg.material=m;bg.mouse_filter=MOUSE_FILTER_IGNORE;add_child(bg)
	studio=Studio.new();add_child(studio);fig=Fig.new();studio.stage(fig);thumbs=Portraits.new();add_child(thumbs)
	stage=TextureRect.new();stage.expand_mode=TextureRect.EXPAND_IGNORE_SIZE;stage.stretch_mode=TextureRect.STRETCH_KEEP_ASPECT_CENTERED;stage.texture=studio.get_texture();var fm=ShaderMaterial.new();fm.shader=load("res://addons/figures867/ui/fade.gdshader");fm.set_shader_parameter("bottom",.12);stage.material=fm
	stage.anchor_left=.27;stage.anchor_right=.67;stage.anchor_bottom=1.0;stage.offset_top=26;stage.offset_bottom=-64;add_child(stage);stage.resized.connect(_fit);stage.gui_input.connect(_turn);stage.mouse_default_cursor_shape=CURSOR_DRAG
	band=ColorRect.new();band.anchor_right=1.0;band.offset_bottom=26;band.mouse_filter=MOUSE_FILTER_IGNORE;var bm=ShaderMaterial.new();bm.shader=load("res://addons/figures867/ui/band.gdshader");band.material=bm;add_child(band);band.resized.connect(func():bm.set_shader_parameter("ratio",band.size.x/26.))
	var rs=_side(.675,1.0,-44,16);right=U.col(9);right.size_flags_horizontal=3;right.layout_direction=Control.LAYOUT_DIRECTION_RTL;rs.add_child(right)
	var ls=_side(0.0,.27,0,44);left=U.col(9);left.size_flags_horizontal=3;left.layout_direction=Control.LAYOUT_DIRECTION_RTL;ls.add_child(left)
	var fh=CenterContainer.new();foot=U.row(8);fh.anchor_left=.27;fh.anchor_right=.67;fh.anchor_top=1.0;fh.anchor_bottom=1.0;fh.offset_top=-58;fh.offset_bottom=-18;fh.layout_direction=Control.LAYOUT_DIRECTION_LTR;add_child(fh);foot.layout_direction=Control.LAYOUT_DIRECTION_RTL;fh.add_child(foot);var g=ButtonGroup.new()
	for v in[["face","פנים"],["bust","פלג עליון"],["full","גוף מלא"]]:
		var b=Button.new();b.text=v[1];b.toggle_mode=true;b.button_group=g;b.custom_minimum_size=Vector2(104,38);b.pressed.connect(set_view.bind(v[0]));foot.add_child(b);views[v[0]]=b
	var top=U.row(8);top.layout_direction=Control.LAYOUT_DIRECTION_LTR;top.position=Vector2(44,44);add_child(top);var x=U.button("","close",close,"סגירה (Esc)");top.add_child(x);back_b=U.button("","undo",back,"חזרה לדמות הקודמת");top.add_child(back_b);back_b.visible=false;x.grab_focus()
	if card:_fill()
func _side(a,b,ro,lo):
	var s=ScrollContainer.new();s.horizontal_scroll_mode=0;s.layout_direction=Control.LAYOUT_DIRECTION_LTR;s.anchor_left=a;s.anchor_right=b;s.anchor_bottom=1.0;s.offset_left=lo;s.offset_right=ro;s.offset_top=60 if a>0 else 104;s.offset_bottom=-22;add_child(s);return s
func _fit():
	var s=stage.size*get_viewport().get_final_transform().get_scale().x;studio.set_size(Vector2i(maxi(64,int(s.x)),maxi(64,int(s.y))));if fig.rig:studio.frame(view,yaw)
func _turn(e):
	if e is InputEventMouseButton and e.button_index==MOUSE_BUTTON_LEFT:dragging=e.pressed
	elif e is InputEventMouseMotion and dragging:goal+=e.relative.x*.45
func _process(d):if absf(goal-yaw)>.05:yaw=lerpf(yaw,goal,1.-exp(-d*9.));studio.frame(view,yaw)
func _unhandled_key_input(e):if e.pressed and e.keycode==KEY_ESCAPE and is_visible_in_tree():get_viewport().set_input_as_handled();close()
func close():closed.emit();queue_free()
func set_view(v):view=v;views[v].button_pressed=true;stage.material.set_shader_parameter("bottom",.02 if v=="full" else .12);if fig.rig:studio.frame(view,yaw)
func open(c,ex={}):card=c;extra=ex;if is_node_ready():_fill()
func go(key):
	trail.append([card,extra]);var ex=extra_for.call(key) if extra_for.is_valid() else {};open(People.card(key),ex);person_chosen.emit(key)
func back():if trail.size():var t=trail.pop_back();open(t[0],t[1]);person_chosen.emit(card.key)
static func relation_word(v):return "אויב מר" if v<=-60 else "עוין" if v<=-25 else "מסויג" if v<-5 else "ניטרלי" if v<=10 else "ידידותי" if v<45 else "קרוב" if v<75 else "נאמן"
func _fact(g,k,v,tip=""):
	if str(v)=="":return
	var a=U.label(k,17,U.MUTED);a.size_flags_vertical=0;g.add_child(a);var b=U.wrap(str(v),19,U.IVORY);b.tooltip_text=tip;b.mouse_filter=MOUSE_FILTER_PASS;g.add_child(b)
func _head(par,t):par.add_child(U.gap(8));par.add_child(U.label(t,24,U.GOLD,true))
func _medallion(look_,pic_id,size_):
	var t=TextureRect.new();t.expand_mode=TextureRect.EXPAND_IGNORE_SIZE;t.custom_minimum_size=Vector2(size_,size_);t.stretch_mode=TextureRect.STRETCH_SCALE;t.mouse_filter=MOUSE_FILTER_IGNORE;var m=ShaderMaterial.new();m.shader=load("res://addons/figures867/ui/medallion.gdshader");t.material=m
	var im=Image.create(4,4,false,Image.FORMAT_RGBA8);t.texture=ImageTexture.create_from_image(im);var p="res://addons/figures867/people/%03d.webp"%pic_id
	if pic_id>=0 and ResourceLoader.exists(p):t.texture=load(p)
	else:thumbs.ask(look_,Vector2i(200,200),func(x):if is_instance_valid(t):t.texture=x,"portrait",-14.0,"card")
	return t
func _person_row(id,name_,text):
	if id<0:
		var v=U.col(0);v.add_child(U.wrap(name_,19,U.IVORY,true));v.add_child(U.wrap(text,16,U.MUTED));return v
	var b=Button.new();b.custom_minimum_size.y=82;b.size_flags_horizontal=3;b.mouse_default_cursor_shape=CURSOR_POINTING_HAND;b.add_theme_stylebox_override("normal",U.box(Color.TRANSPARENT));b.accessibility_name="%s, %s"%[name_,text];b.pressed.connect(go.bind(id))
	var r=U.row(12);r.set_anchors_preset(PRESET_FULL_RECT);r.mouse_filter=MOUSE_FILTER_IGNORE;b.add_child(r);var m=_medallion(People.look(id),id,76);m.size_flags_vertical=SIZE_SHRINK_CENTER;r.add_child(m);var c=U.col(0);c.alignment=BoxContainer.ALIGNMENT_CENTER;c.size_flags_horizontal=3;c.mouse_filter=MOUSE_FILTER_IGNORE;r.add_child(c);c.add_child(U.wrap(name_,20,U.IVORY,true));var w=U.wrap(text,16,U.MUTED);c.add_child(w)
	for q in c.get_children():q.mouse_filter=MOUSE_FILTER_IGNORE
	b.mouse_entered.connect(func():m.material.set_shader_parameter("lit",1.0));b.mouse_exited.connect(func():m.material.set_shader_parameter("lit",0.0))
	c.minimum_size_changed.connect(func():b.custom_minimum_size.y=maxf(82,c.get_combined_minimum_size().y+8));return b
func _fill():
	thumbs.forget("card");for p in[right,left]:for q in p.get_children():p.remove_child(q);q.queue_free()
	right.get_parent().scroll_vertical=0;left.get_parent().scroll_vertical=0;back_b.visible=trail.size()>0
	band.material.set_shader_parameter("motif",load("res://addons/figures867/tex/cloth/t_%s.png"%BAND[card.culture]))
	fig.apply(card.look);set_view(view);_fit()
	var f=card.sex=="f";var n=U.wrap(card.name,54,U.IVORY,true);n.add_theme_constant_override("line_spacing",-8);right.add_child(n)
	var t=[];for q in[card.title,card.realm]:if str(q)!="" and (t.is_empty() or not str(q) in t[0]):t.append(str(q))
	right.add_child(U.wrap(", ".join(t),22,U.GOLD))
	right.add_child(U.wrap("דמות היסטורית. הפנים והלבוש הם שחזור משוער." if card.real else ("הדמות שלך" if card.get("mine",false) else "דמות בדיונית"),17,U.TEAL))
	right.add_child(U.gap(6));var g=GridContainer.new();g.columns=2;g.add_theme_constant_override("h_separation",18);g.add_theme_constant_override("v_separation",8);right.add_child(g)
	var age="%d"%card.age;if card.age_sure==1:age="בערך %d"%card.age
	elif card.age_sure==2:age="לא ידוע. מצויר כבן %d"%card.age if not f else "לא ידוע. מצוירת כבת %d"%card.age
	_fact(g,"גיל",age);_fact(g,"תרבות",C.CULTURES[card.culture]);_fact(g,"בית",card.house);_fact(g,"שפה",card.language);_fact(g,"אמונה",card.faith);_fact(g,"מקום",card.get("place",""))
	for q in extra.get("facts",[]):_fact(g,q[0],q[1])
	if card.note!="":right.add_child(U.gap(4));var nt=U.wrap(card.note,19,Color("dfd8c6"));nt.add_theme_font_override("font",U.book);nt.add_theme_constant_override("line_spacing",4);right.add_child(nt)
	if extra.has("relation"):
		_head(right,"היחס אליך");var v=clampf(float(extra.relation),-100,100);var bar=Control.new();bar.custom_minimum_size=Vector2(0,26);bar.size_flags_horizontal=3;bar.accessibility_name="יחס %d"%int(v);right.add_child(bar)
		bar.draw.connect(func():
			var w=bar.size.x;bar.draw_rect(Rect2(0,11,w,4),Color("0b1319"));var x=w*(.5-v/200.);var mid=w*.5;bar.draw_rect(Rect2(minf(x,mid),11,absf(x-mid),4),U.TEAL if v>=0 else U.RED);bar.draw_rect(Rect2(mid-1,6,2,14),U.LINE)
			bar.draw_colored_polygon(PackedVector2Array([Vector2(x,3),Vector2(x+9,13),Vector2(x,23),Vector2(x-9,13)]),U.GOLD))
		right.add_child(U.label("%s, \u2066%s%d\u2069"%[relation_word(v),"+" if v>0 else "",int(v)],19,U.IVORY))
		if extra.get("relation_text","")!="":right.add_child(U.wrap(extra.relation_text,17,U.MUTED))
	if extra.get("actions",[]).size():
		right.add_child(U.gap(8))
		for q in extra.actions:var b=U.button(q[0],"",q[1]);b.disabled=q.size()>2 and q[2];b.size_flags_horizontal=3;right.add_child(b)
	if card.family.size():_head(left,"משפחה");for q in card.family:left.add_child(_person_row(q.get("id",-1),q.name,q.relation))
	if card.ties.size():_head(left,"קשרים");for q in card.ties:left.add_child(_person_row(q.get("id",-1),q.name,q.text))
	if card.family.is_empty() and card.ties.is_empty():left.add_child(U.wrap("לא ידועים קרובי משפחה." if card.real else "אין קשרים רשומים.",17,U.MUTED))
