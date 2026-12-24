extends Node
## Renders portraits one after the other without stopping the game. ask(look, size, callback) -> callback(ImageTexture)
const Fig=preload("res://addons/figures867/figure.gd");const Studio=preload("res://addons/figures867/studio.gd")
var studio;var fig;var queue=[];var busy=false;var frames=4;var version=0
func _ready():
	studio=Studio.new();studio.set_size(Vector2i(160,180));add_child(studio);fig=Fig.new();studio.stage(fig);studio.render_target_update_mode=SubViewport.UPDATE_DISABLED
## drop everything still waiting in a group (for example when another page opens)
func forget(group):queue=queue.filter(func(q):return q.group!=group)
func ask(look,size,done,view="portrait",yaw=-16.0,group=""):queue.append({"look":look.duplicate(true),"size":size,"done":done,"view":view,"yaw":yaw,"group":group});_run()
func _run():
	if busy:return
	busy=true
	while queue.size():
		var q=queue.pop_front();if not q.done.is_valid():continue
		if studio.size!=q.size:studio.set_size(q.size)
		studio.render_target_update_mode=SubViewport.UPDATE_ALWAYS;fig.apply(q.look);studio.frame(q.view,q.yaw)
		for i in frames:await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var im=studio.get_image();if q.done.is_valid():q.done.call(ImageTexture.create_from_image(im))
	studio.render_target_update_mode=SubViewport.UPDATE_DISABLED;busy=false
