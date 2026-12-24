extends RefCounted
## Look of the tool: colours, fonts and small controls. Same world as the main game (night blue, gold, ivory, David).
const GROUND=Color("101a22");const PANEL=Color("15222b");const RAISED=Color("1d2e39");const HOVER=Color("28404e");const LINE=Color("3a4f5a");const GOLD=Color("d3ab61");const IVORY=Color("f0e6d0");const MUTED=Color("b3b9b3");const TEAL=Color("6fb5a8");const RED=Color("c8644e")
static var serif;static var sans;static var bold;static var book
static func box(c,b=Color.TRANSPARENT,r=5,m=10,w=1):
	var s=StyleBoxFlat.new();s.bg_color=c;s.border_color=b;s.set_corner_radius_all(r);s.set_content_margin_all(m);s.content_margin_top=m*.6;s.content_margin_bottom=m*.6
	if b.a>0:s.set_border_width_all(w)
	return s
static func focus(r=5):var s=box(Color.TRANSPARENT,TEAL,r,0,2);s.draw_center=false;return s
static func theme():
	serif=SystemFont.new();serif.font_names=PackedStringArray(["David","Times New Roman","Noto Serif Hebrew"]);serif.font_weight=700
	book=SystemFont.new();book.font_names=serif.font_names
	sans=SystemFont.new();sans.font_names=PackedStringArray(["Segoe UI","Arial","Noto Sans Hebrew"]);bold=SystemFont.new();bold.font_names=sans.font_names;bold.font_weight=600
	var t=Theme.new();t.default_font=sans;t.default_font_size=17
	t.set_color("font_color","Label",IVORY)
	for c in["Button","OptionButton","ColorPickerButton"]:
		t.set_stylebox("normal",c,box(RAISED));t.set_stylebox("hover",c,box(HOVER));t.set_stylebox("pressed",c,box(Color("33505f"),GOLD));t.set_stylebox("hover_pressed",c,box(Color("33505f"),GOLD));t.set_stylebox("disabled",c,box(Color("15212a")));t.set_stylebox("focus",c,focus())
		t.set_color("font_color",c,IVORY);t.set_color("font_hover_color",c,Color.WHITE);t.set_color("font_pressed_color",c,Color("f6dca6"));t.set_color("font_hover_pressed_color",c,Color("f6dca6"));t.set_color("font_focus_color",c,IVORY);t.set_color("font_disabled_color",c,Color("7f8b90"));t.set_color("icon_normal_color",c,IVORY);t.set_color("icon_disabled_color",c,Color("5f6d74"))
	t.set_constant("icon_max_width","Button",22);t.set_constant("h_separation","Button",8)
	t.set_stylebox("normal","LineEdit",box(Color("0c151b"),LINE));t.set_stylebox("focus","LineEdit",focus());t.set_color("font_color","LineEdit",IVORY);t.set_color("caret_color","LineEdit",GOLD);t.set_color("selection_color","LineEdit",Color("4a6f74"));t.set_color("font_placeholder_color","LineEdit",Color("93a0a3"))
	var g=box(Color("0b1319"),Color.TRANSPARENT,3,0);g.content_margin_top=3;g.content_margin_bottom=3;t.set_stylebox("slider","HSlider",g);t.set_stylebox("grabber_area","HSlider",box(GOLD.darkened(.25),Color.TRANSPARENT,3,0));t.set_stylebox("grabber_area_highlight","HSlider",box(GOLD,Color.TRANSPARENT,3,0));t.set_stylebox("focus","HSlider",focus(6))
	t.set_icon("grabber","HSlider",dot(18,GOLD));t.set_icon("grabber_highlight","HSlider",dot(20,Color("f3d292")));t.set_icon("grabber_disabled","HSlider",dot(16,LINE))
	var sb=box(Color("0d161c"),Color.TRANSPARENT,4,0);sb.content_margin_left=5;sb.content_margin_right=5;t.set_stylebox("scroll","VScrollBar",sb)
	for k in["grabber","grabber_highlight","grabber_pressed"]:t.set_stylebox(k,"VScrollBar",box(LINE if k=="grabber" else GOLD.darkened(.2),Color.TRANSPARENT,4,0))
	t.set_stylebox("panel","TooltipPanel",box(Color("0c151b"),LINE));t.set_color("font_color","TooltipLabel",IVORY)
	t.set_stylebox("panel","PopupPanel",box(PANEL,LINE));t.set_stylebox("panel","AcceptDialog",box(PANEL,Color.TRANSPARENT,0,18))
	return t
static func dot(s,c):
	var im=Image.create(s,s,false,Image.FORMAT_RGBA8);var r=s*.5
	for y in s:for x in s:var d=Vector2(x+.5-r,y+.5-r).length();im.set_pixel(x,y,Color(c.r,c.g,c.b,clampf(r-d,0,1)) if d>r-2.2 or true else c)
	return ImageTexture.create_from_image(im)
static func icon(n):return load("res://addons/figures867/ui/icons/%s.svg"%n)
static func label(t,size=17,c=IVORY,serifed=false):
	var l=Label.new();l.text=t;l.add_theme_font_size_override("font_size",size);l.add_theme_color_override("font_color",c)
	if serifed:l.add_theme_font_override("font",serif)
	return l
static func wrap(t,size=17,c=IVORY,serifed=false):var l=label(t,size,c,serifed);l.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART;l.size_flags_horizontal=3;return l
static func row(sep=8):var h=HBoxContainer.new();h.add_theme_constant_override("separation",sep);return h
static func col(sep=8):var v=VBoxContainer.new();v.add_theme_constant_override("separation",sep);return v
static func flow(sep=6):var f=HFlowContainer.new();f.add_theme_constant_override("h_separation",sep);f.add_theme_constant_override("v_separation",sep);return f
static func gap(h):var c=Control.new();c.custom_minimum_size.y=h;return c
static func button(t,ic,act,tip=""):
	var b=Button.new();b.text=t;b.tooltip_text=tip;b.mouse_default_cursor_shape=Control.CURSOR_POINTING_HAND;b.custom_minimum_size.y=40
	if ic!="":b.icon=icon(ic);b.expand_icon=t==""
	if t=="":b.custom_minimum_size=Vector2(42,40);b.icon_alignment=HORIZONTAL_ALIGNMENT_CENTER;b.accessibility_name=tip
	b.pressed.connect(act);return b
static func primary(b):
	b.add_theme_stylebox_override("normal",box(GOLD));b.add_theme_stylebox_override("hover",box(Color("e8c581")));b.add_theme_stylebox_override("pressed",box(Color("b8924b")));b.add_theme_font_override("font",bold)
	for k in["font_color","font_hover_color","font_pressed_color","font_focus_color","icon_normal_color","icon_hover_color","icon_pressed_color","icon_focus_color"]:b.add_theme_color_override(k,Color("1c1508"))
	return b
