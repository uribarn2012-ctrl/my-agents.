extends SceneTree
## How different are invented people?  Prints the nearest-neighbour distance and the count of people whose look repeats.
const P=preload("res://addons/figures867/people.gd");const L=preload("res://addons/figures867/looks.gd")
func _init():
	var all=[];var names={}
	for i in 330:
		var c=P.card("office/%d/x"%i,{"culture":i%11,"title":"ברון","realm":"","place":""});all.append(c);names[c.name]=names.get(c.name,0)+1
	var near=[];var same=0
	for a in 330:
		var m=99.0
		for b in 330:
			if a!=b and all[a].culture==all[b].culture and all[a].sex==all[b].sex:m=minf(m,L.distance(all[a].look,all[b].look))
		near.append(m)
	near.sort();var f=L.faces(RandomNumberGenerator.new(),"m",12);var tones=[0,0,0,0]
	for c in all:tones[clampi(int(c.look.tone*4),0,3)]+=1
	print("NEAREST min %.3f  median %.3f"%[near[0],near[165]]);print("TONES light..dark ",tones);print("NAMES ",names.size()," different, most repeated ",names.values().max())
	var again=P.card("office/7/x",{"culture":7,"title":"ברון","realm":"","place":""});print("STABLE ",JSON.stringify(again.look)==JSON.stringify(all[7].look));quit()
