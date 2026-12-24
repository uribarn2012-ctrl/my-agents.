extends Node
# godot --path godot tools/card_shot.tscn -- outdir key...   key: 23 or office/12/x@culture
func _ready():
	var a=OS.get_cmdline_user_args();var P=load("res://addons/figures867/people.gd");var K=load("res://addons/figures867/ui/person_card.gd");var c=null;get_window().size=Vector2i(1600,900)
	for i in range(1,a.size()):
		if c:c.queue_free()
		c=K.new();add_child(c);var k=a[i].get_slice("@",0);var info={} if k.is_valid_int() else {"culture":int(a[i].get_slice("@",1)),"title":"ברון של קאנו","realm":"ערי ההאוסה","place":"קאנו"};c.open(P.card(int(k) if k.is_valid_int() else k,info),{"relation":34-i*22,"facts":[["מפגשים",str(i)]],"actions":[["הענקת תשורה, 12 כסף",func():pass,false],["דיפלומטיה",func():pass,true]]})
		await get_tree().create_timer(1.6).timeout;await RenderingServer.frame_post_draw;get_viewport().get_texture().get_image().save_png(a[0]+"/card%d.png"%i)
	get_tree().quit()
